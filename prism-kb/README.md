# PRISM-KB

**P**hysics-inspired **R**eward–risk **I**nformation-equalised **S**tatic–temporal **M**ultimodal **K**nowledge **B**ase for psychiatric disorder classification and reasoning.

The pipeline is a single one with one fixed configuration. It takes **EEG, fMRI** (temporal) and **sMRI, DTI, gene** (static) data. It maps every modality to a common, **equal-size, equal-weight** knowledge base, then **classifies** and **explains** with it. It is meant to keep its performance when the disorder or dataset changes.

```
 raw modality m (T x C time series, or C-vector = the T=1 case)
   │
   ├─ 1. Unified Static-Temporal Dynamical Encoder      (training-free)
   │      Takens delay/velocity embedding
   │      ├ first moment + orthogonal-RFF kernel mean embedding  (distribution / static code)
   │      ├ finite-rank Koopman operator (EDMD) spectrum          (dynamics / temporal code)
   │      └ Riemannian log-Euclidean Ledoit-Wolf connectivity    (second-order code)
   │      at 2 temporal scales; for static data the temporal parts vanish exactly
   │
   ├─ 2. Information Equaliser        every modality -> exactly d=32 dims, whitened
   │                                  (equal size, equal entropy budget)
   │
   ├─ 3. Reward-Risk-Penalty QUBO     reward = bootstrap effect size, risk = its instability,
   │      + Simulated Quantum Annealing  penalty = redundancy + cardinality + HARD modality balance
   │                                  -> removes redundant (cross-modal) features,
   │                                     same #features from every modality
   │
   └─ 4. Energy-based Associative Knowledge Base  (modern Hopfield memory)
          experts = {each modality, joint} x {training-free cosine, learned shrinkage-LDA}
          product of experts, EQUAL total weight per modality (Hedge reward only picks geometry inside a modality)
          missing modalities masked natively
          decision = -free energy - rho * risk(dispersion, cross-modal disagreement) - log(clinical cost)
          abstention, case retrieval, modality votes, feature evidence, Hopfield "disorder concepts"
```

Optional: **QPSO** (quantum-behaved particle swarm) tunes (k, ρ, λ) on inner folds with a reward − risk objective.

## Quick start

```bash
pip install numpy scipy scikit-learn mne nibabel dipy pandas
```

```bash
python scripts/download_data.py --root data_raw
```

```bash
python scripts/prepare_data.py --raw data_raw --out data
```

```bash
python demo_reasoning.py --data data/ds000030 --task SCHZ,CONTROL
```

```bash
scripts/run_all.sh
```

The download fetches about 20 GB of public data and needs no login. `demo_reasoning.py` fits the model and prints the knowledge base plus case-level reasoning. `run_all.sh` runs the full study on every dataset and disorder.

Use your own data in this layout:

```
data/<name>/labels.csv              subject_id,label[,site,age,sex,mean_fd]
data/<name>/<modality>/<id>.npy     (T, C) time series or (C,) vector; missing files = missing modality
```

## Datasets downloaded by `scripts/download_data.py`

| Cohort | Labels | Modalities produced |
|---|---|---|
| ABIDE-I Preprocessed (fcp-indi S3) | ASD / TC (n = 1 027) | fMRI CC200 time series · sMRI FreeSurfer · gene* |
| UCLA CNP, OpenNeuro ds000030 | HC / SCZ / BP / ADHD (n = 261) | fMRI (fMRIPrep → DK68) · sMRI · **DTI** (raw DWI → tensor → FA/MD/AD/RD histograms) · gene* |
| OpenNeuro ds003478 | high vs low BDI (n = 121) | **EEG** 64-ch resting |
| Allen Human Brain Atlas (DK-parcellated, from the `imaging-transcriptomics` wheel) | none | gene expression reference (68 regions × 15 633 genes) |
| Simulation (`prism/data.py`) | HC / SCZ / BD / MDD | EEG, fMRI, sMRI, **genotype** with known ground truth |

\* *Gene modality on real data is imaging-transcriptomic.* It is the per-subject spatial correlation between the subject's thickness / FC-hub map and each gene's AHBA expression map. It is **not** a genotype. Individual genotypes with psychiatric labels are controlled-access (dbGaP / PGC / UK Biobank), so they cannot be downloaded openly. If you obtain them, drop PRS or SNP vectors into `data/<cohort>/gene/`; nothing else changes.

## Results

See [`results/SUMMARY.md`](results/SUMMARY.md) for the cross-dataset table. Each `results/<task>.md` has the full ablation and baseline table with Wilcoxon tests. The paper draft is in [`paper/paper.md`](paper/paper.md).

## Honest limitations

- **SOTA comparisons** use the same subject-level CV against re-implemented expert pipelines on identical folds. Published numbers from other protocols (different subsets, site-wise CV, window-level splits) are not directly comparable. Many published "> 90 %" psychiatric results come from leaky splits.
- **Site and nuisance confounds** are reported as an explicit nuisance-only baseline. In CNP, scanner, age, sex and motion alone are already strongly predictive of schizophrenia. A leave-site-out evaluation on ABIDE is the next step for a journal submission.
- **The "quantum" parts** (simulated quantum annealing, QPSO) are classical simulations inspired by quantum physics. The ablation "greedy instead of SQA" shows how much the annealer itself contributes. Report it honestly in the paper.
- **DTI features** are whole-brain diffusion histograms, which need no registration, rather than tract-wise values.
