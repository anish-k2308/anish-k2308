### ds000030_ADHD-vs-CONTROL  (3x5-fold CV, n=162)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.476 ± 0.081 | 0.468 ± 0.074 | 0.456 ± 0.129 | 0.154 ± 0.040 | 0.598 ± 0.093 | 77 | - |
| Same front-end + LogReg | 0.478 ± 0.019 | 0.430 ± 0.031 | 0.477 ± 0.091 | 0.147 ± 0.040 | 0.732 ± 0.038 | - | 0.649 |
| Same front-end + SVM-RBF | 0.499 ± 0.005 | 0.429 ± 0.002 | 0.451 ± 0.103 | 0.060 ± 0.057 | 0.730 ± 0.032 | - | 0.191 |
| Same front-end + RandomForest | 0.500 ± 0.000 | 0.430 ± 0.001 | 0.412 ± 0.118 | 0.133 ± 0.034 | 0.727 ± 0.038 | - | 0.172 |
| - temporal/connectivity codes | 0.513 ± 0.072 | 0.503 ± 0.071 | 0.503 ± 0.111 | 0.147 ± 0.060 | 0.614 ± 0.071 | 77 | 0.0352 |
| - information equalisation | 0.506 ± 0.075 | 0.497 ± 0.086 | 0.498 ± 0.111 | 0.148 ± 0.046 | 0.688 ± 0.077 | 121 | 0.396 |
| - QUBO selection (all feats) | 0.487 ± 0.053 | 0.480 ± 0.056 | 0.482 ± 0.090 | 0.148 ± 0.066 | 0.624 ± 0.076 | 128 | 0.551 |
| greedy instead of SQA | 0.476 ± 0.081 | 0.468 ± 0.074 | 0.456 ± 0.129 | 0.154 ± 0.040 | 0.598 ± 0.093 | 77 | nan |
| cold-start SQA (no reverse annealing) | 0.448 ± 0.083 | 0.442 ± 0.082 | 0.447 ± 0.134 | 0.167 ± 0.082 | 0.593 ± 0.094 | 77 | 0.421 |
| - risk terms | 0.483 ± 0.091 | 0.476 ± 0.090 | 0.486 ± 0.106 | 0.158 ± 0.076 | 0.611 ± 0.095 | 77 | 0.875 |
| reward-weighted modalities (unequal) | 0.473 ± 0.088 | 0.461 ± 0.085 | 0.455 ± 0.120 | 0.147 ± 0.066 | 0.580 ± 0.097 | 77 | 0.646 |
| - reward (uniform experts) | 0.462 ± 0.086 | 0.461 ± 0.086 | 0.461 ± 0.114 | 0.166 ± 0.049 | 0.606 ± 0.097 | 77 | 0.284 |
| - discriminative metric (cosine KB) | 0.498 ± 0.096 | 0.470 ± 0.092 | 0.466 ± 0.105 | 0.169 ± 0.069 | 0.525 ± 0.123 | 77 | 0.196 |
| Expert features + LogReg | 0.482 ± 0.032 | 0.433 ± 0.037 | 0.428 ± 0.113 | 0.171 ± 0.041 | 0.730 ± 0.046 | - | 0.712 |
| Expert features + SVM-RBF | 0.504 ± 0.016 | 0.439 ± 0.035 | 0.549 ± 0.105 | 0.055 ± 0.036 | 0.764 ± 0.035 | - | 0.139 |
| Nuisance only (site/age/sex/FD) | 0.495 ± 0.034 | 0.450 ± 0.047 | 0.587 ± 0.099 | 0.103 ± 0.050 | 0.795 ± 0.061 | - | 0.244 |

Encoding time (all modalities): 5.0 ms/subject. Mean KB modality weights: DTI/lda=0.03, fMRI/lda=0.03, gene/lda=0.08, sMRI/lda=0.04, joint/lda=0.02, DTI/cos=0.08, fMRI/cos=0.08, gene/cos=0.04, sMRI/cos=0.08, joint/cos=0.07, DTI/logit=0.09, fMRI/logit=0.09, gene/logit=0.08, sMRI/logit=0.09, joint/logit=0.11. Mean selected features per modality: DTI=19.3, fMRI=19.3, gene=19.3, sMRI=19.2. Wall time 425s.
