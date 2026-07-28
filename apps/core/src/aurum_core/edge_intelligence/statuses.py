"""The Edge Intelligence status vocabulary and its mapping onto the
already-shipped Milestone 44 lifecycle (`docs/73` §4, ADR-0057).

Milestone 55 names five statuses -- Candidate, Active, Watch,
Quarantined, Retired. `research.edge_lifecycle` (Milestone 44, ADR-0046)
already persists seven -- `candidate`, `validated`, `active`,
`monitoring`, `weakening`, `under_review`, `retired`.

**The shipped seven remain the single persisted truth; the five are a
derived, read-only projection.** Replacing the seven would mean a
migration, a rewrite of shipped code and its tests, and a period where
two vocabularies both claimed to be authoritative -- the precise outcome
this platform's "no duplicated business logic" rule exists to prevent.
Deriving instead means an edge has exactly one status, stored once, and
this module simply offers a coarser view of it.

The mapping is total (every one of the seven maps) and deterministic,
and a regression test asserts both properties against
`edge_lifecycle.ALL_EDGE_STATUSES` directly, so a status added upstream
fails here rather than silently falling through a default.
"""

from typing import Literal, get_args

EdgeIntelligenceStatus = Literal[
    "candidate",
    "active",
    "watch",
    "quarantined",
    "retired",
]
ALL_EDGE_INTELLIGENCE_STATUSES: frozenset[str] = frozenset(
    get_args(EdgeIntelligenceStatus)
)

_LIFECYCLE_STATUS_MAP: dict[str, EdgeIntelligenceStatus] = {
    # Not yet carrying evidence strong enough to trade.
    "candidate": "candidate",
    # Validated but not yet activated -- still a candidate to this
    # module, which reports what an edge *is being used for*, not how
    # far through its paperwork it is.
    "validated": "candidate",
    # In use.
    "active": "active",
    # In use, but deliberately being observed more closely.
    "monitoring": "watch",
    # Deterioration already detected upstream: the strongest possible
    # "watch" signal short of pulling it.
    "weakening": "watch",
    # Held back pending a decision -- exactly what Quarantined means.
    "under_review": "quarantined",
    "retired": "retired",
}


class UnknownEdgeStatusError(ValueError):
    """Raised when a status outside `edge_lifecycle`'s own vocabulary is
    mapped -- never silently defaulted to `candidate`, which would make
    an unrecognised upstream state look safe."""


def map_lifecycle_status(lifecycle_status: str) -> EdgeIntelligenceStatus:
    """`docs/73` §4. Projects one of Milestone 44's seven persisted
    statuses onto this module's five. Raises `UnknownEdgeStatusError`
    for anything else."""
    mapped = _LIFECYCLE_STATUS_MAP.get(lifecycle_status)
    if mapped is None:
        raise UnknownEdgeStatusError(
            f"unknown edge lifecycle status {lifecycle_status!r}; known statuses: "
            f"{', '.join(sorted(_LIFECYCLE_STATUS_MAP))}"
        )
    return mapped


def is_valid_edge_intelligence_status(candidate: str) -> bool:
    return candidate in ALL_EDGE_INTELLIGENCE_STATUSES


def mapped_lifecycle_statuses() -> tuple[str, ...]:
    """Every upstream status this module knows how to project, sorted --
    the exact set a regression test compares against
    `edge_lifecycle.ALL_EDGE_STATUSES`."""
    return tuple(sorted(_LIFECYCLE_STATUS_MAP))
