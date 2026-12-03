"""
PRISM-KB: one pipeline from raw multimodal data to a reasoning knowledge base.

  raw modality m (static or temporal)
     -> UnifiedDynamicalEncoder      (training-free, Takens + RFF + Koopman)
     -> InformationEqualizer         (every modality -> d dims, equal entropy budget)
     -> RRP-QUBO + SQA selection     (reward / risk / redundancy / balance)
     -> EnergyKnowledgeBase          (modality-masked Hopfield memory, reward-weighted,
                                      risk-aware decision, abstention, explanations)
"""
from __future__ import annotations

import time

import numpy as np

from .encoders import UnifiedDynamicalEncoder
from .equalize import InformationEqualizer
from .kb import EnergyKnowledgeBase
from .qubo_select import RRPQuboSelector


class PRISMKB:
    def __init__(self, d_equal="auto", k_select=0.6, enc_kwargs=None, qubo_kwargs=None,
                 kb_kwargs=None, equalize=True, temporal=True, seed=0):
        self.d_equal = d_equal
        self.k_select = k_select
        self.enc_kwargs = enc_kwargs or {}
        self.qubo_kwargs = qubo_kwargs or {}
        self.kb_kwargs = kb_kwargs or {}
        self.equalize = equalize
        self.temporal = temporal
        self.seed = seed

    # ---------------------------------------------------------------- encode
    def fit_encoders(self, data: dict):
        self.mods_ = list(data)
        self.encoders_ = {}
        for i, m in enumerate(self.mods_):
            enc = UnifiedDynamicalEncoder(seed=self.seed + i, **self.enc_kwargs)
            samples = data[m]
            if not self.temporal:
                samples = [None if s is None else np.asarray(s).reshape(-1, np.asarray(s).shape[-1]).mean(0)
                           if np.asarray(s).ndim == 2 else s for s in samples]
            self.encoders_[m] = enc.fit(samples)
        return self

    def encode(self, data: dict):
        """Raw -> unified embeddings (dict of n x p_m arrays). Records timing."""
        out, self.encode_time_ = {}, {}
        for m in self.mods_:
            samples = data[m]
            if not self.temporal:
                samples = [None if s is None else np.asarray(s).reshape(-1, np.asarray(s).shape[-1]).mean(0)
                           if np.asarray(s).ndim == 2 else s for s in samples]
            t = time.perf_counter()
            out[m] = self.encoders_[m].transform(samples)
            self.encode_time_[m] = (time.perf_counter() - t) / max(len(samples), 1)
        return out

    # ---------------------------------------------------------------- fit
    def fit(self, data=None, y=None, emb=None):
        """Either raw `data` or pre-computed `emb` (from encode) may be given."""
        y = np.asarray(y)
        if emb is None:
            self.fit_encoders(data)
            emb = self.encode(data)
        Z, groups, names = self._equalize_fit(emb)
        k = int(round(self.k_select * Z.shape[1])) if self.k_select < 1 else int(self.k_select)
        sel = RRPQuboSelector(k=max(2, min(k, Z.shape[1])), seed=self.seed, **self.qubo_kwargs)
        sel.fit(Z, y, groups)
        self.selector_ = sel
        self.mask_ = sel.mask_
        Zs = Z[:, self.mask_]
        g = groups[self.mask_]
        self.blocks_ = [np.where(g == b)[0] for b in range(len(self.mods_))]
        self.sel_names_ = [names[i] for i in np.where(self.mask_)[0]]
        self.kb_ = EnergyKnowledgeBase(**self.kb_kwargs).fit(
            Zs, y, self.blocks_, block_names=self.mods_, feature_names=self.sel_names_)
        # per-modality columns needed at inference (complexity reduction)
        self.cols_ = {m: np.where(self.mask_[groups == b])[0] for b, m in enumerate(self.mods_)}
        self.groups_ = groups
        return self

    def _equalize_fit(self, emb):
        self.eq_ = {}
        n = min(int((~np.isnan(emb[m]).any(1)).sum()) for m in self.mods_)
        # one common size for ALL modalities, growing with the sample (equal information budget)
        self.d_ = int(np.clip(round(n / 4), 16, 256)) if self.d_equal == "auto" else int(self.d_equal)
        Zs, groups, names = [], [], []
        for b, m in enumerate(self.mods_):
            F = emb[m]
            if self.equalize:
                eq = InformationEqualizer(self.d_).fit(F)
                Z = eq.transform(F)
            else:  # ablation: unequal sizes & variances (PCA keeping 90 % variance, no whitening)
                eq = InformationEqualizer(d=256, eps=0.0).fit(F)
                kk = max(1, int(np.searchsorted(np.cumsum(eq.lam_) / eq.lam_.sum() * eq.explained_, 0.9)) + 1)
                eq.W_ = eq.W_[:, :kk] * np.sqrt(eq.lam_[:kk])  # undo whitening
                eq.k_ = kk
                eq.d = kk
                Z = eq.transform(F)
            self.eq_[m] = eq
            Zs.append(Z)
            groups += [b] * Z.shape[1]
            names += [f"{m}:pc{j}" for j in range(Z.shape[1])]
        return np.hstack(Zs), np.array(groups), names

    def _equalize_transform(self, emb, pruned=False):
        Zs = []
        for m in self.mods_:
            eq = self.eq_[m]
            if self.equalize:
                if pruned:
                    cols = self.cols_[m]
                    cols_valid = cols[cols < eq.k_]
                    Z = np.zeros((len(emb[m]), len(cols)))
                    if len(cols_valid):
                        Z[:, :len(cols_valid)] = eq.transform(emb[m], cols_valid)
                    Z[np.isnan(emb[m]).any(1)] = np.nan
                else:
                    Z = eq.transform(emb[m])
            else:
                Z = eq.transform(emb[m])
            Zs.append(Z)
        return np.hstack(Zs)

    # ---------------------------------------------------------------- inference
    def transform(self, data=None, emb=None):
        if emb is None:
            emb = self.encode(data)
        return self._equalize_transform(emb)[:, self.mask_]

    def predict_proba(self, data=None, emb=None):
        return self.kb_.predict_proba(self.transform(data, emb))

    def predict(self, data=None, emb=None):
        return self.kb_.predict(self.transform(data, emb))

    def explain(self, data=None, emb=None, index=0, case_ids=None):
        Z = self.transform(data, emb)
        return self.kb_.explain(Z[index], case_ids=case_ids)

    # ---------------------------------------------------------------- KB export
    def knowledge_base(self):
        kb = self.kb_
        return {
            "modalities": self.mods_,
            "modality_weights": dict(zip(kb.block_names_, map(float, kb.w_))),
            "modality_oof_balanced_accuracy": dict(zip(kb.block_names_, map(float, kb.modality_oof_bacc_))),
            "fused_oof_balanced_accuracy": float(kb.oof_bacc_),
            "beta": kb.beta_, "rho": kb.rho_, "temperature": float(kb.T_),
            "selected_features": self.sel_names_,
            "features_per_modality": {m: int(len(b)) for m, b in zip(self.mods_, self.blocks_)},
            "feature_reward": {n: float(r) for n, r in zip(self.sel_names_, self.selector_.reward_[self.mask_])},
            "feature_risk": {n: float(r) for n, r in zip(self.sel_names_, self.selector_.risk_[self.mask_])},
            "concepts": {f"{m}|{c}": {"n_attractors": int(len(a[0])), "basin_sizes": a[1].tolist(),
                                       "prototypes": a[0].round(4).tolist()}
                         for (m, c), a in kb.attractors_.items()},
            "skipped_modalities_at_inference": [m for m in self.mods_ if len(self.cols_[m]) == 0],
        }
