"""Comparison reports (task brief "Comparison Reports"): champion vs.
challenger, structured data only. Requires a real Postgres with
migrations applied.
"""

from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

from aurum_core.challenger import (
    create_challenger,
    create_promoted_champion,
    generate_comparison_report,
    get_latest_comparison_report,
    seed_initial_champion,
)
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.research.experiments import create_experiment, record_trade
from aurum_core.research.hypotheses import record_hypothesis_status, register_hypothesis


def _registered_hypothesis_id(*, suffix: str) -> str:
    hypothesis_id = f"comparison-test-hyp-{suffix}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=hypothesis_id,
        statement="Test statement.",
        mechanism_reasoning="Test mechanism.",
        source="human",
        registered_by="test-suite",
    )
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="advance"
    )
    return hypothesis_id


def _make_challenger(*, suffix: str) -> tuple[str, str]:
    strategy_id = f"comparison-test-strategy-{suffix}"
    champion = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-X": DecimalValue.from_str("1.0")},
        created_by="test-suite",
    )
    hypothesis_id = _registered_hypothesis_id(suffix=suffix)
    challenger = create_challenger(
        champion_id=champion.champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-X",
        varied_parameter_display_alias="x",
        new_value=DecimalValue.from_str("1.5"),
        rationale="test",
        author="test-suite",
    )
    return champion.champion_id, challenger.challenger_id


def test_comparison_report_champion_metrics_none_for_a_seed_champion() -> None:
    champion_id, challenger_id = _make_challenger(suffix=uuid4().hex[:10])
    report = generate_comparison_report(
        champion_id=champion_id, challenger_id=challenger_id
    )
    assert report.champion_metrics is None
    assert report.champion_trade_count is None
    assert all(value is None for value in report.deltas.values())


def test_comparison_report_refuses_a_mismatched_champion_challenger_pair() -> None:
    champion_id_a, _ = _make_challenger(suffix=uuid4().hex[:10])
    _, challenger_id_b = _make_challenger(suffix=uuid4().hex[:10])
    with pytest.raises(ValueError, match="is not a challenger of champion"):
        generate_comparison_report(
            champion_id=champion_id_a, challenger_id=challenger_id_b
        )


def test_comparison_report_is_persisted_and_retrievable() -> None:
    champion_id, challenger_id = _make_challenger(suffix=uuid4().hex[:10])
    generated = generate_comparison_report(
        champion_id=champion_id, challenger_id=challenger_id
    )
    retrieved = get_latest_comparison_report(challenger_id)
    assert retrieved.champion_id == generated.champion_id
    assert retrieved.challenger_id == generated.challenger_id
    assert retrieved.stability == generated.stability


def test_get_latest_comparison_report_raises_when_none_generated() -> None:
    with pytest.raises(LookupError):
        get_latest_comparison_report("never-had-a-report")


def test_comparison_report_has_champion_metrics_after_a_real_promotion() -> None:
    """Seeds a champion whose *source* is itself
    `promoted_from_challenger` (mirroring what `promotion.promote_challenger`
    would produce) with a real recorded experiment family, so
    `champion_metrics` is honestly populated rather than `None`."""
    suffix = uuid4().hex[:10]
    strategy_id = f"comparison-test-promoted-{suffix}"
    seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-X": DecimalValue.from_str("1.0")},
        created_by="test-suite",
    )
    source_hypothesis_id = _registered_hypothesis_id(suffix=f"{suffix}-source")
    source_family_id = f"comparison-test-source-family-{suffix}"
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument="XAU/USD-COMPARISON-TEST",
        content_hash=f"comparison-test-{suffix}",
        row_count=1,
        created_by="test-suite",
    )
    experiment = create_experiment(
        hypothesis_id=source_hypothesis_id,
        family_id=source_family_id,
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_set_version=f"challenger:{source_family_id}",
        dataset_manifest_id=manifest_id,
        manifest_regions_read=(manifest_id,),
        feature_engine_version="fe-v1",
        feature_vector_schema_version="fv-v1",
        regime_taxonomy_version="regime-v1",
        regime_engine_version="regime-engine-v1",
        execution_model_version="doc-11-v1",
        risk_profile_version="rp-v1",
        application_commit_hash="test-commit",
        random_seed=1,
        partition="in_sample",
        is_frictionless=False,
        outcome_status="completed",
    )
    from datetime import UTC, datetime
    from decimal import Decimal

    from aurum_core.research.execution import TradeResult

    record_trade(
        experiment_id=experiment.experiment_id,
        trade=TradeResult(
            correlation_id="test-correlation",
            candidate_params_hash="test-hash",
            strategy_id=strategy_id,
            strategy_version="v1",
            regime_record_ref=None,
            direction="long",
            outcome="CLOSED_TARGET",
            entry_fill_price=Decimal("1900"),
            exit_price=Decimal("1905"),
            entry_time=datetime(2026, 1, 1, tzinfo=UTC),
            exit_time=datetime(2026, 1, 1, 1, tzinfo=UTC),
            r_multiple=Decimal("2.0"),
            mae=Decimal("0"),
            mfe=Decimal("5"),
            is_frictionless=False,
            source_candle_ids=("candle-1",),
        ),
    )

    promoted_champion = create_promoted_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-X": DecimalValue.from_str("1.2")},
        source_challenger_id=source_family_id,
        created_by="test-suite",
    )
    hypothesis_id = _registered_hypothesis_id(suffix=f"{suffix}-next")
    challenger = create_challenger(
        champion_id=promoted_champion.champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-X",
        varied_parameter_display_alias="x",
        new_value=DecimalValue.from_str("1.8"),
        rationale="test",
        author="test-suite",
    )

    report = generate_comparison_report(
        champion_id=promoted_champion.champion_id,
        challenger_id=challenger.challenger_id,
    )
    assert report.champion_metrics is not None
    assert report.champion_trade_count == 1
    assert report.deltas["trade_count"] is not None
