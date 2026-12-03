### synthetic_eff2.0_miss0.3_seed42  (3x5-fold CV, n=240)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.714 ± 0.064 | 0.712 ± 0.064 | 0.912 ± 0.032 | 0.107 ± 0.043 | 0.779 ± 0.066 | 76 | - |
| Same front-end + LogReg | 0.687 ± 0.063 | 0.686 ± 0.064 | 0.890 ± 0.039 | 0.178 ± 0.043 | 0.753 ± 0.076 | - | 0.0273 |
| Same front-end + SVM-RBF | 0.562 ± 0.074 | 0.552 ± 0.085 | 0.869 ± 0.045 | 0.159 ± 0.055 | 0.605 ± 0.089 | - | 0.000652 |
| Same front-end + RandomForest | 0.664 ± 0.074 | 0.658 ± 0.077 | 0.872 ± 0.040 | 0.229 ± 0.072 | 0.721 ± 0.089 | - | 0.0129 |
| - temporal/connectivity codes | 0.639 ± 0.064 | 0.639 ± 0.064 | 0.873 ± 0.035 | 0.140 ± 0.031 | 0.719 ± 0.065 | 76 | 0.000973 |
| - information equalisation | 0.699 ± 0.058 | 0.696 ± 0.058 | 0.904 ± 0.027 | 0.138 ± 0.041 | 0.770 ± 0.056 | 208 | 0.277 |
| - QUBO selection (all feats) | 0.707 ± 0.058 | 0.705 ± 0.058 | 0.915 ± 0.028 | 0.110 ± 0.032 | 0.789 ± 0.058 | 127 | 0.782 |
| greedy instead of SQA | 0.714 ± 0.064 | 0.712 ± 0.064 | 0.912 ± 0.032 | 0.107 ± 0.043 | 0.779 ± 0.066 | 76 | nan |
| cold-start SQA (no reverse annealing) | 0.701 ± 0.076 | 0.700 ± 0.076 | 0.907 ± 0.029 | 0.130 ± 0.045 | 0.772 ± 0.066 | 76 | 0.329 |
| - risk terms | 0.689 ± 0.059 | 0.686 ± 0.059 | 0.912 ± 0.032 | 0.115 ± 0.032 | 0.768 ± 0.066 | 76 | 0.0402 |
| reward-weighted modalities (unequal) | 0.704 ± 0.059 | 0.703 ± 0.060 | 0.908 ± 0.032 | 0.131 ± 0.033 | 0.774 ± 0.054 | 76 | 0.341 |
| - reward (uniform experts) | 0.717 ± 0.061 | 0.716 ± 0.061 | 0.914 ± 0.029 | 0.115 ± 0.013 | 0.788 ± 0.064 | 76 | 0.752 |
| - discriminative metric (cosine KB) | 0.693 ± 0.062 | 0.690 ± 0.064 | 0.905 ± 0.034 | 0.135 ± 0.036 | 0.772 ± 0.069 | 76 | 0.0105 |
| Expert features + LogReg | 0.658 ± 0.051 | 0.657 ± 0.050 | 0.881 ± 0.032 | 0.119 ± 0.029 | 0.747 ± 0.055 | - | 0.0022 |
| Expert features + SVM-RBF | 0.607 ± 0.060 | 0.600 ± 0.058 | 0.850 ± 0.032 | 0.122 ± 0.025 | 0.663 ± 0.078 | - | 0.000652 |

Encoding time (all modalities): 7.1 ms/subject. Mean KB modality weights: EEG/lda=0.05, fMRI/lda=0.04, sMRI/lda=0.09, gene/lda=0.06, joint/lda=0.04, EEG/cos=0.07, fMRI/cos=0.07, sMRI/cos=0.05, gene/cos=0.07, joint/cos=0.09, EEG/logit=0.07, fMRI/logit=0.09, sMRI/logit=0.06, gene/logit=0.07, joint/logit=0.07. Mean selected features per modality: EEG=19.0, fMRI=19.3, sMRI=19.2, gene=19.3. Wall time 385s.
