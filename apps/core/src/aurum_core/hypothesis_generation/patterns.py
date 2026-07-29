"""Pattern Discovery (`docs/74` §5, ADR-0058) -- statistically
interesting co-occurrences between observations.

**"Never claim causation" is enforced by vocabulary, not by a
disclaimer.** `PatternKind` contains no causal term: the four kinds are
`co_occurrence`, `divergence`, `concentration` and `regime_association`,
and every rendered `statement` is phrased as "observed together with" or
"observed alongside", never "causes", "drives", "leads to" or "because".
A regression test greps every statement this module can produce for a
banned causal vocabulary. That is a weaker guarantee than a proof and a
much stronger one than a comment.

What a pattern asserts is exactly this: *these two things were recorded
together, this many times, in this window.* Whether one explains the
other is a question this engine is not equipped to answer and does not
attempt.

Support counts are integers, never rates, for the same reason: a rate
invites a significance reading that the underlying counts may not
support. The count and the window are both reported so a reader can
judge for themselves.
"""

from dataclasses import dataclass
from typing import Literal, get_args

from aurum_core.hypothesis_generation.identifiers import derive_pattern_id
from aurum_core.hypothesis_generation.observations import (
    DOMAIN_ORDER,
    MarketObservation,
    ObservationDomain,
)

PatternKind = Literal[
    "co_occurrence",
    "divergence",
    "concentration",
    "regime_association",
]
ALL_PATTERN_KINDS: frozenset[str] = frozenset(get_args(PatternKind))

PATTERN_KIND_ORDER: tuple[PatternKind, ...] = (
    "co_occurrence",
    "divergence",
    "concentration",
    "regime_association",
)

MIN_SUPPORT = 2
"""A pattern needs at least two supporting observations. One
co-occurrence is a coincidence with a name, and reporting it as a
pattern would put noise at the top of a research queue."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Pattern:
    """One observed co-occurrence. `order=True` sorts by
    `(kind, domain, subject, related_subject)`.

    `statement` is deliberately the only prose field, and is generated
    from a fixed template so it cannot drift into causal language.
    """

    kind: PatternKind
    domain: ObservationDomain
    subject: str
    related_subject: str
    support_count: int
    pattern_id: str
    statement: str
    supporting_observations: tuple[str, ...]


def _observation_reference(observation: MarketObservation) -> str:
    """A stable, readable pointer back to the observation a pattern rests
    on -- the "supporting observations" every hypothesis must cite."""
    return f"{observation.domain}:{observation.subject}@{observation.observed_at.isoformat()}"


def _pattern(
    *,
    kind: PatternKind,
    domain: ObservationDomain,
    subject: str,
    related_subject: str,
    statement: str,
    supporting: tuple[MarketObservation, ...],
) -> Pattern:
    return Pattern(
        kind=kind,
        domain=domain,
        subject=subject,
        related_subject=related_subject,
        support_count=len(supporting),
        pattern_id=derive_pattern_id(
            domain=domain, subject=subject, related_subject=related_subject
        ),
        statement=statement,
        supporting_observations=tuple(
            sorted(_observation_reference(o) for o in supporting)
        ),
    )


def find_co_occurrences(
    observations: tuple[MarketObservation, ...], *, domain: ObservationDomain
) -> tuple[Pattern, ...]:
    """`docs/74` §5. Subjects in one domain moving in the *same*
    direction, recorded in the same window.

    Pairs are emitted once, in sorted order (`subject < related_subject`),
    never twice with the operands swapped.
    """
    subjects = sorted({o.subject for o in observations if o.domain == domain})
    patterns: list[Pattern] = []
    for index, subject in enumerate(subjects):
        for related_subject in subjects[index + 1 :]:
            supporting = tuple(
                o
                for o in observations
                if o.domain == domain
                and o.subject in (subject, related_subject)
                and o.direction in ("strengthening", "weakening")
            )
            directions = {o.direction for o in supporting if o.subject == subject} & {
                o.direction for o in supporting if o.subject == related_subject
            }
            if not directions or len(supporting) < MIN_SUPPORT:
                continue
            shared = sorted(directions)[0]
            patterns.append(
                _pattern(
                    kind="co_occurrence",
                    domain=domain,
                    subject=subject,
                    related_subject=related_subject,
                    statement=(
                        f"{subject} was observed {shared} together with "
                        f"{related_subject} in the {domain} domain."
                    ),
                    supporting=supporting,
                )
            )
    return tuple(patterns)


def find_divergences(
    observations: tuple[MarketObservation, ...], *, domain: ObservationDomain
) -> tuple[Pattern, ...]:
    """`docs/74` §5. Subjects in one domain moving in *opposite*
    directions -- the raw material for the milestone's own worked
    example, "If Feature A strengthens while Feature B weakens"."""
    subjects = sorted({o.subject for o in observations if o.domain == domain})
    patterns: list[Pattern] = []
    for index, subject in enumerate(subjects):
        for related_subject in subjects[index + 1 :]:
            strengthening = tuple(
                o
                for o in observations
                if o.domain == domain
                and o.subject == subject
                and o.direction == "strengthening"
            )
            weakening = tuple(
                o
                for o in observations
                if o.domain == domain
                and o.subject == related_subject
                and o.direction == "weakening"
            )
            supporting = strengthening + weakening
            if not strengthening or not weakening or len(supporting) < MIN_SUPPORT:
                continue
            patterns.append(
                _pattern(
                    kind="divergence",
                    domain=domain,
                    subject=subject,
                    related_subject=related_subject,
                    statement=(
                        f"{subject} was observed strengthening alongside "
                        f"{related_subject} weakening in the {domain} domain."
                    ),
                    supporting=supporting,
                )
            )
    return tuple(patterns)


def find_concentrations(
    observations: tuple[MarketObservation, ...], *, domain: ObservationDomain
) -> tuple[Pattern, ...]:
    """`docs/74` §5. A single subject recorded repeatedly in one
    direction -- persistence, not relationship."""
    subjects = sorted({o.subject for o in observations if o.domain == domain})
    patterns: list[Pattern] = []
    for subject in subjects:
        for direction in ("strengthening", "weakening"):
            supporting = tuple(
                o
                for o in observations
                if o.domain == domain
                and o.subject == subject
                and o.direction == direction
            )
            if len(supporting) < MIN_SUPPORT:
                continue
            patterns.append(
                _pattern(
                    kind="concentration",
                    domain=domain,
                    subject=subject,
                    related_subject=direction,
                    statement=(
                        f"{subject} was observed {direction} on "
                        f"{len(supporting)} occasions in the {domain} domain."
                    ),
                    supporting=supporting,
                )
            )
    return tuple(patterns)


def find_regime_associations(
    observations: tuple[MarketObservation, ...], *, domain: ObservationDomain
) -> tuple[Pattern, ...]:
    """`docs/74` §5. Subjects recorded alongside a named regime.

    Note the phrasing of every statement this emits: *observed alongside*.
    A regime association is not a claim that the regime produced the
    behaviour (module docstring).
    """
    pairs = sorted(
        {
            (o.subject, o.regime)
            for o in observations
            if o.domain == domain and o.regime is not None
        }
    )
    patterns: list[Pattern] = []
    for subject, regime in pairs:
        supporting = tuple(
            o
            for o in observations
            if o.domain == domain and o.subject == subject and o.regime == regime
        )
        if len(supporting) < MIN_SUPPORT:
            continue
        patterns.append(
            _pattern(
                kind="regime_association",
                domain=domain,
                subject=subject,
                related_subject=regime,
                statement=(
                    f"{subject} was observed alongside the {regime} regime on "
                    f"{len(supporting)} occasions."
                ),
                supporting=supporting,
            )
        )
    return tuple(patterns)


def discover_patterns(
    observations: tuple[MarketObservation, ...],
) -> tuple[Pattern, ...]:
    """`docs/74` §5. Every pattern kind across every domain, in
    `PATTERN_KIND_ORDER` x `DOMAIN_ORDER` order, then sorted -- so the
    result never depends on dict or set iteration order (milestone
    Determinism section)."""
    finders = {
        "co_occurrence": find_co_occurrences,
        "divergence": find_divergences,
        "concentration": find_concentrations,
        "regime_association": find_regime_associations,
    }
    patterns: list[Pattern] = []
    for kind in PATTERN_KIND_ORDER:
        finder = finders[kind]
        for domain in DOMAIN_ORDER:
            patterns.extend(finder(observations, domain=domain))
    return tuple(sorted(patterns))


def patterns_of_kind(
    patterns: tuple[Pattern, ...], *, kind: PatternKind
) -> tuple[Pattern, ...]:
    """`docs/74` §5."""
    return tuple(p for p in patterns if p.kind == kind)
