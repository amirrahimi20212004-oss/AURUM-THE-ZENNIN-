"""The Operator Readiness Engine (`docs/70` §6, ADR-0054). Produces a
deterministic `READY`/`READY_WITH_WARNINGS`/`LIMITED`/`NOT_READY`
verdict, derived exclusively from six named, closed-form inputs the
instruction itself lists -- Data freshness, Research availability,
Validation status, Risk status, Allocation status, Decision publication
status -- via a fixed, priority-ordered decision tree. "No subjective
scoring": every branch below is a plain boolean/count comparison, never
a weighted composite (deliberately distinct from `decision_authorization
.scoring`'s/`risk_governance.scoring`'s own weighted-sum precedent one
layer down -- this engine sits *above* those, judging whether their own
already-computed verdicts are present and current, not re-scoring them).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal, get_args

from aurum_core.operator.operator_intelligence.facts import OperatorFacts

OperatorReadinessLevel = Literal["ready", "ready_with_warnings", "limited", "not_ready"]
ALL_OPERATOR_READINESS_LEVELS: frozenset[str] = frozenset(
    get_args(OperatorReadinessLevel)
)

_STALE_ACTIVITY_CEILING = timedelta(days=30)
"""Beyond this age, the platform's own most recent research/portfolio
activity is treated as stale enough to force `NOT_READY` -- a fixed,
disclosed threshold, never a learned/subjective one."""


def _worse(
    a: OperatorReadinessLevel, b: OperatorReadinessLevel
) -> OperatorReadinessLevel:
    """A fixed severity order (`ready` < `ready_with_warnings` < `limited`
    < `not_ready`) -- combining several readiness dimensions into one
    overall verdict always takes the single worst dimension, never an
    average, per "No subjective scoring"."""
    order: dict[OperatorReadinessLevel, int] = {
        "ready": 0,
        "ready_with_warnings": 1,
        "limited": 2,
        "not_ready": 3,
    }
    return a if order[a] >= order[b] else b


@dataclass(frozen=True, slots=True, kw_only=True)
class ResearchReadinessView:
    opportunity_count: int
    ranked_opportunity_count: int
    edge_count: int
    latest_activity_at: datetime | None
    level: OperatorReadinessLevel


def compute_research_readiness(
    facts: OperatorFacts, *, as_of: datetime
) -> ResearchReadinessView:
    opportunity_count = len(facts.opportunities)
    ranked_count = len(facts.opportunity_rankings)
    edge_count = len(facts.edges)
    timestamps = [o.created_at for o in facts.opportunities.values()] + [
        e.created_at for e in facts.edges.values()
    ]
    latest_activity_at = max(timestamps) if timestamps else None

    if opportunity_count == 0:
        level: OperatorReadinessLevel = "not_ready"
    elif (
        latest_activity_at is not None
        and as_of - latest_activity_at > _STALE_ACTIVITY_CEILING
    ):
        level = "not_ready"
    elif ranked_count < opportunity_count:
        level = "limited"
    else:
        level = "ready"

    return ResearchReadinessView(
        opportunity_count=opportunity_count,
        ranked_opportunity_count=ranked_count,
        edge_count=edge_count,
        latest_activity_at=latest_activity_at,
        level=level,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class ValidationReadinessView:
    validated_count: int
    conditionally_validated_count: int
    rejected_count: int
    missing_count: int
    level: OperatorReadinessLevel


def compute_validation_readiness(facts: OperatorFacts) -> ValidationReadinessView:
    studies = tuple(facts.opportunity_validations.values())
    validated = sum(1 for s in studies if s.outcome == "validated")
    conditional = sum(1 for s in studies if s.outcome == "conditionally_validated")
    rejected = sum(1 for s in studies if s.outcome == "rejected")
    missing = len(facts.opportunities) - len(studies)

    if not facts.opportunities or missing == len(facts.opportunities):
        level: OperatorReadinessLevel = "not_ready"
    elif rejected > 0 or missing > 0:
        level = "limited"
    elif conditional > 0:
        level = "ready_with_warnings"
    else:
        level = "ready"

    return ValidationReadinessView(
        validated_count=validated,
        conditionally_validated_count=conditional,
        rejected_count=rejected,
        missing_count=missing,
        level=level,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class RiskReadinessView:
    review_exists: bool
    outcome: str | None
    violation_count: int
    critical_violation_count: int
    level: OperatorReadinessLevel


def compute_risk_readiness(facts: OperatorFacts) -> RiskReadinessView:
    if facts.risk_review is None or facts.risk_decision is None:
        return RiskReadinessView(
            review_exists=False,
            outcome=None,
            violation_count=0,
            critical_violation_count=0,
            level="not_ready",
        )
    critical_count = sum(1 for v in facts.risk_violations if v.severity == "critical")
    outcome = facts.risk_decision.outcome

    if outcome == "rejected" or critical_count > 0:
        level: OperatorReadinessLevel = "not_ready"
    elif outcome == "approved_with_warnings":
        level = "ready_with_warnings"
    else:
        level = "ready"

    return RiskReadinessView(
        review_exists=True,
        outcome=outcome,
        violation_count=len(facts.risk_violations),
        critical_violation_count=critical_count,
        level=level,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class PortfolioReadinessView:
    allocation_set_exists: bool
    allocation_set_status: str | None
    allocation_count: int
    level: OperatorReadinessLevel


def compute_portfolio_readiness(facts: OperatorFacts) -> PortfolioReadinessView:
    if facts.allocation_set is None:
        return PortfolioReadinessView(
            allocation_set_exists=False,
            allocation_set_status=None,
            allocation_count=0,
            level="not_ready",
        )
    status = facts.allocation_set.status
    if status not in ("published", "superseded"):
        level: OperatorReadinessLevel = "limited"
    else:
        level = "ready"

    return PortfolioReadinessView(
        allocation_set_exists=True,
        allocation_set_status=status,
        allocation_count=len(facts.allocations),
        level=level,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class MarketReadinessView:
    latest_regime_context: str | None
    market_data_freshness_minutes: int | None
    level: OperatorReadinessLevel


_MARKET_DATA_STALE_CEILING_MINUTES = 60
"""Beyond this many minutes since the last live tick, market context is
treated as stale enough to warn -- a fixed, disclosed threshold. Never
enforced as `not_ready` on its own: `operator_intelligence` never forms
a market opinion, so a stale feed degrades confidence, it never
unilaterally blocks operation the way a missing governance verdict
does."""


def compute_market_readiness(facts: OperatorFacts) -> MarketReadinessView:
    """`docs/70` §6/ADR-0054 Context: real market-data-feed staleness is
    genuinely unavailable to this module (no `marketdata` import) --
    `market_data_freshness_minutes` is the caller's own disclosed
    attestation (`OperatorEvidenceInput`), never fabricated. The one
    fact this module *can* derive for real is the most recently governed
    `regime_context` recorded on any allocated opportunity/edge -- the
    platform's own last-recorded understanding of the market regime,
    not a live feed check."""
    regime_contexts = [
        o.regime_context for o in facts.opportunities.values() if o.regime_context
    ] + [e.regime_context for e in facts.edges.values() if e.regime_context]
    latest_regime_context = regime_contexts[-1] if regime_contexts else None
    freshness = facts.evidence.market_data_freshness_minutes

    if freshness is None and latest_regime_context is None:
        level: OperatorReadinessLevel = "limited"
    elif freshness is not None and freshness > _MARKET_DATA_STALE_CEILING_MINUTES:
        level = "ready_with_warnings"
    else:
        level = "ready"

    return MarketReadinessView(
        latest_regime_context=latest_regime_context,
        market_data_freshness_minutes=freshness,
        level=level,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorReadinessAssessment:
    """`docs/70` §6. The overall verdict -- the single worst level
    across all six named inputs, plus deterministic reasoning built from
    fixed templates over the already-computed dimension views."""

    level: OperatorReadinessLevel
    reasoning: str
    research: ResearchReadinessView
    validation: ValidationReadinessView
    risk: RiskReadinessView
    portfolio: PortfolioReadinessView
    market: MarketReadinessView
    decision_published: bool


def compute_operator_readiness(
    facts: OperatorFacts, *, as_of: datetime
) -> OperatorReadinessAssessment:
    research = compute_research_readiness(facts, as_of=as_of)
    validation = compute_validation_readiness(facts)
    risk = compute_risk_readiness(facts)
    portfolio = compute_portfolio_readiness(facts)
    market = compute_market_readiness(facts)
    decision_published = (
        facts.decision is not None and facts.decision.status == "published"
    )

    level: OperatorReadinessLevel = "ready"
    for dimension_level in (
        research.level,
        validation.level,
        risk.level,
        portfolio.level,
        market.level,
    ):
        level = _worse(level, dimension_level)
    if not decision_published:
        level = _worse(level, "limited")

    reasons: list[str] = []
    if research.level != "ready":
        reasons.append(f"research readiness is {research.level}")
    if validation.level != "ready":
        reasons.append(f"validation readiness is {validation.level}")
    if risk.level != "ready":
        reasons.append(f"risk readiness is {risk.level}")
    if portfolio.level != "ready":
        reasons.append(f"portfolio readiness is {portfolio.level}")
    if market.level != "ready":
        reasons.append(f"market readiness is {market.level}")
    if not decision_published:
        reasons.append("no published decision exists for the current allocation set")

    reasoning = (
        f"Overall readiness is {level}: " + "; ".join(reasons) + "."
        if reasons
        else f"Overall readiness is {level}: every dimension is ready and a decision is published."
    )

    return OperatorReadinessAssessment(
        level=level,
        reasoning=reasoning,
        research=research,
        validation=validation,
        risk=risk,
        portfolio=portfolio,
        market=market,
        decision_published=decision_published,
    )
