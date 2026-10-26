"""Coverage profile and execution-data limitations of a dataset (P836 §2).

`quality.audit` answers "may research use this file?". This answers the
questions a researcher asks next: what period does it cover, how much of
the expected trading time is actually present, where the holes are, and
what the data cannot support (bid/ask, volume, futures transfer).

"Expected" bars use one stated calendar, never a guessed exchange
schedule: a 24x5 market open Sunday 18:00 to Friday 17:00 New York with
a daily 17:00-18:00 break (spot metals and FX; CME metals and index
futures follow the same weekly shape). Exchange holidays and early
closes are not modelled, so they show up as missing bars — reported, not
hidden. Nothing here repairs or fills anything.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from aurum_core.strategy_lab.data.bars import NS_PER_SECOND, BarSeries
from aurum_core.strategy_lab.data.manifest import DatasetManifest
from aurum_core.strategy_lab.data.sessions import NEW_YORK, local_ns

PROFILE_VERSION = "coverage-profile-v1"
CALENDAR = "24x5: Sun 18:00 - Fri 17:00 America/New_York, daily 17:00-18:00 break"
_NS_PER_MINUTE = 60 * NS_PER_SECOND
_NS_PER_DAY = 86_400 * NS_PER_SECOND
_TOP_GAPS = 10


def _expected_open(open_ns: np.ndarray) -> np.ndarray:
    """True where `CALENDAR` says the market is open at this bar open."""
    local = local_ns(open_ns.astype(np.int64), NEW_YORK)
    minute = (local % _NS_PER_DAY) // _NS_PER_MINUTE
    # 1970-01-01 was a Thursday: weekday 0 = Monday.
    weekday = ((local // _NS_PER_DAY) + 3) % 7
    in_break = (minute >= 17 * 60) & (minute < 18 * 60)
    friday_closed = (weekday == 4) & (minute >= 17 * 60)
    saturday = weekday == 5
    sunday_closed = (weekday == 6) & (minute < 18 * 60)
    return np.asarray(~(in_break | friday_closed | saturday | sunday_closed))


def _year(ns: np.ndarray) -> np.ndarray:
    return np.asarray(
        ns.astype("datetime64[ns]").astype("datetime64[Y]").astype(int) + 1970
    )


def coverage_profile(bars: BarSeries) -> dict[str, Any]:
    n = len(bars)
    if n == 0:
        return {"profile_version": PROFILE_VERSION, "n_bars": 0}
    step = np.int64(bars.timeframe_seconds * NS_PER_SECOND)
    first = int(bars.open_ns[0])
    last = int(bars.open_ns[-1])
    grid = np.arange(first - first % step, last + 1, step, dtype=np.int64)
    expected = grid[_expected_open(grid)]
    present = np.isin(expected, bars.open_ns)
    outside = ~_expected_open(bars.open_ns)

    by_year: dict[str, dict[str, Any]] = {}
    years = _year(expected)
    for y in np.unique(years).tolist():
        mask = years == y
        n_exp = int(mask.sum())
        n_have = int(present[mask].sum())
        by_year[str(y)] = {
            "expected_bars": n_exp,
            "present_bars": n_have,
            "missing_share": round(1 - n_have / n_exp, 5) if n_exp else None,
        }

    local = local_ns(expected, NEW_YORK)
    hour = ((local % _NS_PER_DAY) // (60 * _NS_PER_MINUTE)).astype(int)
    by_ny_hour = {
        f"{h:02d}": round(1 - float(present[hour == h].mean()), 5)
        for h in range(24)
        if (hour == h).any()
    }

    # Longest runs of missing expected bars, with their UTC bounds.
    missing_idx = np.flatnonzero(~present)
    runs: list[tuple[int, int]] = []
    if len(missing_idx):
        breaks = np.flatnonzero(np.diff(missing_idx) > 1)
        starts = np.r_[missing_idx[0], missing_idx[breaks + 1]]
        ends = np.r_[missing_idx[breaks], missing_idx[-1]]
        runs = sorted(
            zip(starts.tolist(), ends.tolist(), strict=True),
            key=lambda r: r[1] - r[0],
            reverse=True,
        )[:_TOP_GAPS]

    def iso(ns: int) -> str:
        return str(np.datetime64(ns, "ns").astype("datetime64[s]")) + "Z"

    span_days = (last - first) / _NS_PER_DAY
    return {
        "profile_version": PROFILE_VERSION,
        "calendar": CALENDAR,
        "instrument": bars.instrument,
        "timeframe_seconds": bars.timeframe_seconds,
        "n_bars": n,
        "first_open_utc": iso(first),
        "last_open_utc": iso(last),
        "span_days": round(span_days, 2),
        "span_years": round(span_days / 365.25, 2),
        "timezone": "UTC (bar open times; sessions resolved DST-correct via IANA)",
        "expected_bars": len(expected),
        "present_expected_bars": int(present.sum()),
        "missing_share": round(1 - float(present.mean()), 5) if len(expected) else None,
        "bars_outside_calendar": int(outside.sum()),
        "missing_by_year": by_year,
        "missing_share_by_ny_hour": by_ny_hour,
        "longest_missing_runs": [
            {
                "from_utc": iso(int(expected[a])),
                "to_utc": iso(int(expected[b])),
                "bars": b - a + 1,
            }
            for a, b in runs
        ],
        "data_level": bars.data_level,
        "volume_type": bars.volume_type,
    }


def execution_limitations(
    bars: BarSeries, manifest: DatasetManifest | None
) -> list[str]:
    """What this dataset cannot support. Each line is a reason a result
    computed on it must be read narrowly, not a defect to repair."""
    out: list[str] = []
    if bars.spread is None:
        out.append(
            "no bid/ask: spread and slippage are owner-declared constants, not "
            "observed; spread-regime and liquidity filters are unavailable (L1 only)"
        )
    if not bars.has_real_volume:
        out.append(
            f"volume is {bars.volume_type!r}: VWAP, relative-volume and volume-"
            "confirmed families are blocked; never substituted with a proxy"
        )
    if bars.timeframe_seconds > 60:
        out.append(
            f"{bars.timeframe_seconds // 60}-minute bars: intrabar order of high and "
            "low is unknown; same-bar stop/target ambiguity is resolved against the "
            "trader and the optimistic bound is reported beside it"
        )
    if manifest is not None:
        if manifest.contract_type in ("spot", "cfd"):
            out.append(
                f"{manifest.contract_type} prices: results do not transfer to the "
                "exchange-traded future without retesting on futures data"
            )
        if manifest.contract_type == "futures" and not manifest.roll_method:
            out.append("futures without a declared roll method: roll gaps unmasked")
        if manifest.source_origin != "real_market":
            out.append(
                f"source_origin={manifest.source_origin!r}: engineering use only, "
                "never research evidence"
            )
    out.append(
        "no order-book depth: queue position, partial fills and market impact "
        "are not modelled (orders fill completely or not at all)"
    )
    return out
