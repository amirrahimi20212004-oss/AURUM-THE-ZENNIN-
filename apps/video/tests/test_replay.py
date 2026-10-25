"""The replay never shows the future and never invents a path."""

from __future__ import annotations

from dataclasses import replace

from aurum_video.render.canvas import Canvas
from aurum_video.render.replay import (
    ReplayClock,
    draw_replay,
    trade_state,
    validate,
    visible,
)
from support import BAR, T0, fixture_series


def test_no_candle_is_visible_before_it_closes() -> None:
    series, _ = fixture_series()
    for minutes in range(40):
        now = T0 + minutes * BAR / 5
        shown = visible(series, now)
        assert all(c.closes_at <= now for c in shown)
        # and every closed candle is shown
        assert len(shown) == sum(1 for c in series.candles if c.closes_at <= now)


def test_a_forming_bar_is_never_drawn() -> None:
    series, _ = fixture_series()
    mid_first_bar = T0 + BAR / 2
    assert visible(series, mid_first_bar) == ()


def test_exit_appears_only_after_its_bar_has_closed() -> None:
    _series, trades = fixture_series()
    tr = trades[0]
    inside_exit_bar = tr.exit_bar_ts + BAR / 2
    assert trade_state(tr, BAR, inside_exit_bar).exited is False
    assert trade_state(tr, BAR, tr.exit_bar_ts + BAR).exited is True
    assert trade_state(tr, BAR, tr.entry_ts - BAR).entered is False


def test_a_consistent_ledger_validates() -> None:
    series, trades = fixture_series()
    assert validate(series, trades) == []


def test_ledger_disagreements_are_caught() -> None:
    series, trades = fixture_series()
    tr = trades[0]
    assert any(
        "not at a candle open" in p
        for p in validate(series, (replace(tr, entry_ts=T0 + BAR / 3),))
    )
    assert any(
        "entry price outside" in p
        for p in validate(series, (replace(tr, entry_price=150.0),))
    )
    # claims a target exit in a bar that never reached the target
    assert any(
        "never reached the target" in p
        for p in validate(series, (replace(tr, exit_bar_ts=series.candles[3].ts),))
    )
    # a stop placed where an earlier bar would have triggered it
    early = replace(tr, stop=100.5, r_multiple=(tr.target - tr.entry_price) / (tr.entry_price - 100.5))  # type: ignore[operator]
    assert any("before the recorded exit" in p for p in validate(series, (early,)))
    assert any(
        "disagrees with prices" in p
        for p in validate(series, (replace(tr, r_multiple=3.0),))
    )


def test_ambiguous_bar_must_be_flagged_not_resolved_silently() -> None:
    series, trades = fixture_series()
    tr = trades[0]
    # a bar that touches both the stop and the target
    candles = list(series.candles)
    candles[4] = replace(candles[4], low=99.0)
    wide = replace(series, candles=tuple(candles))
    assert tr.stop is not None
    stop_exit = replace(tr, exit_reason="stop", exit_price=tr.stop, r_multiple=-1.0)
    assert any("ambiguity flag" in p for p in validate(wide, (stop_exit,)))
    assert validate(wide, (replace(stop_exit, ambiguous=True),)) == []


def test_fixture_data_is_watermarked_on_screen() -> None:
    series, trades = fixture_series()
    clock = ReplayClock(series.candles[0].ts, series.candles[-1].closes_at, 6.0)
    cv = Canvas(ss=1)
    draw_replay(cv, series, trades, clock, 6.0)
    texts = [b.text for b in cv.text_boxes]
    assert "SYNTHETIC TEST FIXTURE" in texts
    assert any("TARGET" in t for t in texts)
