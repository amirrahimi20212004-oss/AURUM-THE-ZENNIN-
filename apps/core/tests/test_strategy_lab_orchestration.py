"""Strategy Lab orchestration: content-addressed specs, the persistent
store, crash recovery, ledgers, the parallel scheduler and the loop."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from aurum_core.strategy_lab.data.bars import load_csv
from aurum_core.strategy_lab.data.manifest import write_manifest
from aurum_core.strategy_lab.engine.orders import CostModel
from aurum_core.strategy_lab.orchestration.config import DatasetEntry, LabConfig
from aurum_core.strategy_lab.orchestration.experiment import (
    ENGINEERING_PREFIX,
    DatasetRef,
    ExperimentSpec,
)
from aurum_core.strategy_lab.orchestration.ledger import (
    EvidenceLedger,
    LedgerCorruptError,
    ResearchMemory,
)
from aurum_core.strategy_lab.orchestration.loop import ResearchLoop
from aurum_core.strategy_lab.orchestration.scheduler import (
    Budget,
    ParallelResearchScheduler,
)
from aurum_core.strategy_lab.orchestration.store import ExperimentStore
from aurum_core.strategy_lab.synthetic import (
    SyntheticSpec,
    synthetic_bars,
    synthetic_manifest,
    write_csv,
)
from aurum_core.strategy_lab.vocabulary import StatusTransitionError

COST = CostModel(name="c", spread=0.3, slippage_per_side=0.05, commission_per_side=0.0)


def _dataset(
    tmp_path: Path,
    *,
    days: int = 80,
    persistence: float = 0.0,
    seed: int = 1,
    name: str = "d",
    origin: str = "synthetic",
) -> tuple[Path, DatasetRef]:
    bars = synthetic_bars(
        SyntheticSpec(days=days, seed=seed, persistence=persistence), instrument="SYN"
    )
    path = write_csv(bars, tmp_path / f"{name}.csv")
    loaded = load_csv(
        path,
        instrument="SYN",
        contract_type="spot",
        timeframe_seconds=300,
        volume_type="real_volume",
    )
    m = replace(synthetic_manifest(loaded, dataset_id=name, file=path.name), source_origin=origin)  # type: ignore[arg-type]
    done = write_manifest(path, loaded, m)
    return path, DatasetRef(
        path=str(path),
        fingerprint=done.fingerprint,
        dataset_id=name,
        instrument_key=f"{name}|spot|synthetic",
    )


def _spec(ref: DatasetRef, **kw: object) -> ExperimentSpec:
    base: dict[str, object] = {
        "strategy_id": "QUANT-03",
        "generator_id": "ts_momentum",
        "params": {"lookback": 12},
        "exit_policy": {"max_hold_bars": 12},
        "cost": asdict(COST),
        "dataset": ref,
        "partition": "development",
        "family_id": f"{ENGINEERING_PREFIX}QUANT-03@{ref.instrument_key}",
        "n_controls": 5,
        "engineering_mode": True,
    }
    base.update(kw)
    return ExperimentSpec(**base)  # type: ignore[arg-type]


def test_spec_identity_is_content_addressed(tmp_path: Path) -> None:
    _, ref = _dataset(tmp_path, days=5)
    a = _spec(ref)
    assert a.experiment_id == _spec(ref).experiment_id
    assert a.experiment_id != _spec(ref, params={"lookback": 6}).experiment_id
    # Defaults resolve: stating a default explicitly is the same experiment.
    assert (
        a.experiment_id
        == _spec(ref, params={"lookback": 12, "threshold_atr": 1.0}).experiment_id
    )
    # Lineage does not change identity; a justified replication does.
    assert (
        a.experiment_id
        == replace(
            a, parent_experiment_id="x", hypothesis_note="n", design_stage="follow_up"
        ).experiment_id
    )
    assert (
        a.experiment_id
        != replace(
            a, replication_of="exp-1", replication_reason="cross-check"
        ).experiment_id
    )
    assert ExperimentSpec.from_json(a.to_json()).experiment_id == a.experiment_id


def test_store_dedups_retries_and_enforces_transitions(tmp_path: Path) -> None:
    _, ref = _dataset(tmp_path, days=5)
    store = ExperimentStore(tmp_path / "state")
    s = _spec(ref)
    assert store.enqueue(s, priority=1.0) is True
    assert store.enqueue(s, priority=9.0) is False
    store.claim(s.experiment_id, owner="o", lease_seconds=60)
    assert store.fail(s.experiment_id, error="transient", retryable=True) == "QUEUED"
    store.claim(s.experiment_id, owner="o", lease_seconds=60)
    assert (
        store.fail(s.experiment_id, error="again", retryable=True) == "FAILED"
    )  # max_attempts = 2
    with pytest.raises(StatusTransitionError):
        store.claim(s.experiment_id, owner="o", lease_seconds=60)
    kinds = [e[2] for e in store.events(s.experiment_id)]
    assert "dedup_skipped" in kinds and kinds.count("state:QUEUED->RUNNING") == 2


def test_dead_owner_is_recovered_and_dependencies_gate_dispatch(tmp_path: Path) -> None:
    _, ref = _dataset(tmp_path, days=5)
    store = ExperimentStore(tmp_path / "state")
    parent, child = _spec(ref), _spec(ref, params={"lookback": 6})
    store.enqueue(parent, priority=1.0)
    store.enqueue(child, priority=5.0, depends_on=[parent.experiment_id])
    assert [q.experiment_id for q in store.ready()] == [parent.experiment_id]
    store.claim(parent.experiment_id, owner="crashed-session", lease_seconds=3600)
    assert store.recover(live_owners=set()) == [parent.experiment_id]
    assert store.get(parent.experiment_id)["state"] == "QUEUED"  # type: ignore[index]
    store.claim(parent.experiment_id, owner="o", lease_seconds=60)
    store.fail(parent.experiment_id, error="boom", retryable=False)
    assert store.ready() == []
    assert store.get(child.experiment_id)["state"] == "CANCELLED"  # type: ignore[index]


def test_ledgers_are_tamper_evident(tmp_path: Path) -> None:
    ledger = EvidenceLedger(tmp_path / "e.jsonl")
    for i in range(3):
        ledger.append("x", {"i": i})
    assert ledger.verify() == 3
    lines = (tmp_path / "e.jsonl").read_text().splitlines()
    lines[1] = lines[1].replace('"i":1', '"i":7')
    (tmp_path / "e.jsonl").write_text("\n".join(lines) + "\n")
    with pytest.raises(LedgerCorruptError):
        EvidenceLedger(tmp_path / "e.jsonl").verify()


def test_memory_enforces_status_transitions_and_evidence(tmp_path: Path) -> None:
    mem = ResearchMemory(tmp_path / "m.jsonl")
    with pytest.raises(ValueError, match="evidence"):
        mem.set_status("S", "PROMISING", reason="r", evidence=[])
    mem.set_status("S", "FAILED", reason="no edge", evidence=["e1"])
    with pytest.raises(StatusTransitionError):
        mem.set_status("S", "VALIDATED", reason="by fiat", evidence=["e2"])
    assert mem.status_of("S").status == "FAILED"  # type: ignore[union-attr]
    assert mem.verify() == 1  # both refused changes left no record


def _run(
    state: Path, specs: list[ExperimentSpec], workers: int, **budget: object
) -> ParallelResearchScheduler:
    sched = ParallelResearchScheduler(
        state,
        budget=Budget(max_workers=workers, max_wall_seconds=600, **budget),  # type: ignore[arg-type]
        log=lambda s: None,
    )
    for s in specs:
        sched.store.enqueue(s, priority=1.0)
    sched.stats = sched.run()  # type: ignore[attr-defined]
    return sched


def _summaries(sched: ParallelResearchScheduler) -> dict[str, object]:
    out: dict[str, object] = {}
    for row in sched.store.rows("state='SUCCEEDED'"):
        r = sched.store.result(row["experiment_id"]) or {}
        out[row["experiment_id"]] = (
            r["summary"],
            r["controls"],
            r["bootstrap"],
            r["cost_sensitivity_avg_r"],
        )
    return out


def test_parallel_results_are_identical_to_serial(tmp_path: Path) -> None:
    _, ref = _dataset(tmp_path, days=60)
    specs = [_spec(ref, params={"lookback": k}) for k in (3, 6, 12, 24)]
    serial = _run(tmp_path / "serial", specs, workers=1)
    parallel = _run(tmp_path / "parallel", specs, workers=2)
    assert parallel.stats.peak_parallel == 2  # type: ignore[attr-defined]
    assert _summaries(serial) == _summaries(parallel)
    assert len(_summaries(parallel)) == 4
    assert EvidenceLedger(tmp_path / "parallel" / "evidence.jsonl").verify() == 4
    progress = json.loads((tmp_path / "parallel" / "progress.json").read_text())
    assert progress["counts"]["SUCCEEDED"] == 4 and "resources" in progress


def test_budget_caps_dispatch_and_resume_finishes_the_rest(tmp_path: Path) -> None:
    _, ref = _dataset(tmp_path, days=30)
    specs = [_spec(ref, params={"lookback": k}) for k in (3, 6, 12)]
    first = _run(tmp_path / "s", specs, workers=1, max_experiments=2)
    assert first.stats.dispatched == 2 and first.stats.stop_reason == "experiment budget reached"  # type: ignore[attr-defined]
    second = _run(tmp_path / "s", [], workers=1)
    assert second.store.counts() == {"SUCCEEDED": 3}


def test_interrupted_run_resumes_without_rerunning_completed_work(
    tmp_path: Path,
) -> None:
    _, ref = _dataset(tmp_path, days=30)
    a, b = _spec(ref, params={"lookback": 3}), _spec(ref, params={"lookback": 6})
    done = _run(tmp_path / "s", [a], workers=1)
    store = done.store
    store.enqueue(b, priority=1.0)
    store.claim(b.experiment_id, owner="session-that-died", lease_seconds=3600)
    resumed = _run(tmp_path / "s", [], workers=1)
    assert b.experiment_id in resumed.stats.recovered  # type: ignore[attr-defined]
    assert resumed.store.counts() == {"SUCCEEDED": 2} and resumed.stats.dispatched == 1  # type: ignore[attr-defined]


def test_cancel_file_stops_dispatch_and_cancels_the_queue(tmp_path: Path) -> None:
    _, ref = _dataset(tmp_path, days=20)
    state = tmp_path / "s"
    state.mkdir()
    (state / "CANCEL").write_text("now")
    sched = _run(state, [_spec(ref, params={"lookback": k}) for k in (3, 6)], workers=1)
    assert sched.stats.stop_reason == "cancel requested" and sched.store.counts() == {"CANCELLED": 2}  # type: ignore[attr-defined]


def test_synthetic_data_is_blocked_outside_engineering_mode(tmp_path: Path) -> None:
    _, ref = _dataset(tmp_path, days=20)
    spec = _spec(ref, engineering_mode=False, family_id="QUANT-03@x")
    sched = _run(tmp_path / "s", [spec], workers=1)
    row = sched.store.get(spec.experiment_id)
    assert (
        row is not None
        and row["error"].startswith("BLOCKED")
        and "real_market" in row["error"]
    )


def test_mlflow_mirror_records_the_experiment(tmp_path: Path) -> None:
    pytest.importorskip("mlflow")
    from aurum_core.strategy_lab.orchestration.tracking import (
        EXPERIMENT_NAME,
        MlflowMirror,
    )

    _, ref = _dataset(tmp_path, days=20)
    state = tmp_path / "s"
    state.mkdir()
    mirror = MlflowMirror(state)
    sched = ParallelResearchScheduler(
        state, budget=Budget(max_workers=1), mirror=mirror, log=lambda s: None
    )
    spec = _spec(ref)
    sched.store.enqueue(spec, priority=1.0)
    sched.run()
    import mlflow

    runs = mlflow.search_runs(experiment_names=[EXPERIMENT_NAME], output_format="list")
    assert len(runs) == 1
    tags = runs[0].data.tags
    assert (
        tags["experiment_id"] == spec.experiment_id
        and tags["dataset_fingerprint"] == ref.fingerprint
    )
    assert tags["engineering_only"] == "True" and "n_trades" in runs[0].data.metrics


def test_loop_governance_flow_on_a_planted_effect(tmp_path: Path) -> None:
    """Power test (engineering only): the loop finds a planted effect,
    runs the exit grid on the best variant, takes exactly one validation
    look, and records every step in memory — and the reversal family,
    which bets against the planted effect, fails."""
    path, ref = _dataset(tmp_path, days=160, persistence=0.4, seed=11, name="planted")
    entry = DatasetEntry(
        file=path, instrument_key=ref.instrument_key, aliases=("ES",), cost=COST
    )
    cfg = LabConfig(
        state_dir=tmp_path / "state",
        datasets=(entry,),
        engineering_mode=True,
        n_controls=39,
        budget=Budget(max_workers=2, max_experiments=40, max_wall_seconds=900),
        strategies=("QUANT-03", "QUANT-04"),
        max_cycles=2,
    )
    start = time.time()
    report = ResearchLoop(cfg, log=lambda s: None).run()
    assert time.time() - start < 900
    store = ExperimentStore(cfg.state_dir)
    stages = [
        json.loads(r["spec_json"])["design_stage"]
        for r in store.rows(
            "family_id=?", (f"{ENGINEERING_PREFIX}QUANT-03@{ref.instrument_key}",)
        )
    ]
    assert "exit_grid" in stages and stages.count("validation") == 1
    mem = ResearchMemory(cfg.state_dir / "memory.jsonl")
    statuses = {k: v.status for k, v in mem.all_statuses().items()}
    # The reversal family bets against the planted effect: every entry-grid
    # variant loses, and it never earns belief. (With bridge-built bars a
    # regime-filtered follow-up can land marginally above zero, which the
    # pre-registered rule calls INCONCLUSIVE rather than FAILED.)
    reversal = f"{ENGINEERING_PREFIX}QUANT-04@{ref.instrument_key}"
    assert statuses[reversal] in ("FAILED", "INCONCLUSIVE")
    for r in store.rows("family_id=? AND state='SUCCEEDED'", (reversal,)):
        if json.loads(r["spec_json"])["design_stage"] == "entry_grid":
            assert (store.result(r["experiment_id"]) or {})["summary"]["avg_r"] < 0
    assert all(k.startswith(ENGINEERING_PREFIX) for k in statuses)
    base_validations = [
        r
        for r in store.rows("partition='validation'")
        if "::COND::" not in r["family_id"]
    ]
    assert len(base_validations) == 1 and mem.verify() > 0
    assert report.validations_enqueued >= len(base_validations)
    assert (cfg.state_dir / "checkpoint.json").exists()


def test_p836_conditional_stages_and_report(tmp_path: Path) -> None:
    """P836 wiring (engineering only): once a family's development stage
    concludes, its best variant gets one conditional study and one recency
    study in their own families, and the deliverables report renders all
    twelve sections — with zero real-market experiments, said plainly."""
    from aurum_core.strategy_lab.p836_report import collect_p836, render_p836

    path, ref = _dataset(tmp_path, days=200, persistence=0.4, seed=12, name="p836")
    entry = DatasetEntry(
        file=path, instrument_key=ref.instrument_key, aliases=("ES",), cost=COST
    )
    cfg = LabConfig(
        state_dir=tmp_path / "state",
        datasets=(entry,),
        engineering_mode=True,
        n_controls=39,
        budget=Budget(max_workers=2, max_experiments=60, max_wall_seconds=900),
        strategies=("QUANT-03",),
        max_cycles=3,
    )
    report = ResearchLoop(cfg, log=lambda s: None).run()
    assert report.conditional_enqueued == 2
    store = ExperimentStore(cfg.state_dir)
    cond = store.rows("family_id LIKE ?", ("%::COND::QUANT-03@%",))
    rec = store.rows("family_id LIKE ?", ("%::RECENCY::QUANT-03@%",))
    assert cond and rec
    assert all(
        json.loads(r["spec_json"])["design_stage"] in ("conditional", "validation")
        for r in cond
    )
    base_family = f"{ENGINEERING_PREFIX}QUANT-03@{ref.instrument_key}"
    parent = json.loads(cond[0]["spec_json"])["parent_experiment_id"]
    assert store.rows("experiment_id=? AND family_id=?", (parent, base_family))
    mem = ResearchMemory(cfg.state_dir / "memory.jsonl")
    assert (
        mem.by_kind().get("recency_study", 0)
        + sum("RECENCY" in k for k in mem.all_statuses())
        >= 1
    )
    data = collect_p836(cfg)
    assert data["real_market_experiments"] == 0
    assert any(b["subject"] == "P836-ORB" for b in data["blockers"])
    text = render_p836(data)
    for n in range(1, 13):
        assert f"## {n}." in text
    assert "**Real-market experiments: 0.**" in text
    assert "*(engineering)*" in text


def test_signal_exit_strategies_run_with_matched_controls(tmp_path: Path) -> None:
    """Regression (found by the P836 engineering run): the random-entry
    controls were simulated without the strategy's exit masks, so every
    signal-exit experiment (RASCHKE-B's default plan) raised instead of
    running. Controls now leave the market by the same signal exits."""
    from aurum_core.strategy_lab.orchestration.experiment import run_experiment

    _, ref = _dataset(tmp_path, days=60, seed=5)
    spec = _spec(
        ref,
        strategy_id="RASCHKE-B",
        generator_id="raschke_b_momentum",
        params={"entry_rule": "alignment_cross", "exit_rule": "osc_cross"},
        exit_policy={"signal_exit": True, "session_close": "new_york"},
        family_id=f"{ENGINEERING_PREFIX}RASCHKE-B@{ref.instrument_key}",
    )
    result = run_experiment(spec, state_dir=tmp_path / "state")
    assert result["summary"]["n_trades"] > 0
    assert result["controls"]["n_random_controls"] == spec.n_controls
    assert result["summary"]["exit_reasons"].get("signal_exit", 0) > 0
