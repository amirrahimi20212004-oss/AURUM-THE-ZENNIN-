"""Structural usability breakdown of the Stage 0 dates (10:01 quote state only; same outcome guard). No P&L."""
import json, sys, collections
from pathlib import Path
import numpy as np, pandas as pd, databento as db
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage0 as S, fetch_stage0 as FS
q = json.loads(FS.REQ.read_text()); out = collections.Counter(); by_year = collections.defaultdict(collections.Counter); widths = []
for r in q["requests"]:
    p = FS.DEST / f"QQQ_cbbo1m_{r['date']}_{r['expiry']}.dbn.zst"
    y = r["date"][:4]
    if not p.exists():
        k = "download_failed"
    else:
        df = db.DBNStore.from_file(str(p)).to_df(map_symbols=True).reset_index()
        ch = S.load_quotes(df, r["date"])
        if ch is None:
            k = "fewer_than_5_two_sided_strikes"
        else:
            F = S.forward(ch); i0 = int(np.argmin(np.abs(ch.strikes - F)))
            widths.append(float(np.median(np.diff(ch.strikes))))
            st = S.structures(ch, F)
            if st is None:
                v = S.implied_total_var_straddle(F, ch.strikes[i0], (ch.cb[i0] + ch.ca[i0] + ch.pb[i0] + ch.pa[i0]) / 2)
                k = "straddle_not_invertible" if not np.isfinite(v) else "wing_strike_missing_or_off_target"
            else:
                k = "usable"
    out[k] += 1; by_year[y][k] += 1
res = dict(total=dict(out), by_year={y: dict(c) for y, c in sorted(by_year.items())}, median_strike_step=float(np.median(widths)))
(Path(__file__).resolve().parent / "usability_diagnostic.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
