"""Deterministic identifier derivation (`docs/73` §3, ADR-0057).

Milestone 55's own Determinism section prohibits UUID4 outright, and its
Edge Registry section requires a **deterministic `edge_id`**. Every
identifier this module mints is therefore a SHA-256 content address over
a canonical, ordered tuple of the values that define the thing being
identified -- never `common.identifiers.new_id`, never a counter, never
anything derived from the clock.

The property this buys is the one the milestone's Success Criteria
actually name: re-deriving an identifier from the same inputs, in a
different process, on a different day, yields the same string. Two
analyses of the same edge over the same window are therefore provably
the same analysis, and can be compared without a registry lookup.

Mirrors `operator.daily_briefing.audit.derive_briefing_id`'s own
deterministic-id precedent (ADR-0056), generalised here into a shared
primitive because this module derives five different kinds of id.
"""

from hashlib import sha256

_DIGEST_LENGTH = 32
_SEPARATOR = "|"


def derive_identifier(prefix: str, *components: str) -> str:
    """A stable content address over `components`, in the order given.

    The `_SEPARATOR` join is load-bearing: without it `("ab", "c")` and
    `("a", "bc")` would hash identically, so two genuinely different
    edges could collide onto one id. A regression test pins this.
    """
    canonical = _SEPARATOR.join(components)
    digest = sha256(canonical.encode("utf-8")).hexdigest()
    return f"{prefix}-{digest[:_DIGEST_LENGTH]}"


def derive_edge_id(
    *, edge_type: str, hypothesis_reference: str, regime_context: str
) -> str:
    """`docs/73` §4. The canonical edge identity: what kind of edge it
    is, which hypothesis originated it, and which regime it was framed
    against.

    Note this is **not** the identifier `research.edge_lifecycle
    .register_edge` persists -- that one is a UUID4 minted before this
    module existed, and Milestone 55 does not rewrite shipped rows
    (ADR-0057 Context). A persisted edge keeps its own id; this function
    exists for edges defined *here*, and for proving that two
    descriptions denote the same edge.
    """
    return derive_identifier("edg", edge_type, hypothesis_reference, regime_context)


def derive_measurement_id(*, edge_id: str, window_start: str, window_end: str) -> str:
    """`docs/73` §5. One measurement is fully determined by the edge and
    the closed window it covers."""
    return derive_identifier("msr", edge_id, window_start, window_end)


def derive_assessment_id(*, edge_id: str, measurement_id: str) -> str:
    """`docs/73` §7. One health assessment is fully determined by the
    edge and the measurement it read."""
    return derive_identifier("hea", edge_id, measurement_id)


def derive_recommendation_id(*, edge_id: str, assessment_id: str) -> str:
    """`docs/73` §9. One recommendation is fully determined by the edge
    and the assessment it followed from."""
    return derive_identifier("rec", edge_id, assessment_id)


def derive_node_id(*, node_type: str, reference: str) -> str:
    """`docs/73` §10. Knowledge-graph node identity is `(type,
    reference)` -- so the same feature referenced from two edges is one
    node, not two."""
    return derive_identifier("nod", node_type, reference)
