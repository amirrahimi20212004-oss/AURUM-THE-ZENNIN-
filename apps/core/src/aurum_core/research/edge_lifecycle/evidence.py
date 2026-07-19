"""`add_edge_evidence` (`docs/62` §5.3, ADR-0046) -- records one
immutable piece of supporting evidence and, on the first time a
`candidate` edge's own accumulated evidence count reaches
`params.min_evidence_count`, advances it to `validated`.

`analysis_type` is an open, documented-not-validated string
(`KNOWN_ANALYSIS_TYPES`) -- a closed vocabulary would itself violate
the instruction's own "must support future analysis types without
modification" requirement (ADR-0046 Context). `analysis_reference` is
an opaque pointer into whichever analysis produced it (a
`correlation_result_id`/`cointegration_result_id`/`lead_lag_result_id`/
`regime_result_id`, or a future analysis type's own identifier) --
never validated to exist, never dereferenced.
"""

from datetime import datetime

from aurum_core.common.identifiers import new_id
from aurum_core.research.edge_lifecycle import events, repository
from aurum_core.research.edge_lifecycle.health import EdgeLifecycleParameters
from aurum_core.research.edge_lifecycle.lifecycle import EdgeLifecycleError

KNOWN_ANALYSIS_TYPES: frozenset[str] = frozenset(
    {"correlation", "cointegration", "lead_lag", "regime"}
)
"""Documentation only, per `docs/62` §3.2 -- never validated against by
`add_edge_evidence`. Explicitly non-exhaustive: future analysis types
are supported without any change to this module."""


def add_edge_evidence(
    *,
    edge_id: str,
    analysis_type: str,
    analysis_reference: str,
    at: datetime,
    edge_evidence_id: str | None = None,
    params: EdgeLifecycleParameters | None = None,
) -> repository.EdgeEvidence:
    """`docs/62` §5.3. Raises `LookupError` if `edge_id` does not
    exist, `EdgeLifecycleError` if the edge is already `retired`."""
    current = repository.assemble_edge(edge_id)
    if current.status == "retired":
        raise EdgeLifecycleError(
            "add_edge_evidence requires a non-retired edge, got 'retired'"
        )
    resolved_params = params or EdgeLifecycleParameters()

    resolved_edge_evidence_id = edge_evidence_id or new_id()
    repository.insert_edge_evidence(
        edge_evidence_id=resolved_edge_evidence_id,
        edge_id=edge_id,
        analysis_type=analysis_type,
        analysis_reference=analysis_reference,
        recorded_at=at,
    )
    events.record_event(
        edge_id=edge_id,
        kind="EdgeEvidenceAdded",
        payload={
            "edge_evidence_id": resolved_edge_evidence_id,
            "analysis_type": analysis_type,
        },
        recorded_at=at,
    )

    if current.status == "candidate":
        evidence_count = len(repository.list_edge_evidence(edge_id))
        if evidence_count >= resolved_params.min_evidence_count:
            events.record_event(
                edge_id=edge_id,
                kind="EdgeValidated",
                payload={"supporting_evidence_count": evidence_count},
                recorded_at=at,
            )

    return repository.assemble_edge_evidence(resolved_edge_evidence_id)
