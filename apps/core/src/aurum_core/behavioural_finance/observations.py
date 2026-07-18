"""The one-shot creation entry point (`docs/49` §5.2/§7): `register_
observation` reaches only the **first** status (`observed`) -- every
subsequent transition lives in `monitoring.py`, mirroring every prior
module's identical "create reaches the first status only" split.
Always registers -- there is no gate here. Performs "Observation
registration" and "Category assignment" as one act: `observation_type`
is set once here, mirroring every prior module's own primary "type"
field (`relationship_type`, `simulation_type`, `validation_type`).
"""

from datetime import datetime
from decimal import Decimal

from aurum_core.behavioural_finance import events, repository
from aurum_core.behavioural_finance.classification import validate_confidence_score
from aurum_core.common.identifiers import new_id


def register_observation(
    *,
    observation_type: str,
    description: str,
    observed_at: datetime,
    related_assets: tuple[str, ...] = (),
    market_regime: str | None = None,
    confidence_score: Decimal | None = None,
    related_relationships: tuple[str, ...] = (),
    related_hypotheses: tuple[str, ...] = (),
    observation_id: str | None = None,
    notes: str | None = None,
) -> repository.Observation:
    """`docs/49` §5.2. Always registers -- no significance gate exists
    this milestone (ADR-0033 Consequences item 3). `market_regime` is
    an opaque, caller-supplied string -- never fetched from
    `intelligence.RegimeEngine` (ADR-0033 Context)."""
    if confidence_score is not None:
        validate_confidence_score(confidence_score)
    resolved_id = observation_id or new_id()
    repository.insert_observation(
        observation_id=resolved_id,
        observation_type=observation_type,
        description=description,
        related_assets=related_assets,
        market_regime=market_regime,
        related_relationships=related_relationships,
        related_hypotheses=related_hypotheses,
        observed_at=observed_at,
        notes=notes,
    )
    events.record_event(
        observation_id=resolved_id,
        kind="OBSERVED",
        payload={
            "observation_type": observation_type,
            "description": description,
            "confidence_score": (
                str(confidence_score) if confidence_score is not None else None
            ),
        },
        recorded_at=observed_at,
    )
    return repository.assemble_observation(resolved_id)
