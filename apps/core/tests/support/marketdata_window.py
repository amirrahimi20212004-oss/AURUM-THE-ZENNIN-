"""Shared `TypedDict`s so test files can build one `**window` kwargs
dict and reuse it across `ingest_historical_bars`/`normalise_raw_bars`/
`build_candles`/adapter calls without mypy strict losing track of each
key's type (a plain `dict[str, object]` can't be verified per-key on
`**` unpacking; a `TypedDict` can)."""

from datetime import datetime
from typing import TypedDict


class IngestWindow(TypedDict):
    instrument: str
    resolution: str
    start: datetime
    end: datetime


class BuildCandlesWindow(TypedDict):
    instrument: str
    source_resolution: str
    target_timeframe: str
    start: datetime
    end: datetime
