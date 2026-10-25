"""Adaptive strategy selection (directive §22).

Each trading day, choose one of K candidate strategies — or NO TRADE —
from regime features observed **before** that day's first decision. One
ridge regression per strategy predicts that strategy's day R from the
features; the selector takes the argmax if its prediction clears zero,
otherwise NO TRADE.

Evaluated **walk-forward**: the model for day d is fitted only on days
whose outcomes were complete before day d (with a one-day embargo), so
the whole selection procedure — not just a single fit — is out of
sample. Compared with each standalone strategy, with an equal-weight
blend, and with the hindsight-best choice (an *upper bound* no real
selector can reach, reported only to show how much was ever available).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt

from aurum_core.strategy_lab.engine.simulator import Trade

FloatArray = npt.NDArray[np.float64]
SELECTOR_VERSION = "adaptive-selector-v1"


def day_matrix(
    trades_by_strategy: dict[str, list[Trade]], day_of_index: npt.NDArray[np.int64]
) -> tuple[npt.NDArray[np.int64], FloatArray, list[str]]:
    """(days, R[day, strategy], names). A strategy with no trade on a day
    contributes 0 R for that day — not trading is an outcome."""
    names = sorted(trades_by_strategy)
    days = sorted(
        {
            int(day_of_index[t.decision_index])
            for ts in trades_by_strategy.values()
            for t in ts
        }
    )
    pos = {d: i for i, d in enumerate(days)}
    r = np.zeros((len(days), len(names)))
    for j, name in enumerate(names):
        for t in trades_by_strategy[name]:
            r[pos[int(day_of_index[t.decision_index])], j] += t.r_net
    return np.asarray(days, dtype=np.int64), r, names


def _ridge(x: FloatArray, y: FloatArray, l2: float) -> FloatArray:
    xb = np.c_[np.ones(len(x)), x]
    penalty = np.eye(xb.shape[1]) * l2
    penalty[0, 0] = 0.0
    return np.asarray(np.linalg.solve(xb.T @ xb + penalty, xb.T @ y), dtype=np.float64)


@dataclass(frozen=True, slots=True)
class SelectorResult:
    names: list[str]
    choice: npt.NDArray[np.int64]
    """-1 = NO TRADE."""
    daily_r: FloatArray
    summary: dict[str, Any]


def walk_forward_select(
    day_features: FloatArray,
    day_r: FloatArray,
    names: list[str],
    *,
    min_train_days: int = 60,
    l2: float = 10.0,
    embargo_days: int = 1,
    refit_every: int = 5,
) -> SelectorResult:
    n_days, k = day_r.shape
    mean = np.zeros(day_features.shape[1])
    choice = np.full(n_days, -1, dtype=np.int64)
    realised = np.zeros(n_days)
    coefs: FloatArray | None = None
    scale = np.ones(day_features.shape[1])
    evaluated = np.zeros(n_days, dtype=bool)
    for d in range(n_days):
        train_end = d - embargo_days
        if train_end < min_train_days:
            continue
        if coefs is None or d % refit_every == 0:
            xt = day_features[:train_end]
            mean = np.nanmean(xt, axis=0)
            sd = np.nanstd(xt, axis=0)
            sd = np.where(sd > 0, sd, 1.0)
            z = np.nan_to_num((xt - mean) / sd)
            coefs = np.column_stack(
                [_ridge(z, day_r[:train_end, j], l2) for j in range(k)]
            )
            scale = sd
        zd = np.nan_to_num((day_features[d] - mean) / scale)
        pred = np.r_[1.0, zd] @ coefs
        best = int(np.argmax(pred))
        evaluated[d] = True
        if pred[best] > 0:
            choice[d] = best
            realised[d] = day_r[d, best]
    ev = evaluated
    standalone = {names[j]: float(day_r[ev, j].sum()) for j in range(k)}
    summary = {
        "version": SELECTOR_VERSION,
        "days_evaluated": int(ev.sum()),
        "selector_total_r": float(realised[ev].sum()),
        "selector_mean_daily_r": float(realised[ev].mean()) if ev.any() else None,
        "no_trade_share": float(np.mean(choice[ev] == -1)) if ev.any() else None,
        "choice_share": (
            {names[j]: float(np.mean(choice[ev] == j)) for j in range(k)}
            if ev.any()
            else {}
        ),
        "standalone_total_r": standalone,
        "best_standalone_total_r": max(standalone.values()) if standalone else None,
        "equal_weight_total_r": (
            float(day_r[ev].mean(axis=1).sum()) if ev.any() else None
        ),
        "hindsight_upper_bound_total_r": (
            float(np.maximum(day_r[ev].max(axis=1), 0).sum()) if ev.any() else None
        ),
        "beats_best_standalone": (
            bool(realised[ev].sum() > max(standalone.values()))
            if standalone and ev.any()
            else None
        ),
    }
    return SelectorResult(names, choice, realised, summary)
