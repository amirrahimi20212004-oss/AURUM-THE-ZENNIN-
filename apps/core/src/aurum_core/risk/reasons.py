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
    }
)
"""`docs/09` §6's exhaustive, closed 22-code list (AC-09-4) — frozen.
Milestone 15 Part D adds no code here (that would violate AC-09-4);
see `ALL_DAILY_LOSS_LIMIT_DETAIL_VALUES` below for the separate,
additive disambiguation channel it does add."""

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
