"""Measurable conditioners — and an explicit register of what is not.

A condition here is a **boolean time series aligned to the bars**, stating
whether something observable held at each bar. It is never a claim about
why a move happened. `forecast_regime_conditional` turns one into a scored
conditional distribution, and the condition's reliability is then whatever
the scoring says it is.

**The rule this module enforces: nothing enters forecasting unless it is
measurable from data the platform actually holds.** That rule only means
something if it can refuse, so the things it refuses are named in
`UNOBSERVABLE` with the reason, and `require_observable` raises on them.
A condition that cannot be computed is not a gap in the roadmap; it is a
claim that must not be made.

**What the data supports** (established by querying the vendor, not
assumed — see `docs/evidence/m103/`):

| Input | Status | Why |
|---|---|---|
| OHLC, daily and intraday to 1m | observable | returned by `/candles` |
| Volume | observable *for some instruments* | absent on FX spot, present on crypto, metals, equities |
| Cross-market state | observable | several symbols aligned on date |
| Aggressor / order flow | **not observable** | no trades endpoint exists |
| Order-book depth, liquidity | **not observable** | no depth endpoint exists |
| Retail / institutional / market-maker labels | **not observable** | no data source identifies a counterparty |

Every condition below is strictly causal: the value at index `i` uses
`bars[:i+1]` and nothing later. Where there is not enough history the
condition is `False`, never `True` by default — an unknown condition must
not fire a forecast.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.forecast.models import ForecastInvariantError

LOOKBACK = 60
"""[RESEARCH DEFAULT — UNVALIDATED] Window for every trailing comparison in
this module. One number, used everywhere, disclosed as a round one and
never searched over. Conditions compare against the trailing **median** of
their own window, which needs no threshold of its own: the median splits
the window in half by construction, so a condition fires about half the
time by definition and its lift cannot come from a tuned cut-point."""

SHORT_WINDOW = 5
"""[RESEARCH DEFAULT — UNVALIDATED] The "recent" window compared against
the trailing `LOOKBACK` median."""

RUN_LENGTH = 3
"""[RESEARCH DEFAULT — UNVALIDATED] Consecutive same-sign bars that
constitute a run, for `momentum_continuation`."""


UNOBSERVABLE: dict[str, str] = {
    "aggressor_flow": (
        "requires trade-level maker/taker side. The vendor exposes no trades "
        "endpoint (/trades, /ticks and /quotes all return HTTP 404), so no "
        "aggressor can be identified for any instrument."
    ),
    "liquidity_vacuum": (
        "requires order-book depth to establish that resting liquidity was "
        "absent. The vendor exposes no depth endpoint (/depth, /book return "
        "HTTP 404). A wide bar is evidence of a large move, not of thin depth, "
        "and treating range as a liquidity measure asserts the mechanism it "
        "claims to observe."
    ),
    "liquidity_conditions": (
        "same absence of depth data. Spread, book imbalance and resting size "
        "are all unobservable from OHLC."
    ),
    "retail_positioning": (
        "no data source identifies a counterparty as retail. The label is an "
        "interpretation of flow the platform cannot see."
    ),
    "institutional_positioning": (
        "same. COT reports cover a handful of futures markets on a weekly lag "
        "and classify reporting obligations, not participant type; they cannot "
        "be extended to spot FX or crypto."
    ),
    "market_maker_positioning": (
        "no data source identifies a market maker. Inferring one from quote "
        "behaviour requires quote data the platform does not have."
    ),
    "smart_money_flow": (
        "not a measurement. There is no observation that distinguishes 'smart' "
        "flow from any other flow at the time it occurs."
    ),
}
"""Conditions the platform must not forecast on, and why.

Each entry names a real absence of data, verified against the vendor rather
than assumed. An entry leaves this register when a data source arrives that
makes it measurable — never because it would be convenient.
"""


def require_observable(name: str) -> None:
    """Raise if `name` is a known-unobservable condition.

    Call this at the boundary where a condition name enters forecasting.
    The point is that the refusal is executable: a register in a document
    is a note, and a register that raises is a rule.
    """
    reason = UNOBSERVABLE.get(name)
    if reason is not None:
        raise ForecastInvariantError(
            f"{name!r} is not observable from the data this platform holds: {reason}"
        )


@dataclass(frozen=True, slots=True)
class OhlcBar:
    """One dated bar. `volume` is `None` wherever the vendor does not
    supply it — FX spot has no consolidated volume, and a zero would be a
    fabricated observation."""

    date: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal | None = None


def _median(values: Sequence[Decimal]) -> Decimal:
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / Decimal(2)


def _check(bars: Sequence[OhlcBar]) -> None:
    if any(b.close <= 0 or b.high < b.low for b in bars):
        raise ForecastInvariantError(
            "bars must have positive closes and high >= low; a malformed bar "
            "would silently produce a condition nobody can interpret"
        )


def _true_range_bps(bars: Sequence[OhlcBar]) -> list[Decimal]:
    """Bar range as basis points of the close, so it compares across
    instruments priced at 1.03 and at 94,000."""
    return [(b.high - b.low) / b.close * Decimal(10_000) for b in bars]


def _above_trailing_median(
    series: Sequence[Decimal], *, short: int, lookback: int
) -> tuple[bool, ...]:
    """`True` where the mean of the last `short` values exceeds the median
    of the preceding `lookback` values. Strictly causal, and `False`
    wherever there is not enough history."""
    out: list[bool] = []
    for i in range(len(series)):
        if i + 1 < short + lookback:
            out.append(False)
            continue
        recent = series[i + 1 - short : i + 1]
        window = series[i + 1 - short - lookback : i + 1 - short]
        recent_mean = sum(recent, Decimal(0)) / Decimal(len(recent))
        out.append(recent_mean > _median(window))
    return tuple(out)


def volatility_expansion(
    bars: Sequence[OhlcBar], *, short: int = SHORT_WINDOW, lookback: int = LOOKBACK
) -> tuple[bool, ...]:
    """Recent true range above its own trailing median."""
    _check(bars)
    return _above_trailing_median(_true_range_bps(bars), short=short, lookback=lookback)


def volatility_compression(
    bars: Sequence[OhlcBar], *, short: int = SHORT_WINDOW, lookback: int = LOOKBACK
) -> tuple[bool, ...]:
    """The complement of `volatility_expansion`, with the same history
    requirement — so the two are exclusive but never both `True` on a bar
    that has too little history for either."""
    _check(bars)
    tr = _true_range_bps(bars)
    expanded = _above_trailing_median(tr, short=short, lookback=lookback)
    enough = [i + 1 >= short + lookback for i in range(len(bars))]
    return tuple(e and not x for e, x in zip(enough, expanded, strict=True))


def trend_expansion(
    bars: Sequence[OhlcBar], *, short: int = SHORT_WINDOW, lookback: int = LOOKBACK
) -> tuple[bool, ...]:
    """Directional travel over `short` bars large relative to its own
    trailing median — the market is covering ground, either way."""
    _check(bars)
    travel: list[Decimal] = []
    for i in range(len(bars)):
        if i < short:
            travel.append(Decimal(0))
            continue
        move = bars[i].close - bars[i - short].close
        travel.append(abs(move) / bars[i - short].close * Decimal(10_000))
    return _above_trailing_median(travel, short=1, lookback=lookback)


def trend_exhaustion(
    bars: Sequence[OhlcBar], *, short: int = SHORT_WINDOW, lookback: int = LOOKBACK
) -> tuple[bool, ...]:
    """A trend that has expanded and is now losing range.

    Expansion of travel with contraction of range: the market has moved,
    and the bars carrying it are getting smaller. Stated as the conjunction
    of two measured conditions rather than as a pattern name, so what it
    means is exactly what it computes.
    """
    _check(bars)
    expanded = trend_expansion(bars, short=short, lookback=lookback)
    quiet = volatility_compression(bars, short=short, lookback=lookback)
    return tuple(a and b for a, b in zip(expanded, quiet, strict=True))


def momentum_continuation(
    bars: Sequence[OhlcBar], *, run_length: int = RUN_LENGTH
) -> tuple[bool, ...]:
    """`run_length` consecutive closes in the same direction."""
    _check(bars)
    if run_length < 2:
        raise ForecastInvariantError("run_length must be at least 2")
    out: list[bool] = []
    for i in range(len(bars)):
        if i < run_length:
            out.append(False)
            continue
        moves = [
            bars[j].close - bars[j - 1].close for j in range(i - run_length + 1, i + 1)
        ]
        out.append(all(m > 0 for m in moves) or all(m < 0 for m in moves))
    return tuple(out)


def mean_reversion_stretch(
    bars: Sequence[OhlcBar], *, lookback: int = LOOKBACK
) -> tuple[bool, ...]:
    """Close at the extreme of its own trailing range.

    "Stretch", not "reversion": the name states what is observed, and
    whether anything reverts is what the scoring is for.
    """
    _check(bars)
    out: list[bool] = []
    for i in range(len(bars)):
        if i + 1 < lookback:
            out.append(False)
            continue
        window = [b.close for b in bars[i + 1 - lookback : i + 1]]
        out.append(bars[i].close >= max(window) or bars[i].close <= min(window))
    return tuple(out)


def activity_expansion(
    bars: Sequence[OhlcBar], *, short: int = SHORT_WINDOW, lookback: int = LOOKBACK
) -> tuple[bool, ...] | None:
    """Recent volume above its trailing median, or `None` where the
    instrument has no volume at all.

    **Returns `None` rather than `False` for FX spot.** `False` would read
    as "activity was not expanding", which is a measurement nobody made.
    The absence of the input and the absence of the condition are different
    facts and the caller has to handle them differently.
    """
    _check(bars)
    if any(b.volume is None for b in bars):
        return None
    volumes = [b.volume for b in bars if b.volume is not None]
    return _above_trailing_median(volumes, short=short, lookback=lookback)


def participation_collapse(
    bars: Sequence[OhlcBar], *, short: int = SHORT_WINDOW, lookback: int = LOOKBACK
) -> tuple[bool, ...] | None:
    """Recent volume **below** its trailing median — participation draining
    away. `None` where the instrument has no volume, for the same reason
    `activity_expansion` returns `None`."""
    _check(bars)
    if any(b.volume is None for b in bars):
        return None
    volumes = [b.volume for b in bars if b.volume is not None]
    surging = _above_trailing_median(volumes, short=short, lookback=lookback)
    enough = [i + 1 >= short + lookback for i in range(len(bars))]
    return tuple(e and not x for e, x in zip(enough, surging, strict=True))


def volume_shock(
    bars: Sequence[OhlcBar], *, lookback: int = LOOKBACK
) -> tuple[bool, ...] | None:
    """Volume above every one of the preceding `lookback` bars.

    A trailing **maximum** rather than a multiple of the average: "more than
    it has been in three months" needs no coefficient, where "2.5x the
    20-day average" has two numbers somebody chose. `None` without volume.
    """
    _check(bars)
    if any(b.volume is None for b in bars):
        return None
    volumes = [b.volume for b in bars if b.volume is not None]
    out: list[bool] = []
    for i in range(len(volumes)):
        if i < lookback:
            out.append(False)
            continue
        out.append(volumes[i] > max(volumes[i - lookback : i]))
    return tuple(out)


def regime_transition(
    bars: Sequence[OhlcBar], *, short: int = SHORT_WINDOW, lookback: int = LOOKBACK
) -> tuple[bool, ...]:
    """The volatility regime changed sides on this bar.

    Measures the *transition* rather than the level. A regime that has held
    for months and a regime entered yesterday are different observations,
    and every other condition here reports only the level.
    """
    _check(bars)
    expanded = volatility_expansion(bars, short=short, lookback=lookback)
    settled = [i + 1 >= short + lookback for i in range(len(bars))]
    out = [False]
    for i in range(1, len(bars)):
        out.append(settled[i] and settled[i - 1] and expanded[i] != expanded[i - 1])
    return tuple(out)


def cross_market_confirmation(
    bars: Sequence[OhlcBar],
    reference: Sequence[OhlcBar],
    *,
    short: int = SHORT_WINDOW,
) -> tuple[bool, ...]:
    """Both this instrument and a reference moved the same way over `short`
    bars.

    **Alignment is by date, not by index.** Two instruments trade on
    different calendars — crypto has weekends, FX does not — so zipping
    them positionally silently compares Monday against Saturday. Bars whose
    date has no counterpart in the reference are `False`: not confirmed,
    because nothing was observed to confirm them.
    """
    _check(bars)
    _check(reference)
    ref_close = {b.date: b.close for b in reference}
    out: list[bool] = []
    for i in range(len(bars)):
        if i < short:
            out.append(False)
            continue
        here = bars[i].close - bars[i - short].close
        then = ref_close.get(bars[i].date)
        prior = ref_close.get(bars[i - short].date)
        if then is None or prior is None:
            out.append(False)
            continue
        there = then - prior
        out.append((here > 0 and there > 0) or (here < 0 and there < 0))
    return tuple(out)


OBSERVABLE_CONDITIONS: dict[str, str] = {
    "volatility_expansion": "recent true range above its trailing median",
    "volatility_compression": "recent true range below its trailing median",
    "trend_expansion": "directional travel large against its trailing median",
    "trend_exhaustion": "trend expansion together with range contraction",
    "momentum_continuation": f"{RUN_LENGTH} consecutive closes the same way",
    "mean_reversion_stretch": "close at the extreme of its trailing range",
    "activity_expansion": "volume above its trailing median (volume-bearing instruments only)",
    "participation_collapse": "volume below its trailing median (volume-bearing instruments only)",
    "volume_shock": "volume above every bar in the trailing window (volume-bearing instruments only)",
    "regime_transition": "the volatility regime changed sides on this bar",
    "cross_market_confirmation": "this instrument and a reference moved the same way, aligned by date",
}
"""The conditions that survive the observability audit, with what each one
measures. Anything not in this register and not in `UNOBSERVABLE` has not
been assessed and must not be forecast on either."""
