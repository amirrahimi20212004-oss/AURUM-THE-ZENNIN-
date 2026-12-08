"""Synthetic unit tests for turtle_bt.py (no market data)."""
import numpy as np
import pandas as pd
import turtle_bt as T

DAYS = pd.bdate_range("2017-01-02", periods=200)


def frame(close, spread=1.0, opens=None, roll=None):
    close = np.asarray(close, float)
    o = np.r_[close[0], close[:-1]] if opens is None else np.asarray(opens, float)
    g = pd.DataFrame(dict(open=o, high=np.maximum(o, close) + spread, low=np.minimum(o, close) - spread,
                          close=close), index=DAYS[:len(close)])
    g.index.name = "date"
    g["roll"] = False if roll is None else roll
    return g


def book(data, system=2, cost=0.0):
    return T.Book(list(data), data, system, cost, pd.Timestamp("1900-01-01"), pd.Timestamp("2100-01-01"))


def test_adjust_removes_roll_gap():
    c = np.r_[np.full(50, 100.0), np.full(50, 110.0)]
    g = frame(c, opens=np.r_[c[0], c[:-1]])
    g.loc[g.index[50], "open"] = 110.0          # gap of +10 on day 50
    a = T.adjust(g[["open", "high", "low", "close"]], 0.25)
    assert a.roll.sum() == 1 and a.roll.iloc[50]
    assert abs(a.close.iloc[49] - a.open.iloc[50]) < 1e-9
    assert abs(a.close.iloc[-1] - 110.0) < 1e-9   # latest prices unchanged


def test_flat_no_trades():
    curve, trades = book({"SP500.F": frame(np.full(150, 100.0))}).run()
    assert trades == [] and abs(curve.iloc[-1] - 1.0) < 1e-12


def test_trend_pyramids_to_four_and_profits():
    c = np.r_[np.full(80, 100.0), 100 + np.arange(1, 71) * 1.0]
    curve, trades = book({"SP500.F": frame(c)}).run()
    assert len(trades) == 1 and trades[0].get("open") and trades[0]["pnl"] > 0
    assert curve.iloc[-1] > 1.0


def test_stop_loss_about_two_n_per_unit():
    # quiet range, a breakout day, then a collapse -> stopped out on one unit
    c = np.r_[np.full(80, 100.0), [101.5], np.full(5, 101.5), np.full(20, 90.0)]
    g = frame(c, spread=1.0)
    curve, trades = book({"SP500.F": g}).run()
    closed = [t for t in trades if not t.get("open")]
    assert closed and closed[0]["pnl"] < 0
    # loss limited to roughly 1% risk per unit (+ gap slippage); here 1-2 units
    assert -0.05 < closed[0]["pnl"] < -0.005


def test_group_limit_six_units():
    c = np.r_[np.full(80, 100.0), 100 + np.arange(1, 71) * 1.0]
    data = {m: frame(c) for m in T.CLOSE["EQ"]}
    b = book(data)
    curve, trades = b.run()
    # 4 markets x up to 4 units would be 16; the EQ close-group limit is 6
    assert curve.iloc[-1] > 1.0
    # adds interleave day by day; total EQ units capped at 6, RUSSELL2000 gets none
    assert sum(t["units"] for t in trades) == 6, trades
    assert "RUSSELL2000.F" not in {t["m"] for t in trades}


def test_s1_skip_rule_takes_failsafe_only():
    # breakout 1 rises to 112 and its hypothetical trade exits on the 10-day low (winner);
    # breakout 2 makes a new 20-day high (111) below the 55-day high (112.3) -> skipped.
    c = np.r_[np.full(80, 100.0), np.linspace(101, 112, 10), np.linspace(111.6, 106, 15),
              np.full(12, 106.0), np.linspace(106.5, 111, 6)]
    curve, trades = book({"SP500.F": frame(c, spread=0.3)}, system=1).run()
    opened = sorted({t["opened"] for t in trades})
    assert len(opened) == 1, opened
    # the same path under System 2 never reaches a 55-day breakout twice
    curve2, trades2 = book({"SP500.F": frame(c, spread=0.3)}, system=2).run()
    assert len({t["opened"] for t in trades2}) == 1


def test_s1_failsafe_taken_above_55_day_high():
    c = np.r_[np.full(80, 100.0), np.linspace(101, 112, 10), np.linspace(111.6, 106, 15),
              np.full(12, 106.0), np.linspace(106.5, 115, 8)]
    curve, trades = book({"SP500.F": frame(c, spread=0.3)}, system=1).run()
    assert len({t["opened"] for t in trades}) == 2


def test_same_day_path_rule():
    # open near high -> O,H,L,C: a long filled today is stopped if the low reaches the stop
    assert T.after_entry_extreme(10, 10.5, 8, 9, 1) == 8
    assert T.after_entry_extreme(10, 12, 9.8, 11, 1) == 11
    assert T.after_entry_extreme(10, 12, 9.8, 11, -1) == 12
    assert T.after_entry_extreme(10, 10.2, 8, 9, -1) == 9


def test_exit_before_stop_when_both_hit():
    # long trend, then one crash day through both the 20-day-low exit and the 2N stop:
    # the fill must be the exit level (reached first), not the lower stop
    c = np.r_[np.full(80, 100.0), np.linspace(101, 130, 30), np.full(5, 130.0)]
    o = np.r_[c[0], c[:-1]]
    g = frame(c, spread=0.3, opens=o)
    i = len(c)
    g.loc[g.index[i - 1], ["open", "high", "low", "close"]] = [130.0, 130.2, 100.0, 101.0]
    b = book({"SP500.F": g})
    curve, trades = b.run()
    ind = T.indicators(g, T.SYSTEMS[2]).iloc[-1]
    closed = [t for t in trades if not t.get("open")]
    assert len(closed) == 1 and closed[0]["closed"] == str(g.index[-1].date())
    # total position size from the last +1.0 trend day (all 4 units held, no adds)
    step = 29 / 29.0
    size = (curve.iloc[-7] - curve.iloc[-8]) / step
    drop = curve.iloc[-2] - curve.iloc[-1]
    assert abs(drop - size * (130 - ind["lo20"])) < 1e-9, (drop, size, ind["lo20"])


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
