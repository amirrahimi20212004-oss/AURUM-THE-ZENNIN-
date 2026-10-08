"""P834 — the grid runner. Three axes, one frozen rule, both directions.

What this produces
------------------
For every (instrument, opening-range length) cell in the
pre-registered grid, one row per session carrying:

  * the WITH-break outcome in R, which is the candidate
  * the AGAINST-break outcome in R, which is the null

Both are needed because the sign-flip placebo cannot be built by
negating the candidate. The bracket is symmetric in distance -- the
stop sits 1.5 opening ranges below the entry and the target 1.0 R,
which is the same 1.5 ranges above -- but the PRICE PATH is not
symmetric, so a reversed trade has its own outcome and has to be
simulated rather than inferred. Computing both in one pass makes four
hundred placebo replicates a matter of selecting from arrays instead
of re-running the engine four hundred times.

Resolution, and why no cell mixes it
------------------------------------
The 1-minute opening range runs on 1-minute bars; the 5, 15, 30 and
60-minute ranges run on 5-minute bars. Reading a 1-minute range off
5-minute bars is not possible, and reading a 60-minute range off
1-minute bars would compare a cell against others built from a
different tape. P818 made the same call and it is kept.

The engine is P828's, unchanged, because it reproduces P822's stored
outcomes on 99.76% of the trades it produces and a runner that
disagrees with the rule it is testing measures its own bugs.
"""

from __future__ import annotations

import sys
from pathlib import Path

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
P811 = SCRATCH / "p811"
for _p in ("p818", "p828"):
    sys.path.insert(0, f"apps/core/scripts/research/{_p}")

import counterfactual as CF  # noqa: E402, N812
import engine as E818  # noqa: E402, N812
import tape as T  # noqa: E402, N812

STOP_MULT = 1.5
TARGET_R = 1.0
LAST_BAR_5M = 77                  # 15:55 Eastern on five-minute bars
LAST_BAR_1M = 385                 # 15:55 Eastern on one-minute bars
OR_BARS_5M = {5: 1, 15: 3, 30: 6, 60: 12}


def p811_slug(symbol: str) -> str:
    """P811's filename convention: both separators become underscore."""
    return symbol.replace("/", "_").replace(".", "_")


def canonical_names() -> list[str]:
    """The five-minute panel and ETF names, which are canonical."""
    return sorted(set(T.universe_5m()) | set(T.universe_etf()))


def one_minute_universe() -> tuple[list[str], list[str]]:
    """Instruments with a one-minute cache, named canonically.

    P818 cached four CME contracts as `ESF-1m-YYYY.pkl`, holding a
    dict of columns including volume. P811 cached twenty-five as
    `ES_F-1m-YYYY.pkl`, holding (minute, open, high, low, close)
    tuples with no volume. The two use DIFFERENT slug conventions --
    P818 strips the separator, P811 replaces it with an underscore --
    and translating P811's naively produced `NAS100.USD` alongside the
    panel's `NAS100/USD`, which is the same instrument counted twice.
    A duplicated instrument inflates the family and puts the same row
    in the ranked table twice, so the mapping is built FORWARD from
    the canonical names and anything that does not match is reported
    rather than invented.

    Returns (canonical names with a one-minute tape, unmatched slugs).
    """
    canon = canonical_names()
    forward = {p811_slug(s): s for s in canon}
    out, unmatched = set(T.universe_1m()), []
    for p in P811.glob("*-1m-20??.pkl"):
        sl = p.name.split("-1m-")[0]
        if sl in forward:
            out.add(forward[sl])
        elif sl not in unmatched:
            unmatched.append(sl)
    return sorted(out), sorted(unmatched)


def _p811_rows(slug: str, years):
    """P811's one-minute rows, as P818's loader expects them.

    Volume is yielded as zero because P811 did not cache it. The
    frozen rule's entry logic is `immediate`, which reads no volume,
    so this costs nothing here -- but it would silently break a
    volume-confirmed entry, so it is stated rather than assumed
    harmless.
    """
    import pickle
    for y in years:
        p = P811 / f"{slug}-1m-{y}.pkl"
        if not p.exists():
            continue
        with open(p, "rb") as fh:
            for r in pickle.load(fh):
                yield r[0], r[1], r[2], r[3], r[4], 0.0


def sessions_for(sym: str, or_min: int):
    """The tape this cell runs on, or None if the cache cannot serve it."""
    if or_min != 1:
        s = T.cached(sym, step=5)
        return s or None
    s = T.cached(sym, step=1)
    if s:
        return s
    # Fall back to P811's archive, loaded through P818's own builder so
    # the Session objects are identical in every other respect.
    slug = p811_slug(sym)
    if not any(P811.glob(f"{slug}-1m-20??.pkl")):
        return None
    orig = T._raw_1m
    try:
        T._raw_1m = lambda _s, years: _p811_rows(slug, years)
        return T.load(sym, step=1, years=range(2019, 2027)) or None
    finally:
        T._raw_1m = orig


def run_cell(sym: str, or_min: int) -> list[dict]:
    """Every session this cell trades, with both directions costed.

    Returns rows carrying the WITH-break R, the AGAINST-break R, the
    entry price and the stop width in basis points -- the last so that
    friction can be applied afterwards through the burden identity
    rather than baked in here.
    """
    sess = sessions_for(sym, or_min)
    if not sess:
        return []
    nb = 1 if or_min == 1 else OR_BARS_5M[or_min]
    last = LAST_BAR_1M if or_min == 1 else LAST_BAR_5M
    tick = E818.tick_size(sess)
    out = []
    for s in sess:
        if len(s.h) <= nb:
            continue
        hi, lo, w, vol, _av = CF.or_stats(s, nb)
        if w <= 0:
            continue
        ent = CF.entry_of(s, nb, last, "immediate", tick)
        if ent is None:
            continue
        bi, fill, d = ent
        if fill <= 0:
            continue
        risk = CF.risk_of("or", STOP_MULT, w, vol, 0.0, fill, d, hi, lo,
                          tick)
        if risk is None or risk <= 0:
            continue
        with_br = CF.evaluate(CF.Path(s, bi, fill, d, last), risk,
                              "target", TARGET_R)
        agst = CF.evaluate(CF.Path(s, bi, fill, -d, last), risk,
                           "target", TARGET_R)
        if with_br is None or agst is None:
            continue
        out.append({
            "sym": sym, "or_min": or_min, "day": s.day,
            "year": int(s.day[:4]), "dir": d,
            "with": with_br[0], "against": agst[0],
            "why": with_br[1],
            "entry": fill, "risk": risk,
            "stop_bp": 1e4 * risk / fill,
            "or_bp": 1e4 * w / fill,
            "break_bar": bi,
        })
    return out


# --------------------------------------------------------------------
# TWO STRUCTURAL FACTS, measured on the first cells run and recorded
# here because they change what the placebo can and cannot test.
#
# 1. THE AGAINST-BREAK OUTCOME IS AN EXACT MIRROR. With a stop at 1.5
#    opening ranges below the entry and a target at 1.0 R -- the same
#    1.5 ranges above -- the bracket is symmetric in price, so the
#    reversed trade's stop sits exactly where the original's target
#    was. Measured: 99.6% to 100% of trades mirror exactly, and 0% of
#    trades reach the 15:55 horizon without touching a barrier, which
#    is why the residual is as small as it is.
#
#    The consequence is not cosmetic. It means "does the breakout
#    direction carry information" and "is the expectancy non-zero" are
#    THE SAME QUESTION for this geometry, and no separate directional
#    test exists to run. The family-wise null is therefore the exact
#    Rademacher sign-flip -- multiply each session's outcome by +-1 --
#    which is what the pre-registration specified, and the simulated
#    reverse is kept only to demonstrate the mirror rather than as a
#    second null.
#
# 2. THE BURDEN SCALES INVERSELY WITH THE RANGE. Median stop width is
#    50.00 bp at a 30-minute range, 24.97 at 5 minutes and 13.82 at 1
#    minute, so the R lost per basis point of friction -- 1/stop_bp by
#    P820's identity -- is 0.0200, 0.0401 and 0.0724. A one-minute
#    range carries 3.6x the friction burden of a thirty-minute one.
#    Any gross expectancy gained by shortening the range has to beat
#    that multiple, and Phase 2 is mostly a test of whether it does.
MIRROR = {
    "exact_mirror_share": "0.996 to 1.000",
    "time_exit_share": 0.0,
    "consequence": "the family-wise null is the exact Rademacher "
                   "sign flip; no separate directional test exists",
}
BURDEN = {30: 0.02000, 5: 0.04005, 1: 0.07236,
          "note": "R lost per basis point, from ES.F median stop "
                  "widths. 1/stop_bp by P820's identity"}


def run_instrument(sym: str, or_minutes=(1, 5, 15, 30, 60)) -> list[dict]:
    """Every cell for one instrument, loading each tape once.

    `run_cell` reloads the tape per call, which costs four disk reads
    per instrument across the five-minute lengths. This loads the
    five-minute tape once and the one-minute tape once, then runs
    every length against the tape already in memory.
    """
    out = []
    for step, lengths in ((5, [m for m in or_minutes if m != 1]),
                          (1, [m for m in or_minutes if m == 1])):
        if not lengths:
            continue
        sess = sessions_for(sym, 1 if step == 1 else 30)
        if not sess:
            continue
        tick = E818.tick_size(sess)
        last = LAST_BAR_1M if step == 1 else LAST_BAR_5M
        for om in lengths:
            nb = 1 if om == 1 else OR_BARS_5M[om]
            for s in sess:
                if len(s.h) <= nb:
                    continue
                hi, lo, w, vol, _av = CF.or_stats(s, nb)
                if w <= 0:
                    continue
                ent = CF.entry_of(s, nb, last, "immediate", tick)
                if ent is None:
                    continue
                bi, fill, d = ent
                if fill <= 0:
                    continue
                risk = CF.risk_of("or", STOP_MULT, w, vol, 0.0, fill, d,
                                  hi, lo, tick)
                if risk is None or risk <= 0:
                    continue
                got = CF.evaluate(CF.Path(s, bi, fill, d, last), risk,
                                  "target", TARGET_R)
                if got is None:
                    continue
                out.append({
                    "sym": sym, "or_min": om, "day": s.day,
                    "year": int(s.day[:4]), "dir": d,
                    "r": got[0], "why": got[1],
                    "entry": fill, "stop_bp": 1e4 * risk / fill,
                    "or_bp": 1e4 * w / fill, "break_bar": bi,
                })
    return out
