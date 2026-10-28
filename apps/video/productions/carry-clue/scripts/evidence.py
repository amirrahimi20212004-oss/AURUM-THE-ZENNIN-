"""Read every figure episode 08 shows or speaks and write project/evidence.json.

The fact: carry, BARAR-ZENIN's best signal, failed, and the research names
two causes (findings.md, "Why carry failed, specifically"): all six pairs
were quoted against USD, and six instruments is too few. The scoreboard
figures are episode 03's own extraction at its pinned commit (imported, not
copied); the causes and the open experiment are read from the same page.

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
_spec = importlib.util.spec_from_file_location("ep03_evidence", ROOT.parent / "seatbelt" / "scripts" / "evidence.py")
assert _spec and _spec.loader
EP3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(EP3)
words = EP3.words


def build() -> dict[str, Any]:
    src = EP3.build()
    claims = {k: src["claims"][k] for k in ("fx_years", "f_null_hi", "f_carry_hi", "f_bh_hi")}
    y0, y1 = claims["fx_years"]["display"].split("–")
    claims["fx_years"]["speak"] = f"{EP3._ep02.say_year(int(y0))} to {EP3._ep02.say_year(int(y1))}"
    bz = EP3.GitEvidence(EP3.bz_repo(), "BARAR-ZENIN", EP3.COMMIT)
    b = EP3.Book(bz, bz)
    b.ev = {"bz": bz}

    def line(needle: str) -> tuple[str, str]:
        return b.line("bz", EP3.FINDINGS, needle)

    txt, ref = line("| carry | −0.383 | −0.388 | **+0.046** |")
    v = EP3.num(EP3.cells(txt)[3])
    b.add("carry_edge", "carry's edge over the random-walk null, FX, 20 bp", v, [ref],
          display=f"+{v:.3f}", speak=EP3.say_decimal(v, 3), unit="Sharpe")
    txt, ref = line("1. **All six pairs quoted against USD**, and USD was the high yielder for most")
    assert "six" in txt
    b.add("n_pairs", "FX pairs in the carry test, all quoted against USD", 6, [ref], display="6", speak="six")
    txt, ref = line("2. **Six instruments is too few.** Real carry books run 20+ precisely because")
    n = int(re.search(r"run (\d+)\+", txt).group(1))  # type: ignore[union-attr]
    b.add("real_books", "instruments a real carry book runs", n, [ref], display=f"{n}+", speak=f"{words(n)} or more")
    txt, ref = line("Magnitude problem underneath both: differentials of 0–2.5% annualised against")
    lo, hi = re.search(r"of (\d+)–([\d.]+)%", txt).groups()  # type: ignore[union-attr]
    b.add("diff_range", "interest-rate differentials, annualised", f"{lo}–{hi}%", [ref],
          display=f"{lo}–{hi}%", speak=f"{words(int(lo))} to {EP3.say_decimal(float(hi), 1)} percent")
    txt, ref = line("FX volatility of 8–10%. The view is roughly fifty times smaller than the noise,")
    lo, hi = re.search(r"of (\d+)–(\d+)%", txt).groups()  # type: ignore[union-attr]
    b.add("vol_range", "FX volatility, annualised", f"{lo}–{hi}%", [ref],
          display=f"{lo}–{hi}%", speak=f"{words(int(lo))} to {words(int(hi))} percent")
    txt, ref = line("**Open experiment:** `examples/lse_carry_test.py` on 24+ pairs including")
    n = int(re.search(r"on (\d+)\+ pairs", txt).group(1))  # type: ignore[union-attr]
    b.add("next_pairs", "pairs in the open (not yet run) carry experiment, crosses included", n, [ref],
          display=str(n), speak=words(n))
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
        print(f"  {k:14s} {v['display']!s:12s} {v['speak']!s:36s} {v['label']}")


if __name__ == "__main__":
    main()
