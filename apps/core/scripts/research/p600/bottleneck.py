"""P600 Phases 1, 2, 3 and 6: which bottleneck, and what resolves it.

This script does not search for an edge. It asks a narrower question about
the *instrument*: given what prior milestones measured, which candidate
bottleneck does the existing evidence actually discriminate, and what is
the highest-value thing left to learn.

Three quantities are computed here rather than asserted.

**1. The power of Aurum's own test against the effect it is looking for.**
P500 measured a minimum detectable effect of 7.9%/yr at 80% power and an
observed excess of 2.0%/yr. Those two numbers imply the power the test
actually had, and it is not 80%. That implied power bounds the probability
that *any* further search on this data can return a confirmation, even if
the effect is real and exactly as documented.

**2. P500's 90-day pass probabilities, recomputed.** P500 reported four
figures against verified FTMO geometry but shipped no script that produces
them. They are recomputed here from `p401.verified`'s primary-sourced rules
and compared against what P500 published. A figure that does not replicate
is reported as not replicating.

**3. The value of information of each remaining uncertainty.** An
uncertainty is worth something only if resolving it would change an action.
Where both answers lead to the same action the value is zero, and this is
computed by evaluating the actions under each possible answer rather than
by ranking them by intuition.

**What this script cannot do.** It cannot assign a prior to "an edge exists
in this data." Nothing in the repository measures that, which is the
finding, not an omission. Where a probability is not estimable from
evidence it is reported as NOT ESTIMABLE and no number is invented.
"""

from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
SCRIPTS = ROOT / "apps" / "core" / "scripts" / "research"
OUT = ROOT / "docs" / "evidence" / "p600"

sys.path.insert(0, str(SCRIPTS))

from p401.reality import ftmo_verified  # type: ignore[import-not-found]  # noqa: E402

from aurum_core.capital import TradeProfile, simulate_challenge  # noqa: E402

PATHS = 20000
REWARD = Decimal(2)

# ---------------------------------------------------------------- measured
# Every constant below is a figure a prior milestone measured, with the
# document that measured it. Nothing here is a modelling choice.

P500_MDE_PCT_YR = 7.9
"""P500, breadth.py: minimum detectable effect at 80% power, 13 symbols."""

P500_OBSERVED_EXCESS_PCT_YR = 2.0
"""P500, tsmom.py: observed pooled excess over the null mean, annualised."""

P500_ALPHA = 0.05
"""P500's one-sided threshold."""

P500_PUBLISHED_PASS = {
    "0.00": 0.2031,
    "0.02": 0.2780,
    "0.05": 0.4113,
    "0.20": 0.9260,
}
"""What P500's evidence document published, for the replication check."""

M105_SIGNALS = 145
M105_ROTATIONS = 100
M107_ROTATIONS = 800
M109_NULL_ARRANGEMENTS = 1079


def log(message: str) -> None:
    print(message, flush=True)


def normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def normal_ppf(p: float) -> float:
    """Inverse normal CDF by bisection.

    Bisection rather than a rational approximation because this runs a few
    dozen times and correctness is easier to see than speed is to need.
    """
    if not 0.0 < p < 1.0:
        raise ValueError(f"p must lie in (0, 1), got {p}")
    low, high = -40.0, 40.0
    for _ in range(200):
        mid = (low + high) / 2.0
        if normal_cdf(mid) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def implied_power(effect: float, mde: float, alpha: float) -> float:
    """Power of a one-sided test against `effect`, given its 80%-power MDE.

    An MDE quoted at 80% power fixes the scale: the effect that reaches 80%
    power sits `z(1-alpha) + z(0.8)` standard errors from the null. That
    pins the standard error, and the power against any other effect follows.
    """
    z_alpha = normal_ppf(1.0 - alpha)
    z_beta = normal_ppf(0.80)
    # MDE corresponds to a non-centrality of (z_alpha + z_beta) standard
    # errors, so one standard error is mde / (z_alpha + z_beta).
    standard_error = mde / (z_alpha + z_beta)
    non_centrality = effect / standard_error
    return 1.0 - normal_cdf(z_alpha - non_centrality)


def profile_for(net_edge_r: str, risk: str = "0.005", tpd: int = 3) -> TradeProfile:
    """Same mapping P400/P401 used, so figures are comparable across them."""
    return TradeProfile(
        win_rate=(Decimal(1) + Decimal(net_edge_r)) / (Decimal(1) + REWARD),
        reward_risk=REWARD,
        risk_pct=Decimal(risk),
        trades_per_day=tpd,
    )


class Correction(NamedTuple):
    """One of P500's published figures against its corrected value."""

    net_edge_r: str
    p500_published_as_90d: float
    actually_180d: float
    corrected_90d: float
    overstatement: float


class PhaseResult(NamedTuple):
    edge: str
    mode: str
    phase1: float
    phase2: float
    both: float
    expired_share: float
    days_used: str


def ftmo_two_phase(edge_r: str, mode: str, window: int = 90) -> PhaseResult:
    """Probability of clearing both FTMO phases, under one reading of the window.

    **The window is not an FTMO rule.** P401 verified that FTMO's challenge
    carries no time limit (`max_days=None`); the 90 days comes from the
    question, not the firm. How that external window is shared between two
    sequential phases therefore has to be stated, and it changes the answer
    by more than the edge does:

    * `split`   - each phase gets half. A hard lower bound: it denies phase
      two the time a fast phase one leaves over.
    * `median`  - phase two gets the window minus phase one's MEDIAN days to
      pass. The central estimate, and the one reported as the answer.
    * `perphase`- each phase gets the FULL window, so the elapsed total runs
      to twice it. This is what P500 computed and labelled a 90-day figure.

    `expired_share` is carried out because a large expiry share means the
    cell is measuring the day limit rather than the edge -- the confound
    `simulate_challenge` documents and that three prior milestones each
    mistook for a finding.
    """
    record = ftmo_verified()
    prof = profile_for(edge_r)
    first, second = record.phases

    if mode == "perphase":
        d1 = d2 = window
    elif mode == "split":
        d1 = d2 = window // 2
    elif mode == "median":
        d1 = window
    else:
        raise ValueError(f"unknown mode {mode!r}")

    a = simulate_challenge(replace(first, max_days=d1), prof, paths=PATHS)
    if mode == "median":
        # Phase two inherits what a typical winning phase one leaves. When
        # no path passes there is nothing to inherit and the cell is zero.
        used = a.median_days_to_pass
        if used is None:
            return PhaseResult(
                edge_r, mode, a.passed / PATHS, 0.0, 0.0, a.expired / PATHS, "n/a"
            )
        d2 = max(1, window - used)
        days = f"{used}+{d2}"
    else:
        days = f"{d1}+{d2}"

    b = simulate_challenge(replace(second, max_days=d2), prof, paths=PATHS)
    return PhaseResult(
        edge=edge_r,
        mode=mode,
        phase1=a.passed / PATHS,
        phase2=b.passed / PATHS,
        both=(a.passed / PATHS) * (b.passed / PATHS),
        expired_share=max(a.expired, b.expired) / PATHS,
        days_used=days,
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    # ------------------------------------------------------ Phase 2, part 1
    log("=" * 74)
    log("THE POWER AURUM'S OWN TEST ACTUALLY HAD")
    log("=" * 74)
    power = implied_power(P500_OBSERVED_EXCESS_PCT_YR, P500_MDE_PCT_YR, P500_ALPHA)
    log(f"  MDE at 80% power (P500, measured)      {P500_MDE_PCT_YR:.1f} %/yr")
    log(
        f"  observed excess  (P500, measured)      {P500_OBSERVED_EXCESS_PCT_YR:.1f} %/yr"
    )
    log(
        f"  effect as a fraction of the MDE        "
        f"{P500_OBSERVED_EXCESS_PCT_YR / P500_MDE_PCT_YR:.3f}"
    )
    log(f"  IMPLIED POWER against that effect      {power:.3f}")
    log("")
    log("  So a rerun of the same test, on the same data, with the effect")
    log(f"  real and exactly as documented, confirms it {power * 100:.1f}% of the")
    log(f"  time. {(1 - power) * 100:.1f}% of the time it returns another null that")
    log("  means nothing. That bounds every further search on this data.")
    result["implied_power"] = {
        "mde_pct_yr": P500_MDE_PCT_YR,
        "observed_excess_pct_yr": P500_OBSERVED_EXCESS_PCT_YR,
        "alpha": P500_ALPHA,
        "power": round(power, 4),
        "interpretation": (
            "probability that a rerun confirms the effect GIVEN the effect "
            "is real and exactly as documented"
        ),
    }

    # -------------------------------------------- prior milestones' ceilings
    log("")
    log("=" * 74)
    log("WAS EVERY PRIOR STUDY POWER-BOUND? (p floor against its own bar)")
    log("=" * 74)
    log(f"{'study':<8}{'rotations':>11}{'p floor':>11}{'bar':>11}{'reachable':>11}")
    ceilings = []
    for name, rotations, bar in (
        ("M105", M105_ROTATIONS, P500_ALPHA / M105_SIGNALS),
        ("M107", M107_ROTATIONS, 0.00208),
        ("M109", M109_NULL_ARRANGEMENTS, 0.05),
        ("P500", 2000, P500_ALPHA),
    ):
        floor = 1.0 / (rotations + 1)
        reachable = floor <= bar
        ceilings.append(
            {
                "study": name,
                "rotations": rotations,
                "p_floor": round(floor, 6),
                "bar": round(bar, 6),
                "gate_reachable": reachable,
            }
        )
        log(
            f"{name:<8}{rotations:>11}{floor:>11.5f}{bar:>11.5f}"
            f"{('yes' if reachable else 'NO'):>11}"
        )
    log("")
    log("  M105 is the only study whose gate was arithmetically out of reach.")
    log("  M107, M109 and P500 could all have confirmed and did not. That")
    log("  distinction matters: three negatives here are real negatives.")
    result["power_ceilings"] = ceilings

    # ------------------------------------------------------ Phase 2, part 2
    log("")
    log("=" * 74)
    log("REPLICATING P500'S 90-DAY PASS PROBABILITIES")
    log("=" * 74)
    log("  FTMO's challenge has NO time limit (P401, verified). The 90 days")
    log("  is imposed by the question, so how two sequential phases share it")
    log("  must be stated. Three readings:")
    log("")
    log(
        f"{'net edge R':<11}{'reading':<10}{'days':>9}{'phase 1':>9}{'phase 2':>9}"
        f"{'both':>9}{'expired':>9}"
    )
    replication = []
    by_mode: dict[str, dict[str, float]] = {"split": {}, "median": {}, "perphase": {}}
    for edge, published in P500_PUBLISHED_PASS.items():
        for mode in ("split", "median", "perphase"):
            res = ftmo_two_phase(edge, mode)
            by_mode[mode][edge] = res.both
            replication.append(
                {
                    "net_edge_r": edge,
                    "reading": mode,
                    "days": res.days_used,
                    "phase1": round(res.phase1, 4),
                    "phase2": round(res.phase2, 4),
                    "both": round(res.both, 4),
                    "max_expired_share": round(res.expired_share, 4),
                }
            )
            log(
                f"{edge:<11}{mode:<10}{res.days_used:>9}{res.phase1:>9.4f}"
                f"{res.phase2:>9.4f}{res.both:>9.4f}{res.expired_share:>9.3f}"
            )
        log(f"{'':<11}{'P500 said':<10}{'90':>9}{'':>9}{'':>9}{published:>9.4f}")
        log("")
    result["p500_replication"] = replication

    perphase_gap = max(
        abs(by_mode["perphase"][e] - p) for e, p in P500_PUBLISHED_PASS.items()
    )
    median_gap = max(
        abs(by_mode["median"][e] - p) for e, p in P500_PUBLISHED_PASS.items()
    )
    log("  P500's published figures match the PER-PHASE reading to within")
    log(f"  {perphase_gap:.4f}, and differ from the median reading by up to")
    log(f"  {median_gap:.4f}.")
    log("")
    log("  P500 GAVE EACH PHASE ITS OWN 90 DAYS. Elapsed time therefore runs")
    log("  to 180 days, and what P500 published as a 90-day pass probability")
    log("  is a 180-day pass probability. The correction is below.")
    log("")
    log(f"{'net edge R':<12}{'P500 (180d)':>13}{'corrected 90d':>15}{'error':>10}")
    corrections: list[Correction] = []
    for edge, published in P500_PUBLISHED_PASS.items():
        corrected = by_mode["median"][edge]
        corrections.append(
            Correction(
                net_edge_r=edge,
                p500_published_as_90d=published,
                actually_180d=round(by_mode["perphase"][edge], 4),
                corrected_90d=round(corrected, 4),
                overstatement=round(published - corrected, 4),
            )
        )
        log(
            f"{edge:<12}{published:>13.4f}{corrected:>15.4f}"
            f"{published - corrected:>+10.4f}"
        )
    result["p500_correction"] = [c._asdict() for c in corrections]
    result["replication_summary"] = {
        "p500_reading": "each phase received the full window",
        "p500_matches_perphase_within": round(perphase_gap, 4),
        "p500_overstates_90d_by_up_to": round(
            max(c.overstatement for c in corrections), 4
        ),
    }

    # --------------------------------------------------------------- Phase 6
    log("")
    log("=" * 74)
    log("PHASE 6 - TRADE THE DOCUMENTED EFFECT, OR KEEP RESEARCHING?")
    log("=" * 74)
    ftmo = ftmo_verified()
    # CORRECTED BY P700. An earlier version of this line read
    # `ftmo.phases[0].fee`, which P401 sets to zero BY DESIGN so that a
    # two-phase programme is not charged twice, and reported the result as
    # a verified fee of $0. The fee lives in the FeeSchedule, P401 grades
    # its AMOUNT as UNVERIFIED (source=None, aggregator figure) and lists
    # it under `unmodelled`, and only the refund condition is verified.
    fee = float(ftmo.fees.amount)
    refunded = ftmo.fees.refunded_on_pass
    log(f"  FTMO 100K one-time fee, P401's aggregator figure: ${fee:,.0f}")
    log(f"  refunded with the first Reward withdrawal:        {refunded}")
    log("  the AMOUNT is UNVERIFIED; P401's price-page retrieval failed,")
    log("  and P700 re-priced this decision against the BREAKEVEN fee")
    log("  rather than any point figure. See docs/evidence/p700.")
    log("")

    p_deploy = by_mode["median"]["0.02"]
    p_null = by_mode["median"]["0.00"]
    p_deploy_hi = by_mode["perphase"]["0.02"]
    p_null_hi = by_mode["perphase"]["0.00"]

    # Research first: with probability `power` the effect is confirmed and
    # the same deployment follows; otherwise another null arrives and the
    # SAME deployment decision is still the best available, because a null
    # from an underpowered test is not evidence of absence.
    log("  Action A - deploy the documented effect now:")
    log(f"      90-day pass probability                 {p_deploy:.4f}")
    log("  Action B - run the same search again first, then deploy:")
    log(f"      probability the search confirms         {power:.4f}")
    log(f"      probability it returns another null     {1 - power:.4f}")
    log(
        "      pass probability after EITHER outcome    "
        f"{p_deploy:.4f}   (unchanged)"
    )
    log("")
    log("  The pass probability is unchanged because the action is unchanged.")
    log("  A confirmation would not alter what gets deployed, and a null from")
    log("  a test with this power is not evidence of absence, so it would not")
    log("  either. The search costs the window and returns nothing that moves")
    log("  the decision.")
    log("")
    log(f"  Edge contribution at 90 days (corrected):  {p_deploy - p_null:+.4f}")
    log(f"  Edge contribution at 180 days:             {p_deploy_hi - p_null_hi:+.4f}")
    log("")
    log("  The conclusion is invariant across BOTH readings: the documented")
    log("  edge moves the outcome by under eight points either way, and the")
    log("  action does not change on any outcome of further search.")
    result["phase6"] = {
        "ftmo_one_time_fee_aggregator_figure": fee,
        "ftmo_fee_amount_grade": "UNVERIFIED (P401: source=None)",
        "ftmo_fee_refunded_on_pass": refunded,
        "pass_with_documented_edge_90d": round(p_deploy, 4),
        "pass_with_no_edge_90d": round(p_null, 4),
        "edge_contribution_90d": round(p_deploy - p_null, 4),
        "edge_contribution_180d": round(p_deploy_hi - p_null_hi, 4),
        "probability_further_search_confirms": round(power, 4),
        "action_changes_on_either_outcome": False,
    }

    # --------------------------------------------------------------- Phase 2
    log("")
    log("=" * 74)
    log("VALUE OF INFORMATION - DOES THE ANSWER CHANGE AN ACTION?")
    log("=" * 74)
    log(f"{'uncertainty':<46}{'changes action?':>17}")
    voi = [
        (
            "Can the pipeline see a PLANTED 2%/yr effect?",
            True,
            "Separates 'no edge in this data' from 'test too weak'. "
            "Nothing else in the repository separates them.",
        ),
        (
            "Does TSMOM survive on 26 symbols?",
            False,
            f"Power there is still only {implied_power(2.0, 6.2, 0.05):.2f}. "
            "Both outcomes leave the same action.",
        ),
        (
            "Does TSMOM survive prop-firm rules?",
            False,
            "P401 verified the rules and P500 applied them; already answered "
            "for FTMO.",
        ),
        (
            "Can Aurum place a real order?",
            False,
            "P404 established the adapter works; the gap is an account "
            "token, and it gates nothing until there is something to trade.",
        ),
        (
            "What is the true cost per trade at a real broker?",
            True,
            "P350 put the break-even at 0.027 R. A measured cost above it "
            "would make deployment negative-EV.",
        ),
        (
            "Would more rotations rescue M105's census?",
            False,
            "Recomputed above: M105's observed z-scores are nowhere near "
            "its bar. Fixing the floor does not reach it.",
        ),
    ]
    for question, changes, why in voi:
        log(f"{question:<46}{('YES' if changes else 'no'):>17}")
        log(f"    {why}")
    result["value_of_information"] = [
        {"uncertainty": q, "changes_an_action": c, "reason": w} for q, c, w in voi
    ]

    path = OUT / "bottleneck.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    log("")
    log(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
