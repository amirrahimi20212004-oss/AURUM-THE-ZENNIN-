"""Data-quality audit (directive §12).

Every check reports; none repairs. `FAIL` blocks research on the
dataset; `WARN` is carried onto every result produced from it so a
caveat cannot be lost between the audit and the report.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal

import numpy as np

from aurum_core.strategy_lab.data.bars import NS_PER_SECOND, BarSeries
from aurum_core.strategy_lab.data.manifest import DatasetManifest
from aurum_core.strategy_lab.data.sessions import calendar_features

Severity = Literal["PASS", "WARN", "FAIL"]


@dataclass(frozen=True, slots=True)
class Check:
    name: str
    severity: Severity
    detail: str
    count: int = 0


@dataclass(slots=True)
class QualityReport:
    dataset_id: str
    status: Severity
    checks: list[Check] = field(default_factory=list)

    @property
    def warnings(self) -> list[str]:
        return [f"{c.name}: {c.detail}" for c in self.checks if c.severity == "WARN"]

    @property
    def failures(self) -> list[str]:
        return [f"{c.name}: {c.detail}" for c in self.checks if c.severity == "FAIL"]

    def as_dict(self) -> dict[str, object]:
        return {
            "dataset_id": self.dataset_id,
            "status": self.status,
            "checks": [asdict(c) for c in self.checks],
        }


def audit(bars: BarSeries, manifest: DatasetManifest | None = None) -> QualityReport:
    checks: list[Check] = []
    n = len(bars)
    dataset_id = manifest.dataset_id if manifest else bars.instrument

    def add(name: str, bad: int, severity_if_bad: Severity, detail: str) -> None:
        checks.append(Check(name, severity_if_bad if bad else "PASS", detail, bad))

    if n == 0:
        return QualityReport(
            dataset_id, "FAIL", [Check("non_empty", "FAIL", "no bars", 0)]
        )

    diffs = np.diff(bars.open_ns)
    add(
        "duplicate_timestamps",
        int((diffs == 0).sum()),
        "FAIL",
        "identical bar open times",
    )
    add(
        "monotonic_timestamps",
        int((diffs < 0).sum()),
        "FAIL",
        "timestamps go backwards",
    )
    step = np.int64(bars.timeframe_seconds * NS_PER_SECOND)
    add(
        "grid_alignment",
        int((bars.open_ns % step != 0).sum()),
        "WARN",
        f"bar opens not aligned to the {bars.timeframe_seconds}s epoch grid",
    )
    finite = (
        np.isfinite(bars.open)
        & np.isfinite(bars.high)
        & np.isfinite(bars.low)
        & np.isfinite(bars.close)
    )
    add("finite_prices", int((~finite).sum()), "FAIL", "NaN or infinite OHLC")
    add(
        "positive_prices",
        int(((bars.low <= 0) & finite).sum()),
        "FAIL",
        "non-positive low (not valid for any instrument this lab trades)",
    )
    ohlc_bad = (
        (bars.low > np.minimum(bars.open, bars.close))
        | (bars.high < np.maximum(bars.open, bars.close))
        | (bars.low > bars.high)
    ) & finite
    add(
        "ohlc_consistency",
        int(ohlc_bad.sum()),
        "FAIL",
        "low/high do not bracket open/close",
    )

    if bars.spread is not None:
        add("bid_le_ask", int((bars.spread < 0).sum()), "FAIL", "ask below bid")
        add(
            "spread_finite",
            int((~np.isfinite(bars.spread)).sum()),
            "FAIL",
            "missing bid/ask on an L2 dataset",
        )

    vol = bars.volume
    if bars.volume_type == "none":
        checks.append(
            Check("volume_semantics", "WARN", "no volume: volume filters unavailable")
        )
    else:
        add("volume_non_negative", int((vol < 0).sum()), "FAIL", "negative volume")
        zero_share = float(np.mean(vol == 0)) if np.isfinite(vol).any() else 0.0
        checks.append(
            Check(
                "zero_volume_share",
                "WARN" if zero_share > 0.05 else "PASS",
                f"{zero_share:.1%} of bars have volume exactly 0 (fabricated zeros look like this)",
                int((vol == 0).sum()),
            )
        )
        if bars.volume_type == "tick_volume":
            checks.append(
                Check(
                    "volume_semantics",
                    "WARN",
                    "tick counts, not exchange volume: volume-confirmed variants are flagged",
                )
            )

    cal = calendar_features(bars)
    # Friday 17:00 to Sunday 17:00 New York: the weekly closure for FX,
    # metals and CME index futures (DOC-07 §2/§3a, NY-anchored).
    weekend = (
        (cal.ny_weekday == 5)
        | ((cal.ny_weekday == 6) & (cal.ny_minute < 17 * 60))
        | ((cal.ny_weekday == 4) & (cal.ny_minute >= 17 * 60))
    )
    checks.append(
        Check(
            "weekend_bars",
            "WARN" if weekend.any() else "PASS",
            "bars inside the Friday 17:00 - Sunday 17:00 New York closure",
            int(weekend.sum()),
        )
    )

    if n > 1:
        gaps = diffs[diffs > step]
        big = gaps[gaps > 3 * 24 * 3600 * NS_PER_SECOND]
        checks.append(
            Check(
                "long_gaps",
                "WARN" if len(big) else "PASS",
                f"{len(big)} gaps longer than 3 days (weekends excluded by length); "
                f"{len(gaps)} gaps of any length",
                len(big),
            )
        )
        logret = np.diff(np.log(bars.close[finite]))
        if len(logret) > 100:
            mad = float(np.median(np.abs(logret - np.median(logret))))
            scale = 1.4826 * mad if mad > 0 else float(np.std(logret))
            jumps = int((np.abs(logret) > 25 * scale).sum()) if scale > 0 else 0
            checks.append(
                Check(
                    "extreme_returns",
                    "WARN" if jumps else "PASS",
                    "bar-to-bar moves > 25 robust sigmas (bad ticks, roll gaps, or real events)",
                    jumps,
                )
            )

    if manifest is not None:
        if manifest.contract_type == "futures" and not manifest.roll_method:
            checks.append(
                Check(
                    "futures_roll_method",
                    "WARN",
                    "futures data without a declared roll method: roll gaps can fake breakouts",
                )
            )
        if manifest.source_timezone not in ("UTC", "Etc/UTC"):
            checks.append(
                Check(
                    "source_timezone",
                    "WARN",
                    f"source declared {manifest.source_timezone}; conversion must be verified",
                )
            )
        if manifest.contract_type == "cfd":
            checks.append(
                Check(
                    "cfd_not_futures",
                    "WARN",
                    "CFD prices: results never transfer to the exchange future without retesting",
                )
            )
        if manifest.licence.strip() == "":
            checks.append(Check("licence", "WARN", "no licence recorded"))

    status: Severity = (
        "FAIL"
        if any(c.severity == "FAIL" for c in checks)
        else ("WARN" if any(c.severity == "WARN" for c in checks) else "PASS")
    )
    return QualityReport(dataset_id, status, checks)
