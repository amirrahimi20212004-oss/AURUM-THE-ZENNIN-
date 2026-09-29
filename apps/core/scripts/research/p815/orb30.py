"""P815 rule — the thirty-minute opening range, a 2R target, an 11:00 cutoff.

This is **not** P804's rule. P804 reconstructed a published paper: a
five-minute opening range, entry at 09:35 in the direction the first
candle closed, a ten-to-one target and a close exit. P815's brief names
a different object and asserts it sits near the efficient frontier, so
the object has to be built before it can be conditioned on.

The differences are not cosmetic. A thirty-minute range is roughly
three times wider than a five-minute one, which divides the cost burden
by three, because burden is `0.01 / stop width` and nothing else. A
breakout entry is a resting stop order at a level rather than a market
order at a fixed minute, so some sessions produce no trade at all. And
a 2R target with a close exit is a different payoff shape from a 10R
target with a close exit - P814 measured the 2R variant on the
five-minute range and found it destructive there, which makes it worth
knowing whether the same is true here or whether the wider range
changes the answer.

The brief forbids re-optimising OR length, RR, stop model or cutoff
time. It does not forbid *measuring the baseline*, and it cannot: a
conditional-expectancy study needs to know what it is conditioning.
So §`premise` below compares this rule against P804's on the same
sessions and the same cost, once, and reports the answer whichever way
it falls.

## Decisions the brief does not make

Every ambiguity is resolved explicitly, recorded in `UNSTATED`, and -
where the choice could plausibly matter - measured rather than argued.
The programme's habit since P804 is that an unrecorded convention is
indistinguishable from a bug.
"""

from __future__ import annotations

import pickle
import sys
from array import array
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import api_key, full_sessions, load, sessions

REPO = Path(__file__).resolve().parents[5]
SCRATCH = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad"
)
CACHE = SCRATCH / "p804" / "cache"
STORE = SCRATCH / "p815-trades.pickle"
YEARS = range(2008, 2027)

BARS_PER_SESSION = 78          # 09:30 .. 15:55 on five-minute bars
OR_BARS = 6                    # 09:30 .. 10:00
CUTOFF_BAR = 18                # the 10:55 bar completes at 11:00
TARGET_R = 2.0
MIN_STOP = 0.01                # one cent; a tighter stop is not placeable

UNIVERSE = [
    ("QQQ", "index"), ("SPY", "index"), ("DIA", "index"), ("IWM", "index"),
    ("TQQQ", "leveraged"), ("SOXL", "leveraged"),
    ("SMH", "sector"), ("XLF", "sector"), ("XLE", "sector"),
    ("EEM", "international"),
    ("GLD", "commodity"), ("SLV", "commodity"), ("GDX", "commodity"),
    ("TLT", "rates"), ("HYG", "credit"),
]

UNSTATED: list[dict[str, str]] = [
    {
        "question": "What is the opening range?",
        "decision": "09:30 to 10:00 Eastern — the first six five-minute bars. "
                    "High and low of that window.",
        "why": "The brief says a thirty-minute OR and the session starts at "
               "09:30. Nothing else is consistent.",
        "bias": "neutral",
    },
    {
        "question": "How is the trade entered?",
        "decision": "A resting stop order at the OR high (long) and at the OR "
                    "low (short), live from 10:00. Filled at the level, or at "
                    "the bar's open when the bar opens beyond it.",
        "why": "A breakout is taken with a resting order; filling at a bar's "
               "close would award the strategy a price it could not have had. "
               "Filling a gapped bar at its open rather than at the level is "
               "the honest treatment P814 measured and found small.",
        "bias": "against the strategy, slightly",
    },
    {
        "question": "One bar breaches both OR extremes. Which side?",
        "decision": "Long, by fixed convention. The count is reported and the "
                    "whole study is re-run with the opposite convention.",
        "why": "Live, two resting orders sit either side and one filled first; "
               "five-minute OHLC does not record which. A skip would remove "
               "the most volatile sessions and bias the population. Fixing the "
               "convention and measuring the sensitivity is the only honest "
               "option.",
        "bias": "unknown by construction — measured, not assumed",
    },
    {
        "question": "Where is the stop?",
        "decision": "The opposite extreme of the opening range.",
        "why": "It is the only level the rule names. It also makes risk equal "
               "to OR width, which is what Phase 2 is about: OR width and cost "
               "burden are the same variable seen twice.",
        "bias": "neutral",
    },
    {
        "question": "What does the 11:00 cutoff cut off?",
        "decision": "New entries. The last eligible bar is the one beginning "
                    "10:55. A position already open runs to its stop, its "
                    "target, or the close.",
        "why": "The brief lists the cutoff beside OR length and RR, which are "
               "entry parameters. The alternative reading — liquidate at 11:00 "
               "— is implemented as `liquidate_at_cutoff` and measured, because "
               "the two readings are not close and the brief does not choose.",
        "bias": "the measured alternative is reported beside the baseline",
    },
    {
        "question": "Stop and target inside the same bar. Which first?",
        "decision": "The stop.",
        "why": "P804's convention, carried unchanged through P809, P813 and "
               "P814. Five-minute OHLC does not record the path, and assuming "
               "the target would manufacture wins the data cannot support.",
        "bias": "against the strategy",
    },
    {
        "question": "The opening range is narrower than one cent.",
        "decision": "No trade, counted.",
        "why": "Entry and stop would sit inside one quote. P804's rule, kept.",
        "bias": "neutral",
    },
    {
        "question": "Neither side breaks out before 11:00.",
        "decision": "No trade, counted as `no_breakout`.",
        "why": "This is the rule working, not a gap in the data. It is also "
               "the largest single difference from P804, which trades every "
               "admissible session, and it means trade count is itself a "
               "result rather than a constant.",
        "bias": "neutral",
    },
]


@dataclass(slots=True)
class Trade30:
    """One session's thirty-minute breakout, with the whole post-entry path."""

    symbol: str
    asset_class: str
    day: str
    weekday: int                 # 0 = Monday
    direction: int               # +1 long, -1 short
    entry: float
    stop: float
    risk: float                  # = OR width in price
    or_high: float
    or_low: float
    or_open: float
    or_close: float
    session_close: float
    entry_bar: int               # index into the 78-bar session
    gross_r: float
    exit_reason: str             # stop | target | close | cutoff
    exit_bar: int
    mae_r: float                 # worst excursion against, in R
    mfe_r: float                 # best excursion for, in R
    bars_to_exit: int
    ambiguous_entry: bool        # the entry bar breached both extremes
    gapped_entry_r: float        # R given away at the fill, 0 when clean
    up: array = field(default_factory=lambda: array("d"))
    dn: array = field(default_factory=lambda: array("d"))
    cl: array = field(default_factory=lambda: array("d"))
    split: str = ""

    @property
    def or_width_pct(self) -> float:
        return self.risk / self.entry if self.entry else float("nan")

    def burden_per_cent(self) -> float:
        """R lost per one cent of round-trip cost per share."""
        return 0.01 / self.risk if self.risk else float("nan")

    @property
    def minutes_to_entry(self) -> int:
        """Minutes after 10:00 that the breakout happened."""
        return (self.entry_bar - OR_BARS) * 5


NO_TRADE = ("short_session", "sub_tick_range", "no_breakout")


def _walk(s, direction: int, entry: float, stop: float, start: int,
          *, liquidate_at_cutoff: bool):
    """Resolve one entered trade over the rest of the session."""
    risk = (entry - stop) * direction
    up, dn, cl = array("d"), array("d"), array("d")
    exit_r, reason, exit_bar = None, "", -1
    last = CUTOFF_BAR - 1 if liquidate_at_cutoff else len(s.bars) - 1
    for i in range(start, last + 1):
        bar = s.bars[i]
        fav = ((bar.high - entry) if direction > 0 else (entry - bar.low)) / risk
        adv = ((bar.low - entry) if direction > 0 else (entry - bar.high)) / risk
        up.append(fav)
        dn.append(adv)
        cl.append(((bar.close - entry) * direction) / risk)
        if exit_r is None:
            if adv <= -1.0:                      # the stop wins a tied bar
                exit_r, reason, exit_bar = -1.0, "stop", i
            elif fav >= TARGET_R:
                exit_r, reason, exit_bar = TARGET_R, "target", i
    if exit_r is None:
        exit_r = cl[-1] if cl else 0.0
        reason = "cutoff" if liquidate_at_cutoff else "close"
        exit_bar = last
    resolved = exit_bar - start + 1
    return {
        "gross_r": exit_r, "exit_reason": reason, "exit_bar": exit_bar,
        "mae_r": min(dn[:resolved]) if resolved else 0.0,
        "mfe_r": max(up[:resolved]) if resolved else 0.0,
        "bars_to_exit": resolved,
        "up": up, "dn": dn, "cl": cl,
    }


def run_session(s, *, long_on_ambiguous: bool = True,
                liquidate_at_cutoff: bool = False):
    """The rule on one session. Returns a Trade30 or a no-trade reason."""
    if len(s.bars) < BARS_PER_SESSION:
        return "short_session"
    opening = s.bars[:OR_BARS]
    hi = max(b.high for b in opening)
    lo = min(b.low for b in opening)
    width = hi - lo
    if width < MIN_STOP:
        return "sub_tick_range"

    for i in range(OR_BARS, CUTOFF_BAR):
        bar = s.bars[i]
        broke_up = bar.high >= hi
        broke_dn = bar.low <= lo
        if not (broke_up or broke_dn):
            continue
        ambiguous = broke_up and broke_dn
        if ambiguous:
            direction = 1 if long_on_ambiguous else -1
        else:
            direction = 1 if broke_up else -1
        level = hi if direction > 0 else lo
        # a bar that opens through the level fills at the open, not the level
        entry = max(level, bar.open) if direction > 0 else min(level, bar.open)
        stop = lo if direction > 0 else hi
        risk = (entry - stop) * direction
        if risk < MIN_STOP:
            # the gap-open swallowed the whole range; not placeable
            return "sub_tick_range"
        gapped = abs(entry - level) / width
        got = _walk(s, direction, entry, stop, i,
                    liquidate_at_cutoff=liquidate_at_cutoff)
        y, m, d = int(s.day[:4]), int(s.day[5:7]), int(s.day[8:10])
        return Trade30(
            symbol=s.symbol, asset_class="", day=s.day,
            weekday=date(y, m, d).weekday(),
            direction=direction, entry=entry, stop=stop, risk=risk,
            or_high=hi, or_low=lo, or_open=opening[0].open,
            or_close=opening[-1].close, session_close=s.bars[-1].close,
            entry_bar=i, ambiguous_entry=ambiguous, gapped_entry_r=gapped,
            **got,
        )
    return "no_breakout"


def build(*, long_on_ambiguous: bool = True,
          liquidate_at_cutoff: bool = False) -> tuple[list[Trade30], dict]:
    key = api_key(REPO / "apps" / "core" / ".env")
    out: list[Trade30] = []
    skipped: dict[str, int] = dict.fromkeys(NO_TRADE, 0)
    per_symbol: dict[str, dict] = {}
    for symbol, cls in UNIVERSE:
        if not (CACHE / f"{symbol}-{YEARS.start}.json").exists():
            continue
        raw = load(key, symbol, YEARS, CACHE)
        built = full_sessions(sessions(symbol, raw), expected=BARS_PER_SESSION)
        got, miss = 0, dict.fromkeys(NO_TRADE, 0)
        for s in built:
            r = run_session(s, long_on_ambiguous=long_on_ambiguous,
                            liquidate_at_cutoff=liquidate_at_cutoff)
            if isinstance(r, str):
                miss[r] += 1
                skipped[r] += 1
                continue
            r.asset_class = cls
            out.append(r)
            got += 1
        per_symbol[symbol] = {"sessions": len(built), "trades": got, **miss}
        print(f"  {symbol:6s} {len(built):5,d} sessions -> {got:5,d} trades "
              f"({got / max(1, len(built)):.1%})  no_breakout={miss['no_breakout']:,}",
              flush=True)
    out.sort(key=lambda t: (t.day, t.symbol))
    return out, {"skipped": skipped, "per_symbol": per_symbol}


def build_cached(**kw) -> tuple[list[Trade30], dict]:
    if not kw and STORE.exists():
        try:
            return pickle.loads(STORE.read_bytes())
        except Exception:
            pass
    got = build(**kw)
    if not kw:
        STORE.write_bytes(pickle.dumps(got, protocol=5))
    return got
