"""P818 tape — sessions, not bars.

Every phase of this programme reads the same object: a *session*, which
is one instrument on one Eastern calendar day, carrying its regular-hours
bars, the overnight bars that preceded them, and a pointer back through
its own history. Building that once and sharing it is what makes a
nineteen-phase programme affordable; the alternative is each phase
re-deriving the day from raw candles and quietly disagreeing with its
neighbours about where the day starts.

**Two resolutions, and an honest gap.** The cached panel is
five-minute, which supports every opening-range length the brief names
except 1m and 3m. A one-minute tape exists only for the four CME
contracts, because those are the only instruments on which a
one-minute opening range would ever be deployed. So the atlas is
five-minute across twenty-eight instruments and one-minute across four,
and no cell mixes the two.

**The session boundary is a decision, not a fact.** 09:30 to 16:00
Eastern is the US regular session for equity index products. It is not
the session for gold, which trades a pit session, nor for FX, which has
none. P817 established that applying a US clock to a non-US instrument
measures nothing, and that finding is what justifies using one clock
here: the question is what the US open does, so the US open is the
anchor and instruments are judged on whether they respond to it.
"""

from __future__ import annotations

import json
import pickle
from array import array
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad")
CACHE_5M = SCRATCH / "p816" / "cache"
CACHE_1M = SCRATCH / "p818" / "cache1m"
# P804's cache holds sixteen US equity ETFs back to 2008 at the same
# five-minute resolution. It is regular-hours only, so those sessions
# have no overnight bars and every Phase 5 feature is absent for them —
# which is a limitation of the source, not of the instrument, and is
# why the era comparison in Phase 19 is drawn on price behaviour rather
# than on the overnight layer.
CACHE_5M_ETF = SCRATCH / "p804" / "cache"

# Regular trading hours, Eastern. The open bar is the one stamped 09:30;
# the last bar of the session is the one stamped 15:55 at five minutes
# and 15:59 at one minute, so the close is 16:00 either way.
RTH_OPEN_MIN = 9 * 60 + 30
RTH_CLOSE_MIN = 16 * 60

# A session is only usable if the vendor served the whole of it. A day
# short of bars is a half day, an outage or a holiday, and each of those
# is a different animal from a full session; none of them belongs in a
# panel that asks what the open does.
FULL_5M = 78
FULL_1M = 390

# An instrument needs a real US trading history to be in a US-session
# study. P817 dropped the European indices for having a couple of
# hundred complete sessions out of twenty-seven hundred; this threshold
# makes that a rule rather than a judgement, and it also catches the
# reason those series are thin in the first place.
MIN_US_SESSIONS = 1000

# A session whose high is more than three times its low did not happen.
# The vendor's DE30/EUR series carries both an 826 and a 23,471 inside
# one day — two different price scales spliced together — and the
# resulting sessions produced the highest opening-range expectancy in
# the entire panel, +0.1288 R, better than NQ. A corrupted series makes
# a wonderful breakout strategy. Guarding on the ratio catches the
# splice wherever else it hides, and the count of what it removes is
# reported rather than swallowed.
MAX_SESSION_RATIO = 3.0


class Session:
    """One instrument, one Eastern date, regular hours plus its overnight.

    The bar columns are parallel arrays rather than a list of objects
    because the engine bisects over derived running extremes and never
    over the bars themselves; arrays keep three million bars inside a
    few hundred megabytes and keep the inner loops free of attribute
    lookups.
    """

    __slots__ = ("c", "day", "h", "l", "minute", "o", "on_c", "on_h",
                 "on_l", "on_m", "on_o", "on_v", "prev_close", "symbol",
                 "v", "weekday")

    def __init__(self, symbol, day, cols, minute, overnight, on_minute,
                 prev_close):
        self.symbol = symbol
        self.day = day
        self.o, self.h, self.l, self.c, self.v = cols
        self.minute = minute
        (self.on_o, self.on_h, self.on_l, self.on_c,
         self.on_v) = overnight
        self.on_m = on_minute
        self.prev_close = prev_close
        self.weekday = datetime.strptime(day, "%Y-%m-%d").weekday()

    def __len__(self):
        return len(self.o)

    @property
    def high(self):
        return max(self.h)

    @property
    def low(self):
        return min(self.l)

    @property
    def close(self):
        return self.c[-1]

    def bars_for(self, minutes: int, step: int) -> int:
        """How many bars of this session make an opening range of N minutes."""
        return max(1, minutes // step)


def _eastern_parts(ts: str) -> tuple[str, int]:
    """(Eastern date, minutes past Eastern midnight) for a UTC stamp."""
    t = ts[:19].replace("T", " ")
    d = datetime.strptime(t, "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
    e = d.astimezone(EASTERN)
    return e.strftime("%Y-%m-%d"), e.hour * 60 + e.minute


def _minute_to_eastern(m: int) -> tuple[str, int]:
    e = (EPOCH + timedelta(minutes=m)).astimezone(EASTERN)
    return e.strftime("%Y-%m-%d"), e.hour * 60 + e.minute


def _cache_dir(slug: str) -> Path:
    """Whichever cache holds this instrument. The panel one wins a tie."""
    for d in (CACHE_5M, CACHE_5M_ETF):
        if any(d.glob(f"{slug}-20??.json")):
            return d
    return CACHE_5M


def _raw_5m(slug: str, years):
    """Cached five-minute rows for one instrument, oldest first."""
    d = _cache_dir(slug)
    for y in years:
        p = d / f"{slug}-{y}.json"
        if not p.exists():
            continue
        yield from json.loads(p.read_text())


def _raw_1m(slug: str, years):
    """Cached one-minute columns for one instrument, oldest first."""
    for y in years:
        p = CACHE_1M / f"{slug}-1m-{y}.pkl"
        if not p.exists():
            continue
        with open(p, "rb") as fh:
            d = pickle.load(fh)
        m, o, h, low, c, v = d["m"], d["o"], d["h"], d["l"], d["c"], d["v"]
        for i in range(len(m)):
            yield m[i], o[i], h[i], low[i], c[i], v[i]


YEARS = range(2016, 2027)
ETF_YEARS = range(2008, 2027)
ETFS = ("SPY", "QQQ", "IWM", "DIA", "GLD", "SLV", "TLT", "HYG", "EEM",
        "XLF", "XLE", "SMH", "GDX", "SOXL", "TQQQ")


def load(symbol: str, *, step: int = 5, years=YEARS,
         min_sessions: int = MIN_US_SESSIONS) -> list[Session]:
    """Every complete regular session this instrument has, in date order.

    Incomplete days are dropped rather than padded. Padding a half day
    to full length invents bars, and dropping it loses a real session —
    but an invented bar can be traded by the engine and a missing day
    cannot, so dropping is the error that stays visible.
    """
    slug = symbol.replace("/", "").replace(".", "")
    want = FULL_1M if step == 1 else FULL_5M
    days: dict[str, dict] = {}
    order: list[str] = []

    if step == 1:
        rows = ((*_minute_to_eastern(m), o, h, lo, c, v)
                for m, o, h, lo, c, v in _raw_1m(slug, years))
    else:
        rows = ((*_eastern_parts(str(r["ts"])), float(r["open"]),
                 float(r["high"]), float(r["low"]), float(r["close"]),
                 float(r.get("volume") or 0.0))
                for r in _raw_5m(slug, years))

    for day, mins, o, h, lo, c, v in rows:
        d = days.get(day)
        if d is None:
            d = days[day] = {"rth": [], "pre": [], "post": []}
            order.append(day)
        # Three buckets, not two, and the reason is a leak this code
        # carried until P819 found it. Bucketing by Eastern date puts
        # *everything* outside 09:30-16:00 on that date into one
        # "overnight" pile -- which includes the bars from 16:00 to
        # midnight, i.e. the hours AFTER the session being described.
        # An overnight high or low computed that way can be set by a
        # print that happened after the close, so a feature named
        # "distance from the open to the overnight low" knew which way
        # the session had already gone. On NQ.F for 2018-06-07 the
        # overnight low was 7142.25, made after 16:00, against a session
        # close of 7154.50.
        #
        # The overnight preceding a session is the previous date's
        # post-close bars followed by this date's pre-open bars, and
        # that is what `load` now assembles.
        if RTH_OPEN_MIN <= mins < RTH_CLOSE_MIN:
            d["rth"].append((mins, o, h, lo, c, v))
        elif mins < RTH_OPEN_MIN:
            d["pre"].append((mins, o, h, lo, c, v))
        else:
            d["post"].append((mins, o, h, lo, c, v))

    out: list[Session] = []
    rejected = 0
    prev_close = None
    prev_day: str | None = None
    for day in order:
        d = days[day]
        rth = sorted(d["rth"])
        if len(rth) != want:
            # A short day still updates nothing: its close is not a
            # reference the next session should lean on.
            continue
        # Only a *complete* session can be judged for a price-scale
        # splice; an empty or half day is a different rejection and
        # counting the two together makes the data-quality number
        # meaningless.
        hi_ = max(r[2] for r in rth)
        lo_ = min(r[3] for r in rth)
        if lo_ <= 0 or hi_ / lo_ > MAX_SESSION_RATIO:
            rejected += 1
            continue
        # The overnight that PRECEDES this session: yesterday's
        # post-close bars, then this morning's pre-open bars. Minutes
        # from the previous date are shifted back by a day so the
        # window reads in order and a wrap-around test still works.
        prev = days.get(prev_day, {}).get("post", []) if prev_day else []
        on = ([(m - 1440, *rest) for m, *rest in sorted(prev)]
              + sorted(d["pre"]))
        cols = tuple(array("d", [r[i] for r in rth]) for i in (1, 2, 3, 4, 5))
        oncols = tuple(array("d", [r[i] for r in on]) for i in (1, 2, 3, 4, 5))
        out.append(Session(symbol, day, cols, array("i", [r[0] for r in rth]),
                           oncols, array("i", [r[0] for r in on]),
                           prev_close))
        prev_close = cols[3][-1]
        prev_day = day
    REJECTED[symbol] = rejected
    return out if len(out) >= min_sessions else []


# Sessions thrown out by the price-scale guard, per instrument. Read
# after loading; a non-zero count is a data-quality finding.
REJECTED: dict[str, int] = {}

SESSIONS = SCRATCH / "p818" / "sessions"


def cached(symbol: str, *, step: int = 5, **kw) -> list[Session]:
    """`load`, but parsed once. Nineteen phases read the same sessions.

    Re-parsing 2.9 GB of vendor JSON on every phase costs more than the
    analysis does, so the built sessions are pickled the first time and
    read back after. The cache key includes the resolution because a
    one-minute session and a five-minute session of the same day are
    different objects with the same name.
    """
    SESSIONS.mkdir(parents=True, exist_ok=True)
    slug = symbol.replace("/", "").replace(".", "")
    p = SESSIONS / f"{slug}-{step}m-v4.pkl"
    if p.exists():
        with open(p, "rb") as fh:
            return pickle.load(fh)
    out = load(symbol, step=step, **kw)
    with open(p, "wb") as fh:
        pickle.dump(out, fh, protocol=5)
    return out


def universe_5m() -> list[str]:
    """Instruments with a five-minute cache, in inventory order."""
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p817"))
    from inventory import UNIVERSE
    from inventory import slug as _slug
    return [s for s, _c, _w, _b in UNIVERSE
            if (CACHE_5M / f"{_slug(s)}-2023.json").exists()]


def universe_etf() -> list[str]:
    """The long-history equity panel: 2008 to 2026, regular hours only."""
    return [s for s in ETFS
            if (CACHE_5M_ETF / f"{s}-2009.json").exists()]


def universe_1m() -> list[str]:
    return [s for s in ("ES.F", "NQ.F", "GC.F", "SI.F")
            if (CACHE_1M / f"{s.replace('.', '')}-1m-2023.pkl").exists()]
