"""P836 experiment kinds: conditional edge discovery and the recency
study, run through the same gates, partitions and result shape as every
other experiment (`ml_runs` is the pattern).

* `conditional_edge` / development — `conditional.analysis.analyse` on the
  base strategy's development trades. Exploration: every number in it is
  out-of-sample *within* development, never a validation result.
* `conditional_edge` / validation — the single pre-registered look: the
  filter named in `params["filter"]` is fitted on the whole development
  partition, frozen, and applied unchanged to the validation partition.
* `recency_study` / development — `conditional.recency.recency_study`.
  A methodology comparison, not a strategy verdict: it never promotes.

Holdout is refused here; it stays behind the human unlock (DOC-84 §5).
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from aurum_core.strategy_lab.conditional.analysis import (
    COST_MULTIPLIERS,
    N_RANDOM_FILTERS,
    analyse,
    apply_frozen,
    cost_scaled,
    describe_frozen,
    fit_frozen,
)
from aurum_core.strategy_lab.conditional.features import (
    ConditionTable,
    build_condition_table,
)
from aurum_core.strategy_lab.conditional.recency import RECENCY_VERSION, recency_study
from aurum_core.strategy_lab.data.splits import HoldoutLedger, partition_view
from aurum_core.strategy_lab.engine.orders import CostModel
from aurum_core.strategy_lab.orchestration.ml_runs import (
    _common,
    _gate,
    base_trades_and_signals,
)
from aurum_core.strategy_lab.regime.features import compute_regimes
from aurum_core.strategy_lab.strategies import StrategyContext
from aurum_core.strategy_lab.validation import metrics as m
from aurum_core.strategy_lab.validation.statistics import circular_block_bootstrap
from aurum_core.strategy_lab.validation.verdict import (
    MIN_ECONOMIC_EDGE_R,
    STRESS_COST_MULTIPLIER,
    Evidence,
    judge,
)

CONDITIONAL_GENERATOR = "conditional_edge"
RECENCY_GENERATOR = "recency_study"
CONDITIONAL_PREFIX = "COND::"
RECENCY_PREFIX = "RECENCY::"
MIN_BASE_TRADES = 100


def _blocked(message: str) -> Exception:
    from aurum_core.strategy_lab.orchestration.experiment import ExperimentBlockedError

    return ExperimentBlockedError(message)


def _table(
    bars: Any, plan: Any, partition: str, base: dict[str, Any], cost: CostModel
) -> tuple[ConditionTable, Any, list[Any]]:
    view = partition_view(bars, plan, partition)  # type: ignore[arg-type]
    ctx = StrategyContext(view.bars, decision_start=view.decision_start_index)
    trades, signals = base_trades_and_signals(
        ctx, base, cost, view.decision_start_index
    )
    table = build_condition_table(ctx, compute_regimes(ctx), trades, signals)
    return table, view, trades


def _verdict(
    evidence: Evidence, own_status: str, own_reasons: list[str], engineering: bool
) -> dict[str, Any]:
    v = judge(evidence)
    status = own_status
    reasons = list(own_reasons)
    # The stricter of the two rule sets wins.
    if own_status == "PROMISING" and v.status != "PROMISING":
        status = v.status
        reasons += v.reasons
    return {
        "status": status,
        "eligible_for_next_stage": status == "PROMISING",
        "reasons": reasons,
        "diagnosis": v.diagnosis,
        "rules_version": v.rules_version,
        "evidence": asdict(evidence),
        "engineering_only": engineering,
    }


def run_conditional(
    spec: Any, *, state_dir: Path, started: float, loader: Any
) -> dict[str, Any]:
    from aurum_core.strategy_lab.orchestration.experiment import _iso

    bars, manifest, quality = _gate(spec, loader)
    p = spec.params
    cost = CostModel(**spec.cost)
    ledger = HoldoutLedger(state_dir / "holdout_ledger.jsonl")
    plan = ledger.get_or_create_plan(bars, instrument_key=spec.dataset.instrument_key)
    dev_table, dev_view, dev_trades = _table(bars, plan, "development", p["base"], cost)
    if len(dev_table) < MIN_BASE_TRADES:
        raise _blocked(
            f"base strategy produced {len(dev_table)} development trades; the "
            f"conditional study needs >= {MIN_BASE_TRADES}"
        )
    embargo_ns = int(p.get("embargo_minutes", 1440)) * 60 * 1_000_000_000
    tf = manifest.timeframe_seconds
    if spec.partition == "development":
        analysis = analyse(
            dev_table,
            seed=spec.seed,
            n_folds=int(p.get("n_folds", 6)),
            embargo_ns=embargo_ns,
        )
        filters = {f["name"]: f for f in analysis.get("filters", [])}
        best = filters.get(analysis.get("best") or "")
        if best is None:
            statuses = [f["status"] for f in filters.values()]
            own = "INCONCLUSIVE" if "INCONCLUSIVE" in statuses else "FAILED"
            own_reasons = [
                analysis.get("blocked")
                or f"no filter PROMISING among {len(filters)} tested "
                f"({statuses.count('INCONCLUSIVE')} inconclusive, "
                f"{statuses.count('FAILED')} failed)"
            ]
            ranked = sorted(
                filters.values(),
                key=lambda f: (f["q_value"] is None, f["q_value"] or 1.0),
            )
            best = ranked[0] if ranked else None
        else:
            own, own_reasons = "PROMISING", []
        boot = (best or {}).get("bootstrap") or {}
        stressed = ((best or {}).get("cost_sensitivity") or {}).get(
            f"{STRESS_COST_MULTIPLIER:g}", {}
        )
        evidence = Evidence(
            stage="development",
            n_trades=int((best or {}).get("n_taken") or 0),
            net_r=(best or {}).get("mean_r_filtered"),
            stress_net_r=stressed.get("filtered"),
            gross_r=None,
            bootstrap_p=boot.get("p_le_zero"),
            ci_low=(boot.get("ci") or [None])[0],
            control_p=(best or {}).get("random_filter_p"),
            n_controls=N_RANDOM_FILTERS,
        )
        verdict = _verdict(evidence, own, own_reasons, spec.engineering_mode)
        summary = {
            "n_trades": evidence.n_trades,
            "avg_r": evidence.net_r,
            "avg_r_gross": None,
            "unit": "R per filtered trade (out-of-sample within development)",
            "best_filter": (best or {}).get("name"),
            "unconditional_avg_r": analysis["unconditional"]["mean_r"],
        }
        bounds = [_iso(dev_view.start_ns), _iso(dev_view.end_ns)]
        payload: dict[str, Any] = {"conditional": analysis}
        bootstrap = (
            {"p_value_le_zero": boot.get("p_le_zero"), "ci": boot.get("ci")}
            if boot
            else None
        )
        sens = (best or {}).get("cost_sensitivity") or {}
        cost_sens = {k: v.get("filtered") for k, v in sens.items()}
        n_entries = evidence.n_trades
    else:
        name = p.get("filter")
        if not name:
            raise _blocked(
                "validation needs the single filter frozen on development (params.filter)"
            )
        frozen = fit_frozen(dev_table, name)
        val_table, val_view, _ = _table(bars, plan, "validation", p["base"], cost)
        if len(val_table) == 0:
            raise _blocked("base strategy produced no validation trades")
        keep = apply_frozen(frozen, val_table)
        r = val_table.r_net
        taken_r = r[keep]
        rng = np.random.Generator(np.random.PCG64(spec.seed))
        n_keep = int(keep.sum())
        null = (
            np.asarray(
                [
                    float(r[rng.choice(len(r), size=n_keep, replace=False)].mean())
                    for _ in range(N_RANDOM_FILTERS)
                ]
            )
            if 0 < n_keep < len(r)
            else np.zeros(0)
        )
        obs = float(taken_r.mean()) if n_keep else float("-inf")
        control_p = (
            (1 + int(np.count_nonzero(null >= obs))) / (len(null) + 1)
            if len(null)
            else None
        )
        boot_v = circular_block_bootstrap(taken_r, seed=spec.seed)
        cost_sens = {
            f"{k:g}": (
                round(float(cost_scaled(val_table, k)[keep].mean()), 5)
                if n_keep
                else None
            )
            for k in COST_MULTIPLIERS
        }
        evidence = Evidence(
            stage="validation",
            n_trades=n_keep,
            net_r=round(obs, 5) if n_keep else None,
            stress_net_r=cost_sens.get(f"{STRESS_COST_MULTIPLIER:g}"),
            gross_r=None,
            bootstrap_p=boot_v.p_value_le_zero if boot_v else None,
            ci_low=boot_v.ci_low if boot_v else None,
            control_p=control_p,
            n_controls=len(null),
        )
        improvement = obs - float(r.mean()) if n_keep else None
        if improvement is None or improvement <= 0:
            own, own_reasons = "FAILED", [
                f"filter did not improve on the unfiltered strategy ({improvement})"
            ]
        elif improvement < MIN_ECONOMIC_EDGE_R:
            own, own_reasons = "INCONCLUSIVE", [
                f"validation improvement {improvement:.4f} below the "
                f"{MIN_ECONOMIC_EDGE_R}R floor"
            ]
        else:
            own, own_reasons = "PROMISING", []
        verdict = _verdict(evidence, own, own_reasons, spec.engineering_mode)
        summary = {
            "n_trades": n_keep,
            "avg_r": evidence.net_r,
            "avg_r_gross": None,
            "unit": "R per filtered validation trade",
            "best_filter": name,
            "unconditional_avg_r": round(float(r.mean()), 5),
            "improvement_r": None if improvement is None else round(improvement, 5),
        }
        bounds = [_iso(val_view.start_ns), _iso(val_view.end_ns)]
        payload = {
            "conditional_validation": {
                "frozen_on": "entire development partition",
                "filter": describe_frozen(frozen),
                "n_validation_trades": len(val_table),
                "n_taken": n_keep,
                "mean_r_unfiltered": round(float(r.mean()), 5),
                "mean_r_filtered": evidence.net_r,
                "random_filter_p": control_p,
            }
        }
        bootstrap = asdict(boot_v) if boot_v else None
        n_entries = n_keep
    view = dev_view if spec.partition == "development" else val_view
    return (
        _common(spec, manifest, quality, view, started)
        | {
            "generator_id": CONDITIONAL_GENERATOR,
            "generator_version": "conditional-edge-v1",
            "partition_bounds_utc": bounds,
            "params": dict(p),
            "cost_model": asdict(cost),
            "diagnostics": {"n_base_trades_development": len(dev_trades)},
            "summary": summary,
            "cost_sensitivity_avg_r": cost_sens,
            "break_even_cost_multiplier": None,
            "bootstrap": bootstrap,
            "controls": {
                "random_entry_p": evidence.control_p,
                "kind": "random filter keeping the same number of trades (per fold)",
            },
            "by_year": m.breakdown([], m.year_of, timeframe_seconds=tf),
            "by_direction": {},
            "verdict": verdict,
            "n_entry_indices": n_entries,
            "notes": [],
        }
        | payload
    )


def run_recency(
    spec: Any, *, state_dir: Path, started: float, loader: Any
) -> dict[str, Any]:
    from aurum_core.strategy_lab.orchestration.experiment import _iso

    if spec.partition != "development":
        raise _blocked("the recency study is development-only exploration")
    bars, manifest, quality = _gate(spec, loader)
    cost = CostModel(**spec.cost)
    ledger = HoldoutLedger(state_dir / "holdout_ledger.jsonl")
    plan = ledger.get_or_create_plan(bars, instrument_key=spec.dataset.instrument_key)
    table, view, trades = _table(bars, plan, "development", spec.params["base"], cost)
    if len(table) < MIN_BASE_TRADES:
        raise _blocked(
            f"base strategy produced {len(table)} development trades; the recency "
            f"study needs >= {MIN_BASE_TRADES}"
        )
    study = recency_study(table, seed=spec.seed)
    beats = [
        name
        for name, row in (study.get("schemes") or {}).items()
        if row.get("beats_long")
    ]
    reasons = [
        "methodology comparison, not a strategy verdict: never promotes on its own",
        (
            f"schemes beating long-history after Holm: {beats}"
            if beats
            else "no scheme beats long-history after Holm"
        ),
    ]
    if "blocked" in study:
        reasons.append(study["blocked"])
    nested = (study.get("schemes") or {}).get("nested_selected", {})
    return _common(spec, manifest, quality, view, started) | {
        "generator_id": RECENCY_GENERATOR,
        "generator_version": RECENCY_VERSION,
        "partition_bounds_utc": [_iso(view.start_ns), _iso(view.end_ns)],
        "params": dict(spec.params),
        "cost_model": asdict(cost),
        "diagnostics": {"n_base_trades_development": len(trades)},
        "summary": {
            "n_trades": nested.get("n_taken", 0),
            "avg_r": nested.get("mean_r_filtered"),
            "avg_r_gross": None,
            "unit": "R per trade taken by the nested-selected scheme",
        },
        "cost_sensitivity_avg_r": {},
        "break_even_cost_multiplier": None,
        "bootstrap": None,
        "controls": {"random_entry_p": None},
        "by_year": {},
        "by_direction": {},
        "recency": study,
        "verdict": {
            "status": "INCONCLUSIVE",
            "eligible_for_next_stage": False,
            "reasons": reasons,
            "diagnosis": [],
            "rules_version": study.get("recency_version", ""),
            "evidence": {},
            "engineering_only": spec.engineering_mode,
        },
        "n_entry_indices": nested.get("n_taken", 0),
        "notes": [],
    }
