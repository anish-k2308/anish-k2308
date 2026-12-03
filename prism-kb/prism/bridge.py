"""
Cross-cohort modality bridging: learn translators where modalities co-occur
(label-free), then complete every subject's modality profile with calibrated
uncertainty.  This is what lets cohorts that share NO subjects train one
knowledge base.

1. HemodynamicTranslator  (time level, EEG <-> BOLD, learned on simultaneous
   EEG-fMRI bridge cohorts)
       BOLD_r(t) ~ sum_k  a_k  [h * x_{r,k}](t) + b_k [h' * x_{r,k}](t)
                       + c_k  [h * g_k](t)
   x_{r,k}: log band envelope (theta/alpha/beta) of region r, g_k: its cortical mean,
   h: canonical double-gamma HRF, h': its temporal derivative.  Coefficients are
   SHARED across regions (region-agnostic neurovascular coupling) => few
   parameters, robust with ~27 people.  The inverse map (BOLD -> envelopes) uses
   the same features with the roles swapped and BOLD shifted by the HRF peak.
   Accuracy is reported leave-one-SUBJECT-out (per-region Pearson r).

2. RidgeTranslator  (subject level, between static / summary representations,
   learned on cohorts where both modalities exist; closed-form ridge with
   generalised-CV lambda).  Cross-fitted residual variance per output dimension
   = imputation uncertainty, propagated as RISK into the knowledge base.
"""
from __future__ import annotations

import glob
import os

import numpy as np
from scipy.stats import gamma


# ----------------------------------------------------------------- HRF utilities
def hrf(tr, length=32.0):
    t = np.arange(0, length, tr)
    h = gamma.pdf(t, 6) - gamma.pdf(t, 16) / 6.0
    h /= h.sum()
    dh = np.gradient(h)
    dh /= np.abs(dh).sum() + 1e-12
    return h, dh


def conv(x, k):
    """causal convolution along time (axis 0) for a 2-D array."""
    from scipy.signal import lfilter
    return lfilter(k, [1.0], x, axis=0)


def _z(a):
    return (a - a.mean(0)) / (a.std(0) + 1e-8)


# ----------------------------------------------------------------- EEG <-> BOLD
class HemodynamicTranslator:
    def __init__(self, n_bands=3, lam=1.0):
        self.n_bands, self.lam = n_bands, lam

    def _design(self, env, tr):
        """env: (T, 68*n_bands) log envelopes -> per-region design (T, 68, p)."""
        T = len(env)
        E = _z(env).reshape(T, self.n_bands, 68).transpose(0, 2, 1)       # (T, 68, B)
        g = E.mean(1, keepdims=True).repeat(68, 1)                         # cortical mean
        h, dh = hrf(tr)
        F = []
        for src in (E, g):
            flat = src.reshape(T, -1)
            F += [conv(flat, h).reshape(T, 68, -1), conv(flat, dh).reshape(T, 68, -1)]
        return np.concatenate(F, -1)                                        # (T, 68, 4B)

    def fit(self, runs):
        """runs: list of dicts(eeg (T,68B), bold (T,68), cov (68,), tr)."""
        XtX, Xty = 0, 0
        for r in runs:
            D = self._design(r["eeg"], r["tr"])
            Y = r["bold"]
            m = r["cov"]
            X = D[:, m].reshape(-1, D.shape[-1])
            y = _z(Y[:, m]).reshape(-1)
            XtX = XtX + X.T @ X
            Xty = Xty + X.T @ y
        p = XtX.shape[0]
        self.coef_ = np.linalg.solve(XtX + self.lam * np.trace(XtX) / p * np.eye(p), Xty)
        return self

    def predict_bold(self, eeg, tr):
        D = self._design(eeg, tr)
        return np.einsum("trp,p->tr", D, self.coef_)


def load_bridge(root="data/bridge"):
    runs = []
    for f in sorted(glob.glob(os.path.join(root, "*.npz"))):
        z = np.load(f)
        if len(z["bold"]) < 80:
            continue
        runs.append(dict(eeg=z["eeg"], bold=z["bold"], cov=z["cov"].astype(bool), tr=float(z["tr"]),
                         subject=os.path.basename(f).split("_")[0]))
    return runs


def loso_validate(runs, lam=1.0):
    """Leave-one-subject-out: per-run mean (over covered regions) Pearson r between
    predicted and measured BOLD.  Also returns a null from circularly shifted EEG."""
    subs = sorted({r["subject"] for r in runs})
    rs, null = [], []
    rng = np.random.default_rng(0)
    for s in subs:
        tr_runs = [r for r in runs if r["subject"] != s]
        te_runs = [r for r in runs if r["subject"] == s]
        model = HemodynamicTranslator(lam=lam).fit(tr_runs)
        for r in te_runs:
            for shuffle in (False, True):
                eeg = np.roll(r["eeg"], rng.integers(30, len(r["eeg"]) - 30), 0) if shuffle else r["eeg"]
                P = model.predict_bold(eeg, r["tr"])
                m = r["cov"]
                cc = [np.corrcoef(P[:, j], r["bold"][:, j])[0, 1] for j in np.where(m)[0]]
                (null if shuffle else rs).append(np.nanmean(cc))
    return np.array(rs), np.array(null)


# ----------------------------------------------------------------- subject-level ridge
class RidgeTranslator:
    """Z_target ~ Z_source W  (both equalised spaces); cross-fitted residual variance."""

    def __init__(self, lams=(0.1, 1.0, 10.0, 100.0, 1000.0), n_folds=5, seed=0):
        self.lams, self.n_folds, self.seed = lams, n_folds, seed

    def fit(self, Xs, Yt):
        from sklearn.model_selection import KFold
        Xs, Yt = np.asarray(Xs, float), np.asarray(Yt, float)
        self.mx_, self.sx_ = Xs.mean(0), Xs.std(0) + 1e-8
        self.my_ = Yt.mean(0)
        X = (Xs - self.mx_) / self.sx_
        Y = Yt - self.my_
        best = (np.inf, None, None)
        kf = KFold(self.n_folds, shuffle=True, random_state=self.seed)
        for lam in self.lams:
            res = np.zeros_like(Y)
            for a, b in kf.split(X):
                W = np.linalg.solve(X[a].T @ X[a] + lam * np.eye(X.shape[1]), X[a].T @ Y[a])
                res[b] = Y[b] - X[b] @ W
            mse = np.mean(res ** 2)
            if mse < best[0]:
                best = (mse, lam, res)
        _, self.lam_, res = best
        self.W_ = np.linalg.solve(X.T @ X + self.lam_ * np.eye(X.shape[1]), X.T @ Y)
        self.resid_var_ = res.var(0)                                  # imputation uncertainty
        self.r2_ = 1 - self.resid_var_ / (Y.var(0) + 1e-12)          # cross-fitted R^2 per dim
        return self

    def predict(self, Xs):
        return ((np.asarray(Xs, float) - self.mx_) / self.sx_) @ self.W_ + self.my_
