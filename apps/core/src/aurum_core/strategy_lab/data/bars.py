"""`BarSeries`: the lab's in-memory market-data container.

Columnar numpy arrays, one row per bar, indexed by the bar's **open**
time in UTC epoch nanoseconds. A strategy decides at a bar's close
(`open + timeframe`), so bar `i` is fully known only from
`close_ns[i]` onward; the engine never fills an order on the bar that
produced it (DOC-11 §3).

Prices arrive as text and are parsed through `Decimal` first so the
vendor's precision is measured (and recorded on the manifest) before
the value becomes binary64 for vectorised research arithmetic — see
ADR-0067 for why the lab, unlike the live Feature Engine, computes in
float64.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np
import numpy.typing as npt

from aurum_core.strategy_lab.vocabulary import ContractType, DataLevel

FloatArray = npt.NDArray[np.float64]
IntArray = npt.NDArray[np.int64]
BoolArray = npt.NDArray[np.bool_]

NS_PER_SECOND = 1_000_000_000


class DataError(ValueError):
    """Malformed or missing market data. Never repaired silently."""


@dataclass(frozen=True, slots=True, kw_only=True)
class BarSeries:
    instrument: str
    contract_type: ContractType
    timeframe_seconds: int
    open_ns: IntArray
    open: FloatArray
    high: FloatArray
    low: FloatArray
    close: FloatArray
    volume: FloatArray
    """NaN where the source supplied no volume. Never 0.0 for 'missing'."""
    volume_type: str
    """`real_volume`, `tick_volume` or `none` — tick counts from a CFD
    feed are not exchange volume and are labelled as such."""
    spread: FloatArray | None = None
    """Ask minus bid at the bar open, in price units, when the source
    carries bid/ask (L2). `None` on L1 data: spread is then an explicit,
    labelled assumption of the cost model."""
    price_decimals: int = 0
    attrs: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        n = len(self.open_ns)
        for name in ("open", "high", "low", "close", "volume"):
            if len(getattr(self, name)) != n:
                raise DataError(
                    f"{self.instrument}: column {name} has the wrong length"
                )
        if self.spread is not None and len(self.spread) != n:
            raise DataError(f"{self.instrument}: spread has the wrong length")
        if self.timeframe_seconds <= 0:
            raise DataError("timeframe_seconds must be positive")

    def __len__(self) -> int:
        return len(self.open_ns)

    @property
    def close_ns(self) -> IntArray:
        return self.open_ns + np.int64(self.timeframe_seconds * NS_PER_SECOND)

    @property
    def data_level(self) -> DataLevel:
        return "L2" if self.spread is not None else "L1"

    @property
    def has_real_volume(self) -> bool:
        return self.volume_type == "real_volume" and bool(
            np.isfinite(self.volume).any()
        )

    def slice(self, start: int, stop: int) -> BarSeries:
        sl = slice(start, stop)
        return BarSeries(
            instrument=self.instrument,
            contract_type=self.contract_type,
            timeframe_seconds=self.timeframe_seconds,
            open_ns=self.open_ns[sl],
            open=self.open[sl],
            high=self.high[sl],
            low=self.low[sl],
            close=self.close[sl],
            volume=self.volume[sl],
            volume_type=self.volume_type,
            spread=None if self.spread is None else self.spread[sl],
            price_decimals=self.price_decimals,
            attrs=dict(self.attrs),
        )

    def index_at_or_after(self, ns: int) -> int:
        return int(np.searchsorted(self.open_ns, ns, side="left"))


def _parse_ts(text: str) -> int:
    raw = text.strip()
    if not raw:
        raise DataError("empty timestamp")
    if raw.isdigit():
        value = int(raw)
        # Seconds, milliseconds or nanoseconds since the epoch, by magnitude.
        if value < 10**11:
            return value * NS_PER_SECOND
        if value < 10**14:
            return value * 1_000_000
        return value
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise DataError(f"unparseable timestamp {raw!r}") from exc
    if parsed.tzinfo is None:
        raise DataError(
            f"timestamp {raw!r} has no timezone; refusing to guess (declare it in the file)"
        )
    utc = parsed.astimezone(UTC)
    return int(utc.timestamp()) * NS_PER_SECOND + utc.microsecond * 1000


def _parse_price(text: str, *, column: str, line: int) -> tuple[float, int]:
    try:
        value = Decimal(text.strip())
    except InvalidOperation as exc:
        raise DataError(f"line {line}: {column}={text!r} is not a number") from exc
    if not value.is_finite():
        raise DataError(f"line {line}: {column}={text!r} is not finite")
    exponent = value.as_tuple().exponent
    decimals = -exponent if isinstance(exponent, int) and exponent < 0 else 0
    return float(value), decimals


_TS_COLUMNS = (
    "open_time",
    "timestamp",
    "ts",
    "time",
    "datetime",
    "event_timestamp",
    "date",
)


def load_csv(
    path: Path,
    *,
    instrument: str,
    contract_type: ContractType,
    timeframe_seconds: int,
    volume_type: str,
    allow_missing_volume: bool = False,
) -> BarSeries:
    """Load OHLC(V) bars from CSV.

    Required columns: a timestamp column (one of `_TS_COLUMNS`, the bar's
    open time, timezone-qualified or epoch), `open`, `high`, `low`,
    `close`. Optional: `volume`; `bid_open` and `ask_open` (or
    `bid`/`ask`) which make the series L2.

    Missing volume raises unless `allow_missing_volume=True`, in which
    case it becomes NaN — never 0.0 (BARAR-ZENIN P-06).
    """
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise DataError(f"{path}: empty file")
        header = {h.strip().lower(): h for h in reader.fieldnames}
        ts_col = next((header[c] for c in _TS_COLUMNS if c in header), None)
        if ts_col is None:
            raise DataError(
                f"{path}: no timestamp column (expected one of {_TS_COLUMNS})"
            )
        for col in ("open", "high", "low", "close"):
            if col not in header:
                raise DataError(f"{path}: missing column {col!r}")
        vol_col = header.get("volume")
        if vol_col is None and not allow_missing_volume:
            raise DataError(
                f"{path}: no volume column; pass allow_missing_volume=True to record NaN"
            )
        bid_col = header.get("bid_open") or header.get("bid")
        ask_col = header.get("ask_open") or header.get("ask")
        ts: list[int] = []
        cols: dict[str, list[float]] = {k: [] for k in ("open", "high", "low", "close")}
        vols: list[float] = []
        spreads: list[float] = []
        decimals = 0
        for line, row in enumerate(reader, start=2):
            ts.append(_parse_ts(row[ts_col]))
            for col in cols:
                value, d = _parse_price(row[header[col]], column=col, line=line)
                cols[col].append(value)
                decimals = max(decimals, d)
            if vol_col is not None:
                text = (row.get(vol_col) or "").strip()
                if text == "":
                    if not allow_missing_volume:
                        raise DataError(f"line {line}: empty volume")
                    vols.append(math.nan)
                else:
                    vols.append(float(Decimal(text)))
            else:
                vols.append(math.nan)
            if bid_col is not None and ask_col is not None:
                bid, _ = _parse_price(row[bid_col], column="bid", line=line)
                ask, _ = _parse_price(row[ask_col], column="ask", line=line)
                spreads.append(ask - bid)
    if not ts:
        raise DataError(f"{path}: no rows")
    return BarSeries(
        instrument=instrument,
        contract_type=contract_type,
        timeframe_seconds=timeframe_seconds,
        open_ns=np.asarray(ts, dtype=np.int64),
        open=np.asarray(cols["open"], dtype=np.float64),
        high=np.asarray(cols["high"], dtype=np.float64),
        low=np.asarray(cols["low"], dtype=np.float64),
        close=np.asarray(cols["close"], dtype=np.float64),
        volume=np.asarray(vols, dtype=np.float64),
        volume_type=volume_type if vol_col is not None else "none",
        spread=np.asarray(spreads, dtype=np.float64) if spreads else None,
        price_decimals=decimals,
    )


def load_parquet(
    path: Path,
    *,
    instrument: str,
    contract_type: ContractType,
    timeframe_seconds: int,
    volume_type: str,
) -> BarSeries:
    """Load from Parquet written by `scripts/strategy_lab_export.py`.
    Columns: `open_ns` (int64 UTC ns), `open`, `high`, `low`, `close`,
    `volume` (float, NaN allowed), optional `spread`. Prices in Parquet
    are already float; precision is taken from the manifest."""
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise DataError(
            "pyarrow is required for Parquet: pip install 'aurum-core[lab]'"
        ) from exc
    table = pq.read_table(path)
    names = set(table.column_names)
    for required in ("open_ns", "open", "high", "low", "close"):
        if required not in names:
            raise DataError(f"{path}: missing column {required!r}")

    def col(name: str, dtype: type) -> npt.NDArray[np.generic]:
        return np.asarray(
            table.column(name).to_numpy(zero_copy_only=False), dtype=dtype
        )

    volume = (
        col("volume", np.float64)
        if "volume" in names
        else np.full(table.num_rows, np.nan)
    )
    return BarSeries(
        instrument=instrument,
        contract_type=contract_type,
        timeframe_seconds=timeframe_seconds,
        open_ns=col("open_ns", np.int64).astype(np.int64),
        open=col("open", np.float64).astype(np.float64),
        high=col("high", np.float64).astype(np.float64),
        low=col("low", np.float64).astype(np.float64),
        close=col("close", np.float64).astype(np.float64),
        volume=volume.astype(np.float64),
        volume_type=volume_type if "volume" in names else "none",
        spread=(
            col("spread", np.float64).astype(np.float64) if "spread" in names else None
        ),
    )


def resample(bars: BarSeries, timeframe_seconds: int) -> BarSeries:
    """Aggregate to a coarser, epoch-aligned timeframe. A target bucket is
    emitted only from the source bars that exist; it is never padded."""
    if timeframe_seconds % bars.timeframe_seconds:
        raise DataError(
            f"cannot resample {bars.timeframe_seconds}s to {timeframe_seconds}s "
            "(not a whole multiple)"
        )
    if timeframe_seconds == bars.timeframe_seconds:
        return bars
    step = np.int64(timeframe_seconds * NS_PER_SECOND)
    bucket = (bars.open_ns // step) * step
    starts = np.flatnonzero(np.r_[True, bucket[1:] != bucket[:-1]])
    ends = np.r_[starts[1:], len(bucket)]
    high = np.maximum.reduceat(bars.high, starts)
    low = np.minimum.reduceat(bars.low, starts)
    vol_filled = np.where(np.isfinite(bars.volume), bars.volume, 0.0)
    volume = np.add.reduceat(vol_filled, starts)
    any_vol = np.logical_or.reduceat(np.isfinite(bars.volume), starts)
    volume = np.where(any_vol, volume, np.nan)
    return BarSeries(
        instrument=bars.instrument,
        contract_type=bars.contract_type,
        timeframe_seconds=timeframe_seconds,
        open_ns=bucket[starts].astype(np.int64),
        open=bars.open[starts],
        high=high,
        low=low,
        close=bars.close[ends - 1],
        volume=volume,
        volume_type=bars.volume_type,
        spread=None if bars.spread is None else bars.spread[starts],
        price_decimals=bars.price_decimals,
        attrs=dict(bars.attrs),
    )
