### synthetic_eff2.0_miss0.0_seed42  (3x5-fold CV, n=240)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.771 ± 0.050 | 0.770 ± 0.051 | 0.942 ± 0.016 | 0.110 ± 0.021 | 0.853 ± 0.050 | 77 | - |
| Same front-end + LogReg | 0.743 ± 0.044 | 0.740 ± 0.046 | 0.929 ± 0.016 | 0.148 ± 0.029 | 0.819 ± 0.034 | - | 0.0345 |
| Same front-end + SVM-RBF | 0.643 ± 0.052 | 0.641 ± 0.058 | 0.917 ± 0.018 | 0.166 ± 0.034 | 0.716 ± 0.048 | - | 0.000795 |
| Same front-end + RandomForest | 0.760 ± 0.042 | 0.759 ± 0.045 | 0.930 ± 0.012 | 0.278 ± 0.037 | 0.823 ± 0.042 | - | 0.55 |
| - temporal/connectivity codes | 0.717 ± 0.057 | 0.720 ± 0.057 | 0.924 ± 0.018 | 0.124 ± 0.039 | 0.788 ± 0.060 | 77 | 0.0217 |
| - information equalisation | 0.764 ± 0.062 | 0.764 ± 0.065 | 0.934 ± 0.017 | 0.119 ± 0.026 | 0.832 ± 0.064 | 267 | 0.593 |
| - QUBO selection (all feats) | 0.775 ± 0.059 | 0.774 ± 0.060 | 0.942 ± 0.018 | 0.120 ± 0.040 | 0.839 ± 0.044 | 128 | 0.916 |
| greedy instead of SQA | 0.771 ± 0.050 | 0.770 ± 0.051 | 0.942 ± 0.016 | 0.110 ± 0.021 | 0.853 ± 0.050 | 77 | nan |
| cold-start SQA (no reverse annealing) | 0.762 ± 0.043 | 0.762 ± 0.045 | 0.939 ± 0.014 | 0.112 ± 0.036 | 0.844 ± 0.053 | 77 | 0.289 |
| - risk terms | 0.775 ± 0.046 | 0.774 ± 0.047 | 0.943 ± 0.014 | 0.120 ± 0.040 | 0.849 ± 0.041 | 77 | 0.623 |
| reward-weighted modalities (unequal) | 0.765 ± 0.035 | 0.765 ± 0.035 | 0.940 ± 0.015 | 0.099 ± 0.028 | 0.849 ± 0.048 | 77 | 0.503 |
| - reward (uniform experts) | 0.786 ± 0.050 | 0.786 ± 0.050 | 0.944 ± 0.015 | 0.114 ± 0.032 | 0.851 ± 0.040 | 77 | 0.13 |
| - discriminative metric (cosine KB) | 0.740 ± 0.050 | 0.735 ± 0.052 | 0.931 ± 0.013 | 0.140 ± 0.041 | 0.809 ± 0.034 | 77 | 0.0442 |
| Expert features + LogReg | 0.749 ± 0.037 | 0.747 ± 0.036 | 0.928 ± 0.018 | 0.126 ± 0.023 | 0.821 ± 0.037 | - | 0.141 |
| Expert features + SVM-RBF | 0.736 ± 0.037 | 0.733 ± 0.037 | 0.918 ± 0.021 | 0.111 ± 0.031 | 0.795 ± 0.047 | - | 0.0456 |

Encoding time (all modalities): 8.3 ms/subject. Mean KB modality weights: EEG/lda=0.07, fMRI/lda=0.06, sMRI/lda=0.11, gene/lda=0.09, joint/lda=0.06, EEG/cos=0.13, fMRI/cos=0.14, sMRI/cos=0.09, gene/cos=0.11, joint/cos=0.14. Mean selected features per modality: EEG=19.1, fMRI=19.7, sMRI=19.0, gene=19.2. Wall time 319s.
