"""RegimeEngine (DOC-17 §6-§9; DOC-10 §3-§8; Milestone 9) — a real,
deterministic v1 classifier.

DOC-17 §6 defines the classifier as one pure function:
`(feature_vector, previous_regime_state, config_version) -> regime_record`.
`classify()` below is exactly that function. Unlike the pre-Milestone-9
stub, it is no longer structurally confined to `"uncertain"`: DOC-10 (new
this milestone) supplies a real, documented, priority-ordered condition
set (DOC-10 §5) built entirely from features already computed elsewhere
in this platform (`atr`, `true_range`, `rolling_range`,
`rolling_data_availability`, `ema_close_1h`, and one new trivial feature,
`close_price` — DOC-10 §3.1). No external API, no credential, no
invented market data — every input already exists inside Project Aurum.

**What activation does not change**: every threshold below is a
`[RESEARCH DEFAULT — UNVALIDATED]` value (DOC-10 §4) — B-06 is *further
resolved*, not closed (DOC-10 §9). Every strategy in this repository
remains permanently off live trading via the independent
`activation_state="research_only"` gate (`pipeline.strategy_bootstrap`),
unchanged by this module. Tier B (`accumulation`, `distribution`) remains
structurally unreachable — no branch anywhere below assigns `regime` to
either.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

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
"""ADR-0002's ten-regime, two-tier taxonomy. Unchanged this milestone —
DOC-10 configures thresholds against this taxonomy, it does not amend
it."""

CURRENT_REGIME_ENGINE_VERSION = "v2"
"""Bumped from `v1` (DOC-17 §9: "feature-set change -> new... engine
version" — this engine now consumes `close_price`, new this milestone,
alongside a materially different classification method: real condition
evaluation, not a permanent `uncertain` fallback)."""

CURRENT_REGIME_CONFIG_VERSION = "v1-research-defaults"
"""DOC-10's own threshold set (§4) — a real, documented config, but
explicitly named to disclose what it is: research defaults, not a
DOC-17 §12-validated configuration. Replaces the pre-Milestone-9
`UNCONFIGURED_REGIME_CONFIG_VERSION` placeholder, which no condition set
existed to attach to; this module no longer needs an "empty
configuration" name because a real one now exists."""

# --- DOC-10 §4 threshold register (all research defaults, unvalidated) -----

EXPANSION_RATIO_THRESHOLD = Decimal("2.0")
"""RP-07: `true_range / atr >= this` marks the current candle as a
violent, outsized move relative to its own trailing volatility."""

TREND_STRENGTH_THRESHOLD = Decimal("1.0")
"""RP-08: `abs(close_price - ema_close_1h) / atr >= this` marks price as
meaningfully displaced from its own medium-term (1h EMA) average."""

COMPRESSION_RATIO_THRESHOLD = Decimal("3.0")
"""RP-12: `rolling_range / atr <= this` marks the last 20 primary
candles as tighter than a naive random walk's expected range
(sqrt(20) =~ 4.47x a single step)."""

MIN_DATA_AVAILABILITY = Decimal("0.9")
"""RP-22: below this fraction of the requested rolling lookback actually
served, the engine reports `uncertain` regardless of what the ratios
say (DOC-10 §6) — a data-quality fact overriding a market-state
judgement."""

MIN_DWELL = 2
"""RP-19: a newly-entered stable regime must survive this many
evaluations before a non-hard-exit reclassification is honoured
(DOC-10 §7)."""

TRANSITION_GRACE_EVALUATIONS = 1
"""RP-21: how many evaluations `transition` is allowed to persist before
falling back to `uncertain` if no successor regime's condition holds
(DOC-10 §4 — a v1 simplification of a longer, configurable grace
window)."""

MARGINAL_THRESHOLD_FRACTION = Decimal("0.2")
"""DOC-10 §8: a decisive ratio clearing its own threshold by less than
this fraction is flagged `"MARGINAL"` in `condition_trace` — an honest,
qualitative confidence signal, never a fabricated numeric probability
(RE-P10)."""

_HARD_EXIT_REGIMES: frozenset[RegimeId] = frozenset(
    {"bull_expansion", "bear_expansion"}
)
"""DOC-17 §7 / DOC-10 §7 step 5: "violent moves must not be masked by
dwell" — these regimes bypass minimum-dwell protection when entering."""

_STABLE_TIER_A: frozenset[RegimeId] = frozenset(
    {
        "bull_trend",
        "bear_trend",
        "bull_expansion",
        "bear_expansion",
        "balanced_range",
        "compression",
    }
)
"""The six Tier-A regimes a real rule condition can assign directly
(DOC-10 §5, table rows 1-6) — never `transition` (hysteresis-only,
row 7) and never `uncertain` (the RE-P11 fallback, row 8)."""

_REQUIRED_FEATURES: tuple[tuple[str, str], ...] = (
    ("close_price", "v1"),
    ("atr", "v1"),
    ("true_range", "v1"),
    ("rolling_range", "v1"),
    ("ema_close_1h", "v1"),
    ("rolling_data_availability", "v1"),
)


def _feature_lookup(
    feature_vector: FeatureVector,
) -> Mapping[tuple[str, str], "tuple[str, DecimalValue | int | str | None]"]:
    return {
        (str(entry.feature_id), entry.definition_version): (entry.status, entry.value)
        for entry in feature_vector.entries
    }


@dataclass(frozen=True, slots=True, kw_only=True)
class _Inputs:
    """Every DOC-10 §3 input, already confirmed `OK` and decimal-typed —
    constructing this successfully *is* the DOC-10 §6 data-sufficiency
    gate (see `_gather_inputs`)."""

    close_price: Decimal
    atr: Decimal
    true_range: Decimal
    rolling_range: Decimal
    ema_close_1h: Decimal
    rolling_data_availability: Decimal


def _gather_inputs(
    feature_vector: FeatureVector,
) -> tuple[_Inputs | None, tuple[str, ...]]:
    """DOC-10 §6: returns `(None, reasons)` if any required feature is
    missing/not-`OK`/wrong-type, or if `rolling_data_availability` falls
    below RP-22 — both are `INSUFFICIENT_DATA` cases, never guessed
    past. Returns `(inputs, ())` only when every input is genuinely
    usable."""
    lookup = _feature_lookup(feature_vector)
    reasons: list[str] = []
    values: dict[str, Decimal] = {}
    for feature_id, version in _REQUIRED_FEATURES:
        entry = lookup.get((feature_id, version))
        if entry is None:
            reasons.append(f"INSUFFICIENT_DATA:{feature_id}:NOT_IN_VECTOR")
            continue
        status, value = entry
        if status != "OK" or not isinstance(value, DecimalValue):
            reasons.append(f"INSUFFICIENT_DATA:{feature_id}:{status}")
            continue
        values[feature_id] = value.to_decimal()

    if reasons:
        return None, tuple(reasons)

    if values["atr"] <= 0:
        return None, ("INSUFFICIENT_DATA:atr:NON_POSITIVE",)

    data_availability = values["rolling_data_availability"]
    if data_availability < MIN_DATA_AVAILABILITY:
        return None, (
            f"INSUFFICIENT_DATA:rolling_data_availability:{data_availability}"
            f"<{MIN_DATA_AVAILABILITY}",
        )

    return (
        _Inputs(
            close_price=values["close_price"],
            atr=values["atr"],
            true_range=values["true_range"],
            rolling_range=values["rolling_range"],
            ema_close_1h=values["ema_close_1h"],
            rolling_data_availability=data_availability,
        ),
        (),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class _RawClassification:
    regime: RegimeId
    reason_codes: tuple[str, ...]
    expansion_ratio: Decimal
    compression_ratio: Decimal
    trend_strength: Decimal


def _classify_raw(inputs: _Inputs) -> _RawClassification:
    """DOC-10 §5's condition table, evaluated in RP-16 priority order:
    expansion (either direction) before trend (either direction) before
    compression before the residual `balanced_range`. Pure arithmetic
    over already-gathered inputs — no I/O, no randomness (RE-P1)."""
    expansion_ratio = inputs.true_range / inputs.atr
    compression_ratio = inputs.rolling_range / inputs.atr
    trend_strength = (inputs.close_price - inputs.ema_close_1h) / inputs.atr

    if expansion_ratio >= EXPANSION_RATIO_THRESHOLD:
        if trend_strength >= 0:
            return _RawClassification(
                regime="bull_expansion",
                reason_codes=(
                    "RP-07",
                    "EXPANSION_RATIO_ABOVE_THRESHOLD",
                    "TREND_UP_OR_FLAT",
                ),
                expansion_ratio=expansion_ratio,
                compression_ratio=compression_ratio,
                trend_strength=trend_strength,
            )
        return _RawClassification(
            regime="bear_expansion",
            reason_codes=("RP-07", "EXPANSION_RATIO_ABOVE_THRESHOLD", "TREND_DOWN"),
            expansion_ratio=expansion_ratio,
            compression_ratio=compression_ratio,
            trend_strength=trend_strength,
        )

    if trend_strength >= TREND_STRENGTH_THRESHOLD:
        return _RawClassification(
            regime="bull_trend",
            reason_codes=("RP-08", "TREND_STRENGTH_ABOVE_THRESHOLD"),
            expansion_ratio=expansion_ratio,
            compression_ratio=compression_ratio,
            trend_strength=trend_strength,
        )
    if trend_strength <= -TREND_STRENGTH_THRESHOLD:
        return _RawClassification(
            regime="bear_trend",
            reason_codes=("RP-08", "TREND_STRENGTH_BELOW_NEGATIVE_THRESHOLD"),
            expansion_ratio=expansion_ratio,
            compression_ratio=compression_ratio,
            trend_strength=trend_strength,
        )

    if compression_ratio <= COMPRESSION_RATIO_THRESHOLD:
        return _RawClassification(
            regime="compression",
            reason_codes=("RP-12", "COMPRESSION_RATIO_AT_OR_BELOW_THRESHOLD"),
            expansion_ratio=expansion_ratio,
            compression_ratio=compression_ratio,
            trend_strength=trend_strength,
        )

    return _RawClassification(
        regime="balanced_range",
        reason_codes=("RESIDUAL", "NO_TREND_NO_EXPANSION_NO_COMPRESSION"),
        expansion_ratio=expansion_ratio,
        compression_ratio=compression_ratio,
        trend_strength=trend_strength,
    )


def _margin_reason(raw: _RawClassification) -> tuple[str, ...]:
    """DOC-10 §8: flag `"MARGINAL"` when the decisive ratio cleared its
    own threshold by less than `MARGINAL_THRESHOLD_FRACTION`."""
    checks: tuple[tuple[RegimeId, Decimal, Decimal], ...] = (
        ("bull_expansion", raw.expansion_ratio, EXPANSION_RATIO_THRESHOLD),
        ("bear_expansion", raw.expansion_ratio, EXPANSION_RATIO_THRESHOLD),
        ("bull_trend", raw.trend_strength, TREND_STRENGTH_THRESHOLD),
        ("bear_trend", -raw.trend_strength, TREND_STRENGTH_THRESHOLD),
        ("compression", COMPRESSION_RATIO_THRESHOLD, raw.compression_ratio),
    )
    for regime_id, actual, threshold in checks:
        if regime_id != raw.regime or threshold <= 0:
            continue
        margin = (actual - threshold) / threshold
        if 0 <= margin < MARGINAL_THRESHOLD_FRACTION:
            return ("MARGINAL",)
    return ()


def _scores(raw: _RawClassification) -> tuple[tuple[RegimeId, DecimalValue], ...]:
    """DOC-10 §8 / DOC-17 §8: per-regime rule-satisfaction margins —
    explicitly not a probability (RE-P10). Only regimes this v1 actually
    computes a ratio for are scored; `transition`/`uncertain` never are."""
    zero = Decimal(0)
    return (
        (
            "bull_trend",
            DecimalValue.from_decimal(max(raw.trend_strength, zero), scale=6),
        ),
        (
            "bear_trend",
            DecimalValue.from_decimal(max(-raw.trend_strength, zero), scale=6),
        ),
        (
            "bull_expansion",
            DecimalValue.from_decimal(
                raw.expansion_ratio if raw.trend_strength >= 0 else zero, scale=6
            ),
        ),
        (
            "bear_expansion",
            DecimalValue.from_decimal(
                raw.expansion_ratio if raw.trend_strength < 0 else zero, scale=6
            ),
        ),
        ("compression", DecimalValue.from_decimal(raw.compression_ratio, scale=6)),
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class _HysteresisResult:
    regime: RegimeId
    dwell_count: int
    from_regime: RegimeId | None
    reason_codes: tuple[str, ...]


def _apply_hysteresis(
    raw_regime: RegimeId, previous: RegimeRecord | None
) -> _HysteresisResult:
    """DOC-10 §7's v1 hysteresis state machine. `raw_regime` is always
    one of the six `_STABLE_TIER_A` regimes here — data-insufficiency
    `uncertain` is handled by the caller *before* this function is ever
    reached (DOC-10 §7 step 1: "data insufficiency always wins
    immediately")."""
    if previous is None:
        # Step 2: cold start -- nothing to protect via dwell.
        return _HysteresisResult(
            regime=raw_regime,
            dwell_count=1,
            from_regime=None,
            reason_codes=("COLD_START",),
        )

    prev_regime = previous.regime
    prev_dwell = previous.dwell_count

    if raw_regime == prev_regime:
        # Step 3: unchanged -- the common case.
        return _HysteresisResult(
            regime=raw_regime,
            dwell_count=prev_dwell + 1,
            from_regime=None,
            reason_codes=("REGIME_UNCHANGED",),
        )

    if prev_regime not in _STABLE_TIER_A:
        # Step 4: leaving a non-stable state ("uncertain", "transition",
        # or — defensively — any value this engine itself would never
        # have produced, e.g. a Tier B regime somehow present in a
        # corrupted previous record) is always direct, no dwell
        # protection: there is nothing legitimately stable to protect.
        # This also guarantees Tier B can never be *carried forward* by
        # the suppression branch below, even from a malformed input
        # (RE-P11: Tier B never emitted, unconditionally).
        return _HysteresisResult(
            regime=raw_regime,
            dwell_count=1,
            from_regime=None,
            reason_codes=(f"ENTERED_FROM_{prev_regime.upper()}",),
        )

    # prev_regime is a stable Tier-A regime and raw_regime differs.
    is_hard_exit = raw_regime in _HARD_EXIT_REGIMES
    if not is_hard_exit and prev_dwell < MIN_DWELL:
        # Step 6: dwell not yet satisfied, not a hard exit -- suppress.
        return _HysteresisResult(
            regime=prev_regime,
            dwell_count=prev_dwell + 1,
            from_regime=None,
            reason_codes=(
                "RP-19",
                "MIN_DWELL_NOT_SATISFIED",
                f"SUPPRESSED_CHANGE_TO_{raw_regime}",
            ),
        )

    # Step 7: dwell satisfied or hard exit -- exit through Transition,
    # never straight to the new regime in the same evaluation.
    return _HysteresisResult(
        regime="transition",
        dwell_count=0,
        from_regime=prev_regime,
        reason_codes=(
            "RP-16" if is_hard_exit else "RP-19",
            "HARD_EXIT" if is_hard_exit else "MIN_DWELL_SATISFIED",
            "EXIT_CONDITIONS_FIRED",
        ),
    )


def _resolve_transition(
    raw_regime: RegimeId, *, from_regime: RegimeId | None
) -> _HysteresisResult:
    """DOC-10 §7 step 8: the evaluation immediately following an emitted
    `transition` either confirms a real successor or falls back to
    `uncertain` (RP-21's one-evaluation grace)."""
    if raw_regime in _STABLE_TIER_A:
        return _HysteresisResult(
            regime=raw_regime,
            dwell_count=1,
            from_regime=None,
            reason_codes=(
                "RP-21",
                "TRANSITION_RESOLVED",
                f"SUCCESSOR_{raw_regime.upper()}",
            ),
        )
    return _HysteresisResult(
        regime="uncertain",
        dwell_count=0,
        from_regime=None,
        reason_codes=("RP-21", "TRANSITION_GRACE_EXPIRED", "NO_SUCCESSOR_QUALIFIED"),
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
        inputs, insufficiency_reasons = _gather_inputs(feature_vector)

        if inputs is None:
            # DOC-10 §7 step 1: data insufficiency always wins
            # immediately, bypassing hysteresis entirely. dwell_count
            # semantics for "uncertain" are unchanged from the
            # pre-Milestone-9 stub: increments only while consecutively
            # uncertain.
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
            return self._build_record(
                regime="uncertain",
                feature_vector=feature_vector,
                condition_trace=insufficiency_reasons,
                scores=(),
                previous_regime=previous_regime,
                dwell_count=dwell_count,
                from_regime=None,
            )

        raw = _classify_raw(inputs)
        scores = _scores(raw)

        if (
            previous_regime_record is not None
            and previous_regime_record.regime == "transition"
        ):
            hysteresis = _resolve_transition(
                raw.regime, from_regime=previous_regime_record.from_regime
            )
        else:
            hysteresis = _apply_hysteresis(raw.regime, previous_regime_record)

        condition_trace = (
            raw.reason_codes + hysteresis.reason_codes + _margin_reason(raw)
        )

        previous_regime = (
            previous_regime_record.regime
            if previous_regime_record is not None
            else None
        )
        return self._build_record(
            regime=hysteresis.regime,
            feature_vector=feature_vector,
            condition_trace=condition_trace,
            scores=scores,
            previous_regime=previous_regime,
            dwell_count=hysteresis.dwell_count,
            from_regime=hysteresis.from_regime,
        )

    def _build_record(
        self,
        *,
        regime: RegimeId,
        feature_vector: FeatureVector,
        condition_trace: tuple[str, ...],
        scores: tuple[tuple[RegimeId, DecimalValue], ...],
        previous_regime: RegimeId | None,
        dwell_count: int,
        from_regime: RegimeId | None,
    ) -> RegimeRecord:
        return RegimeRecord(
            regime=regime,
            taxonomy_version=CURRENT_TAXONOMY_VERSION,
            engine_version=CURRENT_REGIME_ENGINE_VERSION,
            config_version=CURRENT_REGIME_CONFIG_VERSION,
            feature_vector_schema_version=feature_vector.vector_schema_version,
            evaluation_time=feature_vector.evaluation_time,
            feature_vector_ref=compute_feature_vector_ref(
                instrument=feature_vector.instrument,
                evaluation_time=feature_vector.evaluation_time,
                vector_schema_version=feature_vector.vector_schema_version,
            ),
            condition_trace=condition_trace,
            scores=scores,
            previous_regime=previous_regime,
            dwell_count=dwell_count,
            from_regime=from_regime,
            classification_ref=compute_classification_ref(
                instrument=feature_vector.instrument,
                taxonomy_version=CURRENT_TAXONOMY_VERSION,
                evaluation_time=feature_vector.evaluation_time,
                engine_version=CURRENT_REGIME_ENGINE_VERSION,
                config_version=CURRENT_REGIME_CONFIG_VERSION,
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


def list_regime_records(
    *, instrument: str, start: datetime, end: datetime
) -> tuple[RegimeRecord, ...]:
    """Every persisted `RegimeRecord` for `instrument` with
    `start <= evaluation_time < end`, ascending by `evaluation_time` --
    the read a descriptive validation report (docs/10 §9 step 2, docs/17
    §12; Milestone 68) needs to reconstruct frequency/duration/
    transition/stability statistics over already-classified history.
    Unlike `get_latest_regime_record` (one row, `<=` a single instant)
    or `get_regime_record_by_ref` (point lookup by ref), this returns
    the full ordered series for range-level aggregation."""
    require_utc(start, field_name="start")
    require_utc(end, field_name="end")
    with session_scope() as session:
        rows = (
            session.execute(
                select(RegimeRecordRow)
                .where(
                    RegimeRecordRow.instrument == instrument,
                    RegimeRecordRow.evaluation_time >= start,
                    RegimeRecordRow.evaluation_time < end,
                )
                .order_by(RegimeRecordRow.evaluation_time.asc())
            )
            .scalars()
            .all()
        )
        return tuple(_row_to_record(row) for row in rows)


def get_regime_record_by_ref(classification_ref: str) -> RegimeRecord | None:
    """Point lookup by `classification_ref` (ADR-0011) — the read
    `research`'s Milestone 11 regime-breakdown reporting needs (a
    `SetupCandidate.regime_record_ref`/`TradeResult.regime_record_ref`
    is this exact ref, not an instrument+time pair `get_latest_regime_record`
    would need reconstructing). `None` if the ref is unknown."""
    with session_scope() as session:
        row = session.execute(
            select(RegimeRecordRow).where(
                RegimeRecordRow.classification_ref == classification_ref
            )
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
