"""Characterisation of two DOC-14 spec/implementation divergences
(claims C1 and C2).

**These are characterisation tests, not correctness tests.** They record
what the code *does today*, so that a future change to either behaviour
fails loudly rather than silently invalidating the §20 sign-off evidence
that was measured under it. Nothing here asserts that the current
behaviour is right; §7's wording and the implementation genuinely
disagree, and resolving that disagreement is OD-4's and OD-6's business.

Divergence 1 — C-07 (claim C1)
------------------------------
`docs/14` §7 specifies:

    C-07 | Planned R:R >= `min_rr` computed per §9
          (else `NoTrade(reason=RR_TOO_LOW)`)

— i.e. a *per-candidate* gate. `docs/14` §9 then reduces it:

    C-07 check: `target_r >= min_rr` must hold **by construction**

and `strategies/trend_pullback/strategy.py` implements §9's reduction:
a comparison of two *parameters*, evaluated identically for every
candidate. The two are equivalent only while the target is fixed-R
(§9 T-01: `target = entry + target_r * (entry - stop)`), because that
makes `planned_r_multiple == target_r` exactly. Under OD-4's structural
or min() branches they diverge.

Divergence 2 — C-08 (claim C2)
------------------------------
`docs/14` §7 specifies:

    C-08 | No candidate already emitted for this leg (one attempt per leg)

as an entry condition, and §7's preamble makes a failing entry condition
return `NoTrade` with that rule's ID. The strategy does not implement it
— it is stateless by design (§6, P-01: "State is recomputed from
MarketView at every 5m close ... no hidden memory"), so it has no memory
in which to enforce a cross-cycle rule. Enforcement lives one layer up,
in `pipeline.validation`, keyed on `EvaluatedSetupCandidate.leg_key`.
`pipeline/coordinator.py` documents this as deliberate.

Pure — no database, no corpus. Reuses `support.trend_pullback_fixtures`
and the candle scenario already proven to emit a candidate in
`test_intelligence_regime_strategy_integration.py`.
"""

import inspect
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from aurum_contracts import (
    ClassificationRef,
    DecimalValue,
    FeatureVectorRef,
    RegimeRecord,
)

from aurum_core.intelligence.engine import (
    CURRENT_FEATURE_VERSIONS,
    FEATURE_VECTOR_SCHEMA_VERSION,
)
from aurum_core.intelligence.news import EMPTY_CALENDAR, evaluate_news_context
from aurum_core.intelligence.regime import (
    CURRENT_REGIME_CONFIG_VERSION,
    CURRENT_REGIME_ENGINE_VERSION,
    CURRENT_TAXONOMY_VERSION,
)
from aurum_core.pipeline.candidates import evaluate_candidate_reference
from aurum_core.pipeline.validation import ValidationContext, validate_candidate
from aurum_core.strategies.framework import NoTrade, SetupCandidate, StrategyContext
from aurum_core.strategies.trend_pullback import TrendPullbackStrategy
from aurum_core.strategies.trend_pullback.parameters import (
    PARAMETER_SPECS as TP_PARAMETER_SPECS,
)
from support.trend_pullback_fixtures import (
    FakeFeatureView,
    FakeMarketView,
    build_candle_series,
    fake_ok_feature,
)

_INSTRUMENT = "XAU/USD"
_STEP = timedelta(minutes=5)
_ATR_LEAD_IN = 14
_T0 = datetime(2026, 1, 5, 0, 0, tzinfo=UTC)

# The candle scenario already proven to emit a SetupCandidate in
# `test_intelligence_regime_strategy_integration.py` — reused verbatim so
# these tests characterise the same code path that file already exercises.
_LONG_OHLC: list[tuple[str, str, str, str]] = [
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

_TARGET_R_ID = "FP-1110"
_MIN_RR_ID = "FP-1111"


def _parameters(**overrides: str) -> dict[str, DecimalValue]:
    base = {
        "FP-1101": "1",
        "FP-1102": "9",
        "FP-1103": "0.5",
        "FP-1104": "0.3",
        "FP-1105": "0.7",
        "FP-1106": "0.9",
        "FP-1107": "0",
        "FP-1108": "0",
        "FP-1109": "0",
        _TARGET_R_ID: "2.0",
        _MIN_RR_ID: "1.5",
        "FP-1112": "6",
    }
    base.update(overrides)
    assert set(base) == {spec.parameter_id for spec in TP_PARAMETER_SPECS}
    return {k: DecimalValue.from_str(v) for k, v in base.items()}


def _regime_record(evaluation_time: datetime) -> RegimeRecord:
    """A hand-built `bull_trend` record. `test_intelligence_regime_
    strategy_integration.py` covers engine-produced records; this file
    is about the strategy's own gates, so the record is an input."""
    return RegimeRecord(
        regime="bull_trend",
        taxonomy_version=CURRENT_TAXONOMY_VERSION,
        engine_version=CURRENT_REGIME_ENGINE_VERSION,
        config_version=CURRENT_REGIME_CONFIG_VERSION,
        feature_vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION,
        evaluation_time=evaluation_time,
        feature_vector_ref=FeatureVectorRef("fv-ref-divergence-test"),
        condition_trace=("RP-08", "TREND_STRENGTH_ABOVE_THRESHOLD"),
        scores=(),
        previous_regime=None,
        dwell_count=1,
        from_regime=None,
        classification_ref=ClassificationRef("regime-ref-divergence-test"),
    )


def _context(
    *, evaluation_time: datetime, parameters: dict[str, DecimalValue]
) -> StrategyContext:
    lead_in = [_LONG_OHLC[0]] * _ATR_LEAD_IN
    five_minute = build_candle_series(
        [*lead_in, *_LONG_OHLC],
        instrument=_INSTRUMENT,
        timeframe="5m",
        start=_T0 - _STEP * _ATR_LEAD_IN,
        step=_STEP,
        id_prefix="c5",
    )
    hourly = build_candle_series(
        [("1880", "1905", "1875", "1900")],
        instrument=_INSTRUMENT,
        timeframe="1h",
        start=evaluation_time - timedelta(hours=1),
        step=timedelta(hours=1),
        id_prefix="c1h",
    )
    return StrategyContext(
        instrument=_INSTRUMENT,
        evaluation_time=evaluation_time,
        market_view=FakeMarketView(
            evaluation_time=evaluation_time,
            series={"5m": five_minute, "1h": hourly},
        ),
        feature_view=FakeFeatureView(
            evaluation_time=evaluation_time,
            values={
                ("atr", CURRENT_FEATURE_VERSIONS["atr"]): fake_ok_feature(
                    feature_id="atr",
                    version=CURRENT_FEATURE_VERSIONS["atr"],
                    value=Decimal("11"),
                    evaluation_time=evaluation_time,
                ),
                (
                    "ema_close_1h",
                    CURRENT_FEATURE_VERSIONS["ema_close_1h"],
                ): fake_ok_feature(
                    feature_id="ema_close_1h",
                    version=CURRENT_FEATURE_VERSIONS["ema_close_1h"],
                    value=Decimal("1850"),
                    evaluation_time=evaluation_time,
                ),
            },
        ),
        regime_record=_regime_record(evaluation_time),
        config_version="divergence-characterisation-v1",
        parameters=parameters,
    )


def _emit(**overrides: str) -> SetupCandidate | NoTrade:
    evaluation_time = _T0 + _STEP * len(_LONG_OHLC)
    return TrendPullbackStrategy().evaluate(
        _context(evaluation_time=evaluation_time, parameters=_parameters(**overrides))
    )


# --------------------------------------------------------------------------
# Divergence 1 — C-07 (claim C1)
# --------------------------------------------------------------------------


def test_baseline_scenario_emits_a_candidate() -> None:
    """Anchor. Every C-07/C-08 characterisation below depends on this
    scenario reaching candidate emission; if it stops emitting, the other
    tests would pass vacuously."""
    output = _emit()
    assert isinstance(output, SetupCandidate), (
        f"baseline scenario no longer emits a candidate (got {output!r}). "
        f"Every characterisation in this file becomes vacuous until fixed."
    )
    assert output.direction == "long"


def test_c07_rejects_on_the_parameter_comparison_alone() -> None:
    """C1: `target_r < min_rr` gates emission, independent of geometry.

    The candle series, prices and ATR are byte-identical to the emitting
    baseline; only `target_r` moves below `min_rr`. Emission flips to
    `NoTrade(C-07)`, which is only possible if the gate reads the two
    parameters.
    """
    output = _emit(**{_TARGET_R_ID: "1.0"})
    assert isinstance(output, NoTrade), (
        "target_r (1.0) < min_rr (1.5) did not block emission. C-07 no "
        "longer gates on the parameter comparison (docs/14 §9's 'by "
        "construction' reduction of §7's per-candidate wording)."
    )
    assert output.reason_codes[0] == "C-07"
    assert "BELOW_MINIMUM_REWARD_RISK" in output.reason_codes


def test_fixed_r_makes_the_two_c07_formulations_indistinguishable() -> None:
    """C1, stated honestly: under §9's fixed-R target, the per-candidate
    gate §7 specifies and the parameter gate the code implements produce
    **identical** results, so no behavioural test can separate them.

    `planned_r_multiple` (`strategies/framework/outputs.py`) is
    `abs(target - entry) / abs(entry - stop)`, and §9 T-01 sets
    `target = entry + target_r * (entry - stop)`. The `(entry - stop)`
    cancels, leaving `planned_r_multiple == target_r` exactly — which
    this test asserts directly.

    That identity *is* §9's "by construction" claim, and it is why
    mutation M1 (substituting the per-candidate computation into the
    gate) leaves every test in this file passing. The distinction is
    therefore pinned by source inspection below, not behaviourally.
    OD-4's structural or min() branches would break the identity and
    make the two formulations separable.
    """
    low = _emit(**{_TARGET_R_ID: "1.5"})
    high = _emit(**{_TARGET_R_ID: "3.0"})
    assert isinstance(low, SetupCandidate)
    assert isinstance(high, SetupCandidate)

    assert low.planned_r_multiple == Decimal("1.5")
    assert high.planned_r_multiple == Decimal("3.0")
    assert low.entry_price == high.entry_price, (
        "entry moved when only target_r changed — §9 E-01 must not "
        "reference the target."
    )
    assert low.stop_price == high.stop_price, (
        "stop moved when only target_r changed — §9 S-01 must not "
        "reference the target."
    )


def test_c07_gate_reads_the_target_r_parameter_by_source_inspection() -> None:
    """C1's remaining half, pinned the only way it can be.

    The behavioural tests above cannot distinguish §7's per-candidate
    wording from §9's parameter reduction, because fixed-R makes them
    numerically identical (see the test above). This assertion inspects
    the emission gate's source directly — the same technique Milestone 63
    used with `inspect.signature` to pin a structural property no
    behaviour could expose.

    It fails if the gate is rewritten to compute reward:risk per
    candidate, which is exactly the change OD-4's non-fixed-R branches
    would require and which would invalidate §20's measured population.
    """
    source = inspect.getsource(TrendPullbackStrategy.evaluate)
    assert "if target_r < min_rr:" in source, (
        "the C-07 emission gate no longer compares the `target_r` and "
        "`min_rr` parameters directly. If it now derives reward:risk from "
        "candidate prices, docs/14 §9's 'by construction' reduction no "
        "longer describes the implementation, §7's per-candidate wording "
        "has become load-bearing, and §20's population may have changed."
    )


def test_c07_never_fires_while_target_r_meets_min_rr() -> None:
    """C1: with the parameter condition satisfied, no geometry in this
    scenario produces a C-07 rejection — matching the §20 measurement,
    where C-07 appeared zero times across 8,673 evaluations."""
    for target_r in ("1.5", "2.0", "3.0"):
        output = _emit(**{_TARGET_R_ID: target_r})
        assert isinstance(output, SetupCandidate), (
            f"target_r={target_r} (>= min_rr 1.5) produced {output!r}; "
            f"C-07 is expected never to reject while the parameter "
            f"comparison holds."
        )


# --------------------------------------------------------------------------
# Divergence 2 — C-08 (claim C2)
# --------------------------------------------------------------------------


def test_rule_trace_contains_no_c08_evaluation() -> None:
    """C2: the strategy never evaluates C-08.

    §7 lists C-08 among the entry conditions, so a spec-faithful
    implementation would record it in `rule_trace` alongside C-01…C-07.
    It is absent.
    """
    output = _emit()
    assert isinstance(output, SetupCandidate)
    assert "C-08" not in output.rule_trace, (
        f"C-08 now appears in rule_trace {output.rule_trace!r}. The "
        f"strategy has begun evaluating it, which moves duplicate-leg "
        f"suppression from pipeline.validation into the strategy and "
        f"changes what §20's measured population means."
    )
    for evaluated in ("R-01", "C-02", "C-03", "C-04", "C-05", "C-06", "C-07"):
        assert evaluated in output.rule_trace


def test_strategy_re_emits_for_the_same_leg_without_suppression() -> None:
    """C2: repeated evaluation of the identical setup emits every time.

    The strategy is stateless (§6, P-01), so it holds no record of a
    prior emission. Two evaluations of the same context produce two
    candidates sharing leg references — exactly what C-08 forbids and
    what `pipeline.validation` exists to suppress.
    """
    first = _emit()
    second = _emit()
    assert isinstance(first, SetupCandidate)
    assert isinstance(second, SetupCandidate)
    assert first.source_candle_ids[:2] == second.source_candle_ids[:2], (
        "the two emissions no longer share leg references; this test can "
        "no longer demonstrate absent suppression."
    )
    assert first.entry_price == second.entry_price


def test_duplicate_leg_suppression_happens_at_the_pipeline_boundary() -> None:
    """C2: `pipeline.validation` enforces C-08 on `leg_key`.

    The same candidate is validated twice: once with an empty
    `known_leg_keys` (accepted) and once with its own leg key already
    present (rejected `DUPLICATE_LEG`). This locates enforcement
    downstream of emission — the candidate exists in both runs.
    """
    output = _emit()
    assert isinstance(output, SetupCandidate)
    evaluated = evaluate_candidate_reference(
        candidate=output, correlation_id="divergence-test"
    )
    leg_key = evaluated.leg_key
    assert leg_key is not None, "leg_key requires >= 2 source candle ids"
    assert leg_key == (
        output.strategy_id,
        output.source_candle_ids[0],
        output.source_candle_ids[1],
    ), f"leg_key composition changed: {leg_key!r}"

    registration = {
        "required_features": [],
        "supported_regimes": ["bull_trend", "bear_trend"],
        "prohibited_regimes": [],
        "supported_sessions": [],
        "required_news_context": [],
    }

    def _validate(known: frozenset[tuple[str, str, str]]) -> tuple[str, ...]:
        return validate_candidate(
            candidate=evaluated,
            registration=registration,
            context=ValidationContext(
                current_time=output.evaluation_time,
                regime="bull_trend",
                session="london",
                feature_statuses={},
                data_quality_ok=True,
                news_context=evaluate_news_context(
                    evaluation_time=output.evaluation_time,
                    calendar=EMPTY_CALENDAR,
                ),
                account_restricted=False,
                risk_profile_version="test-v1",
                known_leg_keys=known,
            ),
        ).reason_codes

    assert "DUPLICATE_LEG" not in _validate(frozenset())
    assert "DUPLICATE_LEG" in _validate(frozenset({leg_key})), (
        "pipeline.validation no longer suppresses a known leg key. C-08 "
        "would then be enforced nowhere, and §20's measured population "
        "would no longer be an upper bound on the live population."
    )
