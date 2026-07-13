"""Research-side risk-decision reporting (`docs/09` Part I). `risk`'s
own persistence is content-hash-keyed, not run-scoped (docs/03 §8) — it
has no "list every decision a given run made" query. `RiskDecisionRecorder`
closes that gap from the caller's side: a transparent `RiskEvaluator`
wrapper that records every `(candidate, decision)` pair it delegates,
so a backtest run can report on risk activity without any change to
`risk`'s own schema or a speculative new field on `RiskApproval` (which
deliberately does not carry `strategy_id` — the candidate, already in
the caller's hand at the point of evaluation, carries it).

`research` may import `risk` directly — already true of
`research.execution`/`research.backtest` (docs/03 §4).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from aurum_contracts import DecimalValue

from aurum_core.risk import (
    AccountState,
    RiskApproval,
    RiskDecision,
    RiskEvaluator,
    RiskVeto,
    reasons,
)
from aurum_core.risk.profile import RiskProfile
from aurum_core.risk.sizing import riskable_equity as compute_riskable_equity
from aurum_core.risk.types import CandidateLike


@dataclass(slots=True)
class RiskDecisionRecorder:
    """`docs/09` §7/Part I. Delegates every call to `wrapped` unchanged
    — never alters a decision, never short-circuits it (recording is
    purely an observer, not a second risk authority, P-05).

    `risk_profile_version` is captured once at construction as a plain
    (settable) field, not a `@property` delegating to `wrapped` — the
    `RiskEvaluator` Protocol declares it as a plain attribute, and
    mypy's structural matching requires a settable member to satisfy
    that (see `risk.evaluator.DeterministicRiskEvaluator`'s identical
    fix)."""

    wrapped: RiskEvaluator
    decisions: list[tuple[CandidateLike, RiskDecision]] = field(default_factory=list)
    risk_profile_version: str = field(init=False)

    def __post_init__(self) -> None:
        self.risk_profile_version = self.wrapped.risk_profile_version

    def evaluate(
        self, candidate: CandidateLike, *, evaluation_time: datetime
    ) -> RiskDecision:
        decision = self.wrapped.evaluate(candidate, evaluation_time=evaluation_time)
        self.decisions.append((candidate, decision))
        return decision


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskRunMetrics:
    """`docs/09` Part I. `total_approved_cash_risk` doubles as "proposed"
    cash risk for whatever was actually approved — `RiskApproval.cash_risk`
    is the same figure at both stages by this evaluator's design (docs/09
    §5: nothing is silently haircut after proposal, only floored at the
    position-size step); a `RiskVeto` never carries a `cash_risk` (docs/09
    §6 — not every veto reaches the arithmetic stage that would compute
    one), so there is nothing honest to sum for a rejected proposal."""

    evaluation_count: int
    approval_count: int
    veto_count: int
    veto_counts_by_reason: dict[str, int]
    total_approved_cash_risk: DecimalValue | None
    total_approved_size: DecimalValue | None
    total_margin_requirement: DecimalValue | None
    cash_risk_by_strategy: dict[str, DecimalValue]
    daily_loss_limit_hits: int
    margin_limit_hits: int
    risk_utilization: DecimalValue | None


def compute_risk_run_metrics(
    decisions: Sequence[tuple[CandidateLike, RiskDecision]],
    *,
    risk_profile: RiskProfile | None = None,
    account_state: AccountState | None = None,
) -> RiskRunMetrics:
    approvals = [(c, d) for c, d in decisions if isinstance(d, RiskApproval)]
    vetoes = [d for _, d in decisions if isinstance(d, RiskVeto)]

    veto_counts_by_reason: dict[str, int] = {}
    for veto in vetoes:
        for reason in veto.reason_codes:
            veto_counts_by_reason[reason] = veto_counts_by_reason.get(reason, 0) + 1

    total_cash_risk: DecimalValue | None = None
    total_size: DecimalValue | None = None
    total_margin: DecimalValue | None = None
    cash_risk_by_strategy: dict[str, DecimalValue] = {}
    risk_utilization: DecimalValue | None = None

    if approvals:
        approval_decisions = [d for _, d in approvals]
        total_cash_risk = DecimalValue.from_decimal(
            sum(
                (a.cash_risk.to_decimal() for a in approval_decisions), start=Decimal(0)
            ),
            scale=2,
        )
        total_size = DecimalValue.from_decimal(
            sum(
                (a.approved_size.to_decimal() for a in approval_decisions),
                start=Decimal(0),
            ),
            scale=approval_decisions[0].approved_size.scale,
        )
        total_margin = DecimalValue.from_decimal(
            sum(
                (a.margin_requirement.to_decimal() for a in approval_decisions),
                start=Decimal(0),
            ),
            scale=2,
        )
        by_strategy_decimal: dict[str, Decimal] = {}
        for candidate, decision in approvals:
            assert isinstance(decision, RiskApproval)
            by_strategy_decimal[candidate.strategy_id] = (
                by_strategy_decimal.get(candidate.strategy_id, Decimal(0))
                + decision.cash_risk.to_decimal()
            )
        cash_risk_by_strategy = {
            strategy_id: DecimalValue.from_decimal(amount, scale=2)
            for strategy_id, amount in by_strategy_decimal.items()
        }

        if risk_profile is not None and account_state is not None:
            equity = compute_riskable_equity(account_state)
            ceiling = risk_profile.max_total_open_risk_fraction.to_decimal() * equity
            if ceiling > 0:
                risk_utilization = DecimalValue.from_decimal(
                    total_cash_risk.to_decimal() / ceiling, scale=4
                )

    return RiskRunMetrics(
        evaluation_count=len(decisions),
        approval_count=len(approvals),
        veto_count=len(vetoes),
        veto_counts_by_reason=veto_counts_by_reason,
        total_approved_cash_risk=total_cash_risk,
        total_approved_size=total_size,
        total_margin_requirement=total_margin,
        cash_risk_by_strategy=cash_risk_by_strategy,
        daily_loss_limit_hits=veto_counts_by_reason.get(reasons.DAILY_LOSS_LIMIT, 0),
        margin_limit_hits=veto_counts_by_reason.get(reasons.INSUFFICIENT_MARGIN, 0),
        risk_utilization=risk_utilization,
    )
