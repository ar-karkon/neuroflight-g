"""Models for experiment A. Each model is fitted on a list of training
``SubjectCurves`` and predicts a (n_targets, T) array of % change for a
subject, using only that subject's gz(t), times and baseline values."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import least_squares

from neuroflight.biomedical import hemodynamics as hm
from neuroflight.ml.dataset import SubjectCurves


def _stack(train: list[SubjectCurves]) -> np.ndarray:
    return np.stack([s.y for s in train])


def _gz_level(s: SubjectCurves) -> float:
    return float(np.nanmax(s.gz))


class Model:
    name = "base"

    def fit(self, train: list[SubjectCurves]) -> "Model":
        raise NotImplementedError

    def predict(self, s: SubjectCurves) -> np.ndarray:
        raise NotImplementedError


class Zero(Model):
    name = "zero"

    def fit(self, train):
        return self

    def predict(self, s):
        return np.zeros_like(s.y)


class MeanCurve(Model):
    name = "mean_curve"

    def fit(self, train):
        self.curve = np.nanmean(_stack(train), axis=0)
        return self

    def predict(self, s):
        return self.curve.copy()


class StaticGain(Model):
    """y_v(t) = K_v * gz(t): instantaneous map from input to output, no history."""

    name = "static_gain"

    def fit(self, train):
        y = _stack(train)
        gz = np.stack([s.gz for s in train])[:, None, :]
        ok = np.isfinite(y) & (gz > 0)
        num = np.nansum(np.where(ok, y * gz, 0.0), axis=(0, 2))
        den = np.nansum(np.where(ok, gz * gz, 0.0), axis=(0, 2))
        self.k = num / den
        return self

    def predict(self, s):
        return self.k[:, None] * s.gz[None, :]


class FirstOrder(Model):
    """Per target: y = gz/g0 * [A(1 - e^{-t/tau1}) + B(1 - e^{-t/tau2})],
    a linear two-exponential step response (allows dip-and-recover)."""

    name = "first_order"

    @staticmethod
    def _curve(x, t):
        a, b, t1, t2 = x
        return a * (1 - np.exp(-t / t1)) + b * (1 - np.exp(-t / t2))

    def fit(self, train):
        self.g0 = np.mean([_gz_level(s) for s in train])
        m = np.nanmean(_stack(train), axis=0)
        t = train[0].t
        self.x = []
        for v in range(m.shape[0]):
            ok = np.isfinite(m[v])
            r = least_squares(
                lambda x: (self._curve(x, t) - m[v])[ok],
                x0=[m[v, -30:].mean(), 0.0, 5.0, 60.0],
                bounds=([-100, -100, 1.0, 1.0], [100, 100, 300.0, 300.0]),
            )
            self.x.append(r.x)
        return self

    def predict(self, s):
        scale = _gz_level(s) / self.g0
        return np.vstack([scale * self._curve(x, s.t) for x in self.x])


@dataclass
class PhysicalCache:
    """Shares physical-model fits between folds that use the same training set."""

    seed: int = 0
    warm_start: hm.Params | None = None
    fits: dict = field(default_factory=dict)

    def get(self, train: list[SubjectCurves]) -> hm.Params:
        key = frozenset(s.subject for s in train)
        if key not in self.fits:
            y = _stack(train)
            g = float(np.mean([_gz_level(s) for s in train]))
            starts = 2 if self.warm_start is not None else 8
            p, _ = hm.fit(train[0].t, y, g, starts=starts, seed=self.seed,
                          x0=self.warm_start)
            self.fits[key] = p
        return self.fits[key]


class Physical(Model):
    name = "physical"

    def __init__(self, cache: PhysicalCache):
        self.cache = cache

    def fit(self, train):
        self.params = self.cache.get(train)
        return self

    def predict(self, s):
        return hm.simulate(self.params, s.t, hm.step_input(_gz_level(s)))


def _basis(t: np.ndarray, taus) -> np.ndarray:
    return np.vstack([1.0 - np.exp(-t / tau) for tau in taus])  # (K, T)


def _ridge(X: np.ndarray, y: np.ndarray, alpha: float) -> np.ndarray:
    A = X.T @ X + alpha * np.eye(X.shape[1])
    return np.linalg.solve(A, X.T @ y)


class Hybrid(Model):
    """Physical model + ridge residual correction.

    residual_v(t) = sum_j sum_k beta_{v,j,k} * z_j * phi_k(t), where z is
    [1, standardised baseline covariates] and phi_k(t) = 1 - exp(-t/tau_k).
    The baseline covariates let the correction individualise the response.
    Alpha is chosen per target by inner leave-one-subject-out on the training
    subjects, using the physical fit of the whole training set (the physical
    model is not refitted inside this inner loop; documented approximation).
    """

    name = "hybrid"

    def __init__(self, cache: PhysicalCache, covariates, taus, alphas):
        self.phys = Physical(cache)
        self.covariates = tuple(covariates)
        self.taus = tuple(taus)
        self.alphas = tuple(alphas)

    def _features(self, s: SubjectCurves) -> np.ndarray:
        z = (s.covariate_vector(self.covariates) - self.mu) / self.sd
        z = np.concatenate([[1.0], z])
        B = _basis(s.t, self.taus)  # (K, T)
        return np.einsum("j,kt->tjk", z, B).reshape(len(s.t), -1)  # (T, J*K)

    def fit(self, train):
        self.phys.fit(train)
        cov = np.stack([s.covariate_vector(self.covariates) for s in train])
        self.mu, self.sd = cov.mean(0), cov.std(0) + 1e-9
        X = [self._features(s) for s in train]
        R = [s.y - self.phys.predict(s) for s in train]
        n_targets = train[0].y.shape[0]
        self.beta, self.alpha = [], []
        for v in range(n_targets):
            best = None
            for a in self.alphas:
                err = []
                for i in range(len(train)):
                    Xi = np.vstack([X[j] for j in range(len(train)) if j != i])
                    yi = np.concatenate([R[j][v] for j in range(len(train)) if j != i])
                    ok = np.isfinite(yi)
                    b = _ridge(Xi[ok], yi[ok], a)
                    e = R[i][v] - X[i] @ b
                    err.append(np.nanmean(e ** 2))
                score = float(np.mean(err))
                if best is None or score < best[0]:
                    best = (score, a)
            Xa = np.vstack(X)
            ya = np.concatenate([r[v] for r in R])
            ok = np.isfinite(ya)
            self.beta.append(_ridge(Xa[ok], ya[ok], best[1]))
            self.alpha.append(best[1])
        return self

    def predict(self, s):
        base = self.phys.predict(s)
        X = self._features(s)
        return base + np.vstack([X @ b for b in self.beta])


def build(name: str, cfg_raw: dict, cache: PhysicalCache) -> Model:
    h = cfg_raw["hybrid"]
    return {
        "zero": Zero,
        "mean_curve": MeanCurve,
        "static_gain": StaticGain,
        "first_order": FirstOrder,
        "physical": lambda: Physical(cache),
        "hybrid": lambda: Hybrid(cache, h["covariates"], h["basis_tau_s"], h["ridge_alphas"]),
    }[name]()
