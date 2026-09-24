"""P803 phases 1-4: who is actually available to be in the portfolio, what
they cover, and whether they are the same edge wearing different names.

**The portfolio question has a structural answer that precedes the
arithmetic.** You cannot diversify into a strategy you cannot trade. P802
screened thirteen documented strategies on four tests applied in order -
executable as written, offered by a ranked firm, frequent enough,
directional - and one survived. So before any correlation matrix is built,
the honest count of candidates is not ten. This file recomputes that count
from P802's own committed output rather than restating it.

**Correlation is UNMEASURED and cannot be measured here.** It would need
each strategy's own return series, and Aurum holds none of them for any
documented candidate. What CAN be built is a STRUCTURAL correlation: two
strategies that trade the same instrument, on the same signal family, at
the same horizon are the same edge whatever they are called. That matrix
is graded INFERRED throughout, and `portfolio.py` sweeps the real
parameter across its whole range rather than trusting any cell here.

**One documented decorrelation exists and it is worth naming.** Lou, Polk
& Skouras (2019) JFE 134(1):192-213 measured that for fourteen strategies
the profit is earned ENTIRELY overnight or ENTIRELY intraday, typically
with opposite signs across the two. That is the only measured axis of
genuine independence located in this literature, and it is an axis Aurum's
one deployable candidate sits wholly on one side of.

**Dependency note.** Stdlib plus P802's committed census.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Literal, NamedTuple

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence"
OUT = EV / "p803"
P802 = EV / "p802"

Grade = Literal["DOCUMENTED", "INFERRED", "FOLKLORE"]

ENVIRONMENTS = (
    "TRENDING",
    "MEAN_REVERTING",
    "HIGH_VOL",
    "LOW_VOL",
    "RISK_ON",
    "RISK_OFF",
    "GAP_DAY",
    "RANGE_DAY",
    "EXPANSION_DAY",
    "COMPRESSION_DAY",
)


class Claim(NamedTuple):
    strategy: str
    environment: str
    direction: Literal["FAVOURS", "HURTS"]
    grade: Grade
    source: str


CLAIMS: tuple[Claim, ...] = (
    Claim(
        "5-minute ORB",
        "EXPANSION_DAY",
        "FAVOURS",
        "INFERRED",
        "the rule is a breakout of the opening range, so it fires by "
        "construction on days that expand; no paper measures the "
        "conditional separately",
    ),
    Claim(
        "5-minute ORB",
        "RANGE_DAY",
        "HURTS",
        "INFERRED",
        "a day that closes inside its opening range stops the trade out or "
        "exits it flat; the mechanism implies it and no paper measures it",
    ),
    Claim(
        "5-minute ORB",
        "HIGH_VOL",
        "FAVOURS",
        "DOCUMENTED",
        "Zarattini, Barbon & Aziz (2024) measure -0.02 R per trade below "
        "100% relative volume and +0.38 R above 3,000% -- a relative-volume "
        "conditional, which is a high-activity proxy",
    ),
    Claim(
        "Market intraday momentum",
        "HIGH_VOL",
        "FAVOURS",
        "DOCUMENTED",
        "Gao, Han, Li & Zhou (2018): stronger on more volatile days",
    ),
    Claim(
        "Market intraday momentum",
        "EXPANSION_DAY",
        "FAVOURS",
        "DOCUMENTED",
        "same paper: stronger on higher volume days",
    ),
    Claim(
        "Time-series momentum",
        "TRENDING",
        "FAVOURS",
        "INFERRED",
        "the strategy IS the conditional; no separate paper measures "
        "trend-regime conditioning of trend following",
    ),
    Claim(
        "Time-series momentum",
        "RISK_OFF",
        "FAVOURS",
        "DOCUMENTED",
        "Hurst, Ooi & Pedersen (2017): positive in 8 of the 10 largest "
        "60/40 drawdowns of the century",
    ),
    Claim(
        "Cross-sectional momentum",
        "RISK_OFF",
        "HURTS",
        "DOCUMENTED",
        "Daniel & Moskowitz (2016) JFE 122:221-247: 14 of the 15 worst "
        "returns came when the 2-year market return was negative and the "
        "contemporaneous return positive",
    ),
    Claim(
        "Cross-sectional momentum",
        "HIGH_VOL",
        "HURTS",
        "DOCUMENTED",
        "same paper: crashes occur when market volatility is high",
    ),
    Claim(
        "Currency carry",
        "RISK_OFF",
        "HURTS",
        "DOCUMENTED",
        "Brunnermeier, Nagel & Pedersen (2009): unwinds are triggered by "
        "funding constraints",
    ),
    Claim(
        "Mean reversion / short-term reversal",
        "MEAN_REVERTING",
        "FAVOURS",
        "INFERRED",
        "again the strategy is the conditional",
    ),
    Claim(
        "Mean reversion / short-term reversal",
        "LOW_VOL",
        "FAVOURS",
        "DOCUMENTED",
        "New York Fed Staff Report 513 attributes much of the effect to "
        "compensation for providing liquidity, which is scarcest when "
        "volatility spikes -- so the payoff is best when it does not",
    ),
    Claim(
        "Volatility expansion (release reaction)",
        "HIGH_VOL",
        "FAVOURS",
        "DOCUMENTED",
        "Aurum M109 phase2_regimes: HIGH alive and LOW dead on all four "
        "instruments; P801's sign test puts that at p=0.1250 against a "
        "family bar of 0.0167, so SUGGESTIVE and not certified",
    ),
    Claim(
        "Volatility compression breakout",
        "COMPRESSION_DAY",
        "FAVOURS",
        "FOLKLORE",
        "universally asserted in practitioner material; no peer-reviewed "
        "measurement located for this milestone",
    ),
    Claim(
        "Opening drive continuation",
        "GAP_DAY",
        "FAVOURS",
        "FOLKLORE",
        "no primary source located; it is the ORB with a different name and "
        "no paper behind it",
    ),
)


class Structural(NamedTuple):
    """One strategy, reduced to what determines whether it is the same
    edge as another: instrument, signal family, horizon, and session."""

    strategy: str
    instrument_class: str
    signal_family: str
    horizon: str
    session_component: str
    """Overnight, intraday, or both. The ONE axis of independence with a
    measurement behind it (Lou, Polk & Skouras 2019)."""

    deployable: bool


def structural_correlation(a: Structural, b: Structural) -> tuple[float, str]:
    """A correlation INFERRED from shared mechanism, never measured.

    Two strategies sharing instrument class, signal family and horizon are
    the same edge under two names. Each shared attribute adds to the
    score; the session component subtracts, because it is the one place
    the literature has measured genuine independence.
    """
    if a.strategy == b.strategy:
        return 1.0, "identical"
    score = 0.0
    shared: list[str] = []
    if a.instrument_class == b.instrument_class:
        score += 0.30
        shared.append("instrument")
    if a.signal_family == b.signal_family:
        score += 0.45
        shared.append("signal family")
    if a.horizon == b.horizon:
        score += 0.25
        shared.append("horizon")
    if a.session_component != b.session_component and "both" not in (
        a.session_component,
        b.session_component,
    ):
        score -= 0.30
        shared.append("OPPOSITE session components (-)")
    return max(0.0, min(1.0, score)), ", ".join(shared) or "nothing shared"


STRUCTURE: tuple[Structural, ...] = (
    Structural(
        "5-minute ORB", "equity index", "breakout", "intraday", "intraday", True
    ),
    Structural(
        "Opening drive continuation",
        "equity index",
        "breakout",
        "intraday",
        "intraday",
        False,
    ),
    Structural(
        "Volatility compression breakout",
        "equity index",
        "breakout",
        "intraday",
        "intraday",
        False,
    ),
    Structural(
        "Market intraday momentum",
        "equity index",
        "momentum",
        "intraday",
        "intraday",
        False,
    ),
    Structural(
        "Session momentum",
        "equity index",
        "momentum",
        "intraday",
        "intraday",
        False,
    ),
    Structural(
        "Volatility expansion (release reaction)",
        "FX and metals",
        "event volatility",
        "minutes",
        "intraday",
        False,
    ),
    Structural(
        "Time-series momentum",
        "cross-asset futures",
        "momentum",
        "months",
        "both",
        False,
    ),
    Structural(
        "Trend following",
        "cross-asset futures",
        "momentum",
        "months",
        "both",
        False,
    ),
    Structural(
        "Cross-sectional momentum",
        "single-name equities",
        "momentum",
        "months",
        "overnight",
        False,
    ),
    Structural(
        "Relative strength",
        "single-name equities",
        "momentum",
        "months",
        "overnight",
        False,
    ),
    Structural(
        "Mean reversion / short-term reversal",
        "single-name equities",
        "reversal",
        "weeks",
        "overnight",
        False,
    ),
)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    census = json.loads((P802 / "census.json").read_text(encoding="utf-8"))
    result: dict[str, object] = {}

    print("=" * 96)
    print("P803 PHASES 1-2 - HOW MANY CANDIDATES ARE THERE, REALLY?")
    print("=" * 96)
    print("  Recomputed from P802's committed census rather than restated.")
    print()
    firm_venues = {"CME_FUTURES", "FOREX_CFD"}
    total = len(census["strategies"])
    executable = [s for s in census["strategies"] if s["executable"]]
    venued = [s for s in executable if s["venue"] in firm_venues]
    frequent = [s for s in venued if float(s["trades_per_year"]) >= 53]
    deployable = [
        s
        for s in frequent
        if not (s["expectancy_r"] is not None and float(s["expectancy_r"]) <= 0)
        and s["evidence"] != "DEAD"
    ]
    print(f"    {total:>3} documented strategies registered")
    print(f"    {len(executable):>3} executable as written")
    print(f"    {len(venued):>3} and offered by a ranked firm")
    print(f"    {len(frequent):>3} and firing at least 53 times a year")
    print(f"    {len(deployable):>3} and directional and not dead")
    print()
    print("  THE PORTFOLIO QUESTION HAS A STRUCTURAL ANSWER BEFORE ANY")
    print("  ARITHMETIC. You cannot diversify into a strategy you cannot")
    print(f"  trade, and the deployable set has {len(deployable)} member(s):")
    for row in deployable:
        print(f"      {row['name']}")
    print()
    print("  The brief asks for portfolios of three, five and ten. Those can")
    print("  be CONSTRUCTED -- the strategies exist and are documented -- but")
    print("  every member beyond the first fails a screen that has nothing")
    print("  to do with diversification, and a portfolio of one tradeable")
    print("  strategy and four untradeable ones is one strategy.")
    print()
    print("  What the low-frequency members would contribute if traded:")
    near = [
        s
        for s in venued
        if float(s["trades_per_year"]) < 53 and s["evidence"] != "DEAD"
    ]
    combined = sum(float(s["trades_per_year"]) for s in near)
    print(f"      {len(near)} venue-eligible strategies below the frequency bar")
    print(
        f"      combined: {combined:.0f} trades a year = "
        f"{combined / 4.06:.1f} per 90 days"
    )
    print("      the measured floor (P802 phase 4) is 13 per 90 days")
    print(
        f"      VERDICT: {'clears' if combined / 4.06 >= 13 else 'DOES NOT CLEAR'} "
        "the floor even pooled"
    )
    result["candidate_funnel"] = {
        "total": total,
        "executable": len(executable),
        "venued": len(venued),
        "frequent": len(frequent),
        "deployable": len(deployable),
        "deployable_names": [s["name"] for s in deployable],
        "below_bar_venue_eligible": [s["name"] for s in near],
        "pooled_trades_per_90d": round(combined / 4.06, 1),
        "floor_per_90d": 13,
        "pooled_clears_floor": combined / 4.06 >= 13,
    }

    print()
    print("=" * 96)
    print("P803 PHASE 3 - ENVIRONMENT x STRATEGY COVERAGE")
    print("=" * 96)
    grades = Counter(c.grade for c in CLAIMS)
    strategies = sorted({c.strategy for c in CLAIMS})
    print(
        f"  {len(CLAIMS)} claims across {len(strategies)} strategies and "
        f"{len(ENVIRONMENTS)} environments"
    )
    for name in ("DOCUMENTED", "INFERRED", "FOLKLORE"):
        print(f"    {name:<12} {grades.get(name, 0)}")
    cells = len(strategies) * len(ENVIRONMENTS)
    documented = grades.get("DOCUMENTED", 0)
    print(f"  possible cells {cells}; documented density {documented / cells:.1%}")
    print()
    print(f"{'environment':<18}{'covered by':<44}{'grade'}")
    print("-" * 96)
    covered: list[str] = []
    uncovered: list[str] = []
    for environment in ENVIRONMENTS:
        rows = [c for c in CLAIMS if c.environment == environment]
        favours = [c for c in rows if c.direction == "FAVOURS"]
        if not favours:
            uncovered.append(environment)
            hurts = [c for c in rows if c.direction == "HURTS"]
            label = (
                f"-- nothing favours it; {len(hurts)} strategy(ies) HURT --"
                if hurts
                else "-- no claim of any grade --"
            )
            print(f"{environment:<18}{label:<44}")
            continue
        covered.append(environment)
        for claim in favours:
            print(f"{environment:<18}{claim.strategy[:43]:<44}{claim.grade}")
    print()
    print(f"  COVERED (something favours it):   {len(covered)} of {len(ENVIRONMENTS)}")
    print(f"  UNCOVERED:                        {', '.join(uncovered)}")
    overlaps = Counter(c.environment for c in CLAIMS if c.direction == "FAVOURS")
    crowded = [e for e, n in overlaps.items() if n >= 3]
    print(f"  OVERLAPPING (3+ strategies favour): {', '.join(crowded) or 'none'}")
    print()
    hot = overlaps.most_common(1)[0] if overlaps else ("none", 0)
    print(f"  THE OVERLAP IS THE PROBLEM, NOT THE GAPS. {hot[1]} strategies")
    print(f"  favour {hot[0]}, and every one of them is a breakout or")
    print("  momentum rule on an equity index at an intraday horizon.")
    print("  Covering an environment three times with the same mechanism is")
    print("  not coverage. It is concentration with extra steps.")
    result["phase3_coverage"] = {
        "claims": [c._asdict() for c in CLAIMS],
        "grades": dict(grades),
        "documented_density": round(documented / cells, 4),
        "covered": covered,
        "uncovered": uncovered,
        "overlapping": crowded,
    }

    print()
    print("=" * 96)
    print("P803 PHASE 4 - STRUCTURAL CORRELATION (INFERRED, NEVER MEASURED)")
    print("=" * 96)
    print("  Correlation would need each strategy's own return series, which")
    print("  Aurum holds for none of them. What is computable is whether two")
    print("  strategies are the SAME EDGE: same instrument class, same signal")
    print("  family, same horizon. `portfolio.py` sweeps the real parameter")
    print("  across its whole range and trusts no cell below.")
    print()
    names = [s.strategy for s in STRUCTURE]
    width = max(len(n) for n in names[:6]) + 2
    print(" " * width + "".join(f"{n[:9]:>10}" for n in names[:6]))
    print("-" * 96)
    matrix: list[dict[str, object]] = []
    for a in STRUCTURE:
        row = f"{a.strategy[: width - 2]:<{width}}"
        for b in STRUCTURE[:6]:
            rho, _ = structural_correlation(a, b)
            row += f"{rho:>10.2f}"
        print(row)
        for b in STRUCTURE:
            rho, why = structural_correlation(a, b)
            if a.strategy < b.strategy:
                matrix.append(
                    {
                        "a": a.strategy,
                        "b": b.strategy,
                        "inferred_rho": round(rho, 3),
                        "shared": why,
                    }
                )
    print()
    high = [m for m in matrix if float(str(m["inferred_rho"])) >= 0.9]
    low = sorted(matrix, key=lambda m: float(str(m["inferred_rho"])))[:4]
    print(f"  PAIRS AT 0.90 OR ABOVE -- the same edge under two names: {len(high)}")
    for pair in high:
        print(f"      {pair['a']} <-> {pair['b']}  ({pair['shared']})")
    print()
    print("  THE MOST INDEPENDENT PAIRS:")
    for pair in low:
        print(
            f"      {float(str(pair['inferred_rho'])):.2f}  {pair['a']} <-> {pair['b']}"
        )
    print()
    distinct = len(STRUCTURE) - len(high)
    print(f"  SO THE BRIEF'S UNIVERSE COLLAPSES. {len(STRUCTURE)} named")
    print(f"  strategies contain about {distinct} DISTINCT edges: 'opening")
    print("  drive continuation' and 'volatility compression breakout' are")
    print("  the ORB, 'session momentum' is intraday momentum, 'trend")
    print("  following' is time-series momentum, and 'relative strength' is")
    print("  cross-sectional momentum. Renaming an edge does not diversify")
    print("  it, and a portfolio built from the names would hold three")
    print("  copies of one breakout rule.")
    print()
    print("  Note what the independent pairs have in common: in every one of")
    print("  them at least one member is NOT DEPLOYABLE. The strategies that")
    print("  would genuinely diversify the ORB are precisely the ones that")
    print("  fail the venue or frequency screen, which is not a coincidence")
    print("  -- they differ from it BECAUSE they trade different instruments")
    print("  at different horizons, and that is what makes them unavailable.")
    result["phase4_correlation"] = {
        "method": (
            "INFERRED from shared instrument class, signal family and "
            "horizon; the session component is the one axis with a "
            "measurement behind it (Lou, Polk & Skouras 2019)"
        ),
        "grade": "INFERRED - never measured, and unmeasurable from held data",
        "structure": [s._asdict() for s in STRUCTURE],
        "pairs": matrix,
        "same_edge_pairs": high,
        "named_strategies": len(STRUCTURE),
        "distinct_edges": len(STRUCTURE) - len(high),
    }

    path = OUT / "coverage.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
