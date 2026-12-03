"""
Benchmark / ablation study for PRISM-KB.

  python run_benchmark.py                                   # synthetic simulation (4 modalities)
  python run_benchmark.py --data data/ds000030 --task SCHZ,CONTROL
  python run_benchmark.py --data data/abide
  python run_benchmark.py --data data/ds003478
  add --tune for QPSO hyper-parameter tuning on inner folds (slow)

Protocol: repeated stratified 5-fold CV. Every fitted object (encoder
normalisation, equaliser, QUBO selection, KB, QPSO) sees ONLY the training fold.
Reported alongside: an expert modality-specific baseline and a NUISANCE-ONLY
baseline (site / age / sex / motion) to expose shortcut learning.
"""
from __future__ import annotations

import argparse
import json
import os
import time
import warnings

import numpy as np
from scipy.signal import welch
from scipy.stats import wilcoxon
from sklearn.covariance import ledoit_wolf
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from prism.data import load_folder, make_synthetic_cohort
from prism.optimize import qpso
from prism.pipeline import PRISMKB

warnings.filterwarnings("ignore")


def subset(data, idx):
    return {m: [data[m][i] for i in idx] for m in data}


def ece(P, y_idx, bins=10):
    conf, pred = P.max(1), P.argmax(1)
    e = 0.0
    for lo in np.linspace(0, 1, bins, endpoint=False):
        b = (conf > lo) & (conf <= lo + 1 / bins)
        if b.any():
            e += b.mean() * abs((pred[b] == y_idx[b]).mean() - conf[b].mean())
    return e


def metrics(y, P, classes):
    yi = np.searchsorted(classes, y)
    pred = P.argmax(1)
    keep = P.max(1) >= np.quantile(P.max(1), 0.2)  # 80 % coverage (selective prediction)
    out = dict(bacc=balanced_accuracy_score(yi, pred), f1=f1_score(yi, pred, average="macro"),
               ece=ece(P, yi), sel_acc80=float((pred[keep] == yi[keep]).mean()))
    try:
        out["auc"] = roc_auc_score(yi, P, multi_class="ovr") if len(classes) > 2 else roc_auc_score(yi, P[:, 1])
    except ValueError:
        out["auc"] = np.nan
    return out


# ------------------------------------------------------------------ baselines
def _tangent(x):
    S, _ = ledoit_wolf(x)
    w, V = np.linalg.eigh(S + 1e-6 * np.trace(S) / len(S) * np.eye(len(S)))
    L = (V * np.log(np.clip(w, 1e-10, None))) @ V.T
    return L[np.triu_indices(len(L))]


def expert_features(data, fs=128):
    """Modality-specific state-of-practice features: tangent-space FC (fMRI),
    Welch log-PSD 1-40 Hz (EEG), raw morphometry / genotype (static)."""
    cols = []
    for m in data:
        rows = []
        for x in data[m]:
            if x is None:
                rows.append(None)
                continue
            x = np.asarray(x, float)
            if x.ndim == 2 and "EEG" in m.upper():
                f, P = welch(x.T, fs=fs, nperseg=2 * fs)
                band = (f >= 1) & (f <= 40)
                rows.append(np.log(P[:, band][:, ::2] + 1e-12).ravel())
            elif x.ndim == 2:
                rows.append(_tangent(x))
            else:
                rows.append(x)
        d = len(next(r for r in rows if r is not None))
        cols.append(np.vstack([np.full(d, np.nan) if r is None else r for r in rows]))
    return np.hstack(cols)


def nuisance_matrix(cov):
    if not cov or not cov[0]:
        return None
    cols = []
    if "site" in cov[0]:
        sites = sorted({c["site"] for c in cov})
        if len(sites) > 1:
            cols.append(np.array([[c["site"] == s for s in sites] for c in cov], float))
    for k in ("age", "mean_fd"):
        if k in cov[0]:
            cols.append(np.array([[float(c[k]) if c[k] not in ("", "n/a") else np.nan] for c in cov]))
    if "sex" in cov[0]:
        cols.append(np.array([[c["sex"] in ("M", "1", "male")] for c in cov], float))
    return np.hstack(cols) if cols else None


def impute(Xtr, Xte):
    mu = np.nanmean(Xtr, 0)
    mu = np.where(np.isnan(mu), 0, mu)
    return np.where(np.isnan(Xtr), mu, Xtr), np.where(np.isnan(Xte), mu, Xte)


def sk_proba(clf, Xtr, ytr, Xte, classes):
    Xtr, Xte = impute(Xtr, Xte)
    clf.fit(Xtr, ytr)
    P = np.zeros((len(Xte), len(classes)))
    P[:, np.searchsorted(classes, clf.classes_)] = clf.predict_proba(Xte)
    return P


def tune_qpso(emb_tr, ytr, seed):
    """theta = (k fraction, qubo rho, qubo lambda)  maximise  mean - 0.5 std  (reward - risk)."""
    inner = StratifiedKFold(3, shuffle=True, random_state=seed)

    def J(theta):
        accs = []
        for a, b in inner.split(np.zeros(len(ytr)), ytr):
            p = PRISMKB(k_select=float(theta[0]), qubo_kwargs=dict(rho=theta[1], lam=theta[2]), seed=seed)
            p.mods_ = list(emb_tr)
            p.fit(y=ytr[a], emb={m: e[a] for m, e in emb_tr.items()})
            accs.append(balanced_accuracy_score(ytr[b], p.predict(emb={m: e[b] for m, e in emb_tr.items()})))
        return np.mean(accs) - 0.5 * np.std(accs)

    theta, _ = qpso(J, [(0.2, 1.0), (0, 2), (0, 3)], n_particles=6, iters=5, seed=seed)
    return dict(k_select=float(theta[0]), qubo_kwargs=dict(rho=theta[1], lam=theta[2]))


VARIANTS = {
    "PRISM-KB (full)": dict(),
    "- temporal/connectivity codes": dict(temporal=False),
    "- information equalisation": dict(equalize=False),
    "- QUBO selection (all feats)": dict(qubo_kwargs=dict(solver="all")),
    "greedy instead of SQA": dict(qubo_kwargs=dict(solver="greedy")),
    "cold-start SQA (no reverse annealing)": dict(qubo_kwargs=dict(solver="sqa_cold")),
    "- risk terms": dict(kb_kwargs=dict(rho=0.0), qubo_kwargs=dict(rho=0.0)),
    "reward-weighted modalities (unequal)": dict(kb_kwargs=dict(balance="reward")),
    "- reward (uniform experts)": dict(kb_kwargs=dict(use_modality_reward=False)),
    "- discriminative metric (cosine KB)": dict(kb_kwargs=dict(metric="cos")),
}


def run(data, y, cov=None, n_rep=3, tune=False, variants=VARIANTS, log=print):
    classes = np.unique(y)
    H = expert_features(data)
    N = nuisance_matrix(cov)
    res, timing = {}, {}
    for rep in range(n_rep):
        cv = StratifiedKFold(5, shuffle=True, random_state=rep)
        for fold, (tr, te) in enumerate(cv.split(np.zeros(len(y)), y)):
            dtr, dte = subset(data, tr), subset(data, te)
            cache = {}
            for name, kw in variants.items():
                kw = dict(kw)
                temporal = kw.get("temporal", True)
                if temporal not in cache:
                    p0 = PRISMKB(temporal=temporal, seed=rep)
                    p0.fit_encoders(dtr)
                    etr = p0.encode(dtr)
                    ete = p0.encode(dte)
                    cache[temporal] = (p0, etr, ete)
                    if temporal:
                        timing.setdefault("encode_ms_per_subject", []).append(1000 * sum(p0.encode_time_.values()))
                p0, etr, ete = cache[temporal]
                if tune and name == "PRISM-KB (full)":
                    kw.update(tune_qpso(etr, y[tr], seed=rep))
                    log(f"    QPSO-tuned: {kw}")
                p = PRISMKB(seed=rep, **kw)
                p.encoders_, p.mods_ = p0.encoders_, p0.mods_
                t = time.perf_counter()
                p.fit(y=y[tr], emb=etr)
                fit_t = time.perf_counter() - t
                m = metrics(y[te], p.predict_proba(emb=ete), classes)
                m["fit_s"], m["n_feats"] = fit_t, int(p.mask_.sum())
                res.setdefault(name, []).append(m)
                if name == "PRISM-KB (full)":
                    kb = p.knowledge_base()
                    timing.setdefault("modality_weights", []).append(kb["modality_weights"])
                    timing.setdefault("features_per_modality", []).append(kb["features_per_modality"])
                    Ztr, Zte = p._equalize_transform(etr), p._equalize_transform(ete)
                    for bname, clf in [("Same front-end + LogReg", LogisticRegression(C=0.05, max_iter=3000)),
                                       ("Same front-end + SVM-RBF", SVC(probability=True, random_state=rep)),
                                       ("Same front-end + RandomForest", RandomForestClassifier(500, random_state=rep))]:
                        res.setdefault(bname, []).append(metrics(y[te], sk_proba(clf, Ztr, y[tr], Zte, classes), classes))
            for bname, clf in [("Expert features + LogReg", make_pipeline(StandardScaler(), LogisticRegression(C=0.01, max_iter=3000))),
                               ("Expert features + SVM-RBF", make_pipeline(StandardScaler(), SVC(probability=True, random_state=rep)))]:
                res.setdefault(bname, []).append(metrics(y[te], sk_proba(clf, H[tr], y[tr], H[te], classes), classes))
            if N is not None:
                res.setdefault("Nuisance only (site/age/sex/FD)", []).append(metrics(
                    y[te], sk_proba(make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)),
                                    N[tr], y[tr], N[te], classes), classes))
            log(f"  rep {rep} fold {fold}: PRISM bacc={res['PRISM-KB (full)'][-1]['bacc']:.3f}  "
                f"expert+LR={res['Expert features + LogReg'][-1]['bacc']:.3f}")
    return res, timing


def summarise(res, ref="PRISM-KB (full)"):
    rows = []
    a = np.array([r["bacc"] for r in res[ref]])
    for name, rs in res.items():
        row = {"method": name}
        for k in ["bacc", "f1", "auc", "ece", "sel_acc80"]:
            v = np.array([r[k] for r in rs], float)
            row[k] = (float(np.nanmean(v)), float(np.nanstd(v)))
        b = np.array([r["bacc"] for r in rs])
        if name != ref and len(b) == len(a):
            try:
                row["p_vs_ref"] = float(wilcoxon(a, b).pvalue)
            except ValueError:
                row["p_vs_ref"] = 1.0
        if "n_feats" in rs[0]:
            row["n_feats"] = float(np.mean([r["n_feats"] for r in rs]))
            row["fit_s"] = float(np.mean([r["fit_s"] for r in rs]))
        rows.append(row)
    return rows


def to_markdown(rows, title):
    out = [f"### {title}", "",
           "| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |",
           "|---|---|---|---|---|---|---|---|"]
    f = lambda t: f"{t[0]:.3f} ± {t[1]:.3f}"
    for r in rows:
        out.append(f"| {r['method']} | {f(r['bacc'])} | {f(r['f1'])} | {f(r['auc'])} | {f(r['ece'])} | "
                   f"{f(r['sel_acc80'])} | {int(r['n_feats']) if 'n_feats' in r else '-'} | "
                   f"{format(r['p_vs_ref'], '.3g') if 'p_vs_ref' in r else '-'} |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data")
    ap.add_argument("--task", help="comma-separated labels to keep, e.g. SCHZ,CONTROL")
    ap.add_argument("--modalities", help="comma-separated subset of modalities")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--fast", action="store_true", help="only full model + baselines (no ablations)")
    ap.add_argument("--n_per_class", type=int, default=60)
    ap.add_argument("--effect", type=float, default=2.0)
    ap.add_argument("--missing", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="results")
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    cov = None
    if args.data:
        data, y, _, cov = load_folder(args.data)
        tag = args.tag or os.path.basename(args.data.rstrip("/"))
        keep = np.ones(len(y), bool)
        if args.task:
            keep &= np.isin(y, args.task.split(","))
            tag += "_" + "-vs-".join(args.task.split(","))
        if args.modalities:
            data = {m: data[m] for m in args.modalities.split(",")}
            tag += "_" + "+".join(data)
        keep &= np.array([any(data[m][i] is not None for m in data) for i in range(len(y))])
        idx = np.where(keep)[0]
        data, y, cov = subset(data, idx), y[idx], [cov[i] for i in idx]
    else:
        data, y = make_synthetic_cohort(args.n_per_class, effect=args.effect, missing_rate=args.missing, seed=args.seed)
        tag = args.tag or f"synthetic_eff{args.effect}_miss{args.missing}_seed{args.seed}"
    print(f"[{tag}] n={len(y)} classes={dict(zip(*np.unique(y, return_counts=True)))} modalities={list(data)}")
    t = time.time()
    variants = {"PRISM-KB (full)": {}} if args.fast else VARIANTS
    res, timing = run(data, y, cov, n_rep=args.reps, tune=args.tune, variants=variants)
    rows = summarise(res)
    md = to_markdown(rows, f"{tag}  ({args.reps}x5-fold CV, n={len(y)})")
    mw = {m: float(np.mean([d[m] for d in timing["modality_weights"]])) for m in timing["modality_weights"][0]}
    fpm = {m: float(np.mean([d[m] for d in timing["features_per_modality"]])) for m in timing["features_per_modality"][0]}
    md += (f"\n\nEncoding time (all modalities): {np.mean(timing['encode_ms_per_subject']):.1f} ms/subject. "
           f"Mean KB modality weights: {', '.join(f'{k}={v:.2f}' for k, v in mw.items())}. "
           f"Mean selected features per modality: {', '.join(f'{k}={v:.1f}' for k, v in fpm.items())}. "
           f"Wall time {time.time() - t:.0f}s.\n")
    print(md)
    with open(os.path.join(args.out, f"{tag}.md"), "w") as fh:
        fh.write(md)
    with open(os.path.join(args.out, f"{tag}.json"), "w") as fh:
        json.dump({"rows": rows, "raw": res, "modality_weights": mw, "features_per_modality": fpm}, fh, indent=1, default=float)


if __name__ == "__main__":
    main()
