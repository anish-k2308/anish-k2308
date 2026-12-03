"""
Unified Static-Temporal Dynamical Encoder (USTDE)
=================================================

One training-free map for EVERY modality:

    X  (T x C)   -- a time series (EEG: T samples x C channels, fMRI: T TRs x C ROIs)
    x  (C,)      -- a static vector (sMRI morphometry, genotype, expression) == T = 1

Pipeline per temporal scale s (coarse-graining window w_s):

 1. Delay/velocity embedding (Takens):     e_t = [x_t , (x_t - x_{t-1}) / sigma_v]
    For a static vector (T = 1) the velocity is identically 0, so the SAME
    formula degrades gracefully to the static case (we skip the zero block for
    speed; this is mathematically identical because W [x, 0] = W_x x).
 2. Orthogonal random Fourier features (training-free kernel feature map):
        z(e) = sqrt(1/m) [cos(e W), sin(e W)]     W ~ ORF(sigma)
 3. Static (distributional) code   -> kernel mean embedding  mu = mean_t z(e_t)
 3b. Second-order (connectivity) code  -> log-Euclidean tangent vector of the
    Ledoit-Wolf shrinkage channel covariance (Riemannian geometry of SPD matrices;
    Barachant 2012 / Pervaiz 2020).  For T = 1 the covariance is 0 -> skipped.
 4. Temporal (dynamical) code      -> finite-rank Koopman operator A in a fixed
    random r-dim sub-space of the RFF space (EDMD, Williams et al. 2015),
    its spectrum (log|lambda|: decay, |arg lambda|: frequency) and the
    second-order fluctuation covariance.  For a static input these are 0.

Nothing is learned from labels.  `fit` only estimates normalisation constants
and the median-heuristic bandwidth (unsupervised).
"""
from __future__ import annotations

import numpy as np
from sklearn.covariance import ledoit_wolf


def as_2d(x) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = x[None, :]
    if x.ndim != 2:
        raise ValueError("each sample must be (C,) or (T, C)")
    return x


def coarse_grain(x: np.ndarray, w: int) -> np.ndarray:
    if w <= 1 or x.shape[0] < 2 * w:
        return x
    T = (x.shape[0] // w) * w
    return x[:T].reshape(T // w, w, x.shape[1]).mean(1)


def orthogonal_random_features(d: int, m: int, rng: np.random.Generator) -> np.ndarray:
    """Orthogonal Random Features (Yu et al., NeurIPS 2016): lower-variance RFF."""
    blocks, n = [], 0
    while n < m:
        q, _ = np.linalg.qr(rng.standard_normal((d, d)))
        s = np.sqrt(rng.chisquare(d, size=d))
        blocks.append(q * s[None, :])  # columns scaled
        n += d
    return np.hstack(blocks)[:, :m]  # (d, m)


class UnifiedDynamicalEncoder:
    def __init__(self, n_rff: int = 256, rank: int = 8, scales=(1, 4),
                 ridge: float = 1e-3, max_bw_samples: int = 2000, max_linear: int = 512,
                 connectivity: bool = True, seed: int = 0):
        self.connectivity = connectivity
        self.n_rff = n_rff
        self.rank = rank
        self.scales = tuple(scales)
        self.ridge = ridge
        self.max_bw_samples = max_bw_samples
        self.max_linear = max_linear
        self.seed = seed

    # ------------------------------------------------------------------ fit
    def fit(self, samples, rows_per_subject: int = 2000):
        """Unsupervised: normalisation constants + median-heuristic bandwidths.
        Statistics use at most `rows_per_subject` random time points per subject,
        so memory is bounded for long recordings (EEG)."""
        rng = np.random.default_rng(self.seed)
        xs = [as_2d(s) for s in samples if s is not None]
        sub = lambda a: a if len(a) <= rows_per_subject else a[np.sort(rng.choice(len(a), rows_per_subject, replace=False))]
        allx = np.concatenate([sub(x) for x in xs], 0)
        self.mean_ = allx.mean(0)
        self.std_ = allx.std(0) + 1e-8
        self.C_ = allx.shape[1]
        del allx
        self.temporal_ = any(x.shape[0] > 1 for x in xs)
        self.scales_ = self.scales if self.temporal_ else (1,)
        m = self.n_rff // 2
        self.params_ = []
        for w in self.scales_:
            # contiguous segments keep the velocity term valid while bounding memory
            embs = []
            for x in xs:
                xc = coarse_grain(self._norm(x), w)
                if len(xc) > rows_per_subject:
                    st = rng.integers(0, len(xc) - rows_per_subject)
                    xc = xc[st:st + rows_per_subject]
                embs.append(self._delay(xc, None))
            if self.temporal_:
                v = np.concatenate([e[:, self.C_:] for e in embs], 0)
                vstd = v.std(0) + 1e-8
                del v
            else:
                vstd = None
            embs = [self._scale_v(e, vstd) for e in embs]
            E = np.concatenate(embs, 0)
            del embs
            idx = rng.choice(len(E), size=min(len(E), self.max_bw_samples), replace=False)
            S = E[idx]
            dE = E.shape[1]
            del E
            # median heuristic on a random subset of pairs
            a = rng.integers(0, len(S), 4000)
            b = rng.integers(0, len(S), 4000)
            d = np.linalg.norm(S[a] - S[b], axis=1)
            sigma = np.median(d[d > 0]) if np.any(d > 0) else 1.0
            W = orthogonal_random_features(dE, m, rng) / sigma
            P, _ = np.linalg.qr(rng.standard_normal((2 * m, self.rank)))
            # first moment (linear kernel part); Johnson-Lindenstrauss sketch if very wide
            JL = None if dE <= self.max_linear else rng.standard_normal((dE, self.max_linear)) / np.sqrt(self.max_linear)
            self.params_.append(dict(w=w, vstd=vstd, W=W, P=P, JL=JL))
        return self

    # ------------------------------------------------------------ internals
    def _norm(self, x):
        return (x - self.mean_) / self.std_

    def _delay(self, x, _):
        if not self.temporal_:
            return x  # velocity block is identically zero -> dropped (exact)
        v = np.vstack([np.zeros((1, x.shape[1])), np.diff(x, axis=0)])
        return np.hstack([x, v])

    def _scale_v(self, e, vstd):
        if vstd is None:
            return e
        e = e.copy()
        e[:, self.C_:] /= vstd
        return e

    def _rff(self, e, W):
        u = e @ W
        return np.hstack([np.cos(u), np.sin(u)]) / np.sqrt(W.shape[1])

    def _koopman(self, Z, P):
        r = self.rank
        n_dyn = r * r + 2 * r + r * (r + 1) // 2
        if Z.shape[0] < 3:
            return np.zeros(n_dyn)
        Y = (Z - Z.mean(0)) @ P
        Y0, Y1 = Y[:-1], Y[1:]
        G = Y0.T @ Y0
        A = np.linalg.solve(G + self.ridge * np.trace(G) / r * np.eye(r) + 1e-12 * np.eye(r), Y0.T @ Y1)
        lam = np.linalg.eigvals(A)
        order = np.argsort(-np.abs(lam))
        lam = lam[order]
        cov = (Y.T @ Y) / len(Y)
        iu = np.triu_indices(r)
        return np.concatenate([A.ravel(), np.log(np.abs(lam) + 1e-8), np.abs(np.angle(lam)),
                               np.log(np.abs(cov[iu]) + 1e-8) * np.sign(cov[iu])])

    def _tangent(self, x):
        C = x.shape[1]
        iu = np.triu_indices(C)
        if x.shape[0] < 3:
            return np.zeros(len(iu[0]))
        S, _ = ledoit_wolf(x)
        w, V = np.linalg.eigh(S + 1e-6 * np.trace(S) / C * np.eye(C))
        L = (V * np.log(np.clip(w, 1e-10, None))) @ V.T
        L = L * (np.sqrt(2) - (np.sqrt(2) - 1) * np.eye(C))  # off-diagonals x sqrt(2) (isometry)
        return L[iu]

    # ------------------------------------------------------------ transform
    def transform_one(self, x):
        x = self._norm(as_2d(x))
        feats = []
        for p in self.params_:
            e = self._scale_v(self._delay(coarse_grain(x, p["w"]), None), p["vstd"])
            Z = self._rff(e, p["W"])
            m1 = e.mean(0) if p["JL"] is None else e.mean(0) @ p["JL"]
            feats.append(m1)                        # first moment (linear kernel)
            feats.append(Z.mean(0))                 # static / distributional code (RBF KME)
            if self.temporal_:
                feats.append(self._koopman(Z, p["P"]))  # dynamical code
                if self.connectivity:
                    feats.append(self._tangent(e[:, :self.C_]))  # second-order code
        return np.concatenate(feats)

    def transform(self, samples):
        out = []
        for s in samples:
            out.append(None if s is None else self.transform_one(s))
        dim = next(o.shape[0] for o in out if o is not None)
        return np.vstack([np.full(dim, np.nan) if o is None else o for o in out])

    def feature_names(self):
        names = []
        r = self.rank
        for p in self.params_:
            w = p["w"]
            dl = (self.C_ * (2 if self.temporal_ else 1)) if p["JL"] is None else self.max_linear
            names += [f"s{w}:mom{i}" for i in range(dl)]
            names += [f"s{w}:kme{i}" for i in range(self.n_rff)]
            if self.temporal_:
                names += [f"s{w}:koopA{i}" for i in range(r * r)]
                names += [f"s{w}:decay{i}" for i in range(r)]
                names += [f"s{w}:freq{i}" for i in range(r)]
                names += [f"s{w}:fluct{i}" for i in range(r * (r + 1) // 2)]
                if self.connectivity:
                    iu = np.triu_indices(self.C_)
                    names += [f"s{w}:conn{a}-{b}" for a, b in zip(*iu)]
        return names
