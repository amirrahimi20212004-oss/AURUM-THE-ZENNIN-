"""Read every figure episode 05 shows or speaks and write project/evidence.json.

Episode 05 is a method: seven checks, each one a lesson Aurum paid for. Its
figures are the earlier episodes' evidence, re-extracted here by calling
their own extractors (episode 02: Aurum P911/P912 and the research log;
episode 03: BARAR-ZENIN's scoreboard; episode 04: Aurum M90), so every claim
keeps its original source at its pinned commit. Claims are prefixed with the
episode they come from (e2_, e3_, e4_). The new figures are BARAR-ZENIN's
bug table, read at the same pinned commit as episode 03.

    python scripts/evidence.py          # -> project/evidence.json
    python scripts/evidence.py --check  # recompute and require identical output
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROD = ROOT.parent


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


EP2 = _load("ep02_evidence", PROD / "closest-edge" / "scripts" / "evidence.py")
EP3 = _load("ep03_evidence", PROD / "seatbelt" / "scripts" / "evidence.py")
EP4 = _load("ep04_evidence", PROD / "is-it-rigged" / "scripts" / "evidence.py")

USE = {  # episode -> the claims this episode shows or speaks
    "e2": ["log_families", "rand_draws", "rand_ge", "top1_pct", "top1_n", "usd_base", "usd_ex_top1",
           "usd_ho", "years_needed", "stake_usd", "rule_open_12h"],
    "e3": ["c_null_hi", "c_mom_hi", "c_bh_hi", "w1_s_none", "w1_s_vt", "w2_s_none", "w2_s_vt", "w1_years", "w2_years"],
    "e4": ["assumed", "med", "ratio"],
}


def build() -> dict[str, Any]:
    src = {"e2": EP2.build(), "e3": EP3.build(), "e4": EP4.build()}
    claims: dict[str, dict] = {}
    for ep, keys in USE.items():
        for k in keys:
            c = dict(src[ep]["claims"][k])
            c["inputs"] = [f"{ep}_{i}" for i in c.get("inputs", [])]
            claims[f"{ep}_{k}"] = c
    # beat 992 of 1,000: the coin-flip test, said the other way round
    draws, ge = claims["e2_rand_draws"]["value"], claims["e2_rand_ge"]["value"]
    claims["e2_rand_beat"] = {
        "label": "random-direction versions the real directions beat",
        "value": draws - ge, "display": f"{draws - ge:,}", "speak": EP2.words(draws - ge), "unit": "",
        "refs": [], "derivation": "rand_draws - rand_ge", "inputs": ["e2_rand_draws", "e2_rand_ge"], "note": "",
    }

    # ---- BARAR-ZENIN's bug table ----
    bz = EP3.GitEvidence(EP3.bz_repo(), "BARAR-ZENIN", EP3.COMMIT)
    lines = bz.read(EP3.FINDINGS).decode().splitlines()
    head = lines.index("| Bug | Symptom | Found by |")
    rows = []
    for i in range(head + 2, len(lines)):
        if not lines[i].startswith("|"):
            break
        rows.append(i)
    ref_tab = bz.ref(EP3.FINDINGS, f"L{head + 1}-L{rows[-1] + 1}").uri()
    claims["bugs"] = {
        "label": "bugs in BARAR-ZENIN's table of bugs found by real data", "value": len(rows),
        "display": str(len(rows)), "speak": EP2.words(len(rows)), "unit": "",
        "refs": [ref_tab], "derivation": "rows of the 'Bugs found by real data' table", "inputs": [], "note": "",
    }
    txt, ref = bz.text_line(EP3.FINDINGS, "| Margin equity = cash + net exposure | **+245% on a drift-free synthetic series** |")
    pct = int(re.search(r"\+(\d+)%", txt).group(1))  # type: ignore[union-attr]
    claims["bug_pct"] = {
        "label": "the return a margin-equity bug produced on a drift-free synthetic series", "value": pct,
        "display": f"+{pct}%", "speak": f"plus {EP2.words(pct)} percent", "unit": "%",
        "refs": [ref.uri()], "derivation": None, "inputs": [], "note": "",
    }
    txt, ref = bz.text_line(EP3.FINDINGS, "**Pattern:** none of these threw an exception.")
    claims["bugs_silent"] = {
        "label": "none of the bugs raised an error", "value": txt.strip(), "display": "NO ERROR MESSAGES",
        "speak": None, "unit": "", "refs": [ref.uri()], "derivation": None, "inputs": [], "note": "",
    }
    return {
        "pins": {
            "eager": {"branch": "claude/eager-tesla-90orqs", "commit": EP2.EAGER},
            "aree": {"branch": "claude/aurum-research-engine-yn3nnr", "commit": EP2.AREE},
            "barar_zenin": {"repo": "BARAR-ZENIN", "commit": EP3.COMMIT},
        },
        "claims": claims,
        "series": {},
    }


def main() -> None:
    out = ROOT / "project" / "evidence.json"
    data = json.dumps(build(), indent=1, ensure_ascii=False)
    if "--check" in sys.argv:
        if out.read_text() != data:
            raise SystemExit("evidence.json differs from a fresh extraction")
        print("evidence.json reproduces")
        return
    out.write_text(data)
    claims = json.loads(data)["claims"]
    print(f"{len(claims)} claims -> {out.relative_to(ROOT)}")
    for k, v in claims.items():
        print(f"  {k:18s} {v['display']!s:20s} {v['label']}")


if __name__ == "__main__":
    main()
