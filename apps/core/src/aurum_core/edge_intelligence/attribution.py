"""Edge Attribution (`docs/73` §6, ADR-0057) -- which conditions
strengthen an edge, which weaken it, and which assets and regimes it
applies to.

**Attribution here is a comparison, not a model.** For each observable
condition, observations are partitioned by that condition's value, each
partition's expectancy is computed with the shipped `edge.metrics`
formula, and each is compared against the whole-sample expectancy. A
partition that beats the whole sample strengthens the edge; one that
trails it weakens the edge. Nothing is fitted, weighted, or regressed.

That restraint is deliberate and is what makes the milestone's
"every conclusion must be explainable" requirement satisfiable: every
conclusion reduces to two expectancies and a sample count, all three of
which are printed alongside it. A gradient-boosted feature-importance
score would rank conditions more sharply and would not be explainable in
that sense at all.

Partitions below `MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY` resolved
observations are reported as `insufficient_sample` rather than being
dropped or being given a verdict -- reusing `edge.reports`'s own
threshold rather than inventing a second one.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from aurum_core.edge.metrics import compute_expectancy
from aurum_core.edge.observations import EdgeObservation
from aurum_core.edge.reports import MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY

ConditionEffect = Literal["strengthens", "weakens", "neutral", "insufficient_sample"]

ATTRIBUTION_CONDITIONS: tuple[str, ...] = (
    "market_regime",
    "volatility_regime",
    "trend_state",
    "market_structure_state",
    "session",
    "setup_type",
    "strategy_id",
    "direction",
)
"""Every `EdgeObservation` field this module attributes over, in a fixed
order. All eight are already recorded by the shipped Milestone 16
observation row -- this module adds no new field to it, and invents no
condition the platform does not already observe."""

_UNCLASSIFIED = "unclassified"
"""What a `None` condition value is reported as. Grouping every `None`
together under one visible label is honest; silently dropping those
observations would make the partition counts stop summing to the
sample."""


def _condition_value(observation: EdgeObservation, condition: str) -> str:
    raw = getattr(observation, condition, None)
    if raw is None:
        return _UNCLASSIFIED
    return str(raw)


@dataclass(frozen=True, slots=True, kw_only=True)
class ConditionAttribution:
    """One value of one condition -- e.g. `market_regime="trending"` --
    with the evidence behind its verdict."""

    condition: str
    value: str
    effect: ConditionEffect
    resolved_count: int
    partition_expectancy: Decimal | None
    baseline_expectancy: Decimal | None
    expectancy_delta: Decimal | None
    reasoning: str


@dataclass(frozen=True, slots=True, kw_only=True)
class EdgeAttribution:
    """`docs/73` §6. Every condition attribution for one edge, plus the
    four summary questions the milestone names."""

    edge_id: str
    baseline_expectancy: Decimal | None
    attributions: tuple[ConditionAttribution, ...]
    strengthening_conditions: tuple[str, ...]
    weakening_conditions: tuple[str, ...]
    applicable_assets: tuple[str, ...]
    applicable_regimes: tuple[str, ...]


def _reasoning(
    *,
    condition: str,
    value: str,
    effect: ConditionEffect,
    resolved_count: int,
    partition_expectancy: Decimal | None,
    baseline_expectancy: Decimal | None,
) -> str:
    if effect == "insufficient_sample":
        return (
            f"{condition}={value}: {resolved_count} resolved observation(s), "
            f"below the {MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY} required to "
            f"judge a partition; no verdict drawn."
        )
    return (
        f"{condition}={value}: expectancy {partition_expectancy} over "
        f"{resolved_count} resolved observation(s) versus whole-sample "
        f"expectancy {baseline_expectancy}; {effect}."
    )


def attribute_condition(
    observations: tuple[EdgeObservation, ...],
    *,
    condition: str,
    value: str,
    baseline_expectancy: Decimal | None,
) -> ConditionAttribution:
    """`docs/73` §6. One partition's verdict, with its own evidence."""
    partition = tuple(
        o for o in observations if _condition_value(o, condition) == value
    )
    resolved_count = sum(1 for o in partition if o.r_multiple is not None)
    partition_expectancy = compute_expectancy(list(partition))

    effect: ConditionEffect
    delta: Decimal | None = None
    if (
        resolved_count < MIN_GROUP_SAMPLE_SIZE_FOR_DEPENDENCY
        or partition_expectancy is None
        or baseline_expectancy is None
    ):
        effect = "insufficient_sample"
    else:
        delta = partition_expectancy - baseline_expectancy
        if delta > 0:
            effect = "strengthens"
        elif delta < 0:
            effect = "weakens"
        else:
            effect = "neutral"

    return ConditionAttribution(
        condition=condition,
        value=value,
        effect=effect,
        resolved_count=resolved_count,
        partition_expectancy=partition_expectancy,
        baseline_expectancy=baseline_expectancy,
        expectancy_delta=delta,
        reasoning=_reasoning(
            condition=condition,
            value=value,
            effect=effect,
            resolved_count=resolved_count,
            partition_expectancy=partition_expectancy,
            baseline_expectancy=baseline_expectancy,
        ),
    )


def attribute_edge(
    observations: tuple[EdgeObservation, ...], *, edge_id: str
) -> EdgeAttribution:
    """`docs/73` §6. Attribution across every condition in
    `ATTRIBUTION_CONDITIONS`.

    Ordering is fully determined: conditions follow
    `ATTRIBUTION_CONDITIONS`, and values within a condition are sorted.
    The milestone's Determinism section makes stable ordering mandatory,
    and iterating a `set` of observed values would violate it.
    """
    ordered = tuple(observations)
    baseline = compute_expectancy(list(ordered))

    attributions: list[ConditionAttribution] = []
    for condition in ATTRIBUTION_CONDITIONS:
        values = sorted({_condition_value(o, condition) for o in ordered})
        attributions.extend(
            attribute_condition(
                ordered,
                condition=condition,
                value=value,
                baseline_expectancy=baseline,
            )
            for value in values
        )

    resolved = tuple(attributions)
    return EdgeAttribution(
        edge_id=edge_id,
        baseline_expectancy=baseline,
        attributions=resolved,
        strengthening_conditions=tuple(
            f"{a.condition}={a.value}" for a in resolved if a.effect == "strengthens"
        ),
        weakening_conditions=tuple(
            f"{a.condition}={a.value}" for a in resolved if a.effect == "weakens"
        ),
        applicable_assets=tuple(
            sorted({o.strategy_id for o in ordered if o.r_multiple is not None})
        ),
        applicable_regimes=tuple(
            sorted(
                {
                    _condition_value(o, "market_regime")
                    for o in ordered
                    if o.r_multiple is not None
                }
            )
        ),
    )
