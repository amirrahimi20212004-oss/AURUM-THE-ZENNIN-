"""P804 Phase 3 — where the ORB edge lives, and where it dies.

Every partition here is computable strictly before the entry bar opens.
A regime label built from the day's own outcome would be a look-ahead,
and a look-ahead would make every filter in Phase 5 look free.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from data import Session, api_key, full_sessions, load, sessions
from rules import Trade, run_session
from stats import summarise

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
OUT = REPO / "docs" / "evidence" / "p804"

SYMBOLS = ["QQQ", "SPY", "GLD", "TLT"]  # the admissible tapes, per Phase 2
YEARS = range(2008, 2027)
COSTS = {"paper": 0.001, "spread": 0.011, "realistic": 0.021}

TREND_WINDOW = 200
VOL_WINDOW = 20


@dataclass(frozen=True, slots=True)
class Context:
    """What was knowable at 09:35, and nothing that was not."""

    day: str
    trend_up: bool | None  # prior close above its own 200-day mean
    realised_vol: float | None  # 20-day close-to-close, annualised, prior day
    range_pct: float  # today's opening range, known at 09:35
    direction: int


def daily_marks(built: list[Session]) -> dict[str, float]:
    return {s.day: s.bars[-1].close for s in built}


def contexts(built: list[Session], trades: list[Trade]) -> dict[str, Context]:
    """Attach a strictly-prior regime label to each trade."""
    closes = daily_marks(built)
    days = sorted(closes)
    index = {d: i for i, d in enumerate(days)}
    by_day = {t.day: t for t in trades}
    out: dict[str, Context] = {}
    for day, trade in by_day.items():
        i = index[day]
        prior = days[max(0, i - TREND_WINDOW) : i]
        trend = None
        if len(prior) == TREND_WINDOW:
            mean = sum(closes[d] for d in prior) / TREND_WINDOW
            trend = closes[days[i - 1]] > mean
        vol = None
        window = days[max(0, i - VOL_WINDOW - 1) : i]
        if len(window) == VOL_WINDOW + 1:
            rets = [
                closes[window[k + 1]] / closes[window[k]] - 1.0
                for k in range(VOL_WINDOW)
            ]
            m = sum(rets) / len(rets)
            var = sum((r - m) ** 2 for r in rets) / (len(rets) - 1)
            vol = (var**0.5) * (252**0.5)
        out[day] = Context(
            day=day,
            trend_up=trend,
            realised_vol=vol,
            range_pct=trade.range_pct,
            direction=trade.direction,
        )
    return out


def partition(
    trades: list[Trade],
    cost: float,
    key: Callable[[Trade], str | None],
) -> dict[str, dict[str, float]]:
    """Summarise net R inside each bucket a labelling function produces."""
    buckets: dict[str, list[float]] = {}
    for trade in trades:
        label = key(trade)
        if label is None:
            continue
        buckets.setdefault(label, []).append(trade.net_r(cost))
    out: dict[str, dict[str, float]] = {}
    for label, values in sorted(buckets.items()):
        s = summarise(values)
        out[label] = {
            "trades": s.trades,
            "expectancy_r": round(s.expectancy_r, 4),
            "win_rate": round(s.win_rate, 4),
            "profit_factor": round(s.profit_factor, 4),
            "t_stat": round(s.t_stat, 3),
            "p_one_sided": round(s.p_one_sided, 5),
            "ci95_low": round(s.ci95_low, 4),
            "ci95_high": round(s.ci95_high, 4),
        }
    return out


def quintiles(values: list[float]) -> list[float]:
    ordered = sorted(values)
    return [ordered[int(q * len(ordered))] for q in (0.2, 0.4, 0.6, 0.8)]


def bucket_of(value: float, cuts: list[float]) -> str:
    for i, cut in enumerate(cuts):
        if value < cut:
            return f"Q{i + 1}"
    return f"Q{len(cuts) + 1}"


def breakeven_cost(trades: list[Trade]) -> float:
    """The round-trip cost per share at which expectancy is exactly zero.

    mean(gross_r) = c * mean(1 / risk_per_share), solved for c. Exact,
    not searched.
    """
    if not trades:
        return 0.0
    gross = sum(t.gross_r for t in trades) / len(trades)
    inv = sum(1.0 / t.risk_per_share for t in trades) / len(trades)
    return gross / inv if inv > 0 else 0.0


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {"cost_scenarios": COSTS}

    for symbol in SYMBOLS:
        built = full_sessions(sessions(symbol, load(key, symbol, YEARS, CACHE)))
        trades = [o for s in built if not isinstance(o := run_session(s), str)]
        if not trades:
            continue
        ctx = contexts(built, trades)
        vol_cuts = quintiles(
            [c.realised_vol for c in ctx.values() if c.realised_vol is not None]
        )
        range_cuts = quintiles([t.range_pct for t in trades])

        block: dict[str, object] = {
            "trades": len(trades),
            "breakeven_round_trip_per_share": round(breakeven_cost(trades), 5),
            "vol_quintile_cuts_annualised": [round(v, 4) for v in vol_cuts],
            "range_quintile_cuts_pct_of_price": [round(v, 5) for v in range_cuts],
        }
        for label, cost in COSTS.items():
            block[label] = {
                "by_year": partition(trades, cost, lambda t: t.day[:4]),
                "by_direction": partition(
                    trades, cost, lambda t: "long" if t.direction == 1 else "short"
                ),
                "by_trend": partition(
                    trades,
                    cost,
                    lambda t, c=ctx: (
                        None
                        if c[t.day].trend_up is None
                        else ("above_200d" if c[t.day].trend_up else "below_200d")
                    ),
                ),
                "by_volatility_quintile": partition(
                    trades,
                    cost,
                    lambda t, c=ctx, cuts=vol_cuts: (
                        None
                        if c[t.day].realised_vol is None
                        else bucket_of(c[t.day].realised_vol, cuts)
                    ),
                ),
                "by_opening_range_quintile": partition(
                    trades,
                    cost,
                    lambda t, cuts=range_cuts: bucket_of(t.range_pct, cuts),
                ),
                "by_era": partition(
                    trades,
                    cost,
                    lambda t: (
                        "pre_paper_2008_2015"
                        if date.fromisoformat(t.day) < date(2016, 1, 1)
                        else (
                            "paper_2016_2023"
                            if date.fromisoformat(t.day) <= date(2023, 2, 17)
                            else "post_publication_2023_2026"
                        )
                    ),
                ),
            }
        result[symbol] = block

    # Cost sweep on the paper's own instrument and window.
    built = full_sessions(sessions("QQQ", load(key, "QQQ", YEARS, CACHE)))
    qqq = [o for s in built if not isinstance(o := run_session(s), str)]
    in_window = [
        t
        for t in qqq
        if date(2016, 1, 1) <= date.fromisoformat(t.day) <= date(2023, 2, 17)
    ]
    sweep = []
    for tenth_cent in range(0, 51, 2):
        cost = tenth_cent / 1000.0
        s = summarise([t.net_r(cost) for t in in_window])
        sweep.append(
            {
                "round_trip_per_share": round(cost, 4),
                "expectancy_r": round(s.expectancy_r, 4),
                "p_one_sided": round(s.p_one_sided, 5),
                "significant_at_05": s.p_one_sided < 0.05,
            }
        )
    result["qqq_paper_window_cost_sweep"] = sweep
    result["qqq_paper_window_breakeven"] = round(breakeven_cost(in_window), 5)
    result["qqq_full_history_breakeven"] = round(breakeven_cost(qqq), 5)

    (OUT / "sensitivity.json").write_text(json.dumps(result, indent=2))

    print("=" * 74)
    print("P804 PHASE 3 — SENSITIVITY")
    print("=" * 74)
    for symbol in SYMBOLS:
        if symbol not in result:
            continue
        b = result[symbol]
        print(
            f"\n{symbol}: {b['trades']:,} trades, breakeven round trip "  # type: ignore[index]
            f"${b['breakeven_round_trip_per_share']:.5f}/share"  # type: ignore[index]
        )
        for cut in ("by_era", "by_direction", "by_trend"):
            print(f"  {cut} (realistic cost)")
            for label, m in b["realistic"][cut].items():  # type: ignore[index]
                print(
                    f"     {label:28s} n={m['trades']:>5}  "
                    f"exp {m['expectancy_r']:+.4f}  p {m['p_one_sided']:.4f}"
                )
    print("\n" + "-" * 74)
    print("QQQ COST SWEEP (paper window)")
    for row in sweep:
        flag = "sig" if row["significant_at_05"] else "   "
        print(
            f"   ${row['round_trip_per_share']:.4f}/share  "
            f"exp {row['expectancy_r']:+.4f} R  p {row['p_one_sided']:.4f}  {flag}"
        )
    print(
        f"\n   breakeven cost, paper window: ${result['qqq_paper_window_breakeven']:.5f}/share"
    )
    print(
        f"   breakeven cost, full history: ${result['qqq_full_history_breakeven']:.5f}/share"
    )
    print(f"\nwritten: {OUT / 'sensitivity.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
