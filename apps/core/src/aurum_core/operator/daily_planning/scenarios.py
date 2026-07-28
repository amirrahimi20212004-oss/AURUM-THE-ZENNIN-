"""Scenario Planning (`docs/71` §9, ADR-0055). Five fixed scenario
types, always produced (never discovered/selected) -- `Likelihood` is a
small, fixed, closed vocabulary (`primary`/`plausible`/`unlikely`),
derived from already-governed facts via fixed rules, never a computed
probability -- this platform performs no probabilistic forecasting
anywhere (Core Principle, extending `operator_intelligence`'s own
"never forms a market opinion" discipline one layer down).
"""

from collections import Counter
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal, get_args

from aurum_core.operator.daily_planning.facts import DailyPlanningFacts

ScenarioType = Literal[
    "base_case",
    "bullish_extension",
    "bearish_reversal",
    "high_volatility",
    "low_liquidity",
]
ALL_SCENARIO_TYPES: frozenset[str] = frozenset(get_args(ScenarioType))

ScenarioLikelihood = Literal["primary", "plausible", "unlikely"]
ALL_SCENARIO_LIKELIHOODS: frozenset[str] = frozenset(get_args(ScenarioLikelihood))

_HIGH_VOLATILITY_REGIMES = frozenset({"volatile", "breakout", "news_driven"})
_TRENDING_REGIMES = frozenset({"trend", "trending", "breakout"})
_REVERSAL_REGIMES = frozenset({"reversal", "ranging", "uncertain"})


@dataclass(frozen=True, slots=True, kw_only=True)
class ScenarioAssessment:
    scenario_type: ScenarioType
    description: str
    supporting_evidence: str
    likelihood: ScenarioLikelihood
    invalidation_criteria: str
    expected_operator_response: str


def _dominant_regime(facts: DailyPlanningFacts) -> str | None:
    operator_facts = facts.operator_snapshot.facts
    regimes = [
        o.regime_context
        for o in operator_facts.opportunities.values()
        if o.regime_context is not None
    ]
    if not regimes:
        return None
    return Counter(regimes).most_common(1)[0][0]


def _has_near_term_high_importance_macro_event(facts: DailyPlanningFacts) -> bool:
    for event in facts.evidence.macro_events:
        if event.importance == "high" and abs(event.scheduled_at - facts.as_of) <= (
            timedelta(hours=24)
        ):
            return True
    return False


def _build_base_case(
    facts: DailyPlanningFacts, *, regime: str | None
) -> ScenarioAssessment:
    return ScenarioAssessment(
        scenario_type="base_case",
        description=(
            "Markets continue along the platform's own most recently "
            f"governed regime ({regime or 'no dominant regime recorded'}), "
            "with no unresolved critical risk violations or macro shocks."
        ),
        supporting_evidence=(
            f"Dominant regime context across currently-allocated opportunities: "
            f"{regime or 'none recorded'}."
        ),
        likelihood="primary",
        invalidation_criteria=(
            "A critical risk violation is recorded, a high-importance macro "
            "event fires unexpectedly, or the dominant regime context shifts."
        ),
        expected_operator_response=(
            "Proceed with the published watchlist and priority ordering as-is."
        ),
    )


def _build_bullish_extension(
    facts: DailyPlanningFacts, *, regime: str | None
) -> ScenarioAssessment:
    likelihood: ScenarioLikelihood = (
        "plausible" if regime in _TRENDING_REGIMES else "unlikely"
    )
    return ScenarioAssessment(
        scenario_type="bullish_extension",
        description=(
            "The currently governed trend regime extends further than the "
            "base case, favouring already-prioritised long-direction "
            "opportunities."
        ),
        supporting_evidence=f"Dominant regime context: {regime or 'none recorded'}.",
        likelihood=likelihood,
        invalidation_criteria=(
            "The dominant regime context reverts to ranging/reversal, or "
            "the highest-priority opportunity's own edge health degrades."
        ),
        expected_operator_response=(
            "Monitor the highest-priority long-direction watchlist entries "
            "for their own documented trigger zones."
        ),
    )


def _build_bearish_reversal(
    facts: DailyPlanningFacts, *, regime: str | None
) -> ScenarioAssessment:
    likelihood: ScenarioLikelihood = (
        "plausible" if regime in _REVERSAL_REGIMES else "unlikely"
    )
    return ScenarioAssessment(
        scenario_type="bearish_reversal",
        description=(
            "The currently governed regime reverses, invalidating "
            "trend-following watchlist entries and favouring caution."
        ),
        supporting_evidence=f"Dominant regime context: {regime or 'none recorded'}.",
        likelihood=likelihood,
        invalidation_criteria=(
            "The dominant regime context returns to a trending state, or "
            "no reversal-consistent evidence accumulates."
        ),
        expected_operator_response=(
            "Re-verify each critical/high-priority watchlist entry's own "
            "invalidation conditions before acting on it."
        ),
    )


def _build_high_volatility(
    facts: DailyPlanningFacts, *, regime: str | None
) -> ScenarioAssessment:
    near_term_event = _has_near_term_high_importance_macro_event(facts)
    likelihood: ScenarioLikelihood
    if near_term_event or regime in _HIGH_VOLATILITY_REGIMES:
        likelihood = "plausible"
    else:
        likelihood = "unlikely"
    return ScenarioAssessment(
        scenario_type="high_volatility",
        description=(
            "A high-importance macro event or volatile regime context "
            "produces wider-than-usual price movement across the "
            "watchlist's own assets."
        ),
        supporting_evidence=(
            f"Near-term (within 24h) high-importance macro event recorded: "
            f"{near_term_event}. Dominant regime context: {regime or 'none recorded'}."
        ),
        likelihood=likelihood,
        invalidation_criteria=(
            "No high-importance macro event fires within the plan's own "
            "trading day and the regime context remains non-volatile."
        ),
        expected_operator_response=(
            "Treat every documented trigger zone as provisional; widen "
            "invalidation tolerance per the macro agenda's own volatility "
            "windows."
        ),
    )


def _build_low_liquidity(facts: DailyPlanningFacts) -> ScenarioAssessment:
    holiday_event = any(
        event.event_type == "market_holiday" for event in facts.evidence.macro_events
    )
    likelihood: ScenarioLikelihood = "plausible" if holiday_event else "unlikely"
    return ScenarioAssessment(
        scenario_type="low_liquidity",
        description=(
            "Reduced market depth (a market holiday, thin session, or "
            "off-peak trading window) widens effective spreads and "
            "increases slippage risk."
        ),
        supporting_evidence=(
            f"Market holiday recorded in today's macro agenda: {holiday_event}. "
            "This platform has no real-time liquidity/order-book feed -- "
            "genuine liquidity conditions are never fabricated here."
        ),
        likelihood=likelihood,
        invalidation_criteria=(
            "No market holiday or thin-session macro event is recorded for "
            "the plan's own trading day."
        ),
        expected_operator_response=(
            "Treat every watchlist entry's own recommended weight as an "
            "upper bound only; confirm real spread/depth before acting."
        ),
    )


def build_scenario_assessments(
    facts: DailyPlanningFacts,
) -> tuple[ScenarioAssessment, ...]:
    """`docs/71` §9. Always produces exactly five assessments, one per
    `ScenarioType`, in the instruction's own listed order."""
    regime = _dominant_regime(facts)
    return (
        _build_base_case(facts, regime=regime),
        _build_bullish_extension(facts, regime=regime),
        _build_bearish_reversal(facts, regime=regime),
        _build_high_volatility(facts, regime=regime),
        _build_low_liquidity(facts),
    )
