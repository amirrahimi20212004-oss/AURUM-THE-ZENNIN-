"""Derive the economic calendar's UTC offset, and when the vendor changed it.

**This script exists because the obvious answer is wrong.** Probing a
single year of data says the calendar is stamped at a fixed UTC+1 with no
daylight saving, and that is true for 2024 and false for 2026. The vendor
changed the convention partway through the archive, and a study that
applies one correction across the whole window silently misplaces every
release on one side of the change — which is not a subtle degradation. The
first M108 run made exactly that mistake: a filter for 08:30 ET releases
returned twelve to fourteen a month through 2025-11 and then roughly one a
month, and the collapse looked like missing data rather than a wrong
correction.

**The method.** US Initial Jobless Claims is published at 08:30
America/New_York every Thursday, by statute, without exception. Its true
UTC time is therefore known exactly for every release date. Subtracting it
from the vendor's stamp gives the offset in force on that day, measured
rather than inferred, and it needs no assumption about the vendor at all.

**The finding.** Across 109 release days from 2024-07 to 2026-09:

* 2024-07-03 .. 2025-09-17 — offset +1 on all 65 days,
* 2025-09-18 .. 2025-12-03 — ambiguous: two days carry both +1 and 0 for
  the same release, and 2025-11-18 carries -2,
* 2025-12-04 .. 2026-09-15 — offset 0 on all 41 days, and correctly
  tracking US daylight saving (13:30 UTC in winter, 12:30 in summer),
  which the earlier regime did not.

The ambiguous span is **excluded** rather than assigned a best guess. It is
ten weeks out of twenty-six months, and a guess there would be
indistinguishable from data everywhere it was wrong.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))

from market import api_key, calendar_rows

EASTERN = ZoneInfo("America/New_York")
UTC_ZONE = ZoneInfo("UTC")

ANCHOR_EVENT = "jobless claims"
ANCHOR_ET_TIME = "08:30:00"
"""US Initial Jobless Claims. Chosen because its publication time is fixed
by statute rather than by convention, it is weekly (so the sample is large),
and it spans the whole archive."""

OUT = Path(__file__).resolve().parents[5] / "docs/evidence/m108"


def implied_offsets(rows: list[dict[str, object]]) -> dict[str, list[int]]:
    """Offset in hours implied by each anchor release, keyed by date."""
    out: dict[str, set[int]] = {}
    for row in rows:
        if ANCHOR_EVENT not in str(row.get("event", "")).lower():
            continue
        day = str(row.get("date"))[:10]
        stamp = str(row.get("datetime") or "")
        if len(stamp) < 19:
            continue
        stamped = datetime.fromisoformat(stamp[:19])
        true_utc = (
            datetime.fromisoformat(f"{day}T{ANCHOR_ET_TIME}")
            .replace(tzinfo=EASTERN)
            .astimezone(UTC_ZONE)
            .replace(tzinfo=None)
        )
        hours = round((stamped - true_utc).total_seconds() / 3600)
        out.setdefault(day, set()).add(hours)
    return {day: sorted(values) for day, values in sorted(out.items())}


def main() -> int:
    rows = calendar_rows(api_key(), start="2024-07-01", end="2026-09-16")
    offsets = implied_offsets(rows)
    if not offsets:
        print("no anchor releases found", file=sys.stderr)
        return 1

    transitions: list[dict[str, object]] = []
    previous: list[int] | None = None
    for day, values in offsets.items():
        if values != previous:
            transitions.append({"date": day, "implied_offset": values})
            previous = values

    counts = Counter(tuple(v) for v in offsets.values())
    unambiguous = {day: v[0] for day, v in offsets.items() if len(v) == 1}
    clean_plus_one = sorted(d for d, v in unambiguous.items() if v == 1)
    clean_zero = sorted(d for d, v in unambiguous.items() if v == 0)

    result = {
        "anchor": {
            "event": ANCHOR_EVENT,
            "true_time_et": ANCHOR_ET_TIME,
            "why": (
                "publication time fixed by statute, weekly, spans the whole " "archive"
            ),
        },
        "release_days": len(offsets),
        "offset_day_counts": {str(list(k)): v for k, v in counts.items()},
        "transitions": transitions,
        "regime_plus_one": {
            "first": clean_plus_one[0] if clean_plus_one else None,
            "last": clean_plus_one[-1] if clean_plus_one else None,
            "days": len(clean_plus_one),
        },
        "regime_zero": {
            "first": clean_zero[0] if clean_zero else None,
            "last": clean_zero[-1] if clean_zero else None,
            "days": len(clean_zero),
        },
        "per_day": offsets,
    }

    print(f"anchor release days: {len(offsets)}")
    for t in transitions:
        print(f"  {t['date']}: implied offset {t['implied_offset']}")
    print(f"  +1 regime: {result['regime_plus_one']}")
    print(f"   0 regime: {result['regime_zero']}")

    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "calendar_offset_regimes.json"
    target.write_text(json.dumps(result, indent=1))
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
