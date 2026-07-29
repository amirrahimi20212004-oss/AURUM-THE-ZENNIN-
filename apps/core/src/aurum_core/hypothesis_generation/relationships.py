"""Relationship Discovery (`docs/74` §6, ADR-0058) -- candidate
conditional statements built from discovered patterns.

**This is not `aurum_core.relationship_discovery` (Milestone 27), and
the two do not overlap.** That module computes statistical relationships
between *financial instruments* -- correlation, cointegration, lead-lag,
spread -- and persists them with their own lifecycle. This module
composes *conditional statements* over already-discovered patterns
("if A strengthens while B weakens, then..."), holds no statistics of
its own, and persists nothing. Neither imports the other; ADR-0058
records why they stay separate.

Every relationship is a **candidate**, phrased conditionally, and
carries the pattern it was built from. The conditional form is load-
bearing: "if X then Y is worth examining" is a proposal, whereas "X
causes Y" would be a claim this engine has no basis to make.
"""

from dataclasses import dataclass
from typing import Literal, get_args

from aurum_core.hypothesis_generation.identifiers import derive_relationship_id
from aurum_core.hypothesis_generation.observations import (
    MarketObservation,
    ObservationDomain,
)
from aurum_core.hypothesis_generation.patterns import Pattern

RelationshipForm = Literal[
    "divergence_conditional",
    "co_movement_conditional",
    "regime_conditional",
    "sequence_conditional",
]
ALL_RELATIONSHIP_FORMS: frozenset[str] = frozenset(get_args(RelationshipForm))

RELATIONSHIP_FORM_ORDER: tuple[RelationshipForm, ...] = (
    "divergence_conditional",
    "co_movement_conditional",
    "regime_conditional",
    "sequence_conditional",
)


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class CandidateRelationship:
    """One conditional statement. `order=True` sorts by
    `(form, antecedent, consequent)`."""

    form: RelationshipForm
    antecedent: str
    consequent: str
    condition: str
    statement: str
    relationship_id: str
    support_count: int
    source_pattern_ids: tuple[str, ...]
    domains: tuple[ObservationDomain, ...]
    subjects: tuple[str, ...]
    """The exact observation subjects this relationship was built from.

    Carried explicitly because `antecedent`/`consequent` are rendered
    prose ("AAPL strengthening"), and matching observations against
    prose by substring would over-match -- a subject `A` would match an
    antecedent `AAPL strengthening`. Downstream components resolve
    supporting observations through exact membership in this tuple.
    """


def _relationship(
    *,
    form: RelationshipForm,
    antecedent: str,
    consequent: str,
    condition: str,
    statement: str,
    patterns: tuple[Pattern, ...],
    extra_subjects: tuple[str, ...] = (),
) -> CandidateRelationship:
    """`extra_subjects` names observation subjects that are part of the
    relationship but not part of the pattern it was built from -- the
    macro event in a sequence conditional, for instance. Without it a
    hypothesis titled "CPI occurring versus ..." would not resolve the
    CPI observations, and its queue entry would omit the macro dataset
    a researcher needs to start."""
    return CandidateRelationship(
        form=form,
        antecedent=antecedent,
        consequent=consequent,
        condition=condition,
        statement=statement,
        relationship_id=derive_relationship_id(
            antecedent=antecedent, consequent=consequent, condition=condition
        ),
        support_count=sum(p.support_count for p in patterns),
        source_pattern_ids=tuple(sorted(p.pattern_id for p in patterns)),
        domains=tuple(sorted({p.domain for p in patterns})),
        subjects=tuple(
            sorted(
                {p.subject for p in patterns}
                | {p.related_subject for p in patterns}
                | set(extra_subjects)
            )
        ),
    )


def build_divergence_relationships(
    patterns: tuple[Pattern, ...],
) -> tuple[CandidateRelationship, ...]:
    """`docs/74` §6. The milestone's own first worked example -- "If
    Feature A strengthens while Feature B weakens..."."""
    return tuple(
        _relationship(
            form="divergence_conditional",
            antecedent=f"{p.subject} strengthening",
            consequent=f"{p.related_subject} weakening",
            condition=f"{p.domain} divergence",
            statement=(
                f"If {p.subject} strengthens while {p.related_subject} weakens "
                f"in the {p.domain} domain, the pair is worth examining."
            ),
            patterns=(p,),
        )
        for p in patterns
        if p.kind == "divergence"
    )


def build_co_movement_relationships(
    patterns: tuple[Pattern, ...],
) -> tuple[CandidateRelationship, ...]:
    """`docs/74` §6."""
    return tuple(
        _relationship(
            form="co_movement_conditional",
            antecedent=p.subject,
            consequent=p.related_subject,
            condition=f"{p.domain} co-movement",
            statement=(
                f"If {p.subject} and {p.related_subject} continue to move "
                f"together in the {p.domain} domain, the pair is worth examining."
            ),
            patterns=(p,),
        )
        for p in patterns
        if p.kind == "co_occurrence"
    )


def build_regime_relationships(
    patterns: tuple[Pattern, ...],
) -> tuple[CandidateRelationship, ...]:
    """`docs/74` §6. The milestone's own second and third worked
    examples -- "If volatility contracts before earnings", "If liquidity
    disappears after CPI" -- are regime/event conditionals of this
    shape."""
    return tuple(
        _relationship(
            form="regime_conditional",
            antecedent=f"{p.related_subject} regime",
            consequent=p.subject,
            condition=f"{p.domain} regime association",
            statement=(
                f"If the {p.related_subject} regime holds, {p.subject} is worth "
                f"examining in the {p.domain} domain."
            ),
            patterns=(p,),
        )
        for p in patterns
        if p.kind == "regime_association"
    )


def build_sequence_relationships(
    patterns: tuple[Pattern, ...],
    *,
    observations: tuple[MarketObservation, ...],
) -> tuple[CandidateRelationship, ...]:
    """`docs/74` §6. Pairs a persistent subject with a macro event
    recorded in the same window -- the "before/after an event" shape the
    milestone's own examples use.

    Ordering is strictly by recorded time, and **no direction of
    influence is asserted**: the statement says the two were recorded in
    the same window, not that the event produced the behaviour.
    """
    macro_subjects = tuple(
        sorted({o.subject for o in observations if o.domain == "macro_event"})
    )
    concentrations = tuple(p for p in patterns if p.kind == "concentration")
    return tuple(
        _relationship(
            form="sequence_conditional",
            antecedent=f"{macro_subject} occurring",
            consequent=f"{p.subject} {p.related_subject}",
            condition="same observation window",
            statement=(
                f"If {macro_subject} occurs in a window where {p.subject} is "
                f"{p.related_subject}, the pairing is worth examining."
            ),
            patterns=(p,),
            extra_subjects=(macro_subject,),
        )
        for macro_subject in macro_subjects
        for p in concentrations
        if p.domain != "macro_event"
    )


def discover_relationships(
    patterns: tuple[Pattern, ...],
    *,
    observations: tuple[MarketObservation, ...] = (),
) -> tuple[CandidateRelationship, ...]:
    """`docs/74` §6. Every form, emitted in `RELATIONSHIP_FORM_ORDER`
    and then sorted, so the result never depends on iteration order."""
    relationships: list[CandidateRelationship] = [
        *build_divergence_relationships(patterns),
        *build_co_movement_relationships(patterns),
        *build_regime_relationships(patterns),
        *build_sequence_relationships(patterns, observations=observations),
    ]
    return tuple(sorted(relationships))


def relationships_of_form(
    relationships: tuple[CandidateRelationship, ...], *, form: RelationshipForm
) -> tuple[CandidateRelationship, ...]:
    """`docs/74` §6."""
    return tuple(r for r in relationships if r.form == form)
