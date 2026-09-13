"""M92 Part 10 -- surviving findings under configured vs measured costs.

WHAT THE TWO NUMBERS ACTUALLY ARE, because the difference decides the report:

  CONFIGURED 0.25 px   A backtest constant. DOC-11 sec.5 states all three cost
                       components are "explicit, required ... none has a
                       built-in default", and AC-11-3 records that "no concrete
                       spread/slippage/commission magnitude is asserted as a
                       fact about any market", both deferred to B-03.
                       M83's economics.md attributes 0.25 to M77 as
                       "spread 0.15 + 2 x slippage 0.05" measured on gold fills.
                       That contradicts DOC-11 and is corrected here.

  MEASURED 0.60 px     The median QUOTED SPREAD of 8,605,401 XAU/USD ticks,
                       M91-corrected (Artifact A removed). It is a LOWER BOUND
                       on friction: it contains no slippage at all, and DOC-11
                       sec.5 models slippage as a separate charge at both entry
                       and exit. True round-trip friction is 0.60 + slippage.

PERIOD MISMATCH, stated up front: the edges come from 2021-01..2024-07 candles;
the spread is measured on 2026 ticks. Aurum has no bid/ask before 2026-04-27, so
this cannot be fixed -- only declared.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

OUT = Path(sys.argv[1])

CONFIGURED = 0.25

# M91-corrected clean XAU/USD quoted spread, docs/evidence/m91/01-section0.
MEASURED = {
    "median": 0.6000,
    "p90": 0.6600,
    "p95": 0.6750,
    "p99": 0.8260,
}

# Per-trade edge in XAU/USD price units, at the corpus median ATR of 1.0629.
# Every figure is quoted from docs/evidence/m83/economics.md; none is re-derived.
FINDINGS = [
    {
        "id": "F-01a",
        "name": "distance_from_prev_low, full corpus",
        "horizon": 3,
        "edge_px": -0.00296,
        "note": "extreme deciles ordered the WRONG WAY; loses money before friction",
    },
    {
        "id": "F-01b",
        "name": "distance_from_prev_low, full corpus",
        "horizon": 12,
        "edge_px": 0.03517,
        "note": "",
    },
    {
        "id": "F-01c",
        "name": "distance_from_prev_low, new_york",
        "horizon": 3,
        "edge_px": 0.01714,
        "note": "",
    },
    {
        "id": "F-01d",
        "name": "distance_from_prev_low, new_york",
        "horizon": 12,
        "edge_px": 0.09142,
        "note": "long/short spread",
    },
    {
        "id": "F-01e",
        "name": "distance_from_prev_low, new_york bottom decile",
        "horizon": 12,
        "edge_px": 0.14210,
        "note": "the most favourable figure the programme ever produced",
    },
    {
        "id": "F-03a",
        "name": "session = new_york, absolute drift",
        "horizon": 12,
        "edge_px": CONFIGURED / 2.06,
        "note": "back-solved from M83's reported 2.06x shortfall",
    },
    {
        "id": "F-03b",
        "name": "session = new_york, excess drift over baseline",
        "horizon": 12,
        "edge_px": CONFIGURED / 2.91,
        "note": "back-solved from M83's reported 2.91x shortfall",
    },
]


def main() -> None:
    rows = []
    for f in FINDINGS:
        edge = f["edge_px"]
        row = {**f, "shortfall": {}}
        for label, cost in [("configured_0.25", CONFIGURED)] + [
            (f"measured_{k}_{v}", v) for k, v in MEASURED.items()
        ]:
            if edge <= 0:
                row["shortfall"][label] = {
                    "multiple": None,
                    "verdict": "WRONG SIGN — no friction level rescues it",
                }
            else:
                row["shortfall"][label] = {
                    "multiple": cost / edge,
                    "verdict": "viable" if cost / edge < 1 else "insufficient",
                }
        base = row["shortfall"]["configured_0.25"]["multiple"]
        med = row["shortfall"]["measured_median_0.6"]["multiple"]
        row["worsening_factor"] = (med / base) if base and med else None
        rows.append(row)

    out = {
        "configured_round_trip_px": CONFIGURED,
        "configured_provenance": (
            "A backtest constant. DOC-11 §5 requires all cost components to be "
            "explicit with no default; AC-11-3 records that no magnitude is "
            "asserted as a fact about any market. Both deferred to B-03."
        ),
        "measured_quoted_spread_px": MEASURED,
        "measured_provenance": (
            "Median of 8,605,401 XAU/USD ticks, M91-corrected. QUOTED SPREAD "
            "ONLY — a lower bound on friction, containing no slippage."
        ),
        "period_mismatch": (
            "Edges are 2021-01..2024-07; spread is 2026. Aurum has no bid/ask "
            "before 2026-04-27, so this is declared, not fixable."
        ),
        "findings": rows,
    }
    OUT.write_text(json.dumps(out, indent=1, default=float))

    print(
        f"{'id':>7} {'h':>3} {'edge px':>9} {'@0.25':>8} {'@0.60':>8} "
        f"{'@0.675':>8} {'worse by':>9}"
    )

    def fmt(shortfall: dict, key: str) -> str:
        m = shortfall[key]["multiple"]
        return f"{m:>8.1f}" if m else "   WRONG"

    for r in rows:
        s = r["shortfall"]
        w = r["worsening_factor"]
        print(
            f"{r['id']:>7} {r['horizon']:>3} {r['edge_px']:>9.5f} "
            f"{fmt(s, 'configured_0.25')} {fmt(s, 'measured_median_0.6')} "
            f"{fmt(s, 'measured_p95_0.675')} "
            f"{(f'{w:.2f}x' if w else '   —'):>9}"
        )
    print(f"\nwrote {OUT}")
    viable = [
        r["id"]
        for r in rows
        if r["shortfall"]["measured_median_0.6"]["multiple"]
        and r["shortfall"]["measured_median_0.6"]["multiple"] < 1
    ]
    print(f"findings viable at the MEASURED median cost: {viable or 'NONE'}")


if __name__ == "__main__":
    main()
