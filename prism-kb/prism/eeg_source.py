"""
EEG -> the common 68-region Desikan-Killiany space (template source model).

Every EEG cohort (any cap, any channel count) is mapped onto the SAME 68 cortical
regions as fMRI, sMRI, DTI and the AHBA transcriptome, which is what lets cohorts
that share no subjects meet in one knowledge base.

Chain (identical for every recording; no subject MRI needed):
 1. pick scalp EEG, 1-40 Hz band-pass, resample 128 Hz, average reference,
    standard 10-05 positions (MNE built-in montage)
 2. source space: fsaverage5 white-surface vertices (20 484) with surface normals,
    DK labels from fsaverage5 aparc.annot
 3. forward model: 4-shell spherical head fitted to the montage (MNE),
    fsaverage MRI->head transform bundled with MNE; leadfield projected on the
    surface normals (fixed orientation)
 4. depth-weighted minimum-norm inverse (exponent 0.8), ad-hoc identity noise
    covariance, lambda^2 = 1/9, dSPM-like noise normalisation per region
 5. region time course = sign-flipped mean over the region's vertices
Output: (T, 68) region time series at 128 Hz, ordered like the AHBA / aparc tables.
"""
from __future__ import annotations

import os
import re
from functools import lru_cache

import numpy as np

FS_OUT = 128.0
SURF_DIR = os.environ.get("PRISM_FSAVERAGE5", "data_raw/fsaverage5")


def _mne():
    import mne
    mne.set_log_level("ERROR")
    return mne


@lru_cache(maxsize=None)
def cortex():
    """fsaverage5 vertices (m, MRI coords), normals, DK region index (0..67) per vertex."""
    import nibabel as nib
    rr, nn, reg, names = [], [], [], []
    for h in ("lh", "rh"):
        v, f = nib.freesurfer.read_geometry(os.path.join(SURF_DIR, "surf", f"{h}.white"))
        # vertex normals from face normals
        fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        vn = np.zeros_like(v)
        for k in range(3):
            np.add.at(vn, f[:, k], fn)
        vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-12
        lab, _, nm = nib.freesurfer.read_annot(os.path.join(SURF_DIR, f"{h}.aparc.annot"))
        nm = [n.decode() for n in nm]
        dk = [n for n in nm if n not in ("unknown", "corpuscallosum")]
        idx = np.full(len(v), -1)
        for j, n in enumerate(dk):
            idx[lab == nm.index(n)] = j + (0 if h == "lh" else 34)
        rr.append(v / 1000.0); nn.append(vn); reg.append(idx)
        names += [f"{'L' if h == 'lh' else 'R'}_{n}" for n in dk]
    return np.vstack(rr), np.vstack(nn), np.concatenate(reg), names


@lru_cache(maxsize=32)
def _inverse(ch_key):
    """Minimum-norm inverse operator for a given ordered tuple of channel names."""
    mne = _mne()
    chs = list(ch_key)
    info = mne.create_info(chs, 100.0, "eeg")
    info.set_montage(mne.channels.make_standard_montage("standard_1005"), match_case=False, on_missing="raise")
    rr, nn, reg, _ = cortex()
    keep = reg >= 0
    src = mne.setup_volume_source_space(pos=dict(rr=rr[keep], nn=nn[keep]), verbose=False)
    trans = os.path.join(os.path.dirname(mne.__file__), "data", "fsaverage", "fsaverage-trans.fif")
    T = mne.read_trans(trans)["trans"]
    rr_head = rr[keep] @ T[:3, :3].T + T[:3, 3]
    el = np.array([info["chs"][i]["loc"][:3] for i in range(len(chs))])
    # sphere centred on the cortex; radii chosen so the inner-skull shell (0.93 R)
    # contains every cortical source and the scalp shell reaches every electrode
    r0 = (rr_head.min(0) + rr_head.max(0)) / 2
    R = max(np.linalg.norm(el - r0, axis=1).max(), np.linalg.norm(rr_head - r0, axis=1).max() / 0.92)
    sphere = mne.make_sphere_model(r0, R, info, relative_radii=(0.93, 0.95, 0.98, 1.0),
                                   sigmas=(0.33, 1.0, 0.0042, 0.33), verbose=False)
    fwd = mne.make_forward_solution(info, trans=trans, src=src, bem=sphere, eeg=True, meg=False,
                                    mindist=0.0, verbose=False)
    G3 = fwd["sol"]["data"]                                  # (C, 3V) free orientation
    used = fwd["src"][0]["vertno"]
    nrm = nn[keep][used]
    G = np.einsum("cvk,vk->cv", G3.reshape(len(chs), -1, 3), nrm)
    G = G - G.mean(0, keepdims=True)                         # average reference
    lam2 = 1.0 / 9.0
    # depth weighting (Lin et al. 2006, exponent 0.8) against the superficial-source bias
    wdep = (np.sum(G ** 2, 0) + 1e-30) ** -0.8
    GW = G * wdep[None, :]
    GG = GW @ G.T
    K = GW.T @ np.linalg.inv(GG + lam2 * np.trace(GG) / len(GG) * np.eye(len(GG)))  # (V, C)
    vreg = reg[keep][used]
    vnrm = nrm
    # sign flip per region (align vertex normals with the region's dominant normal)
    A = np.zeros((68, len(vreg)))
    for r in range(68):
        ii = np.where(vreg == r)[0]
        if len(ii) == 0:
            continue
        u, _, _ = np.linalg.svd(vnrm[ii].T, full_matrices=False)
        sgn = np.sign(vnrm[ii] @ u[:, 0])
        sgn[sgn == 0] = 1
        A[r, ii] = sgn / len(ii)
    RK = A @ K
    # dSPM-like noise normalisation per region (white sensor noise, average reference)
    H = np.eye(len(chs)) - 1.0 / len(chs)
    return RK / (np.sqrt(np.sum((RK @ H) ** 2, 1, keepdims=True)) + 1e-30)  # (68, C)


def standard_name(ch):
    m = {c.lower(): c for c in _mne().channels.make_standard_montage("standard_1005").ch_names}
    return m.get(ch.strip().lower())


def raw_to_regions(raw, seconds=240.0, start=0.0):
    """mne Raw -> (T, 68) region time series (float32) at 128 Hz."""
    mne = _mne()
    raw = raw.copy().load_data()
    picks = [c for c, t in zip(raw.ch_names, raw.get_channel_types()) if t == "eeg"]
    ren = {c: standard_name(c) for c in picks}
    picks = [c for c in picks if ren[c] is not None and not re.match(r"^(M[12]|A[12]|TP9|TP10)$", ren[c], re.I)]
    raw.pick(picks)
    raw.rename_channels({c: ren[c] for c in picks})
    raw.filter(1.0, 40.0, verbose=False)
    raw.resample(FS_OUT, verbose=False)
    X = raw.get_data()
    X = X - X.mean(0, keepdims=True)                          # average reference
    a = int(start * FS_OUT)
    X = X[:, a:a + int(seconds * FS_OUT)] if seconds else X[:, a:]
    # robust bad-channel handling: zero-out channels with extreme log-variance
    lv = np.log(X.var(1) + 1e-30)
    z = (lv - np.median(lv)) / (1.4826 * np.median(np.abs(lv - np.median(lv))) + 1e-12)
    good = np.abs(z) < 4
    chs = tuple(np.array(raw.ch_names)[good])
    R = _inverse(chs) @ X[good]
    R = R / (np.median(R.std(1)) + 1e-30)
    return R.T.astype(np.float32)


def band_envelopes(R, bands=((4, 8), (8, 13), (13, 30)), fs=FS_OUT):
    """Hilbert amplitude envelopes per region and band: (T, 68 * n_bands)."""
    from scipy.signal import butter, hilbert, sosfiltfilt
    out = []
    for lo, hi in bands:
        sos = butter(4, [lo, hi], btype="band", fs=fs, output="sos")
        out.append(np.abs(hilbert(sosfiltfilt(sos, R, axis=0), axis=0)))
    return np.hstack(out)
