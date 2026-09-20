"""Records for capital geometry: firms, edges, research activities, capital.

P400's premise is that market edge and capital acquisition are not two
research programmes but one optimisation, and the thing that makes them one
is arithmetic: a firm's rules decide how much edge is worth, and an edge
decides which firms are worth entering. Neither question has an answer
alone.

**The epistemic primitive here is `Sourced`, not any of the economic
types.** P350 priced a programme against rules nobody had read. P351 found
that the single parameter it had omitted dominated every other risk. The
lesson both milestones point at is the same: a capital model is only as
good as the provenance of its rule inputs, so in this package every
economic number carries where it came from, when it was retrieved, and how
much weight it can bear. A number with no source is not a modelling
choice - it is a guess wearing a decimal point.

**What this package refuses to do.** It does not pick a firm, place a
trade, or claim an edge. It prices structures against sourced rules and
ranks them, and it records exactly which of those rules are verified.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Literal

from aurum_core.capital import EvidenceGrade

FeeKind = Literal["ONE_TIME", "MONTHLY"]
"""How a firm charges for an evaluation.

**A monthly subscription is a different instrument from a one-time fee and
P350 priced only the second.** A one-time fee is a fixed stake; a monthly
one is a flow whose total depends on how long the attempt runs, which makes
slow strategies expensive in a way a stake never is - and makes the
*failed* attempts, which can run for months before the drawdown finds them,
cost more than the winning ones.
"""

DecayRisk = Literal["LOW", "MEDIUM", "HIGH", "UNKNOWN"]
"""How exposed a documented edge is to being competed away.

Deliberately coarse. A finer scale would imply a precision that the
underlying evidence - mostly published studies with their own survivorship
problems - cannot support.
"""


class GeometryError(ValueError):
    """Raised when a geometry model is not well posed."""


@dataclass(frozen=True, slots=True)
class Sourced[T]:
    """One value, and everything needed to judge how much to trust it.

    **`grade` is about the retrieval, not about the number's plausibility.**
    A figure read off the firm's own rules page is `VENDOR_PUBLISHED` even
    when it looks wrong; the same figure copied from a review site is
    `ASSUMED`, because review sites are stale, incentivised by affiliate
    links, and demonstrably contradict each other and the primary source.
    Grading by plausibility instead of provenance is how an unverified
    number becomes a verified one without anybody checking anything.
    """

    value: T
    grade: EvidenceGrade
    source: str = ""
    retrieved: date | None = None
    note: str = ""

    def __post_init__(self) -> None:
        if self.grade in ("MEASURED", "VENDOR_PUBLISHED") and not self.source:
            raise GeometryError(
                f"grade {self.grade} asserts provenance, so a source is required"
            )

    @property
    def trusted(self) -> bool:
        """True when this value can carry a conclusion on its own."""
        return self.grade in ("MEASURED", "VENDOR_PUBLISHED")


@dataclass(frozen=True, slots=True)
class FeeSchedule:
    """What an attempt costs, and whether passing gives any of it back.

    `refunded_on_pass` is the term that separates the forex programmes from
    the futures ones. A refunded fee turns the evaluation into a deposit
    rather than a purchase, which changes the sign of the fee term in ELCE
    for every account that passes - and is worth more, per dollar, than any
    difference in profit split.
    """

    kind: FeeKind
    amount: Decimal
    """Per month for MONTHLY, once for ONE_TIME."""

    activation: Decimal = Decimal(0)
    """A separate charge on passing, where the firm levies one."""

    refunded_on_pass: bool = False
    trading_days_per_month: int = 21

    def __post_init__(self) -> None:
        if self.amount < 0 or self.activation < 0:
            raise GeometryError("fees cannot be negative")
        if self.trading_days_per_month < 1:
            raise GeometryError("a month must contain at least one trading day")

    def cost_for(self, trading_days: Decimal) -> Decimal:
        """What one attempt of this duration costs, before any refund.

        Months are billed whole: a subscription is not prorated when the
        drawdown ends an attempt on day 32, and pretending otherwise
        understates every slow strategy.
        """
        if self.kind == "ONE_TIME":
            return self.amount
        months = (
            trading_days / Decimal(self.trading_days_per_month)
        ).to_integral_value(rounding="ROUND_CEILING")
        return self.amount * max(months, Decimal(1))


@dataclass(frozen=True, slots=True)
class PayoutPolicy:
    """What a funded account is actually allowed to pay out.

    **Three of these five fields were absent from P350 and P351, and each
    one only ever reduces the answer.** Those models valued a payout at
    `account_size * cycle_target * split`, which is what the geometry
    produces - not what the firm permits. Real programmes cap the request,
    cap the number of requests, and gate each one behind a count of
    qualifying days. A payout stream priced without them is an upper bound
    on an upper bound.
    """

    split: Decimal
    """The trader's share, e.g. 0.90."""

    per_payout_cap: Decimal | None = None
    """Hard ceiling on one request, in account currency."""

    balance_fraction_cap: Decimal | None = None
    """Ceiling as a fraction of account balance, e.g. 0.50."""

    max_payouts: int | None = None
    """Total requests the account will ever be allowed."""

    min_winning_days: int = 0
    """Qualifying days required before a request is eligible."""

    min_winning_day: Decimal = Decimal(0)
    """What a day must clear to qualify."""

    processing_fee: Decimal = Decimal(0)

    def __post_init__(self) -> None:
        if not (0 <= self.split <= 1):
            raise GeometryError("split must lie in [0, 1]")
        if self.per_payout_cap is not None and self.per_payout_cap <= 0:
            raise GeometryError("per_payout_cap must be positive when set")
        if self.balance_fraction_cap is not None and not (
            0 < self.balance_fraction_cap <= 1
        ):
            raise GeometryError("balance_fraction_cap must lie in (0, 1]")
        if self.max_payouts is not None and self.max_payouts < 1:
            raise GeometryError("max_payouts must be at least 1 when set")
        if self.min_winning_days < 0:
            raise GeometryError("min_winning_days cannot be negative")

    def realisable(self, gross_profit: Decimal, balance: Decimal) -> Decimal:
        """The trader's share of one payout, after every cap the firm applies."""
        payout = gross_profit * self.split
        if self.balance_fraction_cap is not None:
            payout = min(payout, balance * self.balance_fraction_cap)
        if self.per_payout_cap is not None:
            payout = min(payout, self.per_payout_cap)
        return max(payout - self.processing_fee, Decimal(0))


@dataclass(frozen=True, slots=True)
class CounterpartyScore:
    """How much of an earned payout is expected to actually arrive.

    Kept separate from the geometry because it answers a different kind of
    question. Geometry is arithmetic on published rules and is knowable;
    counterparty risk is an estimate about a private company's future
    conduct and is not. Blending them would let a confident number about
    barriers launder an unfounded one about solvency.
    """

    firm: str
    annual_survival: Sourced[Decimal]
    payout_denial_rate: Sourced[Decimal]
    published_payout_total: Sourced[Decimal | None] = Sourced(
        None, "UNKNOWN", note="no independently audited figure located"
    )
    years_operating: Sourced[int | None] = Sourced(None, "UNKNOWN")
    notes: str = ""

    @property
    def weakest_grade(self) -> EvidenceGrade:
        """The grade a conclusion drawn from this score may claim.

        A score is exactly as good as its worst input, and reporting the
        best one is the standard way an unverified model looks verified.
        """
        order: dict[EvidenceGrade, int] = {
            "MEASURED": 3,
            "VENDOR_PUBLISHED": 2,
            "ASSUMED": 1,
            "UNKNOWN": 0,
        }
        grades = [
            self.annual_survival.grade,
            self.payout_denial_rate.grade,
            self.years_operating.grade,
        ]
        return min(grades, key=lambda g: order[g])


@dataclass(frozen=True, slots=True)
class FirmRecord:
    """One firm's programme, as published and as graded.

    `phases` is a list because the structure varies and the variation
    matters more than any single parameter: a two-phase programme multiplies
    two pass probabilities, and that product is far below either factor.
    """

    name: str
    instrument: str
    account_size: Decimal
    phases: tuple[object, ...]
    """`AccountRules`, in order. Typed loosely to keep this module free of
    a hard dependency on the simulator's constructor."""

    funded: object
    """`AccountRules` for the funded stage.

    **Its `profit_target_pct` is the payout cycle target**, and is the only
    place that number lives. An earlier draft carried it twice - once here
    and once as a separate field on this record - and a sweep that moved
    only one of them silently priced a payout the simulation had never
    earned. Two fields that must agree are a defect, not a convenience."""

    fees: FeeSchedule
    payouts: PayoutPolicy
    counterparty: CounterpartyScore
    evidence: EvidenceGrade = "UNKNOWN"
    source: str = ""
    retrieved: date | None = None
    unmodelled: tuple[str, ...] = ()
    """Rules known to exist and deliberately left out of the arithmetic.

    Recorded rather than dropped, because the gap between what a model
    prices and what a firm enforces is the whole of P351's finding, and the
    only defence against repeating it is writing the gap down."""

    def __post_init__(self) -> None:
        if self.account_size <= 0:
            raise GeometryError("account_size must be positive")
        if not self.phases:
            raise GeometryError("a programme needs at least one evaluation phase")


@dataclass(frozen=True, slots=True)
class FirmELCE:
    """What one firm's programme is worth, and how much to believe it."""

    firm: str
    account_size: Decimal
    combined_pass: Decimal
    zero_edge_barrier_ratio: Decimal
    expected_attempts: Decimal
    expected_fee: Decimal
    payout_size: Decimal
    expected_payouts: Decimal
    expected_payout_value: Decimal
    elce: Decimal
    mean_days_per_attempt: Decimal
    evidence: EvidenceGrade
    unmodelled: tuple[str, ...] = ()

    @property
    def elce_per_fee(self) -> Decimal:
        return self.elce / self.expected_fee if self.expected_fee > 0 else Decimal(0)


@dataclass(frozen=True, slots=True)
class EdgeRecord:
    """One documented market edge and its survival evidence.

    **Survival, not performance.** A backtest Sharpe describes a sample; the
    number of years and markets an effect has persisted across *after
    publication* describes whether it is real. P400's rule is to prefer the
    second, so that is what this record stores - and `years_post_publication`
    is the field that does the work, because in-sample history is exactly
    what a data-mined result has plenty of.
    """

    name: str
    family: str
    first_documented: Sourced[int | None]
    years_post_publication: Sourced[int | None]
    markets: Sourced[str]
    evidence_quality: EvidenceGrade
    decay_risk: DecayRisk
    implementation_complexity: Literal["LOW", "MEDIUM", "HIGH"]
    aurum_can_test: bool
    """Whether this repository holds data capable of testing it at all."""

    notes: str = ""
    sources: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ResearchActivity:
    """One research activity, priced by what it taught per unit of cost.

    **The denominator is wall-clock, not tokens or lines.** What Aurum is
    short of is calendar: six milestones have been spent and no edge has
    been validated, so the question that matters is which activities
    convert a week into a decision and which convert it into a document.
    """

    name: str
    milestone: str
    cost_days: Decimal
    decisions_changed: int
    """How many downstream choices this activity actually moved."""

    assumptions_falsified: int
    """Beliefs it destroyed. Weighted equally with decisions on purpose: a
    falsified assumption is the only kind of finding that cannot be
    produced by wishful analysis."""

    edges_validated: int
    reusable_capability: bool
    notes: str = ""

    @property
    def information_gain(self) -> Decimal:
        """Decisions changed plus assumptions falsified, plus a bonus for
        an edge that survived and for capability that outlives the study.

        Crude and deliberately so. The alternative - a likelihood-based
        information measure - would need a prior over outcomes that nobody
        here can honestly specify, and would dress an arbitrary weighting
        in better notation.
        """
        gain = Decimal(self.decisions_changed) + Decimal(self.assumptions_falsified)
        gain += Decimal(3) * Decimal(self.edges_validated)
        if self.reusable_capability:
            gain += Decimal(1)
        return gain

    @property
    def research_efficiency(self) -> Decimal:
        """Information gain per day spent."""
        if self.cost_days <= 0:
            raise GeometryError(f"{self.name}: cost_days must be positive")
        return self.information_gain / self.cost_days


@dataclass(frozen=True, slots=True)
class AllocationSlice:
    """One line of a capital allocation plan."""

    firm: str
    account_size: Decimal
    accounts: int
    outlay: Decimal
    expected_value: Decimal
    share_of_outlay: Decimal


@dataclass(frozen=True, slots=True)
class AllocationPlan:
    """How to spread a budget across firms, and what it is expected to return.

    **Concentration is the default answer and diversification has to earn
    its place.** ELCE is linear in the number of accounts, so a pure
    expected-value optimiser always puts the whole budget on the best firm.
    Splitting is worth paying for only against counterparty risk, which is
    the one exposure that does not diversify inside a single firm.
    """

    budget: Decimal
    slices: tuple[AllocationSlice, ...] = field(default_factory=tuple)
    expected_value: Decimal = Decimal(0)
    concentration: Decimal = Decimal(0)
    """Herfindahl index over outlay. 1.0 is a single firm."""

    rationale: str = ""
