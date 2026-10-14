"""Typed configuration models for the Prop Capital Acquisition Engine (PCAE).

Every dollar figure is in the product's own account currency (USD for the
futures firms, the purchase currency for FTMO). Balances and thresholds are
relative to the stage's starting balance, as in
``docs/evidence/prop-firm-payout-feasibility/payout_feasibility_model.py``,
whose rule semantics this engine keeps (static / EOD-trailing /
intraday-trailing drawdown with a lock level, soft or hard daily loss limit,
payout buffer, percentage and absolute caps, post-payout lock).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

DD_TYPES = ("static", "eod_trailing", "intraday_trailing", "closed_trailing")
DLL_TYPES = ("none", "hard_breach", "soft_day_stop")
ENFORCEMENT = ("realtime", "end_of_day")
RULE_STATUS = ("VERIFIED", "HISTORICAL", "UNKNOWN", "CONFLICTING", "ASSUMED")


class InvalidProduct(ValueError):
    """A product configuration is incomplete, contradictory or unsupported."""


@dataclass(frozen=True)
class Stage:
    """One account stage (an evaluation phase, or the funded account)."""

    target: float | None  # profit to pass (evaluation); None for the funded stage
    dd: float  # maximum loss allowance
    dd_type: str = "static"
    dd_lock: float | None = None  # trailing threshold stops once it reaches this level (vs start)
    enforcement: str = "realtime"  # realtime = floating equity counts; end_of_day = closing balance only
    dll: float | None = None  # daily loss limit
    dll_type: str = "none"
    consistency: float | None = None  # max share of total profit from one day (to pass / be paid)
    min_days: int = 0
    max_days: int | None = None  # trading days allowed, None = unlimited

    def validate(self, where: str) -> None:
        if self.dd is None or self.dd <= 0:
            raise InvalidProduct(f"{where}: max loss must be a positive amount")
        if self.dd_type not in DD_TYPES:
            raise InvalidProduct(f"{where}: unsupported drawdown type {self.dd_type!r}")
        if self.dll_type not in DLL_TYPES:
            raise InvalidProduct(f"{where}: unsupported daily-loss type {self.dll_type!r}")
        if self.enforcement not in ENFORCEMENT:
            raise InvalidProduct(f"{where}: unsupported enforcement {self.enforcement!r}")
        if (self.dll is None) != (self.dll_type == "none"):
            raise InvalidProduct(f"{where}: daily loss amount and type disagree")
        if self.target is not None and self.target <= 0:
            raise InvalidProduct(f"{where}: profit target must be positive")
        if self.consistency is not None and not 0 < self.consistency <= 1:
            raise InvalidProduct(f"{where}: consistency share must be in (0, 1]")


@dataclass(frozen=True)
class PayoutRules:
    first_min_days: int  # funded trading days before the first request
    cycle_days: int  # trading days between requests after the first
    min_qualifying_days: int = 0  # qualifying (profitable) days required per cycle
    qualifying_min_profit: float | None = None  # a day qualifies at/above this profit
    buffer: float = 0.0  # profit that must stay in the account above the start balance
    min_amount: float = 0.0
    max_amounts: tuple[float | None, ...] = (None,)  # cap per request by payout index; last repeats
    max_pct: float | None = None  # cap as a share of current profit
    splits: tuple[float, ...] = (0.8,)  # trader share by payout index; last repeats
    post_payout: str = "unchanged"  # unchanged | locks_at_offset | reset_trail (threshold = new balance - dd)
    cycle_min_profits: tuple[float, ...] = (0.0,)  # new profit needed in the cycle, by payout index; last repeats
    post_payout_offset: float = 0.0
    processing_days: int = 1
    consistency: float | None = None  # max share of cycle profit from one day, to be paid
    max_payouts: int | None = None  # after this many the account leaves the model (live move / cap)
    refund_fee_on_first: bool = False

    def split(self, k: int) -> float:
        return self.splits[min(k, len(self.splits) - 1)]

    def max_amount(self, k: int) -> float | None:
        return self.max_amounts[min(k, len(self.max_amounts) - 1)]

    def validate(self, where: str) -> None:
        if not self.splits or any(not 0 < s <= 1 for s in self.splits):
            raise InvalidProduct(f"{where}: profit split must be in (0, 1]")
        if self.post_payout not in ("unchanged", "locks_at_offset", "reset_trail"):
            raise InvalidProduct(f"{where}: unsupported post-payout rule {self.post_payout!r}")
        if self.first_min_days < 0 or self.cycle_days < 1:
            raise InvalidProduct(f"{where}: payout timing must be non-negative / at least one day")


@dataclass(frozen=True)
class Product:
    id: str
    firm: str
    name: str
    size: float
    currency: str
    fee: float  # purchase price of one attempt (evaluation, or instant account)
    evaluation: tuple[Stage, ...]  # () = instant / direct-to-funded
    funded: Stage
    payout: PayoutRules
    category: str = "one_step"  # one_step | two_step | instant | hybrid
    billing: str = "one_time"  # one_time | monthly (fee re-charged every 21 trading days in evaluation)
    reset_fee: float | None = None
    activation_fee: float = 0.0
    funded_monthly_fee: float = 0.0
    rule_status: dict[str, str] = field(default_factory=dict)  # field -> VERIFIED/HISTORICAL/UNKNOWN/...
    sources: tuple[str, ...] = ()
    checked_on: str = ""
    notes: tuple[str, ...] = ()
    unmodelled: tuple[str, ...] = ()

    def validate(self) -> None:
        if self.fee is None or self.fee < 0:
            raise InvalidProduct(f"{self.id}: purchase price missing")
        if self.billing not in ("one_time", "monthly"):
            raise InvalidProduct(f"{self.id}: unsupported billing {self.billing!r}")
        for i, s in enumerate(self.evaluation):
            s.validate(f"{self.id} evaluation stage {i + 1}")
            if s.target is None:
                raise InvalidProduct(f"{self.id}: evaluation stage {i + 1} has no profit target")
        self.funded.validate(f"{self.id} funded")
        if self.funded.target is not None:
            raise InvalidProduct(f"{self.id}: funded stage cannot have a profit target")
        self.payout.validate(f"{self.id} payout")
        bad = {k: v for k, v in self.rule_status.items() if v not in RULE_STATUS}
        if bad:
            raise InvalidProduct(f"{self.id}: unknown rule-status labels {bad}")

    @property
    def material_unknowns(self) -> tuple[str, ...]:
        return tuple(sorted(k for k, v in self.rule_status.items() if v in ("UNKNOWN", "CONFLICTING")))

    @property
    def stages(self) -> tuple[Stage, ...]:
        return self.evaluation + (self.funded,)


@dataclass(frozen=True)
class TradeModel:
    """Distribution of one trade's NET outcome in R (1 R = the amount risked).

    kind:
      binary    win +win_r with prob p_win, else -loss_r; cost_r is subtracted from every trade
      gauss     normal(mean_r, sd_r) - cost_r, clipped below at -gap_cap_r
      student_t mean_r + sd_r * t(df) scaled to unit variance - cost_r, clipped at -gap_cap_r
      garch     gauss with a persistent daily volatility multiplier (volatility clustering)
      empirical bootstrap from ``samples`` (already net R); ``day_blocks`` keeps whole days together
    """

    name: str
    kind: str = "binary"
    p_win: float = 0.5
    win_r: float = 1.0
    loss_r: float = 1.0
    mean_r: float = 0.0
    sd_r: float = 1.0
    df: float = 4.0
    cost_r: float = 0.0
    gap_cap_r: float = 3.0
    gap_prob: float = 0.0  # binary: probability a losing trade gaps through its stop
    gap_r: float = 2.0  # binary: loss in R when it gaps
    garch_persistence: float = 0.9
    garch_vol_of_vol: float = 0.3
    trades_per_day: int = 1
    stop_after_win: bool = False
    stop_after_losses: int | None = None
    mae_win: float = 1.0  # winners' worst floating loss ~ U(0, mae_win) R before closing
    mfe_loss: float = 1.0  # losers' best floating profit ~ U(0, mfe_loss) * win_r before stopping
    samples: tuple[float, ...] = ()
    sample_days: tuple[int, ...] = ()  # day id for each sample (empirical, for day blocks)
    sample_mae: tuple[float, ...] = ()  # empirical: each trade's worst floating R (<= 0), paired with samples
    sample_mfe: tuple[float, ...] = ()  # empirical: each trade's best floating R (>= 0)
    trade_prob: float = 1.0  # probability a given trade slot produces a trade (opportunity scarcity)
    evidence: str = "SYNTHETIC"  # SYNTHETIC | EMPIRICAL-UNVALIDATED | VALIDATED

    @property
    def expectancy_r(self) -> float:
        if self.kind == "binary":
            loss = (1 - self.gap_prob) * self.loss_r + self.gap_prob * self.gap_r
            return self.p_win * self.win_r - (1 - self.p_win) * loss - self.cost_r
        if self.kind in ("gauss", "student_t", "garch"):
            return self.mean_r - self.cost_r
        if self.kind == "empirical":
            return float(sum(self.samples) / len(self.samples)) if self.samples else 0.0
        raise ValueError(self.kind)


@dataclass(frozen=True)
class RiskPolicy:
    """Risk per trade as a fraction of the account's nominal size, by stage, plus dynamic rules."""

    name: str
    eval_risk: float = 0.005
    funded_risk: float = 0.005
    mode: str = "fixed"  # fixed | buffer_scaled
    buffer_frac: float = 0.25  # buffer_scaled: risk <= buffer_frac * distance to the loss threshold
    cap_to_target: bool = False  # evaluation: never risk more than needed to reach the target on one win
    loss_streak: tuple[int, float] | None = None  # (k, mult): after k consecutive losses, multiply risk
    payout_preserve_mult: float = 1.0  # funded: multiply risk once a payout is requestable-but-waiting
    post_payout_mult: float = 1.0  # funded: multiply risk after each received payout (compounds once)
    daily_stop_r: float | None = None  # self-imposed: stop the day after losing this many R
    daily_lock_dll_frac: float = 0.8  # self-imposed: stop the day before reaching this share of the DLL


@dataclass(frozen=True)
class PayoutPolicy:
    name: str = "earliest_max"
    threshold: float = 0.0  # request only when the requestable amount reaches this
    fraction: float = 1.0  # share of the requestable amount withdrawn
    stop_while_pending: bool = True
    retire_after: int | None = None  # operator retires the account after this many paid payouts
    keep_room: float = 0.25  # never withdraw below floor + keep_room x max-loss allowance (only binds when the
    # floor has trailed above the start, e.g. FTMO Instant whose trail does not reset on a Reward)


@dataclass(frozen=True)
class BusinessPolicy:
    name: str = "single_sequential"
    budget: float = 1000.0  # in the product currency
    slots: int = 1  # accounts held in parallel
    max_purchases: int | None = None
    reinvest: bool = True  # received payouts can fund new purchases
    stop_below_cash: float = 0.0  # do not buy if cash after the purchase would fall below this
    correlation: float = 1.0  # probability a slot's trade is the shared signal (1 = identical trades)
    payout_denial_prob: float = 0.0  # requested payout rejected (account closed, nothing paid)
    payout_delay_days: int = 0  # extra delay beyond the firm's processing time
    horizon_days: int = 252  # trading days simulated
    checkpoints: Sequence[int] = (63, 126, 252)  # ~90 / 180 / 365 calendar days


@dataclass(frozen=True)
class Scenario:
    product: Product
    trades: TradeModel
    risk: RiskPolicy
    payout: PayoutPolicy
    business: BusinessPolicy
    n_paths: int = 20_000
    seed: int = 20261014
    log_paths: int = 0  # how many paths keep a full event ledger
