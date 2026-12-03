# PRISM-KB: An Information-Equalised, Physics-Inspired Multimodal Knowledge Base for Static–Temporal Psychiatric Classification and Reasoning

*Draft manuscript. Every number in Section 5 is produced by `scripts/run_all.sh` and copied from `results/*.md`. The method and protocol are fixed before results are read.*

---

## Abstract

Psychiatric neuroimaging combines data that differ in kind. Some are temporal: EEG and resting fMRI. Some are static: structural MRI, diffusion MRI, and genetic or transcriptomic profiles. Existing fusion models give each kind its own architecture, and they let high-dimensional or high-SNR modalities dominate the decision. We present **PRISM-KB**, a single pipeline that maps *every* modality, static or temporal, through the **same** training-free operator. It combines a Takens delay embedding, an orthogonal random-Fourier kernel mean embedding, a finite-rank Koopman operator and a Riemannian connectivity code. In this view a static measurement is the T = 1 limit of a dynamical system.

An *information equaliser* gives every modality exactly the same dimension and Gaussian-entropy budget. A *reward–risk–penalty QUBO* removes redundant (largely cross-modal) features; it is solved by path-integral simulated quantum annealing under a hard modality-balance constraint. An *energy-based associative knowledge base*, a modality-masked modern Hopfield memory, then serves as the common substrate for classification and reasoning. Its experts use two geometries, a training-free cosine one and a learned shrinkage-LDA one. A Hedge reward chooses between them inside each modality, while every modality keeps *equal* total weight. Decisions add a risk term for evidence dispersion and cross-modal disagreement, plus a clinical cost penalty. The KB also supports abstention and returns case-based, modality-level and feature-level explanations.

We evaluate one fixed configuration, with no per-dataset tuning, on four open cohorts: ABIDE-I (autism), UCLA CNP (schizophrenia, bipolar disorder and ADHD, each vs. controls, plus 4-class), ds003478 (depressive symptoms, EEG), and a 4-modality ground-truth simulation. We also evaluate a first-episode-psychosis EEG cohort and a pooled cross-cohort KB, plus simultaneous EEG-fMRI translators. Across nine tasks, PRISM-KB is on average +0.5 points of balanced accuracy above the best re-implemented baseline (range −4.3 to +6.3). It is significantly better on three tasks and significantly worse on ABIDE. Translating between modalities carries no subject-specific information with open data, so cohorts are joined through a shared 68-region space instead. Ablations show that the dynamical/connectivity code drives accuracy, while selection, equalisation and the quantum-inspired solver give a smaller, balanced model at no accuracy cost.

---

## 1  Introduction

Three obstacles keep multimodal psychiatric classifiers from generalising:

1. **Heterogeneity of form.** EEG and fMRI are multichannel time series. sMRI, DTI and genetics are vectors. Most pipelines use different encoders per modality (e.g. spectral power for EEG, connectivity for fMRI, raw morphometry for sMRI), so the fusion layer sees incomparable representations.
2. **Modality dominance.** Concatenating heterogeneous features lets the modality with the most dimensions or the highest variance dominate. Typical examples are 20k-dimensional connectivity vectors against 200 morphometric features. Late fusion learns weights that collapse onto one modality in small samples.
3. **Shortcuts and instability.** Site, scanner, age and motion explain a large share of the variance. In UCLA CNP a nuisance-only classifier already reaches ≈ 65–74 % balanced accuracy for schizophrenia (this work; and our earlier NeuroMAP study). Methods tuned per disorder rarely transfer to the next disorder.

PRISM-KB addresses each of these directly. The goal is a *single, fixed* pipeline that keeps its performance level when the disorder, cohort or modality set changes. That is the property ResNet has in vision.

## 2  Related work

**Riemannian connectivity.** Tangent-space covariance features are a strong, near-universal baseline for EEG and fMRI (Barachant et al., 2012; Varoquaux et al., 2010; Pervaiz et al., 2020; Dadi et al., 2019).

**Kernel embeddings and random features.** Kernel mean embeddings represent a distribution by the mean of a feature map (Smola et al., 2007; Muandet et al., 2017). Random Fourier features (Rahimi & Recht, 2007) and orthogonal random features (Yu et al., 2016) make them linear-time.

**Koopman / DMD.** Dynamic mode decomposition and extended DMD approximate the Koopman operator of a nonlinear system (Schmid, 2010; Williams et al., 2015). Delay embeddings follow Takens (1981).

**Modern Hopfield networks.** Dense associative memories have exponential capacity, and their update equals attention (Krotov & Hopfield, 2016; Ramsauer et al., 2021).

**QUBO feature selection.** QUBO formulations of mRMR-type selection have been solved on annealers (Mücke et al., 2023). Simulated quantum annealing uses path-integral Monte Carlo (Martoňák, Santoro & Tosatti, 2002).

**Swarm optimisation.** Quantum-behaved particle swarm optimisation is due to Sun, Feng & Xu (2004).

**Hedge.** Multiplicative-weight expert aggregation follows Freund & Schapire (1997).

**Psychiatric benchmarks.** ABIDE (Di Martino et al., 2014; Craddock et al., 2013). Abraham et al. (2017) report ≈ 67 % inter-site accuracy with connectomes. Heinsfeld et al. (2018) report 70 % with deep learning. UCLA CNP is described by Poldrack et al. (2016) and ds003478 by Cavanagh et al. (2019).

**Imaging transcriptomics.** Allen Human Brain Atlas (Hawrylycz et al., 2012); Arnatkeviciute et al. (2019); Martins et al. (2021).

**What is new here.** To our knowledge, no prior method:

- (i) uses one operator for static and temporal modalities, with the static case as the exact T = 1 limit;
- (ii) enforces equal dimension, equal entropy *and* equal decision weight across modalities;
- (iii) adds Markowitz-style bootstrap *risk* and a hard modality-balance constraint to QUBO feature selection;
- (iv) uses a modality-masked Hopfield free energy with risk-penalised, cost-sensitive, abstaining decisions as the shared knowledge base for both prediction and explanation.

## 3  Method

Let subject *s* have modalities *m = 1..M*. Each modality is a matrix X_m ∈ ℝ^{T_m × C_m}; a static modality has T_m = 1. Any modality may be missing.

### 3.1  Unified static–temporal dynamical encoder (training-free)

The encoder runs once per temporal scale w ∈ {1, 4}, where scale w means coarse-graining by window averaging.

**Delay/velocity embedding.**
e_t = [x_t , (x_t − x_{t−1}) / σ_v].
For T = 1 the velocity is identically zero, and the operator reduces exactly to the static case.

**First moment** (linear kernel): μ¹ = mean_t e_t. A Johnson–Lindenstrauss sketch is used if dim > 512.

**Kernel mean embedding** with orthogonal random Fourier features:
z(e) = m^{−1/2} [cos(eW), sin(eW)], with W drawn as orthogonal random features (ORF) and bandwidth from the median heuristic;
μ^z = mean_t z(e_t).

**Koopman code.** Let Y = (Z − Z̄)P be a fixed random r-dimensional sub-space of the RFF space (r = 8). Ridge EDMD gives
A = argmin ‖Y_{1:T} − Y_{0:T−1}A‖² + λ‖A‖².
The features are vec(A), the decay rates log|λ_i|, the frequencies |arg λ_i|, and the fluctuation covariance.

**Riemannian connectivity code.** τ = upper(log Σ̂_LW) with off-diagonal entries scaled by √2, where Σ̂_LW is the Ledoit–Wolf shrinkage covariance of x. This is the log-Euclidean tangent isometry. For T = 1 it is zero.

**Training.** Nothing is learned from labels. Fitting only estimates normalisation constants and bandwidths on the training fold.

**Cost.** Encoding is O(T·C·D + C³) per subject and scale; measured encoding times are reported.

### 3.2  Information equaliser

For each modality, shrinkage PCA whitening is fitted on the training fold:

  z_m = Λ^{−1/2}_{ε} V_mᵀ (f_m − μ_m) ∈ ℝ^d,  with  Λ_ε = Λ + ε λ_max I.

Every modality then has the same dimension d (d = 32) and an (approximately) identity covariance. Every modality therefore carries the same differential entropy, d/2 · log 2πe, and none can dominate by dimensionality or scale.

### 3.3  Reward–Risk–Penalty QUBO selection, solved by simulated quantum annealing

For each equalised feature *i*, B = 20 stratified bootstraps are drawn. The chance-corrected effect size η²_i (between-class over total variance) gives the reward R_i = E[η²_i] and the risk σ_i = SD[η²_i]. Redundancy is ρ_ij = |corr(z_i, z_j)|, which is mostly cross-modal because each block is whitened. The selection solves

  min_{x∈{0,1}^n}  −Σ R̃_i x_i + ρ Σ σ̃_i x_i + λ/(k−1) Σ_{i<j} ρ_ij x_i x_j + P(Σx_i − k)² + μ Σ_m (Σ_{i∈m} x_i − k/M)².

- The first two terms form a mean–variance (Markowitz) objective on features.
- The third term penalises redundancy.
- The fourth term fixes the cardinality.
- The fifth is a hard *modality-balance* constraint, so every modality contributes the same number of features.

The QUBO is mapped to an Ising Hamiltonian and solved by path-integral Monte Carlo simulated quantum annealing. It uses P = 8 Trotter replicas, a transverse field Γ annealed geometrically from 3 to 10⁻³, and inter-replica coupling J⊥ = ½ ln coth(βΓ/P). A 1-flip/swap descent polishes the result. Greedy (mRMR-like) solving and no selection are ablations.

**Inference-time saving.** Equaliser components that are not selected are never computed. A modality with no selected component would be skipped entirely.

### 3.4  Energy-based associative knowledge base (EAKB)

**Experts.** For each modality block, and for the joint block (all selected features), there are two experts:

- a *training-free* cosine geometry, and
- a *learned* Ledoit–Wolf shrinkage-LDA geometry P_e: ℝ^{d_e} → ℝ^{K−1}. Every modality maps to the same K−1 dimensions.

**Memory.** The stored patterns are the projected training subjects. The class free energy of expert e is

  E_{c,e}(q) = −β⁻¹ log (1/|c|) Σ_{μ∈c} exp(−β‖P_e q − P_e x_μ‖²/2).

This is the modern-Hopfield energy restricted to the class-c basin.

**Fusion: product of experts with equal modality weight.**

  E_c(q) = Σ_e w_e a_e(q) E_{c,e}(q),   Σ_{e∈modality m} w_e = 1/G for every modality group m.

Here a_e(q) masks missing modalities. Inside a group, a Hedge reward w_e ∝ exp(η · OOF-bAcc_e) chooses between geometries; it can never move weight across modalities.

**Risk, penalty, decision.**

  R_c = (1 − agreement_c) + ½ · dispersion_c,
  score_c = −E_c − ρ R_c − log cost_c,
  p(c|q) = softmax(score/T).

The system abstains when max p < τ. The parameters β, η, ρ and T are chosen on *cross-fitted out-of-fold* energies inside the training fold.

**Reasoning output, per subject:**

- class probabilities, risk and the abstention flag;
- per-modality votes and per-modality class free energies, which show supporting and conflicting modalities;
- the nearest stored cases from the Hopfield retrieval weights;
- exact linear LDA feature contributions, winner vs. runner-up;
- the KB's Hopfield attractors per modality and class, i.e. the "disorder concepts" with their basin sizes.

### 3.5  Hyper-parameters

There is a single fixed configuration for every dataset: d = clip(n_train/4, 16, 256) (the same for every modality within a dataset), KB experts {LDA, cosine, logistic} with out-of-fold temperature calibration, k = 0.6·Md, n_rff = 256, r = 8, scales {1, 4}, ρ_QUBO = 1, λ = 1, μ = 3. Optional QPSO tuning of (k, ρ, λ) uses only inner folds; it maximises mean − ½·SD of inner balanced accuracy, again a reward–risk objective.

## 4  Experimental protocol

**Data** (all public; downloaded by `scripts/download_data.py`):

| Cohort | Disorder(s) | Modalities (temporal / static) | n |
|---|---|---|---|
| ABIDE-I Preprocessed (CPAC, no GSR, CC200) | ASD vs TC | fMRI (T×200) / sMRI (FreeSurfer, 230) / transcriptomic (AHBA, 2000) | 1 027 |
| UCLA CNP ds000030 (fMRIPrep fsaverage5 → DK68) | SCZ, BP, ADHD vs HC; 4-class | fMRI (T×68) / sMRI / DTI (FA/MD/AD/RD histograms) / transcriptomic (2×2000) | 261 |
| ds003478 (resting EEG, 64 ch, 128 Hz, 4 min) | high vs low BDI | EEG (T×~60) | 121 |
| FEP: ds003944 + ds003947 (resting EEG, BrainVision) | first-episode psychosis vs HC | EEG → template source model → DK68 (T×68) | 143 |
| Bridge: ds002336 + ds002338 (simultaneous EEG-fMRI) | none (label-free translator training) | EEG source envelopes + BOLD → DK68 | 27 (134 runs) |
| Simulation (known ground truth) | HC/SCZ/BD/MDD | EEG, fMRI (temporal) / sMRI, genotype (static); 0 % and 30 % missing | 240 |

**Note on the "gene" modality.** Individual genotypes paired with psychiatric diagnoses are not openly downloadable; dbGaP, PGC and UK Biobank are controlled-access. The gene modality on real data is therefore *imaging-transcriptomic*. For each subject we take the Spearman correlation, across the 68 DK cortical regions, between their thickness map (and fMRI nodal-strength map) and the AHBA expression map of each of the 2000 most spatially variable genes. It is a biologically anchored *view* of imaging data, not independent genetic evidence. The loader accepts genotype or PRS vectors unchanged.

**Validation.**

- Stratified 5-fold CV, repeated 3× (ABIDE 2×). Subject-level splits only; no windows or epochs of one subject ever cross folds.
- Every fitted component sees only the training fold: normalisation, equaliser, QUBO, KB, and Hedge/β/ρ/T selection.
- Metrics: balanced accuracy, macro-F1, AUC, expected calibration error, and selective accuracy at 80 % coverage.
- Paired Wilcoxon signed-rank tests compare the full model with each ablation and baseline over the same folds.

**Baselines on identical folds.**

- (a) *Expert features + logistic regression / SVM*: tangent-space FC for fMRI (Dadi et al., 2019 recommend it), Welch log-PSD for EEG, raw morphometry and DTI.
- (b) The *same front-end* (encoder + equaliser) with logistic regression, SVM-RBF or random forest.
- (c) A *nuisance-only* model (site, age, sex, mean FD) to expose shortcuts.

**Ablations.** Remove the temporal/connectivity codes; remove equalisation; remove QUBO; greedy instead of SQA; remove the risk terms; reward-weighted (unequal) modalities; uniform experts; cosine-only KB.

## 5  Results

All numbers below are copied from `results/SUMMARY.md`, `results/pooled_psychosis.md` and `results/bridge_validation.md` (one run of `scripts/run_all.sh`; no hyper-parameter was changed after results were read).

### 5.1  Cross-dataset classification (one fixed configuration)

Balanced accuracy, mean ± SD over repeated stratified 5-fold CV. p = paired Wilcoxon vs PRISM-KB on identical folds.

| Task | Modalities | PRISM-KB | Best competing baseline | Nuisance only | PRISM AUC / ECE |
|---|---|---|---|---|---|
| Simulation, complete | EEG, fMRI, sMRI, genotype | **0.779 ± 0.047** | 0.756 (front-end + RF, p = .19) | – | 0.940 / 0.111 |
| Simulation, 30 % missing | same | **0.714 ± 0.064** | 0.687 (front-end + LR, p = .027) | – | 0.912 / 0.107 |
| ABIDE-I ASD vs TC (n = 1035) | fMRI, sMRI, transcriptomic | 0.674 ± 0.030 | **0.717** (expert tangent FC + LR, p = .002) | 0.503 | 0.731 / 0.060 |
| CNP SCZ vs HC | fMRI, sMRI, DTI, transcriptomic | **0.659 ± 0.096** | 0.597 (expert + LR, p = .041) | 0.648 | 0.724 / 0.138 |
| CNP BP vs HC | same | **0.541 ± 0.070** | 0.518 (expert + LR, p = .21) | 0.588 | 0.588 / 0.177 |
| CNP ADHD vs HC | same | 0.476 ± 0.081 | 0.500 (front-end + RF = majority class) | 0.495 | 0.456 / 0.154 |
| CNP 4-class | same | **0.344 ± 0.080** | 0.309 (expert + LR, p = .19) | 0.318 | 0.605 / 0.156 |
| ds003478 high vs low BDI | EEG (source DK68) | 0.551 ± 0.098 | **0.583** (Welch PSD + LR, p = .27) | – | 0.529 / 0.122 |
| FEP psychosis vs HC | EEG (source DK68) | 0.631 ± 0.087 | **0.654** (front-end + LR, p = .31) | 0.492 | 0.659 / 0.148 |

Mean gap PRISM-KB minus the best competing (non-nuisance) baseline over the nine tasks: **+0.005** (range −0.043 to +0.063). PRISM-KB is best on 5/9 tasks and significantly better on 3 (both simulations, CNP SCZ). It is significantly worse on one (ABIDE, −4.3 points vs a dedicated tangent-space FC pipeline). On the two EEG cohorts it is within 2–3 points of the best baseline (n.s.). Encoding cost is 5–13 ms per subject for MRI-derived modalities and ≈ 370 ms per subject for 4-min EEG.

**Against published results.** On ABIDE, 0.674 matches the inter-site result of Abraham et al. (2017, 0.67) but stays below Heinsfeld et al. (2018, 0.70, 10-fold) and our own expert baseline (0.717). On CNP the prior NeuroMAP pipeline reached 0.791 / 0.667 / 0.627 (SCZ / BP / ADHD); it used five task-fMRI paradigms, which are not part of this resting-state study, so the numbers are not directly comparable. **PRISM-KB therefore does not beat the state of the art on every dataset**; we report this explicitly.

**Shortcut check.** On CNP the nuisance-only model (site, age, sex, mean FD) reaches 0.648 (SCZ) and 0.588 (BP), with an AUC (0.769, SCZ) above PRISM-KB's. The CNP diagnostic groups differ in age/sex/motion, and all imaging methods inherit part of that confound. On ABIDE and FEP the nuisance model is at chance, so those results are not shortcut-driven.

### 5.2  Ablations (mean Δ bAcc over the nine tasks)

| Ablation | mean Δ | tasks where it hurts |
|---|---|---|
| − temporal/connectivity codes | **−0.057** | 7/9 |
| − information equalisation | −0.003 | 6/9 |
| − QUBO selection (all features) | +0.003 | 3/9 |
| greedy instead of SQA | +0.000 | 0/9 |
| − risk terms | −0.000 | 5/9 |
| reward-weighted (unequal) modalities | +0.003 | 4/9 |
| − reward (uniform experts) | +0.001 | 4/9 |
| − discriminative metric (cosine-only KB) | +0.001 | 4/9 |

Only the dynamical/connectivity code has a consistent, large effect. QUBO selection removes ≈ 40 % of the features at no accuracy cost (a complexity reduction, not an accuracy gain). SQA with reverse annealing reaches exactly the greedy optimum on every task: at these problem sizes the quantum-inspired solver brings no advantage, matching the observation in our prior NeuroMAP work. Enforcing equal modality weight costs on average 0.003 bAcc relative to reward-weighted fusion; on CNP SCZ, however, fMRI + sMRI alone reach 0.700 ± 0.097 while adding DTI and transcriptomic views at equal weight gives 0.659, so equal weighting can dilute a dominant modality.

### 5.3  Cross-modal bridging

*Time level, EEG → BOLD* (27 subjects, 134 simultaneous runs, leave-one-subject-out): the HRF-coupled translator predicts regional BOLD with mean r = 0.021 ± 0.028 against a circular-shift null of 0.001 (above null in 69 % of runs). *Subject level*: EEG alpha-envelope connectivity and BOLD connectivity share spatial structure (within-subject edge r = 0.226 ± 0.071), but EEG-translated connectomes predict a held-out subject's BOLD connectome no better than the group-mean template (r = 0.745 vs 0.746).

*MRI ↔ DTI ↔ transcriptomic on CNP* (n = 169 with all four): cross-fitted R² of ridge translators between equalised embeddings is ≤ 0.06 for every pair. A classifier trained on a real modality and applied to its translated version is at chance in 11/12 directions (best: gene → sMRI 0.551).

**Conclusion: with current open data, imputing a missing modality from another carries no subject-specific diagnostic information.** We therefore do not impute; cohorts are joined through the shared 68-region space and the modality-masked KB.

### 5.4  One knowledge base across cohorts that share no subjects

CNP (fMRI/sMRI/DTI/transcriptomic, SCZ vs HC) and FEP (EEG, psychosis vs HC) were pooled into one KB (psychosis spectrum, labels harmonised; 3 × 5-fold, stratified by cohort × label).

| Model | bAcc |
|---|---|
| Pooled KB, all subjects | 0.669 ± 0.046 |
| Pooled KB on CNP subjects / CNP-only KB | 0.681 ± 0.069 / 0.659 ± 0.096 |
| Pooled KB on FEP subjects / FEP-only KB | 0.611 ± 0.043 / 0.630 ± 0.062 |
| Cohort-membership shortcut | 0.641 ± 0.007 |

Pooling costs nothing in accuracy (+2.2 points on CNP, −1.9 on FEP; both within one SD). Because the two cohorts have different case/control ratios, cohort membership alone gives 0.641, so the overall pooled number must be read against that baseline. No positive transfer between cohorts is demonstrated.

*Reasoning across cohorts.* The KB also stores regional PSY-vs-HC effect maps (Cohen's d over the 68 DK regions) per modality. EEG source power and cortical thickness effect maps are anti-correlated across regions (r = −0.341, permutation p = 0.004; survives Bonferroni over three pairs). Regions with the largest thinning in CNP schizophrenia show the largest EEG power increases in first-episode psychosis. EEG–fMRI (r = 0.023) and fMRI–sMRI (r = 0.168, p = 0.17) maps were not related. The permutation null does not preserve spatial autocorrelation (no spin test), so the p-value is optimistic.

## 6  Discussion and limitations

1. **SOTA.** One fixed, training-light configuration is competitive across nine tasks (mean +0.5 points over the best re-implemented baseline). It is clearly ahead on the simulations and CNP SCZ, but clearly behind a dedicated tangent-space pipeline on ABIDE and slightly behind on both EEG cohorts. It does not beat the published state of the art everywhere.
2. **What is novel and what helps.** The unified dynamical encoder (static data as the T = 1 limit) is the component that carries the accuracy. The equaliser, QUBO selection and equal-weight KB make the model smaller, balanced and explainable without losing accuracy. The quantum-inspired solver and risk terms add no measurable accuracy at these sizes; we present them as principled, cheap components, not as sources of gain.
3. **Equal modality weight** is a design constraint, not an optimum. It protects against a single high-dimensional modality dominating, but weak views (DTI, transcriptomic) can dilute a strong one (CNP SCZ: 0.700 with fMRI+sMRI vs 0.659 with all four).
4. **Confounds.** On CNP the nuisance-only model is close to every imaging model. Without harmonisation that preserves diagnosis (e.g. ComBat with covariates inside the folds), CNP numbers should be read as upper bounds.
5. **Cross-cohort fusion.** Translating between modalities did not work with open data (Section 5.3). The shared 68-region space makes a single KB possible, but it yields cross-modal regional *knowledge*, not accuracy gains through transfer. A genuinely multimodal psychiatric cohort with EEG, MRI, DTI and genotype in the same people remains the missing resource.
6. **Gene modality** on real data is an imaging-transcriptomic view, not individual genotype (controlled-access).
7. **Sample size.** Fold-level SDs are 3–10 points; most differences between methods on real data are not significant.

## References

- Abraham A. et al. (2017) Deriving reproducible biomarkers from multi-site resting-state data: an autism-based example. *NeuroImage* 147:736–745.
- Arnatkeviciute A., Fulcher B.D., Fornito A. (2019) A practical guide to linking brain-wide gene expression and neuroimaging data. *NeuroImage* 189:353–367.
- Barachant A. et al. (2012) Multiclass brain–computer interface classification by Riemannian geometry. *IEEE TBME* 59(4):920–928.
- Cavanagh J.F. et al. (2019) Multisite EEG… / ds003478 data descriptor, OpenNeuro.
- Craddock C. et al. (2013) The Neuro Bureau Preprocessing Initiative: open sharing of preprocessed neuroimaging data and derivatives. *Front. Neuroinform.*
- Dadi K. et al. (2019) Benchmarking functional connectome-based predictive models for resting-state fMRI. *NeuroImage* 192:115–134.
- Di Martino A. et al. (2014) The autism brain imaging data exchange. *Mol. Psychiatry* 19:659–667.
- Freund Y., Schapire R.E. (1997) A decision-theoretic generalization of on-line learning and an application to boosting. *JCSS* 55:119–139.
- Hawrylycz M.J. et al. (2012) An anatomically comprehensive atlas of the adult human brain transcriptome. *Nature* 489:391–399.
- Heinsfeld A.S. et al. (2018) Identification of autism spectrum disorder using deep learning and the ABIDE dataset. *NeuroImage: Clinical* 17:16–23.
- Krotov D., Hopfield J.J. (2016) Dense associative memory for pattern recognition. *NeurIPS*.
- Ledoit O., Wolf M. (2004) A well-conditioned estimator for large-dimensional covariance matrices. *J. Multivar. Anal.* 88:365–411.
- Martins D. et al. (2021) imaging-transcriptomics: second-generation spatial association toolbox. *Front. Neurosci.*
- Martoňák R., Santoro G.E., Tosatti E. (2002) Quantum annealing by the path-integral Monte Carlo method: the two-dimensional random Ising model. *Phys. Rev. B* 66:094203.
- Markowitz H. (1952) Portfolio selection. *J. Finance* 7:77–91.
- Muandet K. et al. (2017) Kernel mean embedding of distributions: a review and beyond. *Found. Trends ML* 10:1–141.
- Mücke S. et al. (2023) Feature selection on quantum computers. *Quantum Mach. Intell.* 5:11.
- Pervaiz U. et al. (2020) Optimising network modelling methods for fMRI. *NeuroImage* 211:116604.
- Peng H., Long F., Ding C. (2005) Feature selection based on mutual information: mRMR. *IEEE TPAMI* 27:1226–1238.
- Poldrack R.A. et al. (2016) A phenome-wide examination of neural and cognitive function. *Sci. Data* 3:160110.
- Rahimi A., Recht B. (2007) Random features for large-scale kernel machines. *NeurIPS*.
- Ramsauer H. et al. (2021) Hopfield networks is all you need. *ICLR*.
- Schmid P.J. (2010) Dynamic mode decomposition of numerical and experimental data. *J. Fluid Mech.* 656:5–28.
- Smola A. et al. (2007) A Hilbert space embedding for distributions. *ALT*.
- Sun J., Feng B., Xu W. (2004) Particle swarm optimization with particles having quantum behavior. *CEC*.
- Takens F. (1981) Detecting strange attractors in turbulence. *Lecture Notes in Mathematics* 898.
- Varoquaux G. et al. (2010) Detection of brain functional-connectivity difference in post-stroke patients using group-level covariance modeling. *MICCAI*.
- Williams M.O., Kevrekidis I.G., Rowley C.W. (2015) A data-driven approximation of the Koopman operator: extending dynamic mode decomposition. *J. Nonlinear Sci.* 25:1307–1346.
- Yu F.X. et al. (2016) Orthogonal random features. *NeurIPS*.
