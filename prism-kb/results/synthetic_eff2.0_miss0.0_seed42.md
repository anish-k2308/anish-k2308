### synthetic_eff2.0_miss0.0_seed42  (3x5-fold CV, n=240)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.779 ± 0.047 | 0.776 ± 0.047 | 0.940 ± 0.014 | 0.111 ± 0.030 | 0.860 ± 0.042 | 115 | - |
| Same front-end + LogReg | 0.736 ± 0.053 | 0.733 ± 0.055 | 0.927 ± 0.020 | 0.171 ± 0.031 | 0.814 ± 0.039 | - | 0.003 |
| Same front-end + SVM-RBF | 0.574 ± 0.067 | 0.560 ± 0.078 | 0.898 ± 0.027 | 0.200 ± 0.055 | 0.632 ± 0.063 | - | 0.000652 |
| Same front-end + RandomForest | 0.756 ± 0.040 | 0.754 ± 0.039 | 0.927 ± 0.017 | 0.304 ± 0.041 | 0.823 ± 0.044 | - | 0.19 |
| - temporal/connectivity codes | 0.711 ± 0.056 | 0.712 ± 0.055 | 0.913 ± 0.024 | 0.122 ± 0.032 | 0.791 ± 0.058 | 115 | 0.00136 |
| - information equalisation | 0.739 ± 0.056 | 0.735 ± 0.059 | 0.929 ± 0.019 | 0.130 ± 0.048 | 0.802 ± 0.048 | 267 | 0.0168 |
| - QUBO selection (all feats) | 0.783 ± 0.055 | 0.784 ± 0.055 | 0.944 ± 0.013 | 0.115 ± 0.038 | 0.849 ± 0.042 | 192 | 0.806 |
| greedy instead of SQA | 0.779 ± 0.047 | 0.776 ± 0.047 | 0.940 ± 0.014 | 0.110 ± 0.031 | 0.860 ± 0.042 | 115 | nan |
| cold-start SQA (no reverse annealing) | 0.762 ± 0.044 | 0.761 ± 0.044 | 0.939 ± 0.015 | 0.106 ± 0.032 | 0.839 ± 0.053 | 115 | 0.0672 |
| - risk terms | 0.776 ± 0.047 | 0.775 ± 0.046 | 0.942 ± 0.014 | 0.109 ± 0.035 | 0.854 ± 0.036 | 115 | 0.916 |
| reward-weighted modalities (unequal) | 0.767 ± 0.057 | 0.763 ± 0.057 | 0.938 ± 0.014 | 0.114 ± 0.025 | 0.839 ± 0.041 | 115 | 0.134 |
| - reward (uniform experts) | 0.785 ± 0.043 | 0.782 ± 0.043 | 0.939 ± 0.013 | 0.108 ± 0.023 | 0.858 ± 0.038 | 115 | 0.259 |
| - discriminative metric (cosine KB) | 0.757 ± 0.051 | 0.752 ± 0.054 | 0.929 ± 0.018 | 0.135 ± 0.042 | 0.814 ± 0.045 | 115 | 0.185 |
| Expert features + LogReg | 0.749 ± 0.037 | 0.747 ± 0.036 | 0.928 ± 0.018 | 0.126 ± 0.023 | 0.821 ± 0.037 | - | 0.0633 |
| Expert features + SVM-RBF | 0.736 ± 0.037 | 0.733 ± 0.037 | 0.918 ± 0.021 | 0.111 ± 0.031 | 0.795 ± 0.047 | - | 0.00686 |

Encoding time (all modalities): 8.6 ms/subject. Mean KB modality weights: EEG/lda=0.07, fMRI/lda=0.05, sMRI/lda=0.09, gene/lda=0.07, joint/lda=0.05, EEG/cos=0.06, fMRI/cos=0.07, sMRI/cos=0.05, gene/cos=0.06, joint/cos=0.07, EEG/logit=0.07, fMRI/logit=0.09, sMRI/logit=0.06, gene/logit=0.07, joint/logit=0.08. Mean selected features per modality: EEG=28.7, fMRI=29.0, sMRI=28.7, gene=28.6. Wall time 501s.
