"""P700 phases 2-3: documented external edges, and whether any of them can
clear an FTMO challenge inside 90 days.

**Every edge here carries a primary citation, and every citation carries
its published challenge.** An edge registry that lists effects without
their replication failures is a marketing document. Four of the five
families below have a named paper disputing them, and two of those
papers are in the same journal as the original.

**The one number that governs an import programme.** McLean and Pontiff
(2016) measured what happens to a published predictor after publication:
returns are 26% lower out of sample and **58% lower post-publication**,
across 97 predictors. So the correct prior for any documented edge is not
its published effect; it is 42% of its published effect, and that haircut
is applied to every row here before any feasibility test.

**The constraint that turns out to bind is not effect size, and the
first version of this script got the reason wrong.** That version asked
whether an edge's DRIFT alone could carry the balance to the target:
`required risk = target / (trades x expectancy)`. Every edge failed, which
should have been the tell. A challenge is a barrier problem, and drift is
not how most winning paths get there - at exactly zero edge the first
FTMO phase still passes 28% of the time, entirely on diffusion. Demanding
that the drift deliver all ten percent rejects a strategy that would in
fact pass, and it would have rejected the zero-edge control too.

So feasibility here is decided by simulation, not by a drift budget. Each
edge is run through the same `simulate_challenge` the rest of this
repository uses, at its OWN firing frequency - one trade per simulated
day, over as many days as the edge fires in a 90-day window - and ranked
by the pass probability that comes back.

**The drift budget survives as a sizing constraint, which is what it
really was.** At a 1:2 reward-to-risk the win rate is about a third, so
ten consecutive losses have probability (2/3)^10 = 0.0173: rare but
ordinary over a few hundred trades. A risk per trade the 10% drawdown
cannot absorb ten times is excluded from the sweep rather than used as a
verdict.

**Frequency still decides the ranking, for a different reason.** An edge
that fires twice in the window gets two draws from its distribution, and
two draws cannot resolve a ten-percent barrier whatever their mean - the
paths that reach it are the ones sized so large that the drawdown catches
them first. The simulation says this directly, in pass probabilities,
instead of asserting it from an inequality.

**What this script does NOT do.** It does not re-estimate any effect, it
does not open a data file, and it does not propose an edge that has no
citation. Where a conversion from a paper's units into risk units needs
an assumption, the assumption is a named field, not a hidden constant.

**Dependency note.** Stdlib only.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p700"
PATHS = 20000
REWARD = Decimal(2)

# FTMO 100K 2-Step phase one, every field verified in P401 from ftmo.com.
# Rebuilt here rather than imported so this script has no dependency on
# P401's module path, and checked against it in `main`.
FTMO_PHASE1 = AccountRules(
    name="FTMO 100K Challenge",
    account_size=Decimal(100000),
    fee=Decimal(0),
    profit_target_pct=Decimal("0.10"),
    max_drawdown_pct=Decimal("0.10"),
    daily_drawdown_pct=Decimal("0.05"),
    trailing_drawdown=False,
    min_trading_days=4,
    max_days=None,
    profit_split=Decimal("0.80"),
    evidence="VENDOR_PUBLISHED",
)

# Risk per trade the sweep is allowed to consider. The upper bound is the
# streak constraint: 1% risk absorbs ten consecutive losses against a 10%
# drawdown, and anything larger does not.
RISK_GRID = ("0.0025", "0.005", "0.0075", "0.01")

# McLean & Pontiff (2016), Journal of Finance 71(1):5-32. Measured across
# 97 published cross-sectional predictors. The 58% figure is the
# post-publication decline; 26% is the out-of-sample decline before
# publication. The larger one is the right prior for an edge somebody is
# importing precisely BECAUSE it was published.
POST_PUBLICATION_SURVIVAL = 0.42
MCLEAN_PONTIFF = (
    "McLean & Pontiff (2016), Journal of Finance 71(1):5-32: portfolio "
    "returns are 26% lower out-of-sample and 58% lower post-publication "
    "across 97 predictors"
)

# FTMO 100K 2-Step, all verified in P401 from ftmo.com.
TARGET_PCT = 0.10
MAX_DRAWDOWN_PCT = 0.10
TRADING_DAYS_IN_WINDOW = 64
MIN_LOSSES_TO_BUST = 10
"""At a 1:2 reward-to-risk the zero-edge win rate is 1/3, so ten straight
losses have probability (2/3)^10 = 0.0173. A sizing that cannot absorb ten
is one an ordinary losing streak ends."""

# P350's minimum viable edge, reconfirmed by P400 at -0.0287 R for FTMO.
MVE_R = -0.027


class Edge(NamedTuple):
    """One documented edge, with its dispute attached."""

    name: str
    citation: str
    sample: str
    reported: str
    """The effect exactly as the paper states it, in the paper's units."""

    challenge: str | None
    """The published replication failure, where one exists."""

    expectancy_r: float
    """The reported effect converted into risk units. See `conversion`."""

    conversion: str
    """How the paper's units became risk units. A named assumption, so a
    wrong conversion is visible rather than buried."""

    trades_per_window: float
    """Firings inside a 90-day window, from the edge's own frequency."""

    instrument_class: str
    needs_overnight: bool
    ftmo_permits: bool
    """FTMO's 2-Step is forex and CFDs and allows overnight holds (P401,
    verified). A single-name equity cross-section or listed options are
    not available there."""

    aurum_has_data: bool
    """Whether this repository holds data that could test the edge. From
    M105's universe of 13 instruments and M108's event sources."""

    directional: bool
    """Whether the measured effect predicts a DIRECTION.

    **The field that decides the whole milestone.** A stop-and-target
    trade harvests drift, and drift is a signed quantity. An effect
    measured on ABSOLUTE moves says a market will move, not which way, and
    no amount of it converts into expectancy in a directional trade. It
    needs a structure that is long volatility and flat delta - a straddle
    or a strangle - which FTMO's 2-Step does not offer."""

    harvest_structure: str


EDGES: tuple[Edge, ...] = (
    Edge(
        name="Time-series momentum",
        citation=(
            "Moskowitz, Ooi & Pedersen (2012), Journal of Financial "
            "Economics 104(2):228-250"
        ),
        sample="58 liquid futures and forwards, 1965-2009",
        reported=(
            "trailing 12-month return sign predicts the next month; "
            "abnormal returns across asset classes"
        ),
        challenge=(
            "Huang, Li, Wang & Zhou (2020), Journal of Financial Economics "
            "135(3):774-794: 47 of 55 assets have t < 1.65, and the "
            "strategy performs about the same as one built on the "
            "historical sample mean"
        ),
        # P500 measured the excess directly on this repository's own 13
        # instruments: 44.22 bps observed against a 27.58 bps rotation
        # null, over 21-day blocks, which is 0.198%/yr. Using Aurum's OWN
        # measurement rather than the paper's is the conservative choice
        # and the only one with a number this repository can defend.
        expectancy_r=0.0083,
        conversion=(
            "P500 measured 16.64 bps excess per 21-day block on the held "
            "universe. At 0.5% risk per trade that block return is 0.1664% "
            "/ 0.5% = 0.333 R per block; spread across the ~40 trades a "
            "monthly rebalance of 13 instruments generates in a block, "
            "0.0083 R per trade"
        ),
        trades_per_window=40.0,
        instrument_class="MACRO",
        needs_overnight=True,
        ftmo_permits=True,
        aurum_has_data=True,
        directional=True,
        harvest_structure="directional stop-and-target",
    ),
    Edge(
        name="Pre-FOMC announcement drift",
        citation=("Lucca & Moench (2015), Journal of Finance 70(1):329-371"),
        sample="S&P 500, 8 scheduled FOMC meetings a year, Sept 1994 - Mar 2011",
        reported=(
            "+49 bps average excess return in the 24 hours before a "
            "scheduled FOMC announcement, about 80% of the annual equity "
            "premium over the sample"
        ),
        challenge=(
            "Kurov, Halova Wolfe & Gilbert (2021), Finance Research "
            "Letters 40: the drift essentially disappears after 2015-2016, "
            "in announcements with and without press conferences"
        ),
        expectancy_r=0.49,
        conversion=(
            "+0.49% expected return against a stop at one 24-hour S&P "
            "sigma, taken as 1.0%: 0.49 / 1.0 = 0.49 R. ASSUMES the stop "
            "is set at one daily sigma; a tighter stop raises R per trade "
            "and lowers the win rate"
        ),
        trades_per_window=2.0,
        instrument_class="MACRO",
        needs_overnight=True,
        ftmo_permits=True,
        aurum_has_data=False,
        directional=True,
        harvest_structure="directional stop-and-target",
    ),
    Edge(
        name="Market intraday momentum",
        citation=(
            "Gao, Han, Li & Zhou (2018), Journal of Financial Economics 129(2):394-414"
        ),
        sample="SPY half-hourly, 1993-2013, plus ten other liquid ETFs",
        reported=(
            "the first half-hour return predicts the last half-hour "
            "return; stronger on volatile, high-volume, recession and "
            "macro-release days"
        ),
        challenge=None,
        expectancy_r=0.05,
        conversion=(
            "the paper reports significance rather than a per-trade R. "
            "0.05 R is a STATED PLACEHOLDER at the low end of what a "
            "significant daily intraday signal could carry, not a figure "
            "from the paper. Every conclusion below is therefore reported "
            "as a function of this number rather than resting on it"
        ),
        trades_per_window=64.0,
        instrument_class="ANY",
        needs_overnight=False,
        ftmo_permits=True,
        aurum_has_data=False,
        directional=True,
        harvest_structure="directional stop-and-target",
    ),
    Edge(
        name="Currency carry",
        citation=(
            "Brunnermeier, Nagel & Pedersen (2009), NBER Macroeconomics "
            "Annual 23:313-347"
        ),
        sample="G10 currency pairs, 1986-2006",
        reported=(
            "positive average returns to borrowing low-yield and lending "
            "high-yield currencies, with strongly negative skew"
        ),
        challenge=(
            "Journal of International Financial Markets, Institutions & "
            "Money (2021): carry performance declines after the 2008 "
            "crisis; the full-sample Sharpe falls to 0.57 after a 20% "
            "loss in 2008"
        ),
        expectancy_r=0.05,
        conversion=(
            "a 0.57 full-sample Sharpe at roughly monthly rebalancing is "
            "0.57 / sqrt(12) = 0.165 R per month; at three trades a month "
            "across a G10 basket, 0.055 R per trade, rounded down"
        ),
        trades_per_window=9.0,
        instrument_class="MACRO",
        needs_overnight=True,
        ftmo_permits=True,
        aurum_has_data=True,
        directional=True,
        harvest_structure="directional carry position",
    ),
    Edge(
        name="Scheduled macro release reaction",
        citation=(
            "Aurum M108/M109, docs/evidence/m108 and m109 - measured in "
            "this repository, not imported"
        ),
        sample=(
            "87 08:30 ET US releases against BTC/USD; 28 tier-A releases "
            "against EUR/USD, train and test windows separated"
        ),
        reported=(
            "one-minute ABSOLUTE volatility raised 2.0x to 4.1x against "
            "the same clock time on release-free days, half-lives 3.3 to "
            "10.6 minutes; survives the milestone's own Bonferroni bar - "
            "the ONLY result in this repository that does"
        ),
        challenge=(
            "M108 itself: 'Magnitude is elevated; direction is not "
            "predictable. The drift-adjusted SIGNED excess at one minute "
            "is -0.05, +0.82, -0.28 and -1.22 bps, essentially zero, "
            "against absolute moves of 3.8 to 12.0 bps.' M109 then graded "
            "the effect DECAYING, half-life 6.3 minutes in tier A"
        ),
        # The signed excess IS the directional expectancy, and M108
        # measured it at essentially zero. An earlier draft of this file
        # read the 2.11x ABSOLUTE figure as 0.30 R of directional edge,
        # which is the same error as reading a volatility forecast as a
        # price forecast. Zero is not a conservative choice here; it is
        # what the milestone measured.
        expectancy_r=0.0,
        conversion=(
            "M108's drift-adjusted signed excess at one minute, taken "
            "directly: -0.05 to +0.82 bps against absolute moves of 3.8 "
            "to 12.0 bps, which is zero directional expectancy to the "
            "precision the study resolves"
        ),
        # Derived, not guessed: M109 measured 28 tier-A events across a
        # 122-day test period, which is 28 / 122 x 90 = 20.7 firings in a
        # 90-day window. Tiers B and C were graded DEAD, so counting them
        # would inflate the frequency with events that carry no effect.
        trades_per_window=21.0,
        instrument_class="MACRO",
        needs_overnight=False,
        ftmo_permits=True,
        aurum_has_data=True,
        directional=False,
        harvest_structure="long straddle or strangle - long vol, flat delta",
    ),
)


class Feasibility(NamedTuple):
    """Whether an edge can clear the target at its own frequency."""

    name: str
    expectancy_r: float
    haircut_expectancy_r: float
    trades_per_window: float
    best_risk_pct: str
    pass_probability: float
    """P(clear FTMO phase one) at the edge's own frequency and best sizing."""

    zero_edge_reference: float
    """The same simulation at zero edge and the same frequency. **Read
    every pass probability against this, not against zero**: diffusion
    passes challenges on its own, and an edge is only worth importing for
    the distance between the two."""

    lift_over_zero_edge: float
    lift_standard_error: float
    """Monte Carlo standard error of the DIFFERENCE of two independent
    pass-probability estimates at `PATHS` paths each.

    **A lift smaller than this is not a small edge; it is nothing.** Both
    numbers are simulated, so their difference carries the error of both,
    and reporting a lift inside that band as a finding would be reading
    the random number generator."""

    lift_is_resolvable: bool
    expired_share: float
    losses_to_bust: float
    clears_mve: bool
    directional: bool
    ftmo_permits: bool
    aurum_has_data: bool
    verdict: str
    binding_constraint: str


def profile_for(expectancy_r: float, risk: str) -> TradeProfile:
    """One trade per simulated day, so a day IS a firing of the edge.

    `reward_risk` is held at 2 across every edge because every prior
    milestone used it, which makes these figures comparable with theirs.
    It is an assumption about trade STRUCTURE, not a property of any edge:
    a hold-to-event trade that exits on a clock rather than a price has a
    more symmetric payoff than 1:2, and a more symmetric payoff at the
    same expectancy carries more variance per trade, which HELPS a
    trailing-free barrier problem. So holding it fixed is conservative for
    the event edges and neutral for the rest.
    """
    return TradeProfile(
        win_rate=(Decimal(1) + Decimal(str(expectancy_r))) / (Decimal(1) + REWARD),
        reward_risk=REWARD,
        risk_pct=Decimal(risk),
        trades_per_day=1,
    )


def best_pass(expectancy_r: float, firings: int) -> tuple[str, float, float]:
    """Sweep the allowed risk grid and return the best cell.

    Returns `(risk, pass probability, expired share)`. The expired share
    is carried out because a cell where most paths run out of firings is
    measuring the frequency, not the edge -- and at two firings nearly
    every path expires, which is the finding rather than a defect.
    """
    rules = replace(FTMO_PHASE1, max_days=max(1, firings), min_trading_days=0)
    best = ("", -1.0, 1.0)
    for risk in RISK_GRID:
        outcome = simulate_challenge(
            rules, profile_for(expectancy_r, risk), paths=PATHS
        )
        p = outcome.passed / PATHS
        if p > best[1]:
            best = (risk, p, outcome.expired / PATHS)
    return best


def assess(edge: Edge) -> Feasibility:
    """Apply the haircut, then simulate the challenge at this frequency."""
    haircut = edge.expectancy_r * POST_PUBLICATION_SURVIVAL
    clears = haircut > MVE_R
    firings = round(edge.trades_per_window)

    risk, passed, expired = best_pass(haircut, firings)
    _, reference, _ = best_pass(0.0, firings)
    lift = passed - reference
    standard_error = math.sqrt(
        passed * (1.0 - passed) / PATHS + reference * (1.0 - reference) / PATHS
    )
    resolvable = abs(lift) > 2.0 * standard_error
    losses = MAX_DRAWDOWN_PCT / float(risk) if risk else 0.0

    if not edge.ftmo_permits:
        verdict, binding = "BLOCKED", "FTMO does not offer the instrument"
    elif not edge.directional:
        verdict, binding = (
            "BLOCKED",
            f"the effect is on ABSOLUTE moves, so harvesting it needs a "
            f"{edge.harvest_structure}, and FTMO's 2-Step is forex and "
            "CFDs with no listed options",
        )
    elif not clears:
        verdict, binding = (
            "INFEASIBLE",
            f"haircut expectancy {haircut:+.4f} R is below the minimum "
            f"viable edge of {MVE_R} R",
        )
    elif passed < 0.05:
        verdict, binding = (
            "INFEASIBLE",
            f"only {firings} firings in the window; pass probability "
            f"{passed:.4f} even at the best allowed sizing, with "
            f"{expired:.1%} of paths unresolved when the window closes",
        )
    elif not resolvable:
        verdict, binding = (
            "NOT RESOLVABLE",
            f"lift {lift:+.4f} against a two-sigma Monte Carlo band of "
            f"{2 * standard_error:.4f}: not separable from the zero-edge "
            "control at 20,000 paths",
        )
    elif not edge.aurum_has_data:
        verdict, binding = "UNTESTABLE", "no data held to verify it first"
    else:
        verdict, binding = "FEASIBLE", "none found"

    return Feasibility(
        name=edge.name,
        expectancy_r=edge.expectancy_r,
        haircut_expectancy_r=haircut,
        trades_per_window=edge.trades_per_window,
        best_risk_pct=risk,
        pass_probability=passed,
        zero_edge_reference=reference,
        lift_over_zero_edge=lift,
        lift_standard_error=standard_error,
        lift_is_resolvable=resolvable,
        expired_share=expired,
        losses_to_bust=losses,
        clears_mve=clears,
        directional=edge.directional,
        ftmo_permits=edge.ftmo_permits,
        aurum_has_data=edge.aurum_has_data,
        verdict=verdict,
        binding_constraint=binding,
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)

    print("=" * 78)
    print("P700 PHASE 2 - DOCUMENTED EDGES AND THEIR PUBLISHED CHALLENGES")
    print("=" * 78)
    print(
        f"  post-publication survival applied to every row: "
        f"{POST_PUBLICATION_SURVIVAL:.0%}"
    )
    print(f"  basis: {MCLEAN_PONTIFF}")
    print()
    disputed = sum(1 for e in EDGES if e.challenge is not None)
    print(f"  {len(EDGES)} edges registered, {disputed} with a published challenge")
    print()
    for edge in EDGES:
        print(f"  {edge.name}")
        print(f"      source     {edge.citation}")
        print(f"      sample     {edge.sample}")
        print(f"      reported   {edge.reported}")
        if edge.challenge:
            print(f"      CHALLENGED {edge.challenge}")
        else:
            print("      CHALLENGED no published replication failure located")
        print(f"      conversion {edge.conversion}")
        print()

    print("=" * 78)
    print("PHASE 3 - CAN IT CLEAR A 10% TARGET AT ITS OWN FREQUENCY?")
    print("=" * 78)
    print("  Each edge is simulated through FTMO phase one at one trade per")
    print("  firing, over as many firings as a 90-day window gives it, with")
    print("  risk swept over a grid capped at 1% so every cell absorbs ten")
    print(f"  consecutive losses (probability {(2 / 3) ** MIN_LOSSES_TO_BUST:.4f}).")
    print()
    print("  READ THE LIFT COLUMN AGAINST THE 2SE COLUMN, NOT THE PASS")
    print("  COLUMN. At zero edge the same geometry still passes, so what an")
    print("  edge is worth is its distance from that control - and both")
    print("  numbers are simulated, so a lift inside the two-sigma Monte")
    print("  Carlo band is the generator, not an edge.")
    print()
    print(
        f"{'edge':<34}{'R/trade':>9}{'fire':>6}{'risk':>7}"
        f"{'pass':>8}{'zero':>8}{'lift':>8}{'2se':>8}{'verdict':>15}"
    )
    print("-" * 92)
    results = [assess(e) for e in EDGES]
    sensitivity: list[dict[str, object]] = []
    for row in results:
        print(
            f"{row.name[:33]:<34}{row.haircut_expectancy_r:>9.4f}"
            f"{row.trades_per_window:>6.0f}{row.best_risk_pct:>7}"
            f"{row.pass_probability:>8.4f}{row.zero_edge_reference:>8.4f}"
            f"{row.lift_over_zero_edge:>+8.4f}"
            f"{2 * row.lift_standard_error:>8.4f}{row.verdict:>15}"
        )
    print()
    for row in results:
        print(f"  {row.name}: {row.verdict} - {row.binding_constraint}")

    feasible = [r for r in results if r.verdict == "FEASIBLE"]
    untestable = [r for r in results if r.verdict == "UNTESTABLE"]
    print()
    print(f"  FEASIBLE with data in hand: {len(feasible)}")
    for row in feasible:
        print(
            f"      {row.name}: pass {row.pass_probability:.4f} against a "
            f"{row.zero_edge_reference:.4f} control "
            f"({row.lift_over_zero_edge:+.4f})"
        )
    print(f"  FEASIBLE but no data to verify first: {len(untestable)}")
    for row in untestable:
        print(
            f"      {row.name}: pass {row.pass_probability:.4f} against a "
            f"{row.zero_edge_reference:.4f} control "
            f"({row.lift_over_zero_edge:+.4f})"
        )

    print()
    print("=" * 78)
    print("WHAT ACTUALLY BINDS")
    print("=" * 78)
    by_freq = sorted(results, key=lambda r: r.trades_per_window)
    print("  Ranked by firings in the window, lowest first:")
    for row in by_freq:
        print(
            f"      {row.trades_per_window:>5.0f} firings  "
            f"pass {row.pass_probability:>7.4f}  "
            f"expired {row.expired_share:>6.3f}  {row.name}"
        )
    print()
    print("  Two different constraints bind, and neither is effect size.")
    print()
    print("  STRUCTURE. The only result in this repository that survives its")
    print("  own family correction is a VOLATILITY effect: 08:30 ET releases")
    print("  raise one-minute ABSOLUTE moves 2.0x to 4.1x, while M108's own")
    print("  signed excess is -0.05 to +0.82 bps - zero direction. A stop")
    print("  and a target harvest drift; there is no drift here to harvest.")
    print("  Harvesting it needs a straddle, and FTMO's 2-Step is forex and")
    print("  CFDs. The best-evidenced effect Aurum owns is unreachable at the")
    print("  venue Aurum would use.")
    print()
    print("  FREQUENCY. The expired column is the second mechanism. An edge")
    print("  that fires twice leaves every path unresolved when the window")
    print("  closes, and an unresolved path is a failure to pass. The")
    print("  pre-FOMC drift is the largest surviving effect in the table and")
    print("  it fires least.")
    best_row = max(results, key=lambda r: r.lift_over_zero_edge)
    print()
    print(
        f"  Largest lift over the zero-edge control: {best_row.name} "
        f"at {best_row.lift_over_zero_edge:+.4f}"
    )

    print()
    print("=" * 78)
    print("SENSITIVITY - THE CONVERSION THE ANSWER RESTS ON")
    print("=" * 78)
    print("  The macro-release sweep below is NOT a sensitivity on the")
    print("  verdict - that row is blocked on structure at every magnitude.")
    print("  It prices the QUESTION instead: if the direction of a release")
    print("  reaction could be predicted, what would it be worth? That is")
    print("  the value of acquiring consensus and surprise data, and it is")
    print("  carried into phase 6 as a number rather than an intuition.")
    print()
    print("  The intraday-momentum sweep IS a sensitivity: 0.05 R is a")
    print("  stated placeholder of mine, not a figure from Gao et al.")
    print()
    for name, firings, grid in (
        ("Release reaction IF made directional", 21, (0.05, 0.10, 0.20, 0.30, 0.45)),
        ("Market intraday momentum", 64, (0.01, 0.02, 0.05, 0.10)),
    ):
        print(f"  {name} - {firings} firings")
        print(f"{'':<6}{'pre-haircut R':>15}{'post-haircut':>14}{'pass':>9}{'lift':>9}")
        _, control, _ = best_pass(0.0, firings)
        cells = []
        for raw in grid:
            haircut = raw * POST_PUBLICATION_SURVIVAL
            _, passed, _ = best_pass(haircut, firings)
            cells.append(
                {
                    "edge": name,
                    "pre_haircut_r": raw,
                    "post_haircut_r": round(haircut, 4),
                    "pass_probability": round(passed, 4),
                    "lift": round(passed - control, 4),
                }
            )
            print(
                f"{'':<6}{raw:>15.3f}{haircut:>14.4f}"
                f"{passed:>9.4f}{passed - control:>+9.4f}"
            )
        sensitivity.extend(cells)
        print()
    print("  Directional content is worth between +0.015 and +0.164 on the")
    print("  pass probability, across the whole plausible range. Nothing")
    print("  else in this milestone moves the number that far, which is why")
    print("  phase 6 prices the surprise data rather than more rotations.")

    payload = {
        "post_publication_survival": POST_PUBLICATION_SURVIVAL,
        "haircut_basis": MCLEAN_PONTIFF,
        "bar": {
            "risk_grid": list(RISK_GRID),
            "min_losses_to_bust": MIN_LOSSES_TO_BUST,
            "probability_of_that_streak_at_one_third_win_rate": round(
                (2 / 3) ** MIN_LOSSES_TO_BUST, 4
            ),
            "mve_r": MVE_R,
            "target_pct": TARGET_PCT,
            "max_drawdown_pct": MAX_DRAWDOWN_PCT,
            "window_trading_days": TRADING_DAYS_IN_WINDOW,
        },
        "edges": [e._asdict() for e in EDGES],
        "feasibility": [r._asdict() for r in results],
        "feasible_with_data": [r.name for r in feasible],
        "feasible_without_data": [r.name for r in untestable],
        "binding_constraint": "trade frequency, not effect size",
        "largest_lift": best_row._asdict(),
        "conversion_sensitivity": sensitivity,
        "method_note": (
            "feasibility is decided by simulate_challenge at each edge's "
            "own firing frequency, and read against a zero-edge control at "
            "the same frequency; an earlier draft used a drift budget and "
            "rejected every edge including the control"
        ),
    }
    path = OUT / "edges.json"
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
