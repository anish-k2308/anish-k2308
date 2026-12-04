"""
Fit the final PRISM-KB model on ALL subjects of each task and save it to models/<task>.pkl.

Load and use:
    import joblib
    from prism.data import load_folder
    m = joblib.load("models/ds000030_SCHZ-vs-CONTROL.pkl")
    data, y, ids, cov = load_folder("data/ds000030")     # same layout: <modality>/<subject>.npy
    m.predict(data); m.predict_proba(data); m.explain(data, index=0)

Any modality may be missing for a subject (None); the knowledge base scores it with the
modalities it has.  Models are trained on the data listed below; their accuracy on new
data is the cross-validated estimate in results/, not higher.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import warnings

import joblib
import numpy as np

from prism.data import load_folder, make_synthetic_cohort
from prism.pipeline import PRISMKB

warnings.filterwarnings("ignore")
TASKS = {
    "abide_ASD-vs-TC": ("data/abide", None),
    "ds000030_SCHZ-vs-CONTROL": ("data/ds000030", ["SCHZ", "CONTROL"]),
    "ds000030_BIPOLAR-vs-CONTROL": ("data/ds000030", ["BIPOLAR", "CONTROL"]),
    "ds000030_ADHD-vs-CONTROL": ("data/ds000030", ["ADHD", "CONTROL"]),
    "ds000030_4class": ("data/ds000030", None),
    "ds003478_depression-EEG": ("data/ds003478", None),
    "fep_psychosis-EEG": ("data/fep", None),
}
os.makedirs("models", exist_ok=True)
only = sys.argv[1:] or list(TASKS) + ["synthetic"]
for name in only:
    if name == "synthetic":
        data, y = make_synthetic_cohort(60, effect=2.0, seed=42)
    else:
        root, keep = TASKS[name]
        data, y, ids, cov = load_folder(root)
        if keep:
            idx = np.where(np.isin(y, keep))[0]
            data, y = {m: [data[m][i] for i in idx] for m in data}, y[idx]
    model = PRISMKB(seed=0).fit(data, y)
    path = f"models/{name}.pkl"
    joblib.dump(model, path, compress=3)
    print(f"{name}: n={len(y)} classes={sorted(set(y))} modalities={model.mods_} "
          f"features={int(model.mask_.sum())} -> {path} ({os.path.getsize(path) / 1e6:.1f} MB)", flush=True)
