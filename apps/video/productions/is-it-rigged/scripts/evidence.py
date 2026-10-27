"""Read every figure episode 04 shows or speaks and write project/evidence.json.

The question is the viewer's: are markets a scam set up by market makers?
The answers are Aurum's own measurements, at the pinned eager-tesla commit:

* M90, "Dealer Quote Behaviour and the Measured Cost of Trading": 9,554,056
  real gold (XAU/USD) quotes; the spread by month and by session.
* P833, "Stop Exit Reality Audit": 347 real stop exits measured second by
  second; the bad print it found and excluded.

Every figure is read through `aurum_video.sources.GitEvidence` (git blobs at
a 40-character commit) from a JSON pointer or a table row matched by its
content. Plain-language forms (cents an ounce, dollars on a $1,000 trade,
"5 in 8") are recorded derivations, never typed.

    python scripts/evidence.py          # -> project/evidence.json
    python scripts/evidence.py --check  # recompute and require identical output
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT.parents[1]
sys.path.insert(0, str(APP / "src"))

from aurum_video.sources import GitEvidence, repo_root  # noqa: E402

# episode 02's claim book and number words, imported rather than copied
_spec = importlib.util.spec_from_file_location(
    "ep02_evidence", ROOT.parent / "closest-edge" / "scripts" / "evidence.py"
)
assert _spec and _spec.loader
_ep02 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ep02)
Book, words, say_usd = _ep02.Book, _ep02.words, _ep02.say_usd
EAGER = _ep02.EAGER

M90 = "docs/evidence/m90/README.md"
M90_A = "docs/evidence/m90/section-a-quote-corpus-audit.md"
M90_B = "docs/evidence/m90/section-b-spread-distributions.md"
P833 = "docs/evidence/p833/p833_atlas.json"
P833_CODE = "apps/core/scripts/research/p833/stopfill.py"


def cells(row: str) -> list[str]:
    return [c.strip().strip("*").strip() for c in row.strip().strip("|").split("|")]


def ounce(v: float) -> str:
    """A gold spread in dollars an ounce: 60¢, $2.87."""
    return f"{round(v * 100)}¢" if v < 1 else f"${v:.2f}"


def say_ounce(v: float) -> str:
    return f"{words(round(v * 100))} cents" if v < 1 else say_usd(v)


def build() -> dict[str, Any]:
    ev = GitEvidence(repo_root(ROOT), "AURUM-THE-ZENNIN-", EAGER)
    b = Book(ev, ev)
    b.ev = {"eager": ev}

    # ---- M90: the quote corpus ----
    row, ref = b.line("eager", M90_A, "| usable ticks | **9,554,056** |")
    ticks = int(cells(row)[1].replace(",", ""))
    b.add("ticks", "usable XAU/USD quotes (ticks)", ticks, [ref], display=f"{ticks:,}")
    b.add(
        "ticks_m",
        "the same, in millions",
        ticks / 1e6,
        [],
        display=f"{ticks / 1e6:.2f} million",
        speak="over nine and a half million" if 9.5e6 < ticks < 9.6e6 else words(ticks),
        derivation="ticks / 1e6, two places",
        inputs=("ticks",),
    )
    b.add("ticks_short", "the same, for the title", ticks, [],
          display=f"{int(ticks / 1e5) / 10:g} million", derivation="ticks / 1e6, truncated to one place",
          inputs=("ticks",))
    row, ref = b.line("eager", M90_A, "| span | 2026-05-19")
    y0, y1 = re.findall(r"(\d{4})-(\d{2})-\d{2}", row)[:2]
    b.add("span", "quote window", f"{y0[0]}-{y0[1]} to {y1[0]}-{y1[1]}", [ref], display=f"MAY–AUG {y0[0]}")

    def spread(cid: str, label: str, v: float, refs: list[str], speak: str | None = None) -> None:
        b.add(cid, label, v, refs, display=ounce(v), speak=speak or say_ounce(v), unit="US dollars an ounce")

    row, ref = b.line("eager", M90_B, "| **median** | **0.6000** |")
    spread("med", "median spread, whole sample", float(cells(row)[1]), [ref])
    row, ref = b.line("eager", M90_B, "| **p95** | **2.7500** |")
    spread("p95", "95th-percentile spread, whole sample", float(cells(row)[1]), [ref])
    for cid, needle in (
        ("may", "| 2026-05 | 1,848,707 |"),
        ("jun", "| **2026-06** | 2,705,361 |"),
        ("jul", "| 2026-07 | 4,165,293 |"),
        ("aug", "| 2026-08 | 834,695 |"),
    ):
        c, ref = b.line("eager", M90_B, needle)
        c = cells(c)
        spread(f"{cid}_med", f"median spread, {c[0]}", float(c[2]), [ref])
        spread(f"{cid}_p90", f"90th-percentile spread, {c[0]} (the widest 1 quote in 10 starts here)",
               float(c[3]), [ref], speak="nearly three dollars" if cid == "jun" else None)
    for cid, needle in (
        ("asia", "| asia | 3,357,557 |"),
        ("london", "| london | 2,026,854 |"),
        ("ny", "| **new_york** | 2,116,672 |"),
    ):
        c, ref = b.line("eager", M90_B, needle)
        c = cells(c)
        spread(f"{cid}_p90", f"90th-percentile spread, {c[0]} session", float(c[3]), [ref])
    txt, ref = b.line("eager", M90, "configured constant of 0.25 is **2.4× too low in the normal regime")
    assumed = float(re.search(r"constant of ([\d.]+)", txt).group(1))  # type: ignore[union-attr]
    spread("assumed", "the spread Aurum's cost model had assumed", assumed, [ref])
    ratio = b.claims["med"]["value"] / assumed
    b.add("ratio", "measured median over the assumed spread", ratio, [], display=f"{ratio:.1f}×",
          speak=f"{_ep02.say_decimal(ratio, 1)} times", derivation="med / assumed", inputs=("med", "assumed"))
    txt, ref = b.line("eager", M90, "M82 to M86 found that nothing came close to paying friction")
    b.add("friction_verdict", "M82-M86: nothing came close to paying trading costs", txt.strip(), [ref],
          display="NOTHING PAID ITS COSTS")

    # ---- P833: stop exits, second by second ----
    n, ref_n = b.j("eager", P833, "/01_the_hole/afternoon_stop_exits")
    b.add("exits", "real afternoon stop exits measured on the one-second tape", n, [ref_n],
          display=str(n), speak=words(n))
    share, ref = b.j("eager", P833, "/02_three_prices/distribution/traded_through/share")
    frac = Fraction(share).limit_denominator(8)
    b.add("at_price", "share of stop exits where price traded through the stop (filled at the level)",
          share, [ref], display=f"{frac.numerator} in {frac.denominator}",
          speak=f"{words(frac.numerator)} times in {words(frac.denominator)}",
          derivation=f"{share} = {frac.numerator}/{frac.denominator} exactly", inputs=("exits",))
    b.add("at_price_n", "those exits, counted", round(share * n), [], display=f"{round(share * n)}",
          derivation="at_price × exits", inputs=("at_price", "exits"))
    med, ref = b.j("eager", P833, "/02_three_prices/distribution/gap_bp/median")
    b.add("gap_median", "median gap beyond the stop, bp", abs(med), [ref], display="ZERO", speak="zero",
          note="committed as -0.0 (a signed zero)")
    cr, ref = b.j("eager", P833, "/02_three_prices/raw_tables/total_r/mean")
    _, ref_r = b.line("eager", P833_CODE, "def cost_r(adverse: float, risk: float) -> float:")
    b.add("cost_r", "mean total stop-exit cost (gap + half spread), in R", cr, [ref, ref_r],
          display=f"{cr:.4f}R")
    b.add("stake_usd", "illustrative risk per trade: 1R as $1,000", 1000, [ref_r], display="$1,000",
          speak="a thousand dollars", note="a presentation unit; P833 measures cost as a fraction of the trade's risk")
    usd = cr * 1000
    b.add("cost_usd", "mean stop-exit cost on a trade risking $1,000", usd, [], display=f"${round(usd)}",
          speak=f"about {say_usd(round(usd))}", derivation="cost_r × stake_usd, to the dollar",
          inputs=("cost_r", "stake_usd"))

    # ---- P833: the bad print ----
    bp = "/03_two_defects/bad_print"
    vals = {}
    for k in ("instrument", "day", "one_second_open", "previous_close", "below_session_low_bp"):
        vals[k], ref = b.j("eager", P833, f"{bp}/{k}")
    rng, ref_rng = b.j("eager", P833, f"{bp}/five_minute_session_range")
    b.add("bad_open", "the bad print's one-second open", vals["one_second_open"], [ref],
          display=f"${vals['one_second_open']:,.0f}")
    b.add("bad_prev", "the previous close", vals["previous_close"], [ref], display=f"${vals['previous_close']:,.0f}")
    b.add("bad_low", "that day's lowest five-minute price", rng[0], [ref_rng], display=f"${rng[0]:,.0f}")
    b.add("bad_high", "that day's highest five-minute price", rng[1], [ref_rng], display=f"${rng[1]:,.0f}")
    drop = (vals["previous_close"] - vals["one_second_open"]) / vals["previous_close"] * 100
    b.add("bad_drop", "the fall the bad print implies, %", drop, [], display=f"{drop:.1f}%",
          speak=f"{_ep02.say_decimal(drop, 1)} percent", derivation="(previous_close − one_second_open) / previous_close",
          inputs=("bad_open", "bad_prev"))
    b.add("bad_day", "date of the bad print", vals["day"], [ref], display=vals["day"])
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
    claims = json.loads(data)["claims"]
    print(f"{len(claims)} claims -> {out.relative_to(ROOT)}")
    for k, v in claims.items():
        print(f"  {k:16s} {v['display']!s:22s} {v['label']}")


if __name__ == "__main__":
    main()
