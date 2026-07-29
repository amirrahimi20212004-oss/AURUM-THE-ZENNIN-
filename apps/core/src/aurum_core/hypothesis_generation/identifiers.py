"""Deterministic identifier derivation (`docs/74` §3, ADR-0058).

**The hashing primitive is reused from `edge_intelligence.identifiers`,
not reimplemented.** Both milestones prohibit UUID4 and require content
addresses; two independent SHA-256 helpers would be a second thing to
keep in step for no benefit, and Milestone 55's is already tested down
to a pinned golden digest. This module adds only the four
`derive_*_id` wrappers naming what *this* engine identifies.

The property that matters: an identifier is a function of the content
alone, so the same hypothesis proposed from the same evidence in a
different process on a different day carries the same id. Duplicate
detection (`duplicates.py`) leans on this directly -- two identical
hypotheses are recognisable by identifier before any similarity
measure runs.
"""

from aurum_core.edge_intelligence.identifiers import derive_identifier


def derive_pattern_id(*, domain: str, subject: str, related_subject: str) -> str:
    """`docs/74` §5. A pattern is identified by the pair it relates and
    the domain it was observed in."""
    return derive_identifier("pat", domain, subject, related_subject)


def derive_relationship_id(*, antecedent: str, consequent: str, condition: str) -> str:
    """`docs/74` §6. A candidate relationship is identified by its own
    conditional statement."""
    return derive_identifier("rel", antecedent, consequent, condition)


def derive_hypothesis_id(
    *, title: str, expected_direction: str, assets: tuple[str, ...]
) -> str:
    """`docs/74` §7. `assets` is sorted before hashing, so two callers
    supplying the same assets in different orders derive the same id --
    without that, duplicate detection would miss genuine duplicates."""
    return derive_identifier("hyp", title, expected_direction, ",".join(sorted(assets)))


def derive_queue_entry_id(*, hypothesis_id: str, plan_reference: str) -> str:
    """`docs/74` §9."""
    return derive_identifier("que", hypothesis_id, plan_reference)
