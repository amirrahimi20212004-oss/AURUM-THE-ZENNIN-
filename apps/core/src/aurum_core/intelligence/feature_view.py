"""`FeatureView` — the read-only, time-bounded accessor over *already
persisted* feature values/vectors (docs/03 §6's `MarketView` pattern,
applied to `intelligence`'s own tables).

This is deliberately **not** a method added to
`marketdata.market_view.MarketView`: docs/03 §4's import matrix allows
`intelligence` to import `marketdata` but forbids the reverse (enforced
by the `"marketdata may not reach ... intelligence"` import-linter
contract, `apps/core/pyproject.toml`), so `MarketView` itself can never
know this module's types exist. `FeatureView` is the *feature-serving
half* of what a future composite market/feature view (built by
`pipeline`, once strategies exist, by composing `marketdata.MarketView`
with this class) would combine with `marketdata`'s candle-serving half —
today, a `pipeline`/`research` consumer constructs both explicitly.

Like `MarketView`, this class is constructed with a fixed
`evaluation_time` and can only ever serve rows at-or-before it — but
unlike `MarketView`, it never computes anything itself; a `None` return
means "not computed (yet or ever)," which is itself meaningful (a
consumer must not confuse it with `UNAVAILABLE` status, which means a
computation *was attempted* and failed to find data).
"""

from dataclasses import dataclass
from datetime import datetime

from aurum_contracts import (
    CandleId,
    DecimalValue,
    FeatureId,
    FeatureValue,
    FeatureValueEntry,
    FeatureVector,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from aurum_core.common.time import require_utc
from aurum_core.intelligence.db import session_scope
from aurum_core.intelligence.models import FeatureValueRow, FeatureVectorRow


@dataclass(frozen=True, slots=True)
class ServedFeatureValue:
    entry: FeatureValueEntry
    source_candle_ids: tuple[str, ...]
    engine_version: str
    evaluation_time: datetime


def _row_to_value(row: FeatureValueRow) -> FeatureValue:
    if row.status != "OK":
        return None
    if row.value_mantissa is not None and row.value_scale is not None:
        return DecimalValue(mantissa=row.value_mantissa, scale=row.value_scale)
    if row.value_int is not None:
        return row.value_int
    return row.value_str


class FeatureView:
    """One evaluation instant's worth of read-only access to persisted
    `intelligence.feature_values`/`feature_vectors` rows. Framework
    constructed, fixed `evaluation_time` (P-02), exactly like
    `marketdata.MarketView`."""

    def __init__(self, *, evaluation_time: datetime) -> None:
        require_utc(evaluation_time, field_name="evaluation_time")
        self._evaluation_time = evaluation_time

    @property
    def evaluation_time(self) -> datetime:
        return self._evaluation_time

    def feature(
        self, *, feature_id: str, version: str, instrument: str
    ) -> ServedFeatureValue | None:
        """The latest persisted value for `(feature_id, version,
        instrument)` with `evaluation_time <= self.evaluation_time` —
        consumers bind to an explicit `(feature_id, version)` pair
        (DOC-18 §6), never "latest version". Returns `None` if this
        feature was never computed at or before this instant."""
        with session_scope() as session:
            row = session.execute(
                select(FeatureValueRow)
                .where(
                    FeatureValueRow.feature_id == feature_id,
                    FeatureValueRow.definition_version == version,
                    FeatureValueRow.instrument == instrument,
                    FeatureValueRow.evaluation_time <= self._evaluation_time,
                )
                .order_by(FeatureValueRow.evaluation_time.desc())
                .limit(1)
            ).scalar_one_or_none()
            if row is None:
                return None
            return ServedFeatureValue(
                entry=FeatureValueEntry(
                    feature_id=FeatureId(row.feature_id),
                    definition_version=row.definition_version,
                    value=_row_to_value(row),
                    status=row.status,  # type: ignore[arg-type]
                ),
                source_candle_ids=tuple(row.source_candle_ids),
                engine_version=row.engine_version,
                evaluation_time=row.evaluation_time,
            )

    def feature_vector(
        self, *, instrument: str, vector_schema_version: str
    ) -> FeatureVector | None:
        """The latest persisted `FeatureVector` for `(instrument,
        vector_schema_version)` with `evaluation_time <=
        self.evaluation_time`, reassembled from its lineage
        `feature_value_ids` — never recomputed. `None` if no vector was
        ever persisted at or before this instant."""
        with session_scope() as session:
            vector_row = session.execute(
                select(FeatureVectorRow)
                .where(
                    FeatureVectorRow.instrument == instrument,
                    FeatureVectorRow.vector_schema_version == vector_schema_version,
                    FeatureVectorRow.evaluation_time <= self._evaluation_time,
                )
                .order_by(FeatureVectorRow.evaluation_time.desc())
                .limit(1)
            ).scalar_one_or_none()
            if vector_row is None:
                return None
            return _assemble_vector(session, vector_row)


def load_feature_vector_by_ref(feature_vector_ref: str) -> FeatureVector | None:
    """The persisted `FeatureVector` for an exact `feature_vector_ref`
    (deterministically constructed from `(instrument, evaluation_time,
    vector_schema_version)`, `intelligence.identity`), or `None` if it
    has never been computed. This is `FeatureEngine`'s own idempotency
    check — recomputing the identical vector must reassemble the
    existing rows, never insert a duplicate (docs/04 §6, T-REPLAY)."""
    with session_scope() as session:
        vector_row = session.execute(
            select(FeatureVectorRow).where(
                FeatureVectorRow.feature_vector_ref == feature_vector_ref
            )
        ).scalar_one_or_none()
        if vector_row is None:
            return None
        return _assemble_vector(session, vector_row)


def _assemble_vector(session: Session, vector_row: FeatureVectorRow) -> FeatureVector:
    value_rows = {
        row.id: row
        for row in session.execute(
            select(FeatureValueRow).where(
                FeatureValueRow.id.in_(vector_row.feature_value_ids)
            )
        )
        .scalars()
        .all()
    }
    entries = tuple(
        FeatureValueEntry(
            feature_id=FeatureId(value_rows[row_id].feature_id),
            definition_version=value_rows[row_id].definition_version,
            value=_row_to_value(value_rows[row_id]),
            status=value_rows[row_id].status,  # type: ignore[arg-type]
        )
        for row_id in vector_row.feature_value_ids
    )
    return FeatureVector(
        instrument=vector_row.instrument,
        evaluation_time=vector_row.evaluation_time,
        vector_schema_version=vector_row.vector_schema_version,
        entries=entries,
        source_candle_ids=tuple(
            CandleId(candle_id) for candle_id in vector_row.source_candle_ids
        ),
        dataset_versions=vector_row.dataset_versions,
    )


def build_feature_view(*, evaluation_time: datetime) -> FeatureView:
    """The one documented construction path, mirroring
    `marketdata.build_market_view` — a plain constructor call today, a
    named factory so future construction can grow (e.g. dataset-manifest
    scoping) without changing every call site."""
    return FeatureView(evaluation_time=evaluation_time)
