"""Leg-suppression boundary: where C-08 is enforced (B3, C3).

§20's 583-candidate population was measured by calling
`TrendPullbackStrategy.evaluate()` directly, bypassing
`pipeline.validation`. That population is an *upper bound* on the live
one only if two things hold:

    B3  the strategy emits duplicate-leg candidates without suppressing
        them, and suppression happens strictly downstream
    C3  `leg_key` identifies the *leg*, not the candidate, and is built
        from the leg's own endpoints

If either failed, §20's superset argument — and with it OD-6's
classification as a filter rather than a transform — would collapse.

`test_strategies_trend_pullback_divergences.py` already establishes the
minimal accept/reject flip. This file adds what that one does not: that
*distinct* candidates sharing a leg collapse to one key, that the
candidate is fully formed before any filtering can see it, and that the
key's components really are the leg endpoints rather than positionally
coincidental ids.

Pure — no database, no corpus. Production `pipeline.candidates` and
`pipeline.validation` throughout; scenarios from
`support.trend_pullback_synthetic`.
"""

from decimal import Decimal

from aurum_core.intelligence.news import EMPTY_CALENDAR, evaluate_news_context
from aurum_core.pipeline.candidates import (
    EvaluatedSetupCandidate,
    evaluate_candidate_reference,
)
from aurum_core.pipeline.validation import ValidationContext, validate_candidate
from aurum_core.strategies.framework import SetupCandidate
from support import trend_pullback_synthetic as syn

_REGISTRATION = {
    "required_features": [],
    "supported_regimes": ["bull_trend", "bear_trend"],
    "prohibited_regimes": [],
    "supported_sessions": [],
    "required_news_context": [],
}


def _evaluated(candidate: SetupCandidate) -> EvaluatedSetupCandidate:
    return evaluate_candidate_reference(
        candidate=candidate, correlation_id="leg-boundary-test"
    )


def _validate(
    evaluated: EvaluatedSetupCandidate,
    *,
    known_leg_keys: frozenset[tuple[str, str, str]] = frozenset(),
) -> tuple[str, ...]:
    """Real `pipeline.validation`, with every unrelated gate satisfied so
    only leg suppression can produce a rejection."""
    return validate_candidate(
        candidate=evaluated,
        registration=_REGISTRATION,
        context=ValidationContext(
            current_time=evaluated.raw.evaluation_time,
            regime="bull_trend",
            session="london",
            feature_statuses={},
            data_quality_ok=True,
            news_context=evaluate_news_context(
                evaluation_time=evaluated.raw.evaluation_time,
                calendar=EMPTY_CALENDAR,
            ),
            account_restricted=False,
            risk_profile_version="test-v1",
            known_leg_keys=known_leg_keys,
        ),
    ).reason_codes


def _alternate_same_leg() -> SetupCandidate:
    """A materially different candidate on the *same* leg: raising the
    deepest-pullback candle's high moves `reference_level` and therefore
    entry (1903 -> 1904), while leaving the leg endpoints untouched."""
    ohlc = list(syn.LONG_OHLC)
    open_, _high, low, close = ohlc[6]
    ohlc[6] = (open_, "1904", low, close)
    return syn.emit_candidate(ohlc=ohlc)


# --------------------------------------------------------------------------
# B3 — the strategy emits duplicate-leg candidates; suppression is downstream
# --------------------------------------------------------------------------


def test_b3_strategy_emits_distinct_candidates_sharing_one_leg() -> None:
    """The strongest form of "no suppression at the strategy layer".

    Two candidates that differ in entry price nonetheless carry identical
    leg references. The strategy emitted both; nothing in
    `strategy.evaluate()` consulted the fact that the leg had already
    produced one.
    """
    first = syn.emit_candidate()
    second = _alternate_same_leg()

    assert first.entry_price != second.entry_price, (
        "the two scenarios no longer differ; this test can no longer "
        "distinguish leg-scoped from candidate-scoped suppression."
    )
    assert first.entry_price.to_decimal() == Decimal("1903.0000")
    assert second.entry_price.to_decimal() == Decimal("1904.0000")
    assert first.source_candle_ids[:2] == second.source_candle_ids[:2], (
        "distinct candidates no longer share leg references; the premise "
        "of duplicate-leg suppression has changed."
    )


def test_b3_candidate_is_fully_formed_before_any_filtering() -> None:
    """Monotonicity of the boundary: suppression cannot remove what does
    not yet exist, so the candidate must be complete *before* validation.

    This is why §20's measured population is an upper bound — it counts
    emissions, and every suppression can only subtract from that count.
    """
    candidate = syn.emit_candidate()
    evaluated = _evaluated(candidate)

    # Complete and self-consistent prior to validation.
    assert evaluated.raw is candidate
    assert candidate.entry_price.to_decimal() > 0
    assert candidate.stop_price.to_decimal() > 0
    assert candidate.planned_r_multiple > 0

    # The identical object is what validation later rejects.
    assert "DUPLICATE_LEG" in _validate(
        evaluated, known_leg_keys=frozenset({evaluated.leg_key})  # type: ignore[arg-type]
    )
    assert evaluated.raw is candidate, (
        "validation mutated the candidate; suppression must be a "
        "classification, never a transformation."
    )


def test_b3_suppression_is_leg_scoped_not_candidate_scoped() -> None:
    """A second, *different* candidate on an already-seen leg is still
    suppressed. If suppression keyed on the candidate instead, the
    1904-entry candidate would pass and OD-6 could *add* candidates
    relative to §20's population."""
    first = _evaluated(syn.emit_candidate())
    second = _evaluated(_alternate_same_leg())
    assert first.leg_key == second.leg_key

    assert "DUPLICATE_LEG" not in _validate(second)
    assert "DUPLICATE_LEG" in _validate(
        second, known_leg_keys=frozenset({first.leg_key})  # type: ignore[arg-type]
    ), (
        "a different candidate on an already-seen leg was not suppressed. "
        "Suppression has become candidate-scoped, so OD-6 could increase "
        "the population and §20's subset argument fails."
    )


def test_b3_an_unrelated_leg_key_does_not_suppress() -> None:
    """Anti-vacuity: suppression must be selective, not blanket."""
    evaluated = _evaluated(syn.emit_candidate())
    unrelated = ("trend_pullback", "some-other-leg-start", "some-other-leg-end")
    assert "DUPLICATE_LEG" not in _validate(
        evaluated, known_leg_keys=frozenset({unrelated})
    )


# --------------------------------------------------------------------------
# C3 — leg_key construction and correspondence to leg endpoints
# --------------------------------------------------------------------------


def test_c3_leg_key_is_strategy_id_and_first_two_source_candles() -> None:
    """`pipeline/candidates.py`'s documented composition, pinned."""
    candidate = syn.emit_candidate()
    evaluated = _evaluated(candidate)
    assert evaluated.leg_key == (
        candidate.strategy_id,
        candidate.source_candle_ids[0],
        candidate.source_candle_ids[1],
    ), f"leg_key composition changed: {evaluated.leg_key!r}"


def test_c3_source_candles_correspond_to_the_leg_endpoints() -> None:
    """C3's substance: `source_candle_ids[0]`/`[1]` are the leg's own
    endpoints, not ids that happen to sit in those positions.

    Resolved against the actual candle series: index 0 must be the swing
    low that starts the impulse leg (low 1880), index 1 the swing high
    that ends it (high 1910), and index 2 the deepest pullback candle
    (low 1895) — matching `strategy.py`'s
    `(leg.start.candle_id, leg.end.candle_id, pullback.deepest_candle_id)`.
    """
    context = syn.synthetic_context()
    candidate = syn.emit_candidate()
    series = context.market_view.candles(
        instrument=syn.INSTRUMENT, timeframe="5m", start=syn.T0 - syn.STEP * 100
    )
    by_id = {c.candle_id: c for c in series}

    leg_start = by_id[candidate.source_candle_ids[0]]
    leg_end = by_id[candidate.source_candle_ids[1]]
    deepest = by_id[candidate.source_candle_ids[2]]

    assert Decimal(leg_start.low.as_decimal_string()) == Decimal("1880"), (
        f"source_candle_ids[0] is not the leg-start swing low "
        f"(got low={leg_start.low.as_decimal_string()}). leg_key would then "
        f"key on something other than the leg's start."
    )
    assert Decimal(leg_end.high.as_decimal_string()) == Decimal("1910"), (
        f"source_candle_ids[1] is not the leg-end impulse high "
        f"(got high={leg_end.high.as_decimal_string()})."
    )
    assert Decimal(deepest.low.as_decimal_string()) == Decimal("1895"), (
        f"source_candle_ids[2] is not the deepest pullback candle "
        f"(got low={deepest.low.as_decimal_string()})."
    )
    assert leg_start.close_time < leg_end.close_time < deepest.close_time, (
        "leg start / leg end / deepest pullback are no longer in "
        "chronological order; §5.2's leg definition has changed."
    )


def test_c3_leg_key_is_none_below_two_source_candles() -> None:
    """`candidates.py`: "`None` when a strategy supplies fewer than two
    source candles (nothing to key on)". A `None` key must not suppress —
    otherwise a short-source strategy would be silently blocked."""
    candidate = syn.emit_candidate()
    truncated = evaluate_candidate_reference(
        candidate=SetupCandidate(
            **{
                **{
                    field: getattr(candidate, field)
                    for field in (
                        "strategy_id",
                        "strategy_version",
                        "direction",
                        "entry_type",
                        "entry_price",
                        "stop_price",
                        "target_price",
                        "entry_valid_until",
                        "trigger_candle_id",
                        "rule_trace",
                        "parameters_used",
                        "regime_record_ref",
                        "feature_vector_ref",
                        "evaluation_time",
                    )
                },
                "source_candle_ids": (candidate.source_candle_ids[0],),
            }
        ),
        correlation_id="leg-boundary-test",
    )
    assert truncated.leg_key is None
    assert "DUPLICATE_LEG" not in _validate(
        truncated, known_leg_keys=frozenset({("trend_pullback", "a", "b")})
    )
