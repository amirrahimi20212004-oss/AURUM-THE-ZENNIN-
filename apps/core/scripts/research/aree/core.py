"""AREE pilot core: sessions, the canonical OPEN_DRIFT rule, execution, and
the pre-entry feature vector.

Conventions are P911/P912's, kept on purpose so results are comparable:
* bar 0 is the 09:30 ET one-minute bar; a bar is labelled by its start;
* signal d = sign(close of bar 4 - open of bar 0); entry at the open of
  bar 5 (09:35:00); stop 0.5 x D20 from the fill; no target; market exit at
  the open of bar 385 (15:55); one trade per instrument per session;
* stop-first on any bar, gap-through stop fills, one spread per round trip;
* P912's repair rule: a session is usable only if all 390 minutes exist.
  Nothing is forward-filled, so no fill can land on a fabricated price.

Every feature is computed from `View(s, 5)` (bars 0-4 only) and from
EARLIER sessions through `s.prev`. Indexing bar >= 5 raises. The test
suite poisons every bar >= 5 and every later session and requires the
identical feature vector.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
N_BARS = 390
ENTRY_BAR = 5
EXIT_BAR = N_BARS - 5
STOP_MULT = 0.5
LOOKBACK = 20


@dataclass
class Session:
    sym: str
    day: str
    o: list[float]
    h: list[float]
    l: list[float]  # noqa: E741
    c: list[float]
    v: list[float]
    prev: Session | None = field(default=None, repr=False)

    def __len__(self) -> int:
        return len(self.o)


def sessions(
    sym: str, rows: list[dict[str, object]]
) -> tuple[list[Session], dict[str, int]]:
    """Group vendor rows into complete 09:30-15:59 ET sessions.

    Returns (valid sessions in date order with `prev` links, audit counts).
    Incomplete sessions (early closes, outages) are dropped, never filled.
    `prev` links only valid sessions, as P911 does."""
    by: dict[str, dict[int, tuple[float, float, float, float, float]]] = {}
    dup = 0
    for r in rows:
        ts = str(r["ts"])[:19].replace("T", " ")
        t = (
            datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
            .replace(tzinfo=UTC)
            .astimezone(ET)
        )
        k = (t.hour * 60 + t.minute) - (9 * 60 + 30)
        if not 0 <= k < N_BARS:
            continue
        d = t.date().isoformat()
        bars = by.setdefault(d, {})
        if k in bars:
            dup += 1
            continue
        bars[k] = (
            float(r["open"]),
            float(r["high"]),
            float(r["low"]),  # type: ignore[arg-type]
            float(r["close"]),
            float(r.get("volume") or 0.0),
        )  # type: ignore[arg-type]
    out: list[Session] = []
    audit = {"days_seen": len(by), "incomplete": 0, "duplicates": dup, "bad_ohlc": 0}
    prev = None
    for d in sorted(by):
        bars = by[d]
        if len(bars) != N_BARS:
            audit["incomplete"] += 1
            continue
        seq = [bars[i] for i in range(N_BARS)]
        if any(not (b[2] <= min(b[0], b[3]) and b[1] >= max(b[0], b[3])) for b in seq):
            audit["bad_ohlc"] += 1
            continue
        s = Session(
            sym,
            d,
            [b[0] for b in seq],
            [b[1] for b in seq],
            [b[2] for b in seq],
            [b[3] for b in seq],
            [b[4] for b in seq],
            prev,
        )
        out.append(s)
        prev = s
    audit["valid"] = len(out)
    return out, audit


class View:
    """Truncated read access: bars >= upto raise IndexError."""

    def __init__(self, s: Session, upto: int) -> None:
        self.s, self.n = s, upto

    def _chk(self, i: int) -> None:
        if i < 0 or i >= self.n:
            raise IndexError(f"bar {i} not available before bar {self.n}")

    def o(self, i: int) -> float:
        self._chk(i)
        return self.s.o[i]

    def h(self, i: int) -> float:
        self._chk(i)
        return self.s.h[i]

    def l(self, i: int) -> float:  # noqa: E743
        self._chk(i)
        return self.s.l[i]

    def c(self, i: int) -> float:
        self._chk(i)
        return self.s.c[i]

    def v(self, i: int) -> float:
        self._chk(i)
        return self.s.v[i]


def prior(s: Session, n: int) -> list[Session] | None:
    out, p = [], s.prev
    while p is not None and len(out) < n:
        out.append(p)
        p = p.prev
    return out if len(out) == n else None


def _rng(s: Session) -> float:
    return max(s.h) - min(s.l)


def dn(s: Session, n: int) -> float | None:
    pr = prior(s, n)
    return None if pr is None else sum(_rng(p) for p in pr) / n


# ------------------------------------------------------------- the rule
@dataclass(frozen=True)
class Trade:
    direction: int
    stop_dist: float


def open_drift(s: Session) -> Trade | None:
    """EDGE OPEN_DRIFT V1, canonical (P911 rules.open_drift defaults)."""
    v = View(s, ENTRY_BAR)
    d20 = dn(s, LOOKBACK)
    if d20 is None or d20 <= 0:
        return None
    move = v.c(ENTRY_BAR - 1) - v.o(0)
    if move == 0:
        return None
    return Trade(1 if move > 0 else -1, STOP_MULT * d20)


# ---------------------------------------------------------- execution
COSTS = {  # round-trip bp of price, extra stop slippage bp
    "gross": (0.0, 0.0),
    "optimistic": (0.3, 0.0),
    "base": (1.0, 0.5),
    "conservative": (2.0, 1.0),
}


def resolve(s: Session, t: Trade, rt_bp: float, stop_bp: float) -> dict[str, object]:
    """P911 sim.resolve semantics with stop_dist from the actual fill."""
    ref = s.o[ENTRY_BAR]
    half, slip = rt_bp * 1e-4 * ref / 2, stop_bp * 1e-4 * ref
    d = t.direction
    entry = s.o[ENTRY_BAR] + d * half
    stop = entry - d * t.stop_dist
    risk = t.stop_dist
    for j in range(ENTRY_BAR, EXIT_BAR):
        if (d > 0 and s.l[j] <= stop) or (d < 0 and s.h[j] >= stop):
            fill = min(stop, s.o[j]) if d > 0 else max(stop, s.o[j])
            px = fill - d * (half + slip)
            return {
                "r": (px - entry) * d / risk,
                "reason": "stop",
                "bars": j - ENTRY_BAR + 1,
            }
    px = s.o[EXIT_BAR] - d * half
    return {
        "r": (px - entry) * d / risk,
        "reason": "time",
        "bars": EXIT_BAR - ENTRY_BAR,
    }


# ----------------------------------------------------------- features
def _tom(day: date) -> int:
    """Turn of month by WEEKDAY calendar (known ex ante; holidays ignored):
    first three or last two weekdays of the month."""
    last = calendar.monthrange(day.year, day.month)[1]
    wd = [
        date(day.year, day.month, k)
        for k in range(1, last + 1)
        if date(day.year, day.month, k).weekday() < 5
    ]
    return int(day in wd[:3] or day in wd[-2:])


def _opex(day: date) -> int:
    fridays = [k for k in range(1, 22) if date(day.year, day.month, k).weekday() == 4]
    return int(day.weekday() == 4 and day.day == fridays[2])


def features(s: Session, t: Trade) -> dict[str, object]:
    """Pre-entry feature vector, as of 09:35:00 ET. None = not computable."""
    v = View(s, ENTRY_BAR)
    d = t.direction
    day = date.fromisoformat(s.day)
    d20 = t.stop_dist / STOP_MULT
    d100 = dn(s, 100)
    p = s.prev
    pr20 = prior(s, 20)
    pr250 = prior(s, 250)
    o0, c4 = v.o(0), v.c(ENTRY_BAR - 1)
    hi5 = max(v.h(i) for i in range(ENTRY_BAR))
    lo5 = min(v.l(i) for i in range(ENTRY_BAR))
    vol5 = sum(v.v(i) for i in range(ENTRY_BAR))
    f: dict[str, object] = {
        "dow": day.weekday(),
        "tom": _tom(day),
        "opex": _opex(day),
        "sig_strength": abs(c4 - o0) / d20,
        "or_width": (hi5 - lo5) / d20,
        "consistency": sum(1 for i in range(ENTRY_BAR) if (v.c(i) - v.o(i)) * d > 0),
        "vol_ratio": None,
        "gap_aligned": None,
        "gap_abs": None,
        "vol_expansion": None if d100 is None else d20 / d100,
        "vol_level_pct": None,
        "trend_aligned": None,
        "prev_range": None,
        "prev_ret_aligned": None,
        "loc_vs_prior": None,
    }
    if pr20 is not None:
        base = sum(sum(q.v[:ENTRY_BAR]) for q in pr20) / 20
        f["vol_ratio"] = vol5 / base if base > 0 else None
        f["trend_aligned"] = int((p.c[-1] - pr20[-1].c[-1]) * d > 0)  # type: ignore[union-attr]
    if p is not None:
        gap = o0 - p.c[-1]
        f["gap_aligned"] = 0 if abs(gap) < 0.1 * d20 else (1 if gap * d > 0 else -1)
        f["gap_abs"] = abs(gap) / d20
        f["prev_range"] = _rng(p) / d20
        f["prev_ret_aligned"] = int((p.c[-1] - p.o[0]) * d > 0)
        pdh, pdl = max(p.h), min(p.l)
        beyond = (c4 > pdh) if d > 0 else (c4 < pdl)
        against = (c4 < pdl) if d > 0 else (c4 > pdh)
        f["loc_vs_prior"] = 1 if beyond else (-1 if against else 0)
    if pr250 is not None:
        lvl = d20 / p.c[-1]  # type: ignore[union-attr]
        hist = sorted((dn(q, 20) or 0) / q.c[-1] for q in pr250[:250:5] if dn(q, 20))
        if hist:
            f["vol_level_pct"] = sum(1 for x in hist if x < lvl) / len(hist)
    return f
