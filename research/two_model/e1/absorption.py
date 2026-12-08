"""E1 absorption features (E1_SPEC_v1_1.md) from Databento mbp-1 records (TBBO = action 'T' rows).

Expected columns: ts_event (int ns or datetime), action, side, price, size, bid_px_00, bid_sz_00, ask_px_00, ask_sz_00.
Databento side on trades: 'B' = buy aggressor, 'A' = sell aggressor, 'N' = none (e.g., implied trades).
Only records with ts_event < decision are used (causal)."""
from __future__ import annotations

import numpy as np
import pandas as pd

AR_MIN, PEN_MAX = 5.0, 2.00


def _ns(x):
    return pd.to_datetime(x, utc=True).astype("int64") if not np.issubdtype(np.asarray(x).dtype, np.integer) else np.asarray(x)


def features(df: pd.DataFrame, level: float, direction: int, start_ns: int, decision_ns: int,
             clock: str | None = None) -> dict:
    """v1.3.1 (audit correction, pre-outcome): the causal cut uses `ts_recv` (time the record was available) when
    present; `ts_event` only as a fallback for synthetic tests without a receive clock."""
    clock = clock or ("ts_recv" if "ts_recv" in df.columns else "ts_event")
    df = df.assign(ts_event=df[clock])
    ts = _ns(df["ts_event"])
    w = df[(ts >= start_ns) & (ts < decision_ns)]
    tw = _ns(w["ts_event"])
    t = w[w["action"] == "T"].copy()
    # Databento sizes are uint32: cast before any subtraction (unsigned wraparound bug found in the pilot)
    for col in ("size", "bid_sz_00", "ask_sz_00"):
        if col in t:
            t[col] = t[col].astype("int64")
    tt = _ns(t["ts_event"])
    side = t["side"].values
    n = len(t)
    out = dict(n_trades=int(n), side_none_share=float((side == "N").mean()) if n else np.nan)
    if n == 0:
        return {**out, "AR": 0.0, "PEN": 0.0, "LASTMIN": 0.0, "absorbed": False, "replenish_events": 0}
    buy = side == "B"
    sell = side == "A"
    last = tt >= decision_ns - 60_000_000_000
    if direction > 0:
        hit = sell & (t["price"].values <= level)
        disp = t["bid_sz_00"].values[hit]
        pen = max(0.0, level - float(t["price"].min()))
        lastmin = float(t["size"].values[last & buy].sum() - t["size"].values[last & sell].sum())
    else:
        hit = buy & (t["price"].values >= level)
        disp = t["ask_sz_00"].values[hit]
        pen = max(0.0, float(t["price"].max()) - level)
        lastmin = float(t["size"].values[last & sell].sum() - t["size"].values[last & buy].sum())
    vol = float(t["size"].values[hit].sum())
    med = float(np.median(disp)) if len(disp) else np.nan
    ar = vol / med if med and med > 0 else 0.0
    # report-only: top-of-book replenishment = displayed size increases at an unchanged best price
    # on the defended side, in book-update (non-trade) records
    b = w[w["action"] != "T"].copy()
    for col in ("bid_sz_00", "ask_sz_00"):
        b[col] = b[col].astype("int64")
    px, sz = (("bid_px_00", "bid_sz_00") if direction > 0 else ("ask_px_00", "ask_sz_00"))
    same = (b[px].values[1:] == b[px].values[:-1]) & (np.abs(b[px].values[1:] - level) <= 0.5)
    rep = int(((b[sz].values[1:] > b[sz].values[:-1]) & same).sum()) if len(b) > 1 else 0
    return {**out, "AR": float(ar), "PEN": float(pen), "LASTMIN": lastmin, "exec_vol_at_level": vol,
            "median_displayed": med, "absorbed": bool(ar >= AR_MIN and pen <= PEN_MAX and lastmin >= 0),
            "replenish_events": rep}
