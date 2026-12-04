"""
Energy-based Associative Knowledge Base (EAKB)
==============================================

The shared knowledge base used for BOTH classification and reasoning.

1. Balanced discriminative geometry (trained, closed form).
   Each modality block m gets its own Ledoit-Wolf shrinkage LDA projector
   P_m : R^{d_m} -> R^{K-1}.  Every modality therefore lives in a space of
   exactly the same size (K-1) -> no modality can dominate by dimensionality.

2. Associative memory (modern Hopfield; Ramsauer et al. 2021).
   Stored patterns = projected training subjects.  Class free energy of a query
   in modality m:
       E_{c,m}(q) = -(1/beta) log mean_{mu in c} exp(-beta/2 ||P_m q_m - P_m x_{mu,m}||^2)

3. Product-of-experts fusion with REWARD-weighted modalities, missing-aware:
       E_c(q) = sum_m w_m a_m(q) E_{c,m}(q)          (a_m = modality available)
       w_m  proportional to exp(eta * (OOF balanced accuracy_m - chance))  (Hedge reward)

4. RISK and PENALTY:
       R_c(q) = evidence dispersion in the class basin + cross-modal disagreement
       score_c = -E_c - rho R_c - log(cost_c)
       p(c|q) = softmax(score / T);  abstain if max p < tau

beta, rho and T are chosen on honest out-of-fold (cross-fitted) energies inside
the training set; no test data is touched.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.model_selection import StratifiedKFold


def _lme(a, axis=-1):
    m = a.max(axis=axis, keepdims=True)
    return (m + np.log(np.mean(np.exp(a - m), axis=axis, keepdims=True))).squeeze(axis)


def _bacc(y, p, classes):
    return float(np.mean([np.mean(p[y == c] == c) for c in classes if np.any(y == c)]))


def _softmax(z):
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


@dataclass
class Explanation:
    prediction: str
    probabilities: dict
    risk: dict
    abstain: bool
    modality_votes: dict
    modality_weights: dict
    modality_evidence: dict
    nearest_cases: list
    top_features: list
    text: str = field(default="")


class _Projector:
    """Per-modality metric: shrinkage LDA (discriminative) or identity/cosine."""

    def __init__(self, metric):
        self.metric = metric

    def fit(self, X, y):
        self.clf_ = None
        if self.metric == "logit" and len(np.unique(y)) > 1:
            from sklearn.linear_model import LogisticRegression
            self.mu_, self.sd_ = X.mean(0), X.std(0) + 1e-8
            self.clf_ = LogisticRegression(C=0.05, max_iter=2000, class_weight="balanced").fit((X - self.mu_) / self.sd_, y)
            self.lda_, self.W_ = None, None
            return self
        if self.metric == "lda" and len(np.unique(y)) > 1:
            self.lda_ = LinearDiscriminantAnalysis(solver="eigen", shrinkage="auto").fit(X, y)
            K = len(self.lda_.classes_)
            self.W_ = self.lda_.scalings_[:, :K - 1]
            self.mu_ = X.mean(0)
        else:
            self.lda_ = None
            self.W_ = None
            self.mu_ = X.mean(0)
        return self

    def neg_log_proba(self, X, classes):
        P = np.full((len(X), len(classes)), 1e-12)
        P[:, np.searchsorted(classes, self.clf_.classes_)] = self.clf_.predict_proba((X - self.mu_) / self.sd_)
        return -np.log(np.clip(P, 1e-12, None))

    def __call__(self, X):
        if self.W_ is None:
            Z = X - self.mu_
            return Z / (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-12) * 2.0
        return (X - self.mu_) @ self.W_


class EnergyKnowledgeBase:
    def __init__(self, metric="auto", beta_grid=(0.03, 0.1, 0.3, 1.0, 3.0),
                 rho_grid=(0.0, 0.1, 0.3), rho=None, eta=None, eta_grid=(2.0, 8.0, 32.0), tau=0.0, costs=None,
                 use_modality_reward=True, joint_expert=True, balance="equal", n_inner=5, seed=0):
        self.balance = balance
        self.joint_expert = joint_expert
        self.metric = metric
        self.beta_grid, self.rho_grid, self.rho = beta_grid, rho_grid, rho
        self.eta, self.tau, self.costs = eta, tau, costs
        self.eta_grid = eta_grid
        self.use_modality_reward = use_modality_reward
        self.n_inner, self.seed = n_inner, seed

    # ------------------------------------------------------------ core maths
    def _mod_energy(self, Pq, Pm, ym, beta):
        """Per-modality class free energies: (nq, K)."""
        d2 = ((Pq[:, None, :] - Pm[None, :, :]) ** 2).sum(-1)
        E = np.full((len(Pq), len(self.classes_)), np.nan)
        for k, c in enumerate(self.classes_):
            if np.any(ym == c):
                E[:, k] = -_lme(-0.5 * beta * d2[:, ym == c], axis=1) / beta
        return E, d2

    def _fit_block(self, Xb, yb):
        return _Projector(self.metric).fit(Xb, yb)

    def _energies(self, X, projs, mems, ymems, avail_mem, beta):
        """Returns per-modality energies list and availability (nq, B)."""
        Es, avail = [], np.zeros((len(X), len(self.blocks_)), bool)
        for m, ii in enumerate(self.blocks_):
            E = np.full((len(X), len(self.classes_)), np.nan)
            if len(ii) and projs[m] is not None:
                ok = ~np.isnan(X[:, ii]).any(1) if not self.is_joint_[m] else np.ones(len(X), bool)
                if ok.any():
                    if projs[m].clf_ is not None:          # logistic expert: energy = -log p
                        E[ok] = projs[m].neg_log_proba(np.nan_to_num(X[ok][:, ii]), self.classes_)
                    else:
                        Pq = projs[m](np.nan_to_num(X[ok][:, ii]))
                        E[ok], _ = self._mod_energy(Pq, mems[m], ymems[m], beta)
                    if self.Tcal_ is not None:             # per-expert OOF temperature calibration
                        Z = -E[ok] / self.Tcal_[beta][m]
                        Z = Z - Z.max(1, keepdims=True)
                        E[ok] = -(Z - np.log(np.exp(Z).sum(1, keepdims=True)))
                avail[:, m] = ok
            Es.append(E)
        return Es, avail

    @staticmethod
    def _fuse(Es, avail, w):
        E = np.zeros_like(Es[0])
        for m, Em in enumerate(Es):
            E += w[m] * np.where(avail[:, [m]], np.nan_to_num(Em), 0.0)
        return E

    def _risk(self, Es, avail, w):
        nq, K = Es[0].shape
        votes = np.full((nq, len(Es)), -1)
        for m, Em in enumerate(Es):
            ok = avail[:, m] & (w[m] > 0)
            votes[ok, m] = np.nanargmin(np.where(np.isnan(Em[ok]), np.inf, Em[ok]), 1) if ok.any() else []
        W = w[None, :] * (votes >= 0)
        agree = np.stack([(W * (votes == k)).sum(1) for k in range(K)], 1) / (W.sum(1, keepdims=True) + 1e-12)
        # dispersion: spread of per-modality energies for each class (normalised)
        stack = np.stack([np.where(avail[:, [m]], Em, np.nan) for m, Em in enumerate(Es)], 0)
        with np.errstate(all="ignore"):
            disp = np.nan_to_num(np.nanstd(stack, 0))
        disp = disp / (np.mean(disp) + 1e-12)
        return (1 - agree) + 0.5 * disp, votes

    # ------------------------------------------------------------ fit
    def fit(self, X, y, blocks, block_names=None, feature_names=None):
        self.blocks_ = [np.asarray(b, int) for b in blocks]
        self.block_names_ = list(block_names or [f"m{i}" for i in range(len(blocks))])
        self.modality_blocks_ = list(self.blocks_)
        self.modality_names_ = list(self.block_names_)
        if self.joint_expert and len(self.blocks_) > 1:
            # cross-modal expert on the whole shared space (captures interactions)
            self.blocks_.append(np.concatenate(self.blocks_))
            self.block_names_.append("joint")
        self.joint_idx_ = len(self.blocks_) - 1 if self.block_names_[-1] == "joint" else None
        metrics = ["lda", "cos", "logit"] if self.metric == "auto" else (
            list(self.metric) if isinstance(self.metric, (list, tuple)) else [self.metric])
        # experts = (block, geometry): training-free cosine Hopfield, shrinkage-LDA Hopfield,
        # and a regularised logistic (linear-readout) expert
        self.expert_metric_ = [mt for mt in metrics for _ in self.blocks_]
        self.blocks_ = [b for _ in metrics for b in self.blocks_]
        base_names = list(self.block_names_)
        self.block_names_ = [f"{n}/{mt}" if len(metrics) > 1 else n for mt in metrics for n in base_names]
        self.is_joint_ = [n == "joint" for _ in metrics for n in base_names]
        self.feature_names_ = feature_names
        self.y_ = np.asarray(y)
        self.classes_ = np.unique(self.y_)
        B, K, n = len(self.blocks_), len(self.classes_), len(self.y_)
        # ---------- cross-fitted (out-of-fold) per-modality energies for every beta
        self.Tcal_ = None
        oof = {b: [np.full((n, K), np.nan) for _ in range(B)] for b in self.beta_grid}
        oof_av = np.zeros((n, B), bool)
        skf = StratifiedKFold(self.n_inner, shuffle=True, random_state=self.seed)
        for a, v in skf.split(np.zeros(n), self.y_):
            projs, mems, ymems = self._build(X[a], self.y_[a])
            for b in self.beta_grid:
                Es, av = self._energies(X[v], projs, mems, ymems, None, b)
                for m in range(B):
                    oof[b][m][v] = Es[m]
                oof_av[v] = av
        # ---------- per-expert temperature (OOF NLL) -> every expert emits calibrated -log p
        yi = np.searchsorted(self.classes_, self.y_)
        Tgrid = np.geomspace(0.01, 100, 41)
        self.Tcal_ = {}
        for b in self.beta_grid:
            self.Tcal_[b] = np.ones(B)
            for m in range(B):
                ok = oof_av[:, m] & ~np.isnan(oof[b][m]).any(1)
                if ok.sum() <= K:
                    continue
                E0 = oof[b][m][ok]
                E0 = E0 - E0.min(1, keepdims=True)
                best_t, best_nll = 1.0, np.inf
                for t in Tgrid * (np.std(E0) + 1e-12):
                    Z = -E0 / t
                    Z = Z - Z.max(1, keepdims=True)
                    nll = -np.mean(Z[np.arange(ok.sum()), yi[ok]] - np.log(np.exp(Z).sum(1)))
                    if nll < best_nll:
                        best_t, best_nll = t, nll
                self.Tcal_[b][m] = best_t
                Z = -oof[b][m][ok] / best_t
                Z = Z - Z.max(1, keepdims=True)
                oof[b][m][ok] = -(Z - np.log(np.exp(Z).sum(1, keepdims=True)))
        # ---------- choose beta, modality reward weights, rho, temperature on OOF
        best = (-np.inf,)
        rhos = [self.rho] if self.rho is not None else list(self.rho_grid)
        etas = [self.eta] if self.eta is not None else list(self.eta_grid)
        for b, eta in [(b, e) for b in self.beta_grid for e in etas]:
            accs = np.zeros(B)
            for m in range(B):
                ok = oof_av[:, m]
                if ok.sum() > K:
                    accs[m] = _bacc(self.y_[ok], self.classes_[np.nanargmin(oof[b][m][ok], 1)], self.classes_)
            w = np.exp(eta * (accs - accs.max())) * (accs > 0) if self.use_modality_reward else (accs > 0) * 1.0
            if self.balance == "equal":
                # every modality (and the joint view) gets EXACTLY the same total weight;
                # the reward only chooses the geometry *inside* a modality.
                groups = [n.split("/")[0] for n in self.block_names_]
                ug = sorted(set(g for g, a in zip(groups, accs) if a > 0))
                for g in set(groups):
                    ii = [i for i, gg in enumerate(groups) if gg == g]
                    tot = w[ii].sum()
                    w[ii] = (w[ii] / tot / max(len(ug), 1)) if (tot > 0 and g in ug) else 0.0
            w = w / (w.sum() + 1e-12)
            E = self._fuse(oof[b], oof_av, w)
            R, _ = self._risk(oof[b], oof_av, w)
            for r in rhos:
                for T in (0.25, 0.5, 1.0, 2.0, 4.0, 8.0):
                    S = (-E - r * R * np.std(E)) / (T * np.std(E) + 1e-12)
                    P = _softmax(S)
                    yi = np.searchsorted(self.classes_, self.y_)
                    acc = _bacc(self.y_, self.classes_[P.argmax(1)], self.classes_)
                    nll = -np.mean(np.log(P[np.arange(n), yi] + 1e-12))
                    obj = acc - 0.01 * nll  # reward (accuracy) with calibration tie-break
                    if obj > best[0]:
                        best = (obj, b, w, accs, r, T * np.std(E), np.std(E), acc, eta)
        (_, self.beta_, self.w_, self.modality_oof_bacc_, self.rho_, self.T_, self.escale_,
         self.oof_bacc_, self.eta_) = best
        # ---------- final memory on all training data
        self.projs_, self.mems_, self.ymems_ = self._build(X, self.y_)
        self.costs_ = np.ones(K) if self.costs is None else np.asarray(self.costs, float)
        self._build_attractors()
        return self

    def _build(self, X, y):
        projs, mems, ymems = [], [], []
        for m, ii in enumerate(self.blocks_):
            if len(ii) == 0:
                projs.append(None); mems.append(None); ymems.append(None); continue
            ok = ~np.isnan(X[:, ii]).any(1) if not self.is_joint_[m] else np.ones(len(X), bool)
            Xm = X if not self.is_joint_[m] else np.nan_to_num(X)
            if ok.sum() <= len(self.classes_):
                projs.append(None); mems.append(None); ymems.append(None); continue
            p = _Projector(self.expert_metric_[m]).fit(Xm[ok][:, ii], y[ok])
            projs.append(p)
            mems.append(p(Xm[ok][:, ii]) if p.clf_ is None else None)
            ymems.append(y[ok])
        return projs, mems, ymems

    def _build_attractors(self, iters=15, merge=0.5):
        """Hopfield fixed points in each modality space = disorder 'concepts'."""
        self.attractors_ = {}
        for m in range(len(self.blocks_)):
            if self.mems_[m] is None:
                continue
            for c in self.classes_:
                Mc = self.mems_[m][self.ymems_[m] == c]
                xi = Mc.copy()
                for _ in range(iters):
                    d2 = ((xi[:, None] - Mc[None]) ** 2).sum(-1)
                    xi = _softmax(-0.5 * self.beta_ * d2) @ Mc
                protos, counts = [], []
                for v in xi:
                    for j, p in enumerate(protos):
                        if np.linalg.norm(v - p) < merge:
                            counts[j] += 1; break
                    else:
                        protos.append(v); counts.append(1)
                o = np.argsort(counts)[::-1]
                self.attractors_[(self.block_names_[m], str(c))] = (np.array(protos)[o], np.array(counts)[o])

    # ------------------------------------------------------------ inference
    def _scores(self, X):
        Es, av = self._energies(X, self.projs_, self.mems_, self.ymems_, None, self.beta_)
        E = self._fuse(Es, av, self.w_)
        R, votes = self._risk(Es, av, self.w_)
        S = (-E - self.rho_ * R * self.escale_ - np.log(self.costs_)[None]) / self.T_
        return _softmax(S), R, E, votes, Es, av

    def predict_proba(self, X):
        return self._scores(X)[0]

    def predict(self, X):
        return self.classes_[self.predict_proba(X).argmax(1)]

    # ------------------------------------------------------------ reasoning
    def explain(self, x, top_k_cases=5, top_k_feats=8, case_ids=None):
        X = x[None, :]
        P, R, E, votes, Es, av = self._scores(X)
        k = int(P[0].argmax()); c = self.classes_[k]
        k2 = int(np.argsort(-P[0])[1])
        # nearest stored cases: Hopfield retrieval weights in the fused metric
        d2 = np.zeros(len(self.y_)); wsum = 0
        for m, ii in enumerate(self.blocks_):
            if av[0, m] and self.projs_[m] is not None and self.mems_[m] is not None and self.w_[m] > 0 and len(self.ymems_[m]) == len(self.y_):
                d2 += self.w_[m] * ((self.projs_[m](X[:, ii]) - self.mems_[m]) ** 2).sum(1); wsum += self.w_[m]
        ret = _softmax((-0.5 * self.beta_ * d2 / max(wsum, 1e-12))[None])[0]
        top = np.argsort(-ret)[:top_k_cases]
        cases = [dict(case=(case_ids[i] if case_ids is not None else int(i)), label=str(self.y_[i]),
                      weight=float(ret[i])) for i in top]
        # feature evidence: exact linear decomposition of the LDA discriminant c vs runner-up
        feats = []
        for m, ii in enumerate(self.blocks_):
            p = self.projs_[m]
            if not av[0, m] or p is None or p.lda_ is None:
                continue
            coef = p.lda_.coef_
            ci = list(p.lda_.classes_)
            diff = (coef[ci.index(c)] - coef[ci.index(self.classes_[k2])]) if coef.shape[0] > 1 else coef[0] * (1 if ci.index(c) == 1 else -1)
            contrib = self.w_[m] * x[ii] * diff
            for j in np.argsort(-contrib)[:top_k_feats]:
                name = self.feature_names_[ii[j]] if self.feature_names_ is not None else f"f{ii[j]}"
                feats.append(dict(feature=name, modality=self.block_names_[m], contribution=float(contrib[j])))
        feats = sorted(feats, key=lambda d: -d["contribution"])[:top_k_feats]
        mod_votes = {self.block_names_[m]: (str(self.classes_[v]) if v >= 0 else "missing/ignored")
                     for m, v in enumerate(votes[0])}
        mod_ev = {self.block_names_[m]: {str(cc): float(-Es[m][0, j]) for j, cc in enumerate(self.classes_)}
                  for m in range(len(self.blocks_)) if av[0, m]}
        abstain = bool(P[0, k] < self.tau)
        supp = [m for m, v in mod_votes.items() if v == str(c)]
        opp = [f"{m}->{v}" for m, v in mod_votes.items() if v not in (str(c), "missing/ignored")]
        text = (f"Predicted {c} (p={P[0, k]:.2f}, risk={R[0, k]:.2f}"
                f"{', ABSTAIN: refer to clinician' if abstain else ''}). "
                f"Supporting modalities: {', '.join(supp) or 'none'}. Conflicting: {', '.join(opp) or 'none'}. "
                f"Runner-up: {self.classes_[k2]} (p={P[0, k2]:.2f}). Strongest evidence: "
                + "; ".join(f"{d['feature']}" for d in feats[:3])
                + ". Most similar stored cases: "
                + ", ".join(f"#{d['case']}({d['label']}, w={d['weight']:.2f})" for d in cases[:3]) + ".")
        return Explanation(str(c), {str(cc): float(P[0, j]) for j, cc in enumerate(self.classes_)},
                           {str(cc): float(R[0, j]) for j, cc in enumerate(self.classes_)}, abstain, mod_votes,
                           {self.block_names_[m]: float(self.w_[m]) for m in range(len(self.blocks_))},
                           mod_ev, cases, feats, text)
