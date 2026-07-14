"""End-to-end Validation Pipeline tests (task brief: "Every challenger
must automatically pass through: Backtest -> Walk Forward -> Robustness
-> Validation Gates -> Promotion Gates -> Shadow Eligibility -> Paper
Eligibility"). Uses the null-effect fixture strategy (never a real
trading strategy, B-07 open) with real, varying price data, exactly the
pattern `test_research_backtest.py` already establishes. Requires a
real Postgres with migrations applied.
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from aurum_contracts import DecimalValue

import aurum_core.pipeline.coordinator as coordinator_module
from aurum_core.challenger import (
    ChallengerValidationError,
    ChallengerValidationResult,
    ExperimentVersions,
    create_challenger,
    get_challenger,
    get_status,
    run_challenger_validation,
    seed_initial_champion,
)
from aurum_core.common.rng import SeededRng
from aurum_core.marketdata.adapters.base import HistoricalBar
from aurum_core.registry import ensure_dataset_snapshot_manifest
from aurum_core.research import CostModel, record_holdout_unlock
from aurum_core.research.gates import ValidationGates
from aurum_core.research.hypotheses import record_hypothesis_status, register_hypothesis
from aurum_core.research.walkforward import WalkForwardWindow
from aurum_core.strategies.framework import StrategyInterface
from support.fixture_risk import AlwaysApproveRiskEvaluator
from support.fixture_strategies import (
    NullEffectStrategy,
    OverfitStrategy,
    ensure_fixture_strategy_registered,
)
from support.verified_candles import prepare_verified_candles

_OVERALL_START = datetime(2026, 2, 2, 0, 0, tzinfo=UTC)
_OVERALL_END = _OVERALL_START + timedelta(hours=6)


def _every_five_minute_mark(start: datetime, end: datetime) -> frozenset[datetime]:
    """Every 5-minute candle-close instant in `[start, end]` — the
    `OverfitStrategy` fixture's own `memorized_timestamps`, made dense
    enough that it trades (and, by construction, always wins) on every
    evaluation across the whole test range, giving a deterministic,
    genuinely positive-expectancy fixture distinct from the null-effect
    strategy's honest zero/negative expectancy."""
    marks = set()
    current = start
    while current <= end:
        marks.add(current)
        current += timedelta(minutes=5)
    return frozenset(marks)


def _generate_varying_bars(
    instrument: str, start: datetime, end: datetime
) -> list[HistoricalBar]:
    bars: list[HistoricalBar] = []
    price = Decimal("1900.00")
    direction = 1
    current = start
    minute_index = 0
    while current < end:
        if minute_index % 8 == 0:
            direction *= -1
        open_ = price
        close_ = price + Decimal("1.00") * direction
        high_ = max(open_, close_) + Decimal("0.75")
        low_ = min(open_, close_) - Decimal("0.75")
        bars.append(
            HistoricalBar(
                vendor="fake-test-vendor",
                instrument=instrument,
                resolution="1m",
                open_time=current,
                open=str(open_),
                high=str(high_),
                low=str(low_),
                close=str(close_),
                volume="100",
                raw_payload={
                    "open": str(open_),
                    "high": str(high_),
                    "low": str(low_),
                    "close": str(close_),
                    "volume": "100",
                },
            )
        )
        price = close_
        current += timedelta(minutes=1)
        minute_index += 1
    return bars


def _generate_trending_bars(
    instrument: str, start: datetime, end: datetime
) -> list[HistoricalBar]:
    """A monotonic uptrend, unlike `_generate_varying_bars`'s saw-tooth —
    a long-only strategy trading at every instant reaches its (fixed
    distance) target eventually and never its stop, giving deterministic,
    genuinely positive evidence. Used only where a test needs a
    favourable outcome; the saw-tooth generator remains the default for
    every other test, where a null/negative-expectancy fixture is
    exactly the point (DOC-15 AC-15-6: "the framework must be
    demonstrated capable of saying no before it is trusted to say yes")."""
    bars: list[HistoricalBar] = []
    price = Decimal("1900.00")
    current = start
    while current < end:
        open_ = price
        close_ = price + Decimal("0.50")
        high_ = close_ + Decimal("0.10")
        low_ = open_ - Decimal("0.10")
        bars.append(
            HistoricalBar(
                vendor="fake-test-vendor",
                instrument=instrument,
                resolution="1m",
                open_time=current,
                open=str(open_),
                high=str(high_),
                low=str(low_),
                close=str(close_),
                volume="100",
                raw_payload={
                    "open": str(open_),
                    "high": str(high_),
                    "low": str(low_),
                    "close": str(close_),
                    "volume": "100",
                },
            )
        )
        price = close_
        current += timedelta(minutes=1)
    return bars


def _lenient_gates(*, perturbation_trials: int = 1) -> ValidationGates:
    return ValidationGates(
        version="test-lenient-v1",
        min_in_sample_trades=1,
        min_out_of_sample_trades=1,
        walk_forward_efficiency_floor=DecimalValue.from_str("-100"),
        min_walk_forward_windows=1,
        complexity_budget_trades_per_parameter=1,
        trial_budget_per_family=1000,
        multiplicity_base_confidence_level=DecimalValue.from_str("0.50"),
        robustness_drawdown_multiple=DecimalValue.from_str("1000"),
        robustness_min_perturbation_trials=perturbation_trials,
        holdout_min_trades=1,
    )


def _versions() -> ExperimentVersions:
    return ExperimentVersions(
        feature_engine_version="fe-test-v1",
        feature_vector_schema_version="fv-test-v1",
        regime_taxonomy_version="regime-test-v1",
        regime_engine_version="regime-engine-test-v1",
        risk_profile_version="risk-profile-test-v1",
        application_commit_hash="test-commit",
    )


def _seed_fixture(
    *, suffix: str, trending: bool = False
) -> tuple[str, str, str, str, str]:
    """Seeds one continuous six-hour verified candle stream plus a
    champion/hypothesis/challenger. Returns `(challenger_id,
    dataset_manifest_id, holdout_dataset_manifest_id, instrument,
    strategy_id)`. Two manifest records are registered over the *same*
    underlying candle data — `research.validation.check_contamination`
    flags a family as contaminated whenever a non-holdout partition's
    `dataset_manifest_id` matches the holdout partition's (see
    `run_challenger_validation`'s own docstring), so a genuine holdout
    run needs its own manifest id even though nothing about the actual
    candles differs."""
    instrument = f"XAU/USD-CHALLENGER-TEST-{suffix}"
    strategy_id = f"challenger-pipeline-test-{suffix}"
    ensure_fixture_strategy_registered(strategy_id)

    bar_generator = _generate_trending_bars if trending else _generate_varying_bars
    bars = bar_generator(instrument, _OVERALL_START, _OVERALL_END)
    prepare_verified_candles(instrument, _OVERALL_START, _OVERALL_END, bars=bars)
    manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"challenger-pipeline-test-{suffix}",
        row_count=len(bars),
        created_by="test-suite",
    )
    holdout_manifest_id = ensure_dataset_snapshot_manifest(
        instrument=instrument,
        content_hash=f"challenger-pipeline-test-{suffix}-holdout",
        row_count=len(bars),
        created_by="test-suite",
    )

    champion = seed_initial_champion(
        strategy_id=strategy_id,
        strategy_version="v1",
        parameter_values={"FP-DISTANCE": DecimalValue.from_str("0.001")},
        created_by="test-suite",
    )
    hypothesis_id = f"challenger-pipeline-test-hyp-{suffix}"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=hypothesis_id,
        statement="Widening the distance fraction changes trade frequency.",
        mechanism_reasoning=(
            "A wider stop/target distance changes how often price crosses either level."
        ),
        source="human",
        registered_by="test-suite",
    )
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="test-suite advance"
    )
    challenger = create_challenger(
        champion_id=champion.champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id="FP-DISTANCE",
        varied_parameter_display_alias="distance_fraction",
        new_value=DecimalValue.from_str("0.0015"),
        rationale="Test rationale.",
        author="test-suite",
    )
    return (
        challenger.challenger_id,
        manifest_id,
        holdout_manifest_id,
        instrument,
        strategy_id,
    )


def _enable_strategy(
    monkeypatch: pytest.MonkeyPatch, strategy_id: str, *, config_version: str
) -> None:
    """Mirrors `test_research_backtest.py`'s own `_enable_null_effect` —
    `pipeline.UltronCoordinator` gates which strategies actually run
    through a separate `registry` configuration-version payload, not
    through the `strategy_registry` mapping alone."""
    monkeypatch.setattr(
        coordinator_module,
        "ensure_phase1_empty_configuration_version",
        lambda: config_version,
    )
    monkeypatch.setattr(
        coordinator_module,
        "get_configuration_version_payload",
        lambda _v: {"enabled_strategies": [strategy_id]},
    )


def _unlock_holdout_for_challenger(
    challenger_id: str, *, dataset_manifest_id: str
) -> None:
    """Milestone 15 Part G: `research.validation.check_holdout` now
    requires a matching `HoldoutUnlockRecord` (`family_id` ==
    `challenger.challenger_id`, per `run_challenger_validation`'s own
    docstring) before a family's holdout stage can ever reach
    `"proceed"`. A real reviewer identity/reason/scope, not a fabricated
    placeholder, mirrors what an actual human sign-off would look like."""
    challenger = get_challenger(challenger_id)
    record_holdout_unlock(
        family_id=challenger_id,
        hypothesis_id=challenger.hypothesis_id,
        dataset_manifest_id=dataset_manifest_id,
        reviewer_identity="test-suite-reviewer",
        reason="Test fixture authorization for a deterministic challenger-pipeline test.",
        scope_note=(
            f"Covers only challenger {challenger_id!r}, manifest "
            f"{dataset_manifest_id!r}."
        ),
        authorized_at=_OVERALL_START,
    )


def _run(
    *,
    monkeypatch: pytest.MonkeyPatch,
    challenger_id: str,
    manifest_id: str,
    holdout_manifest_id: str,
    instrument: str,
    strategy_id: str,
    seed: int,
    gates: ValidationGates,
    strategy: StrategyInterface | None = None,
    include_walk_forward_and_holdout: bool = True,
    is_span: tuple[datetime, datetime] | None = None,
) -> ChallengerValidationResult:
    _enable_strategy(
        monkeypatch, strategy_id, config_version=f"challenger-test-config-{strategy_id}"
    )
    if strategy is None:
        strategy = NullEffectStrategy(strategy_id=strategy_id, strategy_version="v1")
    default_is = (_OVERALL_START, _OVERALL_START + timedelta(hours=2))
    is_start, is_end = is_span if is_span is not None else default_is
    oos_start = _OVERALL_START + timedelta(hours=2)
    oos_end = _OVERALL_START + timedelta(hours=4)
    windows: tuple[WalkForwardWindow, ...] = ()
    holdout: tuple[datetime, datetime] | None = None
    if include_walk_forward_and_holdout:
        window_test_start = _OVERALL_START + timedelta(hours=4)
        window_test_end = _OVERALL_START + timedelta(hours=5)
        windows = (
            WalkForwardWindow(
                scheme_version="v1-rolling",
                window_index=0,
                train_start=_OVERALL_START + timedelta(hours=3),
                train_end=window_test_start,
                test_start=window_test_start,
                test_end=window_test_end,
            ),
        )
        holdout = (
            _OVERALL_START + timedelta(hours=5),
            _OVERALL_START + timedelta(hours=6),
        )

    return run_challenger_validation(
        challenger_id=challenger_id,
        strategy=strategy,
        instrument=instrument,
        timeframe="5m",
        in_sample=(is_start, is_end),
        out_of_sample=(oos_start, oos_end),
        dataset_manifest_id=manifest_id,
        risk_evaluator=AlwaysApproveRiskEvaluator(),
        cost_model=CostModel(
            spread=DecimalValue.from_str("0.10"), slippage=DecimalValue.from_str("0.05")
        ),
        versions=_versions(),
        rng=SeededRng(seed=seed),
        gates=gates,
        walk_forward_windows=windows,
        holdout=holdout,
        holdout_dataset_manifest_id=(
            holdout_manifest_id if holdout is not None else None
        ),
    )


def test_favourable_run_reaches_promotion_candidate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Uses `OverfitStrategy` over a monotonic uptrend fixture (`trending=True`
    — a long-only strategy trading at every instant reaches its target and
    never its stop), not the null-effect/saw-tooth fixture: the null-effect
    strategy has an honest zero/negative expectancy after costs, and
    correctly never reaches `candidate_for_validation` (see
    `test_a_stage_that_never_ran_leaves_it_at_validated_not_rejected`'s own
    use of it). This test needs a fixture with genuine, deterministic
    positive evidence to exercise the favourable path at all."""
    challenger_id, manifest_id, holdout_manifest_id, instrument, strategy_id = (
        _seed_fixture(suffix=uuid4().hex[:10], trending=True)
    )
    strategy = OverfitStrategy(
        strategy_id=strategy_id,
        strategy_version="v1",
        memorized_timestamps=_every_five_minute_mark(_OVERALL_START, _OVERALL_END),
    )
    _unlock_holdout_for_challenger(
        challenger_id, dataset_manifest_id=holdout_manifest_id
    )
    result = _run(
        monkeypatch=monkeypatch,
        challenger_id=challenger_id,
        manifest_id=manifest_id,
        holdout_manifest_id=holdout_manifest_id,
        instrument=instrument,
        strategy_id=strategy_id,
        strategy=strategy,
        seed=1234,
        gates=_lenient_gates(),
    )
    assert result.final_status == "promotion_candidate"
    assert result.research_promotion.recommendation == "candidate_for_validation"
    assert result.shadow_eligibility.status == "eligible"
    assert result.paper_eligibility.status == "eligible"
    assert get_status(challenger_id) == "promotion_candidate"


def test_a_stage_that_never_ran_leaves_it_at_validated_not_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No walk-forward window and no holdout supplied at all -> those
    stages honestly report insufficient_evidence, not proceed -> the
    research promotion recommendation is 'needs_more_evidence', which
    this framework treats as honestly inconclusive — the challenger
    stays at 'validated' (neither promoted-toward nor rejected), never
    coerced into either terminal outcome merely because evidence is
    still incomplete."""
    challenger_id, manifest_id, holdout_manifest_id, instrument, strategy_id = (
        _seed_fixture(suffix=uuid4().hex[:10])
    )
    result = _run(
        monkeypatch=monkeypatch,
        challenger_id=challenger_id,
        manifest_id=manifest_id,
        holdout_manifest_id=holdout_manifest_id,
        instrument=instrument,
        strategy_id=strategy_id,
        seed=1234,
        gates=_lenient_gates(),
        include_walk_forward_and_holdout=False,
    )
    assert result.research_promotion.recommendation == "needs_more_evidence"
    assert result.final_status == "validated"
    assert result.shadow_eligibility.status == "ineligible"
    assert result.paper_eligibility.status == "ineligible"
    assert get_status(challenger_id) == "validated"


def test_lifecycle_advances_through_every_expected_stage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from aurum_core.challenger import list_status_history

    challenger_id, manifest_id, holdout_manifest_id, instrument, strategy_id = (
        _seed_fixture(suffix=uuid4().hex[:10], trending=True)
    )
    strategy = OverfitStrategy(
        strategy_id=strategy_id,
        strategy_version="v1",
        memorized_timestamps=_every_five_minute_mark(_OVERALL_START, _OVERALL_END),
    )
    _unlock_holdout_for_challenger(
        challenger_id, dataset_manifest_id=holdout_manifest_id
    )
    _run(
        monkeypatch=monkeypatch,
        challenger_id=challenger_id,
        manifest_id=manifest_id,
        holdout_manifest_id=holdout_manifest_id,
        instrument=instrument,
        strategy_id=strategy_id,
        strategy=strategy,
        seed=1234,
        gates=_lenient_gates(),
    )
    statuses = [event["status"] for event in list_status_history(challenger_id)]
    assert statuses == [
        "draft",
        "queued",
        "running",
        "completed",
        "validated",
        "promotion_candidate",
    ]


def test_a_genuine_failure_marks_the_challenger_failed_and_reraises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    challenger_id, _manifest_id, holdout_manifest_id, instrument, strategy_id = (
        _seed_fixture(suffix=uuid4().hex[:10])
    )
    with pytest.raises(ChallengerValidationError):
        _run(
            monkeypatch=monkeypatch,
            challenger_id=challenger_id,
            manifest_id="this-manifest-id-does-not-exist",
            holdout_manifest_id=holdout_manifest_id,
            instrument=instrument,
            strategy_id=strategy_id,
            seed=1234,
            gates=_lenient_gates(),
        )
    assert get_status(challenger_id) == "failed"


def test_validation_is_deterministically_replayable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """T-REPLAY, applied to the challenger validation pipeline: two
    independent challengers with an identical configuration, run against
    identical data with the same seed, must reach byte-identical
    in-sample/out-of-sample metrics and the same final verdict."""
    suffix = uuid4().hex[:10]
    challenger_id_a, manifest_id, holdout_manifest_id, instrument, strategy_id = (
        _seed_fixture(suffix=suffix)
    )

    # A second, independent challenger with the exact same configuration
    # (same champion values, same varied parameter/value) but its own id.
    from aurum_core.challenger import get_challenger, get_current_champion

    challenger_a = get_challenger(challenger_id_a)
    champion = get_current_champion(strategy_id)
    hypothesis_id = f"challenger-pipeline-test-hyp-{suffix}-replay"
    register_hypothesis(
        hypothesis_id=hypothesis_id,
        family_id=hypothesis_id,
        statement="Replay determinism check.",
        mechanism_reasoning="Identical configuration must replay identically.",
        source="human",
        registered_by="test-suite",
    )
    record_hypothesis_status(
        hypothesis_id=hypothesis_id, status="registered", note="test-suite advance"
    )
    challenger_b = create_challenger(
        champion_id=champion.champion_id,
        hypothesis_id=hypothesis_id,
        varied_parameter_id=challenger_a.varied_parameter_id,
        varied_parameter_display_alias=challenger_a.varied_parameter_display_alias,
        new_value=challenger_a.challenger_value,
        rationale="Replay determinism check.",
        author="test-suite",
    )

    result_a = _run(
        monkeypatch=monkeypatch,
        challenger_id=challenger_id_a,
        manifest_id=manifest_id,
        holdout_manifest_id=holdout_manifest_id,
        instrument=instrument,
        strategy_id=strategy_id,
        seed=99,
        gates=_lenient_gates(),
    )
    result_b = _run(
        monkeypatch=monkeypatch,
        challenger_id=challenger_b.challenger_id,
        manifest_id=manifest_id,
        holdout_manifest_id=holdout_manifest_id,
        instrument=instrument,
        strategy_id=strategy_id,
        seed=99,
        gates=_lenient_gates(),
    )

    assert (
        result_a.in_sample_metrics.r_multiples == result_b.in_sample_metrics.r_multiples
    )
    assert (
        result_a.out_of_sample_metrics.r_multiples
        == result_b.out_of_sample_metrics.r_multiples
    )
    assert (
        result_a.validation_report.final_verdict
        == result_b.validation_report.final_verdict
    )
    assert (
        result_a.research_promotion.recommendation
        == result_b.research_promotion.recommendation
    )


def test_parameter_sensitivity_event_is_recorded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlalchemy import select

    from aurum_core.challenger.db import session_scope
    from aurum_core.challenger.models import ChallengerEventRow

    challenger_id, manifest_id, holdout_manifest_id, instrument, strategy_id = (
        _seed_fixture(suffix=uuid4().hex[:10])
    )
    _run(
        monkeypatch=monkeypatch,
        challenger_id=challenger_id,
        manifest_id=manifest_id,
        holdout_manifest_id=holdout_manifest_id,
        instrument=instrument,
        strategy_id=strategy_id,
        seed=1234,
        gates=_lenient_gates(perturbation_trials=2),
    )
    with session_scope() as db:
        row = db.execute(
            select(ChallengerEventRow).where(
                ChallengerEventRow.subject_id == challenger_id,
                ChallengerEventRow.kind == "parameter_sensitivity_recorded",
            )
        ).scalar_one_or_none()
        assert row is not None
        assert row.payload["varied_parameter_id"] == "FP-DISTANCE"
        assert len(row.payload["trials"]) == 2
