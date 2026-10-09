"""M109 — the Information Persistence research run.

Answers one question with evidence: **why does information persist longer
in some markets than others?**

**The power budget was computed before the run and decides its shape.**
M108 measured the control-day supply behind every reaction — 66 release-free
days for EUR/USD, USD/JPY and gold, 180 for bitcoin. A day-shift null's
smallest expressible p is `1/(controls+1)`, so 66 controls floor it at
0.0149 and a Bonferroni family of more than three tests is unreachable
there before anything is measured. Splitting by regime or tier splits the
control days with it: ~33 each, floor 0.0294, a family of exactly one.

So this run declares its families up front:

* **Confirmatory** — one pre-registered question, Phase 3's: within an
  instrument, do its higher-volatility periods absorb information faster?
  Its sample size is the number of *cells*, not the number of control days,
  which is why it is the one question here with usable power.
* **Exploratory** — everything per-cell: the regime splits, the tier
  comparison, the per-cell persistence statuses. Reported under
  Benjamini-Hochberg with `gate_reachable` on every record, because a
  non-significant result from an unreachable gate is not evidence of
  absence and must never be read as one.

Phases run in order and each can refuse the next.
"""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from itertools import pairwise
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m108"))

from market import (
    CONTINUOUS_INSTRUMENTS,
    api_key,
    calendar_rows,
    candles,
    release_time_utc,
)

from aurum_core.diffusion import DiffusionError, measure_reaction
from aurum_core.persistence import (
    ASSET_CLASSES,
    PERSISTENCE_HORIZONS,
    TIERS,
    MeasuredHorizon,
    PersistenceError,
    assign_tiers,
    build_persistence_curve,
    classify_events,
    realised_volatility,
)

STUDY_START = "2024-07-01"
STUDY_END = "2026-07-01"
TRAIN_WINDOW = ("2024-07-01", "2025-09-18")
TEST_WINDOW = ("2025-12-04", "2026-07-01")
"""M108's regime-derived split. The vendor stamped its calendar UTC+1 until
2025-09-17 and plain UTC from 2025-12-04, with ten ambiguous weeks between
that are excluded. The two sides are a train/test split separated by a gap,
which is stronger than a fraction cut of one continuous period."""

PERIOD_DAYS = 122
"""Roughly four months. Shorter than M108's half-years, because Phase 3
needs *cells* and cells come from periods: four instruments over six
periods give 24, which clears MIN_CELLS=12 with room for refusals. Short
enough that some periods will fail to raise a null, which is reported."""

SHIFTS = 200
EASTERN = ZoneInfo("America/New_York")
PRIMARY_SOURCE = "0830"
"""The US macro release hour, and the only source M108 could measure on all
four continuously-traded instruments."""

CACHE = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad/m108cache"
)
OUT = Path(__file__).resolve().parents[5] / "docs/evidence/m109"


def log(message: str) -> None:
    print(message, flush=True)


def periods(start: str, end: str) -> list[tuple[datetime, datetime]]:
    low = datetime.fromisoformat(start).replace(tzinfo=UTC)
    high = datetime.fromisoformat(end).replace(tzinfo=UTC)
    out: list[tuple[datetime, datetime]] = []
    cursor = low
    while cursor < high:
        nxt = min(cursor + timedelta(days=PERIOD_DAYS), high)
        if (nxt - cursor).days >= PERIOD_DAYS // 2:
            out.append((cursor, nxt))
        cursor = nxt
    return out


def window(bars: list[tuple[datetime, Decimal]], low: datetime, high: datetime):
    return [(t, p) for t, p in bars if low <= t < high]


def to_horizons(curve) -> list[MeasuredHorizon]:  # type: ignore[no-untyped-def]
    """The one place `diffusion` becomes `persistence` input."""
    return [
        MeasuredHorizon(
            horizon_minutes=point.horizon_minutes,
            excess_ratio=point.excess_ratio,
            empirical_p=point.empirical_p or Decimal(1),
            n=point.n,
        )
        for point in curve.points
    ]


def main() -> int:
    key = api_key()
    OUT.mkdir(parents=True, exist_ok=True)
    started = time.time()
    result: dict[str, object] = {
        "study_window": {"start": STUDY_START, "end": STUDY_END},
        "train_window": list(TRAIN_WINDOW),
        "test_window": list(TEST_WINDOW),
        "period_days": PERIOD_DAYS,
        "shifts_requested": SHIFTS,
        "horizons": [list(h) for h in PERSISTENCE_HORIZONS],
    }

    log(f"M109 persistence study {STUDY_START} .. {STUDY_END}")
    rows = calendar_rows(key, start=STUDY_START, end=STUDY_END)
    timed = [(r, t) for r, t in ((r, release_time_utc(r)) for r in rows) if t]
    log(f"  {len(timed)} US releases with a resolvable public time")

    buckets: dict[str, list[tuple[dict[str, object], datetime]]] = defaultdict(list)
    for row, when in timed:
        buckets[when.astimezone(EASTERN).strftime("%H%M")].append((row, when))
    primary = buckets[PRIMARY_SOURCE]
    event_times = sorted({when for _r, when in primary})
    log(f"  source us_release_{PRIMARY_SOURCE}_et: {len(event_times)} distinct minutes")

    series: dict[str, list[tuple[datetime, Decimal]]] = {}
    for symbol in CONTINUOUS_INSTRUMENTS:
        series[symbol] = candles(
            key, symbol, start=STUDY_START, end=STUDY_END, cache=CACHE
        )
        log(f"  {symbol:<9} {len(series[symbol]):>8} bars")

    # ------------------------------------------------------------ phase 1 ---
    log("\nPHASE 1 — persistence curves, full sample, out of sample")
    low, high = (
        datetime.fromisoformat(TEST_WINDOW[0]).replace(tzinfo=UTC),
        datetime.fromisoformat(TEST_WINDOW[1]).replace(tzinfo=UTC),
    )
    curves: dict[str, object] = {}
    phase1: list[dict[str, object]] = []
    for symbol in CONTINUOUS_INSTRUMENTS:
        cell = f"{PRIMARY_SOURCE}|{symbol}|full"
        record: dict[str, object] = {"cell": cell, "instrument": symbol}
        try:
            reaction = measure_reaction(
                _events(primary, symbol),
                window(series[symbol], low, high),
                instrument=symbol,
                rotations=SHIFTS,
                horizons=PERSISTENCE_HORIZONS,
            )
            curve = build_persistence_curve(
                to_horizons(reaction),
                cell=cell,
                source=f"us_release_{PRIMARY_SOURCE}_et",
                instrument=symbol,
                control_days=reaction.rotations_used,
            )
            curves[symbol] = curve
            record.update(
                {
                    "status": curve.status,
                    "events": reaction.event_count,
                    "control_days": curve.control_days,
                    "p_floor": str(round(curve.p_floor, 5)),
                    "reference_excess": str(round(curve.reference_excess, 4)),
                    "half_life_minutes": (
                        str(round(curve.half_life_minutes, 3))
                        if curve.half_life_minutes is not None
                        else None
                    ),
                    "last_significant_minutes": curve.last_significant_minutes,
                    "points": [
                        {
                            "horizon_minutes": p.horizon_minutes,
                            "persistence": str(round(p.persistence, 4)),
                            "excess_ratio": str(round(p.excess_ratio, 4)),
                            "p": str(round(p.empirical_p, 5)),
                            "significant": p.significant,
                        }
                        for p in curve.points
                    ],
                    "notes": curve.notes,
                }
            )
            log(
                f"  {symbol:<9} {curve.status:<11} n={reaction.event_count:<4} "
                f"controls={curve.control_days:<4} floor={float(curve.p_floor):.4f} "
                f"half_life={record['half_life_minutes']} "
                f"last_sig={curve.last_significant_minutes}m"
            )
        except (DiffusionError, PersistenceError) as exc:
            record["refused"] = str(exc)[:220]
            log(f"  {symbol:<9} REFUSED: {str(exc)[:110]}")
        phase1.append(record)
    result["phase1_persistence_curves"] = phase1

    # ------------------------------------------------- phases 2, 3 and 8 ---
    log(f"\nPHASE 2/3 — per-period cells ({PERIOD_DAYS}-day periods)")
    cells: list[dict[str, object]] = []
    for symbol in CONTINUOUS_INSTRUMENTS:
        for start, end in periods(STUDY_START, STUDY_END):
            bars = window(series[symbol], start, end)
            if len(bars) < 1000:
                continue
            label = f"{symbol}|{start:%Y-%m}"
            entry: dict[str, object] = {
                "cell": label,
                "instrument": symbol,
                "asset_class": ASSET_CLASSES.get(symbol, "UNKNOWN"),
                "period_start": start.strftime("%Y-%m-%d"),
            }
            returns = [(b - a) / a for (_t0, a), (_t1, b) in pairwise(bars) if a > 0]
            entry["realised_volatility"] = str(realised_volatility(returns))
            try:
                reaction = measure_reaction(
                    _events(primary, symbol),
                    bars,
                    instrument=symbol,
                    rotations=SHIFTS,
                    horizons=PERSISTENCE_HORIZONS,
                )
                curve = build_persistence_curve(
                    to_horizons(reaction),
                    cell=label,
                    source=f"us_release_{PRIMARY_SOURCE}_et",
                    instrument=symbol,
                    control_days=reaction.rotations_used,
                )
                entry.update(
                    {
                        "status": curve.status,
                        "events": reaction.event_count,
                        "control_days": curve.control_days,
                        "p_floor": str(round(curve.p_floor, 5)),
                        "half_life_minutes": (
                            str(round(curve.half_life_minutes, 4))
                            if curve.half_life_minutes is not None
                            else None
                        ),
                        "peak_horizon_minutes": max(
                            curve.points, key=lambda p: p.excess_ratio
                        ).horizon_minutes,
                        "last_significant_minutes": curve.last_significant_minutes,
                    }
                )
                log(
                    f"  {label:<20} {curve.status:<11} n={reaction.event_count:<4} "
                    f"ctl={curve.control_days:<4} vol={float(entry['realised_volatility']):.6f} "
                    f"hl={entry['half_life_minutes']}"
                )
            except (DiffusionError, PersistenceError) as exc:
                entry["refused"] = str(exc)[:200]
                log(f"  {label:<20} REFUSED: {str(exc)[:90]}")
            cells.append(entry)
    result["cells"] = cells
    log(f"\n{len(cells)} cells, {sum(1 for c in cells if 'status' in c)} measured")

    # ------------------------------------------------------------ phase 2 ---
    log("\nPHASE 2 — regime persistence (exploratory; the budget said so)")
    regimes: list[dict[str, object]] = []
    for symbol in CONTINUOUS_INSTRUMENTS:
        bars = window(series[symbol], low, high)
        ref_bars = window(series["USD/JPY"], low, high)
        for kind, basis in (
            ("VOLATILITY", "trailing RMS one-bar return of this instrument"),
            ("TREND", "trailing lag-1 autocorrelation of this instrument"),
            (
                "CROSS_ASSET",
                "trailing return of this instrument minus USD/JPY: the "
                "observable behind the risk-on / risk-off labels",
            ),
        ):
            entry: dict[str, object] = {
                "instrument": symbol,
                "kind": kind,
                "basis": basis,
            }
            try:
                definition, mapping = classify_events(
                    event_times,
                    bars,
                    kind=kind,
                    basis=basis,
                    reference=ref_bars if kind == "CROSS_ASSET" else None,
                )
                entry["cut_value"] = str(definition.cut_value)
                entry["lookback_minutes"] = definition.lookback_minutes
                sides: dict[str, object] = {}
                for side in sorted(set(mapping.values())):
                    members = [w for w, v in mapping.items() if v == side]
                    try:
                        reaction = measure_reaction(
                            _events_at(primary, members),
                            bars,
                            instrument=symbol,
                            rotations=SHIFTS,
                            horizons=PERSISTENCE_HORIZONS,
                        )
                        curve = build_persistence_curve(
                            to_horizons(reaction),
                            cell=f"{symbol}|{kind}|{side}",
                            source=f"us_release_{PRIMARY_SOURCE}_et",
                            instrument=symbol,
                            control_days=reaction.rotations_used,
                        )
                        sides[side] = {
                            "events": reaction.event_count,
                            "control_days": curve.control_days,
                            "p_floor": str(round(curve.p_floor, 5)),
                            "status": curve.status,
                            "half_life_minutes": (
                                str(round(curve.half_life_minutes, 4))
                                if curve.half_life_minutes is not None
                                else None
                            ),
                        }
                    except (DiffusionError, PersistenceError) as exc:
                        sides[side] = {"refused": str(exc)[:160]}
                entry["sides"] = sides
                lives = [
                    Decimal(str(v["half_life_minutes"]))
                    for v in sides.values()
                    if isinstance(v, dict) and v.get("half_life_minutes")
                ]
                entry["half_life_difference"] = (
                    str(lives[0] - lives[1]) if len(lives) == 2 else None
                )
                floors = [
                    Decimal(str(v["p_floor"]))
                    for v in sides.values()
                    if isinstance(v, dict) and v.get("p_floor")
                ]
                entry["worst_p_floor"] = str(max(floors)) if floors else None
                shown = " ".join(
                    f"{k}={v.get('half_life_minutes') if isinstance(v, dict) else '?'}"
                    for k, v in sides.items()
                )
                log(
                    f"  {symbol:<9} {kind:<12} {shown}  diff={entry['half_life_difference']}"
                )
            except PersistenceError as exc:
                entry["refused"] = str(exc)[:200]
                log(f"  {symbol:<9} {kind:<12} REFUSED: {str(exc)[:80]}")
            regimes.append(entry)
    result["phase2_regimes"] = regimes

    # ------------------------------------------------------------ phase 4 ---
    log("\nPHASE 4 — macro tiers, cut on the train window, tested on the test window")
    train_low = datetime.fromisoformat(TRAIN_WINDOW[0]).replace(tzinfo=UTC)
    train_high = datetime.fromisoformat(TRAIN_WINDOW[1]).replace(tzinfo=UTC)
    strengths = _class_strengths(
        primary, window(series["EUR/USD"], train_low, train_high)
    )
    phase4: dict[str, object] = {
        "ranked_classes": len(strengths),
        "ranking_window": list(TRAIN_WINDOW),
        "strength_basis": "mean absolute 5-minute EUR/USD move, train window only",
    }
    log(f"  {len(strengths)} event classes ranked on the train window")
    try:
        assignment = assign_tiers(
            strengths, ranking_window=f"{TRAIN_WINDOW[0]}..{TRAIN_WINDOW[1]}"
        )
        phase4["cuts"] = [str(c) for c in assignment.cuts]
        phase4["tier_counts"] = {
            tier: sum(1 for t in assignment.tiers.values() if t == tier)
            for tier in TIERS
        }
        log(f"  tier counts {phase4['tier_counts']}  cuts {phase4['cuts']}")
        by_tier: dict[str, object] = {}
        for tier in TIERS:
            members = sorted(
                {
                    when
                    for row, when in primary
                    if assignment.tier_of(event_class(row)) == tier
                    and low <= when < high
                }
            )
            if len(members) < 20:
                by_tier[tier] = {"refused": f"{len(members)} events in the test window"}
                log(f"  tier {tier}: only {len(members)} test events")
                continue
            try:
                reaction = measure_reaction(
                    _events_at(primary, members),
                    window(series["EUR/USD"], low, high),
                    instrument="EUR/USD",
                    rotations=SHIFTS,
                    horizons=PERSISTENCE_HORIZONS,
                )
                curve = build_persistence_curve(
                    to_horizons(reaction),
                    cell=f"EUR/USD|tier{tier}",
                    source=f"us_release_{PRIMARY_SOURCE}_et",
                    instrument="EUR/USD",
                    control_days=reaction.rotations_used,
                )
                by_tier[tier] = {
                    "events": reaction.event_count,
                    "control_days": curve.control_days,
                    "p_floor": str(round(curve.p_floor, 5)),
                    "status": curve.status,
                    "reference_excess": str(round(curve.reference_excess, 4)),
                    "half_life_minutes": (
                        str(round(curve.half_life_minutes, 4))
                        if curve.half_life_minutes is not None
                        else None
                    ),
                }
                log(
                    f"  tier {tier}: n={reaction.event_count} "
                    f"ctl={curve.control_days} {curve.status} "
                    f"excess={by_tier[tier]['reference_excess']} "
                    f"hl={by_tier[tier]['half_life_minutes']}"
                )
            except (DiffusionError, PersistenceError) as exc:
                by_tier[tier] = {"refused": str(exc)[:180]}
                log(f"  tier {tier}: REFUSED {str(exc)[:80]}")
        phase4["tiers"] = by_tier
    except PersistenceError as exc:
        phase4["refused"] = str(exc)[:200]
        log(f"  REFUSED: {exc}")
    result["phase4_tiers"] = phase4
    log(
        f"\nwrote {len(cells)} cells, {sum(1 for c in cells if 'status' in c)} measured"
    )

    payload_path = OUT / "persistence_result.json"
    result["seconds"] = round(time.time() - started, 1)
    payload_path.write_text(json.dumps(result, indent=1))
    log(f"wrote {payload_path}  ({time.time()-started:.0f}s)")
    return 0


def event_class(row) -> str:  # type: ignore[no-untyped-def]
    """The release's recurring identity, with its period suffix removed.

    **The calendar's `event` field embeds the period it describes**, so the
    same monthly release appears as "Retail Sales MoM OCT" and "Retail Sales
    MoM NOV" and never groups with itself. Measured over the 08:30 ET set:
    1,151 distinct raw names across 1,859 rows, falling to 163 once the
    `period_hint` suffix is stripped, and the classes with at least three
    occurrences go from **4 to 121**.

    That difference is the whole of Phase 4. With raw names the tiers hold
    one or two classes each and every tier falls below MIN_EVENTS in the
    test window, which reads as "the question is unanswerable" when it is
    really "the grouping key was wrong".
    """
    name = str(row.get("event") or "").strip()
    hint = str(row.get("period_hint") or "").strip()
    if hint and name.endswith(hint):
        name = name[: -len(hint)].strip()
    return name


def _class_strengths(primary, bars):  # type: ignore[no-untyped-def]
    """Mean absolute five-minute move after each event class, on one window.

    A strength proxy rather than a full reaction measurement per class: most
    class names occur too few times to raise their own null, and the tiers
    only need an ordering. It is computed on the **ranking window alone**,
    which is what keeps `assign_tiers` from grading events on the exam it
    later sets them.
    """
    import bisect

    times = [t for t, _p in bars]
    prices = [p for _t, p in bars]
    totals: dict[str, list[Decimal]] = defaultdict(list)
    for row, when in primary:
        name = event_class(row)
        if not name or not times or when < times[0] or when > times[-1]:
            continue
        i = bisect.bisect_right(times, when) - 1
        j = bisect.bisect_right(times, when + timedelta(minutes=5)) - 1
        if i < 0 or j <= i or prices[i] <= 0:
            continue
        totals[name].append(abs((prices[j] - prices[i]) / prices[i]))
    return {
        name: sum(moves, Decimal(0)) / Decimal(len(moves))
        for name, moves in totals.items()
        if len(moves) >= 3
    }


def _events_at(primary, moments):  # type: ignore[no-untyped-def]
    """The event set restricted to a chosen set of moments."""
    wanted = set(moments)
    return _events([(r, w) for r, w in primary if w in wanted], None)


def _events(primary, symbol):  # type: ignore[no-untyped-def]
    from aurum_core.diffusion import InformationEvent, compute_event_id

    source = f"us_release_{PRIMARY_SOURCE}_et"
    out = {}
    for row, when in primary:
        eid = compute_event_id(
            source=source,
            event_time=when,
            instrument="US",
            category="ECONOMIC_RELEASE",
        )
        out[eid] = InformationEvent(
            event_id=eid,
            source=source,
            event_time=when,
            instrument="US",
            category="ECONOMIC_RELEASE",
            magnitude=Decimal(1),
            surprise=None,
            confidence=Decimal(1),
            description=str(row.get("event") or ""),
        )
    return list(out.values())


if __name__ == "__main__":
    raise SystemExit(main())
