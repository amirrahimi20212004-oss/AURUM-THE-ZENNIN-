"""Strategy Eligibility Engine (Milestone 5). Deterministic: given a
strategy's Strategy Registry entry, its latest operational state, the
active clock mode, and the current market/regime/session/feature/news
context (all gathered by the caller — this engine fetches nothing
itself), decides whether the strategy may be evaluated *right now*.

Four outcomes, always with reason codes (never silent):
`eligible | unavailable | suspended | ineligible`.

The live/research split is structural, not a strategy-declared flag: a
strategy whose `activation_state` is anything other than
`"live_eligible"` is `ineligible` whenever `clock_mode == "real"` —
this is *why* Trend Pullback (`activation_state="research_only"`,
Milestone 5) can never become live-eligible no matter what a future
registry update sets its other fields to, short of an explicit,
reviewed `activation_state` change (P-06: state changes are audited
events, never silent).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from aurum_core.intelligence import NewsContext

EligibilityStatus = Literal["eligible", "unavailable", "suspended", "ineligible"]


@dataclass(frozen=True, slots=True, kw_only=True)
class EligibilityContext:
    """Everything the engine needs, already gathered by the caller."""

    regime: str | None
    session: str
    feature_statuses: Mapping[str, str]
    data_quality_ok: bool
    news_context: NewsContext


@dataclass(frozen=True, slots=True, kw_only=True)
class EligibilityResult:
    strategy_id: str
    strategy_version: str
    status: EligibilityStatus
    reason_codes: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")


def _result(
    strategy_id: str,
    strategy_version: str,
    status: EligibilityStatus,
    reasons: tuple[str, ...],
) -> EligibilityResult:
    return EligibilityResult(
        strategy_id=strategy_id,
        strategy_version=strategy_version,
        status=status,
        reason_codes=reasons,
    )


def evaluate_eligibility(
    *,
    registration: Mapping[str, Any],
    state: Mapping[str, Any] | None,
    clock_mode: str,
    context: EligibilityContext,
) -> EligibilityResult:
    strategy_id = registration["strategy_id"]
    strategy_version = registration["version"]

    if registration["implementation_status"] != "implemented":
        return _result(
            strategy_id, strategy_version, "unavailable", ("NOT_IMPLEMENTED",)
        )

    if state is None:
        return _result(
            strategy_id,
            strategy_version,
            "unavailable",
            ("NO_OPERATIONAL_STATE_RECORDED",),
        )

    if state["health_state"] == "suspended":
        return _result(
            strategy_id, strategy_version, "suspended", ("HEALTH_SUSPENDED",)
        )

    if state["activation_state"] == "unavailable":
        return _result(
            strategy_id, strategy_version, "unavailable", ("ACTIVATION_UNAVAILABLE",)
        )

    if clock_mode == "real" and state["activation_state"] != "live_eligible":
        return _result(
            strategy_id, strategy_version, "ineligible", ("NOT_LIVE_ELIGIBLE",)
        )

    reasons: list[str] = []

    if context.regime is None:
        reasons.append("REGIME_UNAVAILABLE")
    else:
        if (
            registration["supported_regimes"]
            and context.regime not in registration["supported_regimes"]
        ):
            reasons.append("REGIME_NOT_SUPPORTED")
        if context.regime in registration["prohibited_regimes"]:
            reasons.append("REGIME_PROHIBITED")

    if (
        registration["supported_sessions"]
        and context.session not in registration["supported_sessions"]
    ):
        reasons.append("SESSION_NOT_SUPPORTED")

    missing_features = [
        feature_id
        for feature_id in registration["required_features"]
        if context.feature_statuses.get(feature_id) != "OK"
    ]
    if missing_features:
        reasons.append("REQUIRED_FEATURES_UNAVAILABLE")

    if not context.data_quality_ok:
        reasons.append("DATA_QUALITY_INSUFFICIENT")

    if registration["required_news_context"]:
        # docs/12 §7.2 fail-closed: a known blackout and an unavailable
        # calendar are different facts and get distinct reason codes, but
        # both block a strategy that declared it depends on news context.
        if context.news_context.in_blackout:
            reasons.append("NEWS_BLACKOUT_ACTIVE")
        elif context.news_context.calendar_status == "unavailable":
            reasons.append("NEWS_CALENDAR_UNAVAILABLE")

    if state["health_state"] == "degraded":
        reasons.append("HEALTH_DEGRADED")

    if state["validation_status"] in ("rejected", "rolled_back"):
        reasons.append("VALIDATION_REJECTED")

    if reasons:
        return _result(strategy_id, strategy_version, "ineligible", tuple(reasons))

    return _result(strategy_id, strategy_version, "eligible", ("ALL_CHECKS_PASSED",))
