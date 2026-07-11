"""RegimeEngine (DOC-17 §6-§9; Milestone 3) — **regime research
infrastructure only.**

DOC-17 §6 defines the classifier as one pure function:
`(feature_vector, previous_regime_state, config_version) -> regime_record`.
`classify()` below is exactly that function — and it always returns
`"uncertain"`. This is not a stub standing in for real logic: **B-06 is
open** (docs/17 §4.3 — every `RP-01`..`RP-21` threshold is explicitly
unset, owned by a not-yet-written `docs/10`), so there is no condition
set this engine could evaluate a candidate regime against. RE-P11 makes
`Uncertain` the *mandatory* fallback for exactly this situation ("no
regime's conditions are satisfied" — vacuously true when no conditions
exist to satisfy).

**Tier B (`accumulation`, `distribution`) is structurally unreachable,
not merely disabled**: there is no branch anywhere below that assigns
`regime` to anything other than the literal `"uncertain"`. Reaching Tier
A or Tier B requires writing the condition-evaluation logic DOC-17 §6.1
describes ("Rule-based hierarchical evaluation... condition sets are
config data") against a real `config_version` — that is out of this
milestone's scope by direct instruction ("do not activate unvalidated
classification thresholds... do not pretend the classifier is
operational") and remains gated on B-06's resolution.
"""

from datetime import datetime

from aurum_contracts import DecimalValue, FeatureVector, RegimeId, RegimeRecord
from sqlalchemy import select

from aurum_core.common.time import require_utc
from aurum_core.intelligence.db import session_scope
from aurum_core.intelligence.identity import (
    compute_classification_ref,
    compute_feature_vector_ref,
)
from aurum_core.intelligence.models import RegimeRecordRow

CURRENT_TAXONOMY_VERSION = "v1"
"""ADR-0002's ten-regime, two-tier taxonomy."""

CURRENT_REGIME_ENGINE_VERSION = "v1"

UNCONFIGURED_REGIME_CONFIG_VERSION = "v0-unconfigured"
"""There is no approved threshold config yet (B-06 open) — this is an
explicit, honestly-named "empty configuration" version string (the same
pattern `registry.PHASE1_EMPTY_CONFIGURATION_VERSION` uses for Phase 1's
zero-strategies config), never a fabricated placeholder value."""

_NO_THRESHOLDS_REASON = (
    "RP-01..RP-21 thresholds unset (B-06 open, docs/17 §4.3) — no condition "
    "set exists to evaluate; RE-P11 mandatory fallback to Uncertain"
)


class RegimeEngine:
    """DOC-17 §6's classifier. `classify()` is a pure function — no I/O,
    no randomness, no wall clock (RE-P1); persistence is a separate
    concern (`persist_regime_record`), exactly mirroring how
    `intelligence.features`' pure computation is separate from
    `intelligence.engine.FeatureEngine`'s orchestration."""

    def classify(
        self,
        *,
        feature_vector: FeatureVector,
        previous_regime_record: RegimeRecord | None,
    ) -> RegimeRecord:
        previous_regime: RegimeId | None = (
            previous_regime_record.regime
            if previous_regime_record is not None
            else None
        )
        dwell_count = (
            previous_regime_record.dwell_count + 1
            if previous_regime_record is not None
            and previous_regime_record.regime == "uncertain"
            else 0
        )
        return RegimeRecord(
            regime="uncertain",
            taxonomy_version=CURRENT_TAXONOMY_VERSION,
            engine_version=CURRENT_REGIME_ENGINE_VERSION,
            config_version=UNCONFIGURED_REGIME_CONFIG_VERSION,
            feature_vector_schema_version=feature_vector.vector_schema_version,
            evaluation_time=feature_vector.evaluation_time,
            feature_vector_ref=compute_feature_vector_ref(
                instrument=feature_vector.instrument,
                evaluation_time=feature_vector.evaluation_time,
                vector_schema_version=feature_vector.vector_schema_version,
            ),
            condition_trace=(_NO_THRESHOLDS_REASON,),
            scores=(),
            previous_regime=previous_regime,
            dwell_count=dwell_count,
            from_regime=None,
            classification_ref=compute_classification_ref(
                instrument=feature_vector.instrument,
                taxonomy_version=CURRENT_TAXONOMY_VERSION,
                evaluation_time=feature_vector.evaluation_time,
                engine_version=CURRENT_REGIME_ENGINE_VERSION,
                config_version=UNCONFIGURED_REGIME_CONFIG_VERSION,
            ),
        )


def persist_regime_record(*, record: RegimeRecord, instrument: str) -> int:
    """Append-only persistence (RE-P9: "every classification persisted
    with inputs, version, reasons"). Idempotent on `classification_ref`
    (its own unique key, ADR-0011) — re-persisting the same
    deterministically-constructed ref is a no-op, matching every other
    insert-only table in this project (P-06)."""
    with session_scope() as session:
        existing = session.execute(
            select(RegimeRecordRow).where(
                RegimeRecordRow.classification_ref == record.classification_ref
            )
        ).scalar_one_or_none()
        if existing is not None:
            return existing.id
        row = RegimeRecordRow(
            classification_ref=record.classification_ref,
            instrument=instrument,
            regime=record.regime,
            taxonomy_version=record.taxonomy_version,
            engine_version=record.engine_version,
            config_version=record.config_version,
            feature_vector_schema_version=record.feature_vector_schema_version,
            evaluation_time=record.evaluation_time,
            feature_vector_ref=record.feature_vector_ref,
            condition_trace=list(record.condition_trace),
            scores={
                regime_id: {"mantissa": score.mantissa, "scale": score.scale}
                for regime_id, score in record.scores
            },
            previous_regime=record.previous_regime,
            dwell_count=record.dwell_count,
            from_regime=record.from_regime,
            created_at=record.evaluation_time,
        )
        session.add(row)
        session.flush()
        return row.id


def get_latest_regime_record(
    *, instrument: str, evaluation_time: datetime
) -> RegimeRecord | None:
    """The latest persisted `RegimeRecord` for `instrument` with
    `evaluation_time <= evaluation_time` — the read half `RegimeEngine`
    needs to supply `previous_regime_record` for the next classification
    (DOC-17 §6: "the previous regime record is itself an auditable
    input"). `None` if this instrument has never been classified at or
    before this instant."""
    require_utc(evaluation_time, field_name="evaluation_time")
    with session_scope() as session:
        row = session.execute(
            select(RegimeRecordRow)
            .where(
                RegimeRecordRow.instrument == instrument,
                RegimeRecordRow.evaluation_time <= evaluation_time,
            )
            .order_by(RegimeRecordRow.evaluation_time.desc())
            .limit(1)
        ).scalar_one_or_none()
        if row is None:
            return None
        return _row_to_record(row)


def _row_to_record(row: RegimeRecordRow) -> RegimeRecord:
    return RegimeRecord(
        regime=row.regime,  # type: ignore[arg-type]
        taxonomy_version=row.taxonomy_version,
        engine_version=row.engine_version,
        config_version=row.config_version,
        feature_vector_schema_version=row.feature_vector_schema_version,
        evaluation_time=row.evaluation_time,
        feature_vector_ref=row.feature_vector_ref,  # type: ignore[arg-type]
        condition_trace=tuple(row.condition_trace),
        scores=tuple(
            (regime_id, DecimalValue(mantissa=score["mantissa"], scale=score["scale"]))  # type: ignore[misc]
            for regime_id, score in row.scores.items()
        ),
        previous_regime=row.previous_regime,  # type: ignore[arg-type]
        dwell_count=row.dwell_count,
        from_regime=row.from_regime,  # type: ignore[arg-type]
        classification_ref=row.classification_ref,  # type: ignore[arg-type]
    )
