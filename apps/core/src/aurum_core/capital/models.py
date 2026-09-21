"""Records for prop-firm capital extraction.

A funded-account challenge is a financial instrument with a known price and
an unknown payoff, and it can be priced. That is the whole premise of this
package: rather than argue about whether capital or edge is the binding
constraint, compute the expected value of a challenge as a function of the
trader's edge and read the answer off.

**The one fact that drives every result here.** A challenge has two
absorbing barriers — a profit target above and a drawdown limit below — and
in the continuous limit a trader with *no* edge touches the upper barrier
first with probability `drawdown / (target + drawdown)`, a pure function of
the rules. Win rate, reward-to-risk and trade selection move the variance
and the time to resolution; they do not move the drift, and only drift can
beat a barrier ratio.

**Bet size is the exception, and it cuts against the trader.** Real bets
are lumpy, and a lump that carries the balance *past* a barrier wastes the
distance beyond it — which shortens the effective lower barrier more than
the upper one, because the lower is nearer in the cases that matter.
Measured on a 6% target against a 12% drawdown, where the closed form gives
0.6667:

    risk per trade   steps to target   simulated pass
         1.00%              6              0.6277
         0.50%             12              0.6081
         0.20%             30              0.6535
         0.10%             60              0.6604

It converges to the closed form as the step shrinks, confirming both that
the simulation is sound and that the shortfall is real discreteness rather
than error. At the position sizes a funded-account trader actually uses,
the zero-edge pass probability sits **several points below** the barrier
ratio, and betting bigger lowers it further.

**That table was measured against a flat drawdown, and it reverses under a
trailing one.** A trailing limit follows the high-water mark, so it
ratchets once for every new high the balance sets - and the number of new
highs grows with the number of trades. Smaller bets mean more trades, more
ratchet events, and a floor that climbs to meet the balance. Measured on a
6% target against a 3% drawdown, 5,000 paths (P400 phase 4B):

    risk per trade    flat drawdown    trailing drawdown
         0.25%            0.3180             0.1208
         0.50%            0.3172             0.1652
         1.00%            0.2974             0.1660

So "size down" is correct advice against a static limit and wrong against a
trailing one, where the pass probability has an interior optimum instead.
Which limit a firm uses therefore decides the sizing rule, and the two
cannot be reasoned about together.

So the fee buys a lottery whose odds the trader cannot improve by sizing,
by style, or by trade selection — only by edge. **Edge is the only input
that raises the answer**, and everything else here quantifies by how much.

**Float boundary, disclosed.** Path simulation runs in float and results
convert to `Decimal`. The platform's exact-arithmetic rule exists for money
in ledgers, where a rounding error is a real loss; a simulated pass
probability has no such property, and a million paths in `Decimal` is not
affordable. The same boundary `causal_discovery.normal_cdf` and
`diffusion.leadlag` already cross. Every path is driven by a disclosed
deterministic generator, so a replay reproduces every figure exactly.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

ChallengeResult = Literal[
    "PASSED", "FAILED_TOTAL_DRAWDOWN", "FAILED_DAILY_DRAWDOWN", "EXPIRED"
]

EvidenceGrade = Literal["MEASURED", "VENDOR_PUBLISHED", "ASSUMED", "UNKNOWN"]
"""Where a number came from. **Carried on every economic input**, because
this package's outputs are only as good as its rule inputs, and a firm's
published pass rate is marketing until someone measures it.

* `MEASURED` — computed from data in this repository.
* `VENDOR_PUBLISHED` — stated by the firm; unverified.
* `ASSUMED` — a stated modelling assumption, disclosed as such.
* `UNKNOWN` — no basis at all; results depending on it are not claims.
"""


class CapitalError(ValueError):
    """Raised when a capital model is not well posed."""


@dataclass(frozen=True, slots=True)
class AccountRules:
    """One prop-firm account's published constraints.

    Every field is the firm's rule, not a modelling choice. Where a firm's
    real rule is unclear the caller supplies a value and records
    `evidence` as `ASSUMED`, so a result can never silently rest on a
    guessed constraint.
    """

    name: str
    account_size: Decimal
    fee: Decimal
    profit_target_pct: Decimal
    """Fraction of the account that must be gained to pass, e.g. 0.08."""

    max_drawdown_pct: Decimal
    """Total loss from the starting balance that ends the account."""

    daily_drawdown_pct: Decimal | None
    """Loss within one day that ends the account. `None` when the firm has
    no daily rule. **This is a second absorbing barrier and it is the rule
    most often left out of naive models**, which is why it is required
    rather than optional."""

    trailing_drawdown: bool
    """When true the drawdown limit follows the high-water mark up. A
    trailing limit is strictly harsher: it removes the cushion a trader
    earns by being ahead, so a run of profit followed by a normal
    retracement can end an account that never fell below its start."""

    min_trading_days: int
    max_days: int | None

    profit_split: Decimal
    """The trader's share of funded-account profit, e.g. 0.8."""

    trailing_end_of_day: bool = False
    """Whether a trailing limit follows the END-OF-DAY balance rather than
    intraday equity.

    **P400 modelled intraday trailing and the published rule is
    end-of-day**, which is strictly more forgiving: an intraday spike that
    is given back before the close ratchets the floor under the intraday
    rule and does not under this one. Topstep states it plainly - "the MLL
    is a trailing limit. It rises as your end-of-day balance grows, but
    never moves down." Modelling the harsher variant made the programme
    look worse than the firm's own disclosed outcomes."""

    trailing_locks_at_start: bool = False
    """Whether the trailing floor stops rising once it reaches the starting
    balance.

    **The second rule P400 missed, and the larger of the two.** Under an
    unbounded trail the floor chases the balance forever and the account
    can never build a cushion. Topstep's locks: "once it reaches your
    starting balance, it locks permanently." After that the account has a
    fixed floor at breakeven and unlimited room above it, which is a
    completely different instrument from the one P400 priced."""

    consistency_cap: Decimal | None = None
    """Largest share of total profit any single day may contribute before a
    payout is blocked, e.g. 0.30.

    **P350 omitted this entirely and it is a payout gate, not a nuisance.**
    Published formulations cap one day at 30% of funded-period profit, or
    require the average day to be within 50% of the best day.

    **What decides whether it bites is the spread of one day's P&L against
    the profit target** — roughly `risk_pct * sqrt(trades_per_day) /
    profit_target_pct` — and nothing else. A day that can move a large
    fraction of the target on its own produces a concentrated pass; a day
    that cannot, does not. Measured as the pass probability a 0.30 cap
    removes, on an 8% target against a 10% drawdown, 5,000 paths, day
    limit lifted so expiries cannot be miscredited to the cap
    (`scripts/research/p351/reality.py`, phase 4B):

        daily risk budget   trades/day   risk/trade   pass removed
              3%                 1          3.00%        0.158
              3%                 3          1.00%        0.154
              3%                 6          0.50%        0.108
              3%                12          0.25%        0.054
              3%                24          0.125%       0.012

    Holding the daily risk budget fixed, **more trades per day makes the
    cap cheaper, not dearer**, because a day built from many small bets
    lands near its mean and the profit spreads itself across days. An
    earlier draft of this docstring asserted the opposite — that the cap
    punishes few trades and large R — and the measurement refutes half of
    it: large risk per trade does hurt (0.000, 0.037, 0.154, 0.198 as
    risk rises 0.25%, 0.5%, 1%, 2% at three trades a day), but low trade
    frequency, on its own, helps.

    Note the raw `consistency_blocked` tally is **not** a measure of harm
    and is non-monotone in daily scale: once days get large enough, fewer
    paths survive to reach the target at all, so fewer are there to be
    refused. Read the pass probability against an uncapped run instead.

    `None` means the firm publishes no such rule; it does not mean the
    rule is absent, and a rule set that has not been checked for one
    should be graded `UNKNOWN`."""

    firm_annual_survival: Decimal = Decimal(1)
    """Probability the firm is still honouring payouts a year from now.

    Default 1 is deliberately the *wrong* value: it reproduces P350, which
    assumed the counterparty away. Reality Intelligence replaces it with a
    measured prior, and the difference between the two is one of this
    milestone's findings."""

    payout_denial_rate: Decimal = Decimal(0)
    """Probability an otherwise-earned payout is refused on a rule
    technicality. Independent of `consistency_cap`, which is modelled
    explicitly; this covers the residue — IP and VPN mismatches, news-window
    violations, latency and copy-trading signatures."""

    evidence: EvidenceGrade = "UNKNOWN"
    notes: str = ""

    def __post_init__(self) -> None:
        if self.account_size <= 0:
            raise CapitalError("account_size must be positive")
        if self.fee < 0:
            raise CapitalError("fee cannot be negative")
        if not (0 < self.profit_target_pct < 1):
            raise CapitalError(
                f"profit_target_pct {self.profit_target_pct} must lie in (0, 1)"
            )
        if not (0 < self.max_drawdown_pct < 1):
            raise CapitalError(
                f"max_drawdown_pct {self.max_drawdown_pct} must lie in (0, 1)"
            )
        if self.daily_drawdown_pct is not None and not (
            0 < self.daily_drawdown_pct <= self.max_drawdown_pct
        ):
            raise CapitalError(
                "daily_drawdown_pct must lie in (0, max_drawdown_pct]; a daily "
                "limit above the total limit can never bind and is a sign the "
                "rules were transcribed wrongly"
            )
        if not (0 <= self.profit_split <= 1):
            raise CapitalError("profit_split must lie in [0, 1]")
        if self.consistency_cap is not None and not (0 < self.consistency_cap <= 1):
            raise CapitalError(
                f"consistency_cap {self.consistency_cap} must lie in (0, 1]"
            )
        if not (0 <= self.firm_annual_survival <= 1):
            raise CapitalError("firm_annual_survival must lie in [0, 1]")
        if not (0 <= self.payout_denial_rate <= 1):
            raise CapitalError("payout_denial_rate must lie in [0, 1]")
        if self.min_trading_days < 0:
            raise CapitalError("min_trading_days cannot be negative")

    @property
    def barrier_ratio(self) -> Decimal:
        """`drawdown / (target + drawdown)`.

        **The pass probability of a zero-edge trader**, before daily limits,
        minimum-day rules and time limits are applied — each of which can
        only lower it. This single number is the reason the rest of the
        package exists: it is what a trader gets for the fee when they
        bring no advantage.
        """
        return self.max_drawdown_pct / (self.profit_target_pct + self.max_drawdown_pct)


@dataclass(frozen=True, slots=True)
class TradeProfile:
    """How a trader trades, expressed so that edge is separable from style.

    `win_rate` and `reward_risk` together fix the expectancy; `risk_pct`
    and `trades_per_day` fix the variance and the clock. Keeping them apart
    is what lets the simulation answer the question that matters: which of
    these actually changes the outcome.
    """

    win_rate: Decimal
    reward_risk: Decimal
    risk_pct: Decimal
    """Fraction of the *starting* balance risked per trade. Fixed
    fractional sizing on the initial balance rather than the running one,
    because prop-firm drawdown limits are denominated that way."""

    trades_per_day: int
    cost_r: Decimal = Decimal(0)
    """Round-trip cost per trade, in units of the risk amount. Subtracted
    from every trade, won or lost. A strategy with a genuine edge before
    costs and none after is the single most common way a backtest
    flatters."""

    def __post_init__(self) -> None:
        if not (0 <= self.win_rate <= 1):
            raise CapitalError(f"win_rate {self.win_rate} is outside [0, 1]")
        if self.reward_risk <= 0:
            raise CapitalError("reward_risk must be positive")
        if not (0 < self.risk_pct < 1):
            raise CapitalError(f"risk_pct {self.risk_pct} must lie in (0, 1)")
        if self.trades_per_day < 1:
            raise CapitalError("trades_per_day must be at least 1")

    @property
    def expectancy_r(self) -> Decimal:
        """Expected profit per trade in units of risk, net of cost.

        Zero means no edge. **This is the only quantity in the profile that
        can change a barrier outcome**; the others change how quickly the
        outcome arrives.
        """
        return (
            self.win_rate * self.reward_risk
            - (Decimal(1) - self.win_rate)
            - self.cost_r
        )

    @property
    def variance_r(self) -> Decimal:
        """Per-trade variance in units of risk squared."""
        mean = self.win_rate * self.reward_risk - (Decimal(1) - self.win_rate)
        win_dev = (self.reward_risk - mean) ** 2
        loss_dev = (Decimal(-1) - mean) ** 2
        return self.win_rate * win_dev + (Decimal(1) - self.win_rate) * loss_dev


@dataclass(frozen=True, slots=True)
class ChallengeOutcome:
    """What a population of simulated attempts did."""

    rules_name: str
    paths: int
    passed: int
    failed_total: int
    failed_daily: int
    expired: int
    pass_probability: Decimal
    consistency_blocked: int
    """Paths that reached the profit target at least once and were refused,
    because one day carried too much of the profit.

    **This overlaps the outcome partition and does not extend it.** A
    refused path keeps trading, so it still ends as a pass, a failure or an
    expiry, and `passed + failed_total + failed_daily + expired` still sums
    to `paths`. What this counts is how often the rule bit at all — the
    diagnostic that separates a cap which merely delays payouts from one
    that converts winning paths into losing ones."""

    median_days_to_pass: int | None

    mean_days_to_resolve: Decimal
    """Mean trading days a single attempt occupies, pass or fail.

    **Median-days-to-pass cannot price a subscription.** Several firms
    charge monthly rather than once, so the fee a programme pays is a
    function of the calendar every attempt consumes — including the
    attempts that fail, which the median of the winners never sees."""

    expectancy_r: Decimal
    zero_edge_barrier_ratio: Decimal
    """`AccountRules.barrier_ratio` — what this pass probability would be
    with no edge and no daily limit. Carried alongside so every result is
    read against the thing it has to beat."""

    seed: int
    notes: str = ""


@dataclass(frozen=True, slots=True)
class ELCEResult:
    """Expected Lifetime Capital Extraction for one account programme.

    Payouts minus fees minus the cost of replacing failed accounts. A
    negative value means the programme is a net transfer *to* the firm, and
    that is the number every Aurum project is supposed to be ranked by.
    """

    rules_name: str
    pass_probability: Decimal
    expected_funded_payouts: Decimal
    expected_payout_value: Decimal
    expected_fee_cost: Decimal
    expected_attempts: Decimal
    elce: Decimal
    elce_per_fee: Decimal
    """ELCE divided by the expected fee outlay. Below 1.0 the programme
    destroys capital; the ratio makes programmes of different sizes
    comparable."""

    breakeven_expectancy_r: Decimal | None
    """The per-trade expectancy at which ELCE crosses zero. `None` when no
    expectancy in the searched range achieves it."""

    assumptions: tuple[str, ...] = ()
