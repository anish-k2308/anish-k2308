"""Collect results/*.json into results/SUMMARY.md (cross-dataset robustness table)."""
import glob
import json
import os

import numpy as np

R = os.path.join(os.path.dirname(__file__), "..", "results")
PUBLISHED = {
    "abide": "Abraham 2017: 0.67 acc (inter-site, n=871); Heinsfeld 2018 DNN: 0.70 acc (10-fold, n=1035)",
    "ds000030_SCHZ-vs-CONTROL": "NeuroMAP/NeuroQ-Graph-X (our prior work, 5 task-fMRI + sMRI): 0.791 bAcc CV",
    "ds000030_BIPOLAR-vs-CONTROL": "NeuroMAP (prior work): 0.667 bAcc CV",
    "ds000030_ADHD-vs-CONTROL": "NeuroMAP (prior work): 0.627 bAcc CV",
}


def get(rows, name):
    for r in rows:
        if r["method"] == name:
            return r
    return None


def main():
    lines = ["# Cross-dataset results (one fixed PRISM-KB configuration)", "",
             "Balanced accuracy, mean ± SD over repeated stratified 5-fold CV (subject-level). "
             "Best non-nuisance method per row is **bold**. p = paired Wilcoxon vs PRISM-KB.", "",
             "| Task | n | Modalities | PRISM-KB | Expert + LogReg | Same front-end + RF | Same front-end + LogReg | Nuisance only | PRISM AUC | PRISM ECE | Published reference |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    gaps = []
    for f in sorted(glob.glob(os.path.join(R, "*.json"))):
        tag = os.path.basename(f)[:-5]
        if tag.startswith("demo"):
            continue
        J = json.load(open(f))
        if "rows" not in J:
            continue
        rows = J["rows"]
        p = get(rows, "PRISM-KB (full)")
        if p is None:
            continue
        cand = {n: get(rows, n) for n in ["PRISM-KB (full)", "Expert features + LogReg", "Same front-end + RandomForest",
                                          "Same front-end + LogReg"]}
        best = max((v["bacc"][0], k) for k, v in cand.items() if v)[1]
        cell = lambda n: "-" if not cand.get(n) and not get(rows, n) else (
            ("**{:.3f} ± {:.3f}**" if n == best else "{:.3f} ± {:.3f}").format(*get(rows, n)["bacc"])
            + (f" (p={get(rows, n)['p_vs_ref']:.2g})" if "p_vs_ref" in get(rows, n) else ""))
        n_sub = len(J["raw"]["PRISM-KB (full)"]) and "-"
        mods = ", ".join(J.get("features_per_modality", {}).keys())
        lines.append(f"| {tag} | {n_sub} | {mods} | {cell('PRISM-KB (full)')} | {cell('Expert features + LogReg')} | "
                     f"{cell('Same front-end + RandomForest')} | {cell('Same front-end + LogReg')} | "
                     f"{cell('Nuisance only (site/age/sex/FD)')} | {p['auc'][0]:.3f} | {p['ece'][0]:.3f} | "
                     f"{PUBLISHED.get(tag, '')} |")
        others = [v["bacc"][0] for k, v in cand.items() if v and k != "PRISM-KB (full)"]
        gaps.append(p["bacc"][0] - max(others))
    lines += ["", f"Mean gap PRISM-KB minus best competing baseline across tasks: {np.mean(gaps):+.3f} "
                  f"(min {np.min(gaps):+.3f}, max {np.max(gaps):+.3f}).", ""]
    # ablations
    lines += ["## Ablations (Δ balanced accuracy vs full model, mean over tasks)", "",
              "| Ablation | mean Δ | tasks where it hurts |", "|---|---|---|"]
    abl = {}
    for f in sorted(glob.glob(os.path.join(R, "*.json"))):
        J = json.load(open(f))
        if "rows" not in J:
            continue
        p = get(J["rows"], "PRISM-KB (full)")
        if p is None:
            continue
        for r in J["rows"]:
            if r["method"].startswith(("-", "greedy", "reward")):
                abl.setdefault(r["method"], []).append(r["bacc"][0] - p["bacc"][0])
    for k, v in abl.items():
        lines.append(f"| {k} | {np.mean(v):+.3f} | {sum(x < 0 for x in v)}/{len(v)} |")
    open(os.path.join(R, "SUMMARY.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
