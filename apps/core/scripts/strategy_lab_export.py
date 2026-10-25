#!/usr/bin/env python3
"""Export verified candles from Aurum's market-data store into a Strategy
Lab dataset (CSV + provenance manifest).

    cd apps/core
    .venv/bin/python scripts/strategy_lab_export.py \\
        --instrument "XAU/USD" --timeframe 5m \\
        --start 2022-01-01T00:00:00Z --end 2026-08-09T00:00:00Z \\
        --provider london_strategic_edge --source-origin real_market \\
        --contract-type spot --licence "LSE account terms (owner)" \\
        --out ~/Aurum-Research/data/xauusd_5m.csv

Reads **only** through `marketdata.MarketView` — the governed, verified-
only, time-bounded read path every Aurum research read uses — so an
unverified candle can never reach the lab. Prices are written from the
exact `Price` mantissa/scale (no float round trip in the file). Every
argument that could otherwise be guessed (provider, origin, contract
type, licence) is required, mirroring `scripts/import_market_data.py`.

`strategy_lab` itself has no import path to `marketdata` (its import
contract forbids it); this script is the one sanctioned bridge.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aurum_core.marketdata.market_view import MarketView
from aurum_core.strategy_lab.data.bars import load_csv
from aurum_core.strategy_lab.data.manifest import (
    DatasetManifest,
    write_manifest,
)
from aurum_core.strategy_lab.data.quality import audit

TIMEFRAME_SECONDS = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400}


def _utc(text: str) -> datetime:
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _price(p: object) -> str:
    mantissa = int(p.mantissa)  # type: ignore[attr-defined]
    scale = int(p.scale)  # type: ignore[attr-defined]
    sign = "-" if mantissa < 0 else ""
    digits = str(abs(mantissa)).rjust(scale + 1, "0")
    return f"{sign}{digits[:-scale]}.{digits[-scale:]}" if scale else f"{sign}{digits}"


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--instrument", required=True)
    ap.add_argument("--timeframe", required=True, choices=sorted(TIMEFRAME_SECONDS))
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--provider", required=True)
    ap.add_argument(
        "--source-origin", required=True, choices=["real_market", "sample", "synthetic"]
    )
    ap.add_argument(
        "--contract-type",
        required=True,
        choices=["futures", "cfd", "spot", "index_cash", "etf"],
    )
    ap.add_argument("--licence", required=True)
    ap.add_argument("--roll-method")
    ap.add_argument("--out", required=True)
    ap.add_argument("--chunk-days", type=int, default=30)
    args = ap.parse_args()

    start, end = _utc(args.start), _utc(args.end)
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    tf = TIMEFRAME_SECONDS[args.timeframe]
    rows = 0
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["open_time", "open", "high", "low", "close", "volume"])
        cursor = start
        while cursor < end:
            chunk_end = min(end, cursor + timedelta(days=args.chunk_days))
            view = MarketView(evaluation_time=chunk_end)
            for c in view.candles(
                instrument=args.instrument, timeframe=args.timeframe, start=cursor
            ):
                writer.writerow(
                    [
                        c.open_time.isoformat(),
                        _price(c.open),
                        _price(c.high),
                        _price(c.low),
                        _price(c.close),
                        "",
                    ]
                )
                rows += 1
            cursor = chunk_end
    if rows == 0:
        print("no verified candles in range; nothing exported", file=sys.stderr)
        return 1
    # MarketView serves no volume field: the export says so rather than inventing one.
    bars = load_csv(
        out,
        instrument=args.instrument,
        contract_type=args.contract_type,
        timeframe_seconds=tf,
        volume_type="none",
        allow_missing_volume=True,
    )
    manifest = write_manifest(
        out,
        bars,
        DatasetManifest(
            dataset_id=f"{args.provider}-{args.instrument.replace('/', '')}-{args.timeframe}-{start.date()}-{end.date()}",
            instrument=args.instrument,
            contract_type=args.contract_type,
            provider=args.provider,
            source_origin=args.source_origin,
            timeframe_seconds=tf,
            data_level=bars.data_level,
            volume_type="none",
            file=out.name,
            file_format="csv",
            source_timezone="UTC",
            roll_method=args.roll_method,
            licence=args.licence,
            lineage=f"aurum marketdata.MarketView verified candles, exported {datetime.now(tz=UTC).isoformat()}",
            certification_status="VERIFIED_VIA_MARKETVIEW",
        ),
    )
    report = audit(bars, manifest)
    print(
        f"exported {rows} verified candles to {out}; fingerprint {manifest.fingerprint[:16]}; quality {report.status}"
    )
    for w in report.warnings:
        print(f"  warning: {w}")
    return 0 if report.status != "FAIL" else 1


if __name__ == "__main__":
    sys.exit(main())
