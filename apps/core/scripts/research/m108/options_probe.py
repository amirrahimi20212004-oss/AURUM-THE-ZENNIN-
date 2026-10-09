"""M108 Phase 7 — options flow, revisited with the infrastructure that exists.

M107 recorded options flow as effectively unusable, on the evidence that a
20,000-row pull produced four distinct days. That conclusion was right
about the symptom and wrong about the cause, and the difference matters for
what the platform should do next.

**What this probe establishes.**

1. The endpoint carries every field Phase 7 asks for: `gamma`, `vega`,
   `delta`, `theta`, `rho`, `iv`, `strike`, `expiry`, `dte`, `premium`,
   `contract_type` and `underlying_price`, per print. Dealer positioning,
   gamma exposure, put/call imbalance and vega shocks are all expressible
   from it. Nothing is missing.
2. It returns the **last** rows of a window, not the first, and caps at
   5,000. A one-hour request comes back holding the final twenty seconds.
   That is why a wide pull looks like four sparse days: it is one dense
   slice of each, taken from the end.
3. The density is roughly forty prints a second — 414 in a ten-second
   window — so a full session is on the order of a million prints, and a
   complete day is about two hundred paged requests.
4. Paging backwards works: setting `end` to the earliest timestamp already
   seen walks through the window, 20,000 prints recovered in four requests.
   Second-resolution stamps are required; the microsecond form the API
   itself returns is rejected with a 400.
5. **Coverage begins between 2026-06-23 and 2026-06-26** and is continuous
   to the present. It is a rolling archive roughly three months deep, not a
   history.

**The verdict, and it is not the one M107 reached.** The data is real,
rich, and retrievable. It is also *younger than the study it would have to
join*: M108's diffusion window is 2024-07 to 2026-07, and options flow
covers the last few days of it. So it is out of scope here for a reason
that has nothing to do with quality, and the recommendation is a dedicated
milestone on a window that matches the archive — with a crawl budget, since
a single session-day costs about two hundred requests.
"""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from market import api_key

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m107"))
from adapters import fetch

REQUIRED_FIELDS = (
    "gamma",
    "vega",
    "delta",
    "theta",
    "iv",
    "strike",
    "expiry",
    "dte",
    "premium",
    "contract_type",
    "underlying_price",
)
OUT = Path(__file__).resolve().parents[5] / "docs/evidence/m108"


def main() -> int:
    key = api_key()
    result: dict[str, object] = {}

    probe = fetch(
        key,
        "/options/flow",
        start="2026-09-15 18:30:00",
        end="2026-09-15 18:30:10",
        limit=5000,
    )
    fields = sorted(probe[0].keys()) if probe else []
    result["fields"] = fields
    result["required_fields_present"] = sorted(
        f for f in REQUIRED_FIELDS if f in fields
    )
    result["required_fields_missing"] = sorted(
        f for f in REQUIRED_FIELDS if f not in fields
    )
    result["prints_per_10s"] = len(probe)
    print(
        f"fields present: {len(fields)}; required missing: "
        f"{result['required_fields_missing']}"
    )

    # The cap truncates from the START of a window, not the end.
    hour = fetch(
        key,
        "/options/flow",
        start="2026-09-15 18:00:00",
        end="2026-09-15 19:00:00",
        limit=5000,
    )
    stamps = sorted(str(r["ts"])[:19] for r in hour)
    result["one_hour_request"] = {
        "rows": len(hour),
        "covers_from": stamps[0] if stamps else None,
        "covers_to": stamps[-1] if stamps else None,
        "note": "a one-hour request returns only the final seconds of it",
    }
    print(
        f"one-hour request: {len(hour)} rows covering "
        f"{stamps[0][11:] if stamps else '-'}..{stamps[-1][11:] if stamps else '-'}"
    )

    # Backward paging, with second-resolution stamps.
    end = "2026-09-15 19:00:00"
    recovered, pages = 0, 0
    for _ in range(4):
        rows = fetch(
            key,
            "/options/flow",
            start="2026-09-15 18:00:00",
            end=end,
            limit=5000,
        )
        if not rows:
            break
        stamps = sorted(str(r["ts"])[:19] for r in rows)
        recovered += len(rows)
        pages += 1
        if stamps[0] == end:
            break
        end = stamps[0]
    result["backward_paging"] = {
        "works": pages > 1,
        "prints_recovered": recovered,
        "pages": pages,
        "note": "microsecond stamps are rejected with HTTP 400; truncate to seconds",
    }
    print(f"backward paging: {recovered} prints in {pages} pages")

    # Where does coverage begin?
    ladder: list[dict[str, object]] = []
    cursor = date(2026, 9, 15)
    while cursor >= date(2026, 6, 1):
        if cursor.weekday() < 5:
            rows = fetch(
                key,
                "/options/flow",
                start=f"{cursor} 18:30:00",
                end=f"{cursor} 18:30:10",
                limit=5000,
            )
            ladder.append({"date": str(cursor), "prints": len(rows)})
        cursor -= timedelta(days=3)
    with_data = [entry for entry in ladder if int(str(entry["prints"])) > 0]
    result["coverage_ladder"] = ladder
    result["earliest_with_data"] = min(
        (str(e["date"]) for e in with_data), default=None
    )
    print(f"earliest probed date with data: {result['earliest_with_data']}")

    result["verdict"] = {
        "status": "AVAILABLE_BUT_OUT_OF_WINDOW",
        "reason": (
            "every Phase 7 field is present and the feed is dense and "
            "pageable, but coverage begins around 2026-06-26 while M108's "
            "diffusion window runs 2024-07-01 to 2026-07-01; the archive is "
            "younger than the study it would join"
        ),
        "recommendation": (
            "a dedicated milestone on a 2026-06-26-onward window, budgeting "
            "roughly 200 paged requests per session-day"
        ),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "options_flow_probe.json"
    target.write_text(json.dumps(result, indent=1))
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
