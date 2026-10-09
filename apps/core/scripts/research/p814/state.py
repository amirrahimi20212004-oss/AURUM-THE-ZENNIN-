"""P814 state — the pre-trade descriptions P812 did not have.

P812 built eighty causal features and found almost nothing in them. The
honest reading of that is either that the state does not matter or that
the eighty were the wrong eighty, and the second cannot be dismissed
without trying the descriptions a discretionary trader would actually
use. This module adds those, in four families the brief names.

**Previous-day structure.** A trader does not see `dist_ma20_pct`; they
see that yesterday was an inside day, or an outside day, or a wide
trend day that closed on its high. Those are shapes, not numbers, and
P812 had none of them. The taxonomy here is mutually exclusive and
priority-ordered, and every constituent flag is also emitted on its
own so that nothing is lost to the arbitration.

**Extended trend alignment.** P812 stopped at the 200-day average.
Weekly and monthly structure, the ordering of the moving-average stack,
and whether the trade's own direction agrees with them, are all
separate questions and are asked separately.

**Calendar events that are derivable.** The first Friday of the month
and the third Friday of March, June, September and December are
arithmetic. FOMC decisions, CPI prints, PPI, GDP and the earnings
calendar are not: they are published schedules with no closed form,
they move, and the tape does not carry them. They are listed as
unavailable rather than approximated, because a wrong event date is
worse than no event date - it manufactures a null result that looks
like evidence.

**Volatility expansion and contraction.** Level and direction are
different states. A quiet market getting louder and a loud market
getting quieter can share an ATR rank and behave nothing alike.

Every feature obeys P812's rule without exception: day i's own daily
bar is never read, only days up to i-1, plus day i's opening range,
which has closed by the 09:35 entry. `gates.py` from P812 is re-run
over these features in the driver, not trusted to be true by assertion.
"""

from __future__ import annotations

import statistics
from datetime import date

# The taxonomy, in the order it is arbitrated. A day can be several of
# these at once; the first match names it.
STRUCTURES = (
    "outside_day", "inside_day", "gap_up_day", "gap_down_day",
    "wide_trend_up", "wide_trend_down", "reversal_up", "reversal_down",
    "expansion", "compression", "ordinary",
)

VOL_STATES = (
    "quiet_and_contracting", "quiet_and_expanding",
    "loud_and_contracting", "loud_and_expanding",
)

# Macro releases that matter and cannot be derived from a price tape.
NOT_DERIVABLE = [
    {"event": "FOMC rate decision and minutes",
     "why": "eight meetings a year on a schedule the Federal Reserve "
            "publishes and occasionally changes; there is no rule that "
            "generates the dates",
     "source_that_would_settle_it": "the Fed's own calendar, 2008 onward"},
    {"event": "CPI release",
     "why": "roughly mid-month but the exact day moves by several days "
            "and is set by the BLS release schedule",
     "source_that_would_settle_it": "BLS release calendar"},
    {"event": "PPI, retail sales, GDP, PCE",
     "why": "same problem as CPI, with different and independent slippage",
     "source_that_would_settle_it": "BLS and BEA release calendars"},
    {"event": "single-name earnings inside the ETFs",
     "why": "an ETF has no earnings date, but its largest holdings do, "
            "and the weight-weighted earnings density is a holdings "
            "history problem, not a price problem",
     "source_that_would_settle_it": "historical ETF constituent weights "
                                    "plus an earnings calendar"},
]


def _nth_weekday(y: int, m: int, weekday: int, n: int) -> date:
    """The nth given weekday of a month, e.g. the third Friday."""
    d = date(y, m, 1)
    shift = (weekday - d.weekday()) % 7
    return date(y, m, 1 + shift + 7 * (n - 1))


def is_first_friday(day: str) -> bool:
    """The Bureau of Labor Statistics employment report, usually.

    The release is the first Friday of the month in the large majority
    of months, but it slips to the second Friday when the reference
    period demands it and moves for holidays. This flag is therefore
    an approximation with a known error rate, and is labelled as one.
    """
    y, m, d = int(day[:4]), int(day[5:7]), int(day[8:10])
    return date(y, m, d) == _nth_weekday(y, m, 4, 1)


def is_triple_witching(day: str) -> bool:
    """Third Friday of March, June, September, December: exact, not an
    approximation - index futures, index options and stock options all
    expire together on that date by contract specification."""
    y, m, d = int(day[:4]), int(day[5:7]), int(day[8:10])
    if m not in (3, 6, 9, 12):
        return False
    return date(y, m, d) == _nth_weekday(y, m, 4, 3)


def _mean(v):
    return sum(v) / len(v) if v else float("nan")


def _true_range(cur, prev) -> float:
    return max(cur.d_high - cur.d_low,
               abs(cur.d_high - prev.d_close),
               abs(cur.d_low - prev.d_close))


def previous_day_structure(hist) -> dict:
    """Classify yesterday, using only yesterday and what came before it.

    `hist` is the list of completed daily bars in order, the last of
    which is yesterday. Nothing from today is read.
    """
    out = {f"prev_{k}": 0 for k in STRUCTURES}
    if len(hist) < 22:
        return {**out, "prev_structure": "", "prev_close_position": None,
                "prev_range_vs_20d": None, "prev_body_share": None,
                "prev_nr7": 0, "prev_wr7": 0, "prev_inside_streak": 0}
    a, b = hist[-1], hist[-2]
    rng = a.d_high - a.d_low
    ranges = [h.d_high - h.d_low for h in hist[-21:-1]]
    mean_range = _mean(ranges) or 1e-9
    rel = rng / mean_range
    pos = (a.d_close - a.d_low) / rng if rng > 0 else 0.5
    body = abs(a.d_close - a.d_open) / rng if rng > 0 else 0.0

    flags = {
        "outside_day": a.d_high > b.d_high and a.d_low < b.d_low,
        "inside_day": a.d_high <= b.d_high and a.d_low >= b.d_low,
        "gap_up_day": a.d_open > b.d_high,
        "gap_down_day": a.d_open < b.d_low,
        "wide_trend_up": rel > 1.3 and pos > 0.75 and body > 0.5,
        "wide_trend_down": rel > 1.3 and pos < 0.25 and body > 0.5,
        # opened near one extreme and closed past the middle of the other
        "reversal_up": a.d_open < a.d_low + 0.25 * rng and pos > 0.6,
        "reversal_down": a.d_open > a.d_high - 0.25 * rng and pos < 0.4,
        "expansion": rel > 1.5,
        "compression": rel < 0.7,
    }
    for k, v in flags.items():
        out[f"prev_{k}"] = 1 if v else 0
    named = next((k for k in STRUCTURES if flags.get(k)), "ordinary")
    out["prev_ordinary"] = 1 if named == "ordinary" else 0

    last7 = [h.d_high - h.d_low for h in hist[-7:]]
    streak = 0
    for i in range(len(hist) - 1, 0, -1):
        if hist[i].d_high <= hist[i - 1].d_high and hist[i].d_low >= hist[i - 1].d_low:
            streak += 1
        else:
            break
    return {
        **out,
        "prev_structure": named,
        "prev_close_position": round(pos, 4),
        "prev_range_vs_20d": round(rel, 4),
        "prev_body_share": round(body, 4),
        "prev_nr7": 1 if rng <= min(last7) else 0,
        "prev_wr7": 1 if rng >= max(last7) else 0,
        "prev_inside_streak": streak,
    }


def extended_trend(hist, direction: int) -> dict:
    """Weekly, monthly and quarterly structure, and whether the trade agrees."""
    if len(hist) < 210:
        return {}
    closes = [h.d_close for h in hist]
    last = closes[-1]

    def ma(n):
        return _mean(closes[-n:])

    ma20, ma50, ma100, ma200 = ma(20), ma(50), ma(100), ma(200)
    stack = sum(1 for m in (ma20, ma50, ma100, ma200) if last > m)
    full_bull = last > ma20 > ma50 > ma100 > ma200
    full_bear = last < ma20 < ma50 < ma100 < ma200
    wk = last / closes[-6] - 1.0
    mo = last / closes[-22] - 1.0
    qt = last / closes[-64] - 1.0
    return {
        "above_ma100": 1 if last > ma100 else 0,
        "ma_stack_count": stack,
        "ma_full_bull_stack": 1 if full_bull else 0,
        "ma_full_bear_stack": 1 if full_bear else 0,
        "dist_ma100_pct": round(100.0 * (last / ma100 - 1.0), 4),
        "weekly_return_pct": round(100.0 * wk, 4),
        "monthly_return_pct": round(100.0 * mo, 4),
        "quarterly_return_pct": round(100.0 * qt, 4),
        "weekly_up": 1 if wk > 0 else 0,
        "monthly_up": 1 if mo > 0 else 0,
        "quarterly_up": 1 if qt > 0 else 0,
        "timeframes_up": sum(1 for x in (wk, mo, qt) if x > 0),
        "trade_with_weekly": 1 if (wk > 0) == (direction > 0) else 0,
        "trade_with_monthly": 1 if (mo > 0) == (direction > 0) else 0,
        "trade_with_quarterly": 1 if (qt > 0) == (direction > 0) else 0,
        "trade_with_ma_stack": 1 if (stack >= 3) == (direction > 0) else 0,
        "trade_with_all_three": 1 if all(
            (x > 0) == (direction > 0) for x in (wk, mo, qt)) else 0,
        "trade_against_all_three": 1 if all(
            (x > 0) != (direction > 0) for x in (wk, mo, qt)) else 0,
    }


def volatility_state(hist) -> dict:
    """Level and direction of volatility, kept separate on purpose."""
    if len(hist) < 260:
        return {}
    trs = [_true_range(hist[i], hist[i - 1]) for i in range(1, len(hist))]
    atr5, atr10, atr20 = _mean(trs[-5:]), _mean(trs[-10:]), _mean(trs[-20:])
    if atr20 <= 0:
        return {}
    ratio = atr5 / atr20
    hist252 = [_mean(trs[max(0, i - 19):i + 1]) / hist[i + 1].d_close
               for i in range(len(trs) - 252, len(trs))]
    now = atr20 / hist[-1].d_close
    rank = sum(1 for x in hist252 if x <= now) / len(hist252)
    loud = rank >= 0.5
    expanding = ratio >= 1.0
    state = (("loud" if loud else "quiet") + "_and_"
             + ("expanding" if expanding else "contracting"))
    streak = 0
    for i in range(len(hist) - 1, 0, -1):
        if (hist[i].d_high - hist[i].d_low) > (hist[i - 1].d_high - hist[i - 1].d_low):
            streak += 1
        else:
            break
    rets = [hist[i].d_close / hist[i - 1].d_close - 1.0
            for i in range(len(hist) - 20, len(hist))]
    return {
        "atr5_over_atr20": round(ratio, 4),
        "atr10_over_atr20": round(atr10 / atr20, 4),
        "atr20_rank252": round(rank, 4),
        "vol_expanding": 1 if expanding else 0,
        "vol_loud": 1 if loud else 0,
        "vol_state": state,
        "range_expansion_streak": streak,
        "realised_vol20_annualised": round(
            100.0 * statistics.pstdev(rets) * (252 ** 0.5), 3),
        **{f"vol_is_{s}": (1 if state == s else 0) for s in VOL_STATES},
    }


def calendar(day: str) -> dict:
    """Only what arithmetic can produce. Nothing is guessed."""
    y, m, d = int(day[:4]), int(day[5:7]), int(day[8:10])
    dt = date(y, m, d)
    nfp = is_first_friday(day)
    return {
        "cal_first_friday_nfp": 1 if nfp else 0,
        "cal_week_of_nfp": 1 if abs((dt - _nth_weekday(y, m, 4, 1)).days) <= 2 else 0,
        "cal_triple_witching": 1 if is_triple_witching(day) else 0,
        "cal_witching_week": 1 if (m in (3, 6, 9, 12) and abs(
            (dt - _nth_weekday(y, m, 4, 3)).days) <= 4) else 0,
        "cal_first_session_of_month": None,   # needs the session list
        "cal_turn_of_month": 1 if (d >= 28 or d <= 3) else 0,
        "cal_summer": 1 if m in (6, 7, 8) else 0,
        "cal_santa_window": 1 if (m == 12 and d >= 20) or (m == 1 and d <= 3) else 0,
    }


def build(panel, trades) -> dict[tuple[str, str], dict]:
    """Every new feature for every trade, keyed by (symbol, day).

    `panel` is P812's symbol -> [Day] mapping; `trades` supplies the
    direction, which some features are relative to. The daily history
    passed to each feature ends at the day *before* the trade.
    """
    want: dict[str, dict[str, int]] = {}
    for p in trades:
        want.setdefault(p.symbol, {})[p.day] = p.direction
    out: dict[tuple[str, str], dict] = {}
    for symbol, days in panel.items():
        if symbol not in want:
            continue
        firsts = {}
        for dd in days:
            firsts.setdefault(dd.day[:7], dd.day)
        for i, dd in enumerate(days):
            direction = want[symbol].get(dd.day)
            if direction is None:
                continue
            hist = days[:i]            # strictly before today
            row = {}
            row.update(previous_day_structure(hist))
            row.update(extended_trend(hist, direction))
            row.update(volatility_state(hist))
            cal = calendar(dd.day)
            cal["cal_first_session_of_month"] = (
                1 if firsts.get(dd.day[:7]) == dd.day else 0)
            row.update(cal)
            out[(symbol, dd.day)] = row
    return out


CATEGORICAL = ("prev_structure", "vol_state")
