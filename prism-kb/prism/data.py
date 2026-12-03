"""
Data access.

1. `make_synthetic_cohort` -- a ground-truth multimodal psychiatric cohort
   (EEG, rs-fMRI, sMRI, genotype) with KNOWN disorder signatures that are partly
   shared across modalities (redundant) and partly modality-specific
   (complementary), plus optional missing modalities.  Used for unit testing,
   ablations and the simulation study in the paper.  It is NOT real data.

2. `load_folder` -- the format for real open datasets.  Lay out

       root/labels.csv                 subject_id,label
       root/<modality>/<subject_id>.npy  (T x C) time series  or  (C,) static vector

   Any modality may be missing for any subject.  See README for how to produce
   this layout from the public datasets listed there.
"""
from __future__ import annotations

import csv
import os

import numpy as np
from scipy.signal import lfilter

CLASSES = ["HC", "SCZ", "BD", "MDD"]


def _ar2(n_ch, T, freq, fs, r, amp, rng):
    w = 2 * np.pi * freq / fs
    a = [1, -2 * r * np.cos(w), r * r]
    e = rng.standard_normal((n_ch, T + 200))
    x = lfilter([1], a, e, axis=1)[:, 200:]
    x /= x.std(1, keepdims=True) + 1e-12
    return x * amp[:, None]


def make_synthetic_cohort(n_per_class=60, effect=0.6, missing_rate=0.0, seed=0,
                          eeg_ch=16, eeg_T=512, fmri_roi=30, fmri_T=150,
                          n_regions=68, n_snps=300):
    rng = np.random.default_rng(seed)
    K = len(CLASSES)
    L = 6                                   # latent disorder factors
    centers = rng.standard_normal((K, L)) * effect
    centers[0] = 0.0                         # HC at origin
    y = np.repeat(np.arange(K), n_per_class)
    n = len(y)
    lat = centers[y] + rng.standard_normal((n, L))
    # factor ownership: 0,1 shared by all; 2 EEG+fMRI; 3 fMRI; 4 sMRI; 5 gene
    data = {"EEG": [], "fMRI": [], "sMRI": [], "gene": []}
    # --- EEG: alpha/theta/gamma power + inter-channel coupling, driven by latents
    mix = np.eye(eeg_ch) + 0.3 * rng.standard_normal((eeg_ch, eeg_ch)) / np.sqrt(eeg_ch)
    topo = rng.standard_normal((3, eeg_ch))
    fs = 128
    for i in range(n):
        f = lat[i]
        a_alpha = np.exp(0.25 * (f[0] - f[2]) + 0.15 * topo[0])
        a_theta = np.exp(0.25 * (f[1] + f[2]) * 0.8 + 0.15 * topo[1])
        a_gamma = np.exp(-0.2 * f[0] + 0.15 * topo[2]) * 0.5
        x = (_ar2(eeg_ch, eeg_T, 10.0, fs, 0.97, a_alpha, rng)
             + _ar2(eeg_ch, eeg_T, 6.0, fs, 0.95, a_theta, rng)
             + _ar2(eeg_ch, eeg_T, 40.0, fs, 0.9, a_gamma, rng)
             + 0.8 * rng.standard_normal((eeg_ch, eeg_T)))
        coup = 1 + 0.2 * np.tanh(f[2])
        data["EEG"].append(((mix * coup) @ x).T)
    # --- fMRI: 4 networks, ROI loadings; disorder changes within/between coupling + persistence
    net = np.repeat(np.arange(4), int(np.ceil(fmri_roi / 4)))[:fmri_roi]
    for i in range(n):
        f = lat[i]
        phi = np.clip(0.6 + 0.08 * np.array([f[3], f[0], f[2], f[1]]), 0.1, 0.95)
        N = np.zeros((fmri_T, 4))
        for t in range(1, fmri_T):
            N[t] = phi * N[t - 1] + rng.standard_normal(4)
        cross = 0.25 * np.tanh(f[3] - f[1])
        N[:, 1] += cross * N[:, 0]           # DMN <-> salience coupling
        load = 1.0 + 0.2 * np.tanh(f[np.array([0, 2, 3, 1])])[net]
        X = N[:, net] * load + 1.0 * rng.standard_normal((fmri_T, fmri_roi))
        data["fMRI"].append(X)
    # --- sMRI: regional thickness
    patt = rng.standard_normal((L, n_regions)) * np.array([0.5, 0.4, 0, 0, 0.7, 0])[:, None]
    base = 2.5 + 0.1 * rng.standard_normal(n_regions)
    for i in range(n):
        data["sMRI"].append(base + 0.12 * lat[i] @ patt + 0.15 * rng.standard_normal(n_regions))
    # --- gene: genotypes 0/1/2, polygenic effects of factors 1 and 5
    maf = rng.uniform(0.1, 0.5, n_snps)
    causal = rng.choice(n_snps, 40, replace=False)
    beta = np.zeros((L, n_snps))
    beta[1, causal[:20]] = rng.normal(0, 0.35, 20)
    beta[5, causal[20:]] = rng.normal(0, 0.45, 20)
    for i in range(n):
        logit = np.log(maf / (1 - maf)) + lat[i] @ beta
        p = 1 / (1 + np.exp(-logit))
        data["gene"].append(rng.binomial(2, p).astype(float))
    # --- missingness
    if missing_rate > 0:
        mods = list(data)
        for i in range(n):
            drop = rng.random(len(mods)) < missing_rate
            if drop.all():  # keep at least one modality per subject
                drop[rng.integers(len(mods))] = False
            for m, d in zip(mods, drop):
                if d:
                    data[m][i] = None
    labels = np.array([CLASSES[k] for k in y])
    return data, labels


def load_folder(root):
    ids, labels, cov = [], [], []
    with open(os.path.join(root, "labels.csv")) as fh:
        for row in csv.DictReader(fh):
            ids.append(row["subject_id"])
            labels.append(row["label"])
            cov.append({k: v for k, v in row.items() if k not in ("subject_id", "label")})
    mods = sorted(d for d in os.listdir(root)
                  if os.path.isdir(os.path.join(root, d)) and not d.startswith(("_", ".")))
    data = {}
    for m in mods:
        data[m] = []
        for s in ids:
            p = os.path.join(root, m, f"{s}.npy")
            data[m].append(np.load(p, allow_pickle=False) if os.path.exists(p) else None)
    return data, np.array(labels), ids, cov
