"""P911 tape — minute bars to exchange sessions.

Two feeds, never mixed inside one result:
* HistData M1 (PRIMARY; `hd_sessions`): BID bars, timestamps in EST
  WITHOUT daylight saving (UTC-5 all year). Used for every return.
* Dukascopy M1 BID+ASK (`sessions`): only the 2015-16 sample cached
  before the feed throttled; used solely to measure quoted spreads for
  the conservative cost scenario (discovery period).

A Session is one instrument on one exchange-local trading day, holding
the regular-hours minute bars only (US indices 09:30-16:00
America/New_York; GER40 09:00-17:30 Europe/Berlin). Bar i covers
[open + i min, open + i + 1 min). DST is handled by converting each
session's local open to UTC with zoneinfo, never by a fixed offset.

Prices are kept per side (bid and ask OHLC) because fills are taken on
the executable side; `mid` arrays are derived for gross (frictionless)
results only. Nothing here looks beyond the session it builds, except
`prev` links that point BACKWARD to earlier sessions.
"""

from __future__ import annotations

import lzma
import struct
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

SCRATCH = Path("/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
               "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/duka")
POINT = {"USA500IDXUSD": 1e-3, "USATECHIDXUSD": 1e-3, "USA30IDXUSD": 1e-3,
         "DEUIDXEUR": 1e-3}
NAME = {"USA500IDXUSD": "US500", "USATECHIDXUSD": "US100",
        "USA30IDXUSD": "US30", "DEUIDXEUR": "GER40"}
CLOCK = {  # tz, local open, session minutes
    "US": (ZoneInfo("America/New_York"), time(9, 30), 390),
    "DE": (ZoneInfo("Europe/Berlin"), time(9, 0), 510),
}
VENUE = {"USA500IDXUSD": "US", "USATECHIDXUSD": "US", "USA30IDXUSD": "US",
         "DEUIDXEUR": "DE"}
REC = struct.Struct(">IIIIIf")


HD_VENUE = {"SPXUSD": "US", "NSXUSD": "US", "GRXEUR": "DE"}
HD_NAME = {"SPXUSD": "US500", "NSXUSD": "US100", "GRXEUR": "GER40"}
HD_DIR = SCRATCH.parent / "hd"
EST = timedelta(hours=5)                 # HistData's documented clock: UTC-5
# HistData documents "EST WITHOUT Day Light Savings", but P911's
# cross-check against Dukascopy (UTC) found the SPXUSD 2015 summer bars
# one hour off under that reading and aligned under New York local time.
# The convention per pair is therefore MEASURED (run.py audit, the open-
# volatility spike and the Dukascopy cross-correlation), not assumed.
# Finer measurement (clock_signatures.py; run.py clock): the convention
# CHANGED. Through 2018 the stamps are New York wall time (Dukascopy
# cross-correlation 0.96 at lag 0 in the 2015 US-EU DST gap weeks; the
# CME halt at a constant 17:00 and the Xetra open at 04:00 file time in
# those weeks). From 2019 they are UTC-5 switching on EUROPEAN DST dates,
# i.e. London time minus five hours ("EST_EU"): the halt moves to 15:14
# and the Xetra open to 03:00 in the gap weeks. The change happened in
# December 2018, when both clocks coincide.
LONDON = ZoneInfo("Europe/London")
NEW_YORK = ZoneInfo("America/New_York")
HD_TZ = {"SPXUSD": "MEASURED", "NSXUSD": "MEASURED", "GRXEUR": "MEASURED"}
HD_SWITCH_YEAR = 2019
VALID_SHARE = 0.95


@dataclass
class Bars:
    """One exchange-local session of minute bars (bid as the mid proxy)."""
    inst: str
    day: date
    o: list
    h: list
    l: list  # noqa: E741
    c: list
    filled: int = 0                       # minutes forward-filled
    prev: Bars | None = None

    def __len__(self):
        return len(self.o)


HD_UTC_HOURS = {"US": (12, 22), "DE": (5, 17)}   # covers both DST states


def _hd_rows(pair, years, tz=None):
    """utc-minute-epoch -> (o, h, l, c) for HistData rows in `years` whose
    UTC hour can belong to the venue's session (memory only; the session
    builder applies the exact window)."""
    lo_h, hi_h = HD_UTC_HOURS[HD_VENUE[pair]]
    tz = HD_TZ[pair] if tz is None else tz
    import io
    import zipfile
    out = {}
    files = sorted(HD_DIR.glob(f"{pair}_*.zip"))
    for f in files:
        tag = f.stem.split("_")[1]
        if int(tag[:4]) not in years:
            continue
        with zipfile.ZipFile(f) as z:
            name = next(n for n in z.namelist() if n.endswith(".csv"))
            for line in io.TextIOWrapper(z.open(name), encoding="ascii"):
                ts, o, h, lo, c, _ = line.rstrip().split(";")
                wall = datetime(int(ts[:4]), int(ts[4:6]), int(ts[6:8]),
                                int(ts[9:11]), int(ts[11:13]))
                if tz == "MEASURED":
                    if wall.year < HD_SWITCH_YEAR:
                        utc = wall.replace(tzinfo=NEW_YORK).astimezone(UTC)
                    else:
                        utc = wall.replace(tzinfo=UTC) + EST
                        if LONDON.utcoffset(utc.replace(tzinfo=None)):
                            utc -= timedelta(hours=1)
                elif tz == "EST":
                    utc = wall.replace(tzinfo=UTC) + EST
                elif tz == "EST_EU":
                    utc = wall.replace(tzinfo=UTC) + EST
                    if LONDON.utcoffset(utc.replace(tzinfo=None)):
                        utc -= timedelta(hours=1)
                else:
                    utc = wall.replace(tzinfo=tz).astimezone(UTC)
                if not lo_h <= utc.hour < hi_h:
                    continue
                out[int(utc.timestamp()) // 60] = (float(o), float(h), float(lo), float(c))
    return out


def hd_sessions(pair, start, end, tz=None):
    """Valid sessions for local weekdays in [start, end], linked backwards.

    Validity (frozen in 03-preregistration): the session's first minute is
    present and at least 95% of its minutes are present; missing minutes
    are forward-filled as flat bars at the previous close. Half-days and
    holidays fail the 95% rule. One year of lookback before `start` is
    loaded so the first sessions have their 20-session history.
    """
    vtz, t_open, n = CLOCK[HD_VENUE[pair]]
    rows = _hd_rows(pair, range(start.year - 1, end.year + 1), tz)
    out, prev = [], None
    d = date(start.year - 1, 1, 1)
    while d <= end:
        if d.weekday() < 5:
            o_utc = datetime.combine(d, t_open, tzinfo=vtz).astimezone(UTC)
            k0 = int(o_utc.timestamp()) // 60
            first = rows.get(k0)
            if first is not None:
                o, h, lo, c, fill = [], [], [], [], 0
                last = first[3]
                for i in range(n):
                    r = rows.get(k0 + i)
                    if r is None:
                        fill += 1
                        r = (last, last, last, last)
                    o.append(r[0]); h.append(r[1]); lo.append(r[2]); c.append(r[3])  # noqa: E702
                    last = r[3]
                if fill <= (1 - VALID_SHARE) * n:
                    b = Bars(HD_NAME[pair], d, o, h, lo, c, fill, prev)
                    prev = b
                    if d >= start:
                        out.append(b)
        d += timedelta(days=1)
    return out


def decode(blob: bytes, point: float):
    """bi5 minute candles -> list of (sec_of_day, o, h, l, c, vol)."""
    if not blob:
        return []
    raw = lzma.decompress(blob)
    out = []
    for k in range(len(raw) // REC.size):
        t, o, c, lo, hi, v = REC.unpack_from(raw, k * REC.size)
        out.append((t, o * point, hi * point, lo * point, c * point, v))
    return out


@dataclass
class Session:
    sym: str
    day: date                      # exchange-local date
    open_utc: datetime
    bo: list = field(default_factory=list)   # bid open/high/low/close
    bh: list = field(default_factory=list)
    bl: list = field(default_factory=list)
    bc: list = field(default_factory=list)
    ao: list = field(default_factory=list)   # ask
    ah: list = field(default_factory=list)
    al: list = field(default_factory=list)
    ac: list = field(default_factory=list)
    vol: list = field(default_factory=list)
    prev: Session | None = None

    def __len__(self):
        return len(self.bo)

    def mid(self, f, i):
        b = getattr(self, "b" + f)[i]
        a = getattr(self, "a" + f)[i]
        return (a + b) / 2.0

    @property
    def mh(self):
        return [(a + b) / 2 for a, b in zip(self.ah, self.bh, strict=True)]

    @property
    def ml(self):
        return [(a + b) / 2 for a, b in zip(self.al, self.bl, strict=True)]


def _load_day(sym, day, side):
    p = SCRATCH / sym / f"{day:%Y}" / f"{day:%m}" / f"{day:%d}_{side}.bi5"
    if not p.exists():
        return None
    return decode(p.read_bytes(), POINT[sym])


def build_session(sym, day):
    """The regular-hours session for exchange-local `day`, or None.

    Quality rule (frozen in 03-preregistration): a session is valid only
    if every one of its minutes is present on both sides and at least
    90% of them carry positive bid volume (a quoted-but-untraded holiday
    or early close fails this) and every ask >= bid.
    """
    tz, t_open, n = CLOCK[VENUE[sym]]
    open_local = datetime.combine(day, t_open, tzinfo=tz)
    open_utc = open_local.astimezone(UTC)
    utc_day = open_utc.date()
    bid, ask = _load_day(sym, utc_day, "BID"), _load_day(sym, utc_day, "ASK")
    if not bid or not ask:
        return None
    base = int((open_utc - datetime.combine(utc_day, time(0), tzinfo=UTC)).total_seconds())
    bmap = {r[0]: r for r in bid}
    amap = {r[0]: r for r in ask}
    s = Session(sym=sym, day=day, open_utc=open_utc)
    traded = 0
    for i in range(n):
        t = base + 60 * i
        b, a = bmap.get(t), amap.get(t)
        if b is None or a is None:
            return None
        if a[1] < b[1] or a[4] < b[4]:
            return None
        s.bo.append(b[1]); s.bh.append(b[2]); s.bl.append(b[3]); s.bc.append(b[4])  # noqa: E702
        s.ao.append(a[1]); s.ah.append(a[2]); s.al.append(a[3]); s.ac.append(a[4])  # noqa: E702
        s.vol.append(b[5])
        traded += b[5] > 0
    if traded < 0.9 * n:
        return None
    return s


def sessions(sym, start, end):
    """Valid sessions for weekdays in [start, end], linked backwards."""
    out, prev = [], None
    d = start
    while d <= end:
        if d.weekday() < 5:
            s = build_session(sym, d)
            if s is not None:
                s.prev = prev
                out.append(s)
                prev = s
        d += timedelta(days=1)
    return out
