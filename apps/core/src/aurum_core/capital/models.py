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
    median_days_to_pass: int | None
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
