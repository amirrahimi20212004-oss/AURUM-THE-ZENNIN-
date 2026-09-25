"""P804 Phases 4-5 — the enhancement census and the tournament.

Every candidate is stated before it is tested, with the mechanism it is
supposed to exploit, what it does to frequency, and whether a prop firm
would let it run. Each is then tested alone. None is combined with
another: a combination of two filters that each look good on the same
sample is how a backtest gets fitted.

The tournament's disqualifying test is the brief's own: an enhancement
that improves the backtest only by removing trades is rejected. A filter
therefore has to show that the trades it keeps are genuinely different
from the ones it drops, not merely that the survivors did better.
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
from rules import (
    MIN_STOP_DISTANCE,
    NO_TRADE_FLAT,
    NO_TRADE_SUB_TICK,
    NO_TRADE_ZERO_RANGE,
    TARGET_MULTIPLE,
    Trade,
    run_session,
)
from stats import summarise

REPO = Path(__file__).resolve().parents[5]
CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/p804/cache"
)
OUT = REPO / "docs" / "evidence" / "p804"

BASE_SYMBOL = "QQQ"
YEARS = range(2008, 2027)
COST_REALISTIC = 0.021
COST_PAPER = 0.001
SESSIONS_PER_YEAR = 252.0


# --------------------------------------------------------------------------
# A parameterised walk. The defaults reproduce the published rule exactly,
# and `validate` below asserts that rather than trusting it.
# --------------------------------------------------------------------------


def walk(
    session: Session,
    *,
    target_multiple: float = TARGET_MULTIPLE,
    breakeven_after_r: float | None = None,
    exit_after_bars: int | None = None,
    allow_long: bool = True,
    allow_short: bool = True,
) -> Trade | str:
    opening = session.bars[0]
    if opening.close > opening.open:
        direction = 1
    elif opening.close < opening.open:
        direction = -1
    else:
        return NO_TRADE_FLAT
    if direction == 1 and not allow_long:
        return "filtered_direction"
    if direction == -1 and not allow_short:
        return "filtered_direction"

    rest = session.bars[1:]
    if not rest:
        return NO_TRADE_FLAT
    entry = rest[0].open
    stop = opening.low if direction == 1 else opening.high
    risk = (entry - stop) * direction
    if 0.0 < risk < MIN_STOP_DISTANCE:
        return NO_TRADE_SUB_TICK
    if risk <= 0.0:
        return NO_TRADE_ZERO_RANGE
    target = entry + direction * target_multiple * risk

    live_stop = stop
    exit_price = rest[-1].close
    reason = "close"
    held = len(rest)
    for index, bar in enumerate(rest, start=1):
        hit_stop = bar.low <= live_stop if direction == 1 else bar.high >= live_stop
        hit_target = bar.high >= target if direction == 1 else bar.low <= target
        if hit_stop:
            exit_price, reason, held = live_stop, "stop", index
            break
        if hit_target:
            exit_price, reason, held = target, "target", index
            break
        if exit_after_bars is not None and index >= exit_after_bars:
            exit_price, reason, held = bar.close, "time", index
            break
        if breakeven_after_r is not None and live_stop != entry:
            # How far the bar went the trade's way. The stop only moves for
            # the *next* bar: five-minute OHLC does not record the path, so
            # moving it inside the bar that earned it would be a look-ahead.
            favourable = (bar.high - entry) if direction == 1 else (entry - bar.low)
            if favourable >= breakeven_after_r * risk:
                live_stop = entry

    return Trade(
        symbol=session.symbol,
        day=session.day,
        direction=direction,
        entry=entry,
        stop=stop,
        target=target,
        risk_per_share=risk,
        exit_price=exit_price,
        exit_reason=reason,
        bars_held=held,
        gross_r=(exit_price - entry) * direction / risk,
        range_pct=(opening.high - opening.low) / entry,
    )


def validate(built: list[Session]) -> None:
    """The parameterised walk at its defaults must be the published rule."""
    for session in built:
        a = run_session(session)
        b = walk(session)
        if isinstance(a, str) or isinstance(b, str):
            if a != b:
                raise AssertionError(f"{session.day}: {a!r} vs {b!r}")
            continue
        if abs(a.gross_r - b.gross_r) > 1e-12 or a.exit_reason != b.exit_reason:
            raise AssertionError(
                f"{session.day}: {a.exit_reason} {a.gross_r} vs "
                f"{b.exit_reason} {b.gross_r}"
            )


# --------------------------------------------------------------------------
# Phase 4 — the census. Stated before anything is run.
# --------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Enhancement:
    name: str
    kind: str  # "filter" removes trades; "exit" changes how a trade ends
    mechanism: str
    why_expectancy: str
    frequency_effect: str
    prop_deployable: str
    testable: bool
    note: str = ""


CENSUS: list[Enhancement] = [
    Enhancement(
        name="long_only",
        kind="filter",
        mechanism="Take the breakout only when the opening range closed up.",
        why_expectancy="An equity index has a positive unconditional drift. "
        "A short breakout is a bet against that drift as well as on the "
        "breakout, so the same signal should be worth less short than long.",
        frequency_effect="Roughly halves it: the opening range closes up on "
        "about half of days.",
        prop_deployable="Yes. No firm restricts direction.",
        testable=True,
    ),
    Enhancement(
        name="opening_volume_confirmation",
        kind="filter",
        mechanism="Take the breakout only when the opening range's volume is "
        "above its own 20-session median.",
        why_expectancy="A range formed on heavy volume reflects real "
        "participation rather than an overnight-gap artefact, so the level "
        "the breakout clears should be a level someone defended.",
        frequency_effect="Removes about half.",
        prop_deployable="Yes. Volume on the first bar is known at 09:35.",
        testable=True,
    ),
    Enhancement(
        name="target_3r",
        kind="exit",
        mechanism="Replace the 10x target with 3x.",
        why_expectancy="The published 10x target fires on 2.4% of trades. A "
        "nearer target converts more of the right tail into realised gains "
        "instead of giving it back by the close.",
        frequency_effect="None. Every trade is still taken.",
        prop_deployable="Yes, and a nearer target shortens time in market.",
        testable=True,
    ),
    Enhancement(
        name="target_5r",
        kind="exit",
        mechanism="Replace the 10x target with 5x.",
        why_expectancy="Same mechanism as 3x, halfway to the published value. "
        "Included so the target's effect is a curve rather than one point.",
        frequency_effect="None.",
        prop_deployable="Yes.",
        testable=True,
    ),
    Enhancement(
        name="target_20r",
        kind="exit",
        mechanism="Replace the 10x target with 20x.",
        why_expectancy="The opposite direction. If the strategy's return is "
        "in an uncapped right tail, moving the cap further out should help, "
        "and the published 10x is then too tight rather than too loose.",
        frequency_effect="None.",
        prop_deployable="Yes.",
        testable=True,
    ),
    Enhancement(
        name="breakeven_after_1r",
        kind="exit",
        mechanism="Once the trade is 1R in front, move the stop to the entry.",
        why_expectancy="Turns a subset of full losses into scratches. Whether "
        "it pays depends on how often price goes 1R in front and then back "
        "through the entry without the trade being a loser anyway.",
        frequency_effect="None.",
        prop_deployable="Yes, and it is the single most prop-friendly change "
        "available: it caps the left tail, which is what a trailing drawdown "
        "punishes.",
        testable=True,
    ),
    Enhancement(
        name="breakeven_after_2r",
        kind="exit",
        mechanism="Move the stop to the entry once 2R in front.",
        why_expectancy="Same mechanism, later, so it scratches fewer trades "
        "that would have recovered.",
        frequency_effect="None.",
        prop_deployable="Yes.",
        testable=True,
    ),
    Enhancement(
        name="midday_time_exit",
        kind="exit",
        mechanism="Close at 12:30 Eastern if neither stop nor target has hit.",
        why_expectancy="If the breakout has not worked in three hours it is "
        "probably not going to, and the afternoon adds variance without "
        "direction.",
        frequency_effect="None.",
        prop_deployable="Yes, and it halves time in market.",
        testable=True,
    ),
    Enhancement(
        name="skip_narrowest_range_quintile",
        kind="filter",
        mechanism="Skip the day when the opening range is inside the 20th "
        "percentile of its own trailing 250-session distribution.",
        why_expectancy="Cost is charged against the stop distance, so the "
        "narrowest ranges carry the highest cost per unit of risk. This "
        "removes the trades cost hurts most, and does so on a threshold "
        "computed only from prior sessions.",
        frequency_effect="Removes about 20%.",
        prop_deployable="Yes.",
        testable=True,
    ),
    Enhancement(
        name="skip_widest_range_quintile",
        kind="filter",
        mechanism="Skip the day when the opening range is above the 80th "
        "percentile of its own trailing 250-session distribution.",
        why_expectancy="A very wide opening range means the move has already "
        "happened; the breakout then has less room before the session ends.",
        frequency_effect="Removes about 20%.",
        prop_deployable="Yes.",
        testable=True,
    ),
    Enhancement(
        name="trend_filter_200d",
        kind="filter",
        mechanism="Take longs only above the 200-session mean and shorts only "
        "below it.",
        why_expectancy="Align the intraday breakout with the prevailing trend "
        "so the two do not fight.",
        frequency_effect="Removes roughly half.",
        prop_deployable="Yes.",
        testable=True,
    ),
    Enhancement(
        name="skip_event_days",
        kind="filter",
        mechanism="Skip FOMC, CPI and earnings-release days.",
        why_expectancy="Scheduled releases move price on news rather than on "
        "the auction the opening range measures.",
        frequency_effect="Removes roughly 5%.",
        prop_deployable="Yes.",
        testable=False,
        note="NOT TESTABLE. Aurum holds no event calendar. The vault's "
        "economics datasets carry release values, not a per-instrument "
        "earnings calendar, and inventing the dates would be fabrication.",
    ),
    Enhancement(
        name="multi_instrument_book",
        kind="filter",
        mechanism="Run the same rule across several instruments at once.",
        why_expectancy="Diversification lowers the variance of the equity "
        "path, which on a first-passage problem raises the pass rate.",
        frequency_effect="Multiplies it.",
        prop_deployable="Yes, subject to the firm's position limits.",
        testable=False,
        note="ALREADY SETTLED, against. P803 measured that a portfolio only "
        "helps when every member is as good as the best member; adding a "
        "0.00 R strategy at N=5 cost -0.1949 pass probability. Phase 2 here "
        "measured SPY at +0.0017 R, GLD at +0.0647 R and TLT at +0.0816 R "
        "on the paper's own cost assumption, all below QQQ's +0.1015 R and "
        "all negative once a spread is charged. Adding them dilutes.",
    ),
]


# --------------------------------------------------------------------------
# Phase 5 — the tournament.
# --------------------------------------------------------------------------


def trailing_percentile(
    values: list[float], window: int, q: float
) -> list[float | None]:
    """The q-th percentile of the previous `window` values, per position.

    Strictly prior: position i sees values[i-window:i] and never i itself.
    """
    out: list[float | None] = []
    for i in range(len(values)):
        if i < window:
            out.append(None)
            continue
        prior = sorted(values[i - window : i])
        out.append(prior[int(q * len(prior))])
    return out


def trailing_mean(values: list[float], window: int) -> list[float | None]:
    out: list[float | None] = []
    running = 0.0
    for i, value in enumerate(values):
        if i >= window:
            running -= values[i - window]
        running += value
        out.append(running / window if i >= window - 1 else None)
    return out


def two_sample_p(kept: list[float], dropped: list[float]) -> float:
    """Is what a filter keeps actually different from what it drops?

    Welch, one-sided on kept minus dropped. This is the test the brief's
    disqualifying rule needs: a filter whose survivors merely did better
    without being distinguishable from the casualties has removed trades,
    not found a signal.
    """
    from stats import one_sided_p

    if len(kept) < 2 or len(dropped) < 2:
        return 1.0
    mk = sum(kept) / len(kept)
    md = sum(dropped) / len(dropped)
    vk = sum((x - mk) ** 2 for x in kept) / (len(kept) - 1)
    vd = sum((x - md) ** 2 for x in dropped) / (len(dropped) - 1)
    se = (vk / len(kept) + vd / len(dropped)) ** 0.5
    return one_sided_p((mk - md) / se) if se > 0 else 1.0


def paired_p(base: list[float], variant: list[float]) -> float:
    """For an exit change: the per-trade difference, tested against zero."""
    from stats import one_sided_p

    diffs = [v - b for b, v in zip(base, variant, strict=True)]
    n = len(diffs)
    if n < 2:
        return 1.0
    m = sum(diffs) / n
    var = sum((d - m) ** 2 for d in diffs) / (n - 1)
    se = (var / n) ** 0.5
    return one_sided_p(m / se) if se > 0 else 1.0


def build_variants(
    built: list[Session], base: list[Trade], cost: float
) -> dict[str, dict[str, object]]:
    by_day = {t.day: t for t in base}
    days = [s.day for s in built]
    closes = [s.bars[-1].close for s in built]
    volumes = [s.bars[0].volume for s in built]
    ranges = [(s.bars[0].high - s.bars[0].low) / s.bars[1].open for s in built]

    vol_median = trailing_percentile(volumes, 20, 0.5)
    range_p20 = trailing_percentile(ranges, 250, 0.2)
    range_p80 = trailing_percentile(ranges, 250, 0.8)
    mean_200 = trailing_mean(closes, 200)
    at = {d: i for i, d in enumerate(days)}

    def filter_run(
        keep: Callable[[Trade, int], bool | None],
    ) -> tuple[list[Trade], list[Trade]]:
        kept, dropped = [], []
        for trade in base:
            verdict = keep(trade, at[trade.day])
            if verdict is None:
                continue  # no label available yet — neither kept nor dropped
            (kept if verdict else dropped).append(trade)
        return kept, dropped

    def exit_run(**kwargs: object) -> list[Trade]:
        out = []
        for session in built:
            if session.day not in by_day:
                continue
            result = walk(session, **kwargs)  # type: ignore[arg-type]
            if isinstance(result, str):
                continue
            out.append(result)
        return out

    variants: dict[str, dict[str, object]] = {}

    def add_filter(name: str, keep: Callable[[Trade, int], bool | None]) -> None:
        kept, dropped = filter_run(keep)
        if not kept:
            return
        kr = [t.net_r(cost) for t in kept]
        dr = [t.net_r(cost) for t in dropped]
        base_pool = [t.net_r(cost) for t in kept + dropped]
        sk, sb = summarise(kr), summarise(base_pool)
        variants[name] = {
            "kind": "filter",
            "trades": len(kept),
            "trades_dropped": len(dropped),
            "retention": round(len(kept) / max(1, len(kept) + len(dropped)), 4),
            "expectancy_r": round(sk.expectancy_r, 4),
            "baseline_expectancy_r": round(sb.expectancy_r, 4),
            "delta_r": round(sk.expectancy_r - sb.expectancy_r, 4),
            "dropped_expectancy_r": round(sum(dr) / len(dr) if dr else 0.0, 4),
            "kept_vs_dropped_p": round(two_sample_p(kr, dr), 5),
            "total_r": round(sum(kr), 2),
            "baseline_total_r": round(sum(base_pool), 2),
            "win_rate": round(sk.win_rate, 4),
            "p_one_sided": round(sk.p_one_sided, 5),
            "trades_per_year": round(
                len(kept) / (len(base_pool) / SESSIONS_PER_YEAR), 1
            )
            if base_pool
            else 0.0,
        }

    def add_exit(name: str, **kwargs: object) -> None:
        variant = exit_run(**kwargs)
        shared = {t.day for t in variant} & set(by_day)
        b = [by_day[d].net_r(cost) for d in sorted(shared)]
        v = [
            t.net_r(cost)
            for t in sorted(variant, key=lambda t: t.day)
            if t.day in shared
        ]
        sv, sb = summarise(v), summarise(b)
        variants[name] = {
            "kind": "exit",
            "trades": len(v),
            "trades_dropped": 0,
            "retention": 1.0,
            "expectancy_r": round(sv.expectancy_r, 4),
            "baseline_expectancy_r": round(sb.expectancy_r, 4),
            "delta_r": round(sv.expectancy_r - sb.expectancy_r, 4),
            "paired_p": round(paired_p(b, v), 5),
            "total_r": round(sum(v), 2),
            "baseline_total_r": round(sum(b), 2),
            "win_rate": round(sv.win_rate, 4),
            "p_one_sided": round(sv.p_one_sided, 5),
            "trades_per_year": round(len(v) / (len(b) / SESSIONS_PER_YEAR), 1)
            if b
            else 0.0,
        }

    add_filter("long_only", lambda t, i: t.direction == 1)
    add_filter(
        "opening_volume_confirmation",
        lambda t, i: None if vol_median[i] is None else volumes[i] > vol_median[i],
    )
    add_filter(
        "skip_narrowest_range_quintile",
        lambda t, i: None if range_p20[i] is None else ranges[i] >= range_p20[i],
    )
    add_filter(
        "skip_widest_range_quintile",
        lambda t, i: None if range_p80[i] is None else ranges[i] <= range_p80[i],
    )
    add_filter(
        "trend_filter_200d",
        lambda t, i: (
            None
            if mean_200[i - 1] is None or i == 0
            else ((closes[i - 1] > mean_200[i - 1]) == (t.direction == 1))
        ),
    )
    add_exit("target_3r", target_multiple=3.0)
    add_exit("target_5r", target_multiple=5.0)
    add_exit("target_20r", target_multiple=20.0)
    add_exit("breakeven_after_1r", breakeven_after_r=1.0)
    add_exit("breakeven_after_2r", breakeven_after_r=2.0)
    add_exit("midday_time_exit", exit_after_bars=36)  # 09:35 + 36 bars = 12:35
    return variants


def judge(v: dict[str, object]) -> tuple[str, str]:
    """The tournament's verdict on one enhancement, and why."""
    delta = float(v["delta_r"])  # type: ignore[arg-type]
    if delta <= 0:
        return "REJECTED", f"expectancy falls by {-delta:.4f} R"
    if v["kind"] == "filter":
        p = float(v["kept_vs_dropped_p"])  # type: ignore[arg-type]
        if p >= 0.05:
            return (
                "REJECTED",
                f"what it keeps is not distinguishable from what it drops "
                f"(one-sided p={p:.3f}); the gain is trade removal, not signal",
            )
        if float(v["total_r"]) <= float(v["baseline_total_r"]):  # type: ignore[arg-type]
            return (
                "REJECTED",
                f"per-trade expectancy rises but total R falls "
                f"({v['total_r']} vs {v['baseline_total_r']}): it is "
                f"discarding profitable trades",
            )
        return "SURVIVES", f"+{delta:.4f} R, kept differs from dropped at p={p:.3f}"
    p = float(v["paired_p"])  # type: ignore[arg-type]
    if p >= 0.05:
        return (
            "REJECTED",
            f"the per-trade improvement is not distinguishable from zero "
            f"(paired one-sided p={p:.3f})",
        )
    return "SURVIVES", f"+{delta:.4f} R on the same trades, paired p={p:.3f}"


def main() -> int:
    key = api_key(REPO / "apps" / "core" / ".env")
    OUT.mkdir(parents=True, exist_ok=True)
    built = full_sessions(sessions(BASE_SYMBOL, load(key, BASE_SYMBOL, YEARS, CACHE)))
    validate(built)
    base = [o for s in built if not isinstance(o := run_session(s), str)]

    result: dict[str, object] = {
        "instrument": BASE_SYMBOL,
        "base_trades": len(base),
        "validated_against_published_rule": True,
        "phase_4_census": [
            {
                "name": e.name,
                "kind": e.kind,
                "mechanism": e.mechanism,
                "why_it_should_improve_expectancy": e.why_expectancy,
                "frequency_effect": e.frequency_effect,
                "prop_firm_deployable": e.prop_deployable,
                "testable": e.testable,
                "note": e.note,
            }
            for e in CENSUS
        ],
    }

    for label, cost in (("realistic", COST_REALISTIC), ("paper", COST_PAPER)):
        for window, subset_built in (
            ("full_history", built),
            (
                "paper_window",
                [
                    s
                    for s in built
                    if date(2016, 1, 1)
                    <= date.fromisoformat(s.day)
                    <= date(2023, 2, 17)
                ],
            ),
        ):
            sub_base = [
                o for s in subset_built if not isinstance(o := run_session(s), str)
            ]
            variants = build_variants(subset_built, sub_base, cost)
            for v in variants.values():
                verdict, why = judge(v)
                v["verdict"] = verdict
                v["reason"] = why
            result[f"phase_5_{label}_{window}"] = variants

    (OUT / "enhancements.json").write_text(json.dumps(result, indent=2))

    print("=" * 78)
    print("P804 PHASES 4-5 — ENHANCEMENT CENSUS AND TOURNAMENT")
    print("=" * 78)
    print(
        f"\nbase: {BASE_SYMBOL}, {len(base):,} trades, parameterised walk "
        f"validated against the published rule on all {len(built):,} sessions"
    )
    not_testable = [e for e in CENSUS if not e.testable]
    print(f"\ncensus: {len(CENSUS)} candidates, {len(not_testable)} not testable")
    for e in not_testable:
        print(f"   {e.name}: {e.note.split('.')[0]}.")
    for label in ("realistic", "paper"):
        for window in ("full_history", "paper_window"):
            block = result[f"phase_5_{label}_{window}"]
            print(f"\n{'-' * 78}\n{label.upper()} COST, {window.upper()}")
            print(
                f"   {'enhancement':32s} {'n':>6s} {'keep':>6s} {'exp':>9s} "
                f"{'delta':>9s} {'p':>8s}  verdict"
            )
            for name, v in sorted(
                block.items(),
                key=lambda kv: -float(kv[1]["delta_r"]),  # type: ignore[index]
            ):
                p = v.get("kept_vs_dropped_p", v.get("paired_p"))
                print(
                    f"   {name:32s} {v['trades']:>6} {v['retention']:>6.2f} "  # type: ignore[index]
                    f"{v['expectancy_r']:>+9.4f} {v['delta_r']:>+9.4f} "  # type: ignore[index]
                    f"{p:>8.4f}  {v['verdict']}"  # type: ignore[index]
                )
    print(f"\nwritten: {OUT / 'enhancements.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
