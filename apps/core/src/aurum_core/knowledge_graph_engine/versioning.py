"""`Version`/`Snapshot` (`docs/79` §14, ADR-0063) -- an immutable point
in a graph's own history, and the full graph captured at that point.

**No `order=True` on `Version`.** `parent_version_id: str | None` is a
union type -- comparing `None < "some-id"` raises `TypeError` in
Python, the identical hazard `aurum_core.symbolic_reasoning.terms`
documents for `Entity | Variable` (Milestone 60): the moment two
`Version`s differ in whether they have a parent, a bare `sorted()`
would break. `version_sort_key` below is the always-comparable
replacement, deliberately never touching `parent_version_id`.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.knowledge_graph_engine.graph import Graph


class InvalidVersionError(ValueError):
    """Raised when a caller-supplied `Version` is internally
    inconsistent -- never silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Version:
    """One immutable point in a graph's history. `parent_version_id`
    is `None` for the very first version of a graph's history, and the
    prior `version_id` for every version after -- forming a version
    chain, never a branch (this package's own versioning is linear;
    `temporal.py`'s `TemporalGraph` is what walks the chain)."""

    version_id: str
    parent_version_id: str | None
    created_at: datetime
    description: str

    def __post_init__(self) -> None:
        if not self.version_id.strip():
            raise InvalidVersionError("Version version_id must not be empty")
        if self.parent_version_id is not None and not self.parent_version_id.strip():
            raise InvalidVersionError(
                "Version parent_version_id must not be blank when set"
            )
        if not self.description.strip():
            raise InvalidVersionError("Version description must not be empty")


def version_sort_key(version: Version) -> tuple[datetime, str]:
    """`docs/79` §14. Canonical, always-comparable order: `created_at`
    then `version_id` as a tie-break -- never `parent_version_id`,
    which may be `None`."""
    return (version.created_at, version.version_id)


def build_version(
    *,
    version_id: str,
    parent_version_id: str | None,
    created_at: datetime,
    description: str,
) -> Version:
    """`docs/79` §14. The one constructor every caller should use."""
    return Version(
        version_id=version_id,
        parent_version_id=parent_version_id,
        created_at=created_at,
        description=description,
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class Snapshot:
    """An immutable capture of a whole `Graph` at a specific `Version`
    -- "immutable snapshots" (the milestone's own words). `graph` is
    never mutated after a `Snapshot` is built; every graph
    modification produces a *new* `Version`/`Snapshot` pair, never a
    change to an existing one."""

    version: Version
    graph: Graph


def build_snapshot(*, version: Version, graph: Graph) -> Snapshot:
    """`docs/79` §14. The one constructor every caller should use."""
    return Snapshot(version=version, graph=graph)
