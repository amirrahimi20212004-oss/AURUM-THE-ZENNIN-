"""Phases 5 and 9 — the registry's gates, and the three-null ladder.

The brief asks for three nulls and says a finding survives only if all
three fail to explain it. Implementing that literally is right, and it also
produces something more useful than a verdict: **a measurement of how much
each null lets through.** The three are not interchangeable, they form a
ladder, and the ladder is the evidence that the strict one is necessary.

* **Shuffled-event** — event times drawn i.i.d. from the series. The
  platform established in M104 that this null is *wrong* for autocorrelated
  data: it destroys the clustering and the time-of-day structure along with
  the alignment, giving a null far narrower than the truth and a p far
  smaller than it should be. It is implemented here anyway, and reported
  first, because a finding that only this null rejects is a finding about
  the null. M108 measured the same bias directly: events carrying **zero**
  information, placed at a daily volatility peak, scored 5.12x to 29.72x
  against an all-hours comparison and 0.86x to 1.14x against the same clock
  time on other days.
* **Day-shift** — the same events moved by whole days onto event-free days,
  holding time of day fixed. This is `diffusion.reaction`'s null and the
  weakest one whose result means anything.
* **Regime-shift** — day shifts restricted to days in the *same* regime. The
  strictest: it removes the possibility that a persistence difference
  between regimes is really a difference between the kinds of day each
  regime happens to contain.

**A gate that cannot be reached is not a gate.** Every verdict here carries
`gate_reachable`, computed from the cell's own p-floor against the family
threshold it is judged by. When it is false, a non-significant result
carries no information at all and must not be read as evidence of absence —
which is precisely the situation the regime and tier phases are in, by
arithmetic, before any data is seen.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from aurum_core.persistence.models import (
    NullOutcome,
    PersistenceCurve,
    PersistenceError,
    PersistenceRecord,
)

PERSISTENCE_GATES: tuple[str, ...] = (
    "reaction_established",
    "survives_shuffled_null",
    "survives_day_shift_null",
    "survives_regime_shift_null",
    "gate_reachable",
)
"""Five conditions, written as a tuple rather than as prose because five
conditions in prose acquire an exception the first time one is
inconvenient. `evaluate` returns every failure rather than the first."""

NULL_LADDER: tuple[tuple[str, str, str], ...] = (
    (
        "shuffled_event",
        "survives_shuffled_null",
        "event times drawn i.i.d. from the series; destroys clustering and "
        "time-of-day structure, so it is anti-conservative by construction "
        "and reported for comparison rather than relied on",
    ),
    (
        "day_shift",
        "survives_day_shift_null",
        "the same events moved by whole days onto event-free days, holding "
        "time of day fixed",
    ),
    (
        "regime_shift",
        "survives_regime_shift_null",
        "day shifts restricted to days in the same regime, so a regime "
        "difference cannot be a difference between the kinds of day each "
        "regime contains",
    ),
)
"""`(null name, the gate it satisfies, what it does)`. The gate name is
carried here rather than derived from the null name, because deriving it
means a string transformation that silently stops matching the moment a
null is renamed."""

ASSET_CLASSES: dict[str, str] = {
    "EUR/USD": "FX",
    "USD/JPY": "FX",
    "XAU/USD": "COMMODITY",
    "GLD": "COMMODITY",
    "BTC/USD": "CRYPTO",
    "TLT": "TREASURY",
    "HYG": "CREDIT",
    "SPY": "EQUITY",
    "QQQ": "EQUITY",
}
"""Phase 8's grouping. Stated as data rather than inferred from a symbol
string, because a rule that parses tickers will one day put a gold ETF in
equities and nobody will notice."""


@dataclass(frozen=True, slots=True)
class GateResult:
    """Which gates a persistence pattern passed, and which it did not."""

    cell: str
    passed: tuple[str, ...]
    failed: tuple[str, ...]

    @property
    def is_supported(self) -> bool:
        return not self.failed


def evaluate(
    curve: PersistenceCurve,
    nulls: Sequence[NullOutcome],
    *,
    family_alpha: Decimal,
) -> GateResult:
    """Apply every gate to one cell.

    `family_alpha` must come from the caller, because only the caller knows
    how many cells the study tested — M105 was caught deriving a family size
    from the subset that had already looked promising, and
    `feature.governance` and `diffusion.governance` both take it as a
    parameter for the same reason.
    """
    if family_alpha <= 0 or family_alpha >= 1:
        raise PersistenceError(f"family_alpha must lie in (0, 1); got {family_alpha}")

    passed: list[str] = []
    failed: list[str] = []
    (passed if curve.status != "DEAD" else failed).append("reaction_established")

    by_name = {outcome.name: outcome for outcome in nulls}
    for name, gate, _description in NULL_LADDER:
        outcome = by_name.get(name)
        # A null that was never run fails its gate. Treating an absent null
        # as passed would let an unrun test count as evidence.
        (passed if outcome is not None and outcome.survived else failed).append(gate)

    (passed if curve.p_floor <= family_alpha else failed).append("gate_reachable")
    return GateResult(cell=curve.cell, passed=tuple(passed), failed=tuple(failed))


def build_record(
    curve: PersistenceCurve,
    nulls: Sequence[NullOutcome],
    *,
    family_alpha: Decimal,
    asset_class: str | None = None,
) -> PersistenceRecord:
    """A registry entry, with its evidence written out rather than implied."""
    result = evaluate(curve, nulls, family_alpha=family_alpha)
    reachable = curve.p_floor <= family_alpha
    survived_all = all(
        any(o.name == name and o.survived for o in nulls)
        for name, _gate, _description in NULL_LADDER
    )

    if not reachable:
        evidence = (
            f"{curve.cell}: {curve.status} on {curve.control_days} control "
            f"days, p-floor {curve.p_floor} above the family threshold "
            f"{family_alpha}. THE GATE IS UNREACHABLE: this cell could not "
            "have produced a significant result at this family size however "
            "real the effect, so a negative here is not evidence of absence. "
            f"{curve.notes}"
        )
    elif survived_all:
        evidence = (
            f"{curve.cell}: {curve.status}, survived all "
            f"{len(NULL_LADDER)} nulls at alpha {family_alpha} on "
            f"{curve.control_days} control days (floor {curve.p_floor}). "
            f"{curve.notes}"
        )
    else:
        beaten = [o.name for o in nulls if not o.survived]
        evidence = (
            f"{curve.cell}: {curve.status}, explained by "
            f"{', '.join(beaten) or 'an untested null'} at alpha "
            f"{family_alpha}. {curve.notes}"
        )

    return PersistenceRecord(
        cell=curve.cell,
        source=curve.source,
        instrument=curve.instrument,
        asset_class=asset_class or ASSET_CLASSES.get(curve.instrument, "UNKNOWN"),
        status=curve.status,
        half_life_minutes=curve.half_life_minutes,
        control_days=curve.control_days,
        p_floor=curve.p_floor,
        family_alpha=family_alpha,
        gate_reachable=reachable,
        nulls=tuple(nulls),
        survives_all_nulls=survived_all,
        evidence=evidence,
        failures=result.failed,
    )
