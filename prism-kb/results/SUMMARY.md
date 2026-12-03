# Cross-dataset results (one fixed PRISM-KB configuration)

Balanced accuracy, mean ± SD over repeated stratified 5-fold CV (subject-level). Best non-nuisance method per row is **bold**. p = paired Wilcoxon vs PRISM-KB.

| Task | n | Modalities | PRISM-KB | Expert + LogReg | Same front-end + RF | Same front-end + LogReg | Nuisance only | PRISM AUC | PRISM ECE | Published reference |
|---|---|---|---|---|---|---|---|---|---|---|
| abide | - | fMRI, gene, sMRI | 0.674 ± 0.030 | **0.717 ± 0.027** (p=0.002) | 0.641 ± 0.027 (p=0.0039) | 0.631 ± 0.022 (p=0.002) | 0.503 ± 0.019 (p=0.002) | 0.731 | 0.060 | Abraham 2017: 0.67 acc (inter-site, n=871); Heinsfeld 2018 DNN: 0.70 acc (10-fold, n=1035) |
| ds000030 | - | DTI, fMRI, gene, sMRI | **0.344 ± 0.080** | 0.309 ± 0.043 (p=0.19) | 0.252 ± 0.006 (p=0.0015) | 0.294 ± 0.069 (p=0.031) | 0.318 ± 0.033 (p=0.39) | 0.605 | 0.156 |  |
| ds000030_ADHD-vs-CONTROL | - | DTI, fMRI, gene, sMRI | 0.476 ± 0.081 | 0.482 ± 0.032 (p=0.71) | **0.500 ± 0.000** (p=0.17) | 0.478 ± 0.019 (p=0.65) | 0.495 ± 0.034 (p=0.24) | 0.456 | 0.154 | NeuroMAP (prior work): 0.627 bAcc CV |
| ds000030_BIPOLAR-vs-CONTROL | - | DTI, fMRI, gene, sMRI | **0.541 ± 0.070** | 0.518 ± 0.044 (p=0.21) | 0.500 ± 0.000 (p=0.078) | 0.518 ± 0.057 (p=0.24) | 0.588 ± 0.108 (p=0.14) | 0.588 | 0.177 | NeuroMAP (prior work): 0.667 bAcc CV |
| ds000030_SCHZ-vs-CONTROL | - | DTI, fMRI, gene, sMRI | **0.659 ± 0.096** | 0.597 ± 0.081 (p=0.041) | 0.500 ± 0.000 (p=0.0008) | 0.595 ± 0.057 (p=0.035) | 0.648 ± 0.053 (p=0.86) | 0.724 | 0.138 | NeuroMAP/NeuroQ-Graph-X (our prior work, 5 task-fMRI + sMRI): 0.791 bAcc CV |
| ds003478 | - | EEG | 0.551 ± 0.098 | **0.583 ± 0.102** (p=0.27) | 0.530 ± 0.061 (p=0.53) | 0.511 ± 0.045 (p=0.14) | - | 0.529 | 0.122 |  |
| fep | - | EEG | 0.631 ± 0.087 | 0.582 ± 0.076 (p=0.21) | 0.588 ± 0.078 (p=0.041) | **0.654 ± 0.080** (p=0.31) | 0.492 ± 0.101 (p=0.0012) | 0.659 | 0.148 |  |
| synthetic_eff2.0_miss0.0_seed42 | - | EEG, fMRI, sMRI, gene | **0.779 ± 0.047** | 0.749 ± 0.037 (p=0.063) | 0.756 ± 0.040 (p=0.19) | 0.736 ± 0.053 (p=0.003) | - | 0.940 | 0.111 |  |
| synthetic_eff2.0_miss0.3_seed42 | - | EEG, fMRI, sMRI, gene | **0.714 ± 0.064** | 0.658 ± 0.051 (p=0.0022) | 0.664 ± 0.074 (p=0.013) | 0.687 ± 0.063 (p=0.027) | - | 0.912 | 0.107 |  |

Mean gap PRISM-KB minus best competing baseline across tasks: +0.005 (min -0.043, max +0.063).

## Ablations (Δ balanced accuracy vs full model, mean over tasks)

| Ablation | mean Δ | tasks where it hurts |
|---|---|---|
| - temporal/connectivity codes | -0.057 | 7/9 |
| - information equalisation | -0.003 | 6/9 |
| - QUBO selection (all feats) | +0.003 | 3/9 |
| greedy instead of SQA | +0.000 | 0/9 |
| - risk terms | -0.000 | 5/9 |
| reward-weighted modalities (unequal) | +0.003 | 4/9 |
| - reward (uniform experts) | +0.001 | 4/9 |
| - discriminative metric (cosine KB) | +0.001 | 4/9 |
