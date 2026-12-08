"""M-R2 on the joint purchase (MR2_AMENDMENT_2.md): NQ.FUT 1-minute bars -> hourly bars per contract
(research/joint/jdata.aggregate_hourly) -> the FROZEN v1.1 pipeline in run_mr2.py, unchanged.

Only two things differ from `python run_mr2.py`: the bars come from the aggregated minute file, and outputs go to
out_2010_2016/ (write-once: refuses if results already exist). Never imports MMF code or reads MMF outputs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "joint"))
import jdata as J  # noqa: E402
import run_mr2 as R  # noqa: E402  (frozen v1.1 runner)

DATA_1M = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst")
OUT = HERE / "out_2010_2016"


def minutes_from_dbn(path=DATA_1M) -> pd.DataFrame:
    import databento as db
    df = db.DBNStore.from_file(str(path)).to_df(map_symbols=True).reset_index()
    df = df.rename(columns={"ts_event": "ts"})[["ts", "symbol", "open", "high", "low", "close", "volume"]]
    assert df.ts.max() < R.END, "nothing from 2017 onward may be loaded"
    return df


def load_bars_from_minutes() -> pd.DataFrame:
    if not DATA_1M.exists():
        raise SystemExit(f"{DATA_1M} is not present: the joint purchase has not been made")
    return J.aggregate_hourly(minutes_from_dbn())


def main():
    if OUT.exists() and any(OUT.iterdir()):
        raise SystemExit(f"REFUSED: {OUT} already holds results (write-once)")
    R.OUT = OUT
    R.load_bars = load_bars_from_minutes
    R.main()


if __name__ == "__main__":
    main()
