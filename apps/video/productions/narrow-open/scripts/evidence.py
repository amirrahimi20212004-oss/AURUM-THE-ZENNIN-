"""Read every figure episode 10 shows or speaks and write project/evidence.json.

The fact (Aurum P805, "Tail Trade Intelligence"): the published 5-minute
opening-range breakout's target hits are not random and not a market regime.
Of 53 conditions measured, the one that matters before the trade is the
opening range's width: narrowest-quintile days reach the 10x target 7.15
times as often as the widest. It is geometry (a fixed multiple of a variable
distance), and it is not profit: the narrow days pay the most in costs per
unit of risk. The rule itself is P804's reconstruction of Zarattini & Aziz.

Every figure is read through `aurum_video.sources.GitEvidence` at the pinned
research commit, from a JSON pointer or a line matched by its content.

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
Book, words, say_decimal, EAGER = EP2.Book, EP2.words, EP2.say_decimal, EP2.EAGER

P804 = "docs/evidence/p804/00-orb-validation.md"
P805 = "docs/evidence/p805/00-tail-trade-intelligence.md"
P805J = "docs/evidence/p805/tail-intelligence.json"


def cells(row: str) -> list[str]:
    return [c.strip().strip("*").strip() for c in row.strip().strip("|").split("|")]


def build() -> dict[str, Any]:
    ev = GitEvidence(repo_root(ROOT), "AURUM-THE-ZENNIN-", EAGER)
    b = Book(ev, ev)
    b.ev = {"eager": ev}

    # ---- the rule (P804) ----
    txt, ref = b.line("eager", P804, "Opening range is the 09:30-09:35 Eastern candle")
    h0, m0, h1, m1 = (int(x) for x in re.search(r"(\d\d):(\d\d)-(\d\d):(\d\d)", txt).groups())  # type: ignore[union-attr]
    b.add("open_start", "the opening range starts (New York time)", f"{h0}:{m0:02d}", [ref], display=f"{h0}:{m0:02d}")
    b.add("open_end", "the opening range ends", f"{h1}:{m1:02d}", [ref], display=f"{h1}:{m1:02d}")
    mins = (h1 * 60 + m1) - (h0 * 60 + m0)
    b.add("open_min", "length of the opening range, minutes", mins, [], display=str(mins), speak=words(mins),
          derivation="open_end - open_start", inputs=("open_start", "open_end"))
    txt, ref = b.line("eager", P804, "range's low or high; target ten times the entry-to-stop distance;")
    assert "target ten times" in txt
    b.add("target_x", "the target, in multiples of the entry-to-stop distance", 10, [ref], display="10×", speak="ten times")
    txt, ref = b.line("eager", P805, "Measured on the same 2,391,926 five-minute candles as P804, 2008–2026.")
    n = int(re.search(r"([\d,]+) five-minute", txt).group(1).replace(",", ""))  # type: ignore[union-attr]
    y0, y1 = re.search(r"(\d{4})–(\d{4})", txt).groups()  # type: ignore[union-attr]
    b.add("candles", "five-minute candles measured", n, [ref], display=f"{n:,}")
    b.add("years", "period", f"{y0}–{y1}", [ref], display=f"{y0}–{y1}")

    # ---- the trades and the target hits (P805 JSON) ----
    v, ref = b.j("eager", P805J, "/tail_definition/trades_analysed")
    b.add("trades", "trades analysed", v, [ref], display=f"{v:,}", speak=words(v))
    v, ref = b.j("eager", P805J, "/tail_definition/trades_exiting_at_the_target")
    b.add("hits", "trades that reached the 10x target", v, [ref], display=str(v), speak=words(v))
    v, ref = b.j("eager", P805J, "/family_wise_test/features")
    b.add("features", "conditions measured around every trade", v, [ref], display=str(v), speak=words(v))

    # ---- what was rejected (P805 section 3; text claims) ----
    for cid, needle, show in (
        ("rej_trend", "| trend duration | +0.063 |", "TREND"),
        ("rej_vol", "| realised volatility percentile | −0.017 |", "VOLATILITY"),
        ("rej_gap", "| absolute overnight gap | +0.053 |", "GAPS"),
        ("rej_day", "| day of week | 0.743 | 1.000 | rejected |", "DAY OF THE WEEK"),
    ):
        txt, ref = b.line("eager", P805, needle)
        assert txt.rstrip().endswith("rejected |"), txt
        b.add(cid, f"rejected condition: {cells(txt)[0]}", show, [ref], display=show)

    # ---- the concentration, narrowest to widest opening range ----
    for q in range(1, 6):
        (rate, ref) = b.j("eager", P805J, f"/tail_rate_by_opening_range_quintile/Q{q}/tail_rate")
        (rng, _) = b.j("eager", P805J, f"/tail_rate_by_opening_range_quintile/Q{q}/opening_range_percentile_range")
        row, ref2 = b.line("eager", P805, f"| Q{q} | {rng[0]:.3f}–{rng[1]:.3f} |")
        shown = cells(row)[4]
        assert abs(float(shown.rstrip("%")) - rate * 100) < 0.006, (shown, rate)
        speak = {1: "almost five in every hundred", 5: "less than one in a hundred"}.get(q)
        b.add(f"q{q}_rate", f"share of trades reaching the target, opening-range quintile Q{q} (Q1 narrowest)",
              rate, [ref, ref2], display=shown, speak=speak)
        (cost, ref3) = b.j("eager", P805J, f"/tail_rate_by_opening_range_quintile/Q{q}/median_cost_r")
        b.add(f"q{q}_cost", f"median trading cost as a share of the risk (R), quintile Q{q}", cost, [ref3],
              display=f"{cost:.3f}R")
    (ratio, ref) = b.j("eager", P805J, "/tail_rate_by_opening_range_quintile/concentration_ratio_Q1_over_Q5")
    txt, ref2 = b.line("eager", P805, "**Monotone across all five. Q1 over Q5 = 7.15×.")
    assert f"{ratio}×" in txt
    b.add("ratio", "target-hit rate, narrowest quintile over widest", ratio, [ref, ref2], display=f"{ratio}×",
          speak="more than seven times")
    return {"pins": {"eager": {"branch": "claude/eager-tesla-90orqs", "commit": EAGER}}, "claims": b.claims, "series": {}}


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
        print(f"  {k:11s} {v['display']!s:16s} {v['speak']!s:30s} {v['label']}")


if __name__ == "__main__":
    main()
