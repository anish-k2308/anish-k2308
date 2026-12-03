"""
Fit PRISM-KB once and show (1) the exported knowledge base and (2) case-level reasoning.

  python demo_reasoning.py                                 # synthetic 4-modality cohort
  python demo_reasoning.py --data data/ds000030 --task SCHZ,CONTROL
"""
import argparse
import json
import os

import numpy as np
from sklearn.model_selection import train_test_split

from prism.data import load_folder, make_synthetic_cohort
from prism.pipeline import PRISMKB


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data")
    ap.add_argument("--task")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    if a.data:
        data, y, ids, _ = load_folder(a.data)
        keep = np.isin(y, a.task.split(",")) if a.task else np.ones(len(y), bool)
        idx = np.where(keep)[0]
        data, y, ids = {m: [data[m][i] for i in idx] for m in data}, y[idx], [ids[i] for i in idx]
    else:
        data, y = make_synthetic_cohort(60, effect=2.0, missing_rate=0.1, seed=7)
        ids = [f"S{i:03d}" for i in range(len(y))]
    tr, te = train_test_split(np.arange(len(y)), test_size=0.2, stratify=y, random_state=0)
    sub = lambda I: {m: [data[m][i] for i in I] for m in data}
    model = PRISMKB(seed=0).fit(sub(tr), y[tr])
    kb = model.knowledge_base()
    kb.pop("concepts")
    print("=== Knowledge base summary ===")
    print(json.dumps({k: v for k, v in kb.items() if k not in ("feature_reward", "feature_risk", "selected_features")},
                     indent=1))
    pred = model.predict(sub(te))
    print(f"\nHeld-out balanced accuracy: {np.mean([np.mean(pred[y[te] == c] == c) for c in np.unique(y)]):.3f}")
    print("\n=== Case-level reasoning (first 3 held-out subjects) ===")
    exps = []
    for j in range(3):
        e = model.explain(sub(te), index=j, case_ids=[ids[i] for i in tr])
        print(f"\n[{ids[te[j]]}] true={y[te[j]]}\n  {e.text}")
        print("  modality evidence (−free energy per class):",
              {m: {c: round(v, 3) for c, v in d.items()} for m, d in e.modality_evidence.items()})
        exps.append(e.__dict__ | {"subject": ids[te[j]], "true": str(y[te[j]])})
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "demo_reasoning.json"), "w") as fh:
        json.dump({"knowledge_base": model.knowledge_base(), "explanations": exps}, fh, indent=1, default=str)


if __name__ == "__main__":
    main()
