"""
Validate cross-modal bridging honestly.

A. EEG <-> BOLD on the simultaneous EEG-fMRI bridge cohort (data/bridge):
   A1 time level: HRF-coupled translator, leave-one-subject-out, per-run mean
      regional Pearson r vs a circular-shift null.
   A2 subject level: alpha-envelope FC -> BOLD FC; does EEG add subject-specific
      information beyond the group-mean BOLD connectome (LOSO)?
B. Subject-level translators among fMRI / sMRI / DTI / gene on CNP (ds000030):
   5-fold CV; encoders + equalisers + ridge fitted on training folds only.
   Reports cross-fitted R^2 of the translated embedding and DIAGNOSTIC TRANSFER:
   a classifier trained on the real target embedding (train folds) applied to
   the translated target embedding of held-out subjects (SCHZ vs CONTROL bAcc).
Writes results/bridge_validation.md
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import warnings

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold

from prism.bridge import RidgeTranslator, load_bridge, loso_validate
from prism.data import load_folder
from prism.equalize import InformationEqualizer
from prism.pipeline import PRISMKB

warnings.filterwarnings("ignore")
out = ["# Cross-modal bridge validation", ""]

# ---------------------------------------------------------------- A
runs = load_bridge("data/bridge")
subs = sorted({r["subject"] for r in runs})
out += [f"## A. EEG <-> BOLD (simultaneous EEG-fMRI, {len(subs)} subjects, {len(runs)} runs, OpenNeuro ds002336/ds002338)", ""]
out += ["| ridge lambda | LOSO mean r (EEG->BOLD) | circular-shift null r | runs with r > null |", "|---|---|---|---|"]
for lam in (0.1, 1.0, 10.0):
    rs, null = loso_validate(runs, lam)
    out.append(f"| {lam} | {rs.mean():.4f} ± {rs.std():.4f} | {null.mean():.4f} | {(rs > null).mean():.0%} |")

iu = np.triu_indices(68, 1)


def fc(a):
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.arctanh(np.clip(np.nan_to_num(np.corrcoef(a.T)), -0.99, 0.99))[iu]


E, B, M = {}, {}, {}
for s in subs:
    rr = [r for r in runs if r["subject"] == s]
    m = np.all([r["cov"] for r in rr], 0)
    E[s] = np.mean([fc(r["eeg"][:, 68:136]) for r in rr], 0)
    B[s] = np.mean([fc(r["bold"]) for r in rr], 0)
    M[s] = (m[:, None] & m[None])[iu]
within = [np.corrcoef(E[s][M[s]], B[s][M[s]])[0, 1] for s in subs]
pt, pg = [], []
for s in subs:
    o = [t for t in subs if t != s]
    k = M[s] & np.all([M[t] for t in o], 0)
    G = np.mean([B[t] for t in o], 0)
    X = np.concatenate([np.c_[E[t][k], G[k], np.ones(k.sum())] for t in o])
    w = np.linalg.lstsq(X, np.concatenate([B[t][k] for t in o]), rcond=None)[0]
    pt.append(np.corrcoef(np.c_[E[s][k], G[k], np.ones(k.sum())] @ w, B[s][k])[0, 1])
    pg.append(np.corrcoef(G[k], B[s][k])[0, 1])
out += ["", f"Subject level: alpha-envelope FC vs BOLD FC, within-subject edge correlation r = "
        f"{np.mean(within):.3f} ± {np.std(within):.3f} (shared spatial structure).",
        f"LOSO prediction of a subject's BOLD connectome: EEG-translated r = {np.mean(pt):.3f}, "
        f"group-mean template r = {np.mean(pg):.3f} (difference {np.mean(pt) - np.mean(pg):+.4f}).", ""]

# ---------------------------------------------------------------- B
data, y, ids, cov = load_folder("data/ds000030")
keep = np.isin(y, ["SCHZ", "CONTROL"])
mods = ["fMRI", "sMRI", "DTI", "gene"]
avail = np.array([all(data[m][i] is not None for m in mods) for i in range(len(y))]) & keep
idx = np.where(avail)[0]
D = {m: [data[m][i] for i in idx] for m in mods}
yy = y[idx]
out += [f"## B. Subject-level translators on CNP (ds000030, SCHZ vs CONTROL, n = {len(idx)} with all four modalities)", "",
        "Gene = imaging-transcriptomic profile computed FROM the subject's sMRI/fMRI maps, so translations into/out of gene "
        "partly reflect that construction.", "",
        "| source -> target | cross-fitted R^2 | bAcc real target | bAcc translated target | bAcc source alone |",
        "|---|---|---|---|---|"]
res = {}
for rep in range(2):
    cv = StratifiedKFold(5, shuffle=True, random_state=rep)
    for tr, te in cv.split(np.zeros(len(yy)), yy):
        p = PRISMKB(seed=rep)
        p.fit_encoders({m: [D[m][i] for i in tr] for m in mods})
        etr = p.encode({m: [D[m][i] for i in tr] for m in mods})
        ete = p.encode({m: [D[m][i] for i in te] for m in mods})
        Z = {}
        for m in mods:
            eq = InformationEqualizer(32).fit(etr[m])
            Z[m] = (eq.transform(etr[m]), eq.transform(ete[m]))
        clf = lambda: LogisticRegression(C=0.05, class_weight="balanced", max_iter=3000)
        for s in mods:
            for t in mods:
                if s == t:
                    continue
                rt = RidgeTranslator(seed=rep).fit(Z[s][0], Z[t][0])
                P = rt.predict(Z[s][1])
                r2 = 1 - ((P - Z[t][1]) ** 2).sum(0).sum() / ((Z[t][1] - Z[t][0].mean(0)) ** 2).sum()
                c = clf().fit(Z[t][0], yy[tr])
                b_real = balanced_accuracy_score(yy[te], c.predict(Z[t][1]))
                b_tr = balanced_accuracy_score(yy[te], c.predict(P))
                b_src = balanced_accuracy_score(yy[te], clf().fit(Z[s][0], yy[tr]).predict(Z[s][1]))
                res.setdefault((s, t), []).append((r2, b_real, b_tr, b_src))
for (s, t), v in res.items():
    v = np.array(v)
    out.append(f"| {s} -> {t} | {v[:, 0].mean():.3f} | {v[:, 1].mean():.3f} | {v[:, 2].mean():.3f} | {v[:, 3].mean():.3f} |")

os.makedirs("results", exist_ok=True)
open("results/bridge_validation.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
