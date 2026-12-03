### ds000030_BIPOLAR-vs-CONTROL  (3x5-fold CV, n=171)

| Method | Bal. Acc | Macro-F1 | AUC | ECE (lower=better) | Acc@80% coverage | #feats | p (Wilcoxon vs full) |
|---|---|---|---|---|---|---|---|
| PRISM-KB (full) | 0.541 ± 0.070 | 0.527 ± 0.066 | 0.588 ± 0.080 | 0.177 ± 0.049 | 0.600 ± 0.091 | 82 | - |
| Same front-end + LogReg | 0.518 ± 0.057 | 0.490 ± 0.079 | 0.598 ± 0.074 | 0.131 ± 0.044 | 0.718 ± 0.043 | - | 0.244 |
| Same front-end + SVM-RBF | 0.501 ± 0.011 | 0.423 ± 0.029 | 0.533 ± 0.108 | 0.077 ± 0.054 | 0.711 ± 0.040 | - | 0.069 |
| Same front-end + RandomForest | 0.500 ± 0.000 | 0.416 ± 0.004 | 0.532 ± 0.080 | 0.085 ± 0.029 | 0.713 ± 0.039 | - | 0.0781 |
| - temporal/connectivity codes | 0.549 ± 0.057 | 0.534 ± 0.053 | 0.551 ± 0.062 | 0.159 ± 0.047 | 0.593 ± 0.076 | 82 | 0.753 |
| - information equalisation | 0.577 ± 0.104 | 0.567 ± 0.103 | 0.623 ± 0.104 | 0.166 ± 0.045 | 0.676 ± 0.075 | 125 | 0.112 |
| - QUBO selection (all feats) | 0.546 ± 0.064 | 0.528 ± 0.062 | 0.606 ± 0.080 | 0.148 ± 0.049 | 0.622 ± 0.081 | 136 | 0.401 |
| greedy instead of SQA | 0.541 ± 0.070 | 0.527 ± 0.066 | 0.588 ± 0.080 | 0.177 ± 0.049 | 0.597 ± 0.087 | 82 | nan |
| cold-start SQA (no reverse annealing) | 0.585 ± 0.082 | 0.564 ± 0.076 | 0.604 ± 0.080 | 0.172 ± 0.047 | 0.620 ± 0.079 | 82 | 0.0413 |
| - risk terms | 0.573 ± 0.067 | 0.562 ± 0.068 | 0.633 ± 0.083 | 0.190 ± 0.063 | 0.637 ± 0.080 | 82 | 0.0961 |
| reward-weighted modalities (unequal) | 0.541 ± 0.083 | 0.522 ± 0.075 | 0.573 ± 0.087 | 0.185 ± 0.067 | 0.578 ± 0.087 | 82 | 0.919 |
| - reward (uniform experts) | 0.577 ± 0.082 | 0.558 ± 0.074 | 0.594 ± 0.080 | 0.163 ± 0.045 | 0.622 ± 0.080 | 82 | 0.0151 |
| - discriminative metric (cosine KB) | 0.561 ± 0.082 | 0.531 ± 0.073 | 0.591 ± 0.090 | 0.178 ± 0.060 | 0.571 ± 0.084 | 82 | 0.345 |
| Expert features + LogReg | 0.518 ± 0.044 | 0.497 ± 0.059 | 0.577 ± 0.098 | 0.182 ± 0.039 | 0.711 ± 0.055 | - | 0.211 |
| Expert features + SVM-RBF | 0.500 ± 0.000 | 0.416 ± 0.004 | 0.490 ± 0.095 | 0.042 ± 0.038 | 0.696 ± 0.039 | - | 0.0781 |
| Nuisance only (site/age/sex/FD) | 0.588 ± 0.108 | 0.583 ± 0.132 | 0.678 ± 0.101 | 0.143 ± 0.063 | 0.757 ± 0.073 | - | 0.135 |

Encoding time (all modalities): 5.3 ms/subject. Mean KB modality weights: DTI/lda=0.02, fMRI/lda=0.03, gene/lda=0.04, sMRI/lda=0.04, joint/lda=0.02, DTI/cos=0.09, fMRI/cos=0.08, gene/cos=0.09, sMRI/cos=0.07, joint/cos=0.13, DTI/logit=0.10, fMRI/logit=0.09, gene/logit=0.07, sMRI/logit=0.09, joint/logit=0.05. Mean selected features per modality: DTI=20.6, fMRI=20.7, gene=20.3, sMRI=20.4. Wall time 460s.
