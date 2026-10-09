"""P912 Phase 5 — how many P911 H1 trades touched forward-filled bars?

P911's tape fills a missing minute with a flat bar at the previous close
(up to 5% of a session). The simulator then treated those fabricated
bars as executable prices: entries could fill on them, stops could be
'gapped through' when the next real bar arrived. This audit rebuilds,
for every committed H1 trade, which session minutes were real and which
were filled, and classifies the trade:

    clean          no filled minute in bars [0, last bar the trade was open]
    signal_ffill   a filled minute inside the 5-minute signal window
    entry_ffill    the entry bar itself was filled (fill at a stale price)
    exit_ffill     the stop/time exit bar was filled or followed a filled run
    path_ffill     filled minutes elsewhere while the trade was open

Nothing is deleted or re-scored here; the classification is evidence for
the corrected protocol frozen in 01-preregistration.md.
Writes docs/evidence/p912/ffill_audit.json.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "p911"))
import stats as ST  # noqa: E402, N812
import tape as T  # noqa: E402, N812

ROOT = HERE.parents[5]
OUT = ROOT / "docs" / "evidence" / "p912" / "ffill_audit.json"
PAIR = {"US500": "SPXUSD", "US100": "NSXUSD"}


def masks(pair, years):
    rows = T._hd_rows(pair, years)
    vtz, t_open, n = T.CLOCK[T.HD_VENUE[pair]]

    def real(day):
        k0 = int(datetime.combine(day, t_open, tzinfo=vtz).astimezone(UTC).timestamp()) // 60
        return [k0 + i in rows for i in range(n)]
    return real


def classify(t, real):
    last = t["entry_bar"] + t["bars"] - 1
    filled = [i for i in range(last + 1) if not real[i]]
    if not filled:
        return "clean", 0
    if any(i < 5 for i in filled):
        return "signal_ffill", len(filled)
    if not real[t["entry_bar"]]:
        return "entry_ffill", len(filled)
    if not real[last] or not real[last - 1]:
        return "exit_ffill", len(filled)
    return "path_ffill", len(filled)


def main():
    pre = json.loads((ROOT / "docs/evidence/p911/results_prehold.json").read_text())
    hold = json.loads((ROOT / "docs/evidence/p911/results_holdout.json").read_text())
    sets = {"disc_val": pre["hypotheses"]["H1_OPEN_DRIFT"]["trades_dv"],
            "holdout": hold["hypotheses"]["H1_OPEN_DRIFT"]["trades"]}
    real_of = {i: masks(p, range(2014, 2027)) for i, p in PAIR.items()}
    out = {}
    for name, tr in sets.items():
        cls = {}
        for t in tr:
            c, nf = classify(t, real_of[t["inst"]](date.fromisoformat(t["date"])))
            t2 = dict(t, ffill_class=c, ffill_minutes=nf)
            cls.setdefault(c, []).append(t2)
        out[name] = {
            "counts": {c: len(v) for c, v in cls.items()},
            "sum_base_R": {c: sum(t["r_base"] for t in v) for c, v in cls.items()},
            "mean_base_R": {c: sum(t["r_base"] for t in v) / len(v) for c, v in cls.items()},
            "clean_only": ST.clustered(cls.get("clean", []), "r_base"),
            "clean_only_gross": ST.clustered(cls.get("clean", []), "r_gross"),
            "clean_only_conservative": ST.clustered(cls.get("clean", []), "r_conservative"),
            "all": ST.clustered(tr, "r_base"),
            "worst_10": sorted(({k: t[k] for k in ("date", "inst", "r_base", "reason", "bars", "ffill_class", "ffill_minutes")}
                                for v in cls.values() for t in v), key=lambda x: x["r_base"])[:10],
            "below_minus_1_2R": [{k: t[k] for k in ("date", "inst", "r_base", "ffill_class")}
                                 for v in cls.values() for t in v if t["r_base"] < -1.2],
        }
        print(name, out[name]["counts"], {k: round(v, 2) for k, v in out[name]["sum_base_R"].items()},
              "clean mean", round(out[name]["clean_only"]["mean"], 4), "t", round(out[name]["clean_only"]["t"], 2),
              "all", round(out[name]["all"]["mean"], 4), flush=True)
    OUT.write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
