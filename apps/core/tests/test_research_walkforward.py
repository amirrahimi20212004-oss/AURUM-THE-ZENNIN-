"""`research.walkforward` — deterministic window generation, boundary
tests (task scope item 8; docs/15 §5.1). Pure, no database required.
"""

from datetime import UTC, datetime, timedelta

import pytest

from aurum_core.research.walkforward import (
    WALK_FORWARD_SCHEME_VERSION,
    generate_walk_forward_windows,
)

_START = datetime(2026, 1, 1, tzinfo=UTC)


def test_generates_non_overlapping_rolling_windows() -> None:
    end = _START + timedelta(days=40)
    windows = generate_walk_forward_windows(
        start=_START,
        end=end,
        train_span=timedelta(days=20),
        test_span=timedelta(days=10),
    )
    assert len(windows) == 2
    assert windows[0].train_start == _START
    assert windows[0].train_end == _START + timedelta(days=20)
    assert windows[0].test_start == windows[0].train_end
    assert windows[0].test_end == _START + timedelta(days=30)
    # step defaults to test_span: window 1 starts test_span later
    assert windows[1].train_start == _START + timedelta(days=10)


def test_train_end_always_equals_test_start_structurally() -> None:
    windows = generate_walk_forward_windows(
        start=_START,
        end=_START + timedelta(days=100),
        train_span=timedelta(days=30),
        test_span=timedelta(days=15),
    )
    assert len(windows) > 0
    for window in windows:
        assert window.train_end == window.test_start


def test_no_trailing_partial_window() -> None:
    """A window whose test_end would exceed `end` must not be generated
    — not even truncated."""
    end = _START + timedelta(
        days=25
    )  # only room for one full 10+10 window, not a second
    windows = generate_walk_forward_windows(
        start=_START,
        end=end,
        train_span=timedelta(days=10),
        test_span=timedelta(days=10),
    )
    assert len(windows) == 1
    assert windows[0].test_end <= end


def test_window_indices_are_sequential() -> None:
    windows = generate_walk_forward_windows(
        start=_START,
        end=_START + timedelta(days=60),
        train_span=timedelta(days=10),
        test_span=timedelta(days=10),
    )
    assert [w.window_index for w in windows] == list(range(len(windows)))


def test_scheme_version_is_recorded_on_every_window() -> None:
    windows = generate_walk_forward_windows(
        start=_START,
        end=_START + timedelta(days=20),
        train_span=timedelta(days=10),
        test_span=timedelta(days=10),
    )
    assert all(w.scheme_version == WALK_FORWARD_SCHEME_VERSION for w in windows)


def test_custom_step_smaller_than_test_span_allows_overlap_between_test_windows() -> (
    None
):
    windows = generate_walk_forward_windows(
        start=_START,
        end=_START + timedelta(days=40),
        train_span=timedelta(days=10),
        test_span=timedelta(days=10),
        step=timedelta(days=5),
    )
    assert len(windows) >= 2
    assert windows[1].train_start == windows[0].train_start + timedelta(days=5)


def test_rejects_nonpositive_spans() -> None:
    with pytest.raises(ValueError, match="positive"):
        generate_walk_forward_windows(
            start=_START,
            end=_START + timedelta(days=10),
            train_span=timedelta(days=0),
            test_span=timedelta(days=5),
        )


def test_empty_when_range_too_short_for_one_window() -> None:
    windows = generate_walk_forward_windows(
        start=_START,
        end=_START + timedelta(days=5),
        train_span=timedelta(days=10),
        test_span=timedelta(days=10),
    )
    assert windows == ()
