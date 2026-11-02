"""Read every figure episode 09 shows or speaks and write project/evidence.json.

How a market works, told through Aurum's M90 ("Dealer Quote Behaviour and the
Measured Cost of Trading"): 9,554,056 real gold quotes, the spread (the toll)
overall, by month and by session, and how many quotes each session carried.
The spread claims are episode 04's own extraction at the same pinned commit
(imported, not copied); the session quote counts and medians are read from the
same table rows here.

    python scripts/evidence.py          # -> project/evidence.json
    python scripts/evidence.py --check
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("ep04_evidence", ROOT.parent / "is-it-rigged" / "scripts" / "evidence.py")
assert _spec and _spec.loader
EP4 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EP4)
words, say_decimal = EP4.words, EP4._ep02.say_decimal


def build() -> dict[str, Any]:
    src = EP4.build()
    keep = ("ticks", "ticks_m", "ticks_short", "span", "med", "p95", "may_p90", "jun_p90", "jul_p90", "aug_p90", "asia_p90", "london_p90", "ny_p90")
    claims = {k: src["claims"][k] for k in keep}
    ev = EP4.GitEvidence(EP4.repo_root(ROOT), "AURUM-THE-ZENNIN-", EP4.EAGER)
    b = EP4.Book(ev, ev)
    b.ev = {"eager": ev}
    for cid, needle in (
        ("asia", "| asia | 3,357,557 |"),
        ("london", "| london | 2,026,854 |"),
        ("overlap", "| london_ny_overlap | 1,833,390 |"),
        ("ny", "| **new_york** | 2,116,672 |"),
    ):
        row, ref = b.line("eager", EP4.M90_B, needle)
        c = EP4.cells(row)
        n = int(c[1].replace(",", ""))
        m = round(n / 1e6, 1)
        b.add(f"{cid}_n", f"quotes in the {c[0]} session", n, [ref], display=f"{m:g} million",
              speak=f"{words(int(m)) if m == int(m) else say_decimal(m, 1)} million", unit="quotes")
        med = float(c[2])
        b.add(f"{cid}_med", f"median spread, {c[0]} session", med, [ref], display=EP4.ounce(med),
              speak=EP4.say_ounce(med), unit="US dollars an ounce")
    claims.update(b.claims)
    return {"pins": src["pins"], "claims": claims, "series": {}}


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
        print(f"  {k:12s} {v['display']!s:16s} {v['speak']!s:34s} {v['label']}")


if __name__ == "__main__":
    main()
