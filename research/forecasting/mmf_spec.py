"""MMF frozen timing specification as code (MMF Amendment 1). Times are America/New_York wall clock on a CME trading
day d (18:00 ET on d-1 -> 17:00 ET on d). Every feature has the time it becomes known; every target has its interval.
Tests (research/joint/tests/test_joint.py) assert: feature known <= origin < target start; target intervals of
different days never overlap; walk-forward training only sees targets that ended before the refit."""
from __future__ import annotations

import pandas as pd

ET = "America/New_York"
ORIGINS = {"A": dict(day_offset=-1, time="16:00:00"),        # after the 15:59 bar of d-1 closes
           "B": dict(day_offset=0, time="10:00:00")}         # after the 09:59 bar of d closes
TARGETS = {  # id: (origin, interval start (day_offset, time), interval end (day_offset, time), closed-open?)
    "T1": ("A", (-1, "16:00:00"), (0, "16:00:00")),           # |log C(d,15:59) / C(d-1,15:59)|, scored as r^2
    "T2": ("B", (0, "10:00:00"), (0, "16:00:00")),            # sum of squared 5-min log returns 10:00 -> 16:00
    "T3": ("B", (0, "10:00:00"), (0, "16:00:00")),            # log(max H / min L), bars 10:00 .. 15:59
    "T4": ("B", (0, "10:00:00"), (0, "15:55:00")),            # |log P(15:55 open) / P(10:00)| >= 2 rv20 sqrt(356)
}
# feature: (known at (day_offset, time)). EX1 definitions (research/two_model/regime/features.py), DEV-identical.
FEATURES = {
    "rv20": (-1, "16:00:00"),        # prior 20 sessions' RTH 1-min volatility
    "vol_exp": (-1, "16:00:00"),     # prior-session RV / rv20
    "gap": (0, "09:31:00"),          # open (09:30 bar) - prior 15:59 close; EX1 decision 09:31
    "or_width": (0, "10:00:00"),     # 09:30-09:59 range / prior-20 median range
    "relvol30": (0, "10:00:00"),     # 09:30-09:59 volume / median of the same window, prior 20 sessions
    # M3 / M2 inputs. Amendment 1 fix: v1.0 specified the T1 H23 input on the full Globex session (ends 17:00 on d-1),
    # i.e. AFTER origin A (16:00 on d-1). The T1 H23 series is now RV over 18:00 (d-2) -> 16:00 (d-1), 44 thirty-minute
    # returns; T2/T3 H23 and EWMA series are the targets' own past values, all complete by 16:00 on d-1.
    "h23_rv_forecast": (-1, "16:00:00"),
    "ewma": (-1, "16:00:00"),
}
MODEL_FEATURES = {"T1": ["rv20", "vol_exp", "h23_rv_forecast", "ewma"],
                  "T2": ["rv20", "vol_exp", "gap", "or_width", "relvol30", "h23_rv_forecast", "ewma"],
                  "T3": ["rv20", "vol_exp", "gap", "or_width", "relvol30", "h23_rv_forecast", "ewma"],
                  "T4": ["rv20", "vol_exp", "gap", "or_width", "relvol30", "h23_rv_forecast", "ewma"]}


def stamp(day, prev, spec) -> pd.Timestamp:
    """Wall-clock ET timestamp for (day_offset, 'HH:MM:SS'); day_offset -1 means the previous TRADING day `prev`."""
    off, t = spec
    base = prev if off == -1 else day
    return pd.Timestamp(f"{pd.Timestamp(base).date()} {t}").tz_localize(ET)


def origin_time(target: str, day, prev) -> pd.Timestamp:
    o = ORIGINS[TARGETS[target][0]]
    return stamp(day, prev, (o["day_offset"], o["time"]))


def interval(target: str, day, prev) -> tuple[pd.Timestamp, pd.Timestamp]:
    _, a, b = TARGETS[target]
    return stamp(day, prev, a), stamp(day, prev, b)


def feature_time(feature: str, day, prev) -> pd.Timestamp:
    return stamp(day, prev, FEATURES[feature])


def training_mask(refit_time: pd.Timestamp, target_end_times: pd.Series) -> pd.Series:
    """Rows usable at a refit: their target interval ended strictly before the refit time."""
    return target_end_times < refit_time
