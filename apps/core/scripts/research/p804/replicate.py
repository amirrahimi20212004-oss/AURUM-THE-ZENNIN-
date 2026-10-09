"""P804 Phase 2 — independent replication audit of the published ORB rule.

Runs `rules.run_session` — the paper's rule, unmodified — against real
five-minute candles held by Aurum, and scores the result against the
paper's own reported numbers. Nothing here is fitted. There is no
parameter to fit: every number in the rule came from the paper.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from data import (
    admissibility,
    api_key,
    full_sessions,
    load,
    session_shape,
    sessions,
)
from rules import (
    PAPER_COMMISSION_PER_SHARE,
    PAPER_RESULT,
    PUBLISHED,
    UNSTATED,
    Trade,
    run_session,
)
from stats import (
    Summary,
    effective_n,
    one_sided_p,
    paper_equity_path,
    summarise,
)

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
OUT = REPO / "docs" / "evidence" / "p804"

SYMBOLS = ["QQQ", "TQQQ", "SPY", "GLD", "TLT", "HYG"]
YEARS = range(2008, 2027)

# The paper's own sample, to the day.
PAPER_START = date(2016, 1, 1)
PAPER_END = date(2023, 2, 17)

# Round-trip cost in dollars per share. The paper's own assumption is
# commission only: it states explicitly that it models no bid-ask spread
# and no slippage. The other two add what a real account pays.
COSTS: dict[str, float] = {
    "paper": 2 * PAPER_COMMISSION_PER_SHARE,  # 0.0010 — commission only
    "spread": 2 * PAPER_COMMISSION_PER_SHARE + 0.01,  # one penny-wide crossing
    "realistic": 2 * PAPER_COMMISSION_PER_SHARE + 0.02,  # crossing + stop slippage
}


def in_window(day: str, start: date, end: date) -> bool:
    d = date.fromisoformat(day)
    return start <= d <= end


def as_dict(s: Summary) -> dict[str, float]:
    return {
        "trades": s.trades,
        "win_rate": round(s.win_rate, 4),
        "expectancy_r": round(s.expectancy_r, 4),
        "stdev_r": round(s.stdev_r, 4),
        "profit_factor": round(s.profit_factor, 4),
        "t_stat": round(s.t_stat, 4),
        "p_one_sided": round(s.p_one_sided, 6),
        "p_bootstrap": round(s.p_bootstrap, 6),
        "bootstrap_resamples": s.bootstrap_resamples,
        "ci95_low": round(s.ci95_low, 4),
        "ci95_high": round(s.ci95_high, 4),
        "mean_win_r": round(s.mean_win_r, 4),
        "mean_loss_r": round(s.mean_loss_r, 4),
        "best_r": round(s.best_r, 4),
        "worst_r": round(s.worst_r, 4),
    }


def classify(measured: Summary, paper: dict[str, float]) -> tuple[str, list[str]]:
    """REPLICATED / PARTIALLY REPLICATED / FAILED TO REPLICATE.

    The test is whether the paper's reported expectancy is a value this
    sample could plausibly have produced, and whether the sign and the
    shape survive. A point estimate that merely differs is not a failure;
    a reported value outside the measured 95% interval is.
    """
    notes: list[str] = []
    inside = measured.ci95_low <= paper["expectancy_r"] <= measured.ci95_high
    positive = measured.expectancy_r > 0.0
    significant = measured.p_one_sided < 0.05
    win_close = abs(measured.win_rate - paper["win_rate"]) <= 0.05

    notes.append(
        f"paper expectancy {paper['expectancy_r']:+.4f} R "
        f"{'is' if inside else 'is NOT'} inside the measured 95% interval "
        f"[{measured.ci95_low:+.4f}, {measured.ci95_high:+.4f}]"
    )
    notes.append(
        f"measured win rate {measured.win_rate:.3f} vs paper "
        f"{paper['win_rate']:.3f} — {'within' if win_close else 'outside'} 5pp"
    )
    notes.append(
        f"measured expectancy {measured.expectancy_r:+.4f} R, one-sided "
        f"p={measured.p_one_sided:.4f} "
        f"({'clears' if significant else 'does not clear'} 0.05)"
    )

    if positive and significant and inside:
        return "REPLICATED", notes
    if positive and (inside or significant):
        return "PARTIALLY REPLICATED", notes
    return "FAILED TO REPLICATE", notes


def path_fidelity(
    measured: dict[str, float], paper: dict[str, float]
) -> dict[str, object]:
    """The compounded path, scored separately from the trade statistics.

    The paper reports a return, a Sharpe and a drawdown but never states
    the starting capital or the compounding convention behind them. The
    trade statistics need no such convention and are therefore the part
    of the paper that can actually be checked. This block records the
    gap rather than closing it — closing it would mean searching for a
    convention that reproduces the number, which is curve fitting on the
    paper's own output.
    """
    return {
        "total_return": {
            "measured": round(measured["total_return"], 4),
            "paper": paper["total_return"],
        },
        "sharpe": {
            "measured": round(measured["sharpe_annualised"], 4),
            "paper": paper["sharpe"],
        },
        "max_drawdown": {
            "measured": round(measured["max_drawdown"], 4),
            "paper": paper["max_drawdown"],
        },
        "leverage_capped_share": round(measured["leverage_capped_share"], 4),
        "note": (
            "The 4x leverage cap, not the 1% risk rule, sets the size on "
            f"{measured['leverage_capped_share']:.0%} of trades. Path metrics "
            "depend on a starting capital and a compounding convention the "
            "paper does not state; the trade statistics do not."
        ),
    }


def run_symbol(
    key: str, symbol: str
) -> tuple[list[Trade], dict[str, object], dict[str, int]]:
    rows = load(key, symbol, YEARS, CACHE)
    built = sessions(symbol, rows)
    shape = session_shape(built)
    usable = full_sessions(built)
    shape["admissibility"] = admissibility(usable)
    skipped: dict[str, int] = {
        "sessions_seen": len(built),
        "sessions_full": len(usable),
        "sessions_excluded_partial": len(built) - len(usable),
    }
    trades: list[Trade] = []
    for session in usable:
        outcome = run_session(session)
        if isinstance(outcome, str):
            skipped[outcome] = skipped.get(outcome, 0) + 1
            continue
        trades.append(outcome)
    skipped["trades"] = len(trades)
    return trades, shape, skipped


def net_series(trades: list[Trade], cost: float) -> list[float]:
    return [t.net_r(cost) for t in trades]


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    OUT.mkdir(parents=True, exist_ok=True)

    result: dict[str, object] = {
        "phase_1_published_rule": PUBLISHED,
        "phase_1_unstated_decisions": UNSTATED,
        "cost_scenarios_per_share_round_trip": COSTS,
        "paper_reported": PAPER_RESULT,
    }

    per_symbol: dict[str, object] = {}
    all_trades: dict[str, list[Trade]] = {}
    admissible: dict[str, list[Trade]] = {}

    for symbol in SYMBOLS:
        trades, shape, skipped = run_symbol(key, symbol)
        all_trades[symbol] = trades
        if shape["admissibility"]["admissible"]:  # type: ignore[index]
            admissible[symbol] = trades
        entry: dict[str, object] = {"tape": shape, "counts": skipped}
        for label, cost in COSTS.items():
            series = net_series(trades, cost)
            s = summarise(series, seed=20260924 + len(label))
            path = paper_equity_path(trades, cost_per_share=cost)
            cost_rs = sorted(t.cost_r(cost) for t in trades)
            entry[label] = {
                **as_dict(s),
                "total_return": round(path["total_return"], 4),
                "sharpe_annualised": round(path["sharpe_annualised"], 4),
                "max_drawdown": round(path["max_drawdown"], 4),
                "leverage_capped_share": round(path["leverage_capped_share"], 4),
                "median_cost_r": round(cost_rs[len(cost_rs) // 2], 5)
                if cost_rs
                else 0.0,
                "p90_cost_r": round(cost_rs[int(0.9 * len(cost_rs))], 5)
                if cost_rs
                else 0.0,
            }
        exits: dict[str, int] = {}
        for t in trades:
            exits[t.exit_reason] = exits.get(t.exit_reason, 0) + 1
        entry["exit_reasons"] = exits
        entry["long_share"] = (
            round(sum(1 for t in trades if t.direction == 1) / len(trades), 4)
            if trades
            else 0.0
        )
        per_symbol[symbol] = entry

    result["per_symbol_full_history"] = per_symbol

    # ---- The replication proper: QQQ, the paper's own window. ----
    qqq = all_trades["QQQ"]
    in_sample = [t for t in qqq if in_window(t.day, PAPER_START, PAPER_END)]
    out_sample = [
        t
        for t in qqq
        if not in_window(t.day, PAPER_START, PAPER_END)
        and date.fromisoformat(t.day) > PAPER_END
    ]
    pre_sample = [t for t in qqq if date.fromisoformat(t.day) < PAPER_START]

    windows: dict[str, object] = {}
    for name, subset in [
        ("paper_window_2016_2023", in_sample),
        ("out_of_sample_after_2023_02_17", out_sample),
        ("before_the_paper_2008_2015", pre_sample),
        ("full_history_2008_2026", qqq),
    ]:
        block: dict[str, object] = {
            "first_day": subset[0].day if subset else None,
            "last_day": subset[-1].day if subset else None,
        }
        for label, cost in COSTS.items():
            series = net_series(subset, cost)
            s = summarise(series, seed=20260924 + len(label))
            path = paper_equity_path(subset, cost_per_share=cost)
            block[label] = {
                **as_dict(s),
                "total_return": round(path["total_return"], 4),
                "sharpe_annualised": round(path["sharpe_annualised"], 4),
                "max_drawdown": round(path["max_drawdown"], 4),
                "leverage_capped_share": round(path["leverage_capped_share"], 4),
            }
        windows[name] = block

    verdict, notes = classify(
        summarise(net_series(in_sample, COSTS["paper"])), PAPER_RESULT
    )
    verdict_net, notes_net = classify(
        summarise(net_series(in_sample, COSTS["realistic"])), PAPER_RESULT
    )
    result["phase_2_replication"] = {
        "windows": windows,
        "path_fidelity_paper_window_paper_costs": path_fidelity(
            paper_equity_path(in_sample, cost_per_share=COSTS["paper"]), PAPER_RESULT
        ),
        "verdict_at_paper_costs": verdict,
        "verdict_notes_at_paper_costs": notes,
        "verdict_at_realistic_costs": verdict_net,
        "verdict_notes_at_realistic_costs": notes_net,
    }

    # ---- Pooling across instruments, with the correlation measured. ----
    pooled: dict[str, object] = {}
    for label, cost in COSTS.items():
        daily: dict[str, dict[str, float]] = {
            sym: {t.day: t.net_r(cost) for t in ts}
            for sym, ts in admissible.items()
            if ts
        }
        neff, rho = effective_n(daily)
        every = [t.net_r(cost) for ts in admissible.values() for t in ts]
        s = summarise(every, seed=20260924 + len(label))
        # The pooled t-statistic must be deflated by the correlation the
        # six instruments actually share: they are one market, not six.
        deflated_t = s.t_stat / ((len(daily) / neff) ** 0.5) if neff > 0 else 0.0
        pooled[label] = {
            **as_dict(s),
            "instruments": len(daily),
            "effective_n": round(neff, 4),
            "implied_mean_rho": round(rho, 4),
            "t_stat_correlation_deflated": round(deflated_t, 4),
            "p_one_sided_correlation_deflated": round(one_sided_p(deflated_t), 6),
        }
    result["phase_2_pooled"] = pooled
    result["phase_2_admissible_universe"] = {
        "admitted": sorted(admissible),
        "rejected": {
            sym: {
                "unexplained_breaks": per_symbol[sym]["tape"]["admissibility"][  # type: ignore[index]
                    "unexplained_breaks"
                ],
                "thin_years": per_symbol[sym]["tape"]["admissibility"]["thin_years"],  # type: ignore[index]
            }
            for sym in SYMBOLS
            if sym not in admissible
        },
        "test": (
            "A fixed cost in dollars per share is only meaningful against "
            "the price a share actually traded at. A tape is admitted when "
            "it contains no unexplained overnight level break and no thin "
            "year. Both tests read the tape alone."
        ),
    }

    (OUT / "replication.json").write_text(json.dumps(result, indent=2))

    # ---- Console report. ----
    print("=" * 74)
    print("P804 PHASE 2 — REPLICATION AUDIT")
    print("=" * 74)
    for symbol in SYMBOLS:
        e = per_symbol[symbol]
        tape = e["tape"]  # type: ignore[index]
        c = e["counts"]  # type: ignore[index]
        print(
            f"\n{symbol}: {tape['first_day']} -> {tape['last_day']}  "  # type: ignore[index]
            f"{c['sessions_full']:,} full sessions, "  # type: ignore[index]
            f"{c['trades']:,} trades"  # type: ignore[index]
        )
        for label in COSTS:
            m = e[label]  # type: ignore[index]
            print(
                f"   {label:10s} exp {m['expectancy_r']:+.4f} R  "  # type: ignore[index]
                f"win {m['win_rate']:.3f}  pf {m['profit_factor']:.3f}  "  # type: ignore[index]
                f"p {m['p_one_sided']:.4f}  sharpe {m['sharpe_annualised']:+.3f}  "  # type: ignore[index]
                f"mdd {m['max_drawdown']:.3f}"  # type: ignore[index]
            )
    print("\n" + "-" * 74)
    print("QQQ BY WINDOW")
    for name, block in windows.items():
        print(f"\n  {name}  ({block['first_day']} -> {block['last_day']})")  # type: ignore[index]
        for label in COSTS:
            m = block[label]  # type: ignore[index]
            print(
                f"     {label:10s} n={m['trades']:>5}  exp {m['expectancy_r']:+.4f} R  "  # type: ignore[index]
                f"win {m['win_rate']:.3f}  p {m['p_one_sided']:.4f}  "  # type: ignore[index]
                f"ci [{m['ci95_low']:+.4f}, {m['ci95_high']:+.4f}]"  # type: ignore[index]
            )
    print("\n" + "-" * 74)
    print(f"VERDICT at the paper's own cost assumption: {verdict}")
    for note in notes:
        print(f"   - {note}")
    print(f"\nVERDICT at realistic cost:                  {verdict_net}")
    for note in notes_net:
        print(f"   - {note}")
    pf = result["phase_2_replication"]["path_fidelity_paper_window_paper_costs"]  # type: ignore[index]
    print("\nCOMPOUNDED PATH (paper's own sizing, paper's own costs)")
    for field in ("total_return", "sharpe", "max_drawdown"):
        row = pf[field]  # type: ignore[index]
        print(
            f"   {field:15s} measured {row['measured']:+.4f}   paper {row['paper']:+.4f}"
        )
    print(f"   {pf['note']}")  # type: ignore[index]
    print("\n" + "-" * 74)
    print("TAPE ADMISSIBILITY")
    for symbol in SYMBOLS:
        a = per_symbol[symbol]["tape"]["admissibility"]  # type: ignore[index]
        mark = "admitted" if a["admissible"] else "REJECTED"
        print(
            f"   {symbol:6s} {mark:9s} unexplained breaks "
            f"{len(a['unexplained_breaks']):2d}  thin years {list(a['thin_years'])}"
        )
    print("\n" + "-" * 74)
    print(
        f"POOLED ACROSS {len(admissible)} ADMISSIBLE INSTRUMENTS: {', '.join(sorted(admissible))}"
    )
    for label in COSTS:
        m = pooled[label]  # type: ignore[index]
        print(
            f"   {label:10s} n={m['trades']:>6,}  exp {m['expectancy_r']:+.4f} R  "  # type: ignore[index]
            f"N_eff {m['effective_n']:.2f}/{m['instruments']} "  # type: ignore[index]
            f"(rho {m['implied_mean_rho']:.3f})  "  # type: ignore[index]
            f"t {m['t_stat']:.2f} -> {m['t_stat_correlation_deflated']:.2f}  "  # type: ignore[index]
            f"p {m['p_one_sided_correlation_deflated']:.5f}"  # type: ignore[index]
        )
    print(f"\nwritten: {OUT / 'replication.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
