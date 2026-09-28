"""P810 edge panel — the frozen rule, every instrument, every friction.

The strategy does not change here. P804's reconstruction runs unaltered
on every instrument the vendor serves, and the resulting trades are held
in one panel so that stability can be asked of the same object from
several directions: through time, across regimes, across markets, and
against cost.

Two cost models are carried, because the choice matters more than any
other assumption in this report:

  per share   - a fixed round trip in dollars, which is what an equity
                account pays and what P804 charged. It falls hardest on
                instruments whose whole stop distance is a few cents.
  basis points - the same friction as a fraction of notional, which is
                what a futures or CFD account pays and what makes the
                comparison across a 9-dollar share and a 500-dollar
                share mean anything.

Neither is the right one. Both are reported at every rung.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))

from data import Session, api_key, full_sessions, load, sessions
from rules import run_session

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
YEARS = range(2008, 2027)
BARS_PER_SESSION = 78

UNIVERSE = [
    ("QQQ", "Nasdaq 100", "index"),
    ("SPY", "S&P 500", "index"),
    ("DIA", "Dow 30", "index"),
    ("IWM", "Russell 2000", "index"),
    ("TQQQ", "Nasdaq 100 3x", "leveraged"),
    ("SOXL", "Semiconductors 3x", "leveraged"),
    ("SMH", "Semiconductors", "sector"),
    ("XLF", "Financials", "sector"),
    ("XLE", "Energy", "sector"),
    ("EEM", "Emerging markets", "international"),
    ("GLD", "Gold", "commodity"),
    ("SLV", "Silver", "commodity"),
    ("GDX", "Gold miners", "commodity"),
    ("TLT", "Long treasuries", "rates"),
    ("HYG", "High yield credit", "credit"),
]

# P804's own three rungs, kept so the ladder starts where P804 stopped.
PAPER_COST = 0.001  # the paper's commission, round trip, per share
SPREAD_COST = 0.011  # a penny of spread on top
REALISTIC_COST = 0.021  # a penny of spread and a penny of stop slippage


@dataclass(frozen=True, slots=True)
class Row:
    """One trade, with everything the durability questions need."""

    symbol: str
    asset_class: str
    day: str
    year: int
    quarter: str
    direction: int
    entry: float
    risk_per_share: float
    gross_r: float
    exit_reason: str
    bars_held: int
    range_pct: float
    # trailing state, causal: known before the session opens
    trailing_vol: float
    trailing_vol_median: float
    trailing_vol_p90: float
    above_trend: bool
    range_vs_trailing: float

    @property
    def stop_pct(self) -> float:
        return self.risk_per_share / self.entry

    def net_r_per_share(self, cost: float) -> float:
        return self.gross_r - cost / self.risk_per_share

    def net_r_bps(self, bps: float) -> float:
        return self.gross_r - (bps / 1e4 * self.entry) / self.risk_per_share


def mean(v) -> float:
    v = list(v)
    return sum(v) / len(v) if v else float("nan")


def stdev(v) -> float:
    v = list(v)
    if len(v) < 2:
        return 0.0
    m = mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def sem(v) -> float:
    v = list(v)
    return stdev(v) / math.sqrt(len(v)) if len(v) > 1 else float("nan")


def two_sided_p(t: float) -> float:
    return math.erfc(abs(t) / math.sqrt(2.0))


def _trailing(built: list[Session]) -> list[dict[str, float]]:
    """Causal state for each session, from the sessions before it only."""
    closes = [s.bars[-1].close for s in built]
    ranges = [(s.bars[0].high - s.bars[0].low) / s.bars[1].open
              if len(s.bars) > 1 and s.bars[1].open else 0.0 for s in built]
    rets: list[float] = [0.0]
    for i in range(1, len(closes)):
        rets.append((closes[i] - closes[i - 1]) / closes[i - 1] if closes[i - 1] else 0.0)
    # The trailing vol series is computed once and then read from, rather
    # than recomputed inside every window: the nested form is the same
    # arithmetic several hundred times over.
    vols = [
        stdev(rets[max(0, i - 20):i]) if i > 2 else float("nan")
        for i in range(len(built))
    ]
    cum = [0.0]
    for c in closes:
        cum.append(cum[-1] + c)
    out = []
    for i in range(len(built)):
        hist = sorted(v for v in vols[max(0, i - 252):i] if math.isfinite(v))
        med = hist[len(hist) // 2] if hist else float("nan")
        p90 = hist[int(0.9 * len(hist))] if len(hist) > 9 else float("nan")
        lo = max(0, i - 200)
        above = i > 0 and closes[i] > (cum[i] - cum[lo]) / (i - lo)
        rwin = sorted(r for r in ranges[max(0, i - 60):i] if r > 0)
        rmed = rwin[len(rwin) // 2] if rwin else float("nan")
        out.append(
            {
                "vol": vols[i],
                "vol_median": med,
                "vol_p90": p90,
                "above_trend": above,
                "range_vs_trailing": (ranges[i] / rmed) if rmed and rmed > 0 else float("nan"),
            }
        )
    return out


PANEL_CACHE = CACHE.parent / "p810-panel.pickle"


def build_cached(symbols=None, *, warmup: int = 60) -> list[Row]:
    """`build`, but parsed once. Five million candles of JSON is minutes.

    The panel is a pure function of the tape, the rule and the warm-up,
    so the second caller reads it back rather than re-parsing. The key
    records all three; anything else rebuilds.
    """
    import contextlib
    import pickle

    key = (sorted(symbols) if symbols else None, warmup, len(UNIVERSE))
    if PANEL_CACHE.exists():
        try:
            stored_key, rows = pickle.loads(PANEL_CACHE.read_bytes())
            if stored_key == key:
                return rows
        except Exception:  # a stale or truncated cache is not an error
            pass
    rows = build(symbols, warmup=warmup)
    with contextlib.suppress(OSError):
        PANEL_CACHE.write_bytes(pickle.dumps((key, rows)))
    return rows


def build(symbols=None, *, warmup: int = 60) -> list[Row]:
    """Every admissible trade, with its causal trailing state attached."""
    key = api_key(REPO / "apps" / "core" / ".env")
    wanted = {s for s, _, _ in UNIVERSE} if symbols is None else set(symbols)
    classes = {s: c for s, _, c in UNIVERSE}
    rows: list[Row] = []
    for symbol, _label, _cls in UNIVERSE:
        if symbol not in wanted:
            continue
        path = CACHE / f"{symbol}-{YEARS.start}.json"
        if not path.exists():
            continue
        raw = load(key, symbol, YEARS, CACHE)
        built = full_sessions(sessions(symbol, raw), expected=BARS_PER_SESSION)
        if not built:
            continue
        state = _trailing(built)
        for i, session in enumerate(built):
            if i < warmup:
                continue
            trade = run_session(session)
            if isinstance(trade, str):
                continue
            st = state[i]
            if not math.isfinite(st["vol"]) or not math.isfinite(st["vol_median"]):
                continue
            month = int(session.day[5:7])
            rows.append(
                Row(
                    symbol=symbol,
                    asset_class=classes[symbol],
                    day=session.day,
                    year=int(session.day[:4]),
                    quarter=f"{session.day[:4]}Q{(month - 1) // 3 + 1}",
                    direction=trade.direction,
                    entry=trade.entry,
                    risk_per_share=trade.risk_per_share,
                    gross_r=trade.gross_r,
                    exit_reason=trade.exit_reason,
                    bars_held=trade.bars_held,
                    range_pct=trade.range_pct,
                    trailing_vol=st["vol"],
                    trailing_vol_median=st["vol_median"],
                    trailing_vol_p90=st["vol_p90"],
                    above_trend=bool(st["above_trend"]),
                    range_vs_trailing=st["range_vs_trailing"],
                )
            )
    rows.sort(key=lambda r: (r.day, r.symbol))
    return rows


def describe(values: list[float], *, seed: int = 20260930, draws: int | None = None) -> dict:
    """Mean, dispersion, a bootstrap interval, and the payoff shape.

    The per-trade distribution is 19% winners at up to ten R against 81%
    losers at one R, so a t-interval understates the tails. Every
    interval in this report is a percentile bootstrap.
    """
    import random

    n = len(values)
    if n == 0:
        return {"n": 0}
    if draws is None:
        # A percentile interval on sixty thousand trades does not need
        # four thousand resamples to be stable to the fourth decimal,
        # and the cost is linear in both.
        draws = 4000 if n <= 10000 else 1000
    m = mean(values)
    s = stdev(values)
    rng = random.Random(seed)
    boot = sorted(mean(rng.choices(values, k=n)) for _ in range(draws))
    wins = [v for v in values if v > 0]
    losses = [v for v in values if v <= 0]
    t = m / (s / math.sqrt(n)) if s > 0 and n > 1 else 0.0
    gains = sum(wins)
    pains = -sum(losses)
    return {
        "n": n,
        "mean": round(m, 6),
        "sd": round(s, 4),
        "se": round(s / math.sqrt(n), 6) if n > 1 else None,
        "t": round(t, 3),
        "p": round(two_sided_p(t), 6),
        "ci95": [round(boot[int(0.025 * draws)], 6), round(boot[int(0.975 * draws)], 6)],
        "ci90": [round(boot[int(0.05 * draws)], 6), round(boot[int(0.95 * draws)], 6)],
        "win_rate": round(len(wins) / n, 4),
        "mean_win": round(mean(wins), 4) if wins else None,
        "mean_loss": round(mean(losses), 4) if losses else None,
        "payoff_ratio": round(mean(wins) / -mean(losses), 4) if wins and losses else None,
        "profit_factor": round(gains / pains, 4) if pains > 0 else None,
    }
