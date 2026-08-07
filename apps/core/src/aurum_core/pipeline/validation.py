"""Candidate Validation (Milestone 5): the gate every `SetupCandidate`
must pass before it may be compared by `pipeline.ranking`. Deterministic,
pure — no I/O; the caller (pipeline coordinator) gathers all context and
supplies `ValidationContext.known_setup_ids`/`known_leg_keys` from its
own persisted history (`decisions.setup_candidates`).

Rejected candidates are never discarded here — this module only
classifies; persisting a rejection (so "nothing disappears") is the
coordinator's job, exactly as accepted candidates are persisted
regardless of what ranking/risk later decide (mirrors M4's
`SetupCandidateRow` docstring: "the candidate itself is a fact about
what the strategy proposed, not an outcome").

Checks performed, in the order the task lists them:
feature completeness, data quality, regime compatibility, session
compatibility, news restrictions, stale setup, duplicate setup,
execution viability, reward/risk geometry, account restrictions, risk
preconditions. Every failing check appends its own reason code; a
candidate can fail more than one check at once (all reasons are
reported, not just the first — traceability over economy).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

from aurum_core.common.time import require_utc
from aurum_core.intelligence import NewsContext
from aurum_core.pipeline.candidates import EvaluatedSetupCandidate

ValidationStatus = Literal["accepted", "rejected"]


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationContext:
    current_time: datetime
    regime: str | None
    session: str
    feature_statuses: Mapping[str, str]
    data_quality_ok: bool
    news_context: NewsContext
    account_restricted: bool
    risk_profile_version: str | None
    known_setup_ids: frozenset[str] = field(default_factory=frozenset)
    known_leg_keys: frozenset[tuple[str, str, str]] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        require_utc(self.current_time, field_name="current_time")


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationResult:
    strategy_id: str
    strategy_version: str
    setup_id: str
    status: ValidationStatus
    reason_codes: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.reason_codes) == 0:
            raise ValueError("reason_codes must contain at least one entry")


def validate_candidate(
    *,
    candidate: EvaluatedSetupCandidate,
    registration: Mapping[str, Any],
    context: ValidationContext,
) -> ValidationResult:
    raw = candidate.raw
    reasons: list[str] = []

    # feature completeness
    missing_features = [
        feature_id
        for feature_id in registration["required_features"]
        if context.feature_statuses.get(feature_id) != "OK"
    ]
    if missing_features:
        reasons.append("FEATURE_INCOMPLETE")

    # data quality
    if not context.data_quality_ok:
        reasons.append("DATA_QUALITY_INSUFFICIENT")

    # regime compatibility
    if context.regime is None:
        reasons.append("REGIME_UNAVAILABLE")
    else:
        if (
            registration["supported_regimes"]
            and context.regime not in registration["supported_regimes"]
        ):
            reasons.append("REGIME_INCOMPATIBLE")
        if context.regime in registration["prohibited_regimes"]:
            reasons.append("REGIME_PROHIBITED")

    # session compatibility
    if (
        registration["supported_sessions"]
        and context.session not in registration["supported_sessions"]
    ):
        reasons.append("SESSION_INCOMPATIBLE")

    # news restrictions
    if registration["required_news_context"]:
        # docs/12 §7.2 fail-closed: a known blackout and an unavailable
        # calendar are different facts and get distinct reason codes, but
        # both block a strategy that declared it depends on news context.
        if context.news_context.in_blackout:
            reasons.append("NEWS_BLACKOUT_ACTIVE")
        elif context.news_context.calendar_status == "unavailable":
            reasons.append("NEWS_CALENDAR_UNAVAILABLE")

    # stale setup — validated against the *current* pipeline clock, not
    # the candidate's own evaluation_time (a multi-strategy loop may
    # validate/rank slightly after a strategy produced its candidate)
    if raw.entry_valid_until < context.current_time:
        reasons.append("SETUP_STALE")

    # duplicate setup — exact re-proposal of the same economic bet, or a
    # second attempt at the same underlying leg (DOC-14 C-08/OD-6)
    if candidate.setup_id in context.known_setup_ids:
        reasons.append("DUPLICATE_SETUP")
    leg_key = candidate.leg_key
    if leg_key is not None and leg_key in context.known_leg_keys:
        reasons.append("DUPLICATE_LEG")

    # execution viability
    if context.session == "closed":
        reasons.append("MARKET_CLOSED")

    # reward/risk geometry — a defence-in-depth re-check of the
    # stop<entry<target (or mirrored) invariant `SetupCandidate`
    # already enforces at construction; never a fabricated new floor
    if raw.planned_r_multiple <= 0:
        reasons.append("DEGENERATE_GEOMETRY")

    # account restrictions
    if context.account_restricted:
        reasons.append("ACCOUNT_RESTRICTED")

    # risk preconditions — a risk profile identifier must be configured
    # (even the honest "no approved profile" sentinel counts, docs/03
    # §3 P-10); the risk *decision itself* is a later, separate stage
    if context.risk_profile_version is None or not context.risk_profile_version.strip():
        reasons.append("NO_RISK_PROFILE_CONFIGURED")

    status: ValidationStatus = "rejected" if reasons else "accepted"
    return ValidationResult(
        strategy_id=candidate.strategy_id,
        strategy_version=candidate.strategy_version,
        setup_id=candidate.setup_id,
        status=status,
        reason_codes=tuple(reasons) if reasons else ("ALL_CHECKS_PASSED",),
    )
