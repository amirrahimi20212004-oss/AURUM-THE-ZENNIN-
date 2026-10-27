#!/usr/bin/env python3
"""Operator CLI — data-quality report over already-ingested L0/L1/L2
market data (Milestone 65 deliverable).

    python scripts/data_quality_report.py \\
        --instrument "XAU/USD" --instrument "EUR/USD" \\
        --timeframe 5m --timeframe 1h \\
        --start 2026-06-30T20:00:00 --end 2026-07-15T00:00:00

Prints a machine-readable JSON report to stdout. Calls no external
vendor. **Not read-only** (corrected 2026-10-27, docs/86): it runs
`marketdata.integrity.run_integrity_checks`, which writes a new
`data_quality_states` row whenever the verdict for the window changes, and
one missing interval marks the whole window `bad`. `MarketView` (and so the
strategy-lab export) serves only candles whose latest state is `verified`,
so running this over a long window can withdraw verified history. Use short
windows, or the read-only query in docs/86 step 5 to inspect states. See
`aurum_core.marketdata.data_quality_report` for what each field means.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aurum_core.marketdata.data_quality_report import build_data_quality_report


def _parse_utc(text: str) -> datetime:
    value = datetime.fromisoformat(text)
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--instrument", action="append", required=True, dest="instruments"
    )
    parser.add_argument(
        "--timeframe", action="append", required=True, dest="timeframes"
    )
    parser.add_argument("--start", required=True, type=_parse_utc)
    parser.add_argument("--end", required=True, type=_parse_utc)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)

    report = build_data_quality_report(
        instruments=tuple(args.instruments),
        timeframes=tuple(args.timeframes),
        start=args.start,
        end=args.end,
    )
    report_json = json.dumps(asdict(report), indent=2, default=str, sort_keys=True)
    print(report_json)
    if args.json_out is not None:
        args.json_out.write_text(report_json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
