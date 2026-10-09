"""The gates a feature must pass to become ACTIVE.

Phase 9 states five conditions and one instruction: no exceptions. Five
conditions written in prose have an exception the first time one is
inconvenient, so they are a tuple here and `evaluate` returns every failure
rather than the first.

The gates are deliberately the ones the programme has already been caught
needing:

* **out-of-sample** — M105's split, after M104 found in-sample verdicts
  worthless;
* **beats baseline** — M102's rule, after a registry reported ACTIVE on
  half of it;
* **multiplicity** — M104, after a family of 52 promoted six artifacts;
* **permutation** — M104 again, after the parametric null proved wrong;
* **stability** — M105, after one instrument out of thirteen carried a
  combined z of 19.48 on its own.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

FEATURE_GATES: tuple[str, ...] = (
    "out_of_sample",
    "beats_baseline",
    "survives_multiplicity",
    "survives_permutation",
    "survives_stability",
)

STABILITY_MINIMUM = Decimal("0.6")
"""[RESEARCH DEFAULT — UNVALIDATED] Fraction of independent groups whose
effect must share the sign of the aggregate. Above a bare majority, and
disclosed as a round number. A feature that helps in three instruments and
hurts in seven is not one effect."""

PERMUTATION_ALPHA = Decimal("0.05")


@dataclass(frozen=True, slots=True)
class GateResult:
    """Which gates a feature passed, and which it did not."""

    feature_id: str
    passed: tuple[str, ...]
    failed: tuple[str, ...]

    @property
    def is_active(self) -> bool:
        return not self.failed


def evaluate(
    *,
    feature_id: str,
    tested_out_of_sample: bool,
    delta_log_loss: Decimal,
    empirical_p: Decimal | None,
    family_alpha: Decimal,
    stability: Decimal,
) -> GateResult:
    """Apply every gate. `family_alpha` is the multiplicity-corrected
    threshold for the family this feature was tested in — it must come from
    the caller, because only the caller knows how many features were tried.
    """
    passed: list[str] = []
    failed: list[str] = []

    (passed if tested_out_of_sample else failed).append("out_of_sample")
    (passed if delta_log_loss > 0 else failed).append("beats_baseline")

    if empirical_p is None:
        failed.extend(("survives_permutation", "survives_multiplicity"))
    else:
        (passed if empirical_p <= PERMUTATION_ALPHA else failed).append(
            "survives_permutation"
        )
        (passed if empirical_p <= family_alpha else failed).append(
            "survives_multiplicity"
        )

    (passed if stability >= STABILITY_MINIMUM else failed).append("survives_stability")
    return GateResult(feature_id=feature_id, passed=tuple(passed), failed=tuple(failed))
