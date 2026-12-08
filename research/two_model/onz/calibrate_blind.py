"""ONZ outcome-blind calibration of the displacement threshold K_D.

RULE (written before any count was seen):
  grid K_D in {1.0, 1.25, 1.5, 2.0}; choose the LARGEST K_D that yields at least 600 meaningful rebounds (event B,
  R = 1.0 U) over 2017-04 .. 2021-12; if none does, use K_D = 1.0. Every other parameter is fixed a priori.
  Rationale: the strictest "significant displacement" that still leaves enough events to study first breaks, failed
  breaks and second breaks (planning assumption from the earlier study: roughly half of rebounds end in a break).

BLIND: this script reports ONLY counts and pre-event descriptors of zones, first touches (A) and meaningful rebounds
(B). It reports nothing that happens after B: no return, break, failure, continuation or trade statistic.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import onz
from onz_data import NS, build

HERE = Path(__file__).resolve().parent
GRID, TARGET = (1.0, 1.25, 1.5, 2.0), 600


def main():
    g = build()
    cx = onz.Ctx(g)
    rows = []
    for k in GRID:
        raw = onz.detect_zones(g, k)
        sc = onz.scan(cx, k_d=k)
        A = [(z, e) for z, e in sc if e["A"] >= 0]
        B = [(z, e) for z, e in sc if e["B"] >= 0]
        rows.append(dict(
            K_D=k, zones_detected=len(raw), zones_after_overlap_rule=len(sc),
            demand=sum(z.kind == "demand" for z, _ in sc), supply=sum(z.kind == "supply" for z, _ in sc),
            created_in_regular_hours=int(sum(cx.rth[z.n_create] for z, _ in sc)),
            median_width_u=float(np.median([z.width_u for z, _ in sc])), median_base_bars=float(np.median([z.base_n for z, _ in sc])),
            touched_A=len(A), A_in_regular_hours=int(sum(cx.rth[e["A"]] for _, e in A)),
            A_on_a_later_session=int(sum(e["A"] // NS > z.n_create // NS for z, e in A)),
            median_age_at_A_min=float(np.median([e["A"] - z.n_create for z, e in A])),
            meaningful_rebounds_B=len(B), B_demand=sum(z.kind == "demand" for z, _ in B),
            B_with_A_on_a_later_session=int(sum(e["A"] // NS > z.n_create // NS for z, e in B)),
            B_with_A_overnight=int(sum(not cx.rth[e["A"]] for _, e in B))))
    ok = [r["K_D"] for r in rows if r["meaningful_rebounds_B"] >= TARGET]
    chosen = max(ok) if ok else 1.0
    out = dict(rule=f"largest K_D in {GRID} with >= {TARGET} meaningful rebounds; else 1.0", chosen_K_D=chosen, table=rows)
    json.dump(out, open(HERE / "calibration_blind.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
