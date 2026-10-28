"""Read every figure episode 07 shows or speaks and write project/evidence.json.

The fact: P911's worst trade (US500, 2015-08-24, -3.49R) never happened. Six
minutes were missing from the vendor file, the loader copied the last price
forward, the simulator filled at that copied price, and the first real bar
opened 34.75 points away (Aurum P912, 06-tail-risk-investigation.md). The
trade figures are re-extracted by episode 02's own extractor at its pinned
commit; the gap and the 545 affected trades are read from the same document.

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
_spec = importlib.util.spec_from_file_location("ep02_evidence", ROOT.parent / "closest-edge" / "scripts" / "evidence.py")
assert _spec and _spec.loader
EP2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EP2)
DOC = EP2.TAIL_DOC
MONTHS = ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
SPOKEN = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def build() -> dict[str, Any]:
    src = EP2.build()
    claims = {k: src["claims"][k] for k in ("defect_r", "defect_minutes", "defect_date", "defect_inst", "defect_risk")}
    bars = src["series"]["defect_bars"]
    y, m, d = (int(x) for x in claims["defect_date"]["value"].split("-"))
    claims["date_text"] = {
        "label": "the date, written out", "value": claims["defect_date"]["value"],
        "display": f"{MONTHS[m]} {d}, {y}", "speak": f"{SPOKEN[m]} {EP2.words(d)}, {EP2.say_year(y)}", "unit": "",
        "refs": [], "derivation": "defect_date, formatted", "inputs": ["defect_date"], "note": "",
    }
    filled = bars["filled"]["prices"][0]
    nxt = bars["bar11"]["prices"][0]
    gap = nxt - filled
    for cid, label, v in (("filled_px", "the copied (forward-filled) price, 09:35-09:40", filled),
                          ("next_open", "the first real price after the hole, 09:41 open", nxt),
                          ("open_px", "the 09:30 open", bars["bar0"]["prices"][0])):
        key = {"filled_px": "filled", "next_open": "bar11", "open_px": "bar0"}[cid]
        claims[cid] = {"label": label, "value": v, "display": f"{v:,.2f}", "speak": None, "unit": "index points",
                       "refs": [bars[key]["ref"]], "derivation": None, "inputs": [], "note": bars[key]["row"]}
    claims["gap_pts"] = {"label": "jump from the copied price to the first real price, points", "value": round(gap, 2),
                         "display": f"{gap:.2f}", "speak": EP2.say_decimal(gap, 2), "unit": "index points", "refs": [],
                         "derivation": "next_open - filled_px", "inputs": ["next_open", "filled_px"], "note": ""}
    claims["gap_round"] = {"label": "the same, rounded", "value": round(gap), "display": str(round(gap)),
                           "speak": EP2.words(round(gap)), "unit": "index points", "refs": [],
                           "derivation": "round(gap_pts)", "inputs": ["gap_pts"], "note": ""}
    loss = claims["defect_r"]["value"] * 1000
    claims["loss_usd"] = {"label": "the loss on a trade risking $1,000", "value": loss,
                          "display": f"−${abs(round(loss)):,}", "speak": f"{EP2.words(abs(round(loss)))} dollars",
                          "unit": "dollars", "refs": [], "derivation": "defect_r × 1000",
                          "inputs": ["defect_r"], "note": ""}
    claims["stake_usd"] = dict(src["claims"]["stake_usd"])
    ev = EP2.GitEvidence(EP2.repo_root(ROOT), "AURUM-THE-ZENNIN-", EP2.EAGER)
    txt, ref = ev.text_line(DOC, "| path: filled minutes while open | 545 (**+99.9 R**) |")
    n = int(re.search(r"\| (\d+) \(", txt).group(1))  # type: ignore[union-attr]
    claims["path_trades"] = {"label": "other trades held across forward-filled minutes (2015-2022)", "value": n,
                             "display": str(n), "speak": EP2.words(n), "unit": "trades", "refs": [ref.uri()],
                             "derivation": None, "inputs": [], "note": ""}
    return {"pins": {"eager": {"branch": "claude/eager-tesla-90orqs", "commit": EP2.EAGER}}, "claims": claims, "series": {"defect_bars": bars}}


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
        print(f"  {k:16s} {v['display']!s:16s} {v['label']}")


if __name__ == "__main__":
    main()
