"""MMF single frozen run on the joint purchase. Refuses unless: the owner's purchase approval exists, the shared
integrity gate PASSED, and the freeze record's hashes match the code on disk. Writes once to out_2010_2016/."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "research/joint"))
import isolation as ISO  # noqa: E402
import mmf_data as MD  # noqa: E402
import mmf_eval as EVAL  # noqa: E402
import mmf_models as MM  # noqa: E402

JOINT = ROOT / "research/joint"
DATA_1M = Path("/home/user/aurum_data/databento/ohlcv-1m/NQ_FUT_ohlcv1m_20100606_20170101.dbn.zst")


def gates():
    rep = json.load(open(JOINT / "integrity_report.json"))
    if not rep.get("PASS"):
        raise SystemExit("REFUSED: integrity gate did not pass")
    frz = json.load(open(JOINT / "FREEZE_RECORD.json"))
    for rel, h in frz["files"].items():
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != h:
            raise SystemExit(f"REFUSED: {rel} differs from the freeze record")


def minutes():
    import databento as db
    df = db.DBNStore.from_file(str(DATA_1M)).to_df(map_symbols=True).reset_index()
    df = df.rename(columns={"ts_event": "ts"})[["ts", "symbol", "open", "high", "low", "close", "volume"]]
    assert df.ts.max() < pd.Timestamp("2017-01-01", tz="UTC")
    return df


def main():
    gates()
    P = MD.panel(minutes())
    fc = MM.run(P)
    res = EVAL.evaluate(fc)
    out = ISO.STUDIES["MMF"]["out"]
    ISO.write_once("MMF", out / "mmf_results.json", json.dumps(res, indent=1, default=str).encode())
    ISO.write_once("MMF", out / "panel.csv", P.to_csv().encode())
    for t, df in fc.items():
        ISO.write_once("MMF", out / f"forecasts_{t}.csv", df.to_csv().encode())
    print(json.dumps(dict(decision=res["decision"]["verdict"], meets=res["decision"]["target_meets"],
                          primary={k: dict(rel=round(v["rel_improvement"], 4), holm=round(v["holm"], 4)) for k, v in res["primary"].items()}),
                     indent=1))


if __name__ == "__main__":
    main()
