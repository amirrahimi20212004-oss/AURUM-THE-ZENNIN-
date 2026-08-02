"""`TemporalGraph` (`docs/79` §16, ADR-0063) -- the versioned history
of one graph's evolution over time. Immutable and append-only: every
`commit` returns a *new* `TemporalGraph` with one more `Snapshot`
appended, never mutating `self`; every historical `Snapshot` remains
queryable forever via `at` -- "historical versions remain queryable"
(the milestone's own words), not merely the current one.
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_core.knowledge_graph_engine.diff import GraphDiff, diff_graphs
from aurum_core.knowledge_graph_engine.graph import Graph, build_graph
from aurum_core.knowledge_graph_engine.versioning import (
    Snapshot,
    Version,
    build_snapshot,
    build_version,
)


class UnknownVersionError(ValueError):
    """Raised when `at`/`diff_between` is asked for a version id this
    `TemporalGraph` never committed."""


class DuplicateVersionError(ValueError):
    """Raised when `commit` is given a `version_id` already present in
    this `TemporalGraph`'s history -- version ids must be unique."""


@dataclass(frozen=True, slots=True, kw_only=True)
class TemporalGraph:
    """`snapshots` is the full linear history, oldest first -- each
    `Snapshot.version.parent_version_id` points to the version
    committed immediately before it (`None` for the very first)."""

    snapshots: tuple[Snapshot, ...]

    def current(self) -> Graph:
        """`docs/79` §16. The graph at the most recent version -- an
        empty graph if nothing has been committed yet."""
        if not self.snapshots:
            return build_graph()
        return self.snapshots[-1].graph

    def current_version(self) -> Version | None:
        """`docs/79` §16. `None` if nothing has been committed yet."""
        if not self.snapshots:
            return None
        return self.snapshots[-1].version

    def versions(self) -> tuple[Version, ...]:
        """`docs/79` §16. Every version committed, oldest first."""
        return tuple(snapshot.version for snapshot in self.snapshots)

    def at(self, version_id: str) -> Graph:
        """`docs/79` §16. "Historical reconstruction": the graph
        exactly as it was at `version_id`. Raises `UnknownVersionError`
        for a version this history never committed."""
        for snapshot in self.snapshots:
            if snapshot.version.version_id == version_id:
                return snapshot.graph
        raise UnknownVersionError(
            f"no version {version_id!r} in this TemporalGraph's history"
        )

    def commit(
        self, graph: Graph, *, version_id: str, created_at: datetime, description: str
    ) -> "TemporalGraph":
        """`docs/79` §16. "Graph modifications produce new versions"
        -- a new `TemporalGraph` with `graph` appended as a new
        `Version`, parented to whatever the current version was (or
        `None`, for the very first commit). `self` is untouched."""
        if any(
            snapshot.version.version_id == version_id for snapshot in self.snapshots
        ):
            raise DuplicateVersionError(f"version {version_id!r} already exists")
        parent_id = self.current_version()
        version = build_version(
            version_id=version_id,
            parent_version_id=None if parent_id is None else parent_id.version_id,
            created_at=created_at,
            description=description,
        )
        snapshot = build_snapshot(version=version, graph=graph)
        return TemporalGraph(snapshots=(*self.snapshots, snapshot))

    def diff_between(self, from_version_id: str, to_version_id: str) -> GraphDiff:
        """`docs/79` §16. `diff.diff_graphs` between two historical
        versions, looked up by id."""
        return diff_graphs(self.at(from_version_id), self.at(to_version_id))


def build_temporal_graph() -> TemporalGraph:
    """`docs/79` §16. The one constructor every caller should use --
    an empty history, ready for its first `commit`."""
    return TemporalGraph(snapshots=())
