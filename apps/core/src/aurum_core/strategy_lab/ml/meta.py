"""QUANT-05: the eight-step ML framework as meta-labelling (directive §16).

1. **Universe selection** — one base strategy x instrument (the spec's
   `base_generator`), its candidate trades on the partition.
2. **Feature engineering** — point-in-time features at each candidate's
   decision bar only (regime numerics, calendar, geometry, recent moves).
3. **Time-series CV** — purged k-fold with an embargo (`ml.cv`).
4. **Modelling** — baselines (take-all, NO TRADE) plus logistic and
   tree models (`ml.models`).
5. **Evaluation** — log loss, Brier, calibration error, AUC *and* the
   decision utility in R; accuracy alone is never reported as a result.
6. **Signal creation** — a take/skip threshold chosen *inside* each
   training fold by an inner purged split; "take nothing" (NO TRADE) is
   a legitimate choice whenever no threshold helps in the inner fold.
7. **Backtesting** — out-of-fold taken trades, net of costs, compared
   with the unfiltered strategy and with random filters at the same take
   rate (the control).
8. **Portfolio analysis** — the taken trades' daily R series feed
   `portfolio.analysis` like any other strategy.

Feature selection and hyperparameters are fixed in advance or chosen
inside the training folds; nothing is tuned on a test fold.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import numpy.typing as npt

from aurum_core.strategy_lab.engine.simulator import Trade
from aurum_core.strategy_lab.ml.cv import purged_kfold
from aurum_core.strategy_lab.ml.models import Classifier, ConstantModel, build_models
from aurum_core.strategy_lab.regime.features import RegimeFrame
from aurum_core.strategy_lab.strategies.base import StrategyContext

FloatArray = npt.NDArray[np.float64]
ML_FEATURES_VERSION = "ml-features-v1"
THRESHOLD_QUANTILES = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)
MIN_TAKEN_FOR_THRESHOLD = 20
NO_TRADE_THRESHOLD = 1.01


def trade_features(
    ctx: StrategyContext, regimes: RegimeFrame, trades: list[Trade]
) -> tuple[FloatArray, list[str]]:
    idx = np.asarray([t.decision_index for t in trades], dtype=np.int64)
    b = ctx.bars
    a = ctx.atr(14)
    pd = ctx.prior_day("ny_17")
    cols: dict[str, FloatArray] = {}
    for name, values in sorted(regimes.numeric.items()):
        cols[f"regime.{name}"] = values[idx]
    minute = ctx.cal.ny_minute[idx].astype(np.float64)
    cols["cal.ny_minute_sin"] = np.sin(2 * math.pi * minute / 1440)
    cols["cal.ny_minute_cos"] = np.cos(2 * math.pi * minute / 1440)
    cols["cal.weekday"] = ctx.cal.ny_weekday[idx].astype(np.float64)
    cols["geom.direction"] = np.asarray([t.direction for t in trades], dtype=np.float64)
    with np.errstate(invalid="ignore", divide="ignore"):
        cols["geom.stop_atr"] = np.asarray([t.risk for t in trades]) / a[idx]
        for k in (1, 6, 24):
            prev = np.where(idx - k >= 0, b.close[np.maximum(idx - k, 0)], np.nan)
            cols[f"move.ret_{k}_atr"] = (b.close[idx] - prev) / a[idx]
        cols["level.dist_pdh_atr"] = (b.close[idx] - pd.prev_high[idx]) / pd.daily_atr[
            idx
        ]
        cols["level.dist_pdl_atr"] = (b.close[idx] - pd.prev_low[idx]) / pd.daily_atr[
            idx
        ]
        cols["level.day_range_atr"] = (
            pd.day_high_so_far[idx] - pd.day_low_so_far[idx]
        ) / pd.daily_atr[idx]
    names = list(cols)
    x = np.column_stack([cols[n] for n in names]).astype(np.float64)
    return x, names


def _log_loss(p: FloatArray, y: FloatArray) -> float:
    q = np.clip(p, 1e-6, 1 - 1e-6)
    return float(-np.mean(y * np.log(q) + (1 - y) * np.log(1 - q)))


def _auc(p: FloatArray, y: FloatArray) -> float | None:
    pos, neg = p[y == 1], p[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return None
    order = np.argsort(np.r_[pos, neg], kind="stable")
    ranks = np.empty(len(order))
    ranks[order] = np.arange(1, len(order) + 1)
    return float(
        (ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2)
        / (len(pos) * len(neg))
    )


def calibration(p: FloatArray, y: FloatArray, bins: int = 10) -> dict[str, Any]:
    edges = np.linspace(0, 1, bins + 1)
    which = np.clip(np.digitize(p, edges) - 1, 0, bins - 1)
    table = []
    ece = 0.0
    for k in range(bins):
        mask = which == k
        if mask.any():
            conf, acc = float(p[mask].mean()), float(y[mask].mean())
            ece += mask.mean() * abs(conf - acc)
            table.append(
                {
                    "bin": k,
                    "n": int(mask.sum()),
                    "mean_p": round(conf, 4),
                    "win_rate": round(acc, 4),
                }
            )
    return {"ece": round(float(ece), 5), "bins": table}


def choose_threshold(
    model: Classifier,
    x: FloatArray,
    y: FloatArray,
    r: FloatArray,
    start: npt.NDArray[np.int64],
    end: npt.NDArray[np.int64],
    embargo_ns: int,
) -> float:
    """Inner purged split of the *training* data: fit on the earlier
    part, choose the threshold that maximises total net R on the later
    part. NO_TRADE_THRESHOLD when nothing beats taking nothing."""
    n = len(y)
    cut = int(n * 0.7)
    if cut < 30 or n - cut < MIN_TAKEN_FOR_THRESHOLD:
        return 0.0
    t0 = int(start[cut])
    inner_train = np.flatnonzero(end[:cut] < t0 - embargo_ns)
    if len(inner_train) < 30:
        return 0.0
    model.fit(x[inner_train], y[inner_train])
    p_val = model.predict_proba(x[cut:])
    r_val = r[cut:]
    best_t, best_u = NO_TRADE_THRESHOLD, 0.0
    for q in THRESHOLD_QUANTILES:
        t = float(np.quantile(p_val, q)) if q > 0 else 0.0
        taken = p_val >= t
        if taken.sum() < MIN_TAKEN_FOR_THRESHOLD:
            continue
        u = float(r_val[taken].sum())
        if u > best_u:
            best_t, best_u = t, u
    return best_t


@dataclass(frozen=True, slots=True)
class MetaResult:
    model: str
    oof_proba: FloatArray
    taken: npt.NDArray[np.bool_]
    metrics: dict[str, Any]


def run_meta(
    trades: list[Trade],
    x: FloatArray,
    *,
    model_names: list[str],
    n_folds: int,
    embargo_ns: int,
    seed: int,
    n_random_filters: int = 200,
) -> tuple[list[MetaResult], dict[str, Any]]:
    order = np.argsort([t.entry_ns for t in trades], kind="stable")
    trades = [trades[i] for i in order]
    x = x[order]
    r = np.asarray([t.r_net for t in trades], dtype=np.float64)
    y = (r > 0).astype(np.float64)
    start = np.asarray([t.entry_ns for t in trades], dtype=np.int64)
    end = np.asarray([t.exit_ns for t in trades], dtype=np.int64)
    learned, unavailable = build_models(model_names, seed=seed)
    candidates: list[Classifier] = [
        ConstantModel("take_all", 1.0),
        ConstantModel("no_trade", 0.0),
        *learned,
    ]
    folds = list(purged_kfold(start, end, n_folds=n_folds, embargo_ns=embargo_ns))
    rng = np.random.Generator(np.random.PCG64(seed))
    out: list[MetaResult] = []
    for model in candidates:
        proba = np.full(len(y), np.nan)
        taken = np.zeros(len(y), dtype=bool)
        thresholds = []
        for fold in folds:
            tr, te = fold.train, fold.test
            if model.name == "take_all":
                proba[te], taken[te] = 1.0, True
                continue
            if model.name == "no_trade":
                proba[te] = 0.0
                continue
            threshold = choose_threshold(
                model, x[tr], y[tr], r[tr], start[tr], end[tr], embargo_ns
            )
            thresholds.append(threshold)
            model.fit(x[tr], y[tr])
            proba[te] = model.predict_proba(x[te])
            taken[te] = proba[te] >= threshold
        scored = np.isfinite(proba)
        n_taken = int(taken.sum())
        mean_taken = float(r[taken].mean()) if n_taken else None
        rand_means = []
        if 0 < n_taken < len(r):
            for _ in range(n_random_filters):
                pick = rng.choice(len(r), size=n_taken, replace=False)
                rand_means.append(float(r[pick].mean()))
        metrics: dict[str, Any] = {
            "n_candidates": len(r),
            "n_taken": n_taken,
            "take_rate": round(n_taken / len(r), 4) if len(r) else None,
            "mean_r_taken": mean_taken,
            "total_r_taken": float(r[taken].sum()),
            "mean_r_all": float(r.mean()),
            "improvement_r_per_trade": (
                (mean_taken - float(r.mean())) if mean_taken is not None else None
            ),
            "random_filter_p": (
                (1 + sum(v >= (mean_taken or -math.inf) for v in rand_means))
                / (len(rand_means) + 1)
                if rand_means
                else None
            ),
            "thresholds": [round(t, 4) for t in thresholds],
        }
        if model.name not in ("take_all", "no_trade") and scored.any():
            metrics["log_loss"] = round(_log_loss(proba[scored], y[scored]), 5)
            metrics["brier"] = round(
                float(np.mean((proba[scored] - y[scored]) ** 2)), 5
            )
            metrics["auc"] = _auc(proba[scored], y[scored])
            metrics["calibration"] = calibration(proba[scored], y[scored])
            base_rate = float(np.mean(y))
            metrics["brier_baseline_constant"] = round(
                float(np.mean((base_rate - y) ** 2)), 5
            )
        out.append(MetaResult(model.name, proba, taken, metrics))
    info = {
        "features_version": ML_FEATURES_VERSION,
        "n_folds": len(folds),
        "purged_per_fold": [f.purged for f in folds],
        "embargoed_per_fold": [f.embargoed for f in folds],
        "unavailable_models": unavailable,
        "win_base_rate": float(np.mean(y)) if len(y) else None,
    }
    return out, info
