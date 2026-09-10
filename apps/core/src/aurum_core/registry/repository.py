"""Registry's public read/write interface (docs/03 §3: "insert-only for
versions; state transitions logged"). Other modules (`pipeline`) import
from `aurum_core.registry` (this module's re-exports), never
`aurum_core.registry.models`/`db` directly.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from aurum_contracts import DecimalValue
from sqlalchemy import select

from aurum_core.common.identifiers import new_id
from aurum_core.registry.db import session_scope
from aurum_core.registry.models import (
    ConfigurationVersion,
    DatasetSnapshotManifest,
    Parameter,
    ParameterVersion,
    StrategyRegistration,
    StrategyStateEvent,
    TransformationVersion,
)

PHASE1_EMPTY_CONFIGURATION_VERSION = "phase1-empty-config-v1"

_VALID_IMPLEMENTATION_STATUSES = frozenset({"not_implemented", "implemented"})
_VALID_VALIDATION_STATUSES = frozenset(
    {
        "not_yet_validated",
        "registered",
        "validated",
        "shadow",
        "challenger",
        "champion",
        "rejected",
        "insufficient_evidence",
        "retired",
        "rolled_back",
    }
)
_VALID_RESEARCH_STATUSES = frozenset(
    {
        "not_yet_researched",
        "research_in_progress",
        "insufficient_evidence",
        "candidate_for_shadow_research",
        "reject",
    }
)
_VALID_HEALTH_STATES = frozenset({"healthy", "watch", "degraded", "suspended"})
_VALID_ACTIVATION_STATES = frozenset({"unavailable", "research_only", "live_eligible"})


class ParameterVersionConflictError(RuntimeError):
    """Raised when a `parameter_id` — or a `(parameter_id, version)` pair —
    that already has a row on record is re-registered with *different*
    values: the key says "this is the same parameter", the fields say
    otherwise. Never silently reconciled and never applied as an update
    (P-06, ADR-0012). The remedy is always to **register a new version**
    (or, for a catalogue entry, a new `parameter_id`), never to edit the
    row that exists.

    Mirrors `marketdata.dataset_certification.DatasetIdentityConflictError`,
    which draws the same distinction for dataset content.
    """


def _bound_matches(
    requested: DecimalValue | None, *, mantissa: int | None, scale: int | None
) -> bool:
    """Whether a stored `(mantissa, scale)` bound is the one presented.

    Structural, not numeric: a scale change *is* a value change, so
    `0.10` (mantissa 10, scale 2) and `0.100` (mantissa 100, scale 3) are
    different bounds even though both equal one tenth. The registry
    stores both components, so a precision re-declaration is part of the
    recorded value and must not pass silently.
    """
    if requested is None:
        return mantissa is None and scale is None
    return requested.mantissa == mantissa and requested.scale == scale


def _parameter_conflicts(
    existing: Parameter,
    *,
    display_alias: str,
    owner_module: str,
    unit: str,
    allowed_min: DecimalValue | None,
    allowed_max: DecimalValue | None,
) -> list[str]:
    """Every field whose stored value differs from the presented one.

    `description` is deliberately excluded: it is prose for a human
    reader, not part of the parameter's identity, and re-wording it is
    not a registry change. Every difference is collected rather than
    raising on the first, so one message names them all — the same
    accumulate-then-report discipline `scripts/rsk08_conformance_report.
    py` uses for provenance faults.
    """
    conflicts: list[str] = []
    if existing.display_alias != display_alias:
        conflicts.append(
            f"display_alias={existing.display_alias!r} (presented {display_alias!r})"
        )
    if existing.owner_module != owner_module:
        conflicts.append(
            f"owner_module={existing.owner_module!r} (presented {owner_module!r})"
        )
    if existing.unit != unit:
        conflicts.append(f"unit={existing.unit!r} (presented {unit!r})")
    if not _bound_matches(
        allowed_min,
        mantissa=existing.allowed_min_mantissa,
        scale=existing.allowed_min_scale,
    ):
        conflicts.append(
            f"allowed_min=(mantissa={existing.allowed_min_mantissa!r}, "
            f"scale={existing.allowed_min_scale!r}) (presented {allowed_min!r})"
        )
    if not _bound_matches(
        allowed_max,
        mantissa=existing.allowed_max_mantissa,
        scale=existing.allowed_max_scale,
    ):
        conflicts.append(
            f"allowed_max=(mantissa={existing.allowed_max_mantissa!r}, "
            f"scale={existing.allowed_max_scale!r}) (presented {allowed_max!r})"
        )
    return conflicts


def ensure_phase1_empty_configuration_version() -> str:
    """Idempotently seed the one configuration version Milestone 1 needs:
    the empty Phase-1 pipeline config (zero strategies enabled).

    Idempotent-insert, not update-if-exists: if the row is already
    present this is a no-op read; if absent, exactly one row is ever
    inserted for this version string (insert-only, docs/02 P-06).
    """
    with session_scope() as session:
        existing = session.get(ConfigurationVersion, PHASE1_EMPTY_CONFIGURATION_VERSION)
        if existing is not None:
            return existing.version
        row = ConfigurationVersion(
            version=PHASE1_EMPTY_CONFIGURATION_VERSION,
            description="Phase 1 walking-skeleton default: zero strategies enabled.",
            payload={"enabled_strategies": []},
            created_at=datetime.now(UTC),
        )
        session.add(row)
        session.flush()
        return row.version


class ConfigurationVersionConflictError(RuntimeError):
    """A `version` already on record was re-registered with a different
    payload. Configuration versions are immutable (P-06): enabling or
    disabling a strategy is always a *new* version, never an edit of the
    one a recorded decision's fingerprint already resolves to (docs/04
    §8). Same discipline as `ParameterVersionConflictError`."""


def register_configuration_version(
    *, version: str, description: str, enabled_strategies: Sequence[str]
) -> str:
    """Register a real pipeline configuration version (docs/03 §9).

    Until this existed, `ensure_phase1_empty_configuration_version` was the
    only writer of a configuration version anywhere, and it writes
    `{"enabled_strategies": []}` — so no production path could enable a
    strategy at all, and every coordinator run took the
    `NO_STRATEGIES_ENABLED` branch. `research.backtest`, `paper.broker` and
    `shadow.runner` all inherited that.

    Insert-only and idempotent on an identical payload; re-registering the
    same `version` with a different strategy list raises
    `ConfigurationVersionConflictError` rather than silently keeping either.
    """
    payload = {"enabled_strategies": list(enabled_strategies)}
    with session_scope() as session:
        existing = session.get(ConfigurationVersion, version)
        if existing is not None:
            if existing.payload != payload:
                raise ConfigurationVersionConflictError(
                    f"configuration version {version!r} is already registered with "
                    f"{existing.payload!r}, but this registration presents "
                    f"{payload!r} — a configuration version is immutable "
                    f"(P-06). Register a new version instead; this is never "
                    f"silently reconciled."
                )
            return existing.version
        session.add(
            ConfigurationVersion(
                version=version,
                description=description,
                payload=payload,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return version


def ensure_dataset_snapshot_manifest(
    *,
    instrument: str,
    content_hash: str,
    row_count: int,
    created_by: str,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    candle_build_version: str | None = None,
    normalisation_version: str | None = None,
    feature_vector_schema_version: str | None = None,
    holdout_start: datetime | None = None,
) -> str:
    """Idempotently seed a snapshot manifest for a given dataset, keyed by
    its content hash (docs/04 §6: "two runs referencing the same manifest
    see byte-identical data forever"). A dataset with the same content
    hash always resolves to the same manifest_id — never a new row per
    test run. The optional fields (added Milestone 3 for `research`'s
    feature/regime snapshots) are ignored on an idempotent hit — the
    *first* registration of a given content hash is authoritative,
    exactly like every other insert-only registry row.
    """
    with session_scope() as session:
        existing = session.execute(
            select(DatasetSnapshotManifest).where(
                DatasetSnapshotManifest.content_hash == content_hash
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.manifest_id
        manifest_id = new_id()
        row = DatasetSnapshotManifest(
            manifest_id=manifest_id,
            instrument=instrument,
            content_hash=content_hash,
            row_count=row_count,
            created_at=datetime.now(UTC),
            created_by=created_by,
            start_time=start_time,
            end_time=end_time,
            candle_build_version=candle_build_version,
            normalisation_version=normalisation_version,
            feature_vector_schema_version=feature_vector_schema_version,
            holdout_start=holdout_start,
        )
        session.add(row)
        session.flush()
        return manifest_id


def get_dataset_snapshot_manifest(manifest_id: str) -> dict[str, Any]:
    with session_scope() as session:
        row = session.get(DatasetSnapshotManifest, manifest_id)
        if row is None:
            raise LookupError(f"no dataset_snapshot_manifest {manifest_id!r}")
        return {
            "manifest_id": row.manifest_id,
            "instrument": row.instrument,
            "content_hash": row.content_hash,
            "row_count": row.row_count,
            "created_at": row.created_at,
            "created_by": row.created_by,
            "start_time": row.start_time,
            "end_time": row.end_time,
            "candle_build_version": row.candle_build_version,
            "normalisation_version": row.normalisation_version,
            "feature_vector_schema_version": row.feature_vector_schema_version,
            "holdout_start": row.holdout_start,
        }


def get_configuration_version_payload(version: str) -> dict[str, Any]:
    with session_scope() as session:
        row = session.get(ConfigurationVersion, version)
        if row is None:
            raise LookupError(f"no configuration_version {version!r} in registry")
        return dict(row.payload)


def ensure_transformation_version(
    *, module: str, transformation_name: str, version: str, description: str
) -> str:
    """Idempotently register a transformation version (docs/04 §7).
    Keyed by `(module, transformation_name, version)`: registering the
    same triple twice is a no-op read, never a second row (insert-only,
    docs/02 P-06). Returns the surrogate `id` other tables may reference.
    """
    with session_scope() as session:
        existing = session.execute(
            select(TransformationVersion).where(
                TransformationVersion.module == module,
                TransformationVersion.transformation_name == transformation_name,
                TransformationVersion.version == version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.id
        row_id = new_id()
        session.add(
            TransformationVersion(
                id=row_id,
                module=module,
                transformation_name=transformation_name,
                version=version,
                description=description,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return row_id


def get_transformation_version(
    *, module: str, transformation_name: str, version: str
) -> dict[str, Any]:
    with session_scope() as session:
        row = session.execute(
            select(TransformationVersion).where(
                TransformationVersion.module == module,
                TransformationVersion.transformation_name == transformation_name,
                TransformationVersion.version == version,
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no transformation_version for module={module!r}, "
                f"transformation_name={transformation_name!r}, version={version!r}"
            )
        return {
            "id": row.id,
            "module": row.module,
            "transformation_name": row.transformation_name,
            "version": row.version,
            "description": row.description,
            "created_at": row.created_at,
        }


def ensure_parameter(
    *,
    parameter_id: str,
    display_alias: str,
    owner_module: str,
    description: str,
    unit: str,
    allowed_min: DecimalValue | None = None,
    allowed_max: DecimalValue | None = None,
) -> str:
    """Idempotently register a parameter's stable catalogue entry
    (ADR-0012). `parameter_id` (e.g. `"FP-0001"`) is never reused, even
    after deprecation — registering the same id twice with the same
    fields is a no-op read, never a second row or a silent field update
    (insert-only, docs/02 P-06).

    Presenting an *already-registered* id with different fields is a
    caller bug (reusing an id for a different parameter), and is now
    **detected** rather than merely disclaimed: it raises
    `ParameterVersionConflictError`. `display_alias`, `owner_module`,
    `unit`, `allowed_min` and `allowed_max` are compared;
    `description` is not (see `_parameter_conflicts`).
    """
    with session_scope() as session:
        existing = session.get(Parameter, parameter_id)
        if existing is not None:
            conflicts = _parameter_conflicts(
                existing,
                display_alias=display_alias,
                owner_module=owner_module,
                unit=unit,
                allowed_min=allowed_min,
                allowed_max=allowed_max,
            )
            if conflicts:
                raise ParameterVersionConflictError(
                    f"parameter_id={parameter_id!r} is already registered with "
                    f"{'; '.join(conflicts)} — a catalogue entry is immutable "
                    f"(P-06, ADR-0012). Register a new parameter_id for a "
                    f"genuinely different parameter; this is never silently "
                    f"reconciled. (`description` is not compared.)"
                )
            return existing.parameter_id
        session.add(
            Parameter(
                parameter_id=parameter_id,
                display_alias=display_alias,
                owner_module=owner_module,
                description=description,
                unit=unit,
                allowed_min_mantissa=allowed_min.mantissa if allowed_min else None,
                allowed_min_scale=allowed_min.scale if allowed_min else None,
                allowed_max_mantissa=allowed_max.mantissa if allowed_max else None,
                allowed_max_scale=allowed_max.scale if allowed_max else None,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return parameter_id


def get_parameter(parameter_id: str) -> dict[str, Any]:
    with session_scope() as session:
        row = session.get(Parameter, parameter_id)
        if row is None:
            raise LookupError(f"no parameter {parameter_id!r} in registry")
        allowed_min = (
            DecimalValue(mantissa=row.allowed_min_mantissa, scale=row.allowed_min_scale)
            if row.allowed_min_mantissa is not None
            and row.allowed_min_scale is not None
            else None
        )
        allowed_max = (
            DecimalValue(mantissa=row.allowed_max_mantissa, scale=row.allowed_max_scale)
            if row.allowed_max_mantissa is not None
            and row.allowed_max_scale is not None
            else None
        )
        return {
            "parameter_id": row.parameter_id,
            "display_alias": row.display_alias,
            "owner_module": row.owner_module,
            "description": row.description,
            "unit": row.unit,
            "allowed_min": allowed_min,
            "allowed_max": allowed_max,
            "created_at": row.created_at,
        }


def register_parameter_version(
    *, parameter_id: str, version: str, value: DecimalValue, description: str
) -> str:
    """Idempotently register a parameter's versioned value (ADR-0012).
    Keyed by `(parameter_id, version)`: registering the same pair twice
    with the same value is a no-op read. Changing a value is always a
    *new version*, never an update (P-06) — `parameter_id` must already
    be registered via `ensure_parameter`.

    Re-registering an existing `(parameter_id, version)` with a
    *different* value raises `ParameterVersionConflictError` rather than
    silently keeping the stored one. Comparison is structural: a scale
    change is a value change, so `0.10` and `0.100` conflict.
    `description` is not compared.
    """
    with session_scope() as session:
        if session.get(Parameter, parameter_id) is None:
            raise LookupError(
                f"cannot register a version for unknown parameter_id {parameter_id!r} "
                f"— call ensure_parameter first"
            )
        existing = session.execute(
            select(ParameterVersion).where(
                ParameterVersion.parameter_id == parameter_id,
                ParameterVersion.version == version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            if (
                existing.value_mantissa != value.mantissa
                or existing.value_scale != value.scale
            ):
                stored = DecimalValue(
                    mantissa=existing.value_mantissa, scale=existing.value_scale
                )
                raise ParameterVersionConflictError(
                    f"parameter_id={parameter_id!r} version={version!r} is already "
                    f"registered with value {stored.as_decimal_string()} "
                    f"(mantissa={existing.value_mantissa}, "
                    f"scale={existing.value_scale}), but this registration presents "
                    f"{value.as_decimal_string()} (mantissa={value.mantissa}, "
                    f"scale={value.scale}) — a version's value is immutable "
                    f"(P-06, ADR-0012). Register a new version for a genuinely new "
                    f"value; this is never silently reconciled. Comparison is "
                    f"structural, so a scale change is a value change. "
                    f"(`description` is not compared.)"
                )
            return existing.id
        row_id = new_id()
        session.add(
            ParameterVersion(
                id=row_id,
                parameter_id=parameter_id,
                version=version,
                value_mantissa=value.mantissa,
                value_scale=value.scale,
                description=description,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return row_id


def get_parameter_value(*, parameter_id: str, version: str) -> DecimalValue:
    with session_scope() as session:
        row = session.execute(
            select(ParameterVersion).where(
                ParameterVersion.parameter_id == parameter_id,
                ParameterVersion.version == version,
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no parameter_version for parameter_id={parameter_id!r}, "
                f"version={version!r}"
            )
        return DecimalValue(mantissa=row.value_mantissa, scale=row.value_scale)


def register_strategy(
    *,
    strategy_id: str,
    version: str,
    implementation_status: str,
    supported_regimes: list[str],
    prohibited_regimes: list[str],
    supported_sessions: list[str],
    required_features: list[str],
    required_market_context: list[str],
    required_news_context: list[str],
) -> str:
    """Idempotently register a strategy's structural catalogue entry
    (Milestone 5 Strategy Registry). Natural key `(strategy_id,
    version)`: registering the same pair twice is a no-op read, never a
    second row — a genuine requirement change is always a new version.
    """
    if implementation_status not in _VALID_IMPLEMENTATION_STATUSES:
        raise ValueError(
            f"implementation_status must be one of {sorted(_VALID_IMPLEMENTATION_STATUSES)}, "
            f"got {implementation_status!r}"
        )
    with session_scope() as session:
        existing = session.execute(
            select(StrategyRegistration).where(
                StrategyRegistration.strategy_id == strategy_id,
                StrategyRegistration.version == version,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.id
        row_id = new_id()
        session.add(
            StrategyRegistration(
                id=row_id,
                strategy_id=strategy_id,
                version=version,
                implementation_status=implementation_status,
                supported_regimes=supported_regimes,
                prohibited_regimes=prohibited_regimes,
                supported_sessions=supported_sessions,
                required_features=required_features,
                required_market_context=required_market_context,
                required_news_context=required_news_context,
                created_at=datetime.now(UTC),
            )
        )
        session.flush()
        return row_id


def get_strategy(*, strategy_id: str, version: str) -> dict[str, Any]:
    with session_scope() as session:
        row = session.execute(
            select(StrategyRegistration).where(
                StrategyRegistration.strategy_id == strategy_id,
                StrategyRegistration.version == version,
            )
        ).scalar_one_or_none()
        if row is None:
            raise LookupError(
                f"no strategy_registration for strategy_id={strategy_id!r}, version={version!r}"
            )
        return _strategy_row_to_dict(row)


def list_strategies() -> list[dict[str, Any]]:
    with session_scope() as session:
        rows = (
            session.execute(
                select(StrategyRegistration).order_by(StrategyRegistration.strategy_id)
            )
            .scalars()
            .all()
        )
        return [_strategy_row_to_dict(row) for row in rows]


def _strategy_row_to_dict(row: StrategyRegistration) -> dict[str, Any]:
    return {
        "strategy_id": row.strategy_id,
        "version": row.version,
        "implementation_status": row.implementation_status,
        "supported_regimes": list(row.supported_regimes),
        "prohibited_regimes": list(row.prohibited_regimes),
        "supported_sessions": list(row.supported_sessions),
        "required_features": list(row.required_features),
        "required_market_context": list(row.required_market_context),
        "required_news_context": list(row.required_news_context),
        "created_at": row.created_at,
    }


def record_strategy_state_event(
    *,
    strategy_id: str,
    version: str,
    validation_status: str,
    research_status: str,
    health_state: str,
    activation_state: str,
    note: str,
) -> int:
    """Append-only operational-status transition (Milestone 5): the
    *current* state is always the latest event for this `(strategy_id,
    version)` — never a mutation of a prior event or of
    `StrategyRegistration` itself."""
    if validation_status not in _VALID_VALIDATION_STATUSES:
        raise ValueError(
            f"validation_status must be one of {sorted(_VALID_VALIDATION_STATUSES)}, "
            f"got {validation_status!r}"
        )
    if research_status not in _VALID_RESEARCH_STATUSES:
        raise ValueError(
            f"research_status must be one of {sorted(_VALID_RESEARCH_STATUSES)}, "
            f"got {research_status!r}"
        )
    if health_state not in _VALID_HEALTH_STATES:
        raise ValueError(
            f"health_state must be one of {sorted(_VALID_HEALTH_STATES)}, got {health_state!r}"
        )
    if activation_state not in _VALID_ACTIVATION_STATES:
        raise ValueError(
            f"activation_state must be one of {sorted(_VALID_ACTIVATION_STATES)}, "
            f"got {activation_state!r}"
        )
    with session_scope() as session:
        if (
            session.execute(
                select(StrategyRegistration).where(
                    StrategyRegistration.strategy_id == strategy_id,
                    StrategyRegistration.version == version,
                )
            ).scalar_one_or_none()
            is None
        ):
            raise LookupError(
                f"cannot record a state event for unregistered strategy "
                f"strategy_id={strategy_id!r}, version={version!r} — call register_strategy first"
            )
        event = StrategyStateEvent(
            strategy_id=strategy_id,
            version=version,
            validation_status=validation_status,
            research_status=research_status,
            health_state=health_state,
            activation_state=activation_state,
            note=note,
            occurred_at=datetime.now(UTC),
        )
        session.add(event)
        session.flush()
        return event.id


def get_latest_strategy_state(
    *, strategy_id: str, version: str
) -> dict[str, Any] | None:
    """The most recent operational-status event for `(strategy_id,
    version)`, or `None` if no state has ever been recorded (a
    freshly-registered strategy with no state event yet)."""
    with session_scope() as session:
        row = session.execute(
            select(StrategyStateEvent)
            .where(
                StrategyStateEvent.strategy_id == strategy_id,
                StrategyStateEvent.version == version,
            )
            .order_by(
                StrategyStateEvent.occurred_at.desc(), StrategyStateEvent.id.desc()
            )
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        return {
            "validation_status": row.validation_status,
            "research_status": row.research_status,
            "health_state": row.health_state,
            "activation_state": row.activation_state,
            "note": row.note,
            "occurred_at": row.occurred_at,
        }
