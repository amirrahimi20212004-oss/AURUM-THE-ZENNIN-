#!/usr/bin/env python3
"""Operator CLI — imports and certifies one historical market-data file
(Milestone 23 brief, deliverable 9: the "real-data readiness command").

    python scripts/import_market_data.py \\
        --file /path/to/xauusd_5m.csv \\
        --provider sample \\
        --instrument "XAU/USD" \\
        --asset-class metal \\
        --timeframe 5m \\
        --source-origin sample \\
        --source-dataset-id demo-xauusd-5m \\
        --source-revision rev-1

Prints a human-readable summary and a machine-readable JSON
certification report (deliverable 4) to stdout, and exits non-zero if
the dataset does not certify as `CERTIFIED` or `CERTIFIED_WITH_WARNINGS`
(deliverable 9). `--dry-run` runs the identical parse/certify
computation but performs **no database write at all** — not even the
one-time, idempotent instrument-metadata-template registration this
script otherwise performs automatically before a real run, so a dry run
against a never-yet-registered instrument reports `INSUFFICIENT_METADATA`
even where a real run would first auto-register it and then certify
normally. Dry run also does not check for an identity conflict against a
previously persisted manifest (that check lives inside the persistence
path itself) — it answers "does this file parse and look certifiable",
not "does this collide with prior history".

`--source-origin` is never optional and never defaulted: the operator
must explicitly say whether this file is `real_market`, `sample`, or
`synthetic` (`dataset_contract.SourceOrigin`) — this script never
guesses, and `dataset_certification.assert_dataset_promotable_for_
research` is the hard downstream gate that makes the distinction matter.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import get_args

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aurum_core.common.eventbus import EventBus
from aurum_core.marketdata.dataset_certification import (
    DatasetCertificationReport,
    DatasetIdentityConflictError,
    certify_dataset,
)
from aurum_core.marketdata.dataset_contract import AssetClass, SourceOrigin
from aurum_core.marketdata.dataset_import import import_dataset_file
from aurum_core.marketdata.instrument_registry import try_get_instrument_metadata
from aurum_core.marketdata.instrument_templates import register_v1_instrument_templates

_ASSET_CLASSES = get_args(AssetClass)
_SOURCE_ORIGINS = get_args(SourceOrigin)
_MAX_PRINTED_REJECTIONS = 20
_NON_PROMOTABLE_STATUSES = (
    "REJECTED",
    "INSUFFICIENT_METADATA",
    "UNSUPPORTED_SOURCE",
)


def _report_to_json(report: DatasetCertificationReport) -> str:
    return json.dumps(asdict(report), indent=2, default=str, sort_keys=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--provider", required=True, help="Source provider name.")
    parser.add_argument(
        "--instrument", required=True, help="Canonical instrument, e.g. 'XAU/USD'."
    )
    parser.add_argument("--asset-class", required=True, choices=_ASSET_CLASSES)
    parser.add_argument("--timeframe", required=True, help="e.g. 5m, 15m, 1h, 1d.")
    parser.add_argument("--source-origin", required=True, choices=_SOURCE_ORIGINS)
    parser.add_argument("--source-dataset-id", required=True)
    parser.add_argument("--source-revision", required=True)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Parse and certify without any database write.",
    )
    parser.add_argument(
        "--json-out", type=Path, default=None, help="Also write the JSON report here."
    )
    args = parser.parse_args(argv)

    if not args.file.is_file():
        print(f"file not found: {args.file}", file=sys.stderr)
        return 2

    # Must run before import_dataset_file: canonical-symbol resolution
    # (deliverable 3's "map provider->canonical symbols") depends on the
    # instrument registry already being seeded. Skipped in --dry-run (no
    # DB mutation permitted there) — see this module's docstring for the
    # resulting dry-run/real-run discrepancy this implies.
    if not args.dry_run:
        register_v1_instrument_templates()

    import_result = import_dataset_file(
        args.file,
        source_provider=args.provider,
        canonical_instrument=args.instrument,
        asset_class=args.asset_class,
        timeframe=args.timeframe,
        source_dataset_id=args.source_dataset_id,
        source_revision=args.source_revision,
    )

    print(f"Rows read: {import_result.rows_read}")
    print(f"Accepted:  {len(import_result.accepted_bars)}")
    print(f"Rejected:  {len(import_result.rejected_rows)}")
    for rejected in import_result.rejected_rows[:_MAX_PRINTED_REJECTIONS]:
        print(
            f"  line {rejected.line_number}: {rejected.reason_code}: {rejected.detail}"
        )
    remaining = len(import_result.rejected_rows) - _MAX_PRINTED_REJECTIONS
    if remaining > 0:
        print(f"  ... and {remaining} more rejected row(s)")

    instrument_metadata = try_get_instrument_metadata(args.instrument)

    bus = EventBus()
    events_seen: list[str] = []
    for event_cls in _subscribable_event_types():
        bus.subscribe(event_cls, lambda event: events_seen.append(type(event).__name__))

    try:
        report = certify_dataset(
            import_result,
            canonical_instrument=args.instrument,
            timeframe=args.timeframe,
            source_provider=args.provider,
            source_dataset_id=args.source_dataset_id,
            source_revision=args.source_revision,
            source_origin=args.source_origin,
            instrument_metadata_version=(
                instrument_metadata.metadata_version
                if instrument_metadata is not None
                else None
            ),
            bus=bus,
            dry_run=args.dry_run,
        )
    except DatasetIdentityConflictError as exc:
        print(f"\nREJECTED (dataset identity conflict): {exc}", file=sys.stderr)
        return 1

    print(
        f"\n{'DRY RUN — no database write performed' if args.dry_run else 'Certification result'}"
    )
    print(f"Certification status: {report.certification_status}")
    print(f"Dataset ID:           {report.dataset_id}")
    print(f"Dataset fingerprint:  {report.dataset_fingerprint}")
    print(f"Completeness:         {report.completeness_percentage_string()}")
    print("Reasons:")
    for reason in report.certification_reasons:
        print(f"  - {reason}")
    if not args.dry_run:
        print(f"Events published: {events_seen or '(none)'}")

    report_json = _report_to_json(report)
    print("\n--- machine-readable certification report (JSON) ---")
    print(report_json)
    if args.json_out is not None:
        args.json_out.write_text(report_json)

    return 1 if report.certification_status in _NON_PROMOTABLE_STATUSES else 0


def _subscribable_event_types() -> tuple[type, ...]:
    from aurum_contracts import (
        DatasetCertificationCompleted,
        DatasetImported,
        DatasetRejected,
    )

    return (DatasetImported, DatasetCertificationCompleted, DatasetRejected)


if __name__ == "__main__":
    raise SystemExit(main())
