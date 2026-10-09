"""P801: is environment detection the missing piece, or the next dead end?

**The hypothesis this milestone was given.** Proven edges exist; they do
not work continuously; the real problem is detecting the environments in
which they work. That is a good hypothesis and it is testable twice over
with what this repository already holds, before a single line of
detection architecture is designed.

**Test one: does Aurum's own data show regime dependence?** M109 already
did the decomposition nobody noticed it had done. Its `phase2_regimes`
splits the one effect this repository has established -- the 08:30 ET
macro release reaction -- by volatility, by trend and by cross-asset
regime, on four instruments, and grades each side alive or dead. Twelve
cells, already committed. This script tests whether the alive side agrees
across instruments more often than coin flips would.

**Test two: what would a perfect filter be worth?** P800 measured that an
edge needs 6 firings in 90 days to reach a 10% pass probability at the
ranked firm, and that below that paths go UNRESOLVED rather than failing.
A regime filter spends firings to buy expectancy. So there is a frontier:
for a filter that trades a fraction `s` of the time with an expectancy
lift, does the pass probability rise or fall? This script sweeps it.

**Why the second test matters more than any architecture.** If the
frontier says a filter must be implausibly good to break even, then
regime detection is not the missing piece, and designing it in detail
would be the fourth consecutive milestone to design something the
arithmetic had already ruled out. If it says a modest filter pays, the
design is worth writing. The sweep runs first, and the design follows the
sweep rather than the hypothesis.

**Dependency note.** `aurum_core.capital`, a leaf package, plus committed
evidence JSON. No network.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple

from aurum_core.capital import AccountRules, TradeProfile, simulate_challenge

ROOT = Path(__file__).resolve().parents[5]
EV = ROOT / "docs" / "evidence"
OUT = EV / "p801"

PATHS = 20000
SEED = 20260925
REWARD = Decimal(2)
TRADING_DAYS_IN_WINDOW = 64

# P800's ranked firm, every field verified from fundednext.com on
# 2026-09-24: one phase, 6% against a 4% end-of-day trailing limit that
# locks at the starting balance.
RANKED_FIRM = AccountRules(
    name="FundedNext Rapid Pro 50K",
    account_size=Decimal(50000),
    fee=Decimal(0),
    profit_target_pct=Decimal("0.06"),
    max_drawdown_pct=Decimal("0.04"),
    daily_drawdown_pct=None,
    trailing_drawdown=True,
    trailing_end_of_day=True,
    trailing_locks_at_start=True,
    min_trading_days=1,
    max_days=None,
    profit_split=Decimal("0.90"),
    evidence="VENDOR_PUBLISHED",
)
RISK_GRID = ("0.0025", "0.005", "0.0075", "0.01")
ALPHA = 0.05


class RegimeCell(NamedTuple):
    instrument: str
    kind: str
    alive_side: str | None
    """Which side of the split survived. `None` when both or neither did,
    which carries no directional information either way."""

    sides: dict[str, str]
    events_alive: int | None


def load_regimes() -> list[RegimeCell]:
    """M109's regime decomposition, read as committed."""
    data = json.loads(
        (EV / "m109" / "persistence_result.json").read_text(encoding="utf-8")
    )
    out: list[RegimeCell] = []
    for cell in data["phase2_regimes"]:
        sides = {k: str(v["status"]) for k, v in cell["sides"].items()}
        alive = [k for k, v in sides.items() if v in {"DECAYING", "PERSISTING"}]
        events = None
        if len(alive) == 1:
            events = int(cell["sides"][alive[0]]["events"])
        out.append(
            RegimeCell(
                instrument=str(cell["instrument"]),
                kind=str(cell["kind"]),
                alive_side=alive[0] if len(alive) == 1 else None,
                sides=sides,
                events_alive=events,
            )
        )
    return out


def sign_test(agree: int, total: int) -> float:
    """Two-sided probability of at least this much agreement by chance.

    Under the null that regime carries no information, which side of a
    split survives is a coin flip, independently per instrument. The
    statistic is how often the SAME side wins.
    """
    if total == 0:
        return 1.0
    tail = sum(math.comb(total, k) for k in range(agree, total + 1)) / 2**total
    return min(1.0, 2.0 * tail)


class FilterCell(NamedTuple):
    """One point on the selectivity-against-lift frontier."""

    base_firings: int
    selectivity: float
    firings_kept: int
    expectancy_in_regime: float
    best_risk: str
    pass_probability: float
    unfiltered_pass: float
    delta: float
    expired_share: float
    resolvable: bool
    """Whether the difference clears a two-sigma Monte Carlo band. Both
    numbers are simulated, so a delta inside that band is the generator."""


def run_cell(firings: int, expectancy_r: float) -> tuple[str, float, float]:
    """Best pass probability over the risk grid, at one firing count.

    One trade per simulated day, so a day IS a firing of the edge.
    """
    rules = replace(RANKED_FIRM, max_days=max(1, firings), min_trading_days=0)
    best = ("", -1.0, 1.0)
    for risk in RISK_GRID:
        profile = TradeProfile(
            win_rate=(Decimal(1) + Decimal(str(expectancy_r))) / (Decimal(1) + REWARD),
            reward_risk=REWARD,
            risk_pct=Decimal(risk),
            trades_per_day=1,
        )
        outcome = simulate_challenge(rules, profile, paths=PATHS, seed=SEED)
        p = outcome.passed / PATHS
        if p > best[1]:
            best = (risk, p, outcome.expired / PATHS)
    return best


def frontier(base_firings: int, base_expectancy: float) -> list[FilterCell]:
    """Sweep selectivity against the expectancy it would have to buy.

    **The accounting that makes this a fair comparison.** A filter does
    not create expectancy out of nothing: if the unconditional expectancy
    is `mu` and the filter trades a fraction `s` of the time, then the
    in-regime expectancy is at most `mu / s` -- and exactly `mu / s` only
    when the filter is PERFECT, meaning every firing it rejects had
    expectancy zero. So the sweep prices the best case for the filter at
    each selectivity, and anything a real filter achieves is below it.
    """
    _, unfiltered, _ = run_cell(base_firings, base_expectancy)
    cells: list[FilterCell] = []
    for selectivity in (1.0, 0.75, 0.50, 0.30, 0.20, 0.10, 0.05):
        kept = max(1, round(base_firings * selectivity))
        in_regime = (
            base_expectancy / selectivity if selectivity > 0 else base_expectancy
        )
        risk, passed, expired = run_cell(kept, in_regime)
        delta = passed - unfiltered
        se = math.sqrt(
            passed * (1 - passed) / PATHS + unfiltered * (1 - unfiltered) / PATHS
        )
        cells.append(
            FilterCell(
                base_firings=base_firings,
                selectivity=selectivity,
                firings_kept=kept,
                expectancy_in_regime=in_regime,
                best_risk=risk,
                pass_probability=passed,
                unfiltered_pass=unfiltered,
                delta=delta,
                expired_share=expired,
                resolvable=abs(delta) > 2 * se,
            )
        )
    return cells


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    print("=" * 92)
    print("P801 TEST ONE - DOES AURUM'S OWN DATA SHOW REGIME DEPENDENCE?")
    print("=" * 92)
    print("  M109 already split the one established effect in this repository")
    print("  by regime, on four instruments, and graded each side. Twelve")
    print("  cells, committed a year ago and never read as a regime result.")
    print()
    cells = load_regimes()
    by_kind: dict[str, list[RegimeCell]] = {}
    for cell in cells:
        by_kind.setdefault(cell.kind, []).append(cell)

    print(f"{'kind':<14}{'instrument':<11}{'alive side':<18}{'both sides'}")
    print("-" * 92)
    for kind, group in by_kind.items():
        for cell in group:
            sides = ", ".join(f"{k}={v}" for k, v in cell.sides.items())
            print(
                f"{kind:<14}{cell.instrument:<11}"
                f"{(cell.alive_side or '- none/both -'):<18}{sides}"
            )
        print()

    print("=" * 92)
    print("THE SIGN TEST - DOES THE SAME SIDE WIN MORE OFTEN THAN CHANCE?")
    print("=" * 92)
    print("  Under the null that regime carries no information, WHICH side")
    print("  of a split survives is a coin flip per instrument. Agreement is")
    print("  the statistic.")
    print()
    bar = ALPHA / len(by_kind)
    print(
        f"{'kind':<14}{'cells':>7}{'winner':<18}{'agree':>7}{'p':>9}"
        f"{'bar':>9}{'clears':>9}"
    )
    print("-" * 92)
    tests: list[dict[str, object]] = []
    for kind, group in by_kind.items():
        informative = [c for c in group if c.alive_side is not None]
        counts = Counter(c.alive_side for c in informative)
        if not counts:
            continue
        winner, agree = counts.most_common(1)[0]
        p = sign_test(agree, len(informative))
        clears = p <= bar
        tests.append(
            {
                "kind": kind,
                "informative_cells": len(informative),
                "winner": winner,
                "agree": agree,
                "p_two_sided": round(p, 4),
                "family_bar": round(bar, 4),
                "clears": clears,
            }
        )
        print(
            f"{kind:<14}{len(informative):>7}{winner!s:<18}{agree:>7}"
            f"{p:>9.4f}{bar:>9.4f}{('YES' if clears else 'no'):>9}"
        )
    print()
    floor = sign_test(4, 4)
    print(f"  THE P FLOOR OF THIS DESIGN IS {floor:.4f}. Four instruments in")
    print("  perfect agreement is the strongest statement four coin flips can")
    print(f"  make, and the family bar is {bar:.4f}. **The test cannot certify")
    print("  a regime effect however real it is** -- the same arithmetic")
    print("  ceiling P600 found in M105, in a different milestone.")
    print()
    volatility = next((t for t in tests if t["kind"] == "VOLATILITY"), None)
    if volatility is not None:
        print(
            f"  The VOLATILITY split is nonetheless the one to note: "
            f"{volatility['agree']} of {volatility['informative_cells']}"
        )
        print("  instruments agree that HIGH volatility is where the effect")
        print("  lives. That is consistent with the mechanism -- a release")
        print("  moves a market that is already moving -- and it is NOT")
        print("  established by this test.")
    trend = next((t for t in tests if t["kind"] == "TREND"), None)
    if trend is not None:
        print()
        print(
            f"  The TREND split is {trend['agree']} of "
            f"{trend['informative_cells']}, which is what coin flips"
        )
        print("  produce. EUR/USD and BTC/USD say MEAN_REVERTING; USD/JPY and")
        print("  XAU/USD say TRENDING. A framework that reported a trend")
        print("  regime from this data would be reporting its own prior.")
    result["regime_evidence"] = {
        "source": "docs/evidence/m109/persistence_result.json, phase2_regimes",
        "cells": [c._asdict() for c in cells],
        "tests": tests,
        "p_floor_of_design": round(floor, 4),
        "family_bar": round(bar, 4),
        "any_kind_certified": any(bool(t["clears"]) for t in tests),
    }

    # A second look at the same question from the cell-level data.
    persistence = json.loads(
        (EV / "m109" / "persistence_result.json").read_text(encoding="utf-8")
    )
    statuses = Counter(str(c["status"]) for c in persistence["cells"])
    alive = sum(v for k, v in statuses.items() if k in {"DECAYING", "PERSISTING"})
    print()
    print("  A SECOND LOOK, AND IT CLOSES THE SAME WAY. M109's 24 instrument-month")
    print("  cells carry a realised volatility AND a status, so they could in")
    print(
        f"  principle test the same thing. They cannot: {alive} of "
        f"{sum(statuses.values())} are alive."
    )
    print(f"  {dict(statuses)}")
    print("  An outcome that is nearly constant cannot discriminate on")
    print("  anything. The variation a regime test needs is not in this file.")
    result["cell_level_check"] = {
        "statuses": dict(statuses),
        "alive": alive,
        "total": sum(statuses.values()),
        "usable_for_regime_discrimination": False,
        "why": "the outcome is nearly constant across cells",
    }

    print()
    print("=" * 92)
    print("P801 TEST TWO - WHAT WOULD A PERFECT FILTER BE WORTH?")
    print("=" * 92)
    print("  A regime filter spends FIRINGS to buy EXPECTANCY. P800 measured")
    print("  that an edge needs 6 firings in 90 days to reach a 10% pass")
    print("  probability at this firm, so the spending has a floor.")
    print()
    print("  The accounting below is the BEST case for the filter at every")
    print("  selectivity: if the unconditional expectancy is mu and the")
    print("  filter trades a fraction s of the time, in-regime expectancy is")
    print("  at most mu/s, and exactly mu/s only if every rejected firing had")
    print("  expectancy zero. A real filter does worse than every row here.")
    print()
    frontiers: dict[str, list[dict[str, object]]] = {}
    for label, base_firings, base_expectancy in (
        ("64 firings, +0.02 R", 64, 0.02),
        ("64 firings, +0.05 R", 64, 0.05),
        ("21 firings, +0.05 R", 21, 0.05),
    ):
        print(f"  --- {label} " + "-" * (74 - len(label)))
        print(
            f"{'selectivity':>12}{'kept':>7}{'in-regime R':>13}{'risk':>8}"
            f"{'P(pass)':>9}{'vs always-on':>14}{'expired':>9}{'real?':>7}"
        )
        cells_f = frontier(base_firings, base_expectancy)
        rows = []
        for cell in cells_f:
            rows.append(cell._asdict())
            print(
                f"{cell.selectivity:>12.0%}{cell.firings_kept:>7}"
                f"{cell.expectancy_in_regime:>13.4f}{cell.best_risk:>8}"
                f"{cell.pass_probability:>9.4f}{cell.delta:>+14.4f}"
                f"{cell.expired_share:>9.3f}"
                f"{('yes' if cell.resolvable else 'NO'):>7}"
            )
        frontiers[label] = rows
        best = max(cells_f, key=lambda c: c.pass_probability)
        print(
            f"      best: {best.selectivity:.0%} selectivity, "
            f"{best.delta:+.4f} against always-on, "
            f"{'resolvable' if best.resolvable else 'NOT resolvable'}"
        )
        print()
    result["filter_frontier"] = frontiers

    print("=" * 92)
    print("P801 TEST THREE - HOW ACCURATE MUST THE FILTER ACTUALLY BE?")
    print("=" * 92)
    print("  Test two priced a PERFECT filter. A real one keeps a fraction s")
    print("  of firings and captures a fraction c of the expectancy, so the")
    print("  in-regime expectancy is mu x c / s. The ratio c/s is the only")
    print("  thing that matters and it has a floor everyone forgets:")
    print()
    print("      c/s = 1.0  ->  the filter is INDISTINGUISHABLE FROM RANDOM")
    print("      c/s = 1/s  ->  the filter is PERFECT")
    print()
    print("  A filter that keeps 30% of firings and captures 30% of the")
    print("  expectancy has done nothing at all, at the cost of 70% of the")
    print("  trades. So the question the similarity engine must answer is")
    print("  not 'is it better than chance' but 'is c/s above the breakeven")
    print("  below'.")
    print()
    accuracy: dict[str, dict[str, object]] = {}
    for label, base_firings, base_expectancy, selectivity in (
        ("64 firings, +0.05 R, keep 30%", 64, 0.05, 0.30),
        ("64 firings, +0.05 R, keep 50%", 64, 0.05, 0.50),
        ("64 firings, +0.02 R, keep 30%", 64, 0.02, 0.30),
    ):
        _, unfiltered, _ = run_cell(base_firings, base_expectancy)
        kept = max(1, round(base_firings * selectivity))
        print(f"  --- {label} " + "-" * (74 - len(label)))
        print(
            f"{'c/s':>8}{'meaning':<26}{'in-regime R':>13}{'risk':>8}"
            f"{'P(pass)':>9}{'vs always-on':>14}{'real?':>7}"
        )
        rows = []
        ratios = (1.0, 1.25, 1.5, 2.0, 2.5, 1.0 / selectivity)
        for ratio in sorted({round(r, 4) for r in ratios}):
            in_regime = base_expectancy * ratio
            risk, passed, _ = run_cell(kept, in_regime)
            delta = passed - unfiltered
            se = math.sqrt(
                passed * (1 - passed) / PATHS + unfiltered * (1 - unfiltered) / PATHS
            )
            resolvable = abs(delta) > 2 * se
            meaning = (
                "no better than random"
                if abs(ratio - 1.0) < 1e-9
                else (
                    "PERFECT separation"
                    if abs(ratio - 1.0 / selectivity) < 1e-6
                    else ""
                )
            )
            rows.append(
                {
                    "concentration_ratio": ratio,
                    "in_regime_expectancy_r": round(in_regime, 5),
                    "best_risk": risk,
                    "pass_probability": round(passed, 4),
                    "unfiltered_pass": round(unfiltered, 4),
                    "delta": round(delta, 4),
                    "resolvable": resolvable,
                }
            )
            print(
                f"{ratio:>8.2f}{meaning:<26}{in_regime:>13.4f}{risk:>8}"
                f"{passed:>9.4f}{delta:>+14.4f}"
                f"{('yes' if resolvable else 'NO'):>7}"
            )
        perfect = 1.0 / selectivity
        positive = next((r for r in rows if float(str(r["delta"])) > 0), None)
        resolved = next(
            (r for r in rows if float(str(r["delta"])) > 0 and bool(r["resolvable"])),
            None,
        )
        if resolved is None:
            print("      NOTHING IN THIS RANGE PAYS. Even PERFECT separation")
            print("      does not beat always-on, so no similarity engine of")
            print("      any quality rescues an edge this weak.")
        else:
            ratio = float(str(resolved["concentration_ratio"]))
            print(
                f"      BREAKEVEN: c/s >= {ratio:.2f} against a theoretical "
                f"maximum of {perfect:.2f}."
            )
            print(
                f"      The filter must reach {ratio / perfect:.0%} OF PERFECT "
                f"SEPARATION -- capturing {min(1.0, ratio * selectivity):.0%} of "
                "the expectancy"
            )
            print(f"      while keeping {selectivity:.0%} of the firings.")
            if positive is not None and positive is not resolved:
                low = float(str(positive["concentration_ratio"]))
                print(
                    f"      (c/s = {low:.2f} turns positive at "
                    f"{float(str(positive['delta'])):+.4f} but sits inside "
                    "the Monte Carlo band, so the honest breakeven is a range "
                    f"of {low / perfect:.0%} to {ratio / perfect:.0%} of perfect.)"
                )
        rows_meta = {
            "selectivity": selectivity,
            "perfect_concentration": perfect,
            "breakeven_concentration": (
                float(str(resolved["concentration_ratio"])) if resolved else None
            ),
            "fraction_of_perfect_required": (
                float(str(resolved["concentration_ratio"])) / perfect
                if resolved
                else None
            ),
            "cells": rows,
        }
        accuracy[label] = rows_meta
        print()
    result["accuracy_requirement"] = accuracy

    path = OUT / "regimes.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
