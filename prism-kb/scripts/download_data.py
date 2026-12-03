"""
Download every open dataset used by PRISM-KB (public, no login needed).

  python scripts/download_data.py --root data_raw [--only abide|eeg|cnp] [--jobs 16]

  ABIDE I Preprocessed (Craddock et al. 2013, fcp-indi S3)    ASD vs typical controls
      fMRI : CPAC, band-pass, no GSR, CC200 ROI time series     (temporal, 200 ROIs)
      sMRI : FreeSurfer 5.1 lh/rh.aparc.stats + aseg.stats      (static morphometry)
  OpenNeuro ds000030 UCLA CNP (Poldrack et al. 2016)          HC / SCZ / BP / ADHD
      fMRI : fMRIPrep resting BOLD on fsaverage5 (+ confounds)   (temporal -> DK68 parcels)
      sMRI : FreeSurfer aparc + aseg stats                       (static morphometry)
      DTI  : raw DWI (64 dirs) -> tensor fit -> FA/MD/AD/RD whole-brain histograms (static)
  OpenNeuro ds003944 + ds003947 (Salisbury lab)                first-episode psychosis vs control
      EEG  : 64-ch resting EEG, BrainVision                      (temporal)
  OpenNeuro ds003478 (Cavanagh et al., resting EEG, BDI high vs low)
      EEG  : 64-ch resting EEG, run-01, EEGLAB .set/.fdt         (temporal)

Re-running skips files already present (resumable).
"""
import argparse, csv, io, os, subprocess, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

ABIDE = "https://fcp-indi.s3.amazonaws.com/data/Projects/ABIDE_Initiative"
ON = "https://s3.amazonaws.com/openneuro.org"
CNP = "https://openneuro.s3.amazonaws.com/ds000030/ds000030_R1.0.5/uncompressed"


def fetch(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return True
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    r = subprocess.run(["curl", "-sfL", "--retry", "4", "--max-time", "600", "-o", dst + ".part", url])
    if r.returncode == 0:
        os.replace(dst + ".part", dst)
        return True
    if os.path.exists(dst + ".part"):
        os.remove(dst + ".part")
    return False


def text(url):
    out = subprocess.run(["curl", "-sfL", "--retry", "4", url], capture_output=True, check=True).stdout
    return out.decode("utf-8", "replace")


def abide(root, jobs):
    d = os.path.join(root, "abide")
    fetch(f"{ABIDE}/Phenotypic_V1_0b_preprocessed1.csv", os.path.join(d, "phenotypic.csv"))
    rows = list(csv.DictReader(open(os.path.join(d, "phenotypic.csv"))))
    tasks = []
    for r in rows:
        fid = r["FILE_ID"]
        if fid == "no_filename":
            continue
        tasks.append((f"{ABIDE}/Outputs/cpac/filt_noglobal/rois_cc200/{fid}_rois_cc200.1D",
                      os.path.join(d, "rois_cc200", f"{fid}.1D")))
        for f in ("lh.aparc.stats", "rh.aparc.stats", "aseg.stats"):
            tasks.append((f"{ABIDE}/Outputs/freesurfer/5.1/{fid}/stats/{f}",
                          os.path.join(d, "freesurfer", fid, f)))
    with ThreadPoolExecutor(jobs) as ex:
        ok = list(ex.map(lambda t: fetch(*t), tasks))
    print(f"ABIDE: {sum(ok)}/{len(ok)} files")


def eeg(root, jobs):
    d = os.path.join(root, "ds003478")
    fetch(f"{ON}/ds003478/participants.tsv", os.path.join(d, "participants.tsv"))
    subs = [l.split("\t")[0] for l in open(os.path.join(d, "participants.tsv")).read().splitlines()[1:] if l]
    tasks = []
    for s in subs:
        for ext in ("set", "fdt"):
            f = f"{s}_task-Rest_run-01_eeg.{ext}"
            tasks.append((f"{ON}/ds003478/{s}/eeg/{f}", os.path.join(d, s, f)))
        f = f"{s}_task-Rest_run-01_events.tsv"
        tasks.append((f"{ON}/ds003478/{s}/eeg/{f}", os.path.join(d, s, f)))
    with ThreadPoolExecutor(jobs) as ex:
        ok = list(ex.map(lambda t: fetch(*t), tasks))
    print(f"ds003478 EEG: {sum(ok)}/{len(ok)} files")


def cnp(root, jobs):
    d = os.path.join(root, "ds000030")
    fetch(f"{CNP}/participants.tsv", os.path.join(d, "participants.tsv"))
    rows = list(csv.DictReader(open(os.path.join(d, "participants.tsv")), delimiter="\t"))
    tasks = []
    for h in ("lh", "rh"):
        tasks.append((f"{CNP}/derivatives/freesurfer/fsaverage5/label/{h}.aparc.annot",
                      os.path.join(d, "fsaverage5", f"{h}.aparc.annot")))
    for r in rows:
        s = r["participant_id"]
        for f in ("lh.aparc.stats", "rh.aparc.stats", "aseg.stats"):
            tasks.append((f"{CNP}/derivatives/freesurfer/{s}/stats/{f}", os.path.join(d, "freesurfer", s, f)))
        for f in ("task-rest_bold_space-fsaverage5.L.func.gii", "task-rest_bold_space-fsaverage5.R.func.gii",
                  "task-rest_bold_confounds.tsv"):
            tasks.append((f"{CNP}/derivatives/fmriprep/{s}/func/{s}_{f}", os.path.join(d, "fmriprep", s, f"{s}_{f}")))
        if r.get("dwi") == "1":  # diffusion MRI (raw, 64 directions) for the DTI modality
            for ext in ("nii.gz", "bval", "bvec"):
                tasks.append((f"{ON}/ds000030/{s}/dwi/{s}_dwi.{ext}", os.path.join(d, "dwi", s, f"{s}_dwi.{ext}")))
    with ThreadPoolExecutor(jobs) as ex:
        ok = list(ex.map(lambda t: fetch(*t), tasks))
    print(f"ds000030 CNP: {sum(ok)}/{len(ok)} files (missing files = subjects without that derivative)")


def fep_eeg(root, jobs):
    """OpenNeuro ds003944 + ds003947: first-episode psychosis vs control resting EEG
    (Salisbury lab; Phalen et al. 2020), BrainVision 64-ch."""
    for ds in ("ds003944", "ds003947"):
        d = os.path.join(root, ds)
        fetch(f"{ON}/{ds}/participants.tsv", os.path.join(d, "participants.tsv"))
        subs = [l.split("\t")[0] for l in open(os.path.join(d, "participants.tsv")).read().splitlines()[1:] if l]
        tasks = []
        for s in subs:
            listing = text(f"{ON}?list-type=2&prefix={ds}/{s}/eeg/")
            for key in __import__("re").findall(r"<Key>([^<]+_eeg\.(?:vhdr|vmrk|eeg))</Key>", listing):
                tasks.append((f"{ON}/{key}", os.path.join(root, key)))
        with ThreadPoolExecutor(jobs) as ex:
            ok = list(ex.map(lambda t: fetch(*t), tasks))
        print(f"{ds} psychosis EEG: {sum(ok)}/{len(ok)} files")


def bridge(root, jobs):
    """EEG-fMRI BRIDGE cohorts (healthy, no labels): OpenNeuro ds002336 (XP1) and ds002338 (XP2),
    simultaneous EEG + fMRI (Lioi et al. 2020).  Uses the artefact-corrected EEG derivatives
    (eeg_pp: gradient + BCG removed), the raw BOLD runs and the T1w image."""
    import re
    for ds in ("ds002336", "ds002338"):
        listing, token, keys = "", None, []
        while True:
            url = f"{ON}?list-type=2&prefix={ds}/" + (f"&continuation-token={urllib.parse.quote(token)}" if token else "")
            listing = text(url)
            keys += re.findall(r"<Key>([^<]+)</Key>", listing)
            m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", listing)
            if not m:
                break
            token = m.group(1)
        want = [k for k in keys if re.search(r"/eeg_pp/.*_eeg_pp\.(dat|vhdr|vmrk)$", k)
                or re.search(r"/func/.*_bold\.(nii\.gz|json)$", k) or re.search(r"/anat/.*T1w\.nii\.gz$", k)
                or k.endswith("participants.tsv")]
        tasks = [(f"{ON}/{k}", os.path.join(root, k)) for k in want]
        with ThreadPoolExecutor(jobs) as ex:
            ok = list(ex.map(lambda t: fetch(*t), tasks))
        print(f"{ds} EEG-fMRI bridge: {sum(ok)}/{len(ok)} files")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data_raw")
    ap.add_argument("--only", choices=["abide", "eeg", "cnp", "fep", "bridge"])
    ap.add_argument("--jobs", type=int, default=16)
    a = ap.parse_args()
    if a.only in (None, "abide"):
        abide(a.root, a.jobs)
    if a.only in (None, "eeg"):
        eeg(a.root, a.jobs)
    if a.only in (None, "cnp"):
        cnp(a.root, a.jobs)
    if a.only in (None, "fep"):
        fep_eeg(a.root, a.jobs)
    if a.only in (None, "bridge"):
        bridge(a.root, a.jobs)
