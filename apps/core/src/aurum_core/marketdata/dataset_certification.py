"""Dataset certification, fingerprinting, and the research-promotion
guard (Milestone 23 brief, deliverables 4, 5, 7, 11).

Certification is rule-based and deterministic: the same
`(canonical_instrument, timeframe, source_provider, source_dataset_id,
source_revision)` declaration, presented with the same file content and
run against the same code/configuration versions, always produces the
same `dataset_fingerprint` and the same `certification_status` — no
randomness, no external calls, no human judgement in the decision path.

Event publishing is inlined here rather than in a separate wrapper
module: every other check-and-publish path in this codebase
(`marketdata.integrity.run_integrity_checks`) constructs its event
inline at the point of decision, and a dedicated `dataset_events.py`
would only re-indirect that same call for no behavioural benefit.
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal, get_args

from aurum_contracts import (
    DatasetCertificationCompleted,
    DatasetId,
    DatasetImported,
    DatasetRejected,
    DatasetSuperseded,
    FingerprintRef,
)

from aurum_core.common.eventbus import EventBus
from aurum_core.marketdata.dataset_contract import (
    DATASET_TIMEFRAME_SECONDS,
    ImportedBar,
    PriceQuad,
    SourceOrigin,
    VolumeType,
)
from aurum_core.marketdata.dataset_import import ImportResult
from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import (
    DatasetCertificationRecord,
    DatasetManifest,
    DatasetSupersession,
)
from aurum_core.registry import ensure_transformation_version

CertificationStatus = Literal[
    "CERTIFIED",
    "CERTIFIED_WITH_WARNINGS",
    "REJECTED",
    "INSUFFICIENT_METADATA",
    "UNSUPPORTED_SOURCE",
]
"""Mirrors `aurum_contracts.events`'s private `_CertificationStatus` — the
same five literal values, redeclared here (rather than imported) because
that name is not part of `aurum_contracts`'s public interface. Both must
be kept in sync; `test_marketdata_dataset_certification.py` proves every
value here round-trips through `DatasetCertificationCompleted`
construction, which would fail immediately if the two ever drifted."""

_CERTIFICATION_STATUS_VALUES = frozenset(get_args(CertificationStatus))

CURRENT_CERTIFICATION_CODE_VERSION = "v1"
CURRENT_INGESTION_CONFIGURATION_VERSION = "v1"
"""`code_version` (the certification decision cascade's own logic) and
`configuration_version` (tunable parameters: the weekend-closure window,
the zero-volume-sequence threshold, the UTC-midnight daily boundary
convention) are versioned and registered separately (docs/04 §7) — a
future change to either must bump its own version, which changes every
subsequently computed `dataset_fingerprint` (deliverable 5)."""


class DatasetNotPromotableError(RuntimeError):
    """Raised by `assert_dataset_promotable_for_research` — Milestone 23
    brief, deliverable 11's hard structural guard."""


class DatasetIdentityConflictError(RuntimeError):
    """Raised when a `(canonical_instrument, timeframe, source_provider,
    source_dataset_id, source_revision)` declaration that already has a
    manifest on record is presented with *different* content — the
    identity tuple says "this is the same dataset", the fingerprint says
    otherwise. Never silently accepted as an update (docs/04 §3/§8): the
    caller must declare a new `source_revision` for genuinely new
    content."""


def _require_nonempty(value: str, *, field_name: str) -> str:
    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value


def _quad_content(quad: PriceQuad | None) -> dict[str, list[int]] | None:
    if quad is None:
        return None
    return {
        "open": [quad.open.mantissa, quad.open.scale],
        "high": [quad.high.mantissa, quad.high.scale],
        "low": [quad.low.mantissa, quad.low.scale],
        "close": [quad.close.mantissa, quad.close.scale],
    }


def compute_dataset_content_hash(bars: tuple[ImportedBar, ...]) -> str:
    """Deterministic hash of every accepted bar's normalized content
    (deliverable 5). Bar order is content, not the file's own row
    order — bars are sorted by `event_timestamp` before hashing so a
    file with rows in a different but equivalent order hashes
    identically; genuine out-of-order delivery is tracked separately
    (`ImportResult.out_of_order_count`), not folded into content
    identity."""
    canonical = [
        {
            "event_timestamp": bar.event_timestamp.isoformat(),
            "mid": _quad_content(bar.mid),
            "bid": _quad_content(bar.bid),
            "ask": _quad_content(bar.ask),
            "volume_type": bar.volume_type,
            "volume_value": bar.volume_value,
        }
        for bar in sorted(bars, key=lambda b: b.event_timestamp)
    ]
    payload = json.dumps(canonical, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def compute_dataset_id(
    *,
    canonical_instrument: str,
    timeframe: str,
    source_provider: str,
    source_dataset_id: str,
    source_revision: str,
) -> DatasetId:
    """Identity, not content: the same declared source dataset (this
    tuple) always resolves to the same `dataset_id`, regardless of
    content — content identity is `dataset_fingerprint`'s job."""
    return DatasetId(
        f"{canonical_instrument}|{timeframe}|{source_provider}|"
        f"{source_dataset_id}|{source_revision}"
    )


def compute_dataset_fingerprint(
    *,
    content_hash: str,
    source_provider: str,
    source_dataset_id: str,
    source_revision: str,
    instrument_metadata_version: str,
    timeframe: str,
    timezone_interpretation: str,
    ingestion_config_version: str,
    code_version: str,
    vendor_normalization: str | None = None,
) -> FingerprintRef:
    """Deliverable 5: covers normalized content, source identity/
    revision, instrument metadata version, timeframe, timezone
    interpretation, ingestion configuration, and code version — any
    change to any of these changes the fingerprint.

    `vendor_normalization` (added for the London Strategic Edge adapter,
    ADR-0024) identifies a deterministic, disclosed vendor-specific
    correction applied to raw wire values before they ever became a
    `Price` (e.g. `dataset_vendor_lse.LSE_XAU_USD_NORMALIZATION_VERSION`)
    — `None` when no such correction was applied (every CSV import, and
    every non-gold LSE instrument). Folding it into the fingerprint means
    a future change to the normalization rule itself changes every
    subsequently computed fingerprint, exactly like `code_version`/
    `ingestion_config_version` above.
    """
    payload = "|".join(
        [
            content_hash,
            source_provider,
            source_dataset_id,
            source_revision,
            instrument_metadata_version,
            timeframe,
            timezone_interpretation,
            ingestion_config_version,
            code_version,
            vendor_normalization or "none",
        ]
    )
    return FingerprintRef(hashlib.sha256(payload.encode("utf-8")).hexdigest())


@dataclass(frozen=True, slots=True, kw_only=True)
class DatasetCertificationReport:
    """Milestone 23 brief, deliverable 4's full field list."""

    dataset_id: DatasetId
    dataset_fingerprint: FingerprintRef
    canonical_instrument: str
    timeframe: str
    source_provider: str
    source_revision: str
    first_timestamp: datetime | None
    last_timestamp: datetime | None
    total_rows: int
    expected_rows: int | None
    missing_bar_count: int
    duplicate_count: int
    conflicting_duplicate_count: int
    out_of_order_count: int
    invalid_ohlc_count: int
    invalid_numeric_count: int
    weekend_anomaly_count: int
    session_anomaly_count: int
    max_observed_gap_seconds: int | None
    timezone_interpretation: str
    volume_semantics: VolumeType
    bid_ask_available: bool
    certification_status: CertificationStatus
    certification_reasons: tuple[str, ...]
    code_version: str
    configuration_version: str
    vendor_normalization: str | None
    certified_at: datetime

    def __post_init__(self) -> None:
        if self.certification_status not in _CERTIFICATION_STATUS_VALUES:
            raise ValueError(
                f"certification_status must be one of "
                f"{sorted(_CERTIFICATION_STATUS_VALUES)}, got "
                f"{self.certification_status!r}"
            )
        if self.total_rows < 0:
            raise ValueError("total_rows must be >= 0")

    def completeness_percentage_string(self) -> str:
        """Truncated (not rounded), computed with plain integer
        arithmetic only — never a float (project-wide exact-arithmetic
        discipline, ADR-0003's spirit extended to statistics). Can
        legitimately exceed 100% when accepted bars are not aligned to
        the timeframe's UTC-epoch grid (`session_anomaly_count > 0`
        already flags that separately)."""
        if not self.expected_rows:
            return "unknown"
        hundredths = (self.total_rows * 10000) // self.expected_rows
        whole, frac = divmod(hundredths, 100)
        return f"{whole}.{frac:02d}%"


def _decide_status(
    *,
    timeframe_supported: bool,
    instrument_metadata_known: bool,
    total_rows: int,
    invalid_ohlc_count: int,
    invalid_numeric_count: int,
    conflicting_duplicate_count: int,
    out_of_order_count: int,
    missing_bar_count: int,
    duplicate_count: int,
    weekend_anomaly_count: int,
    session_anomaly_count: int,
    volume_semantics_unknown: bool,
) -> tuple[CertificationStatus, list[str]]:
    """The deterministic, rule-based decision cascade (deliverable 4):
    `UNSUPPORTED_SOURCE` -> `INSUFFICIENT_METADATA` -> `REJECTED` ->
    `CERTIFIED_WITH_WARNINGS` -> `CERTIFIED`. Each tier is checked in
    order; the first that applies wins."""
    if not timeframe_supported:
        return "UNSUPPORTED_SOURCE", [
            "timeframe is outside this milestone's Version-1 supported "
            f"set ({sorted(DATASET_TIMEFRAME_SECONDS)})"
        ]
    if not instrument_metadata_known:
        return "INSUFFICIENT_METADATA", [
            "no registered instrument_registry metadata for this "
            "canonical instrument"
        ]
    if total_rows == 0:
        return "REJECTED", ["NO_ACCEPTED_ROWS"]

    hard_reasons: list[str] = []
    if invalid_ohlc_count:
        hard_reasons.append(f"{invalid_ohlc_count} row(s) with invalid OHLC")
    if invalid_numeric_count:
        hard_reasons.append(
            f"{invalid_numeric_count} row(s) with invalid/unparseable "
            f"numeric or timestamp content"
        )
    if conflicting_duplicate_count:
        hard_reasons.append(
            f"{conflicting_duplicate_count} conflicting duplicate row(s) — "
            f"same natural key, different content"
        )
    if out_of_order_count:
        hard_reasons.append(f"{out_of_order_count} out-of-order row(s)")
    if hard_reasons:
        return "REJECTED", hard_reasons

    soft_reasons: list[str] = []
    if missing_bar_count:
        soft_reasons.append(f"{missing_bar_count} missing bar(s) in range")
    if duplicate_count:
        soft_reasons.append(f"{duplicate_count} exact duplicate row(s) skipped")
    if weekend_anomaly_count:
        soft_reasons.append(f"{weekend_anomaly_count} weekend-anomaly bar(s)")
    if session_anomaly_count:
        soft_reasons.append(
            f"{session_anomaly_count} session-boundary-misaligned bar(s)"
        )
    if volume_semantics_unknown:
        soft_reasons.append("VOLUME_SEMANTICS_UNKNOWN")
    if soft_reasons:
        return "CERTIFIED_WITH_WARNINGS", soft_reasons
    return "CERTIFIED", ["ALL_CHECKS_PASSED"]


def certify_dataset(
    import_result: ImportResult,
    *,
    canonical_instrument: str,
    timeframe: str,
    source_provider: str,
    source_dataset_id: str,
    source_revision: str,
    source_origin: SourceOrigin,
    instrument_metadata_version: str | None,
    bus: EventBus | None = None,
    dry_run: bool = False,
    vendor_normalization: str | None = None,
) -> DatasetCertificationReport:
    """Compute, persist, and (optionally) publish events for one
    certification pass over `import_result` (Milestone 23 brief,
    deliverables 4, 5, 7, 9).

    `vendor_normalization` records a deterministic, disclosed vendor-
    specific correction applied before this dataset's bars ever became
    `Price` objects (ADR-0024's London Strategic Edge XAU/USD 3-decimal
    normalization is the first and, as of this milestone, only such
    rule) — folded into the fingerprint (`compute_dataset_fingerprint`)
    and persisted on the manifest so it is fully reproducible and
    auditable, never silently applied. `None` (the default) for every
    CSV import and every non-normalized instrument/vendor.

    `instrument_metadata_version=None` means no registered instrument
    metadata was found — the caller (`dataset_import`'s orchestration,
    not this function) is responsible for attempting the
    `instrument_registry` lookup first; this function only records the
    resulting `INSUFFICIENT_METADATA` outcome, it does not perform the
    lookup itself (keeps this module's only dependency on
    `instrument_registry` at the type level, not the query level).

    `dry_run=True` (deliverable 9: "no DB mutation in dry-run") runs the
    exact same computation — fingerprinting included — but performs no
    database write at all (no manifest, no certification record, no
    `registry.transformation_versions` registration) and publishes no
    events. The returned report is identical either way; only
    persistence and publishing are skipped.

    There is no `asset_class_supported` dimension here: `ImportedBar`'s
    own constructor (`dataset_contract.py`) already refuses to exist with
    an invalid `asset_class`, so by the time any bar reaches this
    function its asset class is guaranteed valid — an invalid
    `--asset-class` argument is a caller-side (`scripts/
    import_market_data.py`) `UNSUPPORTED_SOURCE` rejection that never
    reaches this far.
    """
    _require_nonempty(canonical_instrument, field_name="canonical_instrument")
    _require_nonempty(timeframe, field_name="timeframe")
    _require_nonempty(source_provider, field_name="source_provider")
    _require_nonempty(source_dataset_id, field_name="source_dataset_id")
    _require_nonempty(source_revision, field_name="source_revision")
    timeframe_supported = timeframe in DATASET_TIMEFRAME_SECONDS

    if not dry_run:
        ensure_transformation_version(
            module="marketdata",
            transformation_name="dataset_certification",
            version=CURRENT_CERTIFICATION_CODE_VERSION,
            description="Deterministic historical dataset certification "
            "decision cascade (Milestone 23).",
        )
        ensure_transformation_version(
            module="marketdata",
            transformation_name="dataset_import_configuration",
            version=CURRENT_INGESTION_CONFIGURATION_VERSION,
            description="Historical dataset import tunables: weekend-closure "
            "window, zero-volume-sequence threshold, UTC-midnight daily "
            "boundary convention (Milestone 23).",
        )

    bars = import_result.accepted_bars
    total_rows = len(bars)
    first_timestamp = bars[0].event_timestamp if bars else None
    last_timestamp = bars[-1].event_timestamp if bars else None

    expected_rows: int | None = None
    missing_bar_count = 0
    max_observed_gap_seconds: int | None = None
    if timeframe_supported and bars:
        cadence = DATASET_TIMEFRAME_SECONDS[timeframe]
        span_seconds = int((last_timestamp - first_timestamp).total_seconds())  # type: ignore[operator]
        expected_rows = (span_seconds // cadence) + 1
        missing_bar_count = max(expected_rows - total_rows, 0)
        gaps = [
            int((bars[i].event_timestamp - bars[i - 1].event_timestamp).total_seconds())
            for i in range(1, len(bars))
        ]
        max_observed_gap_seconds = max(gaps) if gaps else 0

    volume_types = {bar.volume_type for bar in bars}
    volume_semantics: VolumeType = (
        next(iter(volume_types)) if len(volume_types) == 1 else "unknown"
    )
    volume_semantics_unknown = volume_semantics == "unknown"
    bid_ask_available = bool(bars) and all(
        bar.bid is not None and bar.ask is not None for bar in bars
    )

    invalid_ohlc_count = sum(
        1 for r in import_result.rejected_rows if r.reason_code == "INVALID_OHLC"
    )
    invalid_numeric_count = sum(
        1
        for r in import_result.rejected_rows
        if r.reason_code not in ("INVALID_OHLC", "CONFLICTING_DUPLICATE")
    )

    instrument_metadata_known = instrument_metadata_version is not None

    status, cascade_reasons = _decide_status(
        timeframe_supported=timeframe_supported,
        instrument_metadata_known=instrument_metadata_known,
        total_rows=total_rows,
        invalid_ohlc_count=invalid_ohlc_count,
        invalid_numeric_count=invalid_numeric_count,
        conflicting_duplicate_count=import_result.conflicting_duplicate_count,
        out_of_order_count=import_result.out_of_order_count,
        missing_bar_count=missing_bar_count,
        duplicate_count=import_result.duplicate_count,
        weekend_anomaly_count=import_result.weekend_anomaly_count,
        session_anomaly_count=import_result.session_anomaly_count,
        volume_semantics_unknown=volume_semantics_unknown,
    )
    reasons = list(cascade_reasons)
    if import_result.precision_inconsistency_detected:
        reasons.append("PRECISION_INCONSISTENCY_DETECTED")
    if import_result.zero_volume_sequence_detected:
        reasons.append("SUSPICIOUS_ZERO_VOLUME_SEQUENCE")

    content_hash = compute_dataset_content_hash(bars)
    dataset_id = compute_dataset_id(
        canonical_instrument=canonical_instrument,
        timeframe=timeframe,
        source_provider=source_provider,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
    )
    fingerprint = compute_dataset_fingerprint(
        content_hash=content_hash,
        source_provider=source_provider,
        source_dataset_id=source_dataset_id,
        source_revision=source_revision,
        instrument_metadata_version=instrument_metadata_version or "unregistered",
        timeframe=timeframe,
        timezone_interpretation="UTC",
        ingestion_config_version=CURRENT_INGESTION_CONFIGURATION_VERSION,
        code_version=CURRENT_CERTIFICATION_CODE_VERSION,
        vendor_normalization=vendor_normalization,
    )

    now = datetime.now(UTC)
    if not dry_run:
        newly_imported = _persist_manifest_idempotent(
            dataset_id=dataset_id,
            dataset_fingerprint=fingerprint,
            canonical_instrument=canonical_instrument,
            timeframe=timeframe,
            source_provider=source_provider,
            source_dataset_id=source_dataset_id,
            source_revision=source_revision,
            source_origin=source_origin,
            instrument_metadata_version=instrument_metadata_version or "unregistered",
            ingestion_config_version=CURRENT_INGESTION_CONFIGURATION_VERSION,
            code_version=CURRENT_CERTIFICATION_CODE_VERSION,
            vendor_normalization=vendor_normalization,
            row_count=total_rows,
            first_timestamp=first_timestamp,
            last_timestamp=last_timestamp,
            imported_at=now,
        )
        if newly_imported and bus is not None:
            bus.publish(
                DatasetImported(
                    dataset_id=dataset_id,
                    canonical_instrument=canonical_instrument,
                    timeframe=timeframe,
                    source_provider=source_provider,
                    source_dataset_id=source_dataset_id,
                    source_revision=source_revision,
                    row_count=total_rows,
                    imported_at=now,
                )
            )

    report = DatasetCertificationReport(
        dataset_id=dataset_id,
        dataset_fingerprint=fingerprint,
        canonical_instrument=canonical_instrument,
        timeframe=timeframe,
        source_provider=source_provider,
        source_revision=source_revision,
        first_timestamp=first_timestamp,
        last_timestamp=last_timestamp,
        total_rows=total_rows,
        expected_rows=expected_rows,
        missing_bar_count=missing_bar_count,
        duplicate_count=import_result.duplicate_count,
        conflicting_duplicate_count=import_result.conflicting_duplicate_count,
        out_of_order_count=import_result.out_of_order_count,
        invalid_ohlc_count=invalid_ohlc_count,
        invalid_numeric_count=invalid_numeric_count,
        weekend_anomaly_count=import_result.weekend_anomaly_count,
        session_anomaly_count=import_result.session_anomaly_count,
        max_observed_gap_seconds=max_observed_gap_seconds,
        timezone_interpretation="UTC",
        volume_semantics=volume_semantics,
        bid_ask_available=bid_ask_available,
        certification_status=status,
        certification_reasons=tuple(reasons),
        code_version=CURRENT_CERTIFICATION_CODE_VERSION,
        configuration_version=CURRENT_INGESTION_CONFIGURATION_VERSION,
        vendor_normalization=vendor_normalization,
        certified_at=now,
    )

    if dry_run:
        return report

    with session_scope() as session:
        session.add(
            DatasetCertificationRecord(
                dataset_id=dataset_id,
                dataset_fingerprint=fingerprint,
                canonical_instrument=canonical_instrument,
                timeframe=timeframe,
                source_provider=source_provider,
                source_revision=source_revision,
                first_timestamp=first_timestamp,
                last_timestamp=last_timestamp,
                total_rows=total_rows,
                expected_rows=expected_rows,
                missing_bar_count=missing_bar_count,
                duplicate_count=import_result.duplicate_count,
                conflicting_duplicate_count=import_result.conflicting_duplicate_count,
                out_of_order_count=import_result.out_of_order_count,
                invalid_ohlc_count=invalid_ohlc_count,
                invalid_numeric_count=invalid_numeric_count,
                weekend_anomaly_count=import_result.weekend_anomaly_count,
                session_anomaly_count=import_result.session_anomaly_count,
                max_observed_gap_seconds=max_observed_gap_seconds,
                timezone_interpretation="UTC",
                volume_semantics=volume_semantics,
                bid_ask_available=bid_ask_available,
                certification_status=status,
                certification_reasons=reasons,
                code_version=CURRENT_CERTIFICATION_CODE_VERSION,
                configuration_version=CURRENT_INGESTION_CONFIGURATION_VERSION,
                vendor_normalization=vendor_normalization,
                certified_at=now,
            )
        )

    if bus is not None:
        bus.publish(
            DatasetCertificationCompleted(
                dataset_id=dataset_id,
                certification_status=status,
                dataset_fingerprint=fingerprint,
                certified_at=now,
            )
        )
        if status == "REJECTED":
            bus.publish(
                DatasetRejected(
                    dataset_id=dataset_id,
                    reasons=tuple(reasons),
                    rejected_at=now,
                )
            )

    return report


def _persist_manifest_idempotent(
    *,
    dataset_id: DatasetId,
    dataset_fingerprint: FingerprintRef,
    canonical_instrument: str,
    timeframe: str,
    source_provider: str,
    source_dataset_id: str,
    source_revision: str,
    source_origin: SourceOrigin,
    instrument_metadata_version: str,
    ingestion_config_version: str,
    code_version: str,
    vendor_normalization: str | None,
    row_count: int,
    first_timestamp: datetime | None,
    last_timestamp: datetime | None,
    imported_at: datetime,
) -> bool:
    """Returns `True` if a new manifest row was inserted, `False` if an
    identical one already existed (idempotent re-import). Raises
    `DatasetIdentityConflictError` if the same identity tuple already has
    a manifest on record with a *different* fingerprint — deliverable 5:
    "previously certified datasets must not be mutated in place"."""
    with session_scope() as session:
        existing = session.get(DatasetManifest, dataset_id)
        if existing is not None:
            if existing.dataset_fingerprint != dataset_fingerprint:
                raise DatasetIdentityConflictError(
                    f"dataset_id={dataset_id!r} already has manifest "
                    f"fingerprint={existing.dataset_fingerprint!r}, but this "
                    f"import's content fingerprints as "
                    f"{dataset_fingerprint!r} — declare a new "
                    f"source_revision for genuinely new content, this is "
                    f"never silently accepted as an update"
                )
            return False
        session.add(
            DatasetManifest(
                dataset_id=dataset_id,
                dataset_fingerprint=dataset_fingerprint,
                canonical_instrument=canonical_instrument,
                timeframe=timeframe,
                source_provider=source_provider,
                source_dataset_id=source_dataset_id,
                source_revision=source_revision,
                source_origin=source_origin,
                instrument_metadata_version=instrument_metadata_version,
                ingestion_config_version=ingestion_config_version,
                code_version=code_version,
                vendor_normalization=vendor_normalization,
                row_count=row_count,
                first_timestamp=first_timestamp,
                last_timestamp=last_timestamp,
                imported_at=imported_at,
            )
        )
        return True


def get_dataset_manifest(dataset_id: DatasetId) -> DatasetManifest | None:
    with session_scope() as session:
        return session.get(DatasetManifest, dataset_id)


def supersede_dataset(
    *,
    dataset_id: DatasetId,
    superseded_by_dataset_id: DatasetId,
    reason: str,
    bus: EventBus | None = None,
) -> None:
    """Record that `dataset_id` is superseded by
    `superseded_by_dataset_id` (deliverable 5) — never mutates either
    manifest row; only ever inserts an append-only
    `dataset_supersessions` record and (optionally) publishes
    `DatasetSuperseded`."""
    if dataset_id == superseded_by_dataset_id:
        raise ValueError("a dataset cannot supersede itself")
    _require_nonempty(reason, field_name="reason")
    occurred_at = datetime.now(UTC)
    with session_scope() as session:
        session.add(
            DatasetSupersession(
                supersedes_dataset_id=dataset_id,
                superseded_by_dataset_id=superseded_by_dataset_id,
                reason=reason,
                occurred_at=occurred_at,
            )
        )
    if bus is not None:
        bus.publish(
            DatasetSuperseded(
                dataset_id=dataset_id,
                superseded_by_dataset_id=superseded_by_dataset_id,
                reason=reason,
                superseded_at=occurred_at,
            )
        )


def assert_dataset_promotable_for_research(
    *, certification_status: CertificationStatus, source_origin: SourceOrigin
) -> None:
    """Milestone 23 brief, deliverable 11: the one hard structural gate
    between any dataset and research use. Both conditions are
    independently necessary — a dataset can be perfectly clean and still
    forbidden (`source_origin != "real_market"`), and a genuinely
    real-market dataset can still be forbidden (an unfavourable
    `certification_status`)."""
    if source_origin != "real_market":
        raise DatasetNotPromotableError(
            f"source_origin={source_origin!r} is not 'real_market' — "
            f"sample and synthetic datasets can never be promoted as "
            f"research evidence, regardless of certification outcome"
        )
    if certification_status not in ("CERTIFIED", "CERTIFIED_WITH_WARNINGS"):
        raise DatasetNotPromotableError(
            f"certification_status={certification_status!r} does not "
            f"permit promotion — only CERTIFIED or "
            f"CERTIFIED_WITH_WARNINGS datasets may be used as research "
            f"evidence"
        )
