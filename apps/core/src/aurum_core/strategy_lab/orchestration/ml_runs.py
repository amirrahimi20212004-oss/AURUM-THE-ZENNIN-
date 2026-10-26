"""ML experiment kinds: QUANT-05 meta-labelling and the adaptive
strategy selector, run through the same gates, partitions and result
shape as every other experiment."""

from __future__ import annotations

import os
import platform
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from aurum_core.strategy_lab.data.manifest import assert_research_eligible
from aurum_core.strategy_lab.data.splits import HoldoutLedger, partition_view
from aurum_core.strategy_lab.engine.orders import CostModel, ExitPolicy, Signal
from aurum_core.strategy_lab.engine.simulator import Simulator, Trade
from aurum_core.strategy_lab.ml.meta import run_meta, trade_features
from aurum_core.strategy_lab.ml.models import build_models
from aurum_core.strategy_lab.ml.selector import day_matrix, walk_forward_select
from aurum_core.strategy_lab.regime.features import compute_regimes
from aurum_core.strategy_lab.strategies import GENERATORS, StrategyContext
from aurum_core.strategy_lab.strategies.base import InstrumentMismatchError
from aurum_core.strategy_lab.validation import metrics as m
from aurum_core.strategy_lab.validation.statistics import circular_block_bootstrap
from aurum_core.strategy_lab.validation.verdict import Evidence, judge

ML_META_GENERATOR = "ml_meta_filter"
SELECTOR_GENERATOR = "adaptive_selector"
DEFAULT_MODELS = ["logistic", "logistic_strong", "tree", "forest", "boosting"]


def _gate(spec: Any, loader: Any) -> tuple[Any, Any, Any]:
    from aurum_core.strategy_lab.orchestration.experiment import ExperimentBlockedError

    bars, manifest, quality = loader(spec.dataset)
    if spec.engineering_mode:
        if manifest.source_origin == "real_market":
            raise ExperimentBlockedError(
                "engineering_mode is for synthetic/sample data only"
            )
    else:
        try:
            assert_research_eligible(manifest)
        except Exception as exc:
            raise ExperimentBlockedError(str(exc)) from exc
    if quality.status == "FAIL":
        raise ExperimentBlockedError(f"data quality FAIL: {quality.failures[:3]}")
    if spec.partition == "holdout":
        raise ExperimentBlockedError(
            "ML holdout evaluation requires the governed holdout path"
        )
    return bars, manifest, quality


def _base_trades(
    ctx: StrategyContext, base: dict[str, Any], cost: CostModel, decision_start: int
) -> list[Trade]:
    return base_trades_and_signals(ctx, base, cost, decision_start)[0]


def base_trades_and_signals(
    ctx: StrategyContext, base: dict[str, Any], cost: CostModel, decision_start: int
) -> tuple[list[Trade], list[Signal]]:
    gen = GENERATORS[base["generator_id"]]
    try:
        ss = gen.fn(ctx, gen.resolve(base.get("params", {})))
    except InstrumentMismatchError as exc:
        from aurum_core.strategy_lab.orchestration.experiment import (
            ExperimentBlockedError,
        )

        raise ExperimentBlockedError(str(exc)) from exc
    policy = ExitPolicy(**base["exit_policy"])
    sim = Simulator(ctx.bars)
    trades = sim.run(
        ss.signals,
        policy,
        cost,
        decision_start_index=decision_start,
        exit_long=ss.exit_long,
        exit_short=ss.exit_short,
    ).trades
    return trades, ss.signals


def _common(
    spec: Any, manifest: Any, quality: Any, view: Any, started: float
) -> dict[str, Any]:
    return {
        "experiment_id": spec.experiment_id,
        "strategy_id": spec.strategy_id,
        "family_id": spec.family_id,
        "partition": spec.partition,
        "design_stage": spec.design_stage,
        "regime_filter": [],
        "instrument": manifest.instrument,
        "contract_type": manifest.contract_type,
        "timeframe_seconds": manifest.timeframe_seconds,
        "dataset_id": manifest.dataset_id,
        "dataset_fingerprint": manifest.fingerprint,
        "source_origin": manifest.source_origin,
        "engineering_only": spec.engineering_mode,
        "data_level": manifest.data_level,
        "quality_status": quality.status,
        "quality_warnings": quality.warnings,
        "exit_policy": "base strategy's",
        "by_tag": {},
        "by_regime": {},
        "regime_coverage": {},
        "year_concentration": None,
        "trades_artifact": None,
        "runtime_seconds": round(time.monotonic() - started, 3),
        "worker": {"pid": os.getpid(), "python": platform.python_version()},
    }


def run_ml_meta(
    spec: Any, *, state_dir: Path, started: float, loader: Any
) -> dict[str, Any]:
    from aurum_core.strategy_lab.orchestration.experiment import _iso

    bars, manifest, quality = _gate(spec, loader)
    p = spec.params
    cost = CostModel(**spec.cost)
    ledger = HoldoutLedger(state_dir / "holdout_ledger.jsonl")
    plan = ledger.get_or_create_plan(bars, instrument_key=spec.dataset.instrument_key)
    embargo_ns = int(p.get("embargo_minutes", 1440)) * 60 * 1_000_000_000
    models = list(p.get("models", DEFAULT_MODELS))
    dev = partition_view(bars, plan, "development")
    dev_ctx = StrategyContext(dev.bars, decision_start=dev.decision_start_index)
    dev_trades = _base_trades(dev_ctx, p["base"], cost, dev.decision_start_index)
    if len(dev_trades) < 100:
        from aurum_core.strategy_lab.orchestration.experiment import (
            ExperimentBlockedError,
        )

        raise ExperimentBlockedError(
            f"base strategy produced {len(dev_trades)} development trades; ML needs >= 100"
        )
    dev_x, names = trade_features(dev_ctx, compute_regimes(dev_ctx), dev_trades)
    view = dev
    if spec.partition == "development":
        results, info = run_meta(
            dev_trades,
            dev_x,
            model_names=models,
            n_folds=int(p.get("n_folds", 5)),
            embargo_ns=embargo_ns,
            seed=spec.seed,
        )
        learned = [r for r in results if r.model not in ("take_all", "no_trade")]
        selected = (
            max(learned, key=lambda r: r.metrics["total_r_taken"]) if learned else None
        )
        ordered = sorted(dev_trades, key=lambda t: t.entry_ns)
        taken = (
            [t for t, keep in zip(ordered, selected.taken, strict=True) if keep]
            if selected
            else []
        )
        control_p = selected.metrics.get("random_filter_p") if selected else None
        per_model = {r.model: r.metrics for r in results}
        selection = {
            "selected_model": selected.model if selected else None,
            "rule": "pre-registered: highest out-of-fold total net R among learned models",
        }
    else:
        val = partition_view(bars, plan, "validation")
        val_ctx = StrategyContext(val.bars, decision_start=val.decision_start_index)
        val_trades = _base_trades(val_ctx, p["base"], cost, val.decision_start_index)
        model_name = p.get("model")
        if model_name is None:
            from aurum_core.strategy_lab.orchestration.experiment import (
                ExperimentBlockedError,
            )

            raise ExperimentBlockedError(
                "validation needs the single model selected on development (params.model)"
            )
        from aurum_core.strategy_lab.ml.meta import choose_threshold

        (model,), _ = build_models([model_name], seed=spec.seed)
        order = np.argsort([t.entry_ns for t in dev_trades], kind="stable")
        dx = dev_x[order]
        dr = np.asarray([dev_trades[i].r_net for i in order])
        dy = (dr > 0).astype(np.float64)
        ds = np.asarray([dev_trades[i].entry_ns for i in order], dtype=np.int64)
        de = np.asarray([dev_trades[i].exit_ns for i in order], dtype=np.int64)
        threshold = choose_threshold(model, dx, dy, dr, ds, de, embargo_ns)
        model.fit(dx, dy)
        vx, _ = trade_features(val_ctx, compute_regimes(val_ctx), val_trades)
        proba = model.predict_proba(vx) if len(val_trades) else np.zeros(0)
        keep = proba >= threshold
        taken = [t for t, k in zip(val_trades, keep, strict=True) if k]
        rng = np.random.Generator(np.random.PCG64(spec.seed))
        vr = np.asarray([t.r_net for t in val_trades])
        rand = (
            [
                float(vr[rng.choice(len(vr), size=len(taken), replace=False)].mean())
                for _ in range(200)
            ]
            if 0 < len(taken) < len(vr)
            else []
        )
        obs = float(np.mean([t.r_net for t in taken])) if taken else float("-inf")
        control_p = (
            (1 + sum(v >= obs for v in rand)) / (len(rand) + 1) if rand else None
        )
        per_model = {
            model_name: {
                "threshold": threshold,
                "n_candidates": len(val_trades),
                "n_taken": len(taken),
                "mean_r_all": float(vr.mean()) if len(vr) else None,
            }
        }
        info = {
            "features_version": "ml-features-v1",
            "trained_on": "entire development partition",
        }
        selection = {"selected_model": model_name, "rule": "frozen from development"}
        view = val
    tf = manifest.timeframe_seconds
    summary = m.summarise(taken, timeframe_seconds=tf)
    boot = (
        circular_block_bootstrap([t.r_net for t in taken], seed=spec.seed)
        if len(taken) >= 5
        else None
    )
    evidence = Evidence(
        stage=spec.partition,
        n_trades=len(taken),
        net_r=summary["avg_r"],  # type: ignore[arg-type]
        stress_net_r=None,
        gross_r=summary["avg_r_gross"],  # type: ignore[arg-type]
        bootstrap_p=boot.p_value_le_zero if boot else None,
        ci_low=boot.ci_low if boot else None,
        control_p=control_p,
        ambiguous_share=summary["ambiguous_share"],  # type: ignore[arg-type]
        n_controls=200,
    )
    v = judge(evidence)
    return _common(spec, manifest, quality, view, started) | {
        "generator_id": ML_META_GENERATOR,
        "generator_version": "ml-meta-v1",
        "partition_bounds_utc": [_iso(view.start_ns), _iso(view.end_ns)],
        "params": dict(p),
        "cost_model": asdict(cost),
        "features": names,
        "ml": per_model,
        "ml_info": info,
        "selection": selection,
        "diagnostics": {"n_signals": len(dev_trades), "n_trades": len(taken)},
        "summary": summary,
        "cost_sensitivity_avg_r": {},
        "break_even_cost_multiplier": None,
        "bootstrap": asdict(boot) if boot else None,
        "controls": {
            "random_entry_p": control_p,
            "kind": "random filter at the same take rate",
        },
        "by_year": m.breakdown(taken, m.year_of, timeframe_seconds=tf),
        "by_direction": m.breakdown(
            taken,
            lambda t: "long" if t.direction == 1 else "short",
            timeframe_seconds=tf,
        ),
        "verdict": {
            "status": v.status,
            "eligible_for_next_stage": v.eligible_for_next_stage,
            "reasons": v.reasons,
            "diagnosis": v.diagnosis,
            "rules_version": v.rules_version,
            "evidence": asdict(evidence),
            "engineering_only": spec.engineering_mode,
        },
        "n_entry_indices": len(taken),
        "notes": [],
    }


def run_selector(
    spec: Any, *, state_dir: Path, started: float, loader: Any
) -> dict[str, Any]:
    from aurum_core.strategy_lab.orchestration.experiment import _iso

    bars, manifest, quality = _gate(spec, loader)
    p = spec.params
    cost = CostModel(**spec.cost)
    ledger = HoldoutLedger(state_dir / "holdout_ledger.jsonl")
    plan = ledger.get_or_create_plan(bars, instrument_key=spec.dataset.instrument_key)
    view = partition_view(bars, plan, spec.partition)
    ctx = StrategyContext(view.bars, decision_start=view.decision_start_index)
    by_strategy = {
        name: _base_trades(ctx, base, cost, view.decision_start_index)
        for name, base in sorted(p["candidates"].items())
    }
    day = ctx.cal.trading_day
    days, day_r, names = day_matrix(by_strategy, day)
    regimes = compute_regimes(ctx)
    # Features at each day's first bar: the state *before* that day trades.
    first_bar = {int(d): int(i) for i, d in reversed(list(enumerate(day.tolist())))}
    feat_names = sorted(regimes.numeric)
    xf = np.asarray(
        [
            [regimes.numeric[n][max(first_bar[int(d)] - 1, 0)] for n in feat_names]
            for d in days
        ]
    )
    sel = walk_forward_select(
        xf, day_r, names, min_train_days=int(p.get("min_train_days", 60))
    )
    taken_days = sel.daily_r[sel.choice >= 0]
    boot = (
        circular_block_bootstrap(taken_days, seed=spec.seed)
        if len(taken_days) >= 5
        else None
    )
    evidence = Evidence(
        stage=spec.partition,
        n_trades=int((sel.choice >= 0).sum()),
        net_r=float(taken_days.mean()) if len(taken_days) else None,
        stress_net_r=None,
        gross_r=None,
        bootstrap_p=boot.p_value_le_zero if boot else None,
        ci_low=boot.ci_low if boot else None,
        control_p=None,
        n_controls=0,
    )
    v = judge(evidence)
    reasons = v.reasons + (
        []
        if sel.summary.get("beats_best_standalone")
        else ["does not beat the best standalone strategy"]
    )
    return _common(spec, manifest, quality, view, started) | {
        "generator_id": SELECTOR_GENERATOR,
        "generator_version": "adaptive-selector-v1",
        "partition_bounds_utc": [_iso(view.start_ns), _iso(view.end_ns)],
        "params": dict(p),
        "cost_model": asdict(cost),
        "selector": sel.summary,
        "features": feat_names,
        "diagnostics": {name: len(ts) for name, ts in by_strategy.items()},
        "summary": {
            "n_trades": int((sel.choice >= 0).sum()),
            "avg_r": evidence.net_r,
            "avg_r_gross": None,
            "unit": "R per selected day",
        },
        "cost_sensitivity_avg_r": {},
        "break_even_cost_multiplier": None,
        "bootstrap": asdict(boot) if boot else None,
        "controls": {"random_entry_p": None},
        "by_year": {},
        "by_direction": {},
        "verdict": {
            "status": (
                "INCONCLUSIVE"
                if v.status == "PROMISING"
                and not sel.summary.get("beats_best_standalone")
                else v.status
            ),
            "eligible_for_next_stage": bool(
                v.eligible_for_next_stage and sel.summary.get("beats_best_standalone")
            ),
            "reasons": reasons,
            "diagnosis": v.diagnosis,
            "rules_version": v.rules_version,
            "evidence": asdict(evidence),
            "engineering_only": spec.engineering_mode,
        },
        "n_entry_indices": int((sel.choice >= 0).sum()),
        "notes": [],
    }
