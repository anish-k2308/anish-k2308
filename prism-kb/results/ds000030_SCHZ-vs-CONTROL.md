### ds000030_SCHZ-vs-CONTROL  (3x5-fold CV, n=172)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.659 ± 0.096 | 0.650 ± 0.088 | 0.724 ± 0.094 | 0.138 ± 0.053 | 0.757 ± 0.064 | 82 | - |
| Same front-end + LogReg | 0.595 ± 0.057 | 0.591 ± 0.082 | 0.686 ± 0.065 | 0.113 ± 0.042 | 0.786 ± 0.033 | - | 0.0353 |
| Same front-end + SVM-RBF | 0.605 ± 0.071 | 0.600 ± 0.095 | 0.699 ± 0.086 | 0.138 ± 0.062 | 0.786 ± 0.037 | - | 0.135 |
| Same front-end + RandomForest | 0.500 ± 0.000 | 0.415 ± 0.001 | 0.650 ± 0.081 | 0.089 ± 0.021 | 0.760 ± 0.038 | - | 0.000803 |
| - temporal/connectivity codes | 0.566 ± 0.057 | 0.559 ± 0.054 | 0.574 ± 0.058 | 0.131 ± 0.050 | 0.638 ± 0.065 | 82 | 0.00376 |
| - information equalisation | 0.692 ± 0.088 | 0.674 ± 0.083 | 0.771 ± 0.089 | 0.146 ± 0.070 | 0.757 ± 0.078 | 125 | 0.0596 |
| - QUBO selection (all feats) | 0.693 ± 0.089 | 0.679 ± 0.077 | 0.758 ± 0.093 | 0.129 ± 0.039 | 0.766 ± 0.077 | 136 | 0.0309 |
| greedy instead of SQA | 0.659 ± 0.096 | 0.650 ± 0.088 | 0.724 ± 0.095 | 0.134 ± 0.050 | 0.757 ± 0.064 | 82 | nan |
| cold-start SQA (no reverse annealing) | 0.693 ± 0.078 | 0.682 ± 0.071 | 0.731 ± 0.088 | 0.145 ± 0.047 | 0.745 ± 0.061 | 82 | 0.033 |
| - risk terms | 0.674 ± 0.081 | 0.659 ± 0.075 | 0.741 ± 0.079 | 0.161 ± 0.055 | 0.735 ± 0.066 | 82 | 0.394 |
| reward-weighted modalities (unequal) | 0.691 ± 0.094 | 0.678 ± 0.085 | 0.754 ± 0.092 | 0.149 ± 0.070 | 0.749 ± 0.089 | 82 | 0.0277 |
| - reward (uniform experts) | 0.671 ± 0.096 | 0.660 ± 0.088 | 0.736 ± 0.089 | 0.140 ± 0.062 | 0.749 ± 0.070 | 82 | 0.343 |
| - discriminative metric (cosine KB) | 0.680 ± 0.079 | 0.642 ± 0.062 | 0.751 ± 0.084 | 0.158 ± 0.074 | 0.686 ± 0.072 | 82 | 0.33 |
| Expert features + LogReg | 0.597 ± 0.081 | 0.594 ± 0.096 | 0.749 ± 0.094 | 0.163 ± 0.036 | 0.796 ± 0.055 | - | 0.0413 |
| Expert features + SVM-RBF | 0.521 ± 0.048 | 0.479 ± 0.075 | 0.706 ± 0.084 | 0.118 ± 0.050 | 0.757 ± 0.044 | - | 0.0012 |
| Nuisance only (site/age/sex/FD) | 0.648 ± 0.053 | 0.658 ± 0.061 | 0.769 ± 0.088 | 0.132 ± 0.057 | 0.805 ± 0.056 | - | 0.865 |

Encoding time (all modalities): 5.3 ms/subject. Mean KB modality weights: DTI/lda=0.04, fMRI/lda=0.04, gene/lda=0.05, sMRI/lda=0.04, joint/lda=0.04, DTI/cos=0.07, fMRI/cos=0.06, gene/cos=0.06, sMRI/cos=0.09, joint/cos=0.08, DTI/logit=0.09, fMRI/logit=0.10, gene/logit=0.09, sMRI/logit=0.07, joint/logit=0.08. Mean selected features per modality: DTI=20.4, fMRI=20.9, gene=20.4, sMRI=20.3. Wall time 449s.
