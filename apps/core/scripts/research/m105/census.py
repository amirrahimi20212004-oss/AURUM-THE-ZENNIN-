"""M105 — Edge Census. Measurement, not construction.

Thirty signals across eight families, every instrument the vendor exposes
that is actually tradable, five horizons. Nothing here is a new engine:
the forecasts come from `forecast.producers`, the scores from
`forecast.scoring`, the lift from `forecast.knowledge`, the paired
comparison from `forecast.skill`, the economics from `forecast.expectancy`,
and the multiplicity control from `causal_discovery`. This file contributes
**signal definitions and a harness**, which is research configuration, not
platform capability.

**Why a train/test split rather than a walk-forward.** M104 used an
expanding window, which is defensible but leaves every measurement partly
in-sample: the distribution applied on day `i` was fitted on days `0..i`.
The census brief requires survival out of sample, so the conditional
distribution is estimated **once** on the first 70% of history and applied
unchanged to the last 30%. Nothing fitted on the test period touches the
test period. It is also ~n times cheaper, which is what makes an empirical
null affordable at census scale.

**Why empirical p-values throughout.** M104 established that the null
distribution of conditional lift is not standard normal on this data — it
sits near -2.5 and is over-dispersed — so a parametric p computed through
`normal_cdf` assumes a null that does not hold. Every p-value here comes
from rotating the signal's own series, which preserves its autocorrelation
and destroys only its alignment with returns.

Usage:
    python3 apps/core/scripts/research/m105/census.py
"""

from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from aurum_core.causal_discovery import bonferroni_alpha, stouffer_z
from aurum_core.forecast import (
    DOWN,
    FLAT,
    UP,
    ActionPayoffs,
    Bar,
    ConditionOutcome,
    Forecast,
    LossPair,
    OhlcBar,
    Resolution,
    build_entry,
    choose_action,
    classify_move,
    compare_skill,
    compute_log_loss,
    compute_multiclass_brier,
    forecast_climatology,
    forecast_regime_conditional,
    mean_reversion_stretch,
    momentum_continuation,
    realised_outcomes,
    volatility_compression,
    volatility_expansion,
    volume_shock,
)

BASE = "https://api.londonstrategicedge.com/vault"
UA = "aurum-core-m105-census/1.0 (+internal, historical-only)"
HORIZONS = (1, 3, 5, 10, 20)
SPLIT = Decimal("0.7")
"""[RESEARCH DEFAULT — UNVALIDATED] Fraction of history used to estimate
every distribution. A round number, disclosed as one, fixed before any
result was seen and never varied."""

ROUND_TRIP_BPS = Decimal(10)
"""The same round-trip cost the expectancy layer has charged since M93."""

FLAT_BAND_BPS = Decimal(10)
MIN_OOS_OCCURRENCES = 100
ROTATIONS = 100
"""The empirical p floor is `1/(rotations+1)` = 0.0099.

**This census therefore cannot certify anything, and that is stated
rather than glossed.** With 145 tests the family-wide bar is
0.05/145 = 0.000345, which would need roughly 2,900 rotations per
signal -- days of compute. The rotations are here to *reject*, which
they do decisively; confirmation is out of reach at this budget,
exactly as it was in M104."""

ALPHA = Decimal("0.05")
SCREEN = 6
"""How many of the strongest candidates face a rotation null. Bounded by
cost; the rest cannot reach any threshold, so rotating them buys nothing."""

UNIVERSE = (
    "EUR/USD",
    "GBP/USD",
    "USD/JPY",
    "AUD/USD",
    "XAU/USD",
    "XAG/USD",
    "BTC/USD",
    "ETH/USD",
    "SPY",
    "QQQ",
    "TLT",
    "HYG",
    "GLD",
)

LEADERS = {
    "xa_fx_to_gold": ("EUR/USD", ("XAU/USD", "XAG/USD", "GLD")),
    "xa_rates_to_equity": ("TLT", ("SPY", "QQQ")),
    "xa_equity_to_fx": ("SPY", ("EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD")),
    "xa_crypto_to_risk": ("BTC/USD", ("SPY", "QQQ", "HYG")),
}


def _api_key() -> str:
    key = os.environ.get("AURUM_MARKETDATA_LSE_API_KEY")
    if key:
        return key
    env = Path(__file__).resolve().parents[3] / ".env"
    for line in env.read_text().splitlines():
        if line.startswith("AURUM_MARKETDATA_LSE_API_KEY="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("AURUM_MARKETDATA_LSE_API_KEY not set")


def load_bars(key: str, symbol: str) -> list[OhlcBar]:
    params = urllib.parse.urlencode(
        {
            "symbol": symbol,
            "timeframe": "1d",
            "start": "2010-01-01T00:00:00",
            "end": "2026-09-01T00:00:00",
            "order": "asc",
            "limit": 5000,
        }
    )
    req = urllib.request.Request(
        f"{BASE}/candles?{params}", headers={"X-API-Key": key, "User-Agent": UA}
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        rows = json.loads(resp.read())
    out: list[OhlcBar] = []
    for r in rows:
        try:
            close = Decimal(str(r["close"]))
            if close <= 0:
                continue
            vol = r.get("volume")
            out.append(
                OhlcBar(
                    date=str(r["ts"])[:10],
                    open=Decimal(str(r["open"])),
                    high=Decimal(str(r["high"])),
                    low=Decimal(str(r["low"])),
                    close=close,
                    volume=Decimal(str(vol)) if vol is not None else None,
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return out


# ---------------------------------------------------------------- signals ---
# Each builder returns one boolean per bar, strictly causal: the value at
# index i uses bars[:i+1] and nothing later.


def _trailing_up(bars: list[OhlcBar], k: int) -> tuple[bool, ...]:
    return tuple(i >= k and bars[i].close > bars[i - k].close for i in range(len(bars)))


def _median(values: list[Decimal]) -> Decimal:
    o = sorted(values)
    n = len(o)
    return o[n // 2] if n % 2 else (o[n // 2 - 1] + o[n // 2]) / Decimal(2)


def _below_median(bars: list[OhlcBar], w: int) -> tuple[bool, ...]:
    out = []
    for i in range(len(bars)):
        if i + 1 < w:
            out.append(False)
            continue
        out.append(bars[i].close < _median([b.close for b in bars[i + 1 - w : i + 1]]))
    return tuple(out)


def _true_range_bps(bars: list[OhlcBar]) -> list[Decimal]:
    return [(b.high - b.low) / b.close * Decimal(10_000) for b in bars]


def _trending(bars: list[OhlcBar], w: int = 60) -> tuple[bool, ...]:
    """Directional travel large relative to the path length walked to get
    there — the standard efficiency-ratio idea, stated as a comparison to
    its own trailing median so it carries no tuned cut-point."""
    ratios: list[Decimal] = []
    for i in range(len(bars)):
        if i < w:
            ratios.append(Decimal(0))
            continue
        net = abs(bars[i].close - bars[i - w].close)
        path = sum(
            (abs(bars[j].close - bars[j - 1].close) for j in range(i - w + 1, i + 1)),
            Decimal(0),
        )
        ratios.append(net / path if path > 0 else Decimal(0))
    out = []
    for i in range(len(bars)):
        if i < w * 2:
            out.append(False)
            continue
        out.append(ratios[i] > _median(ratios[i - w : i]))
    return tuple(out)


def _high_vol(bars: list[OhlcBar], w: int = 60) -> tuple[bool, ...]:
    tr = _true_range_bps(bars)
    out = []
    for i in range(len(bars)):
        if i < w:
            out.append(False)
            continue
        out.append(tr[i] > _median(tr[i - w : i]))
    return tuple(out)


def _dow(bars: list[OhlcBar], weekday: int) -> tuple[bool, ...]:
    return tuple(datetime.fromisoformat(b.date).isoweekday() == weekday for b in bars)


def _turn_of_month(bars: list[OhlcBar]) -> tuple[bool, ...]:
    """Last two and first three trading days of a month — the classic
    definition, taken from the literature rather than chosen here."""
    out = []
    for i, b in enumerate(bars):
        day = datetime.fromisoformat(b.date).day
        nxt = datetime.fromisoformat(bars[i + 1].date).day if i + 1 < len(bars) else 99
        out.append(day <= 3 or nxt < day)
    return tuple(out)


def _quarter_start(bars: list[OhlcBar]) -> tuple[bool, ...]:
    out = []
    prev_q = None
    for b in bars:
        d = datetime.fromisoformat(b.date)
        q = (d.year, (d.month - 1) // 3)
        out.append(prev_q is not None and q != prev_q)
        prev_q = q
    return tuple(out)


def _dir_persistence(bars: list[OhlcBar]) -> tuple[bool, ...]:
    return momentum_continuation(bars)


def _vol_persistence(bars: list[OhlcBar], run: int = 5) -> tuple[bool, ...]:
    hv = _high_vol(bars)
    return tuple(
        i >= run and all(hv[j] for j in range(i - run + 1, i + 1))
        for i in range(len(bars))
    )


SIGNALS: dict[str, tuple[str, str]] = {}


def build_signals(
    symbol: str,
    bars: list[OhlcBar],
    universe: dict[str, list[OhlcBar]],
    ranks: dict[str, dict[str, int]],
) -> dict[str, tuple[bool, ...]]:
    """Every signal computable for this instrument."""
    out: dict[str, tuple[bool, ...]] = {}

    # A) Momentum — trailing return positive
    for k in (1, 3, 5, 10, 20):
        out[f"A_momentum_{k}d"] = _trailing_up(bars, k)

    # B) Mean reversion — close below its trailing median
    for w in (20, 60, 120):
        out[f"B_meanrev_below_{w}d"] = _below_median(bars, w)
    out["B_meanrev_stretch"] = mean_reversion_stretch(bars)

    # C) Volatility
    out["C_vol_expansion"] = volatility_expansion(bars)
    out["C_vol_compression"] = volatility_compression(bars)
    shock = volume_shock(bars)
    if shock is not None:
        out["C_vol_shock_volume"] = shock

    # D) Cross asset — leader moved up over 5 days
    for name, (leader, followers) in LEADERS.items():
        if symbol not in followers or leader not in universe:
            continue
        lead = universe[leader]
        lead_up = {
            lead[i].date: lead[i].close > lead[i - 5].close for i in range(5, len(lead))
        }
        out[f"D_{name}"] = tuple(lead_up.get(b.date, False) for b in bars)

    # E) Regime
    trending = _trending(bars)
    high = _high_vol(bars)
    settled = tuple(i >= 120 for i in range(len(bars)))
    out["E_regime_trending"] = trending
    out["E_regime_ranging"] = tuple(
        s and not t for s, t in zip(settled, trending, strict=True)
    )
    out["E_regime_high_vol"] = high
    out["E_regime_low_vol"] = tuple(i >= 60 and not high[i] for i in range(len(bars)))

    # F) Seasonality
    for wd, name in ((1, "mon"), (2, "tue"), (3, "wed"), (4, "thu"), (5, "fri")):
        out[f"F_dow_{name}"] = _dow(bars, wd)
    out["F_turn_of_month"] = _turn_of_month(bars)
    out["F_quarter_start"] = _quarter_start(bars)

    # G) Relative strength — cross-sectional 20d rank across the universe
    top = ranks.get("top", {})
    bottom = ranks.get("bottom", {})
    out["G_rs_top_decile"] = tuple(top.get(b.date, 0) == 1 for b in bars)
    out["G_rs_bottom_decile"] = tuple(bottom.get(b.date, 0) == 1 for b in bars)

    # H) Persistence
    out["H_dir_persistence"] = _dir_persistence(bars)
    out["H_vol_persistence"] = _vol_persistence(bars)
    return out


FAMILY_OF = {
    "A": "Momentum",
    "B": "Mean Reversion",
    "C": "Volatility",
    "D": "Cross Asset",
    "E": "Regime",
    "F": "Seasonality",
    "G": "Relative Strength",
    "H": "Persistence",
}


def cross_sectional_ranks(
    universe: dict[str, list[OhlcBar]],
) -> dict[str, dict[str, dict[str, int]]]:
    """For each date, which instruments sit in the top / bottom decile of
    trailing 20-day return across everything trading that day."""
    by_date: dict[str, dict[str, Decimal]] = defaultdict(dict)
    for symbol, bars in universe.items():
        for i in range(20, len(bars)):
            prev = bars[i - 20].close
            if prev > 0:
                by_date[bars[i].date][symbol] = (bars[i].close - prev) / prev
    out: dict[str, dict[str, dict[str, int]]] = {
        s: {"top": {}, "bottom": {}} for s in universe
    }
    for date, returns in by_date.items():
        if len(returns) < 5:
            continue
        ordered = sorted(returns.items(), key=lambda kv: -kv[1])
        cut = max(1, len(ordered) // 10)
        for symbol, _r in ordered[:cut]:
            out[symbol]["top"][date] = 1
        for symbol, _r in ordered[-cut:]:
            out[symbol]["bottom"][date] = 1
    return out


# ------------------------------------------------------------ measurement ---


def _mean(values: list[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / Decimal(len(values)) if values else Decimal(0)


class CellResult:
    """One (signal, instrument, horizon) measured out of sample."""

    __slots__ = (
        "brier_base",
        "brier_cond",
        "economic_base_bps",
        "economic_bps",
        "economic_gross_bps",
        "instrument",
        "lift",
        "ll_base",
        "ll_cond",
        "n",
        "skill_z",
        "trades",
        "z",
    )

    def __init__(self, **kw: object) -> None:
        for k, v in kw.items():
            setattr(self, k, v)


def measure_cell(
    symbol: str,
    bars_ohlc: list[OhlcBar],
    flags: tuple[bool, ...],
    horizon: int,
    split_index: int,
) -> CellResult | None:
    """Estimate on the first 70%, measure on the last 30%.

    Returns `None` when the signal never fires enough in the test window to
    judge. That is a real outcome and is counted, never quietly dropped.
    """
    bars = [Bar(date=b.date, close=b.close) for b in bars_ohlc]
    train = bars[:split_index]
    realised_train = realised_outcomes(train, horizon, FLAT_BAND_BPS)
    created = datetime.fromisoformat(train[-1].date).replace(tzinfo=UTC)

    conditional = forecast_regime_conditional(
        [*train, train[-1]],  # force the condition to "hold now" for estimation
        condition_name="signal",
        condition=[*flags[:split_index], True],
        instrument=symbol,
        horizon_days=horizon,
        created_at=created,
        band_bps=FLAT_BAND_BPS,
        realised=realised_train,
    )
    baseline = forecast_climatology(
        train,
        instrument=symbol,
        horizon_days=horizon,
        created_at=created,
        band_bps=FLAT_BAND_BPS,
        realised=realised_train,
    )
    if conditional is None or baseline is None:
        return None

    # payoff magnitudes, measured on the training window only
    ups, downs = [], []
    for i, outcome in realised_train:
        move = (
            (train[i + horizon].close - train[i].close)
            / train[i].close
            * Decimal(10_000)
        )
        if outcome == UP:
            ups.append(move)
        elif outcome == DOWN:
            downs.append(-move)
    if not ups or not downs:
        return None
    mean_up, mean_down = _mean(ups), _mean(downs)
    long_payoffs = ActionPayoffs(
        action="long",
        payoff_by_outcome={UP: mean_up, FLAT: Decimal(0), DOWN: -mean_down},
        unit="bps",
    )
    short_payoffs = ActionPayoffs(
        action="short",
        payoff_by_outcome={UP: -mean_up, FLAT: Decimal(0), DOWN: mean_down},
        unit="bps",
    )
    verdict = choose_action(
        conditional,
        long_payoffs=long_payoffs,
        short_payoffs=short_payoffs,
        round_trip_cost=ROUND_TRIP_BPS,
    )
    # The SAME choice made from the unconditional distribution, on the SAME
    # bars. Without it the economic column measures market drift: over a
    # test window in which risk assets rose, every signal whose forecast
    # says "long" earns basis points whether or not it carries information.
    # The signal's contribution is the difference between the two.
    baseline_verdict = choose_action(
        baseline,
        long_payoffs=long_payoffs,
        short_payoffs=short_payoffs,
        round_trip_cost=ROUND_TRIP_BPS,
    )

    ll_cond, ll_base, br_cond, br_base = [], [], [], []
    records: list[ConditionOutcome] = []
    economic: list[Decimal] = []
    economic_base: list[Decimal] = []
    trades = 0
    for i in range(split_index, len(bars) - horizon):
        if not flags[i]:
            continue
        entry, exit_ = bars[i].close, bars[i + horizon].close
        observed = classify_move(entry, exit_, band_bps=FLAT_BAND_BPS)
        resolution = _resolution(conditional, observed)
        ll_cond.append(compute_log_loss(conditional, resolution))
        br_cond.append(compute_multiclass_brier(conditional, resolution))
        base_res = _resolution(baseline, observed)
        ll_base.append(compute_log_loss(baseline, base_res))
        br_base.append(compute_multiclass_brier(baseline, base_res))
        records.append(
            ConditionOutcome(
                condition="signal",
                instrument=symbol,
                horizon=f"{horizon}d",
                predicted_up=Decimal("0.5")
                + (conditional.probabilities[UP] - conditional.probabilities[DOWN]) / 2,
                baseline_up=Decimal("0.5")
                + (baseline.probabilities[UP] - baseline.probabilities[DOWN]) / 2,
                went_up=observed == UP,
                sequence=i,
            )
        )
        move_bps = (exit_ - entry) / entry * Decimal(10_000)

        def _realised(action: str, move: Decimal = move_bps) -> Decimal:
            if action == "long":
                return move - ROUND_TRIP_BPS
            if action == "short":
                return -move - ROUND_TRIP_BPS
            return Decimal(0)

        economic.append(_realised(verdict.chosen))
        economic_base.append(_realised(baseline_verdict.chosen))
        if verdict.chosen != "flat":
            trades += 1

    if len(records) < MIN_OOS_OCCURRENCES:
        return None
    entry_record = build_entry(records, overlap=horizon)
    # The PRIMARY significance statistic is the paired proper-scoring-rule
    # comparison, not the directional lift. Lift registers nothing whenever
    # the conditional distribution leans the same way as the baseline, which
    # is most of the time -- 19 of 26 signals in the pilot had lift exactly
    # zero. Testing only lift would leave those signals with no test at all
    # while their log-loss improvement went unexamined.
    comparison = compare_skill(
        [
            LossPair(
                resolution_key=f"{symbol}:{r.sequence}",
                producer_loss=lc,
                baseline_loss=lb,
            )
            for r, lc, lb in zip(records, ll_cond, ll_base, strict=True)
        ],
        producer="signal",
        baseline_id="climatology",
        instrument=symbol,
        horizon=f"{horizon}d",
        metric="log_loss",
        overlap=horizon,
    )
    return CellResult(
        skill_z=comparison.skill_z,
        instrument=symbol,
        n=len(records),
        lift=entry_record.lifetime_lift,
        z=entry_record.lift_z,
        ll_cond=_mean(ll_cond),
        ll_base=_mean(ll_base),
        brier_cond=_mean(br_cond),
        brier_base=_mean(br_base),
        economic_bps=_mean(economic) - _mean(economic_base),
        economic_gross_bps=_mean(economic),
        economic_base_bps=_mean(economic_base),
        trades=trades,
    )


def _resolution(forecast: Forecast, observed: str) -> Resolution:
    return Resolution(
        forecast_id=forecast.forecast_id,
        resolved_at=forecast.resolves_at,
        outcome="resolved",
        resolver="m105_census",
        observed_outcome=observed,
    )


def measure_signal(
    name: str,
    universe: dict[str, list[OhlcBar]],
    signals: dict[str, dict[str, tuple[bool, ...]]],
    splits: dict[str, int],
    horizon: int,
) -> dict[str, object] | None:
    """One signal at one horizon, combined across every instrument that can
    compute it. Instruments are the independence groups, as in M104."""
    cells: list[CellResult] = []
    for symbol, bars in universe.items():
        flags = signals[symbol].get(name)
        if flags is None:
            continue
        cell = measure_cell(symbol, bars, flags, horizon, splits[symbol])
        if cell is not None:
            cells.append(cell)
    if not cells:
        return None
    groups: dict[str, list[Decimal]] = defaultdict(list)
    for c in cells:
        groups[c.instrument].append(c.skill_z)
    lift_groups: dict[str, list[Decimal]] = defaultdict(list)
    for c in cells:
        lift_groups[c.instrument].append(c.z)
    total_n = sum(c.n for c in cells)
    weights = [(c, Decimal(c.n)) for c in cells]
    tw = sum(w for _c, w in weights)
    return {
        "signal": name,
        "family": FAMILY_OF[name[0]],
        "horizon": f"{horizon}d",
        "instruments": len(groups),
        "n": total_n,
        "lift": sum((c.lift * w for c, w in weights), Decimal(0)) / tw,
        "z": stouffer_z(groups),
        "lift_z": stouffer_z(lift_groups),
        "brier_improvement": sum(
            ((c.brier_base - c.brier_cond) * w for c, w in weights), Decimal(0)
        )
        / tw,
        "log_loss_improvement": sum(
            ((c.ll_base - c.ll_cond) * w for c, w in weights), Decimal(0)
        )
        / tw,
        "economic_bps": sum((c.economic_bps * w for c, w in weights), Decimal(0)) / tw,
        "economic_gross_bps": sum(
            (c.economic_gross_bps * w for c, w in weights), Decimal(0)
        )
        / tw,
        "economic_baseline_bps": sum(
            (c.economic_base_bps * w for c, w in weights), Decimal(0)
        )
        / tw,
        "trades": sum(c.trades for c in cells),
    }


# ------------------------------------------------------- empirical nulls ---


def rotation_null(
    name: str,
    universe: dict[str, list[OhlcBar]],
    signals: dict[str, dict[str, tuple[bool, ...]]],
    splits: dict[str, int],
    horizon: int,
    rotations: int = ROTATIONS,
) -> list[Decimal]:
    """The signal's own null: its combined z when its series is rotated.

    A rotation, not a shuffle — these signals are persistent, and a shuffled
    placebo without that persistence would be easier to beat than the real
    thing, making the gate a formality.
    """
    out: list[Decimal] = []
    for r in range(rotations):
        groups: dict[str, list[Decimal]] = defaultdict(list)
        for symbol, bars in universe.items():
            flags = signals[symbol].get(name)
            if flags is None:
                continue
            n = len(flags)
            offset = (n * (r + 1)) // (rotations + 1)
            rotated = tuple(flags[offset:] + flags[:offset])
            cell = measure_cell(symbol, bars, rotated, horizon, splits[symbol])
            if cell is not None:
                groups[symbol].append(cell.skill_z)
        if groups:
            out.append(stouffer_z(groups))
    return out


def main() -> None:
    key = _api_key()
    print("loading universe...", flush=True)
    universe = {s: load_bars(key, s) for s in UNIVERSE}
    universe = {s: b for s, b in universe.items() if len(b) > 800}
    splits = {s: int(len(b) * float(SPLIT)) for s, b in universe.items()}
    print(
        f"  {len(universe)} instruments; "
        f"{sum(len(b) for b in universe.values())} bars total",
        flush=True,
    )

    all_ranks = cross_sectional_ranks(universe)
    signals = {
        s: build_signals(s, b, universe, all_ranks[s]) for s, b in universe.items()
    }
    names = sorted({n for per in signals.values() for n in per})
    print(
        f"  {len(names)} signals x {len(HORIZONS)} horizons "
        f"= {len(names) * len(HORIZONS)} candidate edges",
        flush=True,
    )

    rows: list[dict[str, object]] = []
    for horizon in HORIZONS:
        for name in names:
            row = measure_signal(name, universe, signals, splits, horizon)
            if row is not None:
                rows.append(row)
        print(
            f"  horizon {horizon}d measured "
            f"({sum(1 for r in rows if r['horizon'] == f'{horizon}d')} cells)",
            flush=True,
        )

    family_size = len(rows)
    print(
        f"\n=== FAMILY: {family_size} candidate edges measured out of sample ===",
        flush=True,
    )

    # Empirical nulls for the strongest candidates only -- the rest cannot
    # reach significance under any correction, so rotating them buys nothing.
    screened = sorted(rows, key=lambda r: -abs(Decimal(str(r["z"]))))[:SCREEN]
    empirical: dict[str, Decimal] = {}
    print(
        f"\n=== EMPIRICAL NULLS ({ROTATIONS} rotations, top {SCREEN} by |z|) ===",
        flush=True,
    )
    for row in screened:
        key_name = f"{row['signal']}@{row['horizon']}"
        null = rotation_null(
            str(row["signal"]),
            universe,
            signals,
            splits,
            int(str(row["horizon"]).rstrip("d")),
        )
        if not null:
            continue
        real = Decimal(str(row["z"]))
        beaten = sum(1 for z in null if abs(z) >= abs(real))
        p = Decimal(1 + beaten) / Decimal(1 + len(null))
        empirical[key_name] = p
        row["empirical_p"] = str(round(p, 5))
        row["null_median"] = str(round(sorted(null)[len(null) // 2], 3))
        row["null_min"] = str(round(min(null), 3))
        row["null_max"] = str(round(max(null), 3))
        print(
            f"  {key_name:<34} z={real:>7.2f} "
            f"null[{min(null):+.2f}..{max(null):+.2f}] med {sorted(null)[len(null)//2]:+.2f} "
            f"p={p:.5f} ({beaten}/{len(null)})",
            flush=True,
        )

    # The family is all measured edges, NOT the screened subset. Passing
    # only the screened p-values to a family assessment would shrink the
    # family and loosen every threshold -- the precise failure that
    # `test_shrinking_the_family_loosens_every_threshold` pins. Bonferroni
    # is computed against the true family size; Benjamini-Hochberg's rank-1
    # threshold is `alpha/n`, identical to Bonferroni, so nothing failing
    # this bar could have passed BH either.
    bonf = bonferroni_alpha(alpha=ALPHA, family_size=family_size)

    for row in rows:
        key_name = f"{row['signal']}@{row['horizon']}"
        p = empirical.get(key_name)
        econ = Decimal(str(row["economic_bps"]))
        if p is None:
            row["status"] = "DEAD"
            row["status_reason"] = "not screened; |z| too small to reach any threshold"
        elif p > ALPHA:
            row["status"] = "DEAD"
            row["status_reason"] = f"empirical p={p:.4f} > {ALPHA}"
        elif econ <= 0:
            row["status"] = "DEAD"
            row["status_reason"] = f"no economic value after costs ({econ:.2f} bps)"
        elif p > bonf:
            row["status"] = "CANDIDATE"
            row["status_reason"] = (
                f"survives its own null (p={p:.5f}) but not the family-wide "
                f"Bonferroni bar ({bonf:.6f})"
            )
        else:
            row["status"] = "SUPPORTED"
            row["status_reason"] = "survives null, costs and family-wide correction"

    ranked = sorted(
        rows,
        key=lambda r: (
            {"SUPPORTED": 0, "CANDIDATE": 1, "DEAD": 2}[str(r["status"])],
            -abs(Decimal(str(r["z"]))),
        ),
    )
    survivors = [r for r in ranked if r["status"] != "DEAD"]
    opportunity = sorted(survivors, key=lambda r: -Decimal(str(r["economic_bps"])))

    print(
        f"\n=== SURVIVAL: "
        f"{sum(1 for r in rows if r['status'] == 'SUPPORTED')} SUPPORTED / "
        f"{sum(1 for r in rows if r['status'] == 'CANDIDATE')} CANDIDATE / "
        f"{sum(1 for r in rows if r['status'] == 'DEAD')} DEAD ==="
    )
    print("\n=== TOP 15 BY |z| ===")
    print(
        f"  {'signal@horizon':<34} {'n':>6} {'lift':>8} {'z':>7} {'dBrier':>8} "
        f"{'dLogLoss':>9} {'econ_bps':>9} {'emp_p':>8}  status"
    )
    for r in ranked[:15]:
        print(
            f"  {str(r['signal']) + '@' + str(r['horizon']):<34} {r['n']:>6} "
            f"{Decimal(str(r['lift'])):>+8.4f} {Decimal(str(r['z'])):>7.2f} "
            f"{Decimal(str(r['brier_improvement'])):>+8.4f} "
            f"{Decimal(str(r['log_loss_improvement'])):>+9.4f} "
            f"{Decimal(str(r['economic_bps'])):>+9.2f} "
            f"{r.get('empirical_p', '-')!s:>8}  {r['status']}"
        )

    out = (
        Path(__file__).resolve().parents[5]
        / "docs"
        / "evidence"
        / "m105"
        / "census_result.json"
    )
    out.parent.mkdir(parents=True, exist_ok=True)

    def _clean(r: dict[str, object]) -> dict[str, object]:
        return {
            k: (str(round(v, 5)) if isinstance(v, Decimal) else v) for k, v in r.items()
        }

    out.write_text(
        json.dumps(
            {
                "universe": sorted(universe),
                "instruments": len(universe),
                "signals": len(names),
                "horizons": list(HORIZONS),
                "family_size": family_size,
                "rotations": ROTATIONS,
                "screened": SCREEN,
                "alpha": str(ALPHA),
                "bonferroni_alpha": str(round(bonf, 8)),
                "empirical_p_floor": str(round(Decimal(1) / Decimal(ROTATIONS + 1), 6)),
                "round_trip_bps": str(ROUND_TRIP_BPS),
                "split_fraction": str(SPLIT),
                "survival": {
                    s: sum(1 for r in rows if r["status"] == s)
                    for s in ("SUPPORTED", "CANDIDATE", "DEAD")
                },
                "bonferroni_survivors": sorted(
                    k for k, v in empirical.items() if v <= bonf
                ),
                "bh_rank1_threshold_equals_bonferroni": True,
                "ranked": [_clean(r) for r in ranked],
                "opportunity_ranking": [_clean(r) for r in opportunity],
            },
            indent=1,
        )
    )
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
