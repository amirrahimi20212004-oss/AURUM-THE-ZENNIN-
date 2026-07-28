"""Briefing audit metadata (`docs/72` §5, ADR-0056) -- the complete
provenance record every rendered briefing carries.

**`briefing_id` is deterministic, not random** -- the one deliberate
departure from every prior module's own `common.identifiers.new_id`
(UUID4) convention on this platform. Milestone 54's own instruction
names *reproducible* as an explicit architectural principle, and this
layer persists nothing (`README.md` Context), so there is no row whose
primary key must be unique-by-construction: the same plan version,
rendered at the same instant by the same renderer version, must produce
a byte-identical briefing including its own identifier. A SHA-256 over
the canonical audit tuple gives exactly that. `new_id()` would not --
two renders of the identical plan would differ only in a field that
carries no information.

`operator_snapshot_id` is likewise derived, not read: `OperatorSnapshot`
is schema-less by ADR-0054's own explicit decision and therefore carries
no persisted identity at all, so the only honest, reproducible snapshot
reference available to this layer is its own `as_of` instant, which
*does* fully determine it (`operator_intelligence.build_operator_snapshot`
is a pure function of `as_of` plus the caller's evidence). Naming it as
a derived reference rather than inventing a fake persisted id keeps the
audit trail truthful.
"""

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256

BRIEFING_PARAMETERS_VERSION = "v1"
"""Bumped whenever a *section builder*'s own output changes shape --
mirrors `daily_planning.generation._PARAMETERS_VERSION`'s own role one
layer down. Distinct from `RENDERER_VERSION` (`renderers.py`), which
tracks the *rendering* surface only."""

_BRIEFING_ID_PREFIX = "brf"
_BRIEFING_ID_DIGEST_LENGTH = 32


@dataclass(frozen=True, slots=True, kw_only=True)
class SourceArtefact:
    """One upstream artefact this briefing was built from. `kind` is one
    of `KNOWN_SOURCE_ARTEFACT_KINDS`; `identifier` is the artefact's own
    real id where it has one (a persisted `daily_plan_version_id`), or a
    derived reference where the artefact is schema-less (the
    `OperatorSnapshot`, module docstring)."""

    kind: str
    identifier: str
    description: str


KNOWN_SOURCE_ARTEFACT_KINDS: frozenset[str] = frozenset(
    {
        "daily_plan_version",
        "operator_snapshot",
        "daily_plan_comparison",
        "daily_plan_explanation",
        "watchlist_entry",
        "daily_planning_evidence",
    }
)


@dataclass(frozen=True, slots=True, kw_only=True)
class BriefingAudit:
    """`docs/72` §5. Every field Milestone 54's own instruction names --
    briefing id, planning id, snapshot id, generation timestamp,
    renderer version, source artefacts -- plus the parameters version
    every other module on this platform already records."""

    briefing_id: str
    daily_plan_version_id: str
    operator_snapshot_id: str
    generated_at: datetime
    renderer_version: str
    parameters_version: str
    source_artefacts: tuple[SourceArtefact, ...]


def derive_operator_snapshot_id(as_of: datetime) -> str:
    """The derived, reproducible reference to the schema-less
    `OperatorSnapshot` this briefing's plan was built against (module
    docstring)."""
    return f"operator-snapshot:{as_of.isoformat()}"


def derive_briefing_id(
    *,
    daily_plan_version_id: str,
    operator_snapshot_id: str,
    generated_at: datetime,
    renderer_version: str,
    parameters_version: str,
) -> str:
    """Deterministic content address over the canonical audit tuple
    (module docstring). Identical inputs always yield an identical id;
    any change to any component yields a different one."""
    canonical = "|".join(
        (
            daily_plan_version_id,
            operator_snapshot_id,
            generated_at.isoformat(),
            renderer_version,
            parameters_version,
        )
    )
    digest = sha256(canonical.encode("utf-8")).hexdigest()
    return f"{_BRIEFING_ID_PREFIX}-{digest[:_BRIEFING_ID_DIGEST_LENGTH]}"


def build_briefing_audit(
    *,
    daily_plan_version_id: str,
    operator_snapshot_id: str,
    generated_at: datetime,
    renderer_version: str,
    source_artefacts: tuple[SourceArtefact, ...],
    briefing_id: str | None = None,
    parameters_version: str = BRIEFING_PARAMETERS_VERSION,
) -> BriefingAudit:
    """`docs/72` §5. `briefing_id` is derived when not supplied --
    an explicit override exists only for the same reason
    `generate_daily_plan`'s own `daily_plan_version_id` override does
    (deterministic ids in tests that assert on them directly)."""
    resolved_id = briefing_id or derive_briefing_id(
        daily_plan_version_id=daily_plan_version_id,
        operator_snapshot_id=operator_snapshot_id,
        generated_at=generated_at,
        renderer_version=renderer_version,
        parameters_version=parameters_version,
    )
    return BriefingAudit(
        briefing_id=resolved_id,
        daily_plan_version_id=daily_plan_version_id,
        operator_snapshot_id=operator_snapshot_id,
        generated_at=generated_at,
        renderer_version=renderer_version,
        parameters_version=parameters_version,
        source_artefacts=source_artefacts,
    )
