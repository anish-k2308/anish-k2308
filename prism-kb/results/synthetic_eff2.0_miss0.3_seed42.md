### synthetic_eff2.0_miss0.3_seed42  (3x5-fold CV, n=240)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.682 ± 0.074 | 0.681 ± 0.075 | 0.889 ± 0.047 | 0.126 ± 0.042 | 0.742 ± 0.073 | 77 | - |
| Same front-end + LogReg | 0.686 ± 0.063 | 0.685 ± 0.064 | 0.891 ± 0.036 | 0.183 ± 0.034 | 0.758 ± 0.070 | - | 0.706 |
| Same front-end + SVM-RBF | 0.562 ± 0.070 | 0.551 ± 0.081 | 0.871 ± 0.043 | 0.154 ± 0.055 | 0.614 ± 0.084 | - | 0.000799 |
| Same front-end + RandomForest | 0.662 ± 0.077 | 0.657 ± 0.080 | 0.872 ± 0.041 | 0.229 ± 0.072 | 0.727 ± 0.090 | - | 0.378 |
| - temporal/connectivity codes | 0.575 ± 0.090 | 0.576 ± 0.093 | 0.845 ± 0.055 | 0.138 ± 0.052 | 0.640 ± 0.102 | 77 | 0.00108 |
| - information equalisation | 0.679 ± 0.046 | 0.680 ± 0.046 | 0.895 ± 0.028 | 0.131 ± 0.030 | 0.751 ± 0.055 | 208 | 0.599 |
| - QUBO selection (all feats) | 0.711 ± 0.051 | 0.712 ± 0.050 | 0.914 ± 0.023 | 0.116 ± 0.022 | 0.782 ± 0.053 | 128 | 0.0752 |
| greedy instead of SQA | 0.710 ± 0.054 | 0.708 ± 0.055 | 0.912 ± 0.026 | 0.106 ± 0.027 | 0.763 ± 0.051 | 77 | 0.363 |
| - risk terms | 0.640 ± 0.074 | 0.639 ± 0.078 | 0.879 ± 0.043 | 0.125 ± 0.038 | 0.711 ± 0.082 | 77 | 0.22 |
| reward-weighted modalities (unequal) | 0.672 ± 0.073 | 0.670 ± 0.074 | 0.890 ± 0.042 | 0.126 ± 0.023 | 0.735 ± 0.083 | 77 | 0.234 |
| - reward (uniform experts) | 0.681 ± 0.066 | 0.679 ± 0.067 | 0.893 ± 0.040 | 0.111 ± 0.033 | 0.740 ± 0.068 | 77 | 0.844 |
| - discriminative metric (cosine KB) | 0.667 ± 0.071 | 0.659 ± 0.072 | 0.875 ± 0.042 | 0.173 ± 0.043 | 0.732 ± 0.075 | 77 | 0.101 |
| Expert features + LogReg | 0.658 ± 0.051 | 0.657 ± 0.050 | 0.881 ± 0.032 | 0.119 ± 0.029 | 0.747 ± 0.055 | - | 0.111 |
| Expert features + SVM-RBF | 0.607 ± 0.060 | 0.600 ± 0.058 | 0.850 ± 0.032 | 0.122 ± 0.025 | 0.663 ± 0.078 | - | 0.00373 |

Encoding time (all modalities): 5.7 ms/subject. Mean KB modality weights: EEG/lda=0.10, fMRI/lda=0.10, sMRI/lda=0.14, gene/lda=0.10, joint/lda=0.11, EEG/cos=0.10, fMRI/cos=0.10, sMRI/cos=0.06, gene/cos=0.10, joint/cos=0.09. Mean selected features per modality: EEG=19.1, fMRI=19.1, sMRI=19.1, gene=19.7. Wall time 336s.
