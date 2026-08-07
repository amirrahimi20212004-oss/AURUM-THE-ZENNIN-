"""`DeterministicRiskEvaluator` (`docs/09`, Milestone 10) — a real,
deterministic sizing/veto evaluator satisfying the `RiskEvaluator`
Protocol exactly (`risk.protocol`). Constructed with an immutable
snapshot of everything `docs/09` §2 allows as an input (risk profile,
instrument metadata, account state, portfolio state, cost assumptions,
market-open flag); `evaluate()` never mutates any of them and never
fetches anything itself — replay-safe and idempotent by construction
(same snapshot + same candidate + same `evaluation_time` -> same
decision, always, docs/09 §8).

`AlwaysVetoRiskEvaluator` (`risk.reference`) remains the platform's only
evaluator wired into any live/default code path — this module does not
change that (`docs/09` §7); it is a second, explicitly research-scoped
evaluator, never the coordinator's default.
"""

from datetime import datetime
from typing import cast

from aurum_contracts import DecimalValue

from aurum_core.risk import reasons
from aurum_core.risk.account import (
    AccountState,
    CostAssumptions,
    Direction,
    InstrumentMetadata,
    PortfolioState,
)
from aurum_core.risk.decisions import RiskApproval, RiskDecision, RiskVeto
from aurum_core.risk.identity import (
    compute_account_state_ref,
    compute_candidate_params_hash,
    compute_cost_assumptions_ref,
    compute_instrument_metadata_ref,
    compute_risk_calculation_fingerprint,
)
from aurum_core.risk.profile import RiskProfile
from aurum_core.risk.sizing import cash_risk as compute_cash_risk
from aurum_core.risk.sizing import (
    effective_loss,
    estimated_execution_cost,
    margin_requirement,
    normalize_position_size,
    raw_position_size,
    to_cash_decimal_value,
)
from aurum_core.risk.sizing import riskable_equity as compute_riskable_equity
from aurum_core.risk.sizing import round_trip_price_adjustment as compute_rtpa
from aurum_core.risk.sizing import stop_distance as compute_stop_distance
from aurum_core.risk.types import CandidateLike
from aurum_core.risk.venue import VenueProfile

_NO_PROFILE_VERSION = "risk-v1-no-profile-supplied"


class DeterministicRiskEvaluator:
    """`docs/09`. Every `| None`-typed constructor argument maps to
    exactly one `docs/09` §6 `*_MISSING` veto — never a silently-applied
    default. `instrument_metadata` is the one required, non-optional
    input: a static, construction-time fact with no dedicated "missing"
    reason code (`docs/09` §6)."""

    def __init__(
        self,
        *,
        risk_profile: RiskProfile | None,
        instrument_metadata: InstrumentMetadata,
        account_state: AccountState | None,
        portfolio_state: PortfolioState | None,
        cost_assumptions: CostAssumptions | None,
        market_open: bool = True,
        venue_profile: VenueProfile | None = None,
    ) -> None:
        self._risk_profile = risk_profile
        self._instrument_metadata = instrument_metadata
        self._account_state = account_state
        self._portfolio_state = portfolio_state
        self._cost_assumptions = cost_assumptions
        self._market_open = market_open
        self._venue_profile = venue_profile
        # Milestone 67 (docs/09 §11): `venue_profile=None` (the default)
        # means this constructor arg is never even inspected during
        # `evaluate()` -- zero behavior change for every pre-existing
        # caller. See `risk.venue` for why this is a separate, additive
        # evaluation stage rather than a change to any RSK-01..12 check.
        # A plain (settable) instance attribute, not a `@property` —
        # `RiskEvaluator` declares `risk_profile_version` as a plain
        # attribute, and mypy's structural Protocol matching requires a
        # settable member to satisfy that (the inverse of the frozen-
        # dataclass-needs-`@property` gotcha `risk.types.CandidateLike`
        # documents; here the Protocol side, not the implementer, is
        # the settable one).
        self.risk_profile_version: str = (
            risk_profile.version if risk_profile is not None else _NO_PROFILE_VERSION
        )

    def evaluate(
        self, candidate: CandidateLike, *, evaluation_time: datetime
    ) -> RiskDecision:
        candidate_params_hash = compute_candidate_params_hash(candidate)
        version = self.risk_profile_version

        precondition_reasons = self._check_preconditions(evaluation_time)
        if precondition_reasons:
            return self._veto(
                candidate_params_hash, version, precondition_reasons, evaluation_time
            )

        assert self._risk_profile is not None
        assert self._account_state is not None
        assert self._portfolio_state is not None
        assert self._cost_assumptions is not None
        profile = self._risk_profile
        account = self._account_state
        portfolio = self._portfolio_state
        cost = self._cost_assumptions
        instrument = self._instrument_metadata

        if profile.emergency_halt_active:
            return self._veto(
                candidate_params_hash,
                version,
                (reasons.EMERGENCY_HALT,),
                evaluation_time,
                account_state=account,
            )
        if not self._market_open:
            return self._veto(
                candidate_params_hash,
                version,
                (reasons.MARKET_CLOSED,),
                evaluation_time,
                account_state=account,
            )

        structural_reasons = self._check_structural_validity(candidate)
        if structural_reasons:
            return self._veto(
                candidate_params_hash,
                version,
                structural_reasons,
                evaluation_time,
                account_state=account,
            )

        entry = candidate.entry_price.to_decimal()
        stop = candidate.stop_price.to_decimal()

        found: list[str] = []

        distance = compute_stop_distance(entry_price=entry, stop_price=stop)
        distance_fraction = distance / entry
        if distance_fraction < profile.min_stop_distance_fraction.to_decimal():
            found.append(reasons.STOP_DISTANCE_TOO_SMALL)
        if distance_fraction > profile.max_stop_distance_fraction.to_decimal():
            found.append(reasons.STOP_DISTANCE_TOO_LARGE)
        if candidate.planned_r_multiple < profile.min_reward_risk_ratio.to_decimal():
            found.append(reasons.REWARD_RISK_TOO_LOW)

        adjustment = compute_rtpa(cost)
        if (
            adjustment / distance
            > profile.max_entry_cost_fraction_of_planned_risk.to_decimal()
        ):
            found.append(reasons.SPREAD_TOO_WIDE)

        if reasons.STOP_DISTANCE_TOO_SMALL in found:
            # A near-zero denominator makes every further arithmetic step
            # meaningless (docs/09 §5.2) — stop here rather than compute
            # a nonsensical size against it.
            return self._veto(
                candidate_params_hash,
                version,
                tuple(found),
                evaluation_time,
                account_state=account,
            )

        equity = compute_riskable_equity(account)
        risk_fraction = profile.risk_per_trade_fraction.to_decimal()
        cash_risk_amount = compute_cash_risk(
            riskable_equity=equity, risk_fraction=risk_fraction
        )

        loss = effective_loss(
            stop_distance=distance,
            round_trip_price_adjustment=adjustment,
            cash_risk=cash_risk_amount,
            cost_assumptions=cost,
        )
        if loss is None:
            found.append(reasons.COST_DATA_MISSING)
            return self._veto(
                candidate_params_hash,
                version,
                tuple(dict.fromkeys(found)),
                evaluation_time,
                account_state=account,
            )

        raw_size = raw_position_size(
            usable_cash_risk=loss.usable_cash_risk,
            effective_loss_per_unit=loss.effective_loss_per_unit,
            contract_size=instrument.contract_size.to_decimal(),
        )
        normalized_size = normalize_position_size(raw_size, instrument=instrument)

        if normalized_size < instrument.min_size.to_decimal():
            found.append(reasons.SIZE_BELOW_MINIMUM)
        if normalized_size > instrument.max_size.to_decimal():
            found.append(reasons.SIZE_ABOVE_MAXIMUM)

        margin_needed = margin_requirement(
            normalized_size=normalized_size, instrument=instrument, entry_price=entry
        )
        if margin_needed > account.free_margin.to_decimal():
            found.append(reasons.INSUFFICIENT_MARGIN)

        direction = cast("Direction", candidate.direction)
        if portfolio.position_count >= profile.max_simultaneous_positions:
            found.append(reasons.POSITION_LIMIT)
        if portfolio.has_duplicate_exposure(
            strategy_id=candidate.strategy_id,
            direction=direction,
            instrument=instrument.instrument,
        ):
            found.append(reasons.DUPLICATE_EXPOSURE)

        prospective_total = (
            portfolio.total_open_cash_risk.to_decimal() + cash_risk_amount
        )
        if (
            prospective_total
            > profile.max_total_open_risk_fraction.to_decimal() * equity
        ):
            found.append(reasons.TOTAL_OPEN_RISK_LIMIT)
        prospective_strategy = (
            portfolio.open_cash_risk_by_strategy(candidate.strategy_id).to_decimal()
            + cash_risk_amount
        )
        if (
            prospective_strategy
            > profile.max_risk_per_strategy_fraction.to_decimal() * equity
        ):
            found.append(reasons.STRATEGY_RISK_LIMIT)
        prospective_direction = (
            portfolio.open_cash_risk_by_direction(direction).to_decimal()
            + cash_risk_amount
        )
        if (
            prospective_direction
            > profile.max_risk_per_direction_fraction.to_decimal() * equity
        ):
            found.append(reasons.DIRECTIONAL_RISK_LIMIT)

        daily_loss_limit_detail: list[str] = []
        daily_drawdown = -account.realised_pnl_today.to_decimal()
        if daily_drawdown >= (
            profile.daily_loss_limit_fraction.to_decimal()
            * account.daily_start_equity.to_decimal()
        ):
            found.append(reasons.DAILY_LOSS_LIMIT)
            daily_loss_limit_detail.append(reasons.DAILY_LOSS_LIMIT_DETAIL_DAILY)
        weekly_drawdown = -portfolio.weekly_realised_pnl.to_decimal()
        if weekly_drawdown >= (
            profile.weekly_loss_limit_fraction.to_decimal()
            * portfolio.weekly_start_equity.to_decimal()
        ):
            found.append(reasons.DAILY_LOSS_LIMIT)
            daily_loss_limit_detail.append(reasons.DAILY_LOSS_LIMIT_DETAIL_WEEKLY)
        if portfolio.full_risk_losses_today >= profile.max_full_risk_losses_per_day:
            found.append(reasons.DAILY_LOSS_LIMIT)
            daily_loss_limit_detail.append(reasons.DAILY_LOSS_LIMIT_DETAIL_LOSS_STREAK)

        if found:
            return self._veto(
                candidate_params_hash,
                version,
                tuple(dict.fromkeys(found)),
                evaluation_time,
                account_state=account,
                daily_loss_limit_detail=(
                    tuple(daily_loss_limit_detail) if daily_loss_limit_detail else None
                ),
            )

        # Execution Venue Constraint Evaluation (Milestone 67, docs/09
        # §11) -- deliberately a separate stage, run only once Signal
        # Quality and Risk Evaluation (every RSK-01..12 check above) have
        # already passed: a "bad signal" is always reported via the
        # unchanged mechanism above, never masked by a venue constraint.
        # `self._venue_profile is None` (every pre-existing caller) skips
        # this block entirely -- zero behavior change.
        venue_violations: list[str] = []
        venue_profile_id: str | None = None
        if self._venue_profile is not None:
            venue_profile_id = self._venue_profile.venue_profile_id
            for check in self._venue_profile.constraints:
                violation = check.check(
                    candidate,
                    account_state=account,
                    portfolio_state=portfolio,
                    evaluation_time=evaluation_time,
                )
                if violation is not None:
                    venue_violations.append(violation)
        if venue_violations:
            return self._veto(
                candidate_params_hash,
                version,
                (reasons.VENUE_CONSTRAINT_VIOLATION,),
                evaluation_time,
                account_state=account,
                venue_profile_id=venue_profile_id,
                venue_constraint_violation_detail=tuple(venue_violations),
            )

        account_ref = compute_account_state_ref(account)
        instrument_ref = compute_instrument_metadata_ref(instrument)
        cost_ref = compute_cost_assumptions_ref(cost)
        execution_cost = estimated_execution_cost(
            normalized_size=normalized_size,
            instrument=instrument,
            round_trip_price_adjustment=adjustment,
            stop_distance=distance,
            cost_assumptions=cost,
        )
        fingerprint = compute_risk_calculation_fingerprint(
            candidate_params_hash=candidate_params_hash,
            risk_profile_version=version,
            account_state_ref=account_ref,
            instrument_metadata_ref=instrument_ref,
            cost_assumptions_ref=cost_ref,
            cash_risk=cash_risk_amount,
            approved_size=normalized_size,
        )

        return RiskApproval(
            candidate_params_hash=candidate_params_hash,
            risk_profile_version=version,
            approved_size=DecimalValue.from_decimal(
                normalized_size, scale=instrument.size_increment.scale
            ),
            approved_r_multiple=DecimalValue.from_decimal(
                candidate.planned_r_multiple, scale=4
            ),
            account_state_ref=account_ref,
            instrument_metadata_ref=instrument_ref,
            cost_assumptions_ref=cost_ref,
            entry_price=candidate.entry_price,
            stop_price=candidate.stop_price,
            target_price=candidate.target_price,
            stop_distance=DecimalValue.from_decimal(
                distance, scale=candidate.entry_price.scale
            ),
            risk_fraction=profile.risk_per_trade_fraction,
            cash_risk=to_cash_decimal_value(cash_risk_amount),
            estimated_execution_cost=to_cash_decimal_value(execution_cost),
            margin_requirement=to_cash_decimal_value(margin_needed),
            resulting_total_open_risk=to_cash_decimal_value(prospective_total),
            calculation_fingerprint=fingerprint,
            evaluated_at=evaluation_time,
            venue_profile_id=venue_profile_id,
        )

    def _check_preconditions(self, evaluation_time: datetime) -> tuple[str, ...]:
        found: list[str] = []
        if self._account_state is None or self._portfolio_state is None:
            found.append(reasons.ACCOUNT_STATE_MISSING)
        if self._risk_profile is None:
            found.append(reasons.RISK_PROFILE_MISSING)
        if self._cost_assumptions is None:
            found.append(reasons.COST_DATA_MISSING)
        if found:
            return tuple(found)

        assert self._account_state is not None
        assert self._risk_profile is not None
        assert self._cost_assumptions is not None
        account_age = (evaluation_time - self._account_state.as_of).total_seconds()
        if account_age > self._risk_profile.max_account_state_age_seconds:
            found.append(reasons.ACCOUNT_STATE_STALE)
        cost_age = (evaluation_time - self._cost_assumptions.as_of).total_seconds()
        if cost_age > self._risk_profile.max_cost_data_age_seconds:
            found.append(reasons.DATA_STALE)
        return tuple(found)

    def _check_structural_validity(self, candidate: CandidateLike) -> tuple[str, ...]:
        entry = candidate.entry_price.to_decimal()
        stop = candidate.stop_price.to_decimal()
        target = candidate.target_price.to_decimal()
        found: list[str] = []
        if entry <= 0:
            found.append(reasons.INVALID_ENTRY)
        if stop <= 0:
            found.append(reasons.INVALID_STOP)
        if target <= 0:
            found.append(reasons.INVALID_TARGET)
        if found:
            return tuple(found)
        # Geometry re-check (defence-in-depth of `SetupCandidate`'s own
        # construction invariant, docs/09 §6) — reported as INVALID_STOP,
        # the parameter `docs/09` §5.2's sizing arithmetic actually keys
        # on, since a Protocol-typed `CandidateLike` offers no structural
        # way to know which of the three prices a caller got wrong.
        if candidate.direction == "long":
            if not (stop < entry < target):
                found.append(reasons.INVALID_STOP)
        elif not (target < entry < stop):
            found.append(reasons.INVALID_STOP)
        return tuple(found)

    def _veto(
        self,
        candidate_params_hash: str,
        version: str,
        reason_codes: tuple[str, ...],
        evaluation_time: datetime,
        *,
        account_state: AccountState | None = None,
        daily_loss_limit_detail: tuple[str, ...] | None = None,
        venue_profile_id: str | None = None,
        venue_constraint_violation_detail: tuple[str, ...] | None = None,
    ) -> RiskVeto:
        account_ref = (
            compute_account_state_ref(account_state)
            if account_state is not None
            else None
        )
        return RiskVeto(
            candidate_params_hash=candidate_params_hash,
            risk_profile_version=version,
            reason_codes=reason_codes,
            account_state_ref=account_ref,
            calculation_fingerprint=None,
            evaluated_at=evaluation_time,
            daily_loss_limit_detail=daily_loss_limit_detail,
            venue_profile_id=venue_profile_id,
            venue_constraint_violation_detail=venue_constraint_violation_detail,
        )
