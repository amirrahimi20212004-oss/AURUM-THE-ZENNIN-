"""P351 — does P350's positive-EV conclusion survive contact with reality?

P350 concluded that a funded-account programme is positive-EV at zero edge,
with a Minimum Viable Edge of -0.027 R. That conclusion rested on
assumptions graded `ASSUMED`, and one of them — that the firm honours
payouts — was flagged as potentially dominant and left unmodelled.

This run prices the three things P350 left out, each now backed by
documented evidence rather than assumption:

* **Firm failure.** Roughly 80 to 100 prop firms ceased operating between
  February 2024 and late 2025, reported as 13-14% of global operators, with
  documented unpaid balances (True Forex Funds ~$1.2M; The Funded Trader
  admitted $2M+ in denied payouts).
* **Payout denial** on rule technicalities, independent of trading result.
* **Consistency rules**, which gate a payout on *how* profit was earned —
  commonly capping one day at 30% of the total. P350 omitted these
  entirely, and they bite hardest on the low-frequency, high-R profile a
  barrier model prefers.

Each is swept rather than assumed, because the brief's question is not
"what is ELCE" but "which assumption decides it".
"""

from __future__ import annotations

import json
import time
from decimal import Decimal
from pathlib import Path

from aurum_core.capital import (
    AccountRules,
    TradeProfile,
    compute_elce,
    simulate_challenge,
)

OUT = Path(__file__).resolve().parents[5] / "docs/evidence/p351"
PATHS = 5000
REWARD = Decimal(2)


def log(m: str) -> None:
    print(m, flush=True)


def rules(
    name: str,
    target: str,
    *,
    trailing: bool = False,
    consistency: str | None = None,
    survival: str = "1",
    denial: str = "0",
    fee: str = "500",
    drawdown: str = "0.10",
    daily: str | None = "0.05",
    max_days: int | None = None,
) -> AccountRules:
    return AccountRules(
        name=name,
        account_size=Decimal(100000),
        fee=Decimal(fee),
        profit_target_pct=Decimal(target),
        max_drawdown_pct=Decimal(drawdown),
        daily_drawdown_pct=Decimal(daily) if daily else None,
        trailing_drawdown=trailing,
        min_trading_days=5,
        max_days=max_days,
        profit_split=Decimal("0.8"),
        consistency_cap=Decimal(consistency) if consistency else None,
        firm_annual_survival=Decimal(survival),
        payout_denial_rate=Decimal(denial),
        evidence="ASSUMED",
    )


def profile(net: str, tpd: int = 3, risk: str = "0.005") -> TradeProfile:
    return TradeProfile(
        win_rate=(Decimal(1) + Decimal(net)) / (Decimal(1) + REWARD),
        reward_risk=REWARD,
        risk_pct=Decimal(risk),
        trades_per_day=tpd,
    )


def elce_of(p1: AccountRules, p2: AccountRules, prof: TradeProfile) -> Decimal:
    return compute_elce(
        p1,
        prof,
        payout_cycle_target_pct=Decimal("0.08"),
        second_phase=p2,
        funded_trailing=True,
        paths=PATHS,
    ).elce


def main() -> int:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}
    zero = profile("0.00")

    # ------------------------------------------------ PHASE 3: geometry ---
    log("PHASE 3 — CHALLENGE GEOMETRY: which rule structures dominate?\n")
    geometry: list[dict[str, object]] = []
    log(f"{'structure':<44}{'pass':>8}{'ELCE':>12}")
    for label, kw in (
        ("baseline 8%/10% flat, 5% daily", {}),
        ("no daily limit", {"daily": None}),
        ("daily 3% instead of 5%", {"daily": "0.03"}),
        ("drawdown 12% instead of 10%", {"drawdown": "0.12"}),
        ("drawdown 6% instead of 10%", {"drawdown": "0.06"}),
        ("trailing drawdown in evaluation", {"trailing": True}),
        ("consistency cap 30%", {"consistency": "0.30"}),
        ("consistency cap 20%", {"consistency": "0.20"}),
        ("fee $1000 instead of $500", {"fee": "1000"}),
    ):
        p1 = rules("p1", "0.08", **kw)  # type: ignore[arg-type]
        p2 = rules("p2", "0.05", **kw)  # type: ignore[arg-type]
        a = simulate_challenge(p1, zero, paths=PATHS).pass_probability
        b = simulate_challenge(p2, zero, paths=PATHS, seed=99).pass_probability
        value = elce_of(p1, p2, zero)
        geometry.append(
            {
                "structure": label,
                "combined_pass": str(round(a * b, 4)),
                "elce": str(round(value, 0)),
            }
        )
        log(f"  {label:<42}{float(a*b):>8.4f}{float(value):>12,.0f}")
    result["phase3_geometry"] = geometry

    # --------------------------------------------- PHASE 4: sensitivity ---
    log("\nPHASE 4 — SENSITIVITY: which assumption decides the answer?\n")
    base_p1, base_p2 = rules("p1", "0.08"), rules("p2", "0.05")
    base = elce_of(base_p1, base_p2, zero)
    log(f"  base ELCE (P350 assumptions, zero edge): ${float(base):,.0f}\n")
    log(f"{'assumption perturbed':<40}{'value':>12}{'ELCE':>12}{'delta':>12}")
    sensitivity: list[dict[str, object]] = []
    for label, kw, prof_override in (
        ("firm annual survival", {"survival": "0.86"}, None),
        ("firm annual survival", {"survival": "0.70"}, None),
        ("firm annual survival", {"survival": "0.50"}, None),
        ("payout denial rate", {"denial": "0.10"}, None),
        ("payout denial rate", {"denial": "0.25"}, None),
        ("payout denial rate", {"denial": "0.50"}, None),
        ("consistency cap", {"consistency": "0.30"}, None),
        ("consistency cap", {"consistency": "0.20"}, None),
        ("fee doubled", {"fee": "1000"}, None),
        ("net expectancy -0.02 R", {}, profile("-0.02")),
        ("net expectancy -0.05 R", {}, profile("-0.05")),
        ("trades per day 10", {}, profile("0.00", tpd=10)),
        ("risk per trade 1%", {}, profile("0.00", risk="0.01")),
    ):
        p1 = rules("p1", "0.08", **kw)  # type: ignore[arg-type]
        p2 = rules("p2", "0.05", **kw)  # type: ignore[arg-type]
        prof = prof_override or zero
        value = elce_of(p1, p2, prof)
        shown = next(iter(kw.values())) if kw else "see label"
        sensitivity.append(
            {
                "assumption": label,
                "value": str(shown),
                "elce": str(round(value, 0)),
                "delta": str(round(value - base, 0)),
            }
        )
        log(
            f"  {label:<38}{shown!s:>12}{float(value):>12,.0f}"
            f"{float(value-base):>+12,.0f}"
        )
    result["phase4_sensitivity"] = sensitivity
    result["base_elce"] = str(round(base, 0))

    # ----------------------------- PHASE 4B: consistency-cap exposure ---
    # Phase 4 ranks the consistency cap as the dominant risk. That is only
    # half an answer: a risk the operator controls is a different object
    # from one imposed on them. This sweep asks what the cap's cost is a
    # function OF, by measuring the pass probability it removes rather
    # than the raw blocked tally (which is non-monotone — once days get
    # large enough, fewer paths survive to reach the target and be
    # refused, so the count falls while the damage rises).
    #
    # Two controls, both needed or this measures something else.
    #
    # The daily limit is switched off: at twelve trades of 1% a day it
    # would bind on its own. And the day limit is lifted from the default
    # 120 to 2,000, because a first pass at 120 produced uncapped pass
    # probabilities of 0.04 to 0.37 in the small-risk rows — those paths
    # were running out of days, not failing. A path that never reaches the
    # target cannot be refused by a concentration rule, so leaving the
    # limit in would have credited the cap with expiries.
    log("\nPHASE 4B — CONSISTENCY-CAP EXPOSURE: what is the cost a function of?\n")
    log(
        f"{'daily risk':>11}{'trades/day':>12}{'risk/trade':>12}"
        f"{'uncapped':>10}{'capped':>9}{'removed':>9}{'expired':>9}"
    )
    exposure: list[dict[str, object]] = []
    for tpd, risk in (
        (1, "0.0025"),
        (1, "0.01"),
        (1, "0.03"),
        (3, "0.0025"),
        (3, "0.005"),
        (3, "0.01"),
        (3, "0.02"),
        (6, "0.005"),
        (12, "0.0025"),
        (12, "0.01"),
        (24, "0.00125"),
    ):
        prof = profile("0.00", tpd=tpd, risk=risk)
        open_p1 = rules("p1", "0.08", daily=None, max_days=2000)
        capped_p1 = rules("p1", "0.08", daily=None, max_days=2000, consistency="0.30")
        open_run = simulate_challenge(open_p1, prof, paths=PATHS)
        free = open_run.pass_probability
        gated = simulate_challenge(capped_p1, prof, paths=PATHS).pass_probability
        daily_budget = Decimal(risk) * tpd
        # Reported so the control above can be checked rather than trusted:
        # a non-trivial expiry share means the day limit is back in play and
        # the row is measuring time, not concentration.
        expiry = Decimal(open_run.expired) / Decimal(open_run.paths)
        exposure.append(
            {
                "daily_risk_budget": str(daily_budget),
                "trades_per_day": tpd,
                "risk_per_trade": risk,
                "pass_uncapped": str(round(free, 4)),
                "pass_capped": str(round(gated, 4)),
                "pass_removed": str(round(free - gated, 4)),
                "expiry_share_uncapped": str(round(expiry, 4)),
            }
        )
        log(
            f"{float(daily_budget)*100:>10.2f}%{tpd:>12}{risk:>12}"
            f"{float(free):>10.4f}{float(gated):>9.4f}{float(free-gated):>9.4f}"
            f"{float(expiry):>9.4f}"
        )
    result["phase4b_consistency_exposure"] = exposure

    # ------------------------------------------- PHASE 5: stress test ---
    log("\nPHASE 5 — REALITY STRESS TEST\n")
    cases = {
        "bull": {
            "survival": "0.95",
            "denial": "0.05",
            "consistency": None,
            "net": "0.02",
        },
        "base": {
            "survival": "0.86",
            "denial": "0.15",
            "consistency": "0.30",
            "net": "0.00",
        },
        "bear": {
            "survival": "0.70",
            "denial": "0.30",
            "consistency": "0.20",
            "net": "-0.03",
        },
    }
    stress: list[dict[str, object]] = []
    log(
        f"{'case':<8}{'survival':>10}{'denial':>9}{'consist':>9}{'net R':>8}"
        f"{'pass':>9}{'ELCE':>12}"
    )
    for case, spec in cases.items():
        p1 = rules(
            "p1",
            "0.08",
            survival=str(spec["survival"]),
            denial=str(spec["denial"]),
            consistency=spec["consistency"],  # type: ignore[arg-type]
        )
        p2 = rules(
            "p2",
            "0.05",
            survival=str(spec["survival"]),
            denial=str(spec["denial"]),
            consistency=spec["consistency"],  # type: ignore[arg-type]
        )
        prof = profile(str(spec["net"]))
        a = simulate_challenge(p1, prof, paths=PATHS).pass_probability
        b = simulate_challenge(p2, prof, paths=PATHS, seed=99).pass_probability
        value = elce_of(p1, p2, prof)
        stress.append(
            {
                "case": case,
                **{k: str(v) for k, v in spec.items()},
                "combined_pass": str(round(a * b, 4)),
                "elce": str(round(value, 0)),
            }
        )
        log(
            f"  {case:<6}{spec['survival']!s:>10}{spec['denial']!s:>9}"
            f"{spec['consistency']!s:>9}{spec['net']!s:>8}"
            f"{float(a*b):>9.4f}{float(value):>12,.0f}"
        )
    result["phase5_stress"] = stress

    result["evidence_notes"] = [
        "Firm failure prior: ~80-100 firms ceased operating Feb 2024 to late "
        "2025, reported as 13-14% of global operators. Trade-press and "
        "industry-tracker sourced, not primary filings. Graded PARTIALLY "
        "VERIFIED.",
        "Payout denial rate: no credible denominator found. Swept rather "
        "than assumed. Graded UNVERIFIED.",
        "Consistency caps of 20-30% of total profit in one day are widely "
        "published by firms. Graded PARTIALLY VERIFIED.",
        "Phase 4B lifts the evaluation day limit to 2,000 days so that "
        "expiries are not miscredited to the consistency cap: a path that "
        "never reaches the target cannot be refused for concentration. The "
        "expiry_share_uncapped column is the control. At the default 120 "
        "days the small-risk rows expire rather than fail, which is a real "
        "constraint on sizing down but a different measurement.",
        "All rule structures remain representative shapes, not any named "
        "firm's verified current terms.",
    ]
    result["seconds"] = round(time.time() - started, 1)
    target = OUT / "reality.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
