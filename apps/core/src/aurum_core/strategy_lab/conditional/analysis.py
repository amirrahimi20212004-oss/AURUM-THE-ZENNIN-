"""Conditional edge discovery: *when* does a strategy work? (P836 §4)

A strategy that loses unconditionally can still carry an edge inside an
observable condition — or, far more often, appear to, because one of a
dozen buckets is always best in hindsight. Everything here is built so
the second case is caught:

A. **Unconditional** net expectancy, with a block-bootstrap CI.
B. **Descriptive** per-condition buckets on the whole sample. Labelled
   in-sample; never evidence (the cut points saw every trade).
C. **Does the condition predict?** Chronological walk-forward. In each
   fold the bucket edges *and* the chosen bucket come from the training
   trades only; the test trades are then filtered by that frozen rule.
   Out-of-sample rank correlation (sign learned on train) is reported
   beside it.
D. **Simple models** of conditional expectancy: ridge regression on all
   conditions, and the per-regime mean. Fitted on training folds only.
E. **NO TRADE** is always a legal answer: a fold whose best training
   bucket (or prediction) does not clear the economic floor takes
   nothing, and that is recorded, not overridden.
F. **Filtered vs unfiltered** on the same out-of-sample trades, against
   a random filter that keeps the same number of trades in each fold
   (the control: any filter that keeps fewer trades looks better by
   chance about half the time).
G. Chronological validation is the walk-forward itself (purged, with an
   embargo) plus a single frozen look at the validation partition,
   driven by `orchestration.conditional_runs`.
H. **Cost sensitivity**: every out-of-sample figure at 0.5x-3x costs.

Multiple testing: one experiment tests ~15 filters; Benjamini-Hochberg
q-values over their control p-values decide which may be called
PROMISING. All thresholds are UNVALIDATED (docs/85 §9).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import numpy.typing as npt

from aurum_core.strategy_lab.conditional.features import ConditionTable
from aurum_core.strategy_lab.ml.cv import Fold, walk_forward_blocks
from aurum_core.strategy_lab.ml.models import Standardiser
from aurum_core.strategy_lab.validation.statistics import (
    benjamini_hochberg,
    circular_block_bootstrap,
)
from aurum_core.strategy_lab.validation.verdict import (
    FDR_Q,
    MIN_ECONOMIC_EDGE_R,
    MIN_TRADES_DEV,
    STRESS_COST_MULTIPLIER,
)

FloatArray = npt.NDArray[np.float64]
IntArray = npt.NDArray[np.int64]
BoolArray = npt.NDArray[np.bool_]

ANALYSIS_VERSION = "conditional-analysis-v1"
N_BUCKETS = 3
MIN_BUCKET_TRAIN_TRADES = 30
"""A bucket needs this many training trades before it may be chosen."""
N_RANDOM_FILTERS = 500
RIDGE_ALPHA = 10.0
WINSOR_QUANTILES = (0.01, 0.99)
MIN_MODEL_TRAIN_TRADES = 50
MIN_STABILITY = 0.5
"""Share of folds (that took trades) in which filtering helped."""
COST_MULTIPLIERS = (0.5, 1.0, 1.5, 2.0, 3.0)
DEFAULT_FOLDS = 6
DEFAULT_EMBARGO_NS = 86_400 * 1_000_000_000
NO_TRADE = "NO_TRADE"


# ----------------------------------------------------------------- helpers
def rank(x: FloatArray) -> FloatArray:
    """Average ranks (ties share the mean rank), 0-based."""
    order = np.argsort(x, kind="stable")
    ranks = np.empty(len(x))
    ranks[order] = np.arange(len(x), dtype=np.float64)
    _, inverse, counts = np.unique(x, return_inverse=True, return_counts=True)
    if (counts > 1).any():
        sums = np.bincount(inverse, weights=ranks)
        ranks = (sums / counts)[inverse]
    return ranks


def spearman(x: FloatArray, y: FloatArray) -> float | None:
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 10:
        return None
    rx, ry = rank(x[ok]), rank(y[ok])
    sx, sy = rx.std(), ry.std()
    if sx == 0 or sy == 0:
        return None
    return float(np.mean((rx - rx.mean()) * (ry - ry.mean())) / (sx * sy))


def tercile_edges(values: FloatArray) -> FloatArray | None:
    v = values[np.isfinite(values)]
    if len(v) < N_BUCKETS * MIN_BUCKET_TRAIN_TRADES:
        return None
    edges = np.quantile(v, np.linspace(0, 1, N_BUCKETS + 1)[1:-1])
    if len(np.unique(edges)) < len(edges):
        return None  # degenerate (heavily tied) feature: no clean buckets
    return np.asarray(edges, dtype=np.float64)


def bucket_codes(values: FloatArray, edges: FloatArray) -> IntArray:
    """-1 for NaN, else 0 .. len(edges)."""
    codes = np.searchsorted(edges, values, side="right").astype(np.int64)
    return np.where(np.isfinite(values), codes, -1)


def _bucket_label(
    kind: str, edges: FloatArray | None, code: int, names: tuple[str, ...]
) -> str:
    if kind == "categorical":
        return names[code] if 0 <= code < len(names) else str(code)
    assert edges is not None
    lo = "-inf" if code == 0 else f"{edges[code - 1]:.4g}"
    hi = "+inf" if code == len(edges) else f"{edges[code]:.4g}"
    return f"T{code + 1} [{lo}, {hi})"


def _stats(r: FloatArray) -> dict[str, Any]:
    if len(r) == 0:
        return {"n": 0, "mean_r": None, "total_r": 0.0, "win_rate": None}
    return {
        "n": len(r),
        "mean_r": round(float(r.mean()), 5),
        "total_r": round(float(r.sum()), 4),
        "win_rate": round(float((r > 0).mean()), 4),
    }


def cost_scaled(table: ConditionTable, multiplier: float) -> FloatArray:
    """Net R at `multiplier` x the base cost, holding fills fixed.

    `r_gross - r_net` is the cost each trade paid in R. Scaling it is an
    approximation: a wider spread can also change which stop orders
    trigger. The base experiment re-simulates at each multiplier for the
    unfiltered strategy; this is used for the *filtered* subsets only.
    """
    cost = table.r_gross - table.r_net
    return np.asarray(table.r_gross - multiplier * cost, dtype=np.float64)


# ---------------------------------------------------------------------- A, B
def unconditional(table: ConditionTable, *, seed: int) -> dict[str, Any]:
    boot = circular_block_bootstrap(table.r_net, seed=seed)
    return _stats(table.r_net) | {
        "mean_r_gross": round(float(table.r_gross.mean()), 5) if len(table) else None,
        "bootstrap_ci": (
            [round(boot.ci_low, 5), round(boot.ci_high, 5)] if boot else None
        ),
        "bootstrap_p_le_zero": round(boot.p_value_le_zero, 5) if boot else None,
        "cost_sensitivity_mean_r": {
            f"{k:g}": _stats(cost_scaled(table, k))["mean_r"] for k in COST_MULTIPLIERS
        },
    }


def describe(table: ConditionTable) -> dict[str, Any]:
    """B. In-sample buckets, cut on the whole sample: descriptive only."""
    out: dict[str, Any] = {
        "label": "DESCRIPTIVE, IN-SAMPLE: bucket edges saw every trade; not evidence",
        "numeric": {},
        "categorical": {},
    }
    for name, values in table.numeric.items():
        edges = tercile_edges(values)
        if edges is None:
            out["numeric"][name] = {"skipped": "too few finite values or degenerate"}
            continue
        codes = bucket_codes(values, edges)
        out["numeric"][name] = {
            _bucket_label("numeric", edges, k, ()): _stats(table.r_net[codes == k])
            for k in range(N_BUCKETS)
        } | {"unknown": _stats(table.r_net[codes == -1])}
    for name, codes in table.categorical.items():
        names = table.category_names[name]
        out["categorical"][name] = {
            _bucket_label("categorical", None, int(k), names): _stats(
                table.r_net[codes == k]
            )
            for k in np.unique(codes).tolist()
        }
    return out


# ------------------------------------------------------------------ filters
@dataclass(slots=True)
class FilterRun:
    name: str
    kind: str
    """condition | model"""
    taken: BoolArray
    tested: BoolArray
    fold_of: IntArray
    choices: list[str] = field(default_factory=list)
    fold_ic: list[float | None] = field(default_factory=list)
    predictions: FloatArray | None = None


def folds_for(
    table: ConditionTable,
    *,
    n_folds: int = DEFAULT_FOLDS,
    embargo_ns: int = DEFAULT_EMBARGO_NS,
    min_train: int = MIN_MODEL_TRAIN_TRADES,
) -> list[Fold]:
    return list(
        walk_forward_blocks(
            table.start_ns,
            table.end_ns,
            n_blocks=n_folds,
            min_train=min_train,
            embargo_ns=embargo_ns,
        )
    )


def _empty_run(name: str, kind: str, n: int) -> FilterRun:
    return FilterRun(
        name,
        kind,
        np.zeros(n, dtype=bool),
        np.zeros(n, dtype=bool),
        np.full(n, -1, dtype=np.int64),
    )


def condition_rule(
    values: FloatArray | IntArray,
    r_train: FloatArray,
    *,
    kind: str,
    names: tuple[str, ...] = (),
) -> tuple[str, FloatArray | None, int | None]:
    """Fit the single-condition rule on training trades: (label, edges,
    chosen code). Chosen code is None for NO TRADE."""
    if kind == "numeric":
        edges = tercile_edges(np.asarray(values, dtype=np.float64))
        if edges is None:
            return NO_TRADE, None, None
        codes = bucket_codes(np.asarray(values, dtype=np.float64), edges)
    else:
        edges = None
        codes = np.asarray(values, dtype=np.int64)
    best_code, best_mean = None, MIN_ECONOMIC_EDGE_R
    for k in sorted(set(codes.tolist()) - {-1}):
        sel = r_train[codes == k]
        if len(sel) < MIN_BUCKET_TRAIN_TRADES:
            continue
        mean = float(sel.mean())
        if mean > best_mean:
            best_code, best_mean = int(k), mean
    if best_code is None:
        return NO_TRADE, edges, None
    return _bucket_label(kind, edges, best_code, names), edges, best_code


def apply_rule(
    values: FloatArray | IntArray,
    *,
    kind: str,
    edges: FloatArray | None,
    code: int | None,
) -> BoolArray:
    if code is None:
        return np.zeros(len(values), dtype=bool)
    if kind == "numeric":
        assert edges is not None
        return np.asarray(
            bucket_codes(np.asarray(values, dtype=np.float64), edges) == code
        )
    return np.asarray(np.asarray(values) == code)


def run_condition(table: ConditionTable, name: str, folds: list[Fold]) -> FilterRun:
    kind = "numeric" if name in table.numeric else "categorical"
    values = table.numeric[name] if kind == "numeric" else table.categorical[name]
    names = table.category_names.get(name, ())
    run = _empty_run(name, "condition", len(table))
    for k, fold in enumerate(folds):
        tr, te = fold.train, fold.test
        label, edges, code = condition_rule(
            values[tr], table.r_net[tr], kind=kind, names=names
        )
        run.choices.append(label)
        run.tested[te] = True
        run.fold_of[te] = k
        run.taken[te] = apply_rule(values[te], kind=kind, edges=edges, code=code)
        if kind == "numeric":
            v = np.asarray(values, dtype=np.float64)
            sign_ic = spearman(v[tr], table.r_net[tr])
            test_ic = spearman(v[te], table.r_net[te])
            run.fold_ic.append(
                None
                if sign_ic is None or test_ic is None
                else round(math.copysign(1.0, sign_ic) * test_ic, 5)
            )
    return run


# ------------------------------------------------------------------ models
def design_matrix(table: ConditionTable) -> tuple[FloatArray, list[str]]:
    cols: list[FloatArray] = []
    names: list[str] = []
    for name in sorted(table.numeric):
        cols.append(table.numeric[name])
        names.append(name)
    for name in ("session", "prev_day_direction_aligned"):
        codes = table.categorical[name]
        for k, label in enumerate(table.category_names[name]):
            if k == 0 and name == "prev_day_direction_aligned":
                continue
            cols.append((codes == k).astype(np.float64))
            names.append(f"{name}={label}")
    hour = table.categorical["ny_hour"].astype(np.float64)
    cols.append(np.sin(2 * math.pi * hour / 24))
    cols.append(np.cos(2 * math.pi * hour / 24))
    names += ["ny_hour_sin", "ny_hour_cos"]
    if not cols:
        return np.zeros((len(table), 0)), []
    return np.column_stack(cols).astype(np.float64), names


@dataclass(slots=True)
class RidgeExpectancy:
    """Closed-form ridge regression of (winsorised) net R on standardised
    conditions. The intercept is the training mean and is not penalised."""

    alpha: float = RIDGE_ALPHA
    std: Standardiser = field(default_factory=Standardiser)
    coef: FloatArray | None = None
    intercept: float = 0.0
    clip: tuple[float, float] = (-math.inf, math.inf)

    def fit(self, x: FloatArray, r: FloatArray) -> RidgeExpectancy:
        lo, hi = np.quantile(r, WINSOR_QUANTILES)
        self.clip = (float(lo), float(hi))
        y = np.clip(r, lo, hi)
        z = self.std.fit(x).transform(x)
        self.intercept = float(y.mean())
        yc = y - self.intercept
        p = z.shape[1]
        self.coef = np.linalg.solve(z.T @ z + self.alpha * np.eye(p), z.T @ yc)
        return self

    def predict(self, x: FloatArray) -> FloatArray:
        assert self.coef is not None
        return np.asarray(self.intercept + self.std.transform(x) @ self.coef)


def run_ridge(table: ConditionTable, folds: list[Fold]) -> FilterRun:
    x, _ = design_matrix(table)
    run = _empty_run("model:ridge_expectancy", "model", len(table))
    preds = np.full(len(table), np.nan)
    for k, fold in enumerate(folds):
        tr, te = fold.train, fold.test
        run.tested[te] = True
        run.fold_of[te] = k
        if len(tr) < MIN_MODEL_TRAIN_TRADES or x.shape[1] == 0:
            run.choices.append(NO_TRADE + " (insufficient training trades)")
            continue
        model = RidgeExpectancy().fit(x[tr], table.r_net[tr])
        preds[te] = model.predict(x[te])
        run.taken[te] = preds[te] > MIN_ECONOMIC_EDGE_R
        run.choices.append(f"take if predicted R > {MIN_ECONOMIC_EDGE_R}")
        ic = spearman(preds[te], table.r_net[te])
        run.fold_ic.append(None if ic is None else round(ic, 5))
    run.predictions = preds
    return run


def run_regime_mean(table: ConditionTable, folds: list[Fold]) -> FilterRun:
    """Take a trade when its point-in-time trend|volatility regime had a
    training mean above the economic floor on enough trades."""
    run = _empty_run("model:regime_mean", "model", len(table))
    keys = np.asarray(table.regime_key, dtype=object)
    for k, fold in enumerate(folds):
        tr, te = fold.train, fold.test
        run.tested[te] = True
        run.fold_of[te] = k
        good = []
        for key in sorted(set(keys[tr].tolist())):
            sel = table.r_net[tr][keys[tr] == key]
            if len(sel) >= MIN_BUCKET_TRAIN_TRADES and sel.mean() > MIN_ECONOMIC_EDGE_R:
                good.append(key)
        run.choices.append("|".join(good) if good else NO_TRADE)
        run.taken[te] = np.isin(keys[te], good)
    return run


# ----------------------------------------------------------------- scoring
def score(
    table: ConditionTable, run: FilterRun, *, rng: np.random.Generator, seed: int
) -> dict[str, Any]:
    r = table.r_net
    tested = run.tested
    taken = run.taken & tested
    n_tested, n_taken = int(tested.sum()), int(taken.sum())
    all_r, taken_r = r[tested], r[taken]
    out: dict[str, Any] = {
        "name": run.name,
        "kind": run.kind,
        "fold_choices": run.choices,
        "n_oos": n_tested,
        "n_taken": n_taken,
        "take_rate": round(n_taken / n_tested, 4) if n_tested else None,
        "mean_r_unfiltered": round(float(all_r.mean()), 5) if n_tested else None,
        "mean_r_filtered": round(float(taken_r.mean()), 5) if n_taken else None,
        "total_r_unfiltered": round(float(all_r.sum()), 4),
        "total_r_filtered": round(float(taken_r.sum()), 4),
        "fold_ic": run.fold_ic,
        "mean_fold_ic": (
            round(float(np.mean([v for v in run.fold_ic if v is not None])), 5)
            if any(v is not None for v in run.fold_ic)
            else None
        ),
    }
    if run.predictions is not None:
        preds = run.predictions[tested]
        ok = np.isfinite(preds)
        out["pooled_oos_ic"] = spearman(preds[ok], all_r[ok]) if ok.any() else None
    if n_taken == 0:
        out |= {
            "improvement_r": None,
            "random_filter_p": None,
            "stability": None,
            "bootstrap": None,
            "cost_sensitivity": None,
            "no_trade_everywhere": True,
        }
        return out
    improvement = float(taken_r.mean() - all_r.mean())
    # Control: per fold, keep the same number of trades at random.
    folds = sorted(set(run.fold_of[tested].tolist()))
    per_fold = [
        (
            np.flatnonzero(tested & (run.fold_of == f)),
            int((taken & (run.fold_of == f)).sum()),
        )
        for f in folds
    ]
    obs = float(taken_r.mean())
    null = np.empty(N_RANDOM_FILTERS)
    for j in range(N_RANDOM_FILTERS):
        picks = [rng.choice(pool, size=m, replace=False) for pool, m in per_fold if m]
        null[j] = float(r[np.concatenate(picks)].mean())
    p = (1 + int(np.count_nonzero(null >= obs))) / (N_RANDOM_FILTERS + 1)
    helped = [
        float(r[taken & (run.fold_of == f)].mean())
        > float(r[tested & (run.fold_of == f)].mean())
        for f, (_, m) in zip(folds, per_fold, strict=True)
        if m
    ]
    boot = circular_block_bootstrap(taken_r, seed=seed)
    sens = {}
    for k in COST_MULTIPLIERS:
        rk = cost_scaled(table, k)
        sens[f"{k:g}"] = {
            "filtered": round(float(rk[taken].mean()), 5),
            "unfiltered": round(float(rk[tested].mean()), 5),
        }
    return out | {
        "improvement_r": round(improvement, 5),
        "random_filter_p": round(p, 5),
        "n_random_filters": N_RANDOM_FILTERS,
        "stability": round(float(np.mean(helped)), 4) if helped else None,
        "folds_that_took_trades": len(helped),
        "bootstrap": (
            {
                "ci": [round(boot.ci_low, 5), round(boot.ci_high, 5)],
                "p_le_zero": round(boot.p_value_le_zero, 5),
            }
            if boot
            else None
        ),
        "cost_sensitivity": sens,
        "no_trade_everywhere": False,
    }


def classify(s: dict[str, Any], q: float | None) -> tuple[str, list[str]]:
    """Pre-registered verdict for one filter (UNVALIDATED rules, docs/85 §9)."""
    reasons: list[str] = []
    if s["no_trade_everywhere"]:
        return "FAILED", [
            "NO TRADE in every fold: no condition cleared the floor in training"
        ]
    if s["mean_r_filtered"] is None or s["mean_r_filtered"] <= 0:
        reasons.append(f"filtered expectancy {s['mean_r_filtered']} <= 0")
    if s["improvement_r"] is None or s["improvement_r"] <= 0:
        reasons.append(f"no out-of-sample improvement ({s['improvement_r']})")
    if reasons:
        return "FAILED", reasons
    if s["n_taken"] < MIN_TRADES_DEV:
        reasons.append(f"only {s['n_taken']} filtered trades (< {MIN_TRADES_DEV})")
    if s["mean_r_filtered"] < MIN_ECONOMIC_EDGE_R:
        reasons.append(f"filtered expectancy below the {MIN_ECONOMIC_EDGE_R}R floor")
    if s["improvement_r"] < MIN_ECONOMIC_EDGE_R:
        reasons.append(f"improvement below the {MIN_ECONOMIC_EDGE_R}R floor")
    if q is None or q >= FDR_Q:
        reasons.append(
            f"q={q} does not survive BH at {FDR_Q} across this experiment's filters"
        )
    if s["stability"] is None or s["stability"] < MIN_STABILITY:
        reasons.append(f"helped in {s['stability']} of folds (< {MIN_STABILITY})")
    stressed = (s.get("cost_sensitivity") or {}).get(f"{STRESS_COST_MULTIPLIER:g}", {})
    if (stressed.get("filtered") or -1.0) <= 0:
        reasons.append(
            f"filtered expectancy not positive at {STRESS_COST_MULTIPLIER}x costs"
        )
    if s["bootstrap"] is None or s["bootstrap"]["ci"][0] <= 0:
        reasons.append("bootstrap CI of filtered expectancy includes zero")
    return ("INCONCLUSIVE", reasons) if reasons else ("PROMISING", [])


def analyse(
    table: ConditionTable,
    *,
    seed: int,
    n_folds: int = DEFAULT_FOLDS,
    embargo_ns: int = DEFAULT_EMBARGO_NS,
) -> dict[str, Any]:
    """Run A-H on one strategy's development trades."""
    rng = np.random.Generator(np.random.PCG64(seed))
    folds = folds_for(table, n_folds=n_folds, embargo_ns=embargo_ns)
    result: dict[str, Any] = {
        "analysis_version": ANALYSIS_VERSION,
        "conditions_version": table.version,
        "n_trades": len(table),
        "unconditional": unconditional(table, seed=seed),
        "descriptive": describe(table),
        "unavailable_conditions": table.unavailable,
        "walk_forward": {
            "n_folds_used": len(folds),
            "embargo_ns": embargo_ns,
            "train_sizes": [len(f.train) for f in folds],
            "test_sizes": [len(f.test) for f in folds],
            "excluded_from_train_per_fold": [f.purged for f in folds],
        },
    }
    if not folds:
        result["filters"] = []
        result["blocked"] = (
            f"{len(table)} trades: too few for a {n_folds}-fold walk-forward with "
            f">= {MIN_MODEL_TRAIN_TRADES} training trades"
        )
        return result
    runs = [run_condition(table, name, folds) for name in sorted(table.numeric)]
    runs += [run_condition(table, name, folds) for name in sorted(table.categorical)]
    runs += [run_ridge(table, folds), run_regime_mean(table, folds)]
    scored = [score(table, run, rng=rng, seed=seed) for run in runs]
    pvals = [
        s["random_filter_p"] if s["random_filter_p"] is not None else 1.0
        for s in scored
    ]
    qvals = benjamini_hochberg(pvals)
    for s, q in zip(scored, qvals, strict=True):
        s["q_value"] = round(q, 5) if s["random_filter_p"] is not None else None
        s["status"], s["reasons"] = classify(s, s["q_value"])
    result["filters"] = scored
    result["n_filters_tested"] = len(scored)
    promising = [s for s in scored if s["status"] == "PROMISING"]
    result["best"] = (
        max(promising, key=lambda s: s["total_r_filtered"])["name"]
        if promising
        else None
    )
    result["selection_rule"] = (
        "pre-registered: among PROMISING filters, the highest out-of-sample total "
        "filtered R; none if no filter is PROMISING"
    )
    return result


# --------------------------------------------------------- frozen (validation)
def fit_frozen(table: ConditionTable, name: str) -> dict[str, Any]:
    """Fit the named filter on the *entire* development table, to be
    applied unchanged to the validation partition."""
    if name == "model:ridge_expectancy":
        x, cols = design_matrix(table)
        model = RidgeExpectancy().fit(x, table.r_net)
        return {"name": name, "model": model, "columns": cols}
    if name == "model:regime_mean":
        keys = np.asarray(table.regime_key, dtype=object)
        good = [
            k
            for k in sorted(set(keys.tolist()))
            if (sel := table.r_net[keys == k]).size >= MIN_BUCKET_TRAIN_TRADES
            and sel.mean() > MIN_ECONOMIC_EDGE_R
        ]
        return {"name": name, "regimes": good}
    kind = "numeric" if name in table.numeric else "categorical"
    values = table.numeric[name] if kind == "numeric" else table.categorical[name]
    label, edges, code = condition_rule(
        values, table.r_net, kind=kind, names=table.category_names.get(name, ())
    )
    return {"name": name, "kind": kind, "edges": edges, "code": code, "label": label}


def apply_frozen(frozen: dict[str, Any], table: ConditionTable) -> BoolArray:
    name = frozen["name"]
    if name == "model:ridge_expectancy":
        x, _ = design_matrix(table)
        return np.asarray(frozen["model"].predict(x) > MIN_ECONOMIC_EDGE_R)
    if name == "model:regime_mean":
        return np.asarray(
            np.isin(np.asarray(table.regime_key, dtype=object), frozen["regimes"])
        )
    values = (
        table.numeric[name] if frozen["kind"] == "numeric" else table.categorical[name]
    )
    return apply_rule(
        values, kind=frozen["kind"], edges=frozen["edges"], code=frozen["code"]
    )


def describe_frozen(frozen: dict[str, Any]) -> dict[str, Any]:
    name = frozen["name"]
    if name == "model:ridge_expectancy":
        m: RidgeExpectancy = frozen["model"]
        assert m.coef is not None
        return {
            "name": name,
            "intercept": round(m.intercept, 6),
            "coefficients": {
                c: round(float(v), 6)
                for c, v in zip(frozen["columns"], m.coef, strict=True)
            },
            "winsor_clip": [round(m.clip[0], 4), round(m.clip[1], 4)],
            "take_if": f"predicted R > {MIN_ECONOMIC_EDGE_R}",
        }
    if name == "model:regime_mean":
        return {"name": name, "take_regimes": frozen["regimes"]}
    edges = frozen["edges"]
    return {
        "name": name,
        "kind": frozen["kind"],
        "edges": None if edges is None else [round(float(e), 6) for e in edges],
        "take_bucket": frozen["label"],
    }
