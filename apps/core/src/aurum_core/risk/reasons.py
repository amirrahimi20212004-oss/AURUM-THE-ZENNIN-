"""Veto reason codes (`docs/09` §6) — the exhaustive, closed set.
`DeterministicRiskEvaluator` (`risk.evaluator`) never emits a code
outside this module; `AlwaysVetoRiskEvaluator` continues to use its own
`NO_APPROVED_RISK_PROFILE` (unrelated — that evaluator predates and is
unaffected by this document)."""

ACCOUNT_STATE_MISSING = "ACCOUNT_STATE_MISSING"
ACCOUNT_STATE_STALE = "ACCOUNT_STATE_STALE"
RISK_PROFILE_MISSING = "RISK_PROFILE_MISSING"
INVALID_ENTRY = "INVALID_ENTRY"
INVALID_STOP = "INVALID_STOP"
INVALID_TARGET = "INVALID_TARGET"
STOP_DISTANCE_TOO_SMALL = "STOP_DISTANCE_TOO_SMALL"
STOP_DISTANCE_TOO_LARGE = "STOP_DISTANCE_TOO_LARGE"
REWARD_RISK_TOO_LOW = "REWARD_RISK_TOO_LOW"
COST_DATA_MISSING = "COST_DATA_MISSING"
SPREAD_TOO_WIDE = "SPREAD_TOO_WIDE"
SIZE_BELOW_MINIMUM = "SIZE_BELOW_MINIMUM"
SIZE_ABOVE_MAXIMUM = "SIZE_ABOVE_MAXIMUM"
INSUFFICIENT_MARGIN = "INSUFFICIENT_MARGIN"
DAILY_LOSS_LIMIT = "DAILY_LOSS_LIMIT"
TOTAL_OPEN_RISK_LIMIT = "TOTAL_OPEN_RISK_LIMIT"
STRATEGY_RISK_LIMIT = "STRATEGY_RISK_LIMIT"
DIRECTIONAL_RISK_LIMIT = "DIRECTIONAL_RISK_LIMIT"
POSITION_LIMIT = "POSITION_LIMIT"
DUPLICATE_EXPOSURE = "DUPLICATE_EXPOSURE"
MARKET_CLOSED = "MARKET_CLOSED"
DATA_STALE = "DATA_STALE"
EMERGENCY_HALT = "EMERGENCY_HALT"
VENUE_CONSTRAINT_VIOLATION = "VENUE_CONSTRAINT_VIOLATION"
"""Milestone 67 (`docs/09` §11) — the one new code this milestone adds,
on top of `docs/09` §6's original, Milestone-10-scoped 22-code list
(AC-09-4 remains true of that list *as originally written*; this is a
disclosed, documented extension for a genuinely new concept that
milestone's own brief never covered, not a silent edit to it — see
`docs/09` §11 for the full rationale). Emitted only when every RSK-01..12
check has already passed (the candidate is otherwise risk-approved) and
at least one `risk.venue.VenueConstraintCheck` supplied via a
`VenueProfile` found a violation — `RiskVeto.venue_constraint_violation_
detail` (mirroring `daily_loss_limit_detail`'s own precedent exactly)
carries which check(s) fired. Never emitted when `venue_profile` is not
supplied at all (`risk.evaluator.DeterministicRiskEvaluator`'s default,
zero-behavior-change state)."""

ALL_VETO_REASON_CODES: frozenset[str] = frozenset(
    {
        ACCOUNT_STATE_MISSING,
        ACCOUNT_STATE_STALE,
        RISK_PROFILE_MISSING,
        INVALID_ENTRY,
        INVALID_STOP,
        INVALID_TARGET,
        STOP_DISTANCE_TOO_SMALL,
        STOP_DISTANCE_TOO_LARGE,
        REWARD_RISK_TOO_LOW,
        COST_DATA_MISSING,
        SPREAD_TOO_WIDE,
        SIZE_BELOW_MINIMUM,
        SIZE_ABOVE_MAXIMUM,
        INSUFFICIENT_MARGIN,
        DAILY_LOSS_LIMIT,
        TOTAL_OPEN_RISK_LIMIT,
        STRATEGY_RISK_LIMIT,
        DIRECTIONAL_RISK_LIMIT,
        POSITION_LIMIT,
        DUPLICATE_EXPOSURE,
        MARKET_CLOSED,
        DATA_STALE,
        EMERGENCY_HALT,
        VENUE_CONSTRAINT_VIOLATION,
    }
)
"""`docs/09` §6's original, Milestone-10-scoped list is exactly 22 codes
and remains frozen (AC-09-4, unchanged) — `VENUE_CONSTRAINT_VIOLATION`
(Milestone 67, `docs/09` §11) is a disclosed, additive 23rd entry for a
genuinely new capability that milestone never covered, not a retroactive
edit to §6's own text. Milestone 15 Part D's `daily_loss_limit_detail`
remains the separate, additive disambiguation channel it always was (see
`ALL_DAILY_LOSS_LIMIT_DETAIL_VALUES` below). Unlike that closed,
fully-known triad (daily/weekly/loss-streak), no equivalent closed
vocabulary is declared for venue-constraint violation details: venue
constraint *types* are inherently open-ended and vendor-specific, and no
real venue's rules are known yet (`docs/09` §11)."""

DAILY_LOSS_LIMIT_DETAIL_DAILY = "DAILY"
DAILY_LOSS_LIMIT_DETAIL_WEEKLY = "WEEKLY"
DAILY_LOSS_LIMIT_DETAIL_LOSS_STREAK = "LOSS_STREAK"

ALL_DAILY_LOSS_LIMIT_DETAIL_VALUES: frozenset[str] = frozenset(
    {
        DAILY_LOSS_LIMIT_DETAIL_DAILY,
        DAILY_LOSS_LIMIT_DETAIL_WEEKLY,
        DAILY_LOSS_LIMIT_DETAIL_LOSS_STREAK,
    }
)
"""Milestone 15 Part D. `docs/09` §5.5 deliberately shares one veto
reason code (`DAILY_LOSS_LIMIT`) across three structurally distinct
circuit breakers (today's realised loss, this week's realised loss,
today's full-risk-loss streak) — disclosed and accepted (AC-09-4); the
22-code list itself is frozen and this milestone does not reopen it.
Before this, which sub-condition fired was only recoverable by
re-fetching the referenced account/portfolio snapshot and re-running
§5.5's comparisons yourself. `RiskVeto.daily_loss_limit_detail` (see
`risk.decisions`) now carries one or more of *these* values directly on
the veto record instead — a separate, closed vocabulary, deliberately
not merged into `ALL_VETO_REASON_CODES` so `docs/09` §6's own list stays
exactly what AC-09-4 already certified it to be."""
