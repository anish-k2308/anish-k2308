"""
One knowledge base across cohorts that share NO subjects and NO modality
(psychosis spectrum):
    CNP  (ds000030)   SCHZ / CONTROL      fMRI, sMRI, DTI, gene
    FEP  (ds003944/7) PSYCHOSIS / CONTROL EEG
Labels are harmonised to PSY / HC.  All modalities live in the same 68-region
DK space; the KB holds one expert per modality, and each subject is scored by
the experts of the modalities it has (product of experts with abstention).

Reported (repeated 5-fold, stratified by cohort x label):
  * pooled KB: bAcc overall and per cohort
  * cohort-specific KBs (each trained on its own cohort only), per cohort
  * cohort-only shortcut baseline (label predicted from cohort membership)
  * cross-modal regional signature consistency: spatial correlation between
    the PSY-vs-HC regional effect maps of each pair of modalities (68 regions),
    with a spin-free permutation null (region labels permuted, 5000x).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import warnings

import numpy as np
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold

from prism.data import load_folder
from prism.pipeline import PRISMKB

warnings.filterwarnings("ignore")
REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 3

cohorts = {}
d, y, ids, _ = load_folder("data/ds000030")
k = np.isin(y, ["SCHZ", "CONTROL"])
cohorts["CNP"] = ({m: [d[m][i] for i in np.where(k)[0]] for m in d}, np.where(y[k] == "CONTROL", "HC", "PSY"))
d, y, ids, _ = load_folder("data/fep")
cohorts["FEP"] = (d, np.where(y == "CONTROL", "HC", "PSY"))

mods = sorted({m for c in cohorts.values() for m in c[0]})
data = {m: [] for m in mods}
Y, C = [], []
for name, (dd, yy) in cohorts.items():
    n = len(yy)
    for m in mods:
        data[m] += dd[m] if m in dd else [None] * n
    Y += list(yy)
    C += [name] * n
Y, C = np.array(Y), np.array(C)
print({c: dict(zip(*np.unique(Y[C == c], return_counts=True))) for c in cohorts})


def sub(dd, idx):
    return {m: [dd[m][i] for i in idx] for m in dd}


res = {"pooled": [], "pooled_CNP": [], "pooled_FEP": [], "own_CNP": [], "own_FEP": [], "cohort_only": []}
for rep in range(REPS):
    cv = StratifiedKFold(5, shuffle=True, random_state=rep)
    strat = np.char.add(C, Y)
    for tr, te in cv.split(np.zeros(len(Y)), strat):
        p = PRISMKB(seed=rep).fit(sub(data, tr), Y[tr])
        pred = p.predict(sub(data, te))
        res["pooled"].append(balanced_accuracy_score(Y[te], pred))
        for c in cohorts:
            mt = C[te] == c
            res[f"pooled_{c}"].append(balanced_accuracy_score(Y[te][mt], pred[mt]))
            trc, tec = tr[C[tr] == c], te[C[te] == c]
            cm = [m for m in mods if any(data[m][i] is not None for i in trc)]
            q = PRISMKB(seed=rep).fit({m: [data[m][i] for i in trc] for m in cm}, Y[trc])
            res[f"own_{c}"].append(balanced_accuracy_score(Y[tec], q.predict({m: [data[m][i] for i in tec] for m in cm})))
        # shortcut: majority label of the subject's cohort in the training folds
        maj = {c: max(set(Y[tr][C[tr] == c]), key=list(Y[tr][C[tr] == c]).count) for c in cohorts}
        res["cohort_only"].append(balanced_accuracy_score(Y[te], [maj[c] for c in C[te]]))
        print({k: round(v[-1], 3) for k, v in res.items()}, flush=True)

# ------------------------------------------------ regional signature consistency
def regional_map(m):
    """PSY-vs-HC Cohen's d per region of a regional summary of modality m."""
    idx = [i for i in range(len(Y)) if data[m][i] is not None]
    vals = []
    for i in idx:
        x = np.asarray(data[m][i], float)
        if x.ndim == 2 and x.shape[1] == 68:          # time series: nodal strength of |FC|
            Cc = np.corrcoef(x.T)
            np.fill_diagonal(Cc, 0)
            v = np.abs(np.nan_to_num(Cc)).mean(0) if m != "EEG" else np.log(x.var(0) + 1e-12)
        elif x.ndim == 1 and m == "sMRI":
            v = np.concatenate([x[:102].reshape(34, 3)[:, 2], x[102:204].reshape(34, 3)[:, 2]])  # thickness, L then R
        else:
            return None
        vals.append(v)
    V, yy = np.array(vals), Y[idx]
    a, b = V[yy == "PSY"], V[yy == "HC"]
    return (a.mean(0) - b.mean(0)) / np.sqrt((a.var(0) + b.var(0)) / 2 + 1e-12)


maps = {m: regional_map(m) for m in mods}
maps = {m: v for m, v in maps.items() if v is not None}
rng = np.random.default_rng(0)
cons = []
ms = sorted(maps)
for i, a in enumerate(ms):
    for b in ms[i + 1:]:
        r = np.corrcoef(maps[a], maps[b])[0, 1]
        null = np.array([np.corrcoef(maps[a], rng.permutation(maps[b]))[0, 1] for _ in range(5000)])
        cons.append((a, b, float(r), float((np.abs(null) >= abs(r)).mean())))

f = lambda v: f"{np.mean(v):.3f} ± {np.std(v):.3f}"
out = ["# Cross-cohort knowledge base (psychosis spectrum)", "",
       "CNP (fMRI, sMRI, DTI, gene; SCHZ vs CONTROL) + FEP (EEG; first-episode psychosis vs CONTROL), "
       "no shared subjects, no shared modality.", "",
       f"| Model | bAcc ({REPS}x5-fold) |", "|---|---|",
       f"| Pooled KB, all subjects | {f(res['pooled'])} |",
       f"| Pooled KB, CNP subjects | {f(res['pooled_CNP'])} |",
       f"| CNP-only KB, CNP subjects | {f(res['own_CNP'])} |",
       f"| Pooled KB, FEP subjects | {f(res['pooled_FEP'])} |",
       f"| FEP-only KB, FEP subjects | {f(res['own_FEP'])} |",
       f"| Cohort-membership shortcut | {f(res['cohort_only'])} |", "",
       "## Cross-modal regional signature consistency (PSY vs HC Cohen's d over 68 DK regions)", "",
       "| modality A | modality B | spatial r | permutation p |", "|---|---|---|---|"]
out += [f"| {a} | {b} | {r:.3f} | {p:.3f} |" for a, b, r, p in cons]
open("results/pooled_psychosis.md", "w").write("\n".join(out) + "\n")
json.dump({"res": res, "consistency": cons}, open("results/pooled_psychosis.json", "w"))
print("\n".join(out))
