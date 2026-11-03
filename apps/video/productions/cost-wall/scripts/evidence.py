"""Read every figure episode 12 shows or speaks and write project/evidence.json.

Why Aurum cannot find an edge, and what building one would take, from the
opening-range breakout programme (P804's reconstruction of the published
rule):

* P810, "Edge Stability": the signal holds still for nineteen years and is
  positive on 14 of 15 markets, and it is smaller than the cost of trading it.
* P812, "Edge Concentration Atlas": the friction it survives is 0.89 basis
  points on all trades and 1.87 on mornings after a large overnight gap (the one
  state that survives every test, walk-forward included); a realistic retail
  round trip is about 3; the strongest statistical result of 80 features
  (week of month) is a false discovery.

Basis points are shown as cents per $100 (1 bp of $100 is 1 cent); the
conversions are recorded derivations. Every figure is read through
`aurum_video.sources.GitEvidence` at the pinned research commit.

    python scripts/evidence.py          # -> project/evidence.json
    python scripts/evidence.py --check
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT.parents[1]
sys.path.insert(0, str(APP / "src"))

from aurum_video.sources import GitEvidence, repo_root  # noqa: E402

_spec = importlib.util.spec_from_file_location("ep02_evidence", ROOT.parent / "closest-edge" / "scripts" / "evidence.py")
assert _spec and _spec.loader
EP2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EP2)
Book, words, EAGER = EP2.Book, EP2.words, EP2.EAGER

P810 = "docs/evidence/p810/00-durability.md"
P810J = "docs/evidence/p810/durability.json"
P812 = "docs/evidence/p812/00-atlas.md"


def cells(row: str) -> list[str]:
    return [c.strip().strip("*").strip("`").strip() for c in row.strip().strip("|").split("|")]


def build() -> dict[str, Any]:
    ev = GitEvidence(repo_root(ROOT), "AURUM-THE-ZENNIN-", EAGER)
    b = Book(ev, ev)
    b.ev = {"eager": ev}

    # ---- P810: steady, and replicated ----
    annual, ref_a = b.j("eager", P810J, "/time_stability/gross/annual")
    txt, ref = b.line("eager", P810, "for nineteen years is smaller than the cost of trading it.")
    assert words(len(annual)) == "nineteen", len(annual)
    b.add("years", "years of QQQ data in the stability test", len(annual), [ref, ref_a], display=str(len(annual)),
          speak=words(len(annual)))
    y0, y1 = annual[0]["year"], annual[-1]["year"]
    b.add("year_span", "the years", f"{y0}–{y1}", [ref_a], display=f"{y0}–{y1}")
    pos, ref_p = b.j("eager", P810J, "/instruments/positive")
    cnt, ref_c = b.j("eager", P810J, "/instruments/count")
    b.add("mkts_pos", "markets where the rule's average trade is positive (gross)", pos, [ref_p], display=str(pos), speak=words(pos))
    b.add("mkts", "markets tested", cnt, [ref_c], display=str(cnt), speak=words(cnt))
    per, ref_s = b.j("eager", P810J, "/instruments/per_symbol")

    # ---- P812: the friction it survives, and what trading costs ----
    def bp_row(needle: str) -> tuple[float, str]:
        row, ref = b.line("eager", P812, needle)
        return float(re.search(r"\*\*([\d.]+) bps\*\*", row).group(1)), ref  # type: ignore[union-attr]

    tol_all, ref_all = bp_row("| *all trades, no condition* | +0.0609 |")
    tol_gap, ref_gap = bp_row("| `gap_abs_pct_high_half` | +0.1119 |")
    txt, ref_cost = b.line("eager", P812, "trip at about **3 bps**. The improvement is real, replicable, and")
    cost = float(re.search(r"about \*\*([\d.]+) bps", txt).group(1))  # type: ignore[union-attr]
    for cid, label, v, ref, speak in (
        ("tol_all", "friction the rule survives, all trades (break-even round trip, bp)", tol_all, ref_all, "under one cent"),
        ("tol_gap", "friction it survives on mornings after a large overnight gap (bp)", tol_gap, ref_gap, "almost two cents"),
        ("cost", "a realistic retail round trip (bp), as measured by P810", cost, ref_cost, "about three cents"),
    ):
        b.add(f"{cid}_bp", label, v, [ref], display=f"{v:g} bps")
        b.add(f"{cid}_c", f"the same, in cents per $100 (1 bp of $100 is 1 cent)", v, [], display=f"{v:.1f}¢" if v % 1 else f"{v:.0f}¢",
              speak=speak, derivation=f"{cid}_bp, as cents per $100", inputs=(f"{cid}_bp",))
    missing = round(cost - tol_gap, 2)
    b.add("missing_c", "the gap between what it survives (gap mornings) and what trading costs, cents per $100", missing, [],
          display=f"{missing:.1f}¢", speak="about one cent", derivation="cost_bp - tol_gap_bp", inputs=("cost_bp", "tol_gap_bp"))
    b.add("usd_100", "the $100 that cents are quoted against", 100, [], display="$100", speak="a hundred dollars",
          derivation="unit: 1 bp of $100 is 1 cent", inputs=("cost_c",))
    row, ref = b.line("eager", P812, "| `gap_abs_pct_high_half` | 52% |")
    c = cells(row)
    yp, yn = c[6].split("/")
    wf = c[10].split(",")[0]
    wp, wn = wf.split("/")
    b.add("gap_years", "years the gap condition is positive", f"{yp} of {yn}", [ref], display=f"{yp} of {yn}",
          speak=f"{words(int(yp))} of {words(int(yn))}")
    b.add("wf_years", "walk-forward years positive (re-derived each year from the past)", f"{wp} of {wn}", [ref],
          display=f"{wp} of {wn}", speak=f"{words(int(wp))} of {words(int(wn))}")
    b.add("wf_n", "walk-forward years", int(wn), [ref], display=wn)
    txt, ref = b.line("eager", P812, "discovery.** Exactly one feature of eighty clears the family-wise")
    b.add("features", "features tested in P812", 80, [ref], display="80", speak="eighty")
    txt, ref = b.line("eager", P812, "trade.** Across 58,459 trades the time exit contributes **+0.550 R per")
    b.add("trades", "trades in P812", 58459, [ref], display="58,459")

    b.series["annual"] = {"ref": ref_a, "rows": [{"year": r["year"], "mean": r["mean"], "ci95": r["ci95"]} for r in annual]}
    b.series["markets"] = {"ref": ref_s, "rows": [{"symbol": k, "mean": v["gross"]["mean"]} for k, v in per.items()]}
    return {"pins": {"eager": {"branch": "claude/eager-tesla-90orqs", "commit": EAGER}}, "claims": b.claims, "series": b.series}


def main() -> None:
    out = ROOT / "project" / "evidence.json"
    data = json.dumps(build(), indent=1, ensure_ascii=False)
    if "--check" in sys.argv:
        if out.read_text() != data:
            raise SystemExit("evidence.json differs from a fresh extraction")
        print("evidence.json reproduces")
        return
    out.write_text(data)
    for k, v in json.loads(data)["claims"].items():
        print(f"  {k:12s} {v['display']!s:12s} {v['speak']!s:24s} {v['label'][:70]}")


if __name__ == "__main__":
    main()
