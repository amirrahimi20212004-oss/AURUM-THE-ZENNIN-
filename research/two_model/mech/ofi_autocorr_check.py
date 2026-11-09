"""Predictor-only statistic (no price outcome): autocorrelation of 10-s event-level OFI and of signed trade volume
in held DEV mbp-1 windows. Used only to calibrate the synthetic null/power simulation."""
import json, re
from pathlib import Path
import numpy as np
import measurement_check as M
MBP = Path("/home/user/aurum_data/databento/mbp-1")
files = sorted(p for p in MBP.glob("*.dbn.zst") if int(re.search(r"_(\d{4})\d{4}T", p.name).group(1)) <= 2021)
ac = {"ofi": {1: [], 3: [], 6: []}, "tsv": {1: [], 3: [], 6: []}}
for f in files:
    r = M.one(f)
    if not r or 10 not in r:
        continue
    evt, _, tsv = r[10]
    for name, x in (("ofi", evt), ("tsv", tsv)):
        x = (x - x.mean())
        for lag in (1, 3, 6):
            if len(x) > lag + 5:
                ac[name][lag].append((x[lag:] * x[:-lag]).sum() / (x * x).sum())
out = {n: {str(l): round(float(np.median(v)), 3) for l, v in d.items()} for n, d in ac.items()}
out["files"] = len(files)
json.dump(out, open("ofi_autocorr_check.json", "w"), indent=1); print(out)
