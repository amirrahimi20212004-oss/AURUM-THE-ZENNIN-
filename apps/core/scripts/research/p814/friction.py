"""P814 friction — stop assuming costs, measure them.

Every milestone from P804 onward has priced this strategy at an assumed
cost, and P813 concluded that cost decides the outcome. That makes the
assumption the single most load-bearing number in the programme, and it
has never been measured. This module measures what can be measured from
the tape that exists, and states precisely what cannot.

Four things are measurable from bars alone.

**The burden.** Cost enters as `cents / risk_per_share`, so a trade's
sensitivity to cost is fixed at entry by its stop width and nothing
else. Net R at cost c is gross - c x burden exactly, with no
interaction, which is why a single breakeven number characterises a
population completely. The burden distribution - not its mean - is the
object of interest, because the mean is dragged by a tail of
hair-thin stops that a real trader would decline.

**The stop that was not where it was assumed to be.** P804 fills a
gapped stop at the stop price and flags the choice as one made *for*
the strategy. Every path here records the bar that first traded through
the stop and the price that bar opened at, so the flagged assumption
can finally be priced: how often the bar opened beyond the stop, how
far beyond, and what honest fills do to expectancy.

**Resolution.** A five-minute bar that opens through the stop may
simply be a five-minute bar; at one-minute resolution the same move
may have touched the stop cleanly. P809 fetched a full one-minute QQQ
tape for exactly this kind of question, so the five-minute estimate is
checked against it on the instrument where both exist.

**The breakeven, per instrument and per year.** Expressed in cents per
share *and* in basis points, because P811 established the two are not
interchangeable: one cent is a quarter of a basis point on a 400-dollar
ETF and nearly five on a 21-dollar one.

What is not measurable here: the bid-ask spread actually quoted at
09:35, the queue position of a resting stop, the market impact of the
size the sizing rule asks for, and borrow cost on the short side. Those
need quote data, and the study says so rather than inventing them.
"""

from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import EASTERN, _parse_ts

QUANTILES = (0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99)


def _q(sorted_v: list[float], p: float) -> float:
    if not sorted_v:
        return float("nan")
    i = min(len(sorted_v) - 1, max(0, round(p * (len(sorted_v) - 1))))
    return sorted_v[i]


def burden_profile(paths) -> dict:
    """R lost per cent of round-trip cost, and what it is made of.

    The burden is `0.01 / risk_per_share`. Its reciprocal is the stop
    width in cents, so the same table read backwards is the stop-width
    distribution, which is the thing a trader can actually see before
    entering.
    """
    # `burden_per_cent` returns R per cent of round-trip cost; the table
    # below is per cent throughout, and the per-dollar figure that the
    # net-R arithmetic actually multiplies by is a hundred times it.
    b = sorted(p.burden_per_cent() for p in paths)           # R per cent
    stops = sorted(p.risk * 100.0 for p in paths)            # stop, cents
    widths = sorted(p.range_pct * 1e4 for p in paths)        # range, bps
    out = {
        "trades": len(paths),
        "mean_r_per_cent": round(sum(b) / len(b), 5),
        "median_r_per_cent": round(_q(b, 0.5), 5),
        "r_per_cent_quantiles": {f"p{int(q * 100)}": round(_q(b, q), 5)
                                 for q in QUANTILES},
        "r_lost_at_2_1_cents_median": round(2.1 * _q(b, 0.5), 5),
        "r_lost_at_2_1_cents_mean": round(2.1 * sum(b) / len(b), 5),
        "stop_cents_quantiles": {f"p{int(q * 100)}": round(_q(stops, q), 2)
                                 for q in QUANTILES},
        "opening_range_bps_quantiles": {f"p{int(q * 100)}": round(_q(widths, q), 1)
                                        for q in QUANTILES},
        "share_stop_under_5c": round(sum(1 for s in stops if s < 5) / len(stops), 4),
        "share_stop_under_10c": round(sum(1 for s in stops if s < 10) / len(stops), 4),
        "share_stop_over_50c": round(sum(1 for s in stops if s > 50) / len(stops), 4),
        "mean_is_above_median_because": (
            "burden is 1/stop, so the mean is dominated by the thinnest "
            "stops; the median trade is far less cost-sensitive than the "
            "average trade"
        ),
    }
    per_symbol = {}
    by: dict[str, list] = defaultdict(list)
    for p in paths:
        by[p.symbol].append(p)
    for sym, got in sorted(by.items()):
        v = sorted(x.burden_per_cent() for x in got)
        s = sorted(x.risk * 100.0 for x in got)
        px = sorted(x.entry for x in got)
        per_symbol[sym] = {
            "n": len(got),
            "median_price": round(_q(px, 0.5), 2),
            "median_stop_cents": round(_q(s, 0.5), 2),
            "median_r_per_cent": round(_q(v, 0.5), 5),
            "mean_r_per_cent": round(sum(v) / len(v), 5),
            "one_cent_in_bps": round(1e4 * 0.01 / _q(px, 0.5), 3),
        }
    out["per_instrument"] = per_symbol
    return out


def stop_fill_audit(paths) -> dict:
    """What P804's gapped-stop assumption is actually worth.

    A stop is a resting order at a level. If the bar that triggers it
    opens beyond that level, the order fills at the open, not the
    level, and the difference is a loss the published accounting never
    charged. This counts those bars, measures the depth, and re-prices
    the published rule with honest fills.
    """
    stopped = [p for p in paths if p.published_exit == "stop" and p.stop_bar >= 0]
    through = [p for p in stopped if p.stop_fill_r < -1.0 - 1e-9]
    depths = sorted(-(p.stop_fill_r + 1.0) for p in through)          # extra R
    depth_c = sorted(-(p.stop_fill_r + 1.0) * p.risk * 100.0 for p in through)
    honest = []
    for p in paths:
        if p.published_exit == "stop" and p.stop_bar >= 0:
            honest.append(p.stop_fill_r)
        else:
            honest.append(p.published_r)
    n = len(paths)
    assumed = sum(p.published_r for p in paths) / n
    real = sum(honest) / n
    first_bar = sum(1 for p in through if p.stop_bar == 0)
    return {
        "trades": n,
        "stopped": len(stopped),
        "stop_rate": round(len(stopped) / n, 4),
        "stops_that_gapped_through": len(through),
        "share_of_stops_that_gapped": round(len(through) / len(stopped), 4)
        if stopped else None,
        "share_of_all_trades": round(len(through) / n, 4),
        "gapped_on_the_first_bar_after_entry": first_bar,
        "share_of_gaps_on_the_first_bar": round(first_bar / len(through), 4)
        if through else None,
        "extra_loss_r_quantiles": {f"p{int(q * 100)}": round(_q(depths, q), 4)
                                   for q in QUANTILES},
        "extra_loss_cents_quantiles": {f"p{int(q * 100)}": round(_q(depth_c, q), 2)
                                       for q in QUANTILES},
        "worst_extra_loss_r": round(depths[-1], 4) if depths else None,
        "mean_extra_loss_r_when_it_happens": round(sum(depths) / len(depths), 4)
        if depths else None,
        "expectancy_as_published": round(assumed, 5),
        "expectancy_with_honest_stop_fills": round(real, 5),
        "cost_of_the_assumption_r": round(real - assumed, 5),
        "in_cents_of_equivalent_round_trip": None,   # filled by the caller
        "note": (
            "measured at five-minute resolution: a bar whose open is "
            "already beyond the stop. Finer tape can only reduce this, "
            "never increase it, because a one-minute bar inside it may "
            "have touched the level cleanly first."
        ),
    }


def equivalent_cents(paths, r_loss: float) -> float | None:
    """Turn an R shortfall into the per-share cost that would cause it.

    `burden_per_cent` is already R per cent, so the division returns
    cents directly and no scaling belongs here.
    """
    burden = sum(p.burden_per_cent() for p in paths) / len(paths)
    return round(-r_loss / burden, 4) if burden else None


# ------------------------------------------------ one-minute resolution check

def refine_at_one_minute(paths, cache: Path, *, key: str | None = None,
                         fetch=None, limit: int = 200) -> dict:
    """Re-ask the gap question on the one-minute tape, where it matters.

    The five-minute figure is a proxy: a bar whose open is already
    beyond the stop. At one minute the same move may have touched the
    level cleanly and the "gap" dissolves into a bar boundary. P809
    fetched a full one-minute QQQ tape for this kind of question, and
    it turns out to be useless here for the best possible reason -
    QQQ, the most liquid instrument in the universe, never gapped
    through its stop in 3,306 stop-outs. The gaps are concentrated in
    the thin end of the tape, so the one-minute bars are fetched for
    exactly the days that gapped, whatever the instrument.

    Each such day is walked minute by minute from 09:35 Eastern. The
    first minute whose range breaches the stop is the fill minute. If
    that minute *also* opened beyond the stop, the gap is real and its
    depth is the honest slippage. If it did not, the five-minute
    estimate was an artefact and the true fill was at the stop.
    """
    gapped = [p for p in paths
              if p.published_exit == "stop" and p.stop_bar >= 0
              and p.stop_fill_r < -1.0 - 1e-9]
    if not gapped:
        return {"ran": False, "why": "no gapped stops in the population"}
    gapped.sort(key=lambda p: (p.day, p.symbol))
    checked = real_gap = clean = unavailable = 0
    depth_5m: list[float] = []
    depth_1m: list[float] = []
    per_symbol: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for p in gapped[:limit]:
        rows = None
        path = cache / f"{p.symbol}-1m-{p.day}.json"
        if path.exists():
            try:
                rows = json.loads(path.read_text())
            except Exception:
                rows = None
        elif fetch is not None and key is not None:
            try:
                rows = fetch(key, p.symbol, "1m", p.day, cache)
            except Exception:
                rows = None
        if not rows:
            unavailable += 1
            continue
        bars = []
        for row in rows:
            try:
                ts = _parse_ts(str(row["ts"])).astimezone(EASTERN)
                bars.append((ts, float(row["open"]), float(row["high"]),
                             float(row["low"])))
            except (TypeError, ValueError, KeyError):
                continue
        # Regular hours in Eastern wall clock, which is the only frame in
        # which "09:35" means anything. The vendor stamps UTC and the
        # offset moves twice a year, so the conversion is done rather
        # than approximated by a fixed UTC window - a fixed window would
        # quietly admit an hour of pre-market for half the year and put
        # the entry minute in the wrong place.
        session = sorted(b for b in bars
                         if (9, 30) <= (b[0].hour, b[0].minute) <= (15, 59))
        if len(session) < 40:
            unavailable += 1
            continue
        stop_price = p.entry - p.direction * p.risk
        hit = None
        for _t, o, h, lo in session[5:]:
            if (lo <= stop_price) if p.direction > 0 else (h >= stop_price):
                hit = o
                break
        if hit is None:
            unavailable += 1
            continue
        checked += 1
        beyond = (stop_price - hit) if p.direction > 0 else (hit - stop_price)
        depth_5m.append(-(p.stop_fill_r + 1.0) * p.risk)
        if beyond > 1e-9:
            real_gap += 1
            depth_1m.append(beyond)
            per_symbol[p.symbol][0] += 1
        else:
            clean += 1
            depth_1m.append(0.0)
            per_symbol[p.symbol][1] += 1
    if not checked:
        return {"ran": False, "why": "no one-minute tape for the gapped days",
                "gapped_days": len(gapped), "unavailable": unavailable}
    s5 = sum(depth_5m)
    s1 = sum(depth_1m)
    return {
        "ran": True,
        "gapped_five_minute_stops_in_population": len(gapped),
        "checked_at_one_minute": checked,
        "still_a_gap_at_one_minute": real_gap,
        "clean_fill_at_one_minute": clean,
        "no_one_minute_tape": unavailable,
        "share_that_were_bar_boundary_artefacts": round(clean / checked, 4),
        "mean_depth_five_minute_cents": round(100.0 * s5 / checked, 3),
        "mean_depth_one_minute_cents": round(100.0 * s1 / checked, 3),
        "five_minute_overstatement_factor": round(s5 / s1, 3) if s1 > 0 else None,
        "per_instrument_real_vs_artefact": {
            k: {"real_gap": v[0], "artefact": v[1]}
            for k, v in sorted(per_symbol.items())},
    }


# ------------------------------------------------------------ breakeven maps

def breakeven_map(paths, realised_one: list[float] | None = None,
                  *, gross_of=lambda p: p.published_r) -> dict:
    """Breakeven cost per instrument and per year, in cents and in bps.

    The two units are both reported because they answer different
    questions. Cents per share is what a broker charges. Basis points
    is what a spread costs. They diverge by a factor of twenty across
    this universe.
    """
    def cell(got, vals) -> dict:
        n = len(got)
        if n < 100:
            return {"n": n}
        gross = sum(vals) / n
        burden_c = sum(p.burden_per_cent() for p in got) / n
        burden_bps = sum(p.entry / p.risk / 1e4 for p in got) / n
        sd = math.sqrt(sum((x - gross) ** 2 for x in vals) / (n - 1))
        return {
            "n": n,
            "gross": round(gross, 5),
            "t": round(gross / (sd / math.sqrt(n)), 3) if sd else None,
            "breakeven_cents": round(gross / burden_c, 3) if burden_c else None,
            "breakeven_bps": round(gross / burden_bps, 2) if burden_bps else None,
            "net_at_2_1_cents": round(gross - 2.1 * burden_c, 5)
            if burden_c else None,
        }

    vals = realised_one if realised_one is not None else [gross_of(p) for p in paths]
    by_sym: dict[str, tuple[list, list]] = defaultdict(lambda: ([], []))
    by_year: dict[str, tuple[list, list]] = defaultdict(lambda: ([], []))
    for p, v in zip(paths, vals, strict=True):
        by_sym[p.symbol][0].append(p)
        by_sym[p.symbol][1].append(v)
        by_year[p.day[:4]][0].append(p)
        by_year[p.day[:4]][1].append(v)
    return {
        "pooled": cell(paths, vals),
        "per_instrument": {k: cell(*v) for k, v in sorted(by_sym.items())},
        "per_year": {k: cell(*v) for k, v in sorted(by_year.items())},
    }


UNMEASURABLE = [
    {
        "quantity": "the quoted bid-ask spread at 09:35:00",
        "why_not": "the vendor tape is trade-derived OHLC; it carries no "
                   "quotes, so the spread at the entry instant cannot be "
                   "read from it at any resolution",
        "what_would_settle_it": "a level-1 NBBO history for the fifteen "
                                "instruments at one-second resolution over "
                                "the opening minutes",
        "how_much_it_matters": "half the spread is paid twice per trade; on "
                               "a median 24-cent stop, a one-cent spread is "
                               "roughly 0.04 R per trade, which is most of "
                               "the measured edge",
    },
    {
        "quantity": "queue position and fill probability of a resting stop",
        "why_not": "a stop becomes a marketable order on touch; whether it "
                   "fills at the level depends on depth at that level, "
                   "which bars do not record",
        "what_would_settle_it": "level-2 depth, or the trader's own fill log",
        "how_much_it_matters": "bounded below by the gap audit above, which "
                               "measures the part that is visible in bars",
    },
    {
        "quantity": "market impact of the size the 1%-risk rule asks for",
        "why_not": "impact depends on the order's share of contemporaneous "
                   "volume, and the sizing rule's share is a function of "
                   "account equity, which is not a market observable",
        "what_would_settle_it": "minute volume alongside the intended share "
                                "count; volume is fetchable, the intended "
                                "size is a deployment choice",
        "how_much_it_matters": "negligible at 100k equity in QQQ; material "
                               "in SOXL or GDX at any size a funded account "
                               "would use",
    },
    {
        "quantity": "short borrow cost and locate availability",
        "why_not": "roughly half of all trades are short, and borrow is a "
                   "bilateral rate that no price tape carries",
        "what_would_settle_it": "a broker borrow-rate history",
        "how_much_it_matters": "intraday-only, so one day's borrow; small "
                               "for the ETFs here, not zero for GDX or SLV",
    },
]
