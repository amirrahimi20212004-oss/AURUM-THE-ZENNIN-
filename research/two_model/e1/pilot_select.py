"""Pilot selection (seeded, outcome-blind). P-A: E1 request windows inside the 20 sessions whose free LSE tick data is
already held (enables tick-rule-vs-aggressor F0 and LSE/Databento price alignment). P-B: 40 random DEV request
windows from other sessions (absorption-prevalence estimate for the 5-95% rule). DEV/VAL only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from run import load  # noqa: E402

OUT = Path(__file__).resolve().parent
m, _ = load()
mg = pd.read_csv(OUT / "e1_request_windows.csv")
held = {p.stem[8:] for p in Path("/home/user/aurum_data/tick").glob("NQ_tick_*.parquet")}
mg["date"] = [str(m.days[s].date()) for s in mg.s]
pa = mg[mg.date.isin(held)]
rest = mg[~mg.date.isin(held) & (mg.split == "DEV")]
pb = rest.sample(n=40, random_state=20261108)
pilot = pd.concat([pa.assign(part="P-A"), pb.assign(part="P-B")])
pilot.to_csv(OUT / "e1_pilot_windows.csv", index=False)
print(json.dumps(dict(PA_windows=len(pa), PA_sessions=int(pa.s.nunique()), PB_windows=len(pb),
                      pilot_minutes=float(pilot.minutes.sum())), indent=1))
