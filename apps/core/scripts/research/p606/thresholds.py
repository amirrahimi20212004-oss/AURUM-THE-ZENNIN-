"""P606: at what error rate does routing stop paying, and can 15 tasks see it?

Two questions the pilot design cannot be written without.

**1. How wrong may a worker be before routing is worthless?** An omission
is recoverable -- the frontier model notices a gap and reads the file
itself -- but the delegation is then pure waste on top of the read it was
meant to replace. So there is an omission rate at which the saving is
exactly cancelled, and it is computable from P605's measured economics.

**Hallucinations cannot be priced this way and the script does not
pretend otherwise.** A fabricated file path is not detected, so it costs
wrong work rather than tokens. Its threshold is set by consequence, not
by arithmetic, and the design document says so.

**2. Can a 15-task pilot detect a rare failure?** If a worker hallucinates
on 1 item in 50 and the pilot has 66 items, a clean run is weak evidence.
The rule of three gives the upper bound a zero-failure run supports, and
that bound -- not the observed zero -- is what a go decision may rest on.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p606"
P605 = ROOT / "docs" / "evidence" / "p605" / "routing.json"
TASKS = OUT / "tasks.json"

LITERAL_SHARE = 0.234
"""P605, measured: reads whose content is needed verbatim downstream."""


class Breakeven(NamedTuple):
    scenario: str
    saving_per_delegation: float
    routed_per_delegation: float
    tolerable_omission_rate: float


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p605 = json.loads(P605.read_text(encoding="utf-8"))
    tasks = json.loads(TASKS.read_text(encoding="utf-8"))

    delegatable = p605["delegatable"]["token_turns"]
    runs = p605["batching"]["runs"]
    compressible = delegatable * (1.0 - LITERAL_SHARE)

    print("=" * 76)
    print("HOW WRONG MAY A WORKER BE? (omissions only - see below for the rest)")
    print("=" * 76)
    print(f"  delegatable token-turns          {delegatable:>16,}")
    print(f"  ...of which compressible         {compressible:>16,.0f}")
    print(f"  delegations (natural runs)       {runs:>16,}")
    print()
    print("  An omission means the frontier model re-reads the file itself.")
    print("  It then pays the ORIGINAL read anyway, so the delegation becomes")
    print("  pure waste. Break-even is where the saving on delegations that")
    print("  work exactly cancels the waste on delegations that do not.")
    print()
    print(
        f"{'scenario':<34}{'saving/deleg':>14}{'waste/deleg':>13}"
        f"{'tolerable omissions':>21}"
    )

    rows: list[Breakeven] = []
    for entry in p605["sensitivity"]:
        routed = float(entry["routed_token_turns"])
        saving = compressible - routed
        saving_per = saving / runs
        routed_per = routed / runs
        # (1 - w) * saving_per = w * routed_per
        tolerable = saving_per / (saving_per + routed_per)
        label = (
            f"compression {entry['compression']:.0%}, "
            f"{entry['worker_turns_per_call']:.1f} turns/call"
        )
        rows.append(Breakeven(label, saving_per, routed_per, tolerable))
        print(
            f"{label:<34}{saving_per:>14,.0f}{routed_per:>13,.0f}" f"{tolerable:>20.1%}"
        )

    best = max(r.tolerable_omission_rate for r in rows)
    worst = min(r.tolerable_omission_rate for r in rows)
    print()
    print(f"  Omission tolerance across the whole sweep: {worst:.1%} to {best:.1%}.")
    print()
    print("  This is the surprise. Routing tolerates a LOT of omission,")
    print("  because the saving per successful delegation is several times")
    print("  the cost of a wasted one. Even in the most pessimistic scenario")
    print(f"  a worker may miss things on {worst:.0%} of delegations and routing")
    print("  still breaks even on tokens.")

    # ------------------------------------------------------------- power
    print()
    print("=" * 76)
    print("CAN THE PILOT SEE A RARE FAILURE?")
    print("=" * 76)
    items = int(tasks["summary"]["ground_truth_items"])
    task_count = int(tasks["summary"]["task_count"])
    print(f"  tasks                            {task_count:>10}")
    print(f"  gradeable ground-truth items     {items:>10}")
    print()
    print("  Rule of three: observing ZERO failures in n trials supports an")
    print("  upper 95% bound of 3/n on the true rate. A clean run does not")
    print("  show the rate is zero; it shows it is below this.")
    print()
    print(f"{'items graded':>14}{'upper 95% bound on a clean run':>34}")
    power = []
    for n in (items, 100, 200, 300, 600):
        bound = 3.0 / n
        power.append({"items": n, "upper_bound_95": round(bound, 4)})
        marker = "  <- this pilot" if n == items else ""
        print(f"{n:>14}{bound:>33.1%}{marker}")
    print()
    print(f"  So a flawless {task_count}-task run establishes only that the")
    print(f"  hallucination rate is below {3.0 / items:.1%}. That is enough to")
    print("  proceed to a wider trial. It is NOT enough to deploy routing")
    print("  anywhere a single fabricated path would be acted on unchecked.")

    result = {
        "caveats": {
            "omission_model": (
                "assumes an omission is always noticed and triggers exactly "
                "one re-read; an unnoticed omission is a silent error, not a "
                "token cost, and is not priced here"
            ),
            "hallucination": (
                "NOT priced in tokens - a fabricated answer is not detected, "
                "so its cost is wrong work and its threshold is set by "
                "consequence rather than arithmetic"
            ),
            "inputs": "P605 economics, which are modelled from measured inputs",
        },
        "omission_breakeven": [r._asdict() for r in rows],
        "omission_tolerance": {"worst": round(worst, 4), "best": round(best, 4)},
        "detection_power": {
            "pilot_items": items,
            "pilot_tasks": task_count,
            "upper_bound_on_clean_run": round(3.0 / items, 4),
            "ladder": power,
        },
    }
    path = OUT / "thresholds.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
