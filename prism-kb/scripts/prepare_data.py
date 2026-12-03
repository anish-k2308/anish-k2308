"""
Convert the raw downloads into the PRISM-KB `load_folder` layout:

    data/<dataset>/labels.csv                 subject_id,label[,site]
    data/<dataset>/<modality>/<subject>.npy   (T x C) or (C,)

All preprocessing here is label-free and per subject (or per acquisition site
for morphometry, the standard harmonisation step), so it cannot leak labels.

  python scripts/prepare_data.py --raw data_raw --out data
"""
import argparse
import csv
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import numpy as np


# --------------------------------------------------------------------- ABIDE
def _aparc(path):
    rows = [l.split() for l in open(path) if not l.startswith("#") and l.strip()]
    # StructName NumVert SurfArea GrayVol ThickAvg ThickStd MeanCurv GausCurv FoldInd CurvInd
    return [r[0] for r in rows], np.array([[float(r[2]), float(r[3]), float(r[4])] for r in rows])


def _aseg(path):
    txt = open(path).read()
    etiv = re.search(r"(?:EstimatedTotalIntraCranialVol|IntraCranialVol), \w+, [^,]+, ([\d.]+)", txt)
    rows = [l.split() for l in txt.splitlines() if not l.startswith("#") and l.strip()]
    return {r[4]: float(r[3]) for r in rows}, float(etiv.group(1))


ASEG_KEEP = ["Left-Lateral-Ventricle", "Left-Thalamus-Proper", "Left-Caudate", "Left-Putamen", "Left-Pallidum",
             "Left-Hippocampus", "Left-Amygdala", "Left-Accumbens-area", "Left-Cerebellum-Cortex",
             "Right-Lateral-Ventricle", "Right-Thalamus-Proper", "Right-Caudate", "Right-Putamen", "Right-Pallidum",
             "Right-Hippocampus", "Right-Amygdala", "Right-Accumbens-area", "Right-Cerebellum-Cortex",
             "Brain-Stem", "CSF", "3rd-Ventricle", "4th-Ventricle", "CC_Posterior", "CC_Central", "CC_Anterior"]


def prepare_abide(raw, out):
    src = os.path.join(raw, "abide")
    dst = os.path.join(out, "abide")
    for m in ("fMRI", "sMRI"):
        os.makedirs(os.path.join(dst, m), exist_ok=True)
    rows = [r for r in csv.DictReader(open(os.path.join(src, "phenotypic.csv"))) if r["FILE_ID"] != "no_filename"]
    smri, sites, keep = {}, {}, []
    for r in rows:
        fid = r["FILE_ID"]
        ts = os.path.join(src, "rois_cc200", f"{fid}.1D")
        if not os.path.exists(ts):
            continue
        X = np.loadtxt(ts, skiprows=1)
        if X.ndim != 2 or X.shape[0] < 50:
            continue
        sd = X.std(0)
        X = np.where(sd > 1e-8, (X - X.mean(0)) / np.where(sd > 1e-8, sd, 1), 0.0)  # per-ROI z-score
        np.save(os.path.join(dst, "fMRI", f"{fid}.npy"), X.astype(np.float32))
        fs = os.path.join(src, "freesurfer", fid)
        try:
            _, lh = _aparc(os.path.join(fs, "lh.aparc.stats"))
            _, rh = _aparc(os.path.join(fs, "rh.aparc.stats"))
            aseg, etiv = _aseg(os.path.join(fs, "aseg.stats"))
            vols = np.array([aseg.get(k, np.nan) for k in ASEG_KEEP]) / etiv
            v = np.concatenate([lh.ravel(), rh.ravel(), vols, [etiv]])
            if lh.shape[0] == 34 and rh.shape[0] == 34 and np.isfinite(v).all():
                smri[fid] = v
        except (OSError, AttributeError, ValueError):
            pass
        sites[fid] = r["SITE_ID"]
        keep.append((fid, "ASD" if r["DX_GROUP"] == "1" else "TC", r["SITE_ID"]))
    # site-wise z-scoring of morphometry (label-free harmonisation)
    for s in set(sites.values()):
        ids = [f for f in smri if sites[f] == s]
        if len(ids) < 3:
            continue
        M = np.array([smri[f] for f in ids])
        mu, sd = M.mean(0), M.std(0) + 1e-8
        for f in ids:
            np.save(os.path.join(dst, "sMRI", f"{f}.npy"), ((smri[f] - mu) / sd).astype(np.float32))
    with open(os.path.join(dst, "labels.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["subject_id", "label", "site"])
        w.writerows(keep)
    n_s = len(os.listdir(os.path.join(dst, "sMRI")))
    print(f"ABIDE: {len(keep)} subjects with fMRI, {n_s} with sMRI")


# --------------------------------------------------------------------- EEG
def prepare_eeg(raw, out, fs=128, seconds=240):
    import mne
    mne.set_log_level("ERROR")
    src = os.path.join(raw, "ds003478")
    dst = os.path.join(out, "ds003478")
    os.makedirs(os.path.join(dst, "EEG"), exist_ok=True)
    rows = list(csv.DictReader(open(os.path.join(src, "participants.tsv")), delimiter="\t"))
    keep = []
    for r in rows:
        s = r["participant_id"]
        try:
            bdi = float(r["BDI"])
        except ValueError:
            continue
        if bdi <= 7:
            lab = "low-BDI"
        elif bdi >= 13:
            lab = "high-BDI"
        else:
            continue
        f = os.path.join(src, s, f"{s}_task-Rest_run-01_eeg.set")
        if not os.path.exists(f):
            continue
        raw_ = mne.io.read_raw_eeglab(f, preload=True)
        drop = [c for c in raw_.ch_names if re.search(r"EOG|EKG|ECG|M1|M2|^CB|HEOG|VEOG", c, re.I)]
        raw_.drop_channels(drop)
        raw_.pick("eeg")
        raw_.filter(1.0, 40.0, verbose=False)
        raw_.resample(fs)
        raw_.set_eeg_reference("average", verbose=False)
        X = raw_.get_data().T[: fs * seconds]  # (T, C)
        X = X / (np.median(X.std(0)) + 1e-12)   # per-subject robust gain (keeps topography)
        np.save(os.path.join(dst, "EEG", f"{s}.npy"), X.astype(np.float32))
        keep.append((s, lab, "arizona"))
    with open(os.path.join(dst, "labels.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["subject_id", "label", "site"])
        w.writerows(keep)
    print(f"ds003478 EEG: {len(keep)} subjects ({sum(k[1] == 'high-BDI' for k in keep)} high-BDI)")


# --------------------------------------------------------------------- UCLA CNP
def prepare_cnp(raw, out):
    import nibabel as nib
    src = os.path.join(raw, "ds000030")
    dst = os.path.join(out, "ds000030")
    for m in ("fMRI", "sMRI"):
        os.makedirs(os.path.join(dst, m), exist_ok=True)
    labs = {}
    for h in ("lh", "rh"):
        lab, _, names = nib.freesurfer.read_annot(os.path.join(src, "fsaverage5", f"{h}.aparc.annot"))
        labs[h] = (lab, [n.decode() for n in names])
    dk = [n for n in labs["lh"][1] if n not in ("unknown", "corpuscallosum")]
    rows = list(csv.DictReader(open(os.path.join(src, "participants.tsv")), delimiter="\t"))
    keep, smri, site = [], {}, {}
    for r in rows:
        s = r["participant_id"]
        fdir = os.path.join(src, "fmriprep", s)
        L = os.path.join(fdir, f"{s}_task-rest_bold_space-fsaverage5.L.func.gii")
        R = os.path.join(fdir, f"{s}_task-rest_bold_space-fsaverage5.R.func.gii")
        if not (os.path.exists(L) and os.path.exists(R)):
            continue
        parcels = []
        for h, fpath in (("lh", L), ("rh", R)):
            g = nib.load(fpath)
            D = np.vstack([a.data for a in g.darrays])  # (T, V)
            lab, names = labs[h]
            for n in dk:
                idx = names.index(n)
                parcels.append(D[:, lab == idx].mean(1))
        X = np.array(parcels).T
        # nuisance regression: 6 motion params + WM + CSF (label-free, per subject)
        conf = list(csv.DictReader(open(os.path.join(fdir, f"{s}_task-rest_bold_confounds.tsv")), delimiter="\t"))
        cols = ["X", "Y", "Z", "RotX", "RotY", "RotZ", "WhiteMatter", "CSF"]
        Cf = np.array([[float(c[k]) if c.get(k, "n/a") not in ("n/a", "") else 0.0 for k in cols] for c in conf])
        fd = np.array([float(c["FramewiseDisplacement"]) if c.get("FramewiseDisplacement", "n/a") not in ("n/a", "") else 0.0 for c in conf])
        Cf = np.hstack([np.ones((len(Cf), 1)), (Cf - Cf.mean(0)) / (Cf.std(0) + 1e-8)])
        X = X - Cf @ np.linalg.lstsq(Cf, X, rcond=None)[0]
        X = X[5:]                                         # drop non-steady-state volumes
        X = (X - X.mean(0)) / (X.std(0) + 1e-8)
        np.save(os.path.join(dst, "fMRI", f"{s}.npy"), X.astype(np.float32))
        fs = os.path.join(src, "freesurfer", s)
        try:
            _, lh = _aparc(os.path.join(fs, "lh.aparc.stats"))
            _, rh = _aparc(os.path.join(fs, "rh.aparc.stats"))
            aseg, etiv = _aseg(os.path.join(fs, "aseg.stats"))
            vols = np.array([aseg.get(k, aseg.get(k.replace("-Proper", ""), np.nan)) for k in ASEG_KEEP]) / etiv
            v = np.concatenate([lh.ravel(), rh.ravel(), vols, [etiv]])
            if np.isfinite(v).all() and len(v) == 34 * 6 + len(ASEG_KEEP) + 1:
                smri[s] = v
        except (OSError, AttributeError, ValueError):
            pass
        site[s] = r["ScannerSerialNumber"]
        keep.append((s, r["diagnosis"], r["ScannerSerialNumber"], r["age"], r["gender"], f"{fd.mean():.4f}"))
    for sc in set(site.values()):
        ids = [f for f in smri if site[f] == sc]
        if len(ids) < 3:
            continue
        M = np.array([smri[f] for f in ids])
        mu, sd = M.mean(0), M.std(0) + 1e-8
        for f in ids:
            np.save(os.path.join(dst, "sMRI", f"{f}.npy"), ((smri[f] - mu) / sd).astype(np.float32))
    with open(os.path.join(dst, "labels.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["subject_id", "label", "site", "age", "sex", "mean_fd"])
        w.writerows(keep)
    from collections import Counter
    print(f"CNP: {len(keep)} subjects with rest fMRI {dict(Counter(k[1] for k in keep))}, "
          f"{len(os.listdir(os.path.join(dst, 'sMRI')))} with sMRI")


# --------------------------------------------------------------------- DTI (CNP)
def _dti_one(args):
    s, d, out = args
    import nibabel as nib
    from dipy.core.gradients import gradient_table
    from dipy.io import read_bvals_bvecs
    from dipy.reconst.dti import TensorModel
    from dipy.segment.mask import median_otsu
    from scipy.stats import kurtosis, skew
    f = os.path.join(d, s, f"{s}_dwi")
    dst = os.path.join(out, f"{s}.npy")
    if os.path.exists(dst):
        return s, True
    try:
        img = nib.load(f + ".nii.gz")
        data = np.asarray(img.dataobj, dtype=np.float32)
        bvals, bvecs = read_bvals_bvecs(f + ".bval", f + ".bvec")
        gt = gradient_table(bvals, bvecs=bvecs)
        b0 = np.where(gt.b0s_mask)[0]
        _, mask = median_otsu(data, vol_idx=b0, median_radius=2, numpass=1)
        fit = TensorModel(gt).fit(data, mask=mask)
        feats = []
        wm = mask & (fit.fa > 0.2)                     # white-matter-like voxels
        for region in (mask, wm):
            for mp in (fit.fa, fit.md * 1e3, fit.ad * 1e3, fit.rd * 1e3):
                v = np.nan_to_num(mp[region])
                feats += list(np.percentile(v, np.arange(5, 100, 5)))
                feats += [v.mean(), v.std(), skew(v), kurtosis(v)]
        feats += [wm.sum() / max(mask.sum(), 1)]
        np.save(dst, np.array(feats, np.float32))
        return s, True
    except Exception as e:  # corrupted / non-standard acquisition
        print("DTI failed", s, e)
        return s, False


def prepare_cnp_dti(raw, out, jobs=4):
    from multiprocessing import Pool
    d = os.path.join(raw, "ds000030", "dwi")
    tmp = os.path.join(raw, "ds000030", "_dti_features")  # intermediate, outside data/
    os.makedirs(tmp, exist_ok=True)
    subs = sorted(os.listdir(d))
    with Pool(jobs) as p:
        ok = p.map(_dti_one, [(s, d, tmp) for s in subs])
    # scanner-wise harmonisation (label-free), like sMRI
    labels = {r["subject_id"]: r for r in csv.DictReader(open(os.path.join(out, "ds000030", "labels.csv")))}
    os.makedirs(os.path.join(out, "ds000030", "DTI"), exist_ok=True)
    have = [s for s, k in ok if k and s in labels]
    for sc in set(labels[s]["site"] for s in have):
        ids = [s for s in have if labels[s]["site"] == sc]
        M = np.array([np.load(os.path.join(tmp, f"{s}.npy")) for s in ids])
        mu, sd = M.mean(0), M.std(0) + 1e-8
        for s, v in zip(ids, M):
            np.save(os.path.join(out, "ds000030", "DTI", f"{s}.npy"), ((v - mu) / sd).astype(np.float32))
    print(f"CNP DTI: {len(have)} subjects")


# ------------------------------------------------- imaging-transcriptomic gene modality
def prepare_gene(raw, out, dataset):
    """Per-subject transcriptomic association vector (AHBA, 68 DK cortical regions).

    For subject s with regional maps r_s (cortical thickness z-map, and fMRI nodal
    strength when DK-parcellated fMRI exists), the gene modality is the spatial
    Spearman correlation of each map with each gene's expression map across the
    68 regions.  This is an IMAGING-TRANSCRIPTOMIC view (Arnatkeviciute 2019;
    Martins 2021), NOT an individual genotype.
    """
    import pandas as pd
    from scipy.stats import rankdata
    G = pd.read_csv(os.path.join(raw, "ahba", "gene_expression_data.csv"))
    G = G[G["Region"].str.match(r"^[LR]_") & ~G["Region"].str.contains("thalamus|caudate|putamen|pallidum|hippocampus|amygdala|accumbens", case=False)]
    regions = G["Region"].tolist()
    E = G.drop(columns=["label", "Region"]).to_numpy(float)
    keep_genes = ~np.isnan(E).any(0)
    E = E[:, keep_genes]
    # reduce to the 2000 genes with highest spatial variance (differential stability proxy)
    top = np.argsort(-E.var(0))[:2000]
    E = E[:, top]
    Er = np.apply_along_axis(rankdata, 0, E)
    Er = (Er - Er.mean(0)) / Er.std(0)
    root = os.path.join(out, dataset)
    os.makedirs(os.path.join(root, "gene"), exist_ok=True)
    ids = [r["subject_id"] for r in csv.DictReader(open(os.path.join(root, "labels.csv")))]
    n_done = 0
    # region order in our sMRI vectors: lh (34 x [area, vol, thick]) then rh
    dk = [r[2:] for r in regions if r.startswith("L_")]
    for s in ids:
        sm = os.path.join(root, "sMRI", f"{s}.npy")
        if not os.path.exists(sm):
            continue
        v = np.load(sm)
        thick = np.concatenate([v[:102].reshape(34, 3)[:, 2], v[102:204].reshape(34, 3)[:, 2]])
        maps = [thick]
        fm = os.path.join(root, "fMRI", f"{s}.npy")
        if dataset == "ds000030" and os.path.exists(fm):
            X = np.load(fm)
            C = np.corrcoef(X.T)
            np.fill_diagonal(C, 0)
            maps.append(np.abs(np.nan_to_num(C)).sum(0))   # nodal strength (68 DK regions)
        feats = []
        for mp in maps:
            r = rankdata(mp)
            r = (r - r.mean()) / (r.std() + 1e-12)
            feats.append(Er.T @ r / len(r))               # Spearman rho per gene
        np.save(os.path.join(root, "gene", f"{s}.npy"), np.concatenate(feats).astype(np.float32))
        n_done += 1
    print(f"{dataset} gene (imaging-transcriptomic): {n_done} subjects, {len(dk)} regions/hemi, 2000 genes x {len(maps)} maps")


# ------------------------------------------- EEG cohorts -> 68 DK regions (template source)
def _eeg_region_job(args):
    path, kind, rename, dst = args
    import mne
    mne.set_log_level("ERROR")
    from prism.eeg_source import raw_to_regions
    if os.path.exists(dst):
        return True
    try:
        raw = mne.io.read_raw_eeglab(path) if kind == "set" else mne.io.read_raw_brainvision(path)
        if rename:
            raw.rename_channels({a: b for a, b in rename.items() if a in raw.ch_names})
            raw.set_channel_types({c: "eeg" for c in rename.values() if c in raw.ch_names and
                                   c not in ("VEOG", "HEOG", "ECG", "Misc")}, on_unit_change="ignore")
        np.save(dst, raw_to_regions(raw, seconds=240.0, start=5.0))
        return True
    except Exception as e:
        print("EEG failed", path, e)
        return False


def prepare_eeg_regions(raw, out, jobs=4):
    """EEG modality in the common DK68 space for ds003478 (depression) and the pooled
    first-episode-psychosis cohort (ds003944 + ds003947)."""
    from multiprocessing import Pool
    os.environ.setdefault("PRISM_FSAVERAGE5", os.path.join(raw, "fsaverage5"))
    jobs_ = []
    # depression
    d = os.path.join(raw, "ds003478")
    os.makedirs(os.path.join(out, "ds003478", "EEG"), exist_ok=True)
    for r in csv.DictReader(open(os.path.join(out, "ds003478", "labels.csv"))):
        s = r["subject_id"]
        jobs_.append((os.path.join(d, s, f"{s}_task-Rest_run-01_eeg.set"), "set", None,
                      os.path.join(out, "ds003478", "EEG", f"{s}.npy")))
    # first-episode psychosis
    os.makedirs(os.path.join(out, "fep", "EEG"), exist_ok=True)
    lab_rows = []
    for ds in ("ds003944", "ds003947"):
        for r in csv.DictReader(open(os.path.join(raw, ds, "participants.tsv")), delimiter="\t"):
            s = r["participant_id"]
            ed = os.path.join(raw, ds, s, "eeg")
            vh = [f for f in os.listdir(ed) if f.endswith(".vhdr")] if os.path.isdir(ed) else []
            if not vh:
                continue
            ch = os.path.join(ed, vh[0].replace("_eeg.vhdr", "_channels.tsv"))
            if not os.path.exists(ch):  # channel names from the OpenNeuro sidecar
                subprocess.run(["curl", "-sfL", "-o", ch, f"https://s3.amazonaws.com/openneuro.org/{ds}/{s}/eeg/{os.path.basename(ch)}"])
            names = [l.split("\t")[0] for l in open(ch).read().splitlines()[1:] if l]
            rename = {f"EEG{i + 1:03d}": n for i, n in enumerate(names)}
            jobs_.append((os.path.join(ed, vh[0]), "vhdr", rename, os.path.join(out, "fep", "EEG", f"{s}.npy")))
            lab_rows.append((s, "PSYCHOSIS" if r["type"] == "Psychosis" else "CONTROL", ds, r["age"], r["gender"]))
    with Pool(jobs) as p:
        ok = p.map(_eeg_region_job, jobs_)
    with open(os.path.join(out, "fep", "labels.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["subject_id", "label", "site", "age", "sex"])
        w.writerows([r for r in lab_rows if os.path.exists(os.path.join(out, "fep", "EEG", f"{r[0]}.npy"))])
    print(f"EEG -> DK68: {sum(ok)}/{len(ok)} recordings")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data_raw")
    ap.add_argument("--out", default="data")
    ap.add_argument("--only", choices=["abide", "eeg", "cnp", "dti", "gene", "eeg_regions"])
    a = ap.parse_args()
    if a.only in (None, "eeg"):
        prepare_eeg(a.raw, a.out)
    if a.only in (None, "abide"):
        prepare_abide(a.raw, a.out)
    if a.only in (None, "cnp"):
        prepare_cnp(a.raw, a.out)
    if a.only in (None, "dti"):
        prepare_cnp_dti(a.raw, a.out)
    if a.only in (None, "eeg_regions"):
        prepare_eeg_regions(a.raw, a.out)
    if a.only in (None, "gene"):
        prepare_gene(a.raw, a.out, "ds000030")
        prepare_gene(a.raw, a.out, "abide")
