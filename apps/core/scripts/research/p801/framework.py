"""P801 phases 4-9: the design, and the arithmetic that sizes it.

**Design only. Nothing here is implemented, and the brief says so.**
What the brief does not say, and what this file adds, is how big the
design has to be to be worth building. Three numbers, all measured
elsewhere in this milestone, bound it:

* a regime filter must reach **75-100% of PERFECT separation** to beat
  always-on (`regimes.py`, test three);
* at a base expectancy of +0.02 R, **even perfect separation loses**;
* the documented Environment x Edge matrix is **21% dense**, and most of
  its documented cells say when to STOP, not when to start.

So this file designs the smallest framework those numbers permit, and
then computes the one thing that decides whether it can ever be
validated: **how much history it would take to show the filter clears
its own bar.** That number is the phase 5 finding, and it is not small.

**The rule this file will not break.** A regime dimension that Aurum
cannot compute from data it holds is listed as MISSING, not as a future
feature. A similarity score over features that do not exist is a number
with a decimal point and no referent.

**Dependency note.** Stdlib plus the JSON the other P801 and P800
scripts wrote. No network.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Literal, NamedTuple

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence"
OUT = EV / "p801"

Availability = Literal["HELD", "PARTIAL", "MISSING"]

# A 1:2 reward-to-risk trade at the zero-edge win rate of 1/3 has
# per-trade variance p(R-m)^2 + (1-p)(-1-m)^2 = 2 in units of R squared.
# Every sample-size figure below rests on this, and it is arithmetic
# rather than an estimate.
VARIANCE_R2 = 2.0
ALPHA = 0.05
POWER = 0.80


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _ppf(p: float) -> float:
    low, high = -10.0, 10.0
    for _ in range(200):
        mid = (low + high) / 2.0
        if _phi(mid) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def trades_to_validate(delta_r: float) -> int:
    """Trades needed to show an expectancy difference of `delta_r`.

    Two-sample, equal allocation, normal approximation:
    `n per arm = 2 * (z_alpha + z_beta)^2 * sigma^2 / delta^2`.
    """
    z = _ppf(1.0 - ALPHA) + _ppf(POWER)
    return math.ceil(2.0 * z * z * VARIANCE_R2 / (delta_r * delta_r))


class Dimension(NamedTuple):
    """One axis of the regime state vector."""

    name: str
    definition: str
    inputs: str
    availability: Availability
    detection_lag: str
    """**The field that decides whether a dimension is usable at all.** A
    regime measured on a trailing window is known only after the window
    closes, so a dimension whose lag exceeds the holding period labels a
    trade after it is over."""

    aurum_can_compute_today: bool
    note: str


DIMENSIONS: tuple[Dimension, ...] = (
    Dimension(
        name="VOLATILITY",
        definition=(
            "trailing root-mean-square of one-bar returns over a stated "
            "window, split at its own median"
        ),
        inputs="minute bars on the traded instrument",
        availability="HELD",
        detection_lag="one window; M109 used 1,440 minutes",
        aurum_can_compute_today=True,
        note=(
            "the ONE dimension Aurum has already computed and the only one "
            "with a consistent sign across instruments (M109: HIGH alive, "
            "LOW dead, 4 of 4) -- suggestive at p=0.1250, not certified"
        ),
    ),
    Dimension(
        name="TREND",
        definition="trailing lag-1 autocorrelation of one-bar returns",
        inputs="minute bars on the traded instrument",
        availability="HELD",
        detection_lag="one window; M109 used 1,440 minutes",
        aurum_can_compute_today=True,
        note=(
            "computed by M109 and it splits 2-2 across four instruments. "
            "Computable does not mean informative"
        ),
    ),
    Dimension(
        name="CORRELATION",
        definition=(
            "trailing cross-instrument correlation, or a risk-on/risk-off "
            "composite across asset classes"
        ),
        inputs="synchronised bars across at least two asset classes",
        availability="HELD",
        detection_lag="one window",
        aurum_can_compute_today=True,
        note=(
            "M109's CROSS_ASSET split is this dimension; 3 of 4 agree on OFF, p=0.6250"
        ),
    ),
    Dimension(
        name="LIQUIDITY",
        definition="bid-ask spread, depth, or realised transaction cost",
        inputs="bid/ask quotes or an order book",
        availability="MISSING",
        detection_lag="immediate, if the data existed",
        aurum_can_compute_today=False,
        note=(
            "**The gap that matters most.** `HistoricalBar` has no bid/ask "
            "field -- the marketdata README records this as open item B-03 "
            "-- so Aurum cannot measure a spread, cannot measure a "
            "liquidity regime, and cannot measure the round-trip cost that "
            "P800 found decides the whole programme's sign"
        ),
    ),
    Dimension(
        name="MACRO",
        definition=(
            "scheduled release calendar, and the SURPRISE at each release: "
            "standardised actual minus consensus"
        ),
        inputs="an economic calendar with consensus AND actual values",
        availability="PARTIAL",
        detection_lag="zero for the calendar; at the release for the surprise",
        aurum_can_compute_today=False,
        note=(
            "the CALENDAR is held -- M108 used 1,859 08:30 ET releases. The "
            "SURPRISE is not: `diffusion.models` defines the field and M108's "
            "reaction records carry no surprise value, which is why it could "
            "only measure ABSOLUTE moves and found signed excess near zero"
        ),
    ),
    Dimension(
        name="SESSION",
        definition="time of day relative to the exchange session",
        inputs="a session calendar with holidays and DST",
        availability="MISSING",
        detection_lag="zero",
        aurum_can_compute_today=False,
        note=(
            "the marketdata README is explicit: sessions and DST are NOT "
            "implemented, docs/07 does not exist, and M108 separately "
            "measured that the calendar's own UTC offset CHANGED between "
            "2025-09-17 and 2025-12-04. Clock-time regimes are currently "
            "built on a clock the repository has caught moving"
        ),
    ),
)


class DataGap(NamedTuple):
    name: str
    availability: Availability
    what_it_would_unlock: str
    payout_impact: str
    measured_basis: str
    rank: int


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    regimes = json.loads((OUT / "regimes.json").read_text(encoding="utf-8"))
    census = json.loads((OUT / "census.json").read_text(encoding="utf-8"))
    firms = json.loads((EV / "p800" / "firms.json").read_text(encoding="utf-8"))
    result: dict[str, object] = {}

    print("=" * 92)
    print("P801 PHASE 4 - THE REGIME STATE VECTOR (DESIGN ONLY)")
    print("=" * 92)
    print("  Six dimensions, each with a measurable definition, its inputs,")
    print("  and the LAG at which it can actually be known.")
    print()
    print(f"{'dimension':<14}{'available':<10}{'today?':<9}{'lag'}")
    print("-" * 92)
    for dim in DIMENSIONS:
        print(
            f"{dim.name:<14}{dim.availability:<10}"
            f"{('yes' if dim.aurum_can_compute_today else 'NO'):<9}"
            f"{dim.detection_lag}"
        )
    print()
    for dim in DIMENSIONS:
        print(f"  {dim.name}")
        print(f"      define  {dim.definition}")
        print(f"      inputs  {dim.inputs}")
        print(f"      note    {dim.note}")
        print()
    computable = [d for d in DIMENSIONS if d.aurum_can_compute_today]
    print(
        f"  COMPUTABLE TODAY: {len(computable)} of {len(DIMENSIONS)} - "
        f"{', '.join(d.name for d in computable)}"
    )
    print()
    print("  So the honest state vector Aurum could emit tomorrow has THREE")
    print("  axes, not six. An example reading would be")
    print("      VOLATILITY=HIGH | TREND=MEAN_REVERTING | CROSS_ASSET=OFF")
    print("  and of those three, one has a consistent sign across")
    print("  instruments, one splits 2-2, and one splits 3-1. The vector is")
    print("  emittable. Its informativeness is a separate question and this")
    print("  milestone's sign test could not answer it either way.")
    result["phase4_state_vector"] = {
        "dimensions": [d._asdict() for d in DIMENSIONS],
        "computable_today": [d.name for d in computable],
        "emittable_axes": len(computable),
    }

    print("=" * 92)
    print("P801 PHASE 5 - THE SIMILARITY ENGINE, AND WHAT WOULD VALIDATE IT")
    print("=" * 92)
    print("  METHOD. A regime state is a point; similarity is a distance.")
    print("  The design below is deliberately the simplest thing that could")
    print("  meet the bar, because a richer one is harder to validate and")
    print("  the validation is what binds.")
    print()
    print("    * Represent each dimension as a z-score against its own")
    print("      trailing distribution, NOT its full-sample distribution --")
    print("      a full-sample z uses the future to label the past.")
    print("    * Similarity = 1 - (normalised Euclidean distance) over the")
    print("      dimensions that have a DOCUMENTED claim for that edge, and")
    print("      over no others.")
    print("    * Emit UNKNOWN, not 0.50, when an edge has no documented")
    print("      claim on any computable dimension. A midpoint score is a")
    print("      claim; the absence of evidence is not.")
    print()
    print("  FEATURES TO EXCLUDE, and each exclusion has a reason:")
    print("    * ANY feature derived from the traded instrument's FUTURE,")
    print("      including full-sample normalisation.")
    print("    * The TREND dimension, until something other than a 2-2 split")
    print("      supports it.")
    print("    * SESSION, until the calendar stops moving: M108 measured the")
    print("      UTC offset change between 2025-09-17 and 2025-12-04.")
    print("    * Anything with a detection lag longer than the holding")
    print("      period -- a label that arrives after the trade closes is")
    print("      not a filter, it is a post-mortem.")
    print()
    print("  HOW MUCH HISTORY. This is the number that sizes the project.")
    print("  Validating the filter means showing its IN-REGIME expectancy")
    print("  differs from the unconditional one by enough to clear the")
    print("  breakeven concentration this milestone measured.")
    print()
    accuracy = regimes["accuracy_requirement"]
    print(
        f"{'base R':>8}{'keep':>7}{'breakeven c/s':>15}{'delta to detect':>17}"
        f"{'trades in regime':>19}{'total trades':>15}"
    )
    print("-" * 92)
    history: list[dict[str, object]] = []
    for label, block in accuracy.items():
        selectivity = float(block["selectivity"])
        breakeven = block["breakeven_concentration"]
        base = 0.02 if "+0.02" in label else 0.05
        if breakeven is None:
            print(
                f"{base:>8.2f}{selectivity:>7.0%}{'unreachable':>15}"
                f"{'n/a':>17}{'n/a':>19}{'n/a':>15}"
            )
            history.append(
                {
                    "label": label,
                    "base_expectancy_r": base,
                    "selectivity": selectivity,
                    "breakeven_concentration": None,
                    "trades_needed_in_regime": None,
                    "total_trades": None,
                }
            )
            continue
        delta = base * (float(breakeven) - 1.0)
        in_regime = trades_to_validate(delta)
        total = math.ceil(in_regime / selectivity)
        history.append(
            {
                "label": label,
                "base_expectancy_r": base,
                "selectivity": selectivity,
                "breakeven_concentration": float(breakeven),
                "delta_to_detect_r": round(delta, 4),
                "trades_needed_in_regime": in_regime,
                "total_trades": total,
                "years_at_one_trade_per_day": round(total / 252.0, 1),
            }
        )
        print(
            f"{base:>8.2f}{selectivity:>7.0%}{float(breakeven):>15.2f}"
            f"{delta:>17.4f}{in_regime:>19,}{total:>15,}"
        )
    print()
    usable = [h for h in history if h["total_trades"] is not None]
    if usable:
        cheapest = min(usable, key=lambda h: int(str(h["total_trades"])))
        years = float(str(cheapest["years_at_one_trade_per_day"]))
        print(
            f"  CHEAPEST VALIDATION: {cheapest['total_trades']:,} trades, "
            f"which at the ONE trade"
        )
        print(f"  per day P800 found viable is {years:.1f} YEARS of history.")
        print()
        print("  That is the phase 5 answer to 'how much historical data is")
        print("  required'. It is not a data-acquisition problem that a")
        print("  vendor solves -- Aurum holds two years of minute bars on")
        print("  thirteen instruments. It is that the EFFECT BEING TESTED")
        print("  is small relative to per-trade variance, and no amount of")
        print("  resolution fixes a signal-to-noise ratio.")
        print()
        print("  THE ONE ESCAPE, and it is real. The sample-size formula")
        print("  scales with 1/delta^2, so a larger base expectancy collapses")
        print("  it quadratically. An edge at +0.20 R would need about")
        print(
            f"  {trades_to_validate(0.20 * 2.33):,} trades in regime rather than "
            f"{cheapest['trades_needed_in_regime']:,}."
        )
        print("  The route to a validatable regime filter runs through a")
        print("  BIGGER EDGE, not through better regime features.")
    result["phase5_similarity"] = {
        "method": (
            "trailing z-scores per dimension; similarity = 1 - normalised "
            "Euclidean distance over DOCUMENTED dimensions only; UNKNOWN "
            "rather than 0.50 where no documented claim exists"
        ),
        "exclusions": [
            "any full-sample normalisation (uses the future to label the past)",
            "the TREND dimension until something beats a 2-2 split",
            "SESSION until the calendar stops moving (M108 caught it moving)",
            "any feature whose detection lag exceeds the holding period",
        ],
        "history_requirement": history,
        "variance_r2": VARIANCE_R2,
        "alpha": ALPHA,
        "power": POWER,
    }

    print()
    print("=" * 92)
    print("P801 PHASE 6 - THE DAILY RANKING, AND WHAT IT MAY SAY")
    print("=" * 92)
    density = float(census["documented_density"])
    print(f"  The documented matrix is {density:.1%} dense. A daily ranking")
    print("  over eleven families would therefore have to invent about four")
    print("  scores in five, and an invented score is indistinguishable from")
    print("  a measured one once it is in a table.")
    print()
    print("  SO THE OUTPUT IS DESIGNED TO BE MOSTLY EMPTY:")
    print()
    print("      2026-09-25   VOLATILITY=HIGH | TREND=n/a | CROSS_ASSET=OFF")
    print("      ------------------------------------------------------")
    print("      Market intraday momentum        0.71   3 documented claims")
    print("      Release volatility expansion    0.64   1 documented claim")
    print("      Cross-sectional momentum        AVOID  crash state matched")
    print("      Trend following                 UNKNOWN  0 computable claims")
    print("      Currency carry                  UNKNOWN  0 computable claims")
    print("      ... 6 further families          UNKNOWN")
    print()
    print("  Two things about that mock-up are the design:")
    print("    * AVOID is a first-class verdict, because the literature's")
    print("      conditional evidence is better at avoidance than selection")
    print(
        f"      ({census['documented_hurts']} documented avoidance claims "
        f"against {census['documented_favours']} selection claims, and "
        f"{census['documented_favours_from_gao_2018']} of those"
    )
    print("      selection claims come from a single paper).")
    print("    * UNKNOWN outnumbers everything else, and that is the honest")
    print("      state rather than a defect to be engineered away.")
    result["phase6_ranking"] = {
        "documented_density": density,
        "design": "AVOID is a first-class verdict; UNKNOWN is never replaced "
        "by a midpoint score",
        "documented_favours": census["documented_favours"],
        "documented_hurts": census["documented_hurts"],
    }

    print()
    print("=" * 92)
    print("P801 PHASE 7 - EDGE x FIRM, RANKED BY FIRST PAYOUT")
    print("=" * 92)
    print("  Firm geometry is carried from P800, which priced six firms to")
    print("  first payout at a $500 fee budget and a common $1,000 payout.")
    print("  What P801 adds is the frequency screen: an edge that fires")
    print("  below the cut-off cannot resolve the barrier at ANY firm.")
    print()
    ranked = sorted(
        firms["results_common_payout_500_budget"],
        key=lambda r: -float(r["p_payout_all_attempts"]),
    )
    print(f"{'firm':<30}{'P(payout)':>11}{'attempts':>10}{'EV':>9}")
    print("-" * 92)
    for row in ranked[:4]:
        print(
            f"{(row['firm'] + ' ' + row['product'])[:29]:<30}"
            f"{float(row['p_payout_all_attempts']):>11.4f}"
            f"{int(row['attempts_that_fit']):>10}{float(row['ev']):>9,.0f}"
        )
    print()
    print(f"{'edge':<44}{'fires/90d':>11}{'futures':>9}{'signed':>8}{'deployable':>12}")
    print("-" * 92)
    cutoff = 6
    matrix: list[dict[str, object]] = []
    for edge in census["edges"]:
        fires = float(edge["firings_per_90d"])
        futures = edge["asset_classes"].lower()
        in_futures = "futures" in futures or "cme" in futures
        signed = "NO DIRECTIONAL CONTENT" not in edge["failure_modes"]
        deployable = fires >= cutoff and in_futures and signed
        matrix.append(
            {
                "edge": edge["name"],
                "firings_per_90d": fires,
                "in_futures": in_futures,
                "directional": signed,
                "deployable_at_any_firm": deployable,
                "strength_today": edge["strength_today"],
            }
        )
        print(
            f"{edge['name'][:43]:<44}{fires:>11.0f}"
            f"{('yes' if in_futures else 'NO'):>9}"
            f"{('yes' if signed else 'NO'):>8}"
            f"{('YES' if deployable else '-'):>12}"
        )
    deployable_edges = [m for m in matrix if m["deployable_at_any_firm"]]
    print()
    print(f"  DEPLOYABLE AT ANY FIRM: {len(deployable_edges)} of {len(matrix)}")
    for row in deployable_edges:
        print(f"      {row['edge']} ({row['strength_today']} today)")
    print()
    print("  The matrix is degenerate on purpose: the firm axis does not")
    print("  discriminate, because an edge that fires three times a quarter")
    print("  fails at every firm and an edge that fires sixty-four times")
    print("  works at all of them. FIRM CHOICE AND EDGE CHOICE ARE")
    print("  SEPARABLE, which is why P800 could answer the firm question")
    print("  without an edge and this milestone does not revisit it.")
    result["phase7_matrix"] = {
        "firm_ranking": ranked[:4],
        "frequency_cutoff": cutoff,
        "edges": matrix,
        "deployable": [m["edge"] for m in deployable_edges],
        "note": "firm choice and edge choice are separable",
    }

    print()
    print("=" * 92)
    print("P801 PHASE 8 - DATA AUDIT, RANKED BY PAYOUT IMPACT")
    print("=" * 92)
    gaps = (
        DataGap(
            name="Bid/ask quotes on the traded instrument",
            availability="MISSING",
            what_it_would_unlock=(
                "the round-trip cost, directly measured instead of assumed"
            ),
            payout_impact="P(payout) 0.2802 to 0.6437 across the stop range",
            measured_basis=(
                "P800 phase 8: cost decides which of fifteen stop x "
                "frequency cells is usable, and exactly one is"
            ),
            rank=1,
        ),
        DataGap(
            name="Macro consensus and actual values (the SURPRISE)",
            availability="MISSING",
            what_it_would_unlock=("a DIRECTION for the one effect graded STRONG today"),
            payout_impact="+0.015 to +0.164 on the pass probability",
            measured_basis=(
                "P800 edges.json conversion_sensitivity. `diffusion.models` "
                "already defines the field; M108's records carry no value in "
                "it, which is why it measured absolute moves only"
            ),
            rank=2,
        ),
        DataGap(
            name="CME futures bars (MES, MNQ, M6E)",
            availability="MISSING",
            what_it_would_unlock=(
                "testing any edge on the instrument actually traded, rather "
                "than on a spot proxy"
            ),
            payout_impact="UNQUANTIFIED - no measurement supports a figure",
            measured_basis=(
                "every P800 and P801 number about MES rests on a STATED "
                "round-trip cost, index level and daily range, not on bars"
            ),
            rank=3,
        ),
        DataGap(
            name="A session and holiday calendar with DST",
            availability="MISSING",
            what_it_would_unlock="the SESSION regime dimension",
            payout_impact=(
                "UNQUANTIFIED, and lower than it looks: session regimes "
                "cannot pay until the filter arithmetic does"
            ),
            measured_basis=(
                "marketdata README: not implemented, docs/07 absent; M108 "
                "measured the calendar's UTC offset CHANGING mid-study"
            ),
            rank=4,
        ),
        DataGap(
            name="LSE minute bars, 13 instruments, 2 years",
            availability="HELD",
            what_it_would_unlock="everything M105-M109 already did",
            payout_impact="already spent",
            measured_basis=(
                "the LSE adapter is live against "
                "api.londonstrategicedge.com/vault; the marketdata README's "
                "'adapter-boundary-only' status text is STALE"
            ),
            rank=5,
        ),
        DataGap(
            name="Options chains and implied volatility",
            availability="MISSING",
            what_it_would_unlock=(
                "the volatility risk premium family, and a long-vol "
                "structure for the release effect"
            ),
            payout_impact=(
                "ZERO inside 90 days: no ranked firm offers listed options, "
                "so the structure cannot be traded there whatever the data"
            ),
            measured_basis="P800 phase 3: FTMO is forex/CFD, the rest are CME futures",
            rank=6,
        ),
    )
    print(f"{'rank':<6}{'dataset':<46}{'state':<10}{'payout impact'}")
    print("-" * 92)
    for gap in sorted(gaps, key=lambda g: g.rank):
        print(
            f"{gap.rank:<6}{gap.name[:45]:<46}{gap.availability:<10}{gap.payout_impact}"
        )
        print(f"      unlocks: {gap.what_it_would_unlock}")
        print(f"      basis:   {gap.measured_basis}")
    print()
    print("  THE TOP TWO ARE NOT EXOTIC. A spread and a consensus number.")
    print("  Neither is an institutional dataset, an alternative data feed")
    print("  or a vendor relationship, and both outrank every dataset that")
    print("  is one. The framework this milestone was asked to design needs")
    print("  a liquidity dimension it cannot compute and a macro dimension")
    print("  it can only half compute, and both gaps are the same two rows.")
    result["phase8_data"] = [g._asdict() for g in gaps]

    print()
    print("=" * 92)
    print("P801 PHASE 9 - THE SIX QUESTIONS")
    print("=" * 92)
    answers = {
        "1_edge_family": (
            "NONE on regime grounds. The one family graded STRONG today is "
            "Aurum's own release-volatility effect and it has no direction. "
            "The one family that clears the frequency screen and is "
            "directional and exists in futures is INTRADAY MOMENTUM, graded "
            "WEAK, never tested here. Trade it as P800 specified -- as a "
            "risk process with an assumed edge of ZERO -- not because a "
            "regime says so"
        ),
        "2_market": (
            "MES, the CME Micro E-mini S&P 500, one trade a day, 20-point "
            "stop, 3 contracts. Unchanged from P800 and unaffected by "
            "anything measured here"
        ),
        "3_prop_firm": (
            "FundedNext Futures Rapid Pro 50K. Unchanged from P800: firm "
            "choice and edge choice are separable, and the firm question "
            "was already answered without an edge"
        ),
        "4_environment_to_monitor": (
            "VOLATILITY, and only volatility. It is the one dimension Aurum "
            "can compute today whose sign is consistent across instruments "
            "(M109: HIGH alive, LOW dead, 4 of 4). Monitor it as a LOG, not "
            "as a filter: record the regime at every trade so the filter "
            "can one day be tested, and do not act on it yet"
        ),
        "5_conditions_before_a_trade": (
            "The pre-registered conditions are P800's and none of them is a "
            "regime: measured round-trip cost keeps cost_r under 0.027 at a "
            "20-point stop; the fee budget is intact; the session is the US "
            "cash session. A regime precondition would cost firings that "
            "the measured breakeven says it cannot repay"
        ),
        "6_conditions_that_invalidate": (
            "cost_r at or above 0.027 -> the venue is not viable at any "
            "stop this account can size. Fee budget exhausted -> stop. A "
            "funded account reached -> the plan ends. ADDED BY P801: if the "
            "volatility log ever shows the in-regime expectancy differing "
            "by enough to clear the breakeven concentration, revisit -- and "
            "the sample size to establish that is stated in phase 5"
        ),
    }
    for key, value in answers.items():
        print(f"  {key}:")
        print(f"      {value}")
        print()
    print("  THE SINGLE RECOMMENDATION.")
    print("  Deploy P800's plan unchanged, and add one thing that costs")
    print("  nothing: LOG THE VOLATILITY REGIME AT EVERY TRADE. That is the")
    print("  only action in this milestone that both fits the 90-day window")
    print("  and moves the regime question forward, because the reason")
    print("  Aurum cannot answer it is not missing architecture -- it is")
    print("  missing labelled trades, and trading is how they are made.")
    result["phase9_answers"] = answers
    result["recommendation"] = (
        "deploy P800's plan unchanged; log the volatility regime at every "
        "trade; do not filter on it until the sample clears the breakeven"
    )

    path = OUT / "framework.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
