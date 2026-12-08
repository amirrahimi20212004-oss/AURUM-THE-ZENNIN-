import pandas as pd

from absorption import features

S = 1_000_000_000


def rec(t, action, side, price, size, bpx, bsz, apx, asz):
    return dict(ts_event=t * S, action=action, side=side, price=price, size=size,
                bid_px_00=bpx, bid_sz_00=bsz, ask_px_00=apx, ask_sz_00=asz)


def test_absorption_long_detected():
    # 60 contracts sold into a 10-lot displayed bid at the level (AR 6), shallow, buyers win last minute
    rows = [rec(i, "T", "A", 100.0, 10, 100.0, 10, 100.25, 8) for i in range(6)]
    rows += [rec(10 + i, "A", "N", 0, 0, 100.0, 10 + i, 100.25, 8) for i in range(3)]   # bid refills
    rows += [rec(100, "T", "B", 100.25, 20, 100.0, 12, 100.25, 8)]
    f = features(pd.DataFrame(rows), level=100.0, direction=1, start_ns=0, decision_ns=120 * S)
    assert f["AR"] == 6.0 and f["PEN"] == 0.0 and f["LASTMIN"] == 20 and f["absorbed"]
    assert f["replenish_events"] == 2


def test_not_absorbed_when_price_breaks_through():
    rows = [rec(i, "T", "A", 100.0 - 0.75 * i, 10, 100.0 - 0.75 * i, 10, 100.25, 8) for i in range(6)]
    f = features(pd.DataFrame(rows), level=100.0, direction=1, start_ns=0, decision_ns=120 * S)
    assert f["PEN"] > 2.0 and not f["absorbed"]


def test_executed_below_displayed_is_not_absorption():
    rows = [rec(0, "T", "A", 100.0, 5, 100.0, 50, 100.25, 8)]
    f = features(pd.DataFrame(rows), level=100.0, direction=1, start_ns=0, decision_ns=120 * S)
    assert f["AR"] == 0.1 and not f["absorbed"]


def test_causal_cutoff_ignores_post_decision_records():
    rows = [rec(i, "T", "A", 100.0, 10, 100.0, 10, 100.25, 8) for i in range(6)]
    rows += [rec(200, "T", "A", 90.0, 999, 90.0, 1, 90.25, 1)]                      # after decision
    f = features(pd.DataFrame(rows), level=100.0, direction=1, start_ns=0, decision_ns=120 * S)
    assert f["PEN"] == 0.0 and f["n_trades"] == 6


def test_short_mirror_and_side_none():
    rows = [rec(i, "T", "B", 200.0, 10, 199.75, 9, 200.0, 10) for i in range(5)]
    rows += [rec(6, "T", "N", 200.0, 3, 199.75, 9, 200.0, 10)]
    rows += [rec(100, "T", "A", 199.75, 5, 199.75, 9, 200.0, 10)]
    f = features(pd.DataFrame(rows), level=200.0, direction=-1, start_ns=0, decision_ns=120 * S)
    assert f["AR"] == 5.0 and f["absorbed"] and abs(f["side_none_share"] - 1 / 7) < 1e-9


def test_uint32_sizes_do_not_wrap():
    import numpy as np
    rows = [rec(i, "T", "A", 100.0, 10, 100.0, 10, 100.25, 8) for i in range(6)]
    rows += [rec(70, "T", "A", 100.0, 50, 100.0, 10, 100.25, 8), rec(71, "T", "B", 100.25, 5, 100.0, 10, 100.25, 8)]
    df = pd.DataFrame(rows)
    for c in ("size", "bid_sz_00", "ask_sz_00"):
        df[c] = df[c].astype(np.uint32)
    f = features(df, level=100.0, direction=1, start_ns=0, decision_ns=120 * S)
    assert f["LASTMIN"] == -45 and not f["absorbed"]


def test_causal_cut_uses_receive_time():
    rows = [rec(i, "T", "A", 100.0, 10, 100.0, 10, 100.25, 8) for i in range(6)]
    late = rec(100, "T", "A", 90.0, 999, 90.0, 1, 90.25, 1)        # event before decision ...
    late["ts_recv"] = 130 * S                                        # ... but received after it
    df = pd.DataFrame(rows)
    df["ts_recv"] = df["ts_event"] + 1000
    df = pd.concat([df, pd.DataFrame([late])], ignore_index=True)
    f = features(df, level=100.0, direction=1, start_ns=0, decision_ns=120 * S)
    assert f["PEN"] == 0.0 and f["n_trades"] == 6
