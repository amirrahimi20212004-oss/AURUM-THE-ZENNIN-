"""Provenance (`docs/79` §5, ADR-0063) -- what every `Node` and every
`Edge` must retain: origin, creation timestamp, source identifier,
evidence chain, parent derivation, version history. "Nothing may exist
without traceability" (the milestone's own words) is enforced by
making `Provenance` a required field on both `Node` and `Edge`, never
optional.

Three tiers of evidentiary support, each a distinct type:

- `Observation` -- a raw, timestamped datum someone or something
  actually recorded ("at this time, this source recorded this").
- `Citation` -- a reference to a source (internal or external) that
  backs a claim, without itself being a recorded datum.
- `Evidence` -- the bundle a `Provenance`'s own evidence chain is made
  of: zero or more `Citation`s, zero or more `Observation`s, and a
  short description of what they together support.
"""

from dataclasses import dataclass
from datetime import datetime


class InvalidProvenanceError(ValueError):
    """Raised when a caller-supplied `Citation`/`Observation`/
    `Evidence`/`Provenance` is internally inconsistent -- never
    silently repaired."""


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Citation:
    """A reference to a source backing a claim -- `source_id` names
    what is being cited (a document id, a research opportunity id, a
    prior node/edge id, ...), `locator` narrows it further within that
    source (a page, a section, a URL fragment -- open string, may be
    empty), `description` is a short human-readable account of what
    the citation supports."""

    source_id: str
    locator: str
    description: str

    def __post_init__(self) -> None:
        if not self.source_id.strip():
            raise InvalidProvenanceError("Citation source_id must not be empty")


@dataclass(frozen=True, slots=True, kw_only=True, order=True)
class Observation:
    """A raw, timestamped datum actually recorded by some source --
    distinct from a `Citation` (a reference to something else) in that
    an `Observation` *is* the recorded fact itself."""

    description: str
    source_id: str
    observed_at: datetime

    def __post_init__(self) -> None:
        if not self.description.strip():
            raise InvalidProvenanceError("Observation description must not be empty")
        if not self.source_id.strip():
            raise InvalidProvenanceError("Observation source_id must not be empty")


@dataclass(frozen=True, slots=True, kw_only=True)
class Evidence:
    """One bundle of evidentiary support -- `citations`/`observations`
    may both be empty (a claim asserted with no supporting evidence
    yet is still representable, just visibly thin), but `description`
    is always required: what does this evidence, such as it is,
    actually support."""

    description: str
    citations: tuple[Citation, ...]
    observations: tuple[Observation, ...]

    def __post_init__(self) -> None:
        if not self.description.strip():
            raise InvalidProvenanceError("Evidence description must not be empty")


@dataclass(frozen=True, slots=True, kw_only=True)
class Provenance:
    """`docs/79` §5. The complete traceability record every `Node`/
    `Edge` carries. `origin` is an open string naming how this came to
    exist (`"user_input"`, `"extraction"`, `"inference"`, `"merge"`,
    ... -- never a closed vocabulary). `derived_from` is the id of
    every `Node`/`Edge`/prior-version this one was derived from, if
    any (empty for something asserted directly, not derived).
    `version_ids` is this specific `Node`/`Edge`'s own version history
    -- every `Version.version_id` its data has passed through, oldest
    first."""

    origin: str
    created_at: datetime
    source_id: str
    evidence: tuple[Evidence, ...]
    derived_from: tuple[str, ...]
    version_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.origin.strip():
            raise InvalidProvenanceError("Provenance origin must not be empty")
        if not self.source_id.strip():
            raise InvalidProvenanceError("Provenance source_id must not be empty")


def build_provenance(
    *,
    origin: str,
    created_at: datetime,
    source_id: str,
    evidence: tuple[Evidence, ...] = (),
    derived_from: tuple[str, ...] = (),
    version_ids: tuple[str, ...] = (),
) -> Provenance:
    """`docs/79` §5. The one constructor every caller should use --
    named for symmetry with every other `build_*` factory in this
    package, even though `Provenance` has no extra invariant beyond
    what `__post_init__` already validates."""
    return Provenance(
        origin=origin,
        created_at=created_at,
        source_id=source_id,
        evidence=evidence,
        derived_from=derived_from,
        version_ids=version_ids,
    )


def propagate_provenance(
    sources: tuple[Provenance, ...],
    *,
    origin: str,
    source_id: str,
    created_at: datetime,
) -> Provenance:
    """`docs/79` §5. "Provenance propagation" -- builds the
    `Provenance` for something newly derived *from* one or more
    already-provenanced things (a merge, an inference step downstream
    of this package). `derived_from` becomes every source's own
    identity trail (their `derived_from` plus, implicitly, the sources
    themselves are recorded by the caller separately -- this function
    only aggregates *their own* upstream trails, since the sources'
    own ids are not visible from a bare `Provenance`); `evidence`
    becomes the union of every source's own evidence, in source order,
    de-duplicated. Nothing here fabricates evidence that was not
    already present on at least one source."""
    seen_evidence: dict[Evidence, None] = {}
    derived_from: list[str] = []
    seen_derived_from: dict[str, None] = {}
    for source in sources:
        for evidence in source.evidence:
            seen_evidence.setdefault(evidence, None)
        for identifier in source.derived_from:
            if identifier not in seen_derived_from:
                seen_derived_from[identifier] = None
                derived_from.append(identifier)
    return Provenance(
        origin=origin,
        created_at=created_at,
        source_id=source_id,
        evidence=tuple(seen_evidence),
        derived_from=tuple(derived_from),
        version_ids=(),
    )
