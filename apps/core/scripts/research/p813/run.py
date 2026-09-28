"""P813 driver — consolidate every phase into one atlas.

The phases are run by their own modules and their outputs are gathered
here into `docs/evidence/p813/atlas.json`, which is the artefact the
evidence document cites. Nothing is recomputed differently from how it
was computed when it was measured; this file only assembles.

The population is P812's panel, unchanged, with the gap normalisations
derived on top. The pre-registered split is P812's, unchanged: discovery
2008-2016, validation 2017-2021, holdout 2022-2026. Every filter's bin
edges are frozen on discovery before being applied anywhere else.
"""

from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import deploy
import destroy
import gap
import grid2d
import validate

OUT = Path(__file__).resolve().parents[5] / "docs" / "evidence" / "p813"
SCRATCH = Path(
    "/tmp/claude-0/-home-user-AURUM-THE-ZENNIN-/"
    "d7f259bd-ec65-5fec-8a7d-ef324817a537/scratchpad"
)

# P804's own cost rungs. The realistic one - a penny of spread plus a
# penny of stop slippage - is the rung every verdict in this milestone
# is taken at.
REALISTIC_CENTS = 0.021


def load():
    rows = pickle.loads((SCRATCH / "p812-rows.pickle").read_bytes())
    gap.derive(rows)
    return rows


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = load()
    splits = {s: [r for r in rows if r["_split"] == s]
              for s in ("discovery", "validation", "holdout")}
    disc = splits["discovery"]
    oos = splits["validation"] + splits["holdout"]

    report: dict = {
        "population": {
            "trades": len(rows),
            "instruments": len({r["_symbol"] for r in rows}),
            "window": [rows[0]["_day"], rows[-1]["_day"]],
            "splits": {k: len(v) for k, v in splits.items()},
        },
        "cost_models": {
            "realistic_cents_per_share_round_trip": REALISTIC_CENTS,
            "note": (
                "Basis points and cents per share are not interchangeable. "
                "A penny of spread is 0.25 bps on a 400-dollar share and "
                "4.7 bps on a 20-dollar share, so a basis-point ranking "
                "flatters the cheapest instruments by a factor of twenty. "
                "Both are reported; the per-share figure is what an equity "
                "account faces and it is the one the verdicts use."
            ),
        },
    }

    # phase 1: the eight normalisations
    report["phase1_gap_ladders"] = {
        f: gap.quantile_ladder(disc, f, k=10, cost_bps=3.0)
        for f in gap.NORMALISERS
    }

    # phase 2: gap against stop width, gross and net
    report["phase2_gap_x_stop"] = {
        f"{c:g}bps": grid2d.grid(disc, "gap_abs_pct", "stop_pct", k=5, cost_bps=c)
        for c in (0.0, 3.0)
    }

    # the frozen filters every later phase uses
    def region(r_bins, c_bins):
        return validate.frozen_region(
            disc, "gap_abs_pct", "stop_pct", k=5,
            row_bins=r_bins, col_bins=c_bins)["keep"]

    gap_top2 = region((3, 4), None)

    def leveraged_gap(r):
        return r["_class"] == "leveraged" and gap_top2(r)

    filters = {
        "none (all trades)": lambda r: True,
        "gap top2": gap_top2,
        "stop top2": region((0, 1, 2, 3, 4), (3, 4)),
        "gap top2 x stop top2": region((3, 4), (3, 4)),
        "leveraged only": lambda r: r["_class"] == "leveraged",
        "leveraged x gap top2": leveraged_gap,
    }

    # phase 8: friction, in both units, on data the edges did not see
    report["phase8_friction"] = {
        name: deploy.rank_filters(pop, filters, cost_bps=3.0)
        for name, pop in (("discovery", disc), ("out_of_sample", oos),
                          ("validation", splits["validation"]),
                          ("holdout", splits["holdout"]))
    }

    # phase 11: the destruction battery, at the realistic per-share cost
    report["phase11_destruction"] = {
        name: destroy.battery(rows, keep)
        for name, keep in filters.items() if name != "none (all trades)"
    }

    (OUT / "atlas.json").write_text(json.dumps(report, indent=1, default=str))
    print(f"written {OUT / 'atlas.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
