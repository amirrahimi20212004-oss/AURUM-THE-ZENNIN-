"""Models for trade filtering (directive §16 step 4).

Baselines first, and every learned model must beat them on decision
utility, not accuracy:

* `take_all` — the unfiltered base strategy;
* `no_trade` — the zero line;
* `logistic` — L2-regularised logistic regression, fitted by Newton's
  method (pure numpy, deterministic);
* `tree`, `forest`, `boosting` — scikit-learn, fixed `random_state`,
  shallow by default. Absent sklearn, they are reported unavailable,
  never silently replaced.

No deep learning: nothing here justifies it (directive §16).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np
import numpy.typing as npt

FloatArray = npt.NDArray[np.float64]


class Classifier(Protocol):
    name: str

    def fit(self, x: FloatArray, y: FloatArray) -> Classifier: ...

    def predict_proba(self, x: FloatArray) -> FloatArray: ...


@dataclass(slots=True)
class Standardiser:
    mean: FloatArray | None = None
    scale: FloatArray | None = None

    def fit(self, x: FloatArray) -> Standardiser:
        self.mean = np.nanmean(x, axis=0)
        sd = np.nanstd(x, axis=0)
        self.scale = np.where(sd > 0, sd, 1.0)
        return self

    def transform(self, x: FloatArray) -> FloatArray:
        assert self.mean is not None and self.scale is not None
        z = (x - self.mean) / self.scale
        return np.asarray(
            np.nan_to_num(z, nan=0.0, posinf=0.0, neginf=0.0), dtype=np.float64
        )


class ConstantModel:
    def __init__(self, name: str, p: float | None = None) -> None:
        self.name = name
        self._p = p

    def fit(self, x: FloatArray, y: FloatArray) -> ConstantModel:
        if self._p is None:
            self._p = float(np.clip(np.mean(y), 1e-6, 1 - 1e-6))
        return self

    def predict_proba(self, x: FloatArray) -> FloatArray:
        return np.full(len(x), float(self._p if self._p is not None else 0.5))


class LogisticRegression:
    """Newton-Raphson with an L2 penalty `l2` on the (standardised)
    coefficients; the intercept is unpenalised."""

    def __init__(self, l2: float = 1.0, max_iter: int = 50, tol: float = 1e-8) -> None:
        self.name = f"logistic(l2={l2:g})"
        self.l2 = l2
        self.max_iter = max_iter
        self.tol = tol
        self.coef: FloatArray | None = None
        self.scaler = Standardiser()

    def fit(self, x: FloatArray, y: FloatArray) -> LogisticRegression:
        z = self.scaler.fit(x).transform(x)
        xb = np.c_[np.ones(len(z)), z]
        w = np.zeros(xb.shape[1])
        penalty = np.full(xb.shape[1], self.l2)
        penalty[0] = 0.0
        for _ in range(self.max_iter):
            p = 1.0 / (1.0 + np.exp(-np.clip(xb @ w, -30, 30)))
            grad = xb.T @ (p - y) + penalty * w
            hess = (xb * (p * (1 - p))[:, None]).T @ xb + np.diag(penalty + 1e-9)
            step = np.linalg.solve(hess, grad)
            w = w - step
            if float(np.max(np.abs(step))) < self.tol:
                break
        self.coef = w
        return self

    def predict_proba(self, x: FloatArray) -> FloatArray:
        assert self.coef is not None
        z = self.scaler.transform(x)
        return np.asarray(
            1.0
            / (1.0 + np.exp(-np.clip(np.c_[np.ones(len(z)), z] @ self.coef, -30, 30)))
        )


class SklearnModel:
    def __init__(self, name: str, estimator: Any) -> None:
        self.name = name
        self._est = estimator
        self._scaler = Standardiser()
        self._constant: float | None = None

    def fit(self, x: FloatArray, y: FloatArray) -> SklearnModel:
        if len(np.unique(y)) < 2:
            self._constant = float(y[0]) if len(y) else 0.5
            return self
        self._est.fit(self._scaler.fit(x).transform(x), y.astype(int))
        return self

    def predict_proba(self, x: FloatArray) -> FloatArray:
        if self._constant is not None:
            return np.full(len(x), self._constant)
        proba = self._est.predict_proba(self._scaler.transform(x))
        return np.asarray(proba[:, 1], dtype=np.float64)


def build_models(names: list[str], *, seed: int) -> tuple[list[Classifier], list[str]]:
    """Returns (models, unavailable names)."""
    models: list[Classifier] = []
    unavailable: list[str] = []
    for name in names:
        if name in ("logistic", "logistic_strong"):
            model = LogisticRegression(l2=1.0 if name == "logistic" else 25.0)
            # The registry key is the name, so a model selected on the
            # development window can be rebuilt for its validation look.
            model.name = name
            models.append(model)
        elif name in ("tree", "forest", "boosting"):
            try:
                from sklearn.ensemble import (
                    GradientBoostingClassifier,
                    RandomForestClassifier,
                )
                from sklearn.tree import DecisionTreeClassifier
            except ImportError:
                unavailable.append(name)
                continue
            est: Any
            if name == "tree":
                est = DecisionTreeClassifier(
                    max_depth=3, min_samples_leaf=50, random_state=seed
                )
            elif name == "forest":
                est = RandomForestClassifier(
                    n_estimators=200,
                    max_depth=4,
                    min_samples_leaf=50,
                    random_state=seed,
                    n_jobs=1,
                )
            else:
                est = GradientBoostingClassifier(
                    n_estimators=150,
                    max_depth=2,
                    learning_rate=0.05,
                    subsample=0.8,
                    random_state=seed,
                )
            models.append(SklearnModel(name, est))
        else:
            raise ValueError(f"unknown model {name!r}")
    return models, unavailable
