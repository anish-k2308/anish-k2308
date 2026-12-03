"""
Information Equalizer
=====================

Every modality is mapped to EXACTLY d dimensions with an (approximately) identity
covariance, so every modality enters the shared knowledge base with the same
dimensional and the same Gaussian-entropy budget:

    H(z_m) = d/2 * log(2*pi*e)   for every modality m      (whitened, d fixed)

Shrinkage whitening ( 1 / sqrt(lambda_i + eps * lambda_max) ) prevents the
amplification of noise directions with tiny variance.  Unsupervised; fit on the
training fold only.
"""
from __future__ import annotations

import numpy as np


class InformationEqualizer:
    def __init__(self, d: int = 32, eps: float = 0.05):
        self.d = d
        self.eps = eps

    def fit(self, F: np.ndarray):
        F = F[~np.isnan(F).any(1)]
        self.mu_ = F.mean(0)
        self.sd_ = F.std(0)
        self.keep_ = self.sd_ > 1e-10
        Xs = (F[:, self.keep_] - self.mu_[self.keep_]) / self.sd_[self.keep_]
        U, S, Vt = np.linalg.svd(Xs, full_matrices=False)
        lam = S ** 2 / max(len(Xs) - 1, 1)
        k = int(min(self.d, len(lam), np.sum(lam > 1e-10 * lam[0])))
        self.k_ = k
        self.lam_ = lam[:k]
        self.explained_ = float(lam[:k].sum() / lam.sum())
        self.W_ = Vt[:k].T / np.sqrt(lam[:k] + self.eps * lam[0])
        # renormalise so each retained component has unit variance on train
        Z = Xs @ self.W_
        self.post_sd_ = Z.std(0) + 1e-12
        self.W_ = self.W_ / self.post_sd_
        return self

    def transform(self, F: np.ndarray, cols=None) -> np.ndarray:
        """cols: optional subset of output components (inference-time pruning)."""
        miss = np.isnan(F).any(1)
        W = self.W_ if cols is None else self.W_[:, cols]
        Fz = np.nan_to_num(F[:, self.keep_])
        Z = ((Fz - self.mu_[self.keep_]) / self.sd_[self.keep_]) @ W
        if cols is None and self.k_ < self.d:
            Z = np.hstack([Z, np.zeros((len(Z), self.d - self.k_))])
        Z[miss] = np.nan
        return Z
