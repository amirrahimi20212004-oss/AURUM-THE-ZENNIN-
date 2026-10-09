"""M108 Phase 6 — does a market's reaction to a source decay over time?

Every gate in `diffusion.governance` and `feature.governance` is evaluated
once, over one window, and answers "did this hold over the period tested".
None of them answers "does it still hold". A relationship that worked for a
year and stopped passes all of them forever, because the window that proved
it never moves.

This run measures the same source-instrument reaction **separately in each
period** of the study window and hands the sequence to
`feature.build_lifespan`, which reads a birth, a death, a half-life and a
decay rate off the measured periods. Nothing is fitted: fitting a decay
curve is an optimisation with free parameters chosen to describe the sample
it was fitted to, and this programme has spent four milestones removing
exactly that kind of number.

**The measurement may refuse, and refusing is a result.** A period is short,
and the day-shift null needs event-free days at the same clock time. A
source that fires most weekdays does not have many, so a per-period null can
easily fall below the minimum. Where that happens the period is recorded as
unmeasurable rather than imputed, and a lifespan is built only from what was
actually measured.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))

from diffuse import CACHE, STUDY_END, STUDY_START, build_events
from market import api_key, calendar_rows, candles, release_time_utc

from aurum_core.diffusion import DiffusionError, measure_reaction
from aurum_core.feature import FeaturePeriodScore, build_lifespan

EASTERN = ZoneInfo("America/New_York")
OUT = Path(__file__).resolve().parents[5] / "docs/evidence/m108"

PERIOD_DAYS = 182
"""Half-years. Quarters were tried first and mostly refused: a 90-day
window holds too few event-free days at a fixed clock time for the
day-shift null to reach its 20-placement minimum."""

CELLS: tuple[tuple[str, str], ...] = (
    ("0830", "EUR/USD"),
    ("0830", "USD/JPY"),
    ("0830", "XAU/USD"),
    ("0830", "BTC/USD"),
    ("1030", "SPY"),
)
"""The cells the main run could measure at all. Testing evolution on a cell
that was never measurable would produce a lifespan out of refusals."""


def periods(start: str, end: str) -> list[tuple[datetime, datetime]]:
    low = datetime.fromisoformat(start).replace(tzinfo=UTC)
    high = datetime.fromisoformat(end).replace(tzinfo=UTC)
    out: list[tuple[datetime, datetime]] = []
    cursor = low
    while cursor < high:
        nxt = min(cursor + timedelta(days=PERIOD_DAYS), high)
        out.append((cursor, nxt))
        cursor = nxt
    return out


def main() -> int:
    key = api_key()
    rows = calendar_rows(key, start=STUDY_START, end=STUDY_END)
    timed = [(r, t) for r, t in ((r, release_time_utc(r)) for r in rows) if t]
    print(f"{len(timed)} US releases with a resolvable public time")

    buckets: dict[str, list[tuple[dict[str, object], datetime]]] = {}
    for row, when in timed:
        buckets.setdefault(when.astimezone(EASTERN).strftime("%H%M"), []).append(
            (row, when)
        )

    result: dict[str, object] = {"period_days": PERIOD_DAYS, "cells": []}
    for hhmm, symbol in CELLS:
        items = buckets.get(hhmm, [])
        events = build_events(
            [r for r, _ in items],
            source=f"us_release_{hhmm}_et",
            times=[t for _, t in items],
        )
        bars = candles(key, symbol, start=STUDY_START, end=STUDY_END, cache=CACHE)
        scores: list[FeaturePeriodScore] = []
        detail: list[dict[str, object]] = []
        for low, high in periods(STUDY_START, STUDY_END):
            window = [(t, p) for t, p in bars if low <= t < high]
            entry: dict[str, object] = {
                "period_start": low.strftime("%Y-%m-%d"),
                "period_end": high.strftime("%Y-%m-%d"),
            }
            try:
                curve = measure_reaction(
                    events, window, instrument=symbol, rotations=120
                )
            except DiffusionError as exc:
                entry["refused"] = str(exc)[:180]
                detail.append(entry)
                continue
            peak = max(curve.points, key=lambda p: p.excess_ratio)
            assert curve.empirical_p is not None
            scores.append(
                FeaturePeriodScore(
                    period_start=low,
                    period_end=high - timedelta(seconds=1),
                    value=peak.excess_ratio,
                    empirical_p=curve.empirical_p,
                    n=curve.event_count,
                )
            )
            entry.update(
                {
                    "events": curve.event_count,
                    "placements": curve.rotations_used,
                    "peak_excess": str(round(peak.excess_ratio, 4)),
                    "peak_horizon": peak.horizon,
                    "empirical_p": str(round(curve.empirical_p, 5)),
                }
            )
            detail.append(entry)

        cell: dict[str, object] = {
            "source": f"us_release_{hhmm}_et",
            "instrument": symbol,
            "periods": detail,
            "periods_measured": len(scores),
        }
        if len(scores) >= 2:
            life = build_lifespan(f"reaction_{hhmm}_{symbol}", scores)
            cell["lifespan"] = {
                "birth_date": life.birth_date.strftime("%Y-%m-%d"),
                "death_date": (
                    life.death_date.strftime("%Y-%m-%d") if life.death_date else None
                ),
                "is_alive": life.is_alive,
                "peak_value": str(round(life.peak_value, 4)),
                "periods_alive": life.periods_alive,
                "periods_measured": life.periods_measured,
                "half_life_periods": (
                    str(round(life.half_life_periods, 3))
                    if life.half_life_periods is not None
                    else None
                ),
                "decay_rate_per_period": (
                    str(round(life.decay_rate_per_period, 5))
                    if life.decay_rate_per_period is not None
                    else None
                ),
                "notes": life.notes,
            }
            print(
                f"  {hhmm} {symbol:<9} measured {len(scores)}/"
                f"{len(detail)} periods  alive={life.is_alive} "
                f"alive_in={life.periods_alive}  "
                f"decay={life.decay_rate_per_period}"
            )
        else:
            cell["lifespan"] = None
            print(
                f"  {hhmm} {symbol:<9} measured {len(scores)}/{len(detail)} "
                "periods — too few for a lifespan"
            )
        result["cells"].append(cell)  # type: ignore[union-attr]

    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "feature_evolution.json"
    target.write_text(json.dumps(result, indent=1))
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
