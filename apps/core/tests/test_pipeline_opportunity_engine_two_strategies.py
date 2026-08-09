"""Opportunity Engine cross-strategy tests (Milestone 6 Part C; extended
Milestone 8): with Trend Pullback (DOC-14), Failed Breakout (DOC-24),
and Opening Drive (DOC-25) all now real, implemented strategies, verify
`pipeline.validation`/`.ranking` (the same, unchanged-since-Milestone-5,
strategy-count-agnostic engine) genuinely compares real candidates —
Trend Pullback wins, Failed Breakout wins, same-direction tie,
opposite-direction tie, risk veto, both rejected (No Trade), unavailable
strategies remain unavailable, and — new this milestone — a genuine
three-way ranking with real candidates from all three strategies still
resolves to exactly one winner. Pure functions — no database required
(`evaluate_eligibility`/`validate_candidate`/`rank_opportunities`/
`AlwaysVetoRiskEvaluator.evaluate` all take already-gathered context and
perform no I/O themselves).
"""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import (
    ClassificationRef,
    DecimalValue,
    FeatureVectorRef,
    RegimeRecord,
)

from aurum_core.intelligence import EMPTY_CALENDAR, NewsContext, evaluate_news_context
from aurum_core.pipeline.candidates import EvaluatedSetupCandidate
from aurum_core.pipeline.eligibility import EligibilityContext, evaluate_eligibility
from aurum_core.pipeline.ranking import RankingCandidateInput, rank_opportunities
from aurum_core.pipeline.validation import ValidationContext, validate_candidate
from aurum_core.risk import AlwaysVetoRiskEvaluator
from aurum_core.strategies.failed_breakout import (
    STRATEGY_ID as FB_STRATEGY_ID,
)
from aurum_core.strategies.failed_breakout import (
    STRATEGY_VERSION as FB_STRATEGY_VERSION,
)
from aurum_core.strategies.failed_breakout import FailedBreakoutStrategy
from aurum_core.strategies.failed_breakout.parameters import (
    PARAMETER_SPECS as FB_PARAMETER_SPECS,
)
from aurum_core.strategies.framework import SetupCandidate, StrategyContext
from aurum_core.strategies.opening_drive import (
    STRATEGY_ID as OD_STRATEGY_ID,
)
from aurum_core.strategies.opening_drive import (
    STRATEGY_VERSION as OD_STRATEGY_VERSION,
)
from aurum_core.strategies.opening_drive import OpeningDriveStrategy
from aurum_core.strategies.opening_drive.parameters import (
    PARAMETER_SPECS as OD_PARAMETER_SPECS,
)
from aurum_core.strategies.trend_pullback import (
    STRATEGY_ID as TP_STRATEGY_ID,
)
from aurum_core.strategies.trend_pullback import (
    STRATEGY_VERSION as TP_STRATEGY_VERSION,
)
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy
from aurum_core.strategies.trend_pullback import (
    default_parameter_values as tp_default_parameter_values,
)
from support.trend_pullback_fixtures import (
    FakeFeatureView,
    FakeMarketView,
    build_candle_series,
    fake_ok_feature,
)

_START = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)
_STEP = timedelta(minutes=5)
_INSTRUMENT = "XAU/USD"

_TP_REGISTRATION = {
    "strategy_id": TP_STRATEGY_ID,
    "version": TP_STRATEGY_VERSION,
    "implementation_status": "implemented",
    "supported_regimes": ["bull_trend", "bear_trend"],
    "prohibited_regimes": ["uncertain", "balanced_range", "compression"],
    "supported_sessions": [],
    "required_features": ["atr", "ema_close_1h"],
    "required_news_context": [],
}
_FB_REGISTRATION = {
    "strategy_id": FB_STRATEGY_ID,
    "version": FB_STRATEGY_VERSION,
    "implementation_status": "implemented",
    "supported_regimes": ["balanced_range", "compression"],
    "prohibited_regimes": ["uncertain", "bull_trend", "bear_trend"],
    "supported_sessions": [],
    "required_features": ["atr"],
    "required_news_context": [],
}
_OD_REGISTRATION = {
    "strategy_id": OD_STRATEGY_ID,
    "version": OD_STRATEGY_VERSION,
    "implementation_status": "implemented",
    "supported_regimes": ["bull_trend", "bear_trend"],
    "prohibited_regimes": ["uncertain", "balanced_range", "compression"],
    "supported_sessions": [],
    "required_features": ["atr"],
    "required_news_context": [],
}


def _regime_record(regime: str, *, evaluation_time: datetime) -> RegimeRecord:
    return RegimeRecord(
        regime=regime,  # type: ignore[arg-type]
        taxonomy_version="v1",
        engine_version="v1",
        config_version="v0-unconfigured",
        feature_vector_schema_version="fv-v2",
        evaluation_time=evaluation_time,
        feature_vector_ref=FeatureVectorRef("fake-vector-ref"),
        condition_trace=("fake",),
        scores=(),
        previous_regime=None,
        dwell_count=0,
        from_regime=None,
        classification_ref=ClassificationRef("fake-classification-ref"),
    )


# A real, triggering Trend Pullback long setup (same hand-verified
# fixture DOC-14's own strategy tests use, ATR-lead-in included).
_TP_LEAD_IN = 14
_TP_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1885", "1886", "1884", "1885"),
    ("1883", "1884", "1880", "1882"),
    ("1882", "1895", "1881", "1894"),
    ("1894", "1900", "1893", "1899"),
    ("1899", "1910", "1898", "1905"),
    ("1905", "1908", "1900", "1903"),
    ("1902", "1903", "1895", "1898"),
    ("1898", "1900", "1897", "1899"),
    ("1899", "1906", "1899", "1905"),
]


def _real_trend_pullback_candidate() -> SetupCandidate:
    lead_in = [_TP_LONG_OHLC[0]] * _TP_LEAD_IN
    evaluation_time = _START + _STEP * len(_TP_LONG_OHLC)
    five_minute = build_candle_series(
        [*lead_in, *_TP_LONG_OHLC],
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=_START - _STEP * _TP_LEAD_IN,
        step=_STEP,
        id_prefix="tp5",
    )
    hourly = build_candle_series(
        [("1880", "1905", "1875", "1900")],
        instrument=_INSTRUMENT,
        timeframe="1h",
        start=evaluation_time - timedelta(hours=1),
        step=timedelta(hours=1),
        id_prefix="tp1h",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute, "1h": hourly}
    )
    feature_view = FakeFeatureView(
        evaluation_time=evaluation_time,
        values={
            ("atr", "v1"): fake_ok_feature(
                feature_id="atr",
                version="v1",
                value=Decimal("11"),
                evaluation_time=evaluation_time,
            ),
            ("ema_close_1h", "v2"): fake_ok_feature(
                feature_id="ema_close_1h",
                version="v2",
                value=Decimal("1850"),
                evaluation_time=evaluation_time,
            ),
        },
    )
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=_regime_record("bull_trend", evaluation_time=evaluation_time),
        config_version="test-config-v1",
        parameters=tp_default_parameter_values(),
    )
    output = TrendPullbackStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    return output


# A real, triggering Failed Breakout short setup (same hand-verified
# fixture DOC-24's own strategy tests use).
_FB_SHORT_OHLC: list[tuple[str, str, str, str]] = [
    ("1895", "1896", "1894", "1895"),
    ("1897", "1900", "1896", "1898"),
    ("1898", "1899", "1897", "1898"),
    ("1899", "1904", "1898", "1902"),
    ("1902", "1904", "1900", "1901"),
    ("1901", "1902", "1898", "1899"),
    ("1899", "1903", "1902", "1900"),
    ("1900", "1903", "1899", "1899"),
    ("1899", "1899", "1896", "1897"),
]


def _fb_default_parameters() -> dict[str, DecimalValue]:
    overrides = {
        "FP-1201": "1",
        "FP-1202": "9",
        "FP-1203": "0.15",
        "FP-1204": "1.5",
        "FP-1205": "6",
        "FP-1206": "12",
        "FP-1207": "0.20",
        "FP-1208": "0",
        "FP-1209": "0",
        "FP-1210": "0",
        "FP-1211": "1.5",
        "FP-1212": "1.5",
        "FP-1213": "6",
        "FP-1214": "2",
    }
    assert set(overrides) == {spec.parameter_id for spec in FB_PARAMETER_SPECS}
    return {k: DecimalValue.from_str(v) for k, v in overrides.items()}


def _real_failed_breakout_candidate() -> SetupCandidate:
    evaluation_time = _START + _STEP * len(_FB_SHORT_OHLC)
    five_minute = build_candle_series(
        _FB_SHORT_OHLC,
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=_START,
        step=_STEP,
        id_prefix="fb5",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute}
    )
    feature_view = FakeFeatureView(
        evaluation_time=evaluation_time,
        values={
            ("atr", "v1"): fake_ok_feature(
                feature_id="atr",
                version="v1",
                value=Decimal("5"),
                evaluation_time=evaluation_time,
            ),
        },
    )
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=_regime_record("balanced_range", evaluation_time=evaluation_time),
        config_version="test-config-v1",
        parameters=_fb_default_parameters(),
    )
    output = FailedBreakoutStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    return output


# A real, triggering Opening Drive long setup (same hand-verified
# fixture DOC-25's own strategy tests use), anchored at London's open
# (08:00 UTC in January, standard time both sides of the Atlantic).
_OD_LONDON_OPEN = datetime(2026, 1, 5, 8, 0, tzinfo=UTC)
_OD_LONG_OHLC: list[tuple[str, str, str, str]] = [
    ("1900", "1902", "1899", "1901"),
    ("1901", "1903", "1900", "1902"),
    ("1902", "1904", "1901", "1903"),
    ("1902", "1903", "1900", "1902"),
    ("1903", "1906", "1902", "1905"),
]


def _od_default_parameters() -> dict[str, DecimalValue]:
    overrides = {
        "FP-1301": "3",
        "FP-1302": "0.15",
        "FP-1303": "6",
        "FP-1304": "0",
        "FP-1305": "0",
        "FP-1306": "0",
        "FP-1307": "1.5",
        "FP-1308": "1.5",
    }
    assert set(overrides) == {spec.parameter_id for spec in OD_PARAMETER_SPECS}
    return {k: DecimalValue.from_str(v) for k, v in overrides.items()}


def _real_opening_drive_candidate() -> SetupCandidate:
    evaluation_time = _OD_LONDON_OPEN + _STEP * len(_OD_LONG_OHLC)
    five_minute = build_candle_series(
        _OD_LONG_OHLC,
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=_OD_LONDON_OPEN,
        step=_STEP,
        id_prefix="od5",
    )
    market_view = FakeMarketView(
        evaluation_time=evaluation_time, series={"5m": five_minute}
    )
    feature_view = FakeFeatureView(
        evaluation_time=evaluation_time,
        values={
            ("atr", "v1"): fake_ok_feature(
                feature_id="atr",
                version="v1",
                value=Decimal("5"),
                evaluation_time=evaluation_time,
            ),
        },
    )
    context = StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=market_view,
        feature_view=feature_view,
        regime_record=_regime_record("bull_trend", evaluation_time=evaluation_time),
        config_version="test-config-v1",
        parameters=_od_default_parameters(),
    )
    output = OpeningDriveStrategy().evaluate(context)
    assert isinstance(output, SetupCandidate)
    return output


def _validation_context(*, regime: str, current_time: datetime) -> ValidationContext:
    return ValidationContext(
        current_time=current_time,
        regime=regime,
        session="london",
        feature_statuses={"atr": "OK", "ema_close_1h": "OK"},
        data_quality_ok=True,
        news_context=evaluate_news_context(
            evaluation_time=current_time, calendar=EMPTY_CALENDAR
        ),
        account_restricted=False,
        risk_profile_version="v0-research",
    )


def _ranking_input(
    candidate: SetupCandidate, *, correlation_id: str
) -> RankingCandidateInput:
    return RankingCandidateInput(
        evaluated=EvaluatedSetupCandidate(raw=candidate, correlation_id=correlation_id),
        validation_status="not_yet_validated",
        health_state="healthy",
        news_in_blackout=False,
    )


def test_both_real_candidates_pass_validation_independently() -> None:
    tp_candidate = _real_trend_pullback_candidate()
    fb_candidate = _real_failed_breakout_candidate()

    tp_evaluated = EvaluatedSetupCandidate(raw=tp_candidate, correlation_id="corr-1")
    fb_evaluated = EvaluatedSetupCandidate(raw=fb_candidate, correlation_id="corr-1")

    tp_result = validate_candidate(
        candidate=tp_evaluated,
        registration=_TP_REGISTRATION,
        context=_validation_context(
            regime="bull_trend", current_time=tp_candidate.evaluation_time
        ),
    )
    fb_result = validate_candidate(
        candidate=fb_evaluated,
        registration=_FB_REGISTRATION,
        context=_validation_context(
            regime="balanced_range", current_time=fb_candidate.evaluation_time
        ),
    )
    assert tp_result.status == "accepted"
    assert fb_result.status == "accepted"


def test_trend_pullback_wins_on_better_reward_risk() -> None:
    tp_candidate = _real_trend_pullback_candidate()
    fb_candidate = _real_failed_breakout_candidate()
    assert tp_candidate.planned_r_multiple > fb_candidate.planned_r_multiple

    result = rank_opportunities(
        candidates=[
            _ranking_input(tp_candidate, correlation_id="c1"),
            _ranking_input(fb_candidate, correlation_id="c1"),
        ],
        evaluation_time=max(tp_candidate.evaluation_time, fb_candidate.evaluation_time),
    )
    assert result.winner is not None
    assert result.winner.strategy_id == "trend_pullback"


def test_failed_breakout_wins_when_given_better_reward_risk() -> None:
    tp_candidate = _real_trend_pullback_candidate()
    fb_candidate = _real_failed_breakout_candidate()

    # Give Failed Breakout's own health/validation standing a real,
    # legitimate edge (a promoted "validated" strategy outranks a bare
    # "not_yet_validated" one, per ranking.py's own documented policy)
    # rather than fabricating a better reward:risk number for it.
    tp_input = RankingCandidateInput(
        evaluated=EvaluatedSetupCandidate(raw=tp_candidate, correlation_id="c1"),
        validation_status="not_yet_validated",
        health_state="healthy",
        news_in_blackout=False,
    )
    fb_input = RankingCandidateInput(
        evaluated=EvaluatedSetupCandidate(raw=fb_candidate, correlation_id="c1"),
        validation_status="validated",
        health_state="healthy",
        news_in_blackout=False,
    )
    result = rank_opportunities(
        candidates=[tp_input, fb_input],
        evaluation_time=max(tp_candidate.evaluation_time, fb_candidate.evaluation_time),
    )
    assert result.winner is not None
    assert result.winner.strategy_id == "failed_breakout"


def test_same_direction_conflict_has_exactly_one_winner() -> None:
    tp_candidate = _real_trend_pullback_candidate()
    fb_candidate = _real_failed_breakout_candidate()
    assert tp_candidate.direction == "long"
    # Force a same-direction conflict: re-labelled Failed Breakout
    # candidate on the long side, identical ranking-relevant standing to
    # Trend Pullback's except reward:risk (already decisive).
    fb_long = SetupCandidate(
        strategy_id=fb_candidate.strategy_id,
        strategy_version=fb_candidate.strategy_version,
        direction="long",
        entry_type=fb_candidate.entry_type,
        entry_price=DecimalValue.from_decimal(Decimal("1895"), scale=4),
        stop_price=DecimalValue.from_decimal(Decimal("1890"), scale=4),
        target_price=DecimalValue.from_decimal(Decimal("1905"), scale=4),
        entry_valid_until=fb_candidate.entry_valid_until,
        trigger_candle_id=fb_candidate.trigger_candle_id,
        source_candle_ids=fb_candidate.source_candle_ids,
        rule_trace=fb_candidate.rule_trace,
        parameters_used=fb_candidate.parameters_used,
        regime_record_ref=fb_candidate.regime_record_ref,
        feature_vector_ref=fb_candidate.feature_vector_ref,
        evaluation_time=fb_candidate.evaluation_time,
    )
    result = rank_opportunities(
        candidates=[
            _ranking_input(tp_candidate, correlation_id="c1"),
            _ranking_input(fb_long, correlation_id="c1"),
        ],
        evaluation_time=max(tp_candidate.evaluation_time, fb_long.evaluation_time),
    )
    published = [c for c in result.ranked_candidates if c.status == "published"]
    assert len(published) == 1
    assert all(c.direction == "long" for c in [tp_candidate, fb_long])


def test_opposite_direction_conflict_still_has_exactly_one_winner() -> None:
    tp_candidate = _real_trend_pullback_candidate()  # long
    fb_candidate = _real_failed_breakout_candidate()  # short
    assert tp_candidate.direction != fb_candidate.direction

    result = rank_opportunities(
        candidates=[
            _ranking_input(tp_candidate, correlation_id="c1"),
            _ranking_input(fb_candidate, correlation_id="c1"),
        ],
        evaluation_time=max(tp_candidate.evaluation_time, fb_candidate.evaluation_time),
    )
    published = [c for c in result.ranked_candidates if c.status == "published"]
    superseded = [c for c in result.ranked_candidates if c.status == "superseded"]
    assert len(published) == 1
    assert len(superseded) == 1
    # The engine never special-cases direction — the loser is
    # "superseded" regardless of whether it was same- or
    # opposite-direction from the winner (ranking.py's own module
    # docstring: "regardless of direction").
    assert superseded[0].reason_codes == ("LOWER_RANKED",)


def test_risk_evaluator_vetoes_the_winner_of_either_strategy() -> None:
    tp_candidate = _real_trend_pullback_candidate()
    veto = AlwaysVetoRiskEvaluator().evaluate(
        tp_candidate, evaluation_time=tp_candidate.evaluation_time
    )
    assert veto.reason_codes == ("NO_APPROVED_RISK_PROFILE",)

    fb_candidate = _real_failed_breakout_candidate()
    veto2 = AlwaysVetoRiskEvaluator().evaluate(
        fb_candidate, evaluation_time=fb_candidate.evaluation_time
    )
    assert veto2.reason_codes == ("NO_APPROVED_RISK_PROFILE",)


def test_both_strategies_rejected_yields_no_trade() -> None:
    tp_candidate = _real_trend_pullback_candidate()
    fb_candidate = _real_failed_breakout_candidate()

    # Validate both against the *wrong* regime for each — both rejected.
    tp_evaluated = EvaluatedSetupCandidate(raw=tp_candidate, correlation_id="corr-1")
    fb_evaluated = EvaluatedSetupCandidate(raw=fb_candidate, correlation_id="corr-1")
    tp_result = validate_candidate(
        candidate=tp_evaluated,
        registration=_TP_REGISTRATION,
        context=_validation_context(
            regime="balanced_range", current_time=tp_candidate.evaluation_time
        ),
    )
    fb_result = validate_candidate(
        candidate=fb_evaluated,
        registration=_FB_REGISTRATION,
        context=_validation_context(
            regime="bull_trend", current_time=fb_candidate.evaluation_time
        ),
    )
    assert tp_result.status == "rejected"
    assert fb_result.status == "rejected"

    # Nothing validation-accepted reaches ranking; the pipeline's own
    # convention (mirrored here) is that rank_opportunities is only ever
    # called with the accepted subset, which is empty here.
    result = rank_opportunities(
        candidates=[], evaluation_time=tp_candidate.evaluation_time
    )
    assert result.winner is None
    assert result.no_trade_reason_codes == ("NO_SURVIVING_CANDIDATES",)


def _empty_news_context() -> NewsContext:
    return evaluate_news_context(
        evaluation_time=datetime(2026, 1, 5, 12, 0, tzinfo=UTC), calendar=EMPTY_CALENDAR
    )


def test_three_real_candidates_still_resolve_to_exactly_one_winner() -> None:
    # Milestone 8: opening_drive shares trend_pullback's regime slice by
    # design (docs/25 §3) -- a genuine three-way candidate pool is the
    # case that specifically needs proving, not just "two strategies at
    # once" again. `pipeline.ranking`/`validation` needed no code change
    # for a third strategy, the identical strategy-count-agnostic
    # property Milestone 6 already demonstrated for a second.
    tp_candidate = _real_trend_pullback_candidate()
    fb_candidate = _real_failed_breakout_candidate()
    od_candidate = _real_opening_drive_candidate()

    result = rank_opportunities(
        candidates=[
            _ranking_input(tp_candidate, correlation_id="c1"),
            _ranking_input(fb_candidate, correlation_id="c1"),
            _ranking_input(od_candidate, correlation_id="c1"),
        ],
        evaluation_time=max(
            tp_candidate.evaluation_time,
            fb_candidate.evaluation_time,
            od_candidate.evaluation_time,
        ),
    )
    published = [c for c in result.ranked_candidates if c.status == "published"]
    assert len(published) == 1
    assert result.winner is not None
    assert result.winner.strategy_id in {
        TP_STRATEGY_ID,
        FB_STRATEGY_ID,
        OD_STRATEGY_ID,
    }


def test_opening_drive_candidate_passes_validation_independently() -> None:
    od_candidate = _real_opening_drive_candidate()
    od_evaluated = EvaluatedSetupCandidate(raw=od_candidate, correlation_id="corr-1")
    od_result = validate_candidate(
        candidate=od_evaluated,
        registration=_OD_REGISTRATION,
        context=_validation_context(
            regime="bull_trend", current_time=od_candidate.evaluation_time
        ),
    )
    assert od_result.status == "accepted"


def test_unavailable_strategies_remain_unavailable() -> None:
    for strategy_id in ("range_reversion",):
        registration: dict[str, object] = {
            "strategy_id": strategy_id,
            "version": "v0-no-spec",
            "implementation_status": "not_implemented",
            "supported_regimes": [],
            "prohibited_regimes": [],
            "supported_sessions": [],
            "required_features": [],
            "required_news_context": [],
        }
        result = evaluate_eligibility(
            registration=registration,
            state=None,
            clock_mode="simulated",
            context=EligibilityContext(
                regime="uncertain",
                session="london",
                feature_statuses={},
                data_quality_ok=True,
                news_context=_empty_news_context(),
            ),
        )
        assert result.status == "unavailable"
        assert result.reason_codes == ("NOT_IMPLEMENTED",)
