"""
Raw BOLD (any coverage) -> the common 68-region Desikan-Killiany space.

Used for the EEG-fMRI BRIDGE cohorts, whose fMRI is only available raw.
 1. T1w -> MNI152 (nilearn 2 mm template) 12-dof affine, mutual information
    (dipy; centre-of-mass -> translation -> rigid -> affine, 3 resolution levels)
 2. DK atlas (MNI152, 1 mm; shipped with imaging-transcriptomics) mapped into the
    subject's scanner space with the inverse affine.  EPI and T1w share the same
    session scanner coordinates, so atlas labels are sampled at the EPI voxel
    world coordinates directly (no slab-to-template registration needed).
 3. per run: drop 5 volumes, linear detrend, DCT high-pass (128 s), global-signal
    regression; region time course = mean of the region's voxels inside the field
    of view; regions with < 20 voxels in the FOV are flagged as NOT COVERED.
"""
from __future__ import annotations

import os

import numpy as np

ATLAS = os.environ.get("PRISM_DK_ATLAS", "data_raw/atlas/atlas-desikankilliany_1mm_MNI152.nii.gz")
INFO = os.environ.get("PRISM_DK_INFO", "data_raw/ahba/atlas_regions_info.csv")


def dk_cortical_ids():
    """Atlas label ids of the 68 cortical regions, in the AHBA/aparc order (L then R)."""
    import csv
    rows = list(csv.DictReader(open(INFO)))
    L = [int(r["id"]) for r in rows if r["structure"] == "cortex" and r["hemisphere"] == "L"]
    R = [int(r["id"]) for r in rows if r["structure"] == "cortex" and r["hemisphere"] == "R"]
    return L + R


def t1_to_mni(t1_path):
    """Return the 4x4 world->world affine mapping MNI coordinates into T1 scanner coordinates."""
    import nibabel as nib
    from dipy.align.imaffine import AffineRegistration, MutualInformationMetric, transform_centers_of_mass
    from dipy.align.transforms import AffineTransform3D, RigidTransform3D, TranslationTransform3D
    from nilearn import datasets
    tpl = datasets.load_mni152_template(resolution=2)
    static, s_aff = np.asarray(tpl.dataobj, float), tpl.affine
    t1 = nib.load(t1_path)
    moving, m_aff = np.asarray(t1.dataobj, float), t1.affine
    moving = np.clip(moving, 0, np.percentile(moving, 99.5))
    reg = AffineRegistration(metric=MutualInformationMetric(nbins=32, sampling_proportion=0.3), level_iters=[150, 60, 15],
                             sigmas=[3.0, 1.0, 0.0], factors=[4, 2, 1], verbosity=0)
    c = transform_centers_of_mass(static, s_aff, moving, m_aff)
    t = reg.optimize(static, moving, TranslationTransform3D(), None, static_grid2world=s_aff, moving_grid2world=m_aff, starting_affine=c.affine)
    r = reg.optimize(static, moving, RigidTransform3D(), None, static_grid2world=s_aff, moving_grid2world=m_aff, starting_affine=t.affine)
    a = reg.optimize(static, moving, AffineTransform3D(), None, static_grid2world=s_aff, moving_grid2world=m_aff, starting_affine=r.affine)
    # dipy: a.affine maps static(MNI) world -> moving(T1) world
    return a.affine


def labels_in_epi(epi_img, mni_to_scanner):
    """DK label (0 = none) for every EPI voxel."""
    import nibabel as nib
    from scipy.ndimage import map_coordinates
    atlas = nib.load(ATLAS)
    lab = np.asarray(atlas.dataobj)
    shp = epi_img.shape[:3]
    ijk = np.stack(np.meshgrid(*[np.arange(n) for n in shp], indexing="ij"), -1).reshape(-1, 3)
    world = ijk @ epi_img.affine[:3, :3].T + epi_img.affine[:3, 3]             # EPI scanner mm
    to_mni = np.linalg.inv(mni_to_scanner)
    mni = world @ to_mni[:3, :3].T + to_mni[:3, 3]
    vox = mni @ np.linalg.inv(atlas.affine)[:3, :3].T + np.linalg.inv(atlas.affine)[:3, 3]
    out = map_coordinates(lab, vox.T, order=0, mode="constant", cval=0)
    return out.reshape(shp).astype(int)


def _dct(n, tr, cutoff=128.0):
    k = int(np.floor(2 * n * tr / cutoff)) + 1
    t = np.arange(n)
    return np.stack([np.cos(np.pi * (t + 0.5) * j / n) for j in range(1, k)], 1) if k > 1 else np.zeros((n, 0))


def bold_to_regions(bold_path, mni_to_scanner, tr, drop=5, min_vox=20):
    """Returns (T, 68) region series and a (68,) coverage mask."""
    import nibabel as nib
    img = nib.load(bold_path)
    lab = labels_in_epi(img, mni_to_scanner)
    D = np.asarray(img.dataobj, dtype=np.float32)[..., drop:]
    T = D.shape[-1]
    mean = D.mean(-1)
    brain = mean > 0.2 * np.percentile(mean[mean > 0], 98)
    ids = dk_cortical_ids()
    Y = np.zeros((T, 68), np.float32)
    cov = np.zeros(68, bool)
    for j, rid in enumerate(ids):
        m = (lab == rid) & brain
        if m.sum() >= min_vox:
            Y[:, j] = D[m].mean(0)
            cov[j] = True
    g = D[brain].mean(0)
    X = np.column_stack([np.ones(T), np.linspace(-1, 1, T), _dct(T, tr), (g - g.mean()) / (g.std() + 1e-8)])
    Yc = Y[:, cov]
    Yc = Yc - X @ np.linalg.lstsq(X, Yc, rcond=None)[0]
    Yc = (Yc - Yc.mean(0)) / (Yc.std(0) + 1e-8)
    Y[:, cov] = Yc
    return Y, cov
