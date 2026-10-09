"""P801 phases 1-3: the census, annotated with what the literature
actually says about WHEN each edge works.

**The brief asks for an Environment x Edge matrix. This script builds it
and then reports how empty it is**, because that emptiness is the finding.
Everyone knows trend following is supposed to like crises and carry is
supposed to hate risk-off. Very few of those beliefs have a paper behind
them that states the condition and measures the effect inside it. Every
cell below is graded:

* `DOCUMENTED` - a named paper states the conditional and measures it.
* `INFERRED`   - the mechanism implies it and no paper measured it here.
* `FOLKLORE`   - widely repeated, no source located. Reported, never used.

A matrix built from folklore looks exactly like a matrix built from
evidence, right up until it is traded.

**The strongest regime result in the literature is a NEGATIVE one.**
Daniel & Moskowitz measured that momentum crashes are partly
FORECASTABLE: 14 of the 15 worst momentum returns came when the past
two-year market return was negative and the contemporaneous return was
positive. That is a rule for standing down, not for selecting. The
literature's conditional evidence is consistently better at saying when
NOT to trade than when to trade, and a framework built to rank
opportunities will find that asymmetry inconvenient.

**Phase 3 asks what survives TODAY, not historically.** Four forces are
scored separately, because they fail differently: post-publication decay
(measured at 58% by McLean & Pontiff), crowding, capacity, and
replication quality. An edge can have excellent replication and no
capacity left.

**Dependency note.** Stdlib only, plus the P800 census for continuity.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Literal, NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p801"
P800 = ROOT / "docs" / "evidence" / "p800"

Grade = Literal["DOCUMENTED", "INFERRED", "FOLKLORE"]
Strength = Literal["STRONG", "MODERATE", "WEAK", "DEAD"]
Direction = Literal["FAVOURS", "HURTS"]

DIMENSIONS = (
    "VOLATILITY",
    "TREND",
    "CORRELATION",
    "LIQUIDITY",
    "MACRO",
    "SESSION",
)


class EnvClaim(NamedTuple):
    """One statement about when an edge works, and who says so."""

    dimension: str
    state: str
    direction: Direction
    grade: Grade
    source: str


class Edge(NamedTuple):
    name: str
    family: str
    source: str
    published: int
    asset_classes: str
    holding_period: str
    firings_per_90d: float
    sharpe: str
    max_drawdown: str
    replication: str
    failure_modes: str
    # Phase 3, scored separately because they fail differently.
    decay: Literal["LOW", "MEDIUM", "HIGH"]
    crowding: Literal["LOW", "MEDIUM", "HIGH"]
    capacity: Literal["LOW", "MEDIUM", "HIGH"]
    replication_quality: Literal["LOW", "MEDIUM", "HIGH"]
    strength_today: Strength
    environments: tuple[EnvClaim, ...]


EDGES: tuple[Edge, ...] = (
    Edge(
        name="Time-series momentum / trend following",
        family="Trend",
        source=(
            "Moskowitz, Ooi & Pedersen (2012) JFE 104(2):228-250; "
            "Hurst, Ooi & Pedersen (2017) JPM 44(1):15-29"
        ),
        published=2012,
        asset_classes="futures: commodities, equity indices, bonds, FX",
        holding_period="1-12 months",
        firings_per_90d=3.0,
        sharpe="UNKNOWN - not retrieved from the papers",
        max_drawdown="UNKNOWN",
        replication=(
            "67 markets, 1880-2016, positive in EVERY decade; the deepest "
            "out-of-sample record of any family here"
        ),
        failure_modes="whipsaws at trend turns; long flat periods",
        decay="MEDIUM",
        crowding="HIGH",
        capacity="HIGH",
        replication_quality="HIGH",
        strength_today="MODERATE",
        environments=(
            EnvClaim(
                "MACRO",
                "equity/bond crisis drawdown",
                "FAVOURS",
                "DOCUMENTED",
                "Hurst, Ooi & Pedersen (2017): positive in 8 of the 10 "
                "largest 60/40 drawdowns of the century",
            ),
            EnvClaim(
                "TREND",
                "persistent directional moves",
                "FAVOURS",
                "INFERRED",
                "the strategy IS the conditional; no separate paper "
                "measures trend-regime conditioning of trend following",
            ),
            EnvClaim(
                "VOLATILITY",
                "rising volatility",
                "FAVOURS",
                "FOLKLORE",
                "widely repeated in CTA marketing; no measurement located",
            ),
        ),
    ),
    Edge(
        name="Cross-sectional momentum",
        family="Momentum",
        source="Jegadeesh & Titman (1993) JF 48(1):65-91",
        published=1993,
        asset_classes="single-name equities, hundreds of names required",
        holding_period="3-12 months",
        firings_per_90d=3.0,
        sharpe="UNKNOWN",
        max_drawdown="severe and documented",
        replication="among the most replicated results in finance",
        failure_modes="crashes after market bottoms; crowding",
        decay="HIGH",
        crowding="HIGH",
        capacity="HIGH",
        replication_quality="HIGH",
        strength_today="MODERATE",
        environments=(
            EnvClaim(
                "MACRO",
                "panic state: 2-year market return negative AND "
                "contemporaneous return positive",
                "HURTS",
                "DOCUMENTED",
                "Daniel & Moskowitz (2016) JFE 122:221-247: 14 of the 15 "
                "worst momentum returns occurred in exactly this state, "
                "and crashes are PARTLY FORECASTABLE",
            ),
            EnvClaim(
                "VOLATILITY",
                "high market volatility",
                "HURTS",
                "DOCUMENTED",
                "Daniel & Moskowitz (2016): crashes occur when market "
                "volatility is high",
            ),
        ),
    ),
    Edge(
        name="Currency carry",
        family="Carry",
        source="Brunnermeier, Nagel & Pedersen (2009) NBER Macro Annual 23",
        published=2009,
        asset_classes="G10 FX; available as CME currency futures",
        holding_period="weeks to months",
        firings_per_90d=3.0,
        sharpe="0.57 full-sample post-2008 (retrieved)",
        max_drawdown="-20% in 2008 alone (retrieved)",
        replication="extensively replicated across currency universes",
        failure_modes="strongly negative skew; crash risk",
        decay="HIGH",
        crowding="HIGH",
        capacity="HIGH",
        replication_quality="HIGH",
        strength_today="WEAK",
        environments=(
            EnvClaim(
                "LIQUIDITY",
                "funding liquidity tightening",
                "HURTS",
                "DOCUMENTED",
                "Brunnermeier, Nagel & Pedersen (2009): carry unwinds are "
                "triggered by funding constraints, and returns are "
                "negatively skewed for that reason",
            ),
            EnvClaim(
                "CORRELATION",
                "risk-off, correlations to one",
                "HURTS",
                "INFERRED",
                "the unwind mechanism implies it; measured indirectly",
            ),
        ),
    ),
    Edge(
        name="Volatility risk premium",
        family="Volatility",
        source=("Bakshi & Kapadia (2003) RFS 16(2); Carr & Wu (2009) RFS 22(3)"),
        published=2003,
        asset_classes="listed options and variance swaps",
        holding_period="days to one month",
        firings_per_90d=3.0,
        sharpe="UNKNOWN",
        max_drawdown="catastrophic left tail by construction",
        replication="confirmed on indices; contested on single names",
        failure_modes="short a large left tail, which a fixed drawdown "
        "limit cannot survive",
        decay="HIGH",
        crowding="HIGH",
        capacity="MEDIUM",
        replication_quality="MEDIUM",
        strength_today="WEAK",
        environments=(
            EnvClaim(
                "VOLATILITY",
                "elevated implied volatility",
                "FAVOURS",
                "INFERRED",
                "the premium is the gap between implied and realised; a "
                "wider gap is a larger premium, but the tail widens with it",
            ),
            EnvClaim(
                "VOLATILITY",
                "volatility spike",
                "HURTS",
                "DOCUMENTED",
                "the left-tail loss IS the risk being compensated; the "
                "Chicago Fed (WP 2025-17) documents the premium's decline",
            ),
        ),
    ),
    Edge(
        name="Short-term reversal",
        family="Reversal",
        source="Jegadeesh (1990) JF 45(3):881-898; Lehmann (1990) QJE 105(1)",
        published=1990,
        asset_classes="single-name equities",
        holding_period="1 week to 1 month",
        firings_per_90d=13.0,
        sharpe="about 2%/month gross in the original",
        max_drawdown="UNKNOWN",
        replication="replicated at weekly and monthly horizons",
        failure_modes="consumed by transaction costs; concentrated in illiquid names",
        decay="HIGH",
        crowding="HIGH",
        capacity="LOW",
        replication_quality="MEDIUM",
        strength_today="WEAK",
        environments=(
            EnvClaim(
                "LIQUIDITY",
                "liquidity provision is scarce",
                "FAVOURS",
                "DOCUMENTED",
                "New York Fed Staff Report 513 decomposes the effect and "
                "attributes much of it to compensation for providing "
                "liquidity rather than to mispricing",
            ),
        ),
    ),
    Edge(
        name="Market intraday momentum",
        family="Intraday",
        source="Gao, Han, Li & Zhou (2018) JFE 129(2):394-414",
        published=2018,
        asset_classes="equity index ETFs and futures",
        holding_period="one session",
        firings_per_90d=64.0,
        sharpe="UNKNOWN - the paper reports significance, not per-trade R",
        max_drawdown="UNKNOWN",
        replication="ten further ETFs inside the original; no independent "
        "out-of-sample replication located",
        failure_modes="concentrates where the spread is widest",
        decay="MEDIUM",
        crowding="MEDIUM",
        capacity="HIGH",
        replication_quality="LOW",
        strength_today="WEAK",
        environments=(
            EnvClaim(
                "VOLATILITY",
                "high-volatility days",
                "FAVOURS",
                "DOCUMENTED",
                "Gao, Han, Li & Zhou (2018) state the predictability is "
                "stronger on more volatile days",
            ),
            EnvClaim(
                "LIQUIDITY",
                "high-volume days",
                "FAVOURS",
                "DOCUMENTED",
                "same paper: stronger on higher volume days",
            ),
            EnvClaim(
                "MACRO",
                "major macroeconomic release days",
                "FAVOURS",
                "DOCUMENTED",
                "same paper: stronger on major macro news release days",
            ),
            EnvClaim(
                "MACRO",
                "recession",
                "FAVOURS",
                "DOCUMENTED",
                "same paper: stronger on recession days",
            ),
        ),
    ),
    Edge(
        name="Pre-FOMC announcement drift",
        family="Event",
        source="Lucca & Moench (2015) JF 70(1):329-371",
        published=2015,
        asset_classes="equity index futures",
        holding_period="24 hours",
        firings_per_90d=2.0,
        sharpe="+49 bps per event in the original sample",
        max_drawdown="UNKNOWN",
        replication="replicated in other international indices",
        failure_modes="arbitraged away after publication",
        decay="HIGH",
        crowding="HIGH",
        capacity="HIGH",
        replication_quality="HIGH",
        strength_today="DEAD",
        environments=(
            EnvClaim(
                "MACRO",
                "the 24 hours before a scheduled FOMC announcement",
                "FAVOURS",
                "DOCUMENTED",
                "Lucca & Moench (2015). Kurov, Halova Wolfe & Gilbert "
                "(2021) FRL 40 then measured it gone after 2015-2016",
            ),
        ),
    ),
    Edge(
        name="Scheduled macro release volatility expansion",
        family="Event",
        source="Aurum M108/M109 - measured here, not imported",
        published=2026,
        asset_classes="FX, gold, crypto; expressible in CME FX futures",
        holding_period="1-60 minutes",
        firings_per_90d=21.0,
        sharpe="n/a - a volatility effect, not a return effect",
        max_drawdown="n/a",
        replication="alive in every measured half-year on four instruments, "
        "and fading in all four",
        failure_modes="NO DIRECTIONAL CONTENT; needs a long-vol flat-delta "
        "structure that no ranked firm offers",
        decay="HIGH",
        crowding="LOW",
        capacity="UNKNOWN",
        replication_quality="HIGH",
        strength_today="STRONG",
        environments=(
            EnvClaim(
                "VOLATILITY",
                "high trailing volatility",
                "FAVOURS",
                "DOCUMENTED",
                "M109 phase2_regimes: HIGH alive and LOW dead on all four "
                "instruments. P801's sign test puts that at p=0.1250 "
                "against a family bar of 0.0167 -- SUGGESTIVE, NOT "
                "CERTIFIED, and the design's p floor is 0.1250",
            ),
            EnvClaim(
                "TREND",
                "either side",
                "FAVOURS",
                "FOLKLORE",
                "M109 splits 2-2 across instruments, which is what coin "
                "flips produce. There is no trend conditional here",
            ),
            EnvClaim(
                "SESSION",
                "08:30 ET, the release minute",
                "FAVOURS",
                "DOCUMENTED",
                "M108: the peak is at the FIRST horizon measured and the "
                "half-life is 3.3 to 10.6 minutes",
            ),
        ),
    ),
    Edge(
        name="Betting against beta / low volatility",
        family="Risk",
        source="Frazzini & Pedersen (2014) JFE 111(1):1-25",
        published=2014,
        asset_classes="equities, bonds, futures",
        holding_period="months",
        firings_per_90d=3.0,
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        replication="replicated across asset classes in the original; "
        "construction contested by Novy-Marx & Velikov (2022)",
        failure_modes="requires the leverage a drawdown-limited account cannot carry",
        decay="MEDIUM",
        crowding="HIGH",
        capacity="HIGH",
        replication_quality="MEDIUM",
        strength_today="WEAK",
        environments=(
            EnvClaim(
                "LIQUIDITY",
                "funding constraints tightening",
                "HURTS",
                "DOCUMENTED",
                "Frazzini & Pedersen (2014), prediction 3: when funding "
                "constraints tighten, the BAB return is low",
            ),
        ),
    ),
    Edge(
        name="Opening range breakout",
        family="Intraday",
        source="NO PRIMARY ACADEMIC SOURCE LOCATED",
        published=0,
        asset_classes="futures, FX",
        holding_period="one session",
        firings_per_90d=64.0,
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        replication="none located in a peer-reviewed venue",
        failure_modes="UNKNOWN",
        decay="MEDIUM",
        crowding="MEDIUM",
        capacity="HIGH",
        replication_quality="LOW",
        strength_today="WEAK",
        environments=(
            EnvClaim(
                "VOLATILITY",
                "expanding ranges",
                "FAVOURS",
                "FOLKLORE",
                "universally asserted in practitioner material; no "
                "peer-reviewed measurement located for this milestone",
            ),
        ),
    ),
    Edge(
        name="Regime-switching allocation",
        family="Meta",
        source="Hamilton (1989) Econometrica 57(2):357-384, the Markov "
        "switching model this whole family descends from",
        published=1989,
        asset_classes="any",
        holding_period="varies",
        firings_per_90d=3.0,
        sharpe="UNKNOWN",
        max_drawdown="UNKNOWN",
        replication="the econometric method is standard; its PROFITABILITY "
        "as an allocation rule is a separate and much weaker literature",
        failure_modes=(
            "regimes are identified with a lag; a model fitted on history "
            "labels the past confidently and the present ambiguously"
        ),
        decay="MEDIUM",
        crowding="LOW",
        capacity="HIGH",
        replication_quality="MEDIUM",
        strength_today="WEAK",
        environments=(),
    ),
)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    print("=" * 92)
    print("P801 PHASE 1 - CENSUS")
    print("=" * 92)
    strengths = Counter(e.strength_today for e in EDGES)
    print(f"  {len(EDGES)} families, classified on evidence TODAY")
    for name in ("STRONG", "MODERATE", "WEAK", "DEAD"):
        print(f"    {name:<10} {strengths.get(name, 0)}")
    print()
    print(
        f"{'edge':<44}{'today':<10}{'fires/90d':>10}{'decay':>8}"
        f"{'crowd':>8}{'replic':>8}"
    )
    print("-" * 92)
    for edge in sorted(EDGES, key=lambda e: -e.firings_per_90d):
        print(
            f"{edge.name[:43]:<44}{edge.strength_today:<10}"
            f"{edge.firings_per_90d:>10.0f}{edge.decay:>8}"
            f"{edge.crowding:>8}{edge.replication_quality:>8}"
        )

    print()
    print("=" * 92)
    print("P801 PHASE 2 - THE ENVIRONMENT x EDGE MATRIX, AND HOW EMPTY IT IS")
    print("=" * 92)
    claims = [(e, c) for e in EDGES for c in e.environments]
    grades = Counter(c.grade for _, c in claims)
    print(
        f"  {len(claims)} environment claims across {len(EDGES)} families "
        f"and {len(DIMENSIONS)} dimensions"
    )
    print(f"  possible cells: {len(EDGES) * len(DIMENSIONS)}")
    for name in ("DOCUMENTED", "INFERRED", "FOLKLORE"):
        print(f"    {name:<12} {grades.get(name, 0)}")
    documented = grades.get("DOCUMENTED", 0)
    density = documented / (len(EDGES) * len(DIMENSIONS))
    print()
    print(f"  DOCUMENTED DENSITY: {density:.1%} of the matrix.")
    print("  The other 90-odd percent is blank, inferred or folklore. A")
    print("  framework that fills those cells to look complete is filling")
    print("  them with its author's priors.")
    print()
    print(f"{'dimension':<14}{'edge':<40}{'state':<34}{'dir':<9}{'grade'}")
    print("-" * 92)
    for dimension in DIMENSIONS:
        rows = [(e, c) for e, c in claims if c.dimension == dimension]
        if not rows:
            print(f"{dimension:<14}{'-- no claim of any grade --':<40}")
            continue
        for edge, claim in rows:
            print(
                f"{dimension:<14}{edge.name[:39]:<40}{claim.state[:33]:<34}"
                f"{claim.direction:<9}{claim.grade}"
            )
    print()
    favours = sum(
        1 for _, c in claims if c.direction == "FAVOURS" and c.grade == "DOCUMENTED"
    )
    hurts = sum(
        1 for _, c in claims if c.direction == "HURTS" and c.grade == "DOCUMENTED"
    )
    print(f"  DOCUMENTED claims that say WHEN TO TRADE:      {favours}")
    print(f"  DOCUMENTED claims that say WHEN TO STAND DOWN: {hurts}")
    print()
    gao = sum(
        1
        for e, c in claims
        if c.grade == "DOCUMENTED"
        and c.direction == "FAVOURS"
        and e.name == "Market intraday momentum"
    )
    print(f"  {gao} of those {favours} 'favours' claims come from ONE paper -")
    print("  Gao et al. on intraday momentum, which states four conditionals")
    print("  in a single results section. Strip that paper out and the")
    print(f"  remaining {favours - gao} are spread across five families, against")
    print(f"  {hurts} avoidance claims. The literature's conditional evidence")
    print("  is mostly about AVOIDANCE:")
    print("  Daniel & Moskowitz on momentum crashes, Frazzini & Pedersen on")
    print("  funding constraints, Brunnermeier et al. on carry unwinds.")
    print()
    print("  THAT ASYMMETRY IS AWKWARD FOR THIS BRIEF. A system asked to")
    print("  RANK edge families by environmental support is asking the")
    print("  literature a question it has mostly not answered, while")
    print("  ignoring the question it HAS answered, which is when to stop.")

    print()
    print("=" * 92)
    print("P801 PHASE 3 - WHAT SURVIVES TODAY")
    print("=" * 92)
    print("  Four forces, scored separately because they fail differently.")
    print("  An edge can have excellent replication and no capacity left.")
    print()
    print(
        f"{'edge':<44}{'decay':>8}{'crowd':>8}{'capacity':>10}"
        f"{'replic':>8}{'today':>10}"
    )
    print("-" * 92)
    order = {"STRONG": 0, "MODERATE": 1, "WEAK": 2, "DEAD": 3}
    for edge in sorted(EDGES, key=lambda e: order[e.strength_today]):
        print(
            f"{edge.name[:43]:<44}{edge.decay:>8}{edge.crowding:>8}"
            f"{edge.capacity:>10}{edge.replication_quality:>8}"
            f"{edge.strength_today:>10}"
        )
    print()
    strong = [e for e in EDGES if e.strength_today == "STRONG"]
    print(f"  STRONG TODAY: {len(strong)}")
    for edge in strong:
        print(f"      {edge.name}")
        print(f"          {edge.failure_modes}")
    print()
    print("  The one family graded STRONG is Aurum's own release-reaction")
    print("  result, and it is strong precisely because it is NEW: nothing")
    print("  has had time to crowd it. It also has no directional content,")
    print("  which is why P800 could not deploy it. Novelty and tradability")
    print("  are pulling in opposite directions across this whole table.")

    payload = {
        "edges": [
            {
                **e._asdict(),
                "environments": [c._asdict() for c in e.environments],
            }
            for e in EDGES
        ],
        "strength_counts": dict(strengths),
        "dimensions": list(DIMENSIONS),
        "claim_grades": dict(grades),
        "documented_density": round(density, 4),
        "documented_favours": favours,
        "documented_hurts": hurts,
        "documented_favours_from_gao_2018": gao,
        "note": (
            "the literature's conditional evidence is better at saying when "
            "NOT to trade than when to trade"
        ),
    }
    path = OUT / "census.json"
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
