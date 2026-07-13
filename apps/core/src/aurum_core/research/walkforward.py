"""Deterministic walk-forward window generation (task scope item 8;
docs/15 §5.1: "Walk-forward windows | Temporal stability | Generated
procedurally"; docs/27 §3). Pure arithmetic over timestamps — no candle
data is read here, so no leakage is even possible (there is nothing to
leak from); `train_end == test_start` by construction, giving
structural train/test separation rather than a runtime check that
could drift. No randomness anywhere (docs/02 P-01).
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from aurum_core.common.time import require_utc

WALK_FORWARD_SCHEME_VERSION = "v1-rolling"
"""Versioned window *definition* (task scope item 8) — a future
alternative scheme (e.g. anchored/expanding-window instead of rolling)
is a new version string, never a silent change to this one's meaning."""

WALK_FORWARD_EXPANDING_SCHEME_VERSION = "v1-expanding"
"""docs/27 §3: the train period's start is pinned to the overall
`start` and only `train_end` advances each window — as opposed to
`WALK_FORWARD_SCHEME_VERSION`'s rolling scheme, where the whole train
span slides forward. A distinct version string, never a silent
reinterpretation of `"v1-rolling"`."""

WindowScheme = Literal["rolling", "expanding"]


@dataclass(frozen=True, slots=True, kw_only=True)
class WalkForwardWindow:
    scheme_version: str
    window_index: int
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime

    def __post_init__(self) -> None:
        require_utc(self.train_start, field_name="train_start")
        require_utc(self.train_end, field_name="train_end")
        require_utc(self.test_start, field_name="test_start")
        require_utc(self.test_end, field_name="test_end")
        if not self.train_start < self.train_end:
            raise ValueError("train_start must precede train_end")
        if self.test_start != self.train_end:
            raise ValueError(
                "test_start must equal train_end exactly — this is the structural "
                "train/test separation guarantee, not merely a convention"
            )
        if not self.test_start < self.test_end:
            raise ValueError("test_start must precede test_end")
        if self.window_index < 0:
            raise ValueError("window_index must be >= 0")


def generate_walk_forward_windows(
    *,
    start: datetime,
    end: datetime,
    train_span: timedelta,
    test_span: timedelta,
    step: timedelta | None = None,
    scheme: WindowScheme = "rolling",
) -> tuple[WalkForwardWindow, ...]:
    """Walk-forward windows covering `[start, end]`, either `"rolling"`
    (default, unchanged since Milestone 4: the whole train span slides
    forward each step) or `"expanding"` (docs/27 §3: `train_start`
    stays pinned at `start`; only `train_end` advances). `step` defaults
    to `test_span` (each window's test period picks up exactly where
    the previous one's left off, no gap, no overlap). A window whose
    `test_end` would exceed `end` is not generated — partial trailing
    windows are refused rather than silently truncated (a truncated
    test period would be a different, unversioned scheme).
    """
    if train_span <= timedelta(0) or test_span <= timedelta(0):
        raise ValueError("train_span and test_span must both be positive")
    effective_step = step if step is not None else test_span
    if effective_step <= timedelta(0):
        raise ValueError("step must be positive")
    require_utc(start, field_name="start")
    require_utc(end, field_name="end")

    bounds_iterator = (
        _iter_bounds_rolling(
            start=start,
            end=end,
            train_span=train_span,
            test_span=test_span,
            step=effective_step,
        )
        if scheme == "rolling"
        else _iter_bounds_expanding(
            start=start,
            end=end,
            train_span=train_span,
            test_span=test_span,
            step=effective_step,
        )
    )
    scheme_version = (
        WALK_FORWARD_SCHEME_VERSION
        if scheme == "rolling"
        else WALK_FORWARD_EXPANDING_SCHEME_VERSION
    )

    windows: list[WalkForwardWindow] = []
    for index, (train_start, train_end, test_start, test_end) in enumerate(
        bounds_iterator
    ):
        windows.append(
            WalkForwardWindow(
                scheme_version=scheme_version,
                window_index=index,
                train_start=train_start,
                train_end=train_end,
                test_start=test_start,
                test_end=test_end,
            )
        )
    return tuple(windows)


def _iter_bounds_rolling(
    *,
    start: datetime,
    end: datetime,
    train_span: timedelta,
    test_span: timedelta,
    step: timedelta,
) -> Iterator[tuple[datetime, datetime, datetime, datetime]]:
    train_start = start
    while True:
        train_end = train_start + train_span
        test_start = train_end
        test_end = test_start + test_span
        if test_end > end:
            return
        yield train_start, train_end, test_start, test_end
        train_start = train_start + step


def _iter_bounds_expanding(
    *,
    start: datetime,
    end: datetime,
    train_span: timedelta,
    test_span: timedelta,
    step: timedelta,
) -> Iterator[tuple[datetime, datetime, datetime, datetime]]:
    train_end = start + train_span
    while True:
        test_start = train_end
        test_end = test_start + test_span
        if test_end > end:
            return
        yield start, train_end, test_start, test_end
        train_end = train_end + step
