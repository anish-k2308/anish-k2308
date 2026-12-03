### synthetic_eff2.0_miss0.3_seed42  (3x5-fold CV, n=240)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.710 ± 0.054 | 0.708 ± 0.055 | 0.912 ± 0.026 | 0.106 ± 0.027 | 0.763 ± 0.051 | 77 | - |
| Same front-end + LogReg | 0.686 ± 0.063 | 0.685 ± 0.064 | 0.891 ± 0.036 | 0.183 ± 0.034 | 0.758 ± 0.070 | - | 0.0677 |
| Same front-end + SVM-RBF | 0.562 ± 0.070 | 0.551 ± 0.081 | 0.871 ± 0.043 | 0.154 ± 0.055 | 0.614 ± 0.084 | - | 0.000635 |
| Same front-end + RandomForest | 0.662 ± 0.077 | 0.657 ± 0.080 | 0.872 ± 0.041 | 0.229 ± 0.072 | 0.727 ± 0.090 | - | 0.0477 |
| - temporal/connectivity codes | 0.636 ± 0.071 | 0.636 ± 0.069 | 0.878 ± 0.028 | 0.122 ± 0.034 | 0.711 ± 0.071 | 77 | 0.0014 |
| - information equalisation | 0.679 ± 0.059 | 0.679 ± 0.059 | 0.901 ± 0.028 | 0.130 ± 0.037 | 0.746 ± 0.051 | 208 | 0.0539 |
| - QUBO selection (all feats) | 0.711 ± 0.051 | 0.712 ± 0.050 | 0.914 ± 0.023 | 0.116 ± 0.022 | 0.782 ± 0.053 | 128 | 0.777 |
| greedy instead of SQA | 0.710 ± 0.054 | 0.708 ± 0.055 | 0.912 ± 0.026 | 0.106 ± 0.027 | 0.763 ± 0.051 | 77 | nan |
| cold-start SQA (no reverse annealing) | 0.685 ± 0.061 | 0.684 ± 0.062 | 0.909 ± 0.028 | 0.126 ± 0.029 | 0.756 ± 0.064 | 77 | 0.172 |
| - risk terms | 0.714 ± 0.060 | 0.714 ± 0.059 | 0.915 ± 0.027 | 0.124 ± 0.038 | 0.789 ± 0.061 | 77 | 1 |
| reward-weighted modalities (unequal) | 0.699 ± 0.060 | 0.697 ± 0.060 | 0.904 ± 0.028 | 0.133 ± 0.059 | 0.768 ± 0.059 | 77 | 0.503 |
| - reward (uniform experts) | 0.704 ± 0.055 | 0.704 ± 0.058 | 0.912 ± 0.029 | 0.119 ± 0.027 | 0.781 ± 0.068 | 77 | 0.753 |
| - discriminative metric (cosine KB) | 0.686 ± 0.074 | 0.683 ± 0.075 | 0.899 ± 0.037 | 0.150 ± 0.046 | 0.772 ± 0.072 | 77 | 0.0453 |
| Expert features + LogReg | 0.658 ± 0.051 | 0.657 ± 0.050 | 0.881 ± 0.032 | 0.119 ± 0.029 | 0.747 ± 0.055 | - | 0.0018 |
| Expert features + SVM-RBF | 0.607 ± 0.060 | 0.600 ± 0.058 | 0.850 ± 0.032 | 0.122 ± 0.025 | 0.663 ± 0.078 | - | 0.000962 |

Encoding time (all modalities): 6.1 ms/subject. Mean KB modality weights: EEG/lda=0.08, fMRI/lda=0.04, sMRI/lda=0.13, gene/lda=0.09, joint/lda=0.04, EEG/cos=0.12, fMRI/cos=0.16, sMRI/cos=0.07, gene/cos=0.11, joint/cos=0.16. Mean selected features per modality: EEG=19.1, fMRI=19.4, sMRI=19.1, gene=19.3. Wall time 275s.
