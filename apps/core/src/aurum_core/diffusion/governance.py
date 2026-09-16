"""What a measured lead has to survive before it is called one.

Phase 9 states the bar: nothing is `LEADING` unless it was measured out of
sample, survived permutation testing, survived multiplicity correction, and
proved stable. Those four are written here as a tuple rather than as prose,
because four conditions in prose acquire an exception the first time one is
inconvenient, and `classify` returns *every* failure rather than the first
so a near miss cannot be reported as a single fixable problem.

Two gates are added to the brief's four, both for defects this programme
has already been caught by:

* **`exceeds_contemporaneous`** — the lagged correlation must beat the
  zero-lag one. Nonsynchronous trading produces lag-one cross-correlation
  between instruments with no information flow at all, and a rotation null
  cannot remove it because the effect is genuinely in the data. This is the
  strictest available defence: a precedence weaker than the simultaneous
  relationship is a smear of that relationship, not a lead.
* **`has_lag`** — a best lag of zero is a coincidence of timing, not
  precedence, and calling it a lead would make the whole map trivially
  positive.

**Source verdicts turn on a second measurement.** A release whose market
reaction is significant is not thereby informative: the market may have
moved *before* it. `classify_source` therefore takes `pre_event_p`, the
same reaction test run at negative horizons. A source with a significant
pre-event move is `LAGGING` — it is reporting what the market already knew
— however large its post-event reaction. Without that input the leaderboard
would rank the most-anticipated releases highest, which is precisely
backwards.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal

from aurum_core.diffusion.models import (
    DiffusionError,
    DiffusionStatus,
    InformationSourceReliability,
    LeadLagResult,
)

DIFFUSION_GATES: tuple[str, ...] = (
    "out_of_sample",
    "survives_permutation",
    "survives_multiplicity",
    "survives_stability",
    "exceeds_contemporaneous",
    "has_lag",
)

PERMUTATION_ALPHA = Decimal("0.05")
"""The same 0.05 as `causal_discovery.DEFAULT_ALPHA` and
`feature.PERMUTATION_ALPHA`. A platform with several significance bars would
eventually quote whichever one passed."""

STABILITY_MINIMUM = Decimal("0.6")
"""[RESEARCH DEFAULT — UNVALIDATED] Fraction of sub-periods that must agree
on the direction. Above a bare majority, disclosed as a round number. A lead
that appears in two of five months is an episode, not a relationship."""


@dataclass(frozen=True, slots=True)
class LeadLagVerdict:
    """Which gates a measured relationship passed, and which it did not."""

    leader: str
    follower: str
    passed: tuple[str, ...]
    failed: tuple[str, ...]
    status: DiffusionStatus

    @property
    def is_leading(self) -> bool:
        return self.status == "LEADING"


def classify(
    result: LeadLagResult,
    *,
    family_alpha: Decimal,
    tested_out_of_sample: bool,
) -> LeadLagResult:
    """Attach a status and the list of failures to a measurement.

    `family_alpha` must come from the caller, because only the caller knows
    how many pairs the scan tested — M105 was caught computing a family size
    from the *screened* subset, which shrank the family to the candidates
    that had already looked promising.

    A relationship that fails any gate is `COINCIDENT`: absent supported
    precedence the honest reading of two correlated markets is that they
    move together. `LAGGING` is deliberately not reachable here — it
    describes a *source* that trails the market, which is
    `classify_source`'s question, and a directed pair whose lead is
    unsupported has no second direction to fall back on.
    """
    if family_alpha <= 0 or family_alpha >= 1:
        raise DiffusionError(f"family_alpha must lie in (0, 1); got {family_alpha}")

    passed: list[str] = []
    failed: list[str] = []

    (passed if tested_out_of_sample else failed).append("out_of_sample")
    (passed if result.empirical_p <= PERMUTATION_ALPHA else failed).append(
        "survives_permutation"
    )
    (passed if result.empirical_p <= family_alpha else failed).append(
        "survives_multiplicity"
    )
    (passed if result.stability >= STABILITY_MINIMUM else failed).append(
        "survives_stability"
    )
    (
        passed
        if abs(result.correlation_at_best_lag) > abs(result.correlation_at_zero)
        else failed
    ).append("exceeds_contemporaneous")
    (passed if result.best_lag_minutes > 0 else failed).append("has_lag")

    status: DiffusionStatus = "LEADING" if not failed else "COINCIDENT"
    return replace(result, status=status, failures=tuple(failed))


def verdict(
    result: LeadLagResult,
    *,
    family_alpha: Decimal,
    tested_out_of_sample: bool,
) -> LeadLagVerdict:
    """`classify`, reported as gates rather than as an updated record."""
    classified = classify(
        result, family_alpha=family_alpha, tested_out_of_sample=tested_out_of_sample
    )
    return LeadLagVerdict(
        leader=classified.leader,
        follower=classified.follower,
        passed=tuple(g for g in DIFFUSION_GATES if g not in classified.failures),
        failed=classified.failures,
        status=classified.status,
    )


def classify_source(
    *,
    source: str,
    events: int,
    reaction_p: Decimal | None,
    pre_event_p: Decimal | None,
    family_alpha: Decimal,
    peak_horizon_minutes: int,
    shortest_horizon_minutes: int,
    absorbed_instantly: bool,
    stability: Decimal,
    novelty: Decimal,
    cross_market_impact: int,
    predictive_value: Decimal,
    reaction_speed_minutes: Decimal | None,
) -> InformationSourceReliability:
    """Where a source sits in the diffusion order.

    The order of the checks is the argument:

    1. **Not detectable** → `UNDETERMINED`. A source whose reaction the
       null explains — the same events at the same clock time on other days
       move the market as much — has no position in the order at all, which
       is a different statement from "it arrives last" and is kept separate.
    2. **The market moved first** → `LAGGING`, whatever the post-event
       reaction looks like. This check comes before the others precisely
       because a large, clean, significant reaction to an anticipated
       release is the most convincing artifact this whole package can
       produce.
    3. **Absorbed by the first horizon** → `COINCIDENT`. The information
       reached the price faster than the shortest interval anyone could
       measure, let alone act within.
    4. **Still moving after the first horizon, and stable** → `LEADING`.
    5. Anything else → `COINCIDENT`.
    """
    if family_alpha <= 0 or family_alpha >= 1:
        raise DiffusionError(f"family_alpha must lie in (0, 1); got {family_alpha}")
    if events < 0:
        raise DiffusionError("a source cannot have a negative event count")

    detected = (
        reaction_p is not None
        and reaction_p <= PERMUTATION_ALPHA
        and reaction_p <= family_alpha
    )
    anticipated = pre_event_p is not None and pre_event_p <= PERMUTATION_ALPHA

    status: DiffusionStatus
    notes: str
    if not detected:
        status = "UNDETERMINED"
        notes = (
            "no reaction separable from its null; the source has no "
            "measured position in the diffusion order"
        )
    elif anticipated:
        status = "LAGGING"
        notes = (
            f"the market moved before the release (pre-event p={pre_event_p}); "
            "the reaction measures anticipation, not information"
        )
    elif absorbed_instantly or peak_horizon_minutes <= shortest_horizon_minutes:
        status = "COINCIDENT"
        notes = (
            f"peak response at {peak_horizon_minutes} minutes, the shortest "
            "horizon measured; the price had finished moving before the "
            "reaction could be observed"
        )
    elif stability >= STABILITY_MINIMUM:
        status = "LEADING"
        notes = (
            f"response still building at {peak_horizon_minutes} minutes, "
            f"stable across {stability} of sub-periods"
        )
    else:
        status = "COINCIDENT"
        notes = (
            f"stability {stability} is below STABILITY_MINIMUM="
            f"{STABILITY_MINIMUM}; the lead is an episode, not a relationship"
        )

    return InformationSourceReliability(
        source=source,
        events=events,
        predictive_value=predictive_value,
        reaction_speed_minutes=reaction_speed_minutes,
        cross_market_impact=cross_market_impact,
        stability=stability,
        novelty=novelty,
        status=status,
        notes=notes,
    )
