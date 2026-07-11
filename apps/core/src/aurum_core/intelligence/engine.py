"""FeatureEngine (DOC-18 §6-§9; Milestone 3) — orchestrates registration,
computation, and lineage-bearing persistence of the foundational feature
set into an immutable, versioned `FeatureVector` (contracts.feature_vector).

Feature *arithmetic* is entirely delegated to `intelligence.features`
(pure functions over `marketdata.ServedCandle` sequences); this module's
own job is orchestration:

1. Fetch candles for the evaluation window via `marketdata.MarketView` —
   the one documented read path into `marketdata` (docs/03 §6). This is
   also where look-ahead protection is inherited from: `MarketView`
   physically cannot serve a candle past its `evaluation_time`, so
   nothing computed here can either (FE-P10).
2. Bind each computed value to its registered `(feature_id,
   definition_version)` (DOC-18 §6) — this is the *only* place candle
   data is turned into feature values platform-wide (DOC-18 §6: "no
   consumer may calculate duplicate features"), enforced structurally by
   there being no other module that imports `intelligence.features`.
3. Persist the result with full lineage (source candle IDs, dataset
   versions) and return the canonical, content-hashed `FeatureVector`.

Not implemented here, by task scope: nothing in this module reads
`RegimeRecord`, applies a threshold, or produces a trading signal — see
`intelligence.regime` for the (non-operational) regime side.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from aurum_contracts import (
    CandleId,
    DecimalValue,
    FeatureId,
    FeatureValueEntry,
    FeatureVector,
)

from aurum_core.intelligence import features as feature_fns
from aurum_core.intelligence.db import session_scope
from aurum_core.intelligence.feature_registry import register_feature
from aurum_core.intelligence.feature_view import load_feature_vector_by_ref
from aurum_core.intelligence.features import ComputedFeature
from aurum_core.intelligence.identity import compute_feature_vector_ref
from aurum_core.intelligence.models import FeatureValueRow, FeatureVectorRow
from aurum_core.marketdata import (
    TIMEFRAME_SECONDS,
    MarketView,
    ServedCandle,
    build_market_view,
)
from aurum_core.registry import (
    ensure_parameter,
    get_parameter_value,
    register_parameter_version,
)

CURRENT_FEATURE_ENGINE_VERSION = "v1"
FEATURE_VECTOR_SCHEMA_VERSION = "fv-v1"
"""DOC-18 §8.1's "vector schema version": the *canonical ordering* of
`_FEATURE_SPECS` below, plus the `(feature_id, version)` set it binds —
any change to either (a new feature added to the vector, a reorder, a
feature version bump) is a new vector schema version, never a silent
edit of this one (docs/04 §8's append-only convention, applied to
schemas)."""

ROLLING_LOOKBACK_PARAMETER_ID = "FP-0001"
"""The one rolling-window length this milestone's foundational features
need (`rolling_range`, `rolling_data_availability`) — registered as a
real `registry.parameters` entry (ADR-0012), not a literal, so a future
change is a new parameter *version*, never a silent edit."""
ROLLING_LOOKBACK_PARAMETER_VERSION = "v1"
DEFAULT_ROLLING_LOOKBACK = 20


@dataclass(frozen=True, slots=True)
class _FeatureSpec:
    feature_id: str
    version: str
    name: str
    purpose: str
    description: str
    inputs: list[str]
    output_type: str
    units: str
    parameters: list[str]
    epistemic_tier: str
    compute: Callable[[Sequence[ServedCandle], int], ComputedFeature]


_FEATURE_SPECS: tuple[_FeatureSpec, ...] = (
    _FeatureSpec(
        feature_id="candle_return",
        version="v1",
        name="Candle Return",
        purpose="Signed price change within one candle.",
        description="close - open of the current candle. No warm-up.",
        inputs=["candle.open", "candle.close"],
        output_type="decimal",
        units="price",
        parameters=[],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.candle_return(candles),
    ),
    _FeatureSpec(
        feature_id="true_range",
        version="v1",
        name="True Range",
        purpose="Wilder's true range, the candle's full traded excursion.",
        description=(
            "max(high-low, abs(high-prev_close), abs(low-prev_close)). "
            "Requires one prior candle; the first candle in any series is WARMUP."
        ),
        inputs=["candle.high", "candle.low", "previous_candle.close"],
        output_type="decimal",
        units="price",
        parameters=[],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.true_range(candles),
    ),
    _FeatureSpec(
        feature_id="rolling_range",
        version="v1",
        name="Rolling Range",
        purpose="N-candle high-low range.",
        description=(
            "max(high) - min(low) over the last FP-0001 candles. Fewer than "
            "FP-0001 candles available is WARMUP."
        ),
        inputs=["candle.high", "candle.low"],
        output_type="decimal",
        units="price",
        parameters=[ROLLING_LOOKBACK_PARAMETER_ID],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.rolling_range(
            candles, lookback=lookback
        ),
    ),
    _FeatureSpec(
        feature_id="candle_body",
        version="v1",
        name="Candle Body",
        purpose="Real body size of the current candle.",
        description="abs(close - open) of the current candle. No warm-up.",
        inputs=["candle.open", "candle.close"],
        output_type="decimal",
        units="price",
        parameters=[],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.candle_body(candles),
    ),
    _FeatureSpec(
        feature_id="candle_upper_wick",
        version="v1",
        name="Candle Upper Wick",
        purpose="Upper wick size of the current candle.",
        description="high - max(open, close) of the current candle. No warm-up.",
        inputs=["candle.open", "candle.high", "candle.close"],
        output_type="decimal",
        units="price",
        parameters=[],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.candle_upper_wick(candles),
    ),
    _FeatureSpec(
        feature_id="candle_lower_wick",
        version="v1",
        name="Candle Lower Wick",
        purpose="Lower wick size of the current candle.",
        description="min(open, close) - low of the current candle. No warm-up.",
        inputs=["candle.open", "candle.low", "candle.close"],
        output_type="decimal",
        units="price",
        parameters=[],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.candle_lower_wick(candles),
    ),
    _FeatureSpec(
        feature_id="distance_from_prev_high",
        version="v1",
        name="Distance From Previous High",
        purpose="Signed distance of the current close from the previous candle's high.",
        description=(
            "close - previous_candle.high. Requires one prior candle; the first "
            "candle in any series is WARMUP."
        ),
        inputs=["candle.close", "previous_candle.high"],
        output_type="decimal",
        units="price",
        parameters=[],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.distance_from_prev_high(candles),
    ),
    _FeatureSpec(
        feature_id="distance_from_prev_low",
        version="v1",
        name="Distance From Previous Low",
        purpose="Signed distance of the current close from the previous candle's low.",
        description=(
            "close - previous_candle.low. Requires one prior candle; the first "
            "candle in any series is WARMUP."
        ),
        inputs=["candle.close", "previous_candle.low"],
        output_type="decimal",
        units="price",
        parameters=[],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.distance_from_prev_low(candles),
    ),
    _FeatureSpec(
        feature_id="session_id",
        version="v1",
        name="Session Context",
        purpose="Descriptive session/time classification of the current candle's close.",
        description=(
            "intelligence.sessions.classify_session(candle.close_time) — "
            "categorical, no tradeability claim (docs/07 §0)."
        ),
        inputs=["candle.close_time"],
        output_type="str",
        units="categorical",
        parameters=[],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.session_id(candles),
    ),
    _FeatureSpec(
        feature_id="rolling_data_availability",
        version="v1",
        name="Rolling Data Availability",
        purpose="Fraction of the requested lookback window actually served.",
        description=(
            "len(candles served) / FP-0001, clamped to 1.0. Always OK, including "
            "0.0 — this is the honest answer, never WARMUP."
        ),
        inputs=["candle.candle_id"],
        output_type="decimal",
        units="ratio",
        parameters=[ROLLING_LOOKBACK_PARAMETER_ID],
        epistemic_tier="F",
        compute=lambda candles, lookback: feature_fns.rolling_data_availability(
            candles, lookback=lookback
        ),
    ),
)

FEATURE_IDS_IN_CANONICAL_ORDER: tuple[str, ...] = tuple(
    spec.feature_id for spec in _FEATURE_SPECS
)


def bootstrap_feature_registry() -> None:
    """Idempotently register every foundational feature definition and
    the one rolling-lookback parameter this milestone's features need
    (ADR-0012). Safe to call repeatedly — every call underneath is an
    idempotent insert (docs/02 P-06); this is not a migration, it is
    catalogue data any environment can (re-)seed identically."""
    ensure_parameter(
        parameter_id=ROLLING_LOOKBACK_PARAMETER_ID,
        display_alias="rolling_lookback",
        owner_module="intelligence",
        description=(
            "Rolling-window length (in candles) shared by rolling_range and "
            "rolling_data_availability — a mechanical computation parameter, "
            "not a trading threshold (ADR-0012)."
        ),
        unit="candles",
        allowed_min=DecimalValue.from_str("1"),
        allowed_max=DecimalValue.from_str("500"),
    )
    register_parameter_version(
        parameter_id=ROLLING_LOOKBACK_PARAMETER_ID,
        version=ROLLING_LOOKBACK_PARAMETER_VERSION,
        value=DecimalValue.from_str(str(DEFAULT_ROLLING_LOOKBACK)),
        description="Initial default rolling lookback for Milestone 3's foundational features.",
    )
    for spec in _FEATURE_SPECS:
        register_feature(
            feature_id=spec.feature_id,
            version=spec.version,
            name=spec.name,
            purpose=spec.purpose,
            description=spec.description,
            inputs=spec.inputs,
            output_type=spec.output_type,
            units=spec.units,
            parameters=spec.parameters,
            config_owner="intelligence",
            research_status="descriptive",
            epistemic_tier=spec.epistemic_tier,
            status="active",
        )


class FeatureEngine:
    """Computes and persists one instrument's `FeatureVector` at one
    evaluation instant. Constructed per-evaluation, like `MarketView`
    itself (no mutable cross-call state beyond what `MarketView`
    already tracks for lineage)."""

    def __init__(
        self, *, instrument: str, timeframe: str, evaluation_time: datetime
    ) -> None:
        if evaluation_time.tzinfo is None:
            raise ValueError("evaluation_time must be UTC-aware")
        self._instrument = instrument
        self._timeframe = timeframe
        self._evaluation_time = evaluation_time
        self._market_view: MarketView = build_market_view(
            evaluation_time=evaluation_time
        )

    def evaluate(self, *, dataset_versions: str) -> FeatureVector:
        """Compute every registered foundational feature and assemble +
        persist the resulting `FeatureVector`. `dataset_versions` is the
        caller-supplied lineage string (e.g. a manifest content hash or
        `candle_build_version|normalisation_version` pair) — this engine
        does not invent one, matching how `MarketView` never invents a
        vendor identifier either.

        Idempotent on `feature_vector_ref` (docs/04 §6, T-REPLAY): a
        second call for the same `(instrument, evaluation_time,
        vector_schema_version)` reassembles and returns the
        already-persisted vector rather than computing/inserting a
        duplicate set of rows.
        """
        feature_vector_ref = compute_feature_vector_ref(
            instrument=self._instrument,
            evaluation_time=self._evaluation_time,
            vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION,
        )
        existing = load_feature_vector_by_ref(feature_vector_ref)
        if existing is not None:
            return existing

        bootstrap_feature_registry()
        lookback = get_parameter_value(
            parameter_id=ROLLING_LOOKBACK_PARAMETER_ID,
            version=ROLLING_LOOKBACK_PARAMETER_VERSION,
        )
        lookback_int = int(lookback.to_decimal())
        # +1: rolling_range/rolling_data_availability need exactly lookback_int
        # candles, but true_range/distance_from_prev_* additionally need one
        # candle *before* the window to serve as "previous" for the earliest
        # entry in it — fetch one extra so those two never WARMUP needlessly
        # at the edge of an otherwise-full window.
        window_candle_count = lookback_int + 1
        window_start = self._evaluation_time - _window_span(
            self._timeframe, window_candle_count
        )
        candles = self._market_view.candles(
            instrument=self._instrument, timeframe=self._timeframe, start=window_start
        )

        entries: list[FeatureValueEntry] = []
        value_row_ids: list[int] = []
        with session_scope() as session:
            for spec in _FEATURE_SPECS:
                result = spec.compute(candles, lookback_int)
                entries.append(
                    FeatureValueEntry(
                        feature_id=FeatureId(spec.feature_id),
                        definition_version=spec.version,
                        value=result.value,
                        status=result.status,  # type: ignore[arg-type]
                    )
                )
                row = _to_value_row(
                    spec,
                    result,
                    instrument=self._instrument,
                    evaluation_time=self._evaluation_time,
                )
                session.add(row)
                session.flush()  # populate row.id (autoincrement) for lineage below
                value_row_ids.append(row.id)

            source_candle_ids = tuple(
                CandleId(candle_id)
                for candle_id in self._market_view.source_candle_ids()
            )
            vector = FeatureVector(
                instrument=self._instrument,
                evaluation_time=self._evaluation_time,
                vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION,
                entries=tuple(entries),
                source_candle_ids=source_candle_ids,
                dataset_versions=dataset_versions,
            )
            session.add(
                FeatureVectorRow(
                    feature_vector_ref=feature_vector_ref,
                    instrument=self._instrument,
                    evaluation_time=self._evaluation_time,
                    vector_schema_version=FEATURE_VECTOR_SCHEMA_VERSION,
                    content_hash=vector.content_hash(),
                    feature_value_ids=value_row_ids,
                    source_candle_ids=list(source_candle_ids),
                    dataset_versions=dataset_versions,
                    created_at=datetime.now(UTC),
                )
            )
        return vector


def _window_span(timeframe: str, candle_count: int) -> timedelta:
    return timedelta(seconds=TIMEFRAME_SECONDS[timeframe] * candle_count)


def _to_value_row(
    spec: _FeatureSpec,
    result: ComputedFeature,
    *,
    instrument: str,
    evaluation_time: datetime,
) -> FeatureValueRow:
    value_mantissa: int | None = None
    value_scale: int | None = None
    value_int: int | None = None
    value_str: str | None = None
    if result.status == "OK":
        if isinstance(result.value, DecimalValue):
            value_mantissa, value_scale = result.value.mantissa, result.value.scale
        elif isinstance(result.value, int):
            value_int = result.value
        elif isinstance(result.value, str):
            value_str = result.value

    return FeatureValueRow(
        feature_id=spec.feature_id,
        definition_version=spec.version,
        instrument=instrument,
        evaluation_time=evaluation_time,
        value_mantissa=value_mantissa,
        value_scale=value_scale,
        value_int=value_int,
        value_str=value_str,
        status=result.status,
        source_candle_ids=list(result.source_candle_ids),
        engine_version=CURRENT_FEATURE_ENGINE_VERSION,
        created_at=datetime.now(UTC),
    )
