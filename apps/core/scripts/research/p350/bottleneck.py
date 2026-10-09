"""P350 Phase 0 — locate the bottleneck by pricing, not by argument.

P350 proposes that Aurum's binding constraint is capital rather than
intelligence. Both halves of that are testable here, because the repository
already contains six milestones of edge measurement and this package can
price a challenge.

The run answers three questions in order:

1. **What edge does Aurum actually have?** Counted from the evidence
   directory, not recalled.
2. **What edge does a prop programme require?** The expectancy at which
   Expected Lifetime Capital Extraction crosses zero.
3. **Which gap is binding?** The distance between them.

**Every rule structure here is ASSUMED.** They are representative shapes
drawn from how published two-phase programmes are generally constructed,
not any specific firm's verified current terms. Nothing downstream may be
read as a claim about a named firm, and the `EvidenceGrade` on every rule
set says so.
"""

from __future__ import annotations

import json
import re
import time
from decimal import Decimal
from pathlib import Path

from aurum_core.capital import (
    AccountRules,
    TradeProfile,
    compute_elce,
    minimum_viable_edge,
    simulate_challenge,
)

REPO = Path(__file__).resolve().parents[5]
OUT = REPO / "docs/evidence/p350"
PATHS = 6000


def log(message: str) -> None:
    print(message, flush=True)


def rules(name: str, target: str, *, trailing: bool = False) -> AccountRules:
    return AccountRules(
        name=name,
        account_size=Decimal(100000),
        fee=Decimal(500),
        profit_target_pct=Decimal(target),
        max_drawdown_pct=Decimal("0.10"),
        daily_drawdown_pct=Decimal("0.05"),
        trailing_drawdown=trailing,
        min_trading_days=5,
        max_days=None,
        profit_split=Decimal("0.8"),
        evidence="ASSUMED",
        notes="representative two-phase shape; not a named firm's verified terms",
    )


REWARD_RISK = Decimal(2)


def profile(net_expectancy: str, cost: str = "0") -> TradeProfile:
    """A profile whose expectancy **net of cost** is the value requested.

    The win rate is solved to absorb the cost, so raising `cost` here does
    *not* make the trader worse off — it raises the win rate to compensate.
    That is the right tool for sweeping net expectancy and the wrong one
    for asking what costs do; use `gross_profile` for that.
    """
    win_rate = (Decimal(1) + Decimal(net_expectancy) + Decimal(cost)) / (
        Decimal(1) + REWARD_RISK
    )
    return TradeProfile(
        win_rate=win_rate,
        reward_risk=REWARD_RISK,
        risk_pct=Decimal("0.005"),
        trades_per_day=3,
        cost_r=Decimal(cost),
    )


def gross_profile(gross_expectancy: str, cost: str = "0") -> TradeProfile:
    """A profile whose expectancy **before cost** is the value requested.

    Cost then subtracts from it, so net expectancy is
    `gross - cost`. **This is the one to use when asking what costs do**,
    and the distinction is written down because getting it wrong produces a
    sweep in which every row reports the same net expectancy and the cost
    appears to have no effect — a mistake made twice while building this.
    """
    win_rate = (Decimal(1) + Decimal(gross_expectancy)) / (Decimal(1) + REWARD_RISK)
    return TradeProfile(
        win_rate=win_rate,
        reward_risk=REWARD_RISK,
        risk_pct=Decimal("0.005"),
        trades_per_day=3,
        cost_r=Decimal(cost),
    )


def audit_edges() -> dict[str, object]:
    """Count what the evidence directory actually contains."""
    statuses: dict[str, int] = {}
    for path in (REPO / "docs/evidence").rglob("*.json"):
        try:
            text = path.read_text()
        except OSError:
            continue
        for match in re.findall(r'"status":\s*"([A-Z_]+)"', text):
            statuses[match] = statuses.get(match, 0) + 1
    verdicts: list[str] = []
    for milestone in ("m104", "m105", "m107", "m108", "m109"):
        for doc in (REPO / "docs/evidence" / milestone).glob("*.md"):
            for line in doc.read_text().splitlines():
                if line.startswith("> # "):
                    verdicts.append(f"{milestone}: {line[4:].strip()}")
    return {"status_counts": statuses, "headline_verdicts": verdicts}


def main() -> int:
    started = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {}

    log("P350 PHASE 0 — bottleneck by arithmetic\n")
    log("1. WHAT EDGE DOES AURUM HAVE?")
    audit = audit_edges()
    counts = audit["status_counts"]
    assert isinstance(counts, dict)
    for status in sorted(counts, key=lambda k: -counts[k])[:8]:
        log(f"   {status:<22} {counts[status]}")
    active = sum(counts.get(k, 0) for k in ("ACTIVE", "VALIDATED", "INFORMATIVE"))
    log(f"   -> ACTIVE / VALIDATED / INFORMATIVE: {active}")
    result["edge_audit"] = audit
    result["validated_edges"] = active

    log("\n2. WHAT EDGE DOES THE PROGRAMME REQUIRE?")
    phase1, phase2 = rules("phase 1", "0.08"), rules("phase 2", "0.05")
    log(f"   continuous-limit barrier ratio: {float(phase1.barrier_ratio):.4f}")

    ladder: list[dict[str, object]] = []
    for expectancy in ("-0.10", "-0.05", "-0.03", "0.00", "0.05", "0.10", "0.20"):
        prof = profile(expectancy)
        one = simulate_challenge(phase1, prof, paths=PATHS).pass_probability
        two = simulate_challenge(phase2, prof, paths=PATHS, seed=99).pass_probability
        elce = compute_elce(
            phase1,
            prof,
            payout_cycle_target_pct=Decimal("0.08"),
            second_phase=phase2,
            funded_trailing=True,
            paths=PATHS,
        )
        ladder.append(
            {
                "net_expectancy_r": expectancy,
                "phase1_pass": str(round(one, 4)),
                "phase2_pass": str(round(two, 4)),
                "combined_pass": str(round(one * two, 4)),
                "expected_attempts": str(round(elce.expected_attempts, 2)),
                "expected_fee_cost": str(round(elce.expected_fee_cost, 0)),
                "expected_payout_value": str(round(elce.expected_payout_value, 0)),
                "elce": str(round(elce.elce, 0)),
            }
        )
        log(
            f"   exp {expectancy:>6} R  ->  combined pass {float(one*two):.4f}  "
            f"ELCE ${float(elce.elce):>+10,.0f}"
        )
    result["elce_ladder"] = ladder

    breakeven, curve = minimum_viable_edge(
        phase1,
        second_phase=phase2,
        funded_trailing=True,
        reward_risk=Decimal(2),
        risk_pct=Decimal("0.005"),
        trades_per_day=3,
        payout_cycle_target_pct=Decimal("0.08"),
        paths=2000,
        steps=16,
    )
    result["minimum_viable_edge_r"] = str(breakeven) if breakeven else None
    result["elce_curve"] = [[str(e), str(v)] for e, v in curve]
    log(
        f"\n   MINIMUM VIABLE EDGE = {float(breakeven):+.4f} R per trade"
        if breakeven
        else "\n   no breakeven found"
    )

    log("\n3. WHICH GAP IS BINDING?")
    log("   At zero GROSS edge, net expectancy is just minus cost per trade.")
    log("   So the constraint is cost in units of risk = spread / stop distance.")
    costs: list[dict[str, object]] = []
    for cost in ("0.00", "0.02", "0.03", "0.05", "0.10"):
        prof = gross_profile("0.00", cost)  # gross zero; cost drives net negative
        net = prof.expectancy_r
        one = simulate_challenge(phase1, prof, paths=PATHS).pass_probability
        two = simulate_challenge(phase2, prof, paths=PATHS, seed=99).pass_probability
        elce = compute_elce(
            phase1,
            prof,
            payout_cycle_target_pct=Decimal("0.08"),
            second_phase=phase2,
            funded_trailing=True,
            paths=PATHS,
        )
        costs.append(
            {
                "cost_r": cost,
                "net_expectancy_r": str(round(net, 4)),
                "combined_pass": str(round(one * two, 4)),
                "elce": str(round(elce.elce, 0)),
            }
        )
        log(
            f"   cost {cost:>5} R -> net {float(net):>+7.3f} R -> "
            f"pass {float(one*two):.4f} -> ELCE ${float(elce.elce):>+10,.0f}"
        )
    result["cost_sensitivity"] = costs

    result["assumptions"] = [
        "All rule structures are ASSUMED representative shapes, not a named "
        "firm's verified terms.",
        "Trades are independent draws at fixed fractional risk. Real traders "
        "are not: oversizing after losses, correlated positions and rule "
        "violations under stress are unmodelled and all push the same way.",
        "Slippage beyond the stated cost_r is unmodelled.",
        "COUNTERPARTY RISK IS UNMODELLED AND MAY DOMINATE. This prices the "
        "stated rules; it does not price the firm's willingness to honour a "
        "payout, its solvency, or its right to change terms.",
    ]
    result["seconds"] = round(time.time() - started, 1)
    target = OUT / "bottleneck.json"
    target.write_text(json.dumps(result, indent=1))
    log(f"\nwrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
