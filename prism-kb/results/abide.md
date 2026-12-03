### abide  (2x5-fold CV, n=1035)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.674 ± 0.030 | 0.674 ± 0.030 | 0.731 ± 0.027 | 0.060 ± 0.033 | 0.708 ± 0.028 | 369 | - |
| Same front-end + LogReg | 0.631 ± 0.022 | 0.631 ± 0.022 | 0.679 ± 0.025 | 0.183 ± 0.027 | 0.660 ± 0.028 | - | 0.00195 |
| Same front-end + SVM-RBF | 0.643 ± 0.032 | 0.640 ± 0.033 | 0.699 ± 0.036 | 0.057 ± 0.024 | 0.675 ± 0.036 | - | 0.00977 |
| Same front-end + RandomForest | 0.641 ± 0.027 | 0.632 ± 0.031 | 0.705 ± 0.026 | 0.098 ± 0.026 | 0.668 ± 0.029 | - | 0.00391 |
| - temporal/connectivity codes | 0.584 ± 0.042 | 0.583 ± 0.042 | 0.620 ± 0.046 | 0.081 ± 0.035 | 0.599 ± 0.049 | 369 | 0.00195 |
| - information equalisation | 0.661 ± 0.037 | 0.660 ± 0.038 | 0.727 ± 0.038 | 0.067 ± 0.023 | 0.697 ± 0.035 | 237 | 0.193 |
| - QUBO selection (all feats) | 0.686 ± 0.045 | 0.685 ± 0.045 | 0.743 ± 0.037 | 0.067 ± 0.026 | 0.714 ± 0.043 | 616 | 0.322 |
| greedy instead of SQA | 0.674 ± 0.030 | 0.674 ± 0.030 | 0.731 ± 0.027 | 0.060 ± 0.033 | 0.708 ± 0.028 | 369 | 1 |
| cold-start SQA (no reverse annealing) | 0.667 ± 0.026 | 0.666 ± 0.026 | 0.730 ± 0.031 | 0.050 ± 0.022 | 0.704 ± 0.033 | 369 | 0.322 |
| - risk terms | 0.671 ± 0.030 | 0.671 ± 0.030 | 0.734 ± 0.025 | 0.098 ± 0.031 | 0.713 ± 0.023 | 369 | 0.846 |
| reward-weighted modalities (unequal) | 0.683 ± 0.027 | 0.683 ± 0.027 | 0.748 ± 0.032 | 0.061 ± 0.022 | 0.719 ± 0.033 | 369 | 0.084 |
| - reward (uniform experts) | 0.672 ± 0.027 | 0.672 ± 0.027 | 0.735 ± 0.028 | 0.045 ± 0.018 | 0.713 ± 0.027 | 369 | 0.645 |
| - discriminative metric (cosine KB) | 0.680 ± 0.024 | 0.680 ± 0.024 | 0.750 ± 0.025 | 0.059 ± 0.028 | 0.725 ± 0.033 | 369 | 0.375 |
| Expert features + LogReg | 0.717 ± 0.027 | 0.717 ± 0.027 | 0.789 ± 0.026 | 0.068 ± 0.017 | 0.764 ± 0.025 | - | 0.00195 |
| Expert features + SVM-RBF | 0.673 ± 0.031 | 0.672 ± 0.031 | 0.741 ± 0.033 | 0.060 ± 0.026 | 0.712 ± 0.036 | - | 0.922 |
| Nuisance only (site/age/sex/FD) | 0.503 ± 0.019 | 0.492 ± 0.020 | 0.511 ± 0.023 | 0.054 ± 0.020 | 0.509 ± 0.026 | - | 0.00195 |

Encoding time (all modalities): 12.5 ms/subject. Mean KB modality weights: fMRI/lda=0.02, gene/lda=0.04, sMRI/lda=0.04, joint/lda=0.02, fMRI/cos=0.10, gene/cos=0.09, sMRI/cos=0.10, joint/cos=0.15, fMRI/logit=0.13, gene/logit=0.12, sMRI/logit=0.11, joint/logit=0.08. Mean selected features per modality: fMRI=123.4, gene=123.2, sMRI=123.2. Wall time 5082s.
