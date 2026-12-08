"""Protected-data access guard. Every engine read of market data or stored outcomes goes through this module.

Rules (standing programme rule; owner instruction 2026-11-12):
* Nothing dated on or after PROTECTED_FROM (VAL 2022-2023, holdout 2024-2026) is returned to research code.
* Files that physically contain protected periods are either refused outright (DENY) or opened only through a loader
  that slices them to DEV and discards the rest before returning (SLICE_ONLY).
* There is no override argument. Opening protected data requires a separate, owner-approved code change.
"""
from __future__ import annotations

import pickle
from pathlib import Path

import numpy as np
import pandas as pd

PROTECTED_FROM = pd.Timestamp("2022-01-01")
DEV_START, DEV_END = pd.Timestamp("2017-04-02"), pd.Timestamp("2021-12-31")
DATA = Path("/home/user/aurum_data")
ROOT = Path(__file__).resolve().parents[3]
import sys as _sys  # noqa: E402
if str(ROOT / "research/two_model/src") not in _sys.path:   # pickled grids are engine.Market objects
    _sys.path.insert(0, str(ROOT / "research/two_model/src"))

DENY = {
    (DATA / "raw/NQ_1m_2022_2026.parquet").resolve(),
    (ROOT / "research/two_model/e1/e1_val_exact_windows.csv").resolve(),
}
SLICE_ONLY = {
    (DATA / "market.pkl").resolve(): "LSE grid 2017-2026: loaded only through lse_market_dev()",
    (ROOT / "research/two_model/results/trades_dev_val.pkl").resolve(): "A/B trades: DEV tables only via ab_trades_dev()",
}


class ProtectedDataError(PermissionError):
    pass


def _deny_mbp(p: Path) -> bool:
    """Order-book pieces are named NQ_mbp-1_<id>_<YYYYMMDD>T<HHMM>.dbn.zst; refuse 2022 and later."""
    parts = p.name.split("_")
    if "mbp-1" in p.name and len(parts) >= 4 and parts[3][:8].isdigit():
        return pd.Timestamp(parts[3][:8]) >= PROTECTED_FROM
    return False


def check_path(path) -> Path:
    p = Path(path).resolve()
    if p in DENY or _deny_mbp(p):
        raise ProtectedDataError(f"protected file refused: {p}")
    if p in SLICE_ONLY:
        raise ProtectedDataError(f"{p.name} holds protected periods; use the slicing loader ({SLICE_ONLY[p]})")
    return p


def assert_dev_dates(dates, what="rows") -> None:
    d = pd.DatetimeIndex(pd.to_datetime(pd.Series(dates).astype(str).str[:10]))
    if len(d) and (d.max() >= PROTECTED_FROM):
        raise ProtectedDataError(f"{what}: {int((d >= PROTECTED_FROM).sum())} rows on/after {PROTECTED_FROM.date()}")


def read_csv(path, date_col=None, **kw) -> pd.DataFrame:
    df = pd.read_csv(check_path(path), **kw)
    if date_col is not None:
        assert_dev_dates(df[date_col], str(path))
    return df


def load_pickle(path):
    return pickle.load(open(check_path(path), "rb"))


def cme_market_dev():
    """CME ohlcv-1m DEV grid (engine.Market). DEV-only by construction; verified here."""
    m = load_pickle(DATA / "market_cme_dev.pkl")
    if set(np.unique(m.split)) != {"DEV"} or m.days.max() >= PROTECTED_FROM:
        raise ProtectedDataError("CME market grid contains non-DEV sessions")
    return m


_MARKET_ARRAYS = ("O", "H", "L", "C", "V", "SPK", "VWAP", "roll_excluded", "prev_ok", "rth_high", "rth_low",
                  "med20_range", "split", "tradeable", "on_high", "on_low")


def lse_market_dev():
    """LSE grid sliced to DEV sessions. Every per-session array is truncated and the protected tail discarded before
    the object is returned; derived per-swing arrays (sh_*, sl_*, F, vp, tp) are dropped."""
    m = pickle.load(open((DATA / "market.pkl").resolve(), "rb"))
    S0 = m.S
    keep = np.flatnonzero(m.days < PROTECTED_FROM)
    n = int(keep.max()) + 1
    assert (keep == np.arange(n)).all(), "LSE sessions are not chronological"
    m.days = m.days[:n]
    for a in _MARKET_ARRAYS:
        if hasattr(m, a):
            setattr(m, a, getattr(m, a)[:n])
    for a in ("F", "vp", "tp"):                     # per-session dicts: slice arrays with one row per session
        dct = getattr(m, a, None)
        if isinstance(dct, dict):
            setattr(m, a, {k: v[:n] for k, v in dct.items() if hasattr(v, "shape") and v.shape[:1] == (S0,)})
    for a in ("sh_t", "sh_p", "sl_t", "sl_p", "d"):  # swing lists span all sessions: dropped (Model A only)
        if hasattr(m, a):
            setattr(m, a, None)
    m.S = n
    if m.days.max() >= PROTECTED_FROM:
        raise ProtectedDataError("LSE slice failed")
    return m


def ab_trades_dev() -> dict:
    """DEV tables of the Model A/B trade file. VAL tables are dropped unread."""
    d = pickle.load(open((ROOT / "research/two_model/results/trades_dev_val.pkl").resolve(), "rb"))
    out = {k[1]: v for k, v in d.items() if k[0] == "DEV"}
    del d
    return out
