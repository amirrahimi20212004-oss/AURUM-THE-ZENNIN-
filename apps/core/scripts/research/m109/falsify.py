"""M109 Phase 9 — falsification by fabricated events.

The brief asks for three nulls and says a finding survives only if all three
fail. Two of the three are already built into the measurement: the day-shift
null runs inside `diffusion.reaction`, and the shuffled-event null is
implemented in the package as the anti-conservative rung of the ladder.
Running the shuffled one here would demonstrate a bias this programme has
already measured twice, so this script spends its effort on the question
those nulls cannot answer about themselves:

**How often does the whole pipeline call a fabricated event set real?**

Every defence in `diffusion` and `persistence` is a claim about calibration,
and calibration is testable directly. This run builds event sets that carry
no information by construction — the same number of events as the real set,
placed at times drawn deterministically across the series — and pushes each
through the identical measurement. A correctly calibrated pipeline should
return a significant reference horizon about five per cent of the time at
alpha 0.05. Materially more means the machinery manufactures findings;
materially less means it is conservative and the real results understate.

**Time of day is preserved.** Fabricated events are placed at the same clock
minute as a real release on a different date, not at arbitrary moments. A
fabricated set scattered across all hours would be compared against
day-shifted controls at those same scattered hours, so the test would still
be internally consistent — but it would no longer resemble the real
measurement, and the point is to test the pipeline as it actually runs.
"""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m108"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from market import api_key, calendar_rows, candles, release_time_utc
from persist import (
    CACHE,
    STUDY_END,
    STUDY_START,
    TEST_WINDOW,
    to_horizons,
)

from aurum_core.diffusion import (
    DiffusionError,
    InformationEvent,
    compute_event_id,
    measure_reaction,
)
from aurum_core.persistence import (
    PERSISTENCE_HORIZONS,
    SIGNIFICANCE_ALPHA,
    PersistenceError,
    build_persistence_curve,
)

EASTERN = ZoneInfo("America/New_York")
OUT = Path(__file__).resolve().parents[5] / "docs/evidence/m109"
FABRICATED_SETS = 40
FABRICATED_EVENTS = 30
"""Events per fabricated set, rather than matching the real set's 87.

**Because candidate times are scarce, and that scarcity is the same
structural fact as everything else in this milestone.** A fabricated event
must sit at a real release clock-minute on a date the real set does not
use, and release days crowd out exactly those dates — EUR/USD offers 121
such times in the test window. Drawing 87 of 121 for each set makes any two
sets nearly identical, so forty of them are closer to one or two
independent tests than to forty. Thirty of 121 leaves the sets materially
distinct, and thirty is also the size of the tier-A set whose calibration
matters most."""

SHIFTS = 200
INSTRUMENTS = ("EUR/USD", "BTC/USD")


def log(message: str) -> None:
    print(message, flush=True)


def main() -> int:
    key = api_key()
    started = time.time()
    rows = calendar_rows(key, start=STUDY_START, end=STUDY_END)
    timed = [(r, t) for r, t in ((r, release_time_utc(r)) for r in rows) if t]
    real = sorted(
        {t for _r, t in timed if t.astimezone(EASTERN).strftime("%H%M") == "0830"}
    )
    low = datetime.fromisoformat(TEST_WINDOW[0]).replace(tzinfo=UTC)
    high = datetime.fromisoformat(TEST_WINDOW[1]).replace(tzinfo=UTC)
    in_window = [t for t in real if low <= t < high]
    log(
        f"Phase 9 falsification: {len(in_window)} real 08:30 ET events in the "
        f"test window, {FABRICATED_SETS} fabricated sets per instrument"
    )

    result: dict[str, object] = {
        "fabricated_sets": FABRICATED_SETS,
        "alpha": str(SIGNIFICANCE_ALPHA),
        "real_events_in_window": len(in_window),
        "instruments": {},
    }

    for symbol in INSTRUMENTS:
        bars = [
            (t, p)
            for t, p in candles(
                key, symbol, start=STUDY_START, end=STUDY_END, cache=CACHE
            )
            if low <= t < high
        ]
        # The set of clock minutes a real release could occupy, on dates the
        # real set does not use. Fabricated events keep the release hour and
        # change only the date, so the comparison stays like for like.
        real_dates = {t.date() for t in in_window}
        candidates = sorted(
            {
                t
                for t, _p in bars
                if t.astimezone(EASTERN).strftime("%H%M")
                in {r.astimezone(EASTERN).strftime("%H%M") for r in in_window}
                and t.date() not in real_dates
            }
        )
        log(f"  {symbol}: {len(bars)} bars, {len(candidates)} candidate fake times")
        if len(candidates) < FABRICATED_EVENTS * 2:
            log(
                f"  {symbol}: {len(candidates)} candidate times is under "
                f"{FABRICATED_EVENTS * 2}; sets would be near-identical, skipped"
            )
            continue

        outcomes: list[dict[str, object]] = []
        overlaps: list[int] = []
        statuses: dict[str, int] = defaultdict(int)
        significant = 0
        attempted = 0
        for index in range(FABRICATED_SETS):
            # A deterministic stride through the candidate list: set `index`
            # takes every k-th candidate starting at `index`. No seed to
            # disclose and a replay reproduces every set exactly.
            # Coprime striding: each set walks the candidate list with its
            # own step, so consecutive sets share few members rather than
            # differing by one position.
            step = 1 + (index * 7) % max(len(candidates) - 1, 1)
            picked = [
                candidates[(index * 3 + slot * step) % len(candidates)]
                for slot in range(FABRICATED_EVENTS)
            ]
            picked = sorted(set(picked))
            if len(picked) < 20:
                continue
            overlaps.append(len(picked))
            events = [
                InformationEvent(
                    event_id=compute_event_id(
                        source=f"fabricated_{index}",
                        event_time=when,
                        instrument="US",
                        category="ECONOMIC_RELEASE",
                    ),
                    source=f"fabricated_{index}",
                    event_time=when,
                    instrument="US",
                    category="ECONOMIC_RELEASE",
                    magnitude=Decimal(1),
                    surprise=None,
                    confidence=Decimal(1),
                )
                for when in picked
            ]
            attempted += 1
            try:
                reaction = measure_reaction(
                    events,
                    bars,
                    instrument=symbol,
                    rotations=SHIFTS,
                    horizons=PERSISTENCE_HORIZONS,
                )
                curve = build_persistence_curve(
                    to_horizons(reaction),
                    cell=f"fabricated_{index}|{symbol}",
                    source=f"fabricated_{index}",
                    instrument=symbol,
                    control_days=reaction.rotations_used,
                )
            except (DiffusionError, PersistenceError) as exc:
                outcomes.append({"set": index, "refused": str(exc)[:120]})
                continue
            reference = curve.points[0]
            statuses[curve.status] += 1
            if reference.significant:
                significant += 1
            outcomes.append(
                {
                    "set": index,
                    "events": reaction.event_count,
                    "control_days": curve.control_days,
                    "status": curve.status,
                    "reference_p": str(round(reference.empirical_p, 5)),
                    "reference_excess_ratio": str(round(reference.excess_ratio, 4)),
                    "significant": reference.significant,
                }
            )

        measured = sum(1 for o in outcomes if "status" in o)
        rate = Decimal(significant) / Decimal(measured) if measured else Decimal(0)
        result["instruments"][symbol] = {  # type: ignore[index]
            "attempted": attempted,
            "measured": measured,
            "significant_reference_horizon": significant,
            "false_positive_rate": str(round(rate, 4)),
            "expected_rate": str(SIGNIFICANCE_ALPHA),
            "events_per_set": FABRICATED_EVENTS,
            "candidate_times": len(candidates),
            "mean_distinct_events_per_set": (
                str(round(Decimal(sum(overlaps)) / Decimal(len(overlaps)), 2))
                if overlaps
                else None
            ),
            "statuses": dict(statuses),
            "outcomes": outcomes,
        }
        log(
            f"  {symbol}: {significant}/{measured} fabricated sets returned a "
            f"significant reference horizon = {float(rate):.3f} "
            f"(expected {float(SIGNIFICANCE_ALPHA):.3f})  statuses={dict(statuses)}"
        )

    result["seconds"] = round(time.time() - started, 1)
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "falsification.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"wrote {target}  ({time.time()-started:.0f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
