"""P602: how many resets would it take to prove a state file works?

P601 measured a +39,309 token rediscovery ramp and marked the causal
claim UNKNOWN. This script asks the prior question: given how much that
ramp VARIES between resets, is the experiment that would settle it even
feasible?

The ramps are re-derived from the transcript rather than copied from
P601's write-up, so the variance is computed from data rather than quoted.

**Why this comes before the experiment design.** An experiment that cannot
reach significance is not a cheaper version of one that can -- it is a way
to spend the window and learn nothing, which is precisely the failure
P500 and P600 diagnosed in the edge work. Running the power calculation
first is the same discipline applied to this milestone's own proposal.

**Dependency note.** Needs no third-party package; stdlib only.
"""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "evidence" / "p602"
TRANSCRIPTS = Path("/root/.claude/projects/-home-user-AURUM-THE-ZENNIN-")

RAMP_TURNS = 40
"""Turns after a reset over which the ramp is measured. Taken from P601 so
the two milestones measure the same quantity; not re-chosen here."""

RESET_DROP = 300_000
"""A fall from above this to below RESET_FLOOR marks a context reset."""

RESET_FLOOR = 100_000

ALPHA = 0.05
POWER = 0.80


class Ramp(NamedTuple):
    reset_index: int
    start_tokens: int
    end_tokens: int
    growth: int


def contexts() -> list[int]:
    """Per-turn context sizes, in order, across every transcript present."""
    values: list[int] = []
    if not TRANSCRIPTS.is_dir():
        return values
    for path in sorted(TRANSCRIPTS.glob("*.jsonl")):
        with path.open(encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if record.get("type") != "assistant":
                    continue
                usage = record.get("message", {}).get("usage")
                if not isinstance(usage, dict):
                    continue
                values.append(
                    int(usage.get("input_tokens", 0) or 0)
                    + int(usage.get("cache_read_input_tokens", 0) or 0)
                    + int(usage.get("cache_creation_input_tokens", 0) or 0)
                )
    return values


def ramps(values: list[int]) -> list[Ramp]:
    """Growth over RAMP_TURNS following each reset."""
    points = [0] + [
        i
        for i in range(1, len(values))
        if values[i - 1] > RESET_DROP and 0 < values[i] < RESET_FLOOR
    ]
    out: list[Ramp] = []
    for start in points:
        window = [v for v in values[start : start + RAMP_TURNS * 2] if v > 0]
        if len(window) <= RAMP_TURNS:
            continue
        out.append(
            Ramp(
                reset_index=start,
                start_tokens=window[0],
                end_tokens=window[RAMP_TURNS],
                growth=window[RAMP_TURNS] - window[0],
            )
        )
    return out


def normal_ppf(p: float) -> float:
    """Inverse normal CDF by bisection."""
    if not 0.0 < p < 1.0:
        raise ValueError(f"p must lie in (0, 1), got {p}")

    def cdf(x: float) -> float:
        return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

    low, high = -40.0, 40.0
    for _ in range(200):
        mid = (low + high) / 2.0
        if cdf(mid) < p:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def per_arm(effect: float, sd: float, alpha: float, power: float) -> int:
    """Resets needed PER ARM for a two-sample comparison of means.

    Normal approximation, two-sided. It understates slightly at small n
    because it ignores the t-distribution's heavier tails, so the figures
    printed are a LOWER bound on what would really be required.
    """
    if effect <= 0:
        return -1
    z_a = normal_ppf(1.0 - alpha / 2.0)
    z_b = normal_ppf(power)
    return math.ceil(2.0 * ((z_a + z_b) * sd / effect) ** 2)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    values = contexts()
    if not values:
        print("UNKNOWN - no transcript available; no variance can be computed.")
        (OUT / "power.json").write_text(
            json.dumps({"status": "UNKNOWN"}, indent=1) + "\n", encoding="utf-8"
        )
        return

    observed = ramps(values)
    growths = [r.growth for r in observed]

    print("=" * 74)
    print("THE RAMP, RE-DERIVED (not quoted from P601)")
    print("=" * 74)
    print(f"{'reset at turn':>14}{'start':>10}{'+40 turns':>12}{'growth':>10}")
    for ramp in observed:
        print(
            f"{ramp.reset_index:>14}{ramp.start_tokens:>10,}"
            f"{ramp.end_tokens:>12,}{ramp.growth:>10,}"
        )

    mean = statistics.mean(growths)
    median = statistics.median(growths)
    sd = statistics.stdev(growths)
    print()
    print(f"  resets observed (n)              {len(growths):>10}")
    print(f"  mean growth                      {mean:>10,.0f}")
    print(f"  median growth                    {median:>10,.0f}")
    print(f"  standard deviation               {sd:>10,.0f}")
    print(f"  coefficient of variation         {sd / mean:>10.2f}")
    print()
    print("  P601 reported a median of 39,309. This re-derivation is the")
    print("  same measurement on a transcript that has grown since.")

    print()
    print("=" * 74)
    print("FEASIBILITY - RESETS NEEDED TO DETECT A REDUCTION")
    print("=" * 74)
    print(f"  two-sided alpha {ALPHA}, power {POWER}, sd {sd:,.0f}")
    print()
    print(
        f"{'reduction':>11}{'effect':>11}{'per arm':>10}{'total':>9}"
        f"{'sessions*':>11}"
    )
    ladder = []
    # One session of the size measured here produced this many resets.
    resets_per_session = len(growths)
    for fraction in (0.75, 0.50, 0.33, 0.25, 0.10):
        effect = mean * fraction
        arm = per_arm(effect, sd, ALPHA, POWER)
        total = arm * 2
        ladder.append(
            {
                "reduction": fraction,
                "effect_tokens": round(effect),
                "resets_per_arm": arm,
                "resets_total": total,
                "sessions_equivalent": round(total / resets_per_session, 1),
            }
        )
        print(
            f"{fraction:>10.0%}{effect:>11,.0f}{arm:>10}{total:>9}"
            f"{total / resets_per_session:>11.1f}"
        )
    print()
    print(
        f"  * sessions the size of the one measured ({resets_per_session} "
        "resets each)"
    )
    print()
    print("  The variance is the whole story. A coefficient of variation of")
    print(f"  {sd / mean:.2f} means the ramp is nearly as variable as it is large,")
    print("  because each reset lands at a different point in a different task.")

    # What a lower-variance metric would buy.
    print()
    print("=" * 74)
    print("WHY A STANDARDISED PROBE IS WORTH THE TROUBLE")
    print("=" * 74)
    print("  If a fixed orientation task cuts the coefficient of variation,")
    print("  the required sample falls with its SQUARE:")
    print()
    print(f"{'CV':>8}{'sd':>11}{'per arm @50%':>15}{'total':>9}")
    cv_rows = []
    for cv in (sd / mean, 0.35, 0.25, 0.15):
        hypothetical_sd = mean * cv
        arm = per_arm(mean * 0.50, hypothetical_sd, ALPHA, POWER)
        cv_rows.append(
            {
                "cv": round(cv, 3),
                "sd": round(hypothetical_sd),
                "resets_per_arm": arm,
                "total": arm * 2,
            }
        )
        marker = "  <- measured" if abs(cv - sd / mean) < 1e-9 else ""
        print(f"{cv:>8.2f}{hypothetical_sd:>11,.0f}{arm:>15}{arm * 2:>9}{marker}")
    print()
    print("  The CVs below the measured one are HYPOTHETICAL. Nothing here")
    print("  establishes that a probe achieves them; that is what the pilot")
    print("  in the design document exists to find out.")

    result = {
        "caveats": {
            "n": f"{len(growths)} resets, one session, one machine",
            "normal_approximation": (
                "sample sizes use the normal approximation and ignore the "
                "t-distribution's heavier tails; they are a LOWER bound"
            ),
            "hypothetical_cvs": (
                "CVs below the measured value are illustrative, not measured"
            ),
        },
        "ramps": [r._asdict() for r in observed],
        "summary": {
            "n": len(growths),
            "mean": round(mean),
            "median": round(median),
            "sd": round(sd),
            "cv": round(sd / mean, 4),
        },
        "sample_size_ladder": ladder,
        "cv_sensitivity": cv_rows,
        "assumptions": {"alpha": ALPHA, "power": POWER, "ramp_turns": RAMP_TURNS},
    }
    path = OUT / "power.json"
    path.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    print()
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
