"""Stage 0 single run (NOT RUN): refuses unless the frozen files match, the purchase log exists, and no output exists.
Reads only the 09:58-10:03 ET quote files (stage0.load_quotes refuses later records), the frozen MMF/EWMA T2 forecasts
and their already-reported empirical OOS error ratios (leave-own-calendar-week-out). Writes stage0_results.json once.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fetch_stage0 as FS  # noqa: E402
import stage0 as S  # noqa: E402

FC = S.ROOT / "research/forecasting/out_2010_2016/forecasts_T2.csv"
OUT = HERE / "stage0_results.json"


def main():
    FS.frozen_ok()
    if OUT.exists():
        sys.exit("REFUSED: stage0_results.json exists (write-once)")
    if not (HERE / "fetch_log_stage0.json").exists():
        sys.exit("REFUSED: no purchase log")
    import databento as db
    q = json.loads(FS.REQ.read_text())
    F = pd.read_csv(FC, index_col=0, parse_dates=True)
    week = F.index.to_period("W")
    chains = {}
    for r in q["requests"]:
        p = FS.DEST / f"QQQ_cbbo1m_{r['date']}_{r['expiry']}.dbn.zst"
        if not p.exists():
            continue
        df = db.DBNStore.from_file(str(p)).to_df(map_symbols=True).reset_index()
        ch = S.load_quotes(df, r["date"])
        d = pd.Timestamp(r["date"])
        if ch is not None and d not in chains:                     # one expiry per date: the first listed (same day)
            chains[d] = ch
    ratios = {}
    for name in ("M4", "M2"):
        rat = (F.y / F[name])
        ratios[name] = {d: rat[week != pd.Timestamp(d).to_period("W")].values for d in chains}
    res = S.evaluate(chains, dict(M4=F.M4, M2=F.M2), ratios, eligible_n=q["eligible_dates"])
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["decision"], indent=1))


if __name__ == "__main__":
    main()
