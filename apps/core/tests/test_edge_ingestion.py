"""`edge.ingestion` tests (Milestone 17 "TRADE OBSERVATION PIPELINE").
Requires a real Postgres with migrations applied — mirrors
`test_edge_observations.py`'s own DB-dependent style. `research`/`paper`
objects here are plain, in-memory dataclasses constructed directly
(never persisted to their own schemas): `edge.ingestion` only ever reads
attributes off already-terminal objects a caller supplies, so no
`research`/`paper` database access happens anywhere in this file.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.edge.ingestion import (
    EdgeIngestionError,
    compute_replay_fingerprint,
    ingest_completed_paper_position,
    ingest_completed_research_trade,
)
from aurum_core.edge.observations import get_edge_observation_by_source_reference
from aurum_core.paper.positions import PaperClosedPosition
from aurum_core.paper.session import PaperSession
from aurum_core.research.execution import TradeResult
from aurum_core.research.experiments import ExperimentRecord

_T0 = datetime(2026, 1, 5, 14, 30, tzinfo=UTC)


def _experiment(**overrides: object) -> ExperimentRecord:
    base: dict[str, object] = {
        "experiment_id": f"exp-{uuid4().hex[:12]}",
        "hypothesis_id": "hyp-1",
        "family_id": "fam-1",
        "strategy_id": "strat-1",
        "strategy_version": "v1",
        "parameter_set_version": "p1",
        "dataset_manifest_id": "manifest-1",
        "manifest_regions_read": ("region-1",),
        "feature_engine_version": "fe-1",
        "feature_vector_schema_version": "fv-1",
        "regime_taxonomy_version": "rt-1",
        "regime_engine_version": "re-1",
        "execution_model_version": "em-1",
        "risk_profile_version": "rp-1",
        "application_commit_hash": "abc123",
        "random_seed": 42,
        "partition": "in_sample",
        "trial_number": 1,
        "is_frictionless": True,
        "outcome_status": "completed",
        "metrics": None,
        "created_at": _T0,
    }
    base.update(overrides)
    return ExperimentRecord(**base)  # type: ignore[arg-type]


def _trade(**overrides: object) -> TradeResult:
    base: dict[str, object] = {
        "correlation_id": f"corr-{uuid4().hex[:12]}",
        "candidate_params_hash": f"hash-{uuid4().hex[:12]}",
        "strategy_id": "strat-1",
        "strategy_version": "v1",
        "regime_record_ref": None,
        "direction": "long",
        "outcome": "CLOSED_TARGET",
        "entry_fill_price": Decimal("2000"),
        "exit_price": Decimal("2010"),
        "entry_time": _T0,
        "exit_time": _T0 + timedelta(hours=1),
        "r_multiple": Decimal("1.5"),
        "mae": Decimal("-0.2"),
        "mfe": Decimal("2.0"),
        "is_frictionless": True,
        "source_candle_ids": ("c1", "c2"),
    }
    base.update(overrides)
    return TradeResult(**base)  # type: ignore[arg-type]


def _paper_session(**overrides: object) -> PaperSession:
    base: dict[str, object] = {
        "session_id": f"sess-{uuid4().hex[:12]}",
        "start_time": _T0,
        "provider": "prov",
        "instrument": "XAUUSD",
        "strategy_versions": {"strat-1": "v1"},
        "feature_engine_version": "fe-1",
        "feature_vector_schema_version": "fv-1",
        "risk_profile_version": "rp-1",
        "system_version": "sys-1",
        "application_commit_hash": "abc123",
        "fingerprint": f"fp-{uuid4().hex[:12]}",
        "predecessor_session_id": None,
        "created_at": _T0,
        "starting_balance": DecimalValue.from_str("100000.00"),
        "account_currency": "USD",
        "instrument_metadata_ref": "instr-ref-1",
        "cost_assumptions_ref": "cost-ref-1",
        "max_staleness_seconds": 60,
    }
    base.update(overrides)
    return PaperSession(**base)  # type: ignore[arg-type]


def _closed_position(**overrides: object) -> PaperClosedPosition:
    base: dict[str, object] = {
        "position_id": f"pos-{uuid4().hex[:12]}",
        "session_id": "sess-1",
        "correlation_id": f"corr-{uuid4().hex[:12]}",
        "order_id": f"order-{uuid4().hex[:12]}",
        "candidate_params_hash": f"hash-{uuid4().hex[:12]}",
        "strategy_id": "strat-1",
        "strategy_version": "v1",
        "regime_record_ref": None,
        "provider": "prov",
        "market_session": "london",
        "instrument": "XAUUSD",
        "direction": "long",
        "average_price": Decimal("2000"),
        "stop_price": Decimal("1990"),
        "target_price": Decimal("2020"),
        "size": Decimal("1"),
        "opened_at": _T0,
        "outcome": "CLOSED_TARGET",
        "exit_price": Decimal("2020"),
        "closed_at": _T0 + timedelta(hours=1),
        "holding_time_seconds": 3600,
        "gross_realized_pnl": Decimal("20"),
        "commission": Decimal("1"),
        "net_realized_pnl": Decimal("19"),
        "r_multiple": Decimal("2.0"),
    }
    base.update(overrides)
    return PaperClosedPosition(**base)  # type: ignore[arg-type]


# --- compute_replay_fingerprint (pure) --------------------------------------


def test_replay_fingerprint_is_deterministic_across_calls() -> None:
    payload = {"a": "1", "b": Decimal("2"), "c": _T0}
    assert compute_replay_fingerprint(payload) == compute_replay_fingerprint(
        dict(payload)
    )


def test_replay_fingerprint_differs_when_payload_differs() -> None:
    first = compute_replay_fingerprint({"a": "1"})
    second = compute_replay_fingerprint({"a": "2"})
    assert first != second


# --- research ingestion: happy path -----------------------------------------


def test_ingest_research_trade_populates_lineage_fields() -> None:
    experiment = _experiment()
    trade = _trade()
    observation = ingest_completed_research_trade(
        experiment=experiment,
        trade=trade,
        session="london",
        setup_type="trend_pullback",
    )
    assert observation.source_reference == (
        f"research:{experiment.experiment_id}:{trade.correlation_id}"
    )
    assert observation.strategy_id == trade.strategy_id
    assert observation.strategy_version == experiment.strategy_version
    assert observation.hypothesis_id == experiment.hypothesis_id
    assert observation.experiment_id == experiment.experiment_id
    assert observation.family_id == experiment.family_id
    assert observation.feature_engine_version == experiment.feature_engine_version
    assert (
        observation.feature_vector_schema_version
        == experiment.feature_vector_schema_version
    )
    assert observation.regime_taxonomy_version == experiment.regime_taxonomy_version
    assert observation.regime_engine_version == experiment.regime_engine_version
    assert observation.dataset_manifest_id == experiment.dataset_manifest_id
    assert observation.random_seed == experiment.random_seed
    assert observation.execution_fingerprint == trade.candidate_params_hash
    assert observation.r_multiple == trade.r_multiple
    assert observation.holding_time_seconds == 3600
    assert observation.replay_fingerprint is not None


def test_ingest_research_trade_holding_time_is_none_without_exit_time() -> None:
    experiment = _experiment()
    trade = _trade(outcome="UNRESOLVED_DATA_ENDED", exit_time=None, exit_price=None)
    observation = ingest_completed_research_trade(
        experiment=experiment,
        trade=trade,
        session="london",
        setup_type="trend_pullback",
    )
    assert observation.holding_time_seconds is None


# --- research ingestion: idempotency -----------------------------------------


def test_ingest_research_trade_is_idempotent_on_repeat_processing() -> None:
    experiment = _experiment()
    trade = _trade()
    first = ingest_completed_research_trade(
        experiment=experiment, trade=trade, session="london", setup_type="t"
    )
    second = ingest_completed_research_trade(
        experiment=experiment, trade=trade, session="london", setup_type="t"
    )
    assert first.observation_id == second.observation_id
    assert first == second


def test_ingest_research_trade_idempotency_survives_a_fresh_object_with_same_identity() -> (
    None
):
    """Byte-identical results on reprocessing must hold even when the
    caller reconstructs the `ExperimentRecord`/`TradeResult` objects
    afresh (e.g. a replay run), as long as the identity fields
    (`experiment_id`/`correlation_id`) that derive `source_reference`
    match."""
    experiment_id = f"exp-{uuid4().hex[:12]}"
    correlation_id = f"corr-{uuid4().hex[:12]}"
    experiment = _experiment(experiment_id=experiment_id)
    trade = _trade(correlation_id=correlation_id)
    first = ingest_completed_research_trade(
        experiment=experiment, trade=trade, session="london", setup_type="t"
    )
    replayed_experiment = _experiment(experiment_id=experiment_id)
    replayed_trade = _trade(correlation_id=correlation_id)
    second = ingest_completed_research_trade(
        experiment=replayed_experiment,
        trade=replayed_trade,
        session="london",
        setup_type="t",
    )
    assert first.observation_id == second.observation_id
    stored = get_edge_observation_by_source_reference(first.source_reference)
    assert stored == first


# --- research ingestion: validation (fail loudly) ----------------------------


def test_ingest_research_trade_rejects_non_terminal_outcome() -> None:
    trade = _trade(outcome="EXPIRED_UNFILLED", entry_time=None, exit_time=None)
    with pytest.raises(EdgeIngestionError, match="not terminal"):
        ingest_completed_research_trade(
            experiment=_experiment(), trade=trade, session="london", setup_type="t"
        )


def test_ingest_research_trade_rejects_missing_entry_time() -> None:
    trade = _trade(entry_time=None)
    with pytest.raises(EdgeIngestionError, match="never filled"):
        ingest_completed_research_trade(
            experiment=_experiment(), trade=trade, session="london", setup_type="t"
        )


def test_ingest_research_trade_rejects_mismatched_strategy_id() -> None:
    trade = _trade(strategy_id="a-different-strategy")
    with pytest.raises(EdgeIngestionError, match="inconsistent"):
        ingest_completed_research_trade(
            experiment=_experiment(), trade=trade, session="london", setup_type="t"
        )


def test_ingest_research_trade_rejects_exit_time_before_entry_time() -> None:
    trade = _trade(exit_time=_T0 - timedelta(hours=1))
    with pytest.raises(EdgeIngestionError, match="inconsistent timestamps"):
        ingest_completed_research_trade(
            experiment=_experiment(), trade=trade, session="london", setup_type="t"
        )


@pytest.mark.parametrize(
    "field_name",
    [
        "feature_engine_version",
        "feature_vector_schema_version",
        "regime_taxonomy_version",
        "regime_engine_version",
        "dataset_manifest_id",
    ],
)
def test_ingest_research_trade_rejects_blank_lineage_fields(field_name: str) -> None:
    experiment = _experiment(**{field_name: ""})
    with pytest.raises(EdgeIngestionError, match="unknown/missing"):
        ingest_completed_research_trade(
            experiment=experiment, trade=_trade(), session="london", setup_type="t"
        )


def test_ingest_research_trade_rejects_blank_execution_fingerprint() -> None:
    trade = _trade(candidate_params_hash="")
    with pytest.raises(EdgeIngestionError, match="unknown/missing"):
        ingest_completed_research_trade(
            experiment=_experiment(), trade=trade, session="london", setup_type="t"
        )


def test_ingest_research_trade_rejects_duplicate_execution_fingerprint() -> None:
    shared_fingerprint = f"shared-hash-{uuid4().hex[:12]}"
    ingest_completed_research_trade(
        experiment=_experiment(),
        trade=_trade(candidate_params_hash=shared_fingerprint),
        session="london",
        setup_type="t",
    )
    with pytest.raises(EdgeIngestionError, match="duplicate"):
        ingest_completed_research_trade(
            experiment=_experiment(),
            trade=_trade(candidate_params_hash=shared_fingerprint),
            session="london",
            setup_type="t",
        )


# --- paper ingestion: happy path --------------------------------------------


def test_ingest_paper_position_populates_lineage_fields_and_derives_distances() -> None:
    session = _paper_session()
    position = _closed_position(session_id=session.session_id)
    observation = ingest_completed_paper_position(
        session=session,
        position=position,
        session_label="london",
        setup_type="trend_pullback",
    )
    assert observation.source_reference == (
        f"paper:{session.session_id}:{position.position_id}"
    )
    assert observation.strategy_id == position.strategy_id
    assert observation.strategy_version == position.strategy_version
    assert observation.feature_engine_version == session.feature_engine_version
    assert (
        observation.feature_vector_schema_version
        == session.feature_vector_schema_version
    )
    assert observation.execution_fingerprint == position.candidate_params_hash
    assert observation.replay_fingerprint == session.fingerprint
    assert observation.r_multiple == position.r_multiple
    assert observation.holding_time_seconds == position.holding_time_seconds
    assert observation.stop_distance == Decimal("10")
    assert observation.target_distance == Decimal("20")
    assert observation.planned_reward_risk_ratio == Decimal("2")
    # Paper genuinely has no hypothesis/experiment/dataset-manifest/random-seed
    # concept — honest absence, never fabricated.
    assert observation.hypothesis_id is None
    assert observation.experiment_id is None
    assert observation.dataset_manifest_id is None
    assert observation.random_seed is None


# --- paper ingestion: idempotency --------------------------------------------


def test_ingest_paper_position_is_idempotent_on_repeat_processing() -> None:
    session = _paper_session()
    position = _closed_position(session_id=session.session_id)
    first = ingest_completed_paper_position(
        session=session, position=position, session_label="london", setup_type="t"
    )
    second = ingest_completed_paper_position(
        session=session, position=position, session_label="london", setup_type="t"
    )
    assert first.observation_id == second.observation_id
    assert first == second


# --- paper ingestion: validation (fail loudly) -------------------------------


def test_ingest_paper_position_rejects_non_terminal_outcome() -> None:
    # `PaperClosedPosition.outcome` is only ever one of the three terminal
    # values by construction; a raw string is force-fit here purely to
    # prove the defensive check itself fires (never trusted implicitly).
    position = _closed_position(outcome="STILL_OPEN")
    with pytest.raises(EdgeIngestionError, match="not terminal"):
        ingest_completed_paper_position(
            session=_paper_session(),
            position=position,
            session_label="london",
            setup_type="t",
        )


def test_ingest_paper_position_rejects_closed_at_before_opened_at() -> None:
    position = _closed_position(closed_at=_T0 - timedelta(hours=1))
    with pytest.raises(EdgeIngestionError, match="inconsistent timestamps"):
        ingest_completed_paper_position(
            session=_paper_session(),
            position=position,
            session_label="london",
            setup_type="t",
        )


@pytest.mark.parametrize(
    "field_name", ["feature_engine_version", "feature_vector_schema_version"]
)
def test_ingest_paper_position_rejects_blank_lineage_fields(field_name: str) -> None:
    session = _paper_session(**{field_name: ""})
    position = _closed_position(session_id=session.session_id)
    with pytest.raises(EdgeIngestionError, match="unknown/missing"):
        ingest_completed_paper_position(
            session=session, position=position, session_label="london", setup_type="t"
        )


def test_ingest_paper_position_rejects_blank_execution_fingerprint() -> None:
    position = _closed_position(candidate_params_hash="")
    with pytest.raises(EdgeIngestionError, match="unknown/missing"):
        ingest_completed_paper_position(
            session=_paper_session(),
            position=position,
            session_label="london",
            setup_type="t",
        )


def test_ingest_paper_position_rejects_duplicate_execution_fingerprint() -> None:
    shared_fingerprint = f"shared-paper-hash-{uuid4().hex[:12]}"
    ingest_completed_paper_position(
        session=_paper_session(),
        position=_closed_position(candidate_params_hash=shared_fingerprint),
        session_label="london",
        setup_type="t",
    )
    with pytest.raises(EdgeIngestionError, match="duplicate"):
        ingest_completed_paper_position(
            session=_paper_session(),
            position=_closed_position(candidate_params_hash=shared_fingerprint),
            session_label="london",
            setup_type="t",
        )


def test_ingest_paper_position_zero_stop_distance_yields_no_reward_risk_ratio() -> None:
    position = _closed_position(
        stop_price=Decimal("2000"), average_price=Decimal("2000")
    )
    observation = ingest_completed_paper_position(
        session=_paper_session(),
        position=position,
        session_label="london",
        setup_type="t",
    )
    assert observation.stop_distance == Decimal("0")
    assert observation.planned_reward_risk_ratio is None
