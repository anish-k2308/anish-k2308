"""
EEG-fMRI BRIDGE cohorts (ds002336 XP1, ds002338 XP2; healthy, unlabeled) ->
paired, volume-aligned region data in the common 68-region space:

  data/bridge/<sub>_<run>.npz
     eeg  : (n_vol, 68*3)  theta/alpha/beta source-envelope means within each TR
     bold : (n_vol, 68)    region BOLD
     cov  : (68,)          fMRI coverage mask (XP2 is a 64 mm slab)
     tr   : repetition time

  python scripts/prepare_bridge.py --raw data_raw --out data
"""
import argparse
import glob
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DROP = 5


def subject_job(args):
    sub_dir, ds_root, out = args
    import mne
    mne.set_log_level("ERROR")
    from prism.eeg_source import band_envelopes, raw_to_regions, FS_OUT
    from prism.fmri_volume import bold_to_regions, t1_to_mni
    sub = os.path.basename(sub_dir)
    t1 = glob.glob(os.path.join(sub_dir, "anat", "*T1w.nii.gz"))
    if not t1:
        return sub, 0
    aff_f = os.path.join(out, f"{sub}_mni2scanner.npy")
    A = np.load(aff_f) if os.path.exists(aff_f) else t1_to_mni(t1[0])
    np.save(aff_f, A)
    n = 0
    for bold in sorted(glob.glob(os.path.join(sub_dir, "func", "*_bold.nii.gz"))):
        task = re.search(r"task-([^_]+)(_run-\d+)?", bold).group(0)
        dst = os.path.join(out, f"{sub}_{task}.npz")
        if os.path.exists(dst):
            n += 1
            continue
        vh = glob.glob(os.path.join(ds_root, "derivatives", sub, "eeg_pp", f"*{task}_eeg_pp.vhdr"))
        if not vh:
            continue
        try:
            tr = float(json.load(open(bold.replace(".nii.gz", ".json")))["RepetitionTime"])
            Y, cov = bold_to_regions(bold, A, tr, drop=DROP)
            raw = mne.io.read_raw_brainvision(vh[0], preload=True)
            fs0 = raw.info["sfreq"]
            ev, ids = mne.events_from_annotations(raw)
            key = [k for k in ids if k.endswith("R128")]
            vol = np.sort(ev[ev[:, 2] == ids[key[0]], 0]) if key else None
            R = raw_to_regions(raw, seconds=None)
            E = band_envelopes(R)
            # mean envelope within each TR window, starting at the volume trigger
            if vol is None or len(vol) < 10:
                continue
            on = np.round((vol - raw.first_samp) * FS_OUT / fs0).astype(int)
            w = int(round(tr * FS_OUT))
            nv = min(len(on), Y.shape[0] + DROP)
            Ev = np.array([E[o:o + w].mean(0) if o + w <= len(E) else np.full(E.shape[1], np.nan) for o in on[:nv]])
            Ev = Ev[DROP:]
            m = min(len(Ev), len(Y))
            ok = ~np.isnan(Ev[:m]).any(1)
            np.savez_compressed(dst, eeg=np.log(Ev[:m][ok] + 1e-12).astype(np.float32), bold=Y[:m][ok], cov=cov, tr=tr)
            n += 1
        except Exception as e:  # noqa
            print("bridge failed", bold, e, flush=True)
    return sub, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data_raw")
    ap.add_argument("--out", default="data")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    os.environ.setdefault("PRISM_FSAVERAGE5", os.path.join(a.raw, "fsaverage5"))
    os.environ.setdefault("PRISM_DK_ATLAS", os.path.join(a.raw, "atlas", "atlas-desikankilliany_1mm_MNI152.nii.gz"))
    os.environ.setdefault("PRISM_DK_INFO", os.path.join(a.raw, "ahba", "atlas_regions_info.csv"))
    out = os.path.join(a.out, "bridge")
    os.makedirs(out, exist_ok=True)
    jobs = []
    for ds in ("ds002336", "ds002338"):
        root = os.path.join(a.raw, ds)
        jobs += [(d, root, out) for d in sorted(glob.glob(os.path.join(root, "sub-*")))]
    from multiprocessing import Pool
    with Pool(a.jobs) as p:
        res = p.map(subject_job, jobs)
    print(f"bridge: {sum(n for _, n in res)} runs from {sum(n > 0 for _, n in res)} subjects")


if __name__ == "__main__":
    main()
