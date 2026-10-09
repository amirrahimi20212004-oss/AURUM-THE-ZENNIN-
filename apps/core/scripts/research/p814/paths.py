"""P814 path engine — every trade's whole life, in risk units.

P810 through P813 were forbidden to change the rule, so they only ever
needed each trade's final outcome. P814 lifts that constraint for exits,
and an exit rule cannot be evaluated from an outcome — it needs the
path. So the tape is walked once and each trade is stored as three
sequences, one value per five-minute bar from entry to the close:

    up[i]  the best R reached during bar i
    dn[i]  the worst R reached during bar i
    cl[i]  the R standing at bar i's close

R is signed by the trade's own direction, so a long and a short read
identically: `up` is always favourable, `dn` always adverse, and +1.0
always means one risk unit of profit. With those three sequences any
exit rule — a fixed target, a trailing stop, a chandelier, a time cut,
a partial — is a walk over arrays and needs no further price data.

**The tie convention is P804's and does not change.** When a single bar
contains both the exit level and the stop, the stop wins. P809 measured
what that convention is worth on the published rule (+0.0097 R over
4,516 trades, from four ambiguous trades) and the same pessimism is
applied to every exit tested here, so the comparison between exits is
not contaminated by a convention that favours one of them.

Storage is `array('d')` rather than a list of floats: eight bytes a
value with no pointer overhead, against roughly twenty-four for the
list. Single precision would halve it again and was tried first, but
float32 carries about seven significant digits and the verification
below asks for exact agreement with P804 - so the four bytes are spent
rather than the guarantee.
"""

from __future__ import annotations

import pickle
import sys
from array import array
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p812"))

from data import api_key, full_sessions, load, sessions
from rules import run_session

REPO = Path(__file__).resolve().parents[5]
SCRATCH = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad"
)
CACHE = SCRATCH / "p804" / "cache"
STORE = SCRATCH / "p814-paths.pickle"
YEARS = range(2008, 2027)
BARS_PER_SESSION = 78
MINUTES_PER_BAR = 5

UNIVERSE = [
    ("QQQ", "index"), ("SPY", "index"), ("DIA", "index"), ("IWM", "index"),
    ("TQQQ", "leveraged"), ("SOXL", "leveraged"),
    ("SMH", "sector"), ("XLF", "sector"), ("XLE", "sector"),
    ("EEM", "international"),
    ("GLD", "commodity"), ("SLV", "commodity"), ("GDX", "commodity"),
    ("TLT", "rates"), ("HYG", "credit"),
]


@dataclass(slots=True)
class TradePath:
    """One trade, from the 09:35 entry to the 16:00 close."""

    symbol: str
    asset_class: str
    day: str
    direction: int
    entry: float
    risk: float
    published_r: float       # what the frozen 10R rule actually returned
    published_exit: str
    up: array = field(default_factory=lambda: array("d"))
    dn: array = field(default_factory=lambda: array("d"))
    cl: array = field(default_factory=lambda: array("d"))
    # the bar that first traded through the stop, or -1 if none did
    stop_bar: int = -1
    # the price the stop would actually have filled at on that bar, which
    # is the stop level unless the bar opened through it
    stop_fill_r: float = -1.0
    # the opening-range width, carried so friction work needs no rejoin
    range_pct: float = 0.0
    # the pre-registered split this trade belongs to, filled by the
    # driver from P812's population so the two milestones cannot drift
    split: str = ""

    @property
    def bars(self) -> int:
        return len(self.cl)

    @property
    def stop_pct(self) -> float:
        return self.risk / self.entry if self.entry else float("nan")

    def burden_per_cent(self) -> float:
        """R lost per one cent of round-trip cost per share."""
        return 0.01 / self.risk if self.risk else float("nan")


def _build_symbol(symbol: str, asset_class: str, key: str) -> list[TradePath]:
    path = CACHE / f"{symbol}-{YEARS.start}.json"
    if not path.exists():
        return []
    raw = load(key, symbol, YEARS, CACHE)
    built = full_sessions(sessions(symbol, raw), expected=BARS_PER_SESSION)
    out: list[TradePath] = []
    for s in built:
        trade = run_session(s)
        if isinstance(trade, str):
            continue
        d = trade.direction
        entry, risk = trade.entry, trade.risk_per_share
        if risk <= 0:
            continue
        rest = s.bars[1:]
        up, dn, cl = array("d"), array("d"), array("d")
        stop_bar, stop_fill = -1, -1.0
        for i, bar in enumerate(rest):
            fav = (bar.high - entry) * d / risk if d > 0 else (entry - bar.low) / risk
            adv = (bar.low - entry) * d / risk if d > 0 else (entry - bar.high) / risk
            up.append(fav)
            dn.append(adv)
            cl.append((bar.close - entry) * d / risk)
            if stop_bar < 0 and adv <= -1.0:
                stop_bar = i
                # a bar that OPENS through the stop fills at its open, not
                # at the stop price. That difference is real slippage and
                # is measured rather than assumed.
                at_open = (bar.open - entry) * d / risk
                stop_fill = min(-1.0, at_open)
        out.append(TradePath(
            symbol=symbol, asset_class=asset_class, day=s.day, direction=d,
            entry=entry, risk=risk, published_r=trade.gross_r,
            published_exit=trade.exit_reason, up=up, dn=dn, cl=cl,
            stop_bar=stop_bar, stop_fill_r=stop_fill,
            range_pct=trade.range_pct,
        ))
    return out


def build() -> list[TradePath]:
    key = api_key(REPO / "apps" / "core" / ".env")
    out: list[TradePath] = []
    for symbol, cls in UNIVERSE:
        got = _build_symbol(symbol, cls, key)
        out.extend(got)
        print(f"  {symbol:6s} {len(got):6,d} paths", flush=True)
    out.sort(key=lambda p: (p.day, p.symbol))
    return out


def build_cached() -> list[TradePath]:
    if STORE.exists():
        try:
            return pickle.loads(STORE.read_bytes())
        except Exception:
            pass
    paths = build()
    STORE.write_bytes(pickle.dumps(paths, protocol=5))
    return paths


def verify(paths: list[TradePath]) -> dict:
    """The engine must reproduce the published rule exactly, or it is wrong.

    Replaying the 10R target, the one-R stop and the close exit over the
    stored sequences has to return P804's own answer for every trade.
    A single mismatch means the path does not describe the trade, and
    every exit conclusion built on it would be unfounded.
    """
    from exits import fixed_target

    mismatch = []
    for p in paths:
        r, reason, _bar = fixed_target(p, 10.0)
        if abs(r - p.published_r) > 1e-9 or reason != p.published_exit:
            mismatch.append((p.symbol, p.day, r, p.published_r,
                             reason, p.published_exit))
    return {
        "trades": len(paths),
        "mismatches": len(mismatch),
        "examples": mismatch[:5],
        "passes": not mismatch,
    }


if __name__ == "__main__":
    import time
    t0 = time.time()
    paths = build_cached()
    print(f"\n{len(paths):,} trade paths in {time.time() - t0:.0f}s")
    bars = sum(p.bars for p in paths)
    print(f"{bars:,} bar records, {bars * 24 / 1e6:.0f} MB of float storage")
    print(f"window {paths[0].day} .. {paths[-1].day}")
    print("\nverifying against the published rule ...")
    print(verify(paths))
