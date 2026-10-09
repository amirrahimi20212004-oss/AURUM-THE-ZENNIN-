"""P811 — the map. Where the edge lives, across asset, timeframe and session."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import grid
import maxstat
import rank
import tape

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p811"


def validate_aggregation() -> dict:
    """The one-minute tape, aggregated to five minutes, must be the tape.

    Every cell of this map is built by aggregation, so the gate is that
    aggregating one-minute bars to five reproduces the natively fetched
    five-minute tape bar for bar. QQQ carries both.

    The comparison is made against P804's regular-hours sessions rather
    than the vendor's raw rows, because the raw file for a day can begin
    before 09:30 and its second bar is then not the rule's entry bar.
    An earlier version of this gate compared against the raw rows and
    reported a failure that was entirely its own.

    What the gate does find is a disagreement inside the vendor: on two
    of fourteen hundred sessions its five-minute bar carries a lower
    high than its own one-minute bars for the same five minutes. Open,
    low and close agree everywhere. P811 reads the finer tape, which is
    the more complete record, and the count is reported rather than
    smoothed over.
    """
    import sys as _sys

    _sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "p804"))
    import orb
    from data import api_key, full_sessions, load, sessions

    p804 = Path(
        "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
        "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
    )
    key = api_key(Path(__file__).resolve().parents[5] / "apps" / "core" / ".env")
    raw = load(key, "QQQ", range(tape.START_YEAR, tape.END_YEAR + 1), p804)
    native = {
        s.day: s
        for s in full_sessions(sessions("QQQ", raw), expected=78)
    }
    minutes = tape.load("QQQ", 1)
    if not minutes or not native:
        return {"ran": False}
    windows = orb.session_windows(minutes, "new york")
    checked = opens = closes = ranges = 0
    worst = 0.0
    for day, window in sorted(windows.items()):
        ref = native.get(day)
        if ref is None or len(window) < 380:
            continue
        bars = orb.bars_from(window, 5)
        if len(bars) < 2:
            continue
        checked += 1
        d_entry = abs(bars[1][1] - ref.bars[1].open)
        d_close = abs(bars[-1][4] - ref.bars[-1].close)
        d_high = abs(bars[0][2] - ref.bars[0].high)
        d_low = abs(bars[0][3] - ref.bars[0].low)
        worst = max(worst, d_entry, d_close, d_high, d_low)
        opens += d_entry == 0.0
        closes += d_close == 0.0
        ranges += d_high == 0.0 and d_low == 0.0
    return {
        "ran": True,
        "sessions_checked": checked,
        "entry_price_exact": opens,
        "close_price_exact": closes,
        "opening_range_exact": ranges,
        "worst_difference": round(worst, 8),
        "entry_and_close_exact": opens == checked and closes == checked,
        "sessions_where_the_two_tapes_disagree_on_the_range": checked - ranges,
        "passes": checked > 0 and opens == checked and closes == checked,
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:] or None
    print("validating the aggregation against the native five-minute tape", flush=True)
    gate = validate_aggregation()
    print(f"  {gate}", flush=True)

    cells = []
    for symbol, cls, market, clock in tape.UNIVERSE:
        if only and symbol not in only:
            continue
        t0 = time.time()
        got = grid.cells_for(symbol, cls, market, clock)
        cells.extend(got)
        live = [c for c in got if c.get("measured")]
        best = max((c["expectancy"] for c in live), default=None)
        print(
            f"  {symbol:12s} {len(got):2d} cells, {len(live):2d} measured"
            + (f", best {best:+.4f}" if best is not None else "")
            + f"  {time.time() - t0:5.1f}s",
            flush=True,
        )

    rank.annotate(cells)
    model = rank.shrink(cells)
    rank.annotate(cells)
    print("permuting the grid maximum", flush=True)
    t0 = time.time()
    family = maxstat.run(cells)
    print(f"  {family}  {time.time() - t0:.1f}s", flush=True)

    payload = {
        "window": [f"{tape.START_YEAR}-01-01", f"{tape.END_YEAR}-09-24"],
        "timeframes": tape.TIMEFRAMES,
        "sessions": {k: f"{h:02d}:{m:02d} Eastern" for k, (h, m) in tape.SESSIONS.items()},
        "session_length_minutes": tape.SESSION_MINUTES,
        "aggregation_gate": gate,
        "universe": [
            {"symbol": s, "asset_class": c, "market": m, "round_the_clock": r}
            for s, c, m, r in tape.UNIVERSE
        ],
        "shrinkage": model,
        "grid_maximum_test": family,
        "cells": cells,
        "by_timeframe": rank.aggregate(cells, lambda c: f"{c['timeframe_minutes']}m"),
        "by_asset_class": rank.aggregate(cells, lambda c: c["asset_class"]),
        "by_market": rank.aggregate(cells, lambda c: c["market"]),
        "by_session": rank.aggregate(cells, lambda c: c["session"]),
        "leaderboard_instrument": rank.leaderboard(cells, lambda c: c["symbol"]),
        "leaderboard_asset_class": rank.leaderboard(cells, lambda c: c["asset_class"]),
        "leaderboard_timeframe": rank.leaderboard(
            cells, lambda c: f"{c['timeframe_minutes']}m"),
        "leaderboard_by_score": sorted(
            [c for c in cells if c.get("score")],
            key=lambda c: -c["score"])[:40],
        "matrix_expectancy": rank.matrix(cells, "expectancy"),
        "matrix_shrunk": rank.matrix(cells, "shrunk_expectancy"),
        "matrix_score": rank.matrix(cells, "score"),
        "matrix_breakeven_bps": rank.matrix(cells, "breakeven_bps"),
        "matrix_years_positive": rank.matrix(cells, "years_positive"),
        "matrix_win_rate": rank.matrix(cells, "win_rate"),
        "matrix_payoff_ratio": rank.matrix(cells, "payoff_ratio"),
        "matrix_median_stop_pct": rank.matrix(cells, "median_stop_pct"),
        "matrix_delay_retention": rank.matrix(cells, "delay_retention"),
        "matrix_trades": rank.matrix(cells, "trades"),
        "matrix_subsamples_positive": rank.matrix(cells, "subsamples_positive"),
        "matrix_resample_confidence": rank.matrix(
            cells, "share_of_resamples_positive"),
        "matrix_net_at_3bps": rank.cost_matrix(cells, "3"),
        "matrix_net_at_1bp": rank.cost_matrix(cells, "1"),
        "matrix_breakeven_lower_bound": rank.matrix(
            cells, "breakeven_bps_lower_bound"),
        "cost_rungs": list(grid.COST_RUNGS),
        "matrix_replication": rank.matrix(cells, "replication_probability"),
        "session_expectancy": rank.session_matrix(cells, "expectancy"),
        "session_score": rank.session_matrix(cells, "score"),
        "session_breakeven_bps": rank.session_matrix(cells, "breakeven_bps"),
    }
    monthly = {
        f"{c['symbol']}|{c['timeframe_minutes']}m|{c['session']}": c.pop("monthly")
        for c in cells if c.get("monthly")
    }
    (OUT / "map.json").write_text(json.dumps(payload, indent=2))
    (OUT / "monthly.json").write_text(json.dumps(monthly))
    live = [c for c in cells if c.get("measured")]
    print(
        f"\n{len(cells)} cells, {len(live)} measured; "
        f"{sum(1 for c in live if c['expectancy'] > 0)} positive; "
        f"grand mean {model['grand_mean']:+.4f}, tau {model['between_cell_tau']:.4f}",
        flush=True,
    )
    print("written", OUT / "map.json", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
