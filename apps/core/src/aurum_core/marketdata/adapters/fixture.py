"""Fixture/file adapter (docs/04 §2): "A second adapter (fixture/file
adapter) exists from Phase 2 onward — it is the test seam proving
replaceability (T-INT) and the source of CI fixtures."

This is real, production `marketdata` code — not a test double living
under `tests/` — but the *data files* it reads are synthetic (docs/02
P-11) and conventionally kept under `apps/core/tests/support/fixtures/
marketdata/` (test-support territory, same convention as
`tests/support/fixture_candles.py`, Milestone 1). `capabilities.
is_synthetic` is always `True` for this adapter: `marketdata.integrity`
uses that flag to structurally refuse `verified` status to anything this
adapter ever supplies, regardless of how clean the fixture data looks.

File format: one CSV per (instrument, resolution), named
`{instrument-with-slash-removed}_{resolution}.csv`, columns
`open_time,open,high,low,close,volume` — `open_time` an ISO-8601 UTC
string, `open`/`high`/`low`/`close` plain decimal strings (never parsed
to float here — this adapter's job ends at handing back the vendor's own
text; `marketdata.normalisation` does the exact `Price` parsing),
`volume` a plain integer string or empty.

**Milestone 23 reclassification**: this adapter's files (and every file
under `apps/core/tests/support/fixtures/marketdata/`) are test-only,
non-market evidence. In `dataset_certification`'s vocabulary
(`dataset_contract.SourceOrigin`), anything this adapter ever supplies is
`"synthetic"`, never `"real_market"` — `dataset_certification.
assert_dataset_promotable_for_research` is a *structural* guard, not a
convention: it raises unless `source_origin == "real_market"`, so no
amount of "this fixture data looks clean" can make it eligible for
promotion as research evidence. This is the same principle
`capabilities.is_synthetic` already enforces one layer down, for the
live/replay L0-L2 pipeline's own `verified` state (see this class's
`capabilities` property below).
"""

import csv
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from aurum_core.marketdata.adapters.base import (
    AdapterCapabilities,
    HistoricalBar,
)

_ADAPTER_VERSION = "1.0.0"
_VENDOR_ID = "fixture"


def _instrument_slug(instrument: str) -> str:
    return instrument.replace("/", "")


def _parse_open_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class FixtureFileAdapter:
    """Reads bundled synthetic CSV fixtures. Fully functional — this is
    the adapter every Milestone 2 integration/replay/lineage test
    actually ingests through."""

    def __init__(self, fixture_dir: Path) -> None:
        self._fixture_dir = fixture_dir

    @property
    def capabilities(self) -> AdapterCapabilities:
        return AdapterCapabilities(
            vendor_id=_VENDOR_ID,
            adapter_version=_ADAPTER_VERSION,
            supports_ticks=False,
            supports_historical_bars=True,
            supported_resolutions=("1m", "5m", "15m", "1h", "4h"),
            symbol_format_example="XAU/USD",
            is_synthetic=True,
        )

    def fetch_historical_bars(
        self, *, instrument: str, resolution: str, start: datetime, end: datetime
    ) -> Iterator[HistoricalBar]:
        path = self._fixture_dir / f"{_instrument_slug(instrument)}_{resolution}.csv"
        if not path.is_file():
            raise FileNotFoundError(
                f"no fixture file for instrument={instrument!r} "
                f"resolution={resolution!r}: expected {path}"
            )
        rows: list[HistoricalBar] = []
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            for line_number, row in enumerate(reader, start=2):
                open_time = _parse_open_time(row["open_time"])
                if not (start <= open_time < end):
                    continue
                volume = row.get("volume", "").strip()
                rows.append(
                    HistoricalBar(
                        vendor=_VENDOR_ID,
                        instrument=instrument,
                        resolution=resolution,
                        open_time=open_time,
                        open=row["open"].strip(),
                        high=row["high"].strip(),
                        low=row["low"].strip(),
                        close=row["close"].strip(),
                        volume=volume or None,
                        raw_payload=dict(row),
                        vendor_sequence=f"{path.name}:{line_number}",
                    )
                )
        rows.sort(key=lambda bar: bar.open_time)
        yield from rows
