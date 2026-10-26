#!/usr/bin/env python3
"""Read-only inventory of what market data Aurum's store actually holds —
step one of P836 ("locate the existing four-year gold dataset") before
anything is exported to the Strategy Lab.

    cd apps/core
    .venv/bin/python scripts/strategy_lab_inventory.py            # real rows only
    .venv/bin/python scripts/strategy_lab_inventory.py --json out.json
    .venv/bin/python scripts/strategy_lab_inventory.py --include-test

For every (instrument, timeframe) in `marketdata.candles` and every
(vendor, instrument, resolution) in `marketdata.normalised_bars` it
reports row counts, first/last bar, the synthetic flag and how many rows
carry a volume value. Test fixtures are hidden unless asked for: the test
suite writes hundreds of thousands of fixture rows into the same database
(`XAU/USD-PAPER-full-<hex>`, `TEST/RUNNER-HAPPY-<hex>`, ...) and they must
never be mistaken for market history. A fixture is any instrument name
with a hyphen (no real symbol has one) or a test keyword, and any row from
the `fake-test-vendor` / `fixture` vendors. Small series that survive the
filter are still shown; judge them by their row counts and dates.

Nothing is written, repaired or exported. The script only issues SELECTs.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sqlalchemy import func, select

from aurum_core.marketdata.db import session_scope
from aurum_core.marketdata.models import Candle, NormalisedBar

_FIXTURE = re.compile(r"-|TEST|FIXTURE", re.I)


def _rows(include_test: bool) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {"candles": [], "normalised_bars": []}
    with session_scope() as session:
        for row in session.execute(
            select(
                Candle.instrument,
                Candle.timeframe,
                Candle.is_synthetic,
                func.count(),
                func.min(Candle.open_time),
                func.max(Candle.open_time),
                func.count(Candle.volume),
            ).group_by(Candle.instrument, Candle.timeframe, Candle.is_synthetic)
        ):
            inst, tf, synth, n, first, last, with_volume = row
            if not include_test and _FIXTURE.search(inst):
                continue
            out["candles"].append(
                {
                    "instrument": inst,
                    "timeframe": tf,
                    "is_synthetic": synth,
                    "rows": n,
                    "first_open_utc": first.isoformat(),
                    "last_open_utc": last.isoformat(),
                    "rows_with_volume": with_volume,
                }
            )
        for row in session.execute(
            select(
                NormalisedBar.vendor,
                NormalisedBar.instrument,
                NormalisedBar.resolution,
                NormalisedBar.is_synthetic,
                func.count(),
                func.min(NormalisedBar.open_time),
                func.max(NormalisedBar.open_time),
                func.count(NormalisedBar.volume),
            ).group_by(
                NormalisedBar.vendor,
                NormalisedBar.instrument,
                NormalisedBar.resolution,
                NormalisedBar.is_synthetic,
            )
        ):
            vendor, inst, res, synth, n, first, last, with_volume = row
            if not include_test and (
                _FIXTURE.search(inst) or vendor in ("fake-test-vendor", "fixture")
            ):
                continue
            out["normalised_bars"].append(
                {
                    "vendor": vendor,
                    "instrument": inst,
                    "resolution": res,
                    "is_synthetic": synth,
                    "rows": n,
                    "first_open_utc": first.isoformat(),
                    "last_open_utc": last.isoformat(),
                    "rows_with_volume": with_volume,
                }
            )
    for key in out:
        out[key].sort(key=lambda r: (-int(r["rows"]), r["instrument"]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--include-test", action="store_true")
    ap.add_argument("--json")
    args = ap.parse_args()
    inventory = _rows(args.include_test)
    for table, rows in inventory.items():
        print(f"\n{table}: {len(rows)} series")
        for r in rows:
            label = r.get("timeframe") or r.get("resolution")
            vendor = f"{r['vendor']:<24} " if "vendor" in r else ""
            print(
                f"  {vendor}{r['instrument']:<20} {label:<4} rows={r['rows']:>9} "
                f"{r['first_open_utc'][:10]} -> {r['last_open_utc'][:10]} "
                f"synthetic={r['is_synthetic']} with_volume={r['rows_with_volume']}"
            )
    if not any(inventory.values()):
        print(
            "\nNo non-fixture market data in this database. Real history must be "
            "ingested (scripts/import_market_data.py) before anything can be exported."
        )
    if args.json:
        Path(args.json).expanduser().write_text(
            json.dumps(inventory, indent=1), encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
