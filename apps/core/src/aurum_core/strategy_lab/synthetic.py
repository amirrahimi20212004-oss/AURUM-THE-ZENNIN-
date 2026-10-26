"""Synthetic bars for **engineering tests only**.

Every series built here is labelled `source_origin="synthetic"` on its
manifest, which `data.manifest.assert_research_eligible` refuses — so a
synthetic result can never become research evidence, however it is
routed. Two uses, both about the *software*, not about markets:

* **Null tests**: a driftless random walk. A correct pipeline must find
  no edge here (after costs, every strategy should lose roughly its
  costs). A large edge on a random walk is a bug (BARAR-ZENIN P-05).
* **Power tests**: a random walk with a *planted* effect (e.g. returns
  that persist after a large bar). A correct pipeline must detect what
  was planted. If it cannot, it cannot detect a real effect either.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from aurum_core.strategy_lab.data.bars import NS_PER_SECOND, BarSeries
from aurum_core.strategy_lab.data.manifest import DatasetManifest, fingerprint_bars


@dataclass(frozen=True, slots=True)
class SyntheticSpec:
    start: str = "2022-01-03T00:00:00+00:00"
    days: int = 60
    timeframe_seconds: int = 300
    start_price: float = 2000.0
    vol_per_bar: float = 0.0008
    seed: int = 7
    persistence: float = 0.0
    """Planted effect: next-bar expected return = persistence x previous
    bar's return (0 = pure random walk)."""
    weekdays_only: bool = True
    price_decimals: int = 2


def synthetic_bars(spec: SyntheticSpec, *, instrument: str = "SYNTH") -> BarSeries:
    rng = np.random.Generator(np.random.PCG64(spec.seed))
    start_ns = (
        int(datetime.fromisoformat(spec.start).astimezone(UTC).timestamp())
        * NS_PER_SECOND
    )
    step = spec.timeframe_seconds * NS_PER_SECOND
    per_day = 86_400 // spec.timeframe_seconds
    times = start_ns + np.arange(spec.days * per_day, dtype=np.int64) * step
    if spec.weekdays_only:
        weekday = ((times // (86_400 * NS_PER_SECOND)) + 3) % 7
        times = times[weekday < 5]
    n = len(times)
    shocks = rng.standard_normal(n) * spec.vol_per_bar
    rets = np.empty(n)
    prev = 0.0
    for i in range(n):
        prev = spec.persistence * prev + shocks[i]
        rets[i] = prev
    close = spec.start_price * np.exp(np.cumsum(rets))
    open_ = np.r_[spec.start_price, close[:-1]]
    # High and low are the extremes of a *continuous* Brownian bridge from
    # open to close (log price), drawn from their exact distribution:
    #   P(max >= m) = exp(-2 m (m - b) / s^2),  m >= max(0, b)
    # so M = (b + sqrt(b^2 - 2 s^2 ln U)) / 2, and the minimum mirrors it.
    # Two earlier constructions each manufactured an edge on a random walk
    # (docs/85 §7, engineering findings E1-E2): independent wicks beyond
    # open/close gave limit orders free fills, and a 16-step discrete bridge
    # jumped *through* stops, which then exited at the stop level. Max and
    # min are sampled independently (their joint law is approximated); each
    # marginal is exact, and any (max, min) pair bounding open and close is
    # reachable by a continuous path.
    s2 = spec.vol_per_bar**2
    u = rng.random((2, n))
    lift = np.sqrt(rets**2 - 2.0 * s2 * np.log1p(-u))
    high = open_ * np.exp((rets + lift[0]) / 2.0)
    low = open_ * np.exp((rets - lift[1]) / 2.0)
    q = 10.0**spec.price_decimals

    def rnd(x: np.ndarray) -> np.ndarray:
        return np.round(x * q) / q

    o, h, lo, c = rnd(open_), rnd(high), rnd(low), rnd(close)
    h = np.maximum(h, np.maximum(o, c))
    lo = np.minimum(lo, np.minimum(o, c))
    volume = np.round(rng.gamma(2.0, 50.0, n)) + 1.0
    return BarSeries(
        instrument=instrument,
        contract_type="spot",
        timeframe_seconds=spec.timeframe_seconds,
        open_ns=times.astype(np.int64),
        open=o,
        high=h,
        low=lo,
        close=c,
        volume=volume.astype(np.float64),
        volume_type="real_volume",
        price_decimals=spec.price_decimals,
        attrs={"source_origin": "synthetic"},
    )


def synthetic_manifest(
    bars: BarSeries, *, dataset_id: str, file: str = ""
) -> DatasetManifest:
    return DatasetManifest(
        dataset_id=dataset_id,
        instrument=bars.instrument,
        contract_type=bars.contract_type,
        provider="synthetic",
        source_origin="synthetic",
        timeframe_seconds=bars.timeframe_seconds,
        data_level=bars.data_level,
        volume_type=bars.volume_type,
        file=file,
        file_format="csv",
        source_timezone="UTC",
        roll_method=None,
        licence="generated in-process; not market data",
        lineage="aurum_core.strategy_lab.synthetic",
        fingerprint=fingerprint_bars(bars),
        n_bars=len(bars),
        price_decimals=bars.price_decimals,
    )


def write_csv(bars: BarSeries, path: Path) -> Path:
    """Write bars as CSV with the series' own price precision."""
    import csv

    fmt = f"{{:.{bars.price_decimals}f}}"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["open_time", "open", "high", "low", "close", "volume"])
        for i in range(len(bars)):
            ts = datetime.fromtimestamp(int(bars.open_ns[i]) / 1e9, tz=UTC).isoformat()
            writer.writerow(
                [
                    ts,
                    fmt.format(bars.open[i]),
                    fmt.format(bars.high[i]),
                    fmt.format(bars.low[i]),
                    fmt.format(bars.close[i]),
                    int(bars.volume[i]),
                ]
            )
    return path
