"""One experiment: (strategy variant x exit policy x cost model x dataset
x partition) -> metrics, controls, diagnostics and a verdict.

`ExperimentSpec` is content-addressed: its id is a SHA-256 of every
field that changes the result, so identical experiments deduplicate
automatically and a code change (generator/engine/verdict version) makes
a new id rather than silently overwriting an old result. A *justified
replication* is a new id only because `replication_reason` is part of
the identity.

Gates, in order, before a single number is computed:

1. dataset fingerprint matches the spec (no silent data drift);
2. provenance: `real_market` only, unless `engineering_mode` — whose
   results are flagged and can never be judged;
3. data quality: a `FAIL` audit blocks the experiment;
4. data level: the dataset must carry the level the strategy needs;
5. partition: split boundaries come from the append-only ledger, and the
   holdout needs a recorded human unlock.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import platform
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from aurum_core.strategy_lab.conditional.analysis import ANALYSIS_VERSION
from aurum_core.strategy_lab.conditional.features import CONDITIONS_VERSION
from aurum_core.strategy_lab.conditional.recency import RECENCY_VERSION
from aurum_core.strategy_lab.data.bars import BarSeries
from aurum_core.strategy_lab.data.manifest import (
    DatasetManifest,
    assert_research_eligible,
    load_dataset,
)
from aurum_core.strategy_lab.data.quality import QualityReport, audit
from aurum_core.strategy_lab.data.splits import HoldoutLedger, Partition, partition_view
from aurum_core.strategy_lab.engine.orders import CostModel, ExitPolicy
from aurum_core.strategy_lab.engine.pairs import PairsParams, simulate_pairs
from aurum_core.strategy_lab.engine.simulator import (
    ENGINE_VERSION,
    SimulationResult,
    Simulator,
    Trade,
)
from aurum_core.strategy_lab.regime.features import (
    AXES,
    REGIME_FEATURES_VERSION,
    RegimeFrame,
    compute_regimes,
)
from aurum_core.strategy_lab.registry.catalog import CATALOG_BY_ID
from aurum_core.strategy_lab.strategies import GENERATORS, StrategyContext
from aurum_core.strategy_lab.strategies.base import InstrumentMismatchError
from aurum_core.strategy_lab.validation import metrics as m
from aurum_core.strategy_lab.validation.statistics import (
    break_even_multiplier,
    circular_block_bootstrap,
    permutation_p_value,
)
from aurum_core.strategy_lab.validation.verdict import (
    STRESS_COST_MULTIPLIER,
    VERDICT_RULES_VERSION,
    Evidence,
    judge,
)
from aurum_core.strategy_lab.vocabulary import data_level_satisfies

SPEC_VERSION = "experiment-spec-v1"
PAIRS_GENERATOR = "pairs_spread"
PAIRS_ENGINE_VERSION = "strategy-lab-pairs-v1"
ML_META_GENERATOR = "ml_meta_filter"
SELECTOR_GENERATOR = "adaptive_selector"
CONDITIONAL_GENERATOR = "conditional_edge"
RECENCY_GENERATOR = "recency_study"
ENGINEERING_PREFIX = "ENGINEERING::"
"""Family ids of engineering (synthetic-data) experiments start with
this, so their verdicts can never be mistaken for research evidence."""
DEFAULT_COST_MULTIPLIERS = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)


class ExperimentBlockedError(RuntimeError):
    """A gate refused the experiment (data, provenance, governance).
    Recorded as BLOCKED, not as a strategy failure."""


@dataclass(frozen=True, slots=True)
class DatasetRef:
    path: str
    fingerprint: str
    dataset_id: str
    instrument_key: str


@dataclass(frozen=True, slots=True)
class ExperimentSpec:
    strategy_id: str
    generator_id: str
    params: dict[str, Any]
    exit_policy: dict[str, Any]
    cost: dict[str, Any]
    dataset: DatasetRef
    partition: Partition
    family_id: str
    """Unit of multiple-testing accounting and of holdout governance:
    usually `strategy_id@instrument_key`."""
    cost_multipliers: tuple[float, ...] = DEFAULT_COST_MULTIPLIERS
    n_controls: int = 40
    seed: int = 20261025
    max_concurrent: int = 1
    aux: tuple[tuple[str, DatasetRef], ...] = ()
    engineering_mode: bool = False
    holdout_unlock_id: str | None = None
    replication_of: str | None = None
    replication_reason: str | None = None
    aux_cost: dict[str, Any] | None = None
    """Cost model of the second leg (pairs strategies only)."""
    regime_filter: tuple[tuple[str, tuple[str, ...]], ...] = ()
    """Keep only signals whose point-in-time regime label at the decision
    bar is allowed, per axis: e.g. (("volatility", ("vol_high",)),)."""
    # Lineage only — not part of the identity:
    parent_experiment_id: str | None = None
    hypothesis_note: str = ""
    design_stage: str = "entry_grid"
    """entry_grid | exit_grid | follow_up | validation | holdout | engineering."""

    def identity(self) -> dict[str, Any]:
        raw = asdict(self)
        if self.generator_id in (
            PAIRS_GENERATOR,
            ML_META_GENERATOR,
            SELECTOR_GENERATOR,
            CONDITIONAL_GENERATOR,
            RECENCY_GENERATOR,
        ):
            for key in ("parent_experiment_id", "hypothesis_note", "design_stage"):
                raw.pop(key)
            raw["dataset"] = {
                "fingerprint": self.dataset.fingerprint,
                "instrument_key": self.dataset.instrument_key,
            }
            raw["aux"] = [[name, ref.fingerprint] for name, ref in self.aux]
            resolved = (
                asdict(PairsParams(**self.params))
                if self.generator_id == PAIRS_GENERATOR
                else self.params
            )
            raw.update(
                engine_version=f"{ENGINE_VERSION}|{PAIRS_ENGINE_VERSION}",
                verdict_rules_version=VERDICT_RULES_VERSION,
                spec_version=SPEC_VERSION,
                regime_version=REGIME_FEATURES_VERSION,
                resolved_params=resolved,
            )
            if self.generator_id in (CONDITIONAL_GENERATOR, RECENCY_GENERATOR):
                raw["p836_versions"] = [
                    CONDITIONS_VERSION,
                    ANALYSIS_VERSION,
                    RECENCY_VERSION,
                ]
            raw.pop("params")
            return raw
        gen = GENERATORS[self.generator_id]
        for key in ("parent_experiment_id", "hypothesis_note", "design_stage"):
            raw.pop(key)
        raw["dataset"] = {
            "fingerprint": self.dataset.fingerprint,
            "instrument_key": self.dataset.instrument_key,
        }
        raw["aux"] = [[name, ref.fingerprint] for name, ref in self.aux]
        raw["generator_version"] = gen.version
        raw["engine_version"] = ENGINE_VERSION
        raw["regime_version"] = REGIME_FEATURES_VERSION
        raw["verdict_rules_version"] = VERDICT_RULES_VERSION
        raw["spec_version"] = SPEC_VERSION
        raw["resolved_params"] = gen.resolve(self.params)
        raw.pop("params")
        return raw

    @property
    def experiment_id(self) -> str:
        canonical = json.dumps(
            self.identity(), sort_keys=True, separators=(",", ":"), default=str
        )
        return "exp-" + hashlib.sha256(canonical.encode()).hexdigest()[:24]

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True, default=str)

    @staticmethod
    def from_json(text: str) -> ExperimentSpec:
        raw = json.loads(text)
        raw["dataset"] = DatasetRef(**raw["dataset"])
        raw["aux"] = tuple(
            (name, DatasetRef(**ref)) for name, ref in raw.get("aux", [])
        )
        raw["cost_multipliers"] = tuple(raw["cost_multipliers"])
        raw["regime_filter"] = tuple(
            (axis, tuple(allowed)) for axis, allowed in raw.get("regime_filter", [])
        )
        return ExperimentSpec(**raw)


# ---------------------------------------------------------------------- caches
_DATASETS: dict[tuple[str, str], tuple[BarSeries, DatasetManifest, QualityReport]] = {}


def _load(ref: DatasetRef) -> tuple[BarSeries, DatasetManifest, QualityReport]:
    key = (ref.path, ref.fingerprint)
    if key not in _DATASETS:
        if len(_DATASETS) >= 4:
            _DATASETS.pop(next(iter(_DATASETS)))
        bars, manifest = load_dataset(Path(ref.path))
        if manifest.fingerprint != ref.fingerprint:
            raise ExperimentBlockedError(
                f"dataset {ref.dataset_id} fingerprint {manifest.fingerprint[:12]} != spec "
                f"{ref.fingerprint[:12]}: the data changed since the experiment was defined"
            )
        if bars.price_decimals == 0 and manifest.price_decimals:
            bars = replace(bars, price_decimals=manifest.price_decimals)
        _DATASETS[key] = (bars, manifest, audit(bars, manifest))
    return _DATASETS[key]


_CONTEXTS: dict[tuple[object, ...], tuple[StrategyContext, RegimeFrame]] = {}


def _context_for(
    spec: ExperimentSpec,
    bars: BarSeries,
    decision_start: int,
    aux: dict[str, BarSeries],
) -> tuple[StrategyContext, RegimeFrame]:
    """One context (and regime frame) per (dataset, partition, aux) per
    worker process. Every cached feature is a pure function of the bars,
    so reuse cannot change a result; it removes minutes of recomputation
    per experiment on multi-year 1-minute data."""
    key = (
        spec.dataset.fingerprint,
        spec.partition,
        len(bars),
        decision_start,
        tuple((name, ref.fingerprint) for name, ref in spec.aux),
    )
    if key not in _CONTEXTS:
        if len(_CONTEXTS) >= 4:
            _CONTEXTS.pop(next(iter(_CONTEXTS)))
        ctx = StrategyContext(bars, decision_start=decision_start, aux=aux)
        _CONTEXTS[key] = (ctx, compute_regimes(ctx, aux_name=next(iter(aux), None)))
    return _CONTEXTS[key]


def register_in_memory_dataset(
    ref: DatasetRef, bars: BarSeries, manifest: DatasetManifest
) -> None:
    """Tests and engineering runs can supply a dataset without a file."""
    _DATASETS[(ref.path, ref.fingerprint)] = (bars, manifest, audit(bars, manifest))


# ---------------------------------------------------------------------- running
def _policy(d: dict[str, Any]) -> ExitPolicy:
    return ExitPolicy(**d)


def _cost(d: dict[str, Any]) -> CostModel:
    return CostModel(**d)


def _trades_payload(trades: list[Trade]) -> dict[str, list[float]]:
    keys = (
        "decision_index",
        "direction",
        "fill_index",
        "exit_index",
        "entry_ns",
        "exit_ns",
        "r_net",
        "r_optimistic",
        "r_gross",
        "risk",
        "holding_bars",
        "mae_r",
        "mfe_r",
    )
    return {k: [float(getattr(t, k)) for t in trades] for k in keys} | {
        "ambiguous": [float(t.ambiguous) for t in trades]
    }


def run_experiment(
    spec: ExperimentSpec, *, state_dir: Path, artifacts: bool = True
) -> dict[str, Any]:
    started = time.monotonic()
    if spec.generator_id == PAIRS_GENERATOR:
        return _run_pairs(spec, state_dir=state_dir, started=started)
    if spec.generator_id in (ML_META_GENERATOR, SELECTOR_GENERATOR):
        from aurum_core.strategy_lab.orchestration import ml_runs

        runner = (
            ml_runs.run_ml_meta
            if spec.generator_id == ML_META_GENERATOR
            else ml_runs.run_selector
        )
        return runner(spec, state_dir=state_dir, started=started, loader=_load)
    if spec.generator_id in (CONDITIONAL_GENERATOR, RECENCY_GENERATOR):
        from aurum_core.strategy_lab.orchestration import conditional_runs

        p836_runner = (
            conditional_runs.run_conditional
            if spec.generator_id == CONDITIONAL_GENERATOR
            else conditional_runs.run_recency
        )
        return p836_runner(spec, state_dir=state_dir, started=started, loader=_load)
    if spec.generator_id not in GENERATORS:
        raise ExperimentBlockedError(f"unknown generator {spec.generator_id}")
    gen = GENERATORS[spec.generator_id]
    catalog = CATALOG_BY_ID.get(spec.strategy_id)
    bars, manifest, quality = _load(spec.dataset)

    if spec.engineering_mode:
        if manifest.source_origin == "real_market":
            raise ExperimentBlockedError(
                "engineering_mode is for synthetic/sample data only"
            )
        if not spec.family_id.startswith(ENGINEERING_PREFIX):
            raise ExperimentBlockedError(
                f"engineering experiments must use an {ENGINEERING_PREFIX} family id"
            )
    else:
        try:
            assert_research_eligible(manifest)
        except Exception as exc:
            raise ExperimentBlockedError(str(exc)) from exc
    if quality.status == "FAIL":
        raise ExperimentBlockedError(f"data quality FAIL: {quality.failures[:3]}")
    if catalog is not None and not data_level_satisfies(
        bars.data_level, catalog.min_data_level
    ):
        raise ExperimentBlockedError(
            f"{spec.strategy_id} needs {catalog.min_data_level}; dataset is {bars.data_level}"
        )
    if gen.requires_real_volume and not bars.has_real_volume:
        raise ExperimentBlockedError(
            f"{spec.generator_id} needs real exchange volume ({bars.volume_type})"
        )

    ledger = HoldoutLedger(state_dir / "holdout_ledger.jsonl")
    plan = ledger.get_or_create_plan(bars, instrument_key=spec.dataset.instrument_key)
    unlock = None
    if spec.partition == "holdout":
        unlock = ledger.unlock_for(spec.family_id, spec.dataset.instrument_key)
        if unlock is None or unlock.unlock_id != spec.holdout_unlock_id:
            raise ExperimentBlockedError(
                "holdout requested without the matching recorded human unlock"
            )
        if ledger.is_consumed(unlock):
            raise ExperimentBlockedError(
                "this holdout was already consumed; it is no longer independent"
            )
    view = partition_view(bars, plan, spec.partition, unlock=unlock)

    aux: dict[str, BarSeries] = {}
    for name, ref in spec.aux:
        other, other_manifest, _ = _load(ref)
        if not spec.engineering_mode:
            assert_research_eligible(other_manifest)
        aux[name] = other.slice(0, other.index_at_or_after(view.end_ns))
    missing_aux = [a for a in gen.requires_aux if a not in aux]
    if missing_aux:
        raise ExperimentBlockedError(
            f"{spec.generator_id} needs aux series {missing_aux}"
        )

    ctx, regimes = _context_for(spec, view.bars, view.decision_start_index, aux)
    params = gen.resolve(spec.params)
    try:
        signal_set = gen.fn(ctx, params)
    except InstrumentMismatchError as exc:
        raise ExperimentBlockedError(str(exc)) from exc
    if spec.regime_filter:
        before = len(signal_set.signals)
        signal_set.signals = [
            s
            for s in signal_set.signals
            if all(
                regimes.label(axis, s.decision_index) in allowed
                for axis, allowed in spec.regime_filter
            )
        ]
        signal_set.notes.append(
            f"regime filter kept {len(signal_set.signals)}/{before} signals"
        )
    policy = _policy(spec.exit_policy)
    base_cost = _cost(spec.cost)
    sim = Simulator(view.bars)

    runs: dict[float, SimulationResult] = {}
    for mult in sorted(set(spec.cost_multipliers) | {1.0, STRESS_COST_MULTIPLIER}):
        runs[mult] = sim.run(
            signal_set.signals,
            policy,
            base_cost.scaled(mult),
            max_concurrent=spec.max_concurrent,
            decision_start_index=view.decision_start_index,
            exit_long=signal_set.exit_long,
            exit_short=signal_set.exit_short,
        )
    base = runs[1.0]
    trades = base.trades
    tf = view.bars.timeframe_seconds
    summary = m.summarise(trades, timeframe_seconds=tf)
    sensitivity = {
        f"{mult:g}": _num(m.summarise(r.trades, timeframe_seconds=tf)["avg_r"])
        for mult, r in sorted(runs.items())
    }
    r_net = np.asarray([t.r_net for t in trades])
    boot = circular_block_bootstrap(r_net, seed=spec.seed) if len(trades) >= 5 else None

    entry_idx = [t.fill_index for t in trades]

    def regime_of(axis: str) -> Callable[[Trade], str]:
        return lambda t: regimes.label(axis, t.decision_index)

    by_regime = {
        axis: m.breakdown(trades, regime_of(axis), timeframe_seconds=tf)
        for axis in AXES
        if axis in regimes.codes
    }
    controls = _controls(
        spec,
        ctx,
        gen.resolve(spec.params),
        trades,
        policy,
        base_cost,
        sim,
        view.decision_start_index,
        exit_long=signal_set.exit_long,
        exit_short=signal_set.exit_short,
    )
    year_bd = m.breakdown(trades, m.year_of, timeframe_seconds=tf)
    positive = {
        y: _num(v["total_r"]) or 0.0
        for y, v in year_bd.items()
        if (_num(v["total_r"]) or 0.0) > 0
    }
    total_pos = sum(positive.values()) if positive else 0.0
    concentration = (
        max(positive.values()) / total_pos
        if total_pos > 0 and len(year_bd) >= 2
        else None
    )

    # Engineering runs are judged too (so the governance flow itself can be
    # tested on synthetic data) but every such verdict is stamped
    # engineering_only and lives under an ENGINEERING:: family id.
    evidence = Evidence(
        stage=spec.partition,
        n_trades=len(trades),
        net_r=summary["avg_r"],  # type: ignore[arg-type]
        stress_net_r=sensitivity.get(f"{STRESS_COST_MULTIPLIER:g}"),
        gross_r=summary["avg_r_gross"],  # type: ignore[arg-type]
        bootstrap_p=boot.p_value_le_zero if boot else None,
        ci_low=boot.ci_low if boot else None,
        control_p=controls.get("random_entry_p"),
        ambiguous_share=summary["ambiguous_share"],  # type: ignore[arg-type]
        frictionless=base.frictionless,
        year_concentration=concentration,
        n_controls=int(controls.get("n_random_controls") or 0),
    )
    v = judge(evidence)
    verdict = {
        "status": v.status,
        "eligible_for_next_stage": v.eligible_for_next_stage,
        "reasons": v.reasons,
        "diagnosis": v.diagnosis,
        "rules_version": v.rules_version,
        "evidence": asdict(evidence),
        "engineering_only": spec.engineering_mode,
    }

    artifact_path = None
    if artifacts and trades:
        art_dir = state_dir / "artifacts"
        art_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = art_dir / f"{spec.experiment_id}.json"
        artifact_path.write_text(json.dumps(_trades_payload(trades)), encoding="utf-8")

    return {
        "experiment_id": spec.experiment_id,
        "strategy_id": spec.strategy_id,
        "generator_id": spec.generator_id,
        "generator_version": gen.version,
        "family_id": spec.family_id,
        "partition": spec.partition,
        "design_stage": spec.design_stage,
        "regime_filter": [list(x) for x in spec.regime_filter],
        "instrument": bars.instrument,
        "contract_type": bars.contract_type,
        "timeframe_seconds": tf,
        "dataset_id": manifest.dataset_id,
        "dataset_fingerprint": manifest.fingerprint,
        "source_origin": manifest.source_origin,
        "engineering_only": spec.engineering_mode,
        "data_level": bars.data_level,
        "partition_bounds_utc": [_iso(view.start_ns), _iso(view.end_ns)],
        "quality_status": quality.status,
        "quality_warnings": quality.warnings,
        "params": params,
        "exit_policy": policy.label(),
        "cost_model": asdict(base_cost),
        "diagnostics": m.diagnostics(base),
        "summary": summary,
        "cost_sensitivity_avg_r": sensitivity,
        "break_even_cost_multiplier": break_even_multiplier(
            [(float(k), v) for k, v in sensitivity.items()]
        ),
        "bootstrap": asdict(boot) if boot else None,
        "controls": controls,
        "by_year": year_bd,
        "by_direction": m.breakdown(
            trades,
            lambda t: "long" if t.direction == 1 else "short",
            timeframe_seconds=tf,
        ),
        "by_tag": m.breakdown(trades, lambda t: t.tag or "-", timeframe_seconds=tf),
        "by_regime": by_regime,
        "regime_coverage": regimes.coverage(),
        "year_concentration": concentration,
        "verdict": verdict,
        "trades_artifact": str(artifact_path) if artifact_path else None,
        "n_entry_indices": len(entry_idx),
        "runtime_seconds": round(time.monotonic() - started, 3),
        "worker": {"pid": os.getpid(), "python": platform.python_version()},
        "notes": signal_set.notes,
    }


def _num(value: object) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def _iso(ns: int) -> str:
    from datetime import UTC, datetime

    return datetime.fromtimestamp(ns / 1e9, tz=UTC).isoformat()


def _controls(
    spec: ExperimentSpec,
    ctx: StrategyContext,
    params: dict[str, Any],
    trades: list[Trade],
    policy: ExitPolicy,
    cost: CostModel,
    sim: Simulator,
    decision_start: int,
    exit_long: Any = None,
    exit_short: Any = None,
) -> dict[str, Any]:
    """Matched controls (directive §21). Random entry matches trade count,
    long share, median stop distance in ATR units and time-of-day
    exposure. Direction-random keeps the strategy's own timing. Both leave
    the market by the strategy's own exit policy — including its signal
    exits, so a signal-exit strategy is compared on its entries alone."""
    if not trades or spec.n_controls <= 0:
        return {"random_entry_p": None, "note": "no trades or controls disabled"}
    atr = ctx.atr(14)
    stop_atr = [
        t.risk / atr[t.decision_index] for t in trades if atr[t.decision_index] > 0
    ]
    median_stop = float(np.median(stop_atr)) if stop_atr else 1.5
    long_share = float(np.mean([t.direction == 1 for t in trades]))
    minutes = {int(ctx.cal.ny_minute[t.decision_index]) for t in trades}
    eligible = [
        int(i)
        for i in np.flatnonzero(np.isin(ctx.cal.ny_minute, list(minutes)))
        if decision_start <= i < ctx.n - 1
    ]
    observed = float(np.mean([t.r_net for t in trades]))
    rand_means: list[float] = []
    dir_means: list[float] = []
    decisions = [t.decision_index for t in trades]
    random_gen = GENERATORS["random_entry"]
    for k in range(spec.n_controls):
        seed = spec.seed + 1000 + k
        rs = random_gen.fn(
            ctx,
            random_gen.resolve(
                {
                    "seed": seed,
                    "n_trades": len(trades),
                    "long_share": long_share,
                    "stop_atr": median_stop,
                    "eligible_bars": eligible,
                }
            ),
        )
        res = sim.run(
            rs.signals,
            policy,
            cost,
            max_concurrent=spec.max_concurrent,
            decision_start_index=decision_start,
            exit_long=exit_long,
            exit_short=exit_short,
        )
        if res.trades:
            rand_means.append(float(np.mean([t.r_net for t in res.trades])))
        ds = random_gen.fn(
            ctx,
            random_gen.resolve(
                {
                    "seed": seed + 500_000,
                    "decision_bars": decisions,
                    "long_share": 0.5,
                    "stop_atr": median_stop,
                }
            ),
        )
        res2 = sim.run(
            ds.signals,
            policy,
            cost,
            max_concurrent=spec.max_concurrent,
            decision_start_index=decision_start,
            exit_long=exit_long,
            exit_short=exit_short,
        )
        if res2.trades:
            dir_means.append(float(np.mean([t.r_net for t in res2.trades])))
    return {
        "observed_avg_r": observed,
        "n_random_controls": len(rand_means),
        "random_entry_avg_r_mean": float(np.mean(rand_means)) if rand_means else None,
        "random_entry_avg_r_p95": (
            float(np.percentile(rand_means, 95)) if rand_means else None
        ),
        "random_entry_p": permutation_p_value(observed, rand_means),
        "direction_random_avg_r_mean": float(np.mean(dir_means)) if dir_means else None,
        "direction_random_p": permutation_p_value(observed, dir_means),
        "matched_stop_atr": median_stop,
        "matched_long_share": long_share,
        "matched_minutes_of_day": len(minutes),
        "note": (
            "controls use market entries at the matched bars; strategies with stop/limit "
            "entries are therefore also compared against a different entry mechanism"
        ),
    }


def summarise_for_index(result: dict[str, Any]) -> dict[str, Any]:
    """The small row the store indexes for dashboards and queries."""
    s = result.get("summary", {})
    v = result.get("verdict") or {}
    return {
        "n_trades": s.get("n_trades"),
        "avg_r": s.get("avg_r"),
        "avg_r_gross": s.get("avg_r_gross"),
        "profit_factor": s.get("profit_factor"),
        "max_drawdown_r": s.get("max_drawdown_r"),
        "bootstrap_p": (result.get("bootstrap") or {}).get("p_value_le_zero"),
        "control_p": (result.get("controls") or {}).get("random_entry_p"),
        "status": v.get("status"),
        "eligible": v.get("eligible_for_next_stage"),
        "diagnosis": v.get("diagnosis"),
        "break_even": result.get("break_even_cost_multiplier"),
        "finite": all(
            x is None or (isinstance(x, (int, float)) and math.isfinite(x))
            for x in (s.get("avg_r"), s.get("profit_factor"))
        ),
    }


def _run_pairs(
    spec: ExperimentSpec, *, state_dir: Path, started: float
) -> dict[str, Any]:
    """QUANT-02: the two-leg spread path. Same gates, same ledger shape."""
    bars, manifest, quality = _load(spec.dataset)
    if len(spec.aux) != 1 or spec.aux_cost is None:
        raise ExperimentBlockedError("pairs needs exactly one aux leg and its aux_cost")
    leg_name, leg_ref = spec.aux[0]
    other, other_manifest, other_quality = _load(leg_ref)
    for mf in (manifest, other_manifest):
        if spec.engineering_mode:
            if mf.source_origin == "real_market":
                raise ExperimentBlockedError(
                    "engineering_mode is for synthetic/sample data only"
                )
        else:
            try:
                assert_research_eligible(mf)
            except Exception as exc:
                raise ExperimentBlockedError(str(exc)) from exc
    if "FAIL" in (quality.status, other_quality.status):
        raise ExperimentBlockedError("data quality FAIL on a pairs leg")
    if spec.partition == "holdout":
        raise ExperimentBlockedError(
            "pairs holdout evaluation requires the governed holdout path (not implemented)"
        )
    ledger = HoldoutLedger(state_dir / "holdout_ledger.jsonl")
    plan = ledger.get_or_create_plan(bars, instrument_key=spec.dataset.instrument_key)
    view = partition_view(bars, plan, spec.partition)
    other_view = other.slice(0, other.index_at_or_after(view.end_ns))
    params = PairsParams(**spec.params)
    cost_a, cost_b = _cost(spec.cost), _cost(spec.aux_cost)
    runs = {}
    z = None
    for mult in sorted(set(spec.cost_multipliers) | {1.0, STRESS_COST_MULTIPLIER}):
        runs[mult], z = simulate_pairs(
            view.bars,
            other_view,
            params,
            cost_a.scaled(mult),
            cost_b.scaled(mult),
            decision_start_ns=view.start_ns,
            end_ns=view.end_ns,
        )
    base = runs[1.0]
    trades = base.trades
    tf = view.bars.timeframe_seconds
    summary = m.summarise(trades, timeframe_seconds=tf)
    sensitivity = {
        f"{k:g}": _num(m.summarise(r.trades, timeframe_seconds=tf)["avg_r"])
        for k, r in sorted(runs.items())
    }
    boot = (
        circular_block_bootstrap([t.r_net for t in trades], seed=spec.seed)
        if len(trades) >= 5
        else None
    )
    rand: list[float] = []
    if trades and spec.n_controls > 0 and z is not None:
        candidates = np.flatnonzero(np.isfinite(z))
        rng = np.random.Generator(np.random.PCG64(spec.seed))
        for _ in range(spec.n_controls):
            pick = rng.choice(
                candidates, size=min(len(candidates), len(trades)), replace=False
            )
            dirs = rng.choice([-1, 1], size=len(pick))
            res, _ = simulate_pairs(
                view.bars,
                other_view,
                params,
                cost_a,
                cost_b,
                decision_start_ns=view.start_ns,
                end_ns=view.end_ns,
                forced_entries={
                    int(i): int(d) for i, d in zip(pick, dirs, strict=True)
                },
            )
            if res.trades:
                rand.append(float(np.mean([t.r_net for t in res.trades])))
    observed = float(np.mean([t.r_net for t in trades])) if trades else float("nan")
    controls = {
        "observed_avg_r": observed,
        "n_random_controls": len(rand),
        "random_entry_avg_r_mean": float(np.mean(rand)) if rand else None,
        "random_entry_p": permutation_p_value(observed, rand) if trades else None,
    }
    year_bd = m.breakdown(trades, m.year_of, timeframe_seconds=tf)
    evidence = Evidence(
        stage=spec.partition,
        n_trades=len(trades),
        net_r=summary["avg_r"],  # type: ignore[arg-type]
        stress_net_r=sensitivity.get(f"{STRESS_COST_MULTIPLIER:g}"),
        gross_r=summary["avg_r_gross"],  # type: ignore[arg-type]
        bootstrap_p=boot.p_value_le_zero if boot else None,
        ci_low=boot.ci_low if boot else None,
        control_p=controls["random_entry_p"],
        ambiguous_share=0.0,
        frictionless=base.frictionless,
        n_controls=len(rand),
    )
    v = judge(evidence)
    return {
        "experiment_id": spec.experiment_id,
        "strategy_id": spec.strategy_id,
        "generator_id": PAIRS_GENERATOR,
        "generator_version": PAIRS_ENGINE_VERSION,
        "family_id": spec.family_id,
        "partition": spec.partition,
        "design_stage": spec.design_stage,
        "regime_filter": [],
        "instrument": f"{bars.instrument}/{other.instrument}",
        "contract_type": f"{bars.contract_type}/{other.contract_type}",
        "timeframe_seconds": tf,
        "dataset_id": f"{manifest.dataset_id}+{other_manifest.dataset_id}",
        "dataset_fingerprint": manifest.fingerprint,
        "aux_fingerprint": other_manifest.fingerprint,
        "source_origin": manifest.source_origin,
        "engineering_only": spec.engineering_mode,
        "data_level": "L1",
        "partition_bounds_utc": [_iso(view.start_ns), _iso(view.end_ns)],
        "quality_status": f"{quality.status}/{other_quality.status}",
        "quality_warnings": quality.warnings + other_quality.warnings,
        "params": asdict(params),
        "exit_policy": base.exit_policy,
        "cost_model": {"leg_a": asdict(cost_a), "leg_b": asdict(cost_b)},
        "diagnostics": m.diagnostics(base),
        "summary": summary,
        "cost_sensitivity_avg_r": sensitivity,
        "break_even_cost_multiplier": break_even_multiplier(
            [(float(k), x) for k, x in sensitivity.items()]
        ),
        "bootstrap": asdict(boot) if boot else None,
        "controls": controls,
        "by_year": year_bd,
        "by_direction": m.breakdown(
            trades,
            lambda t: "long_spread" if t.direction == 1 else "short_spread",
            timeframe_seconds=tf,
        ),
        "by_tag": {},
        "by_regime": {},
        "regime_coverage": {},
        "year_concentration": None,
        "verdict": {
            "status": v.status,
            "eligible_for_next_stage": v.eligible_for_next_stage,
            "reasons": v.reasons,
            "diagnosis": v.diagnosis,
            "rules_version": v.rules_version,
            "evidence": asdict(evidence),
            "engineering_only": spec.engineering_mode,
        },
        "trades_artifact": None,
        "n_entry_indices": len(trades),
        "runtime_seconds": round(time.monotonic() - started, 3),
        "worker": {"pid": os.getpid(), "python": platform.python_version()},
        "notes": [f"leg_b={leg_name}"],
    }
