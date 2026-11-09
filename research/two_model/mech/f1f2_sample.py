"""F1/F2 session sample + Stage A purchase manifest + fresh official FREE quotes (metadata endpoints only).

Target population: tradeable CME NQ DEV RTH sessions (>= 380 RTH bars; roll window, cross-contract prior day and
Databento-degraded days excluded) with rv20 known — the sessions Aurum would trade. Stratification uses only
information available before each session (calendar year; rv20 = mean RTH 1-min realised vol over the prior 20
sessions). No outcome of any sampled session is used.

Design: population sorted by (year, rv20); four independent systematic samples of 20 (random starts, seed 20261109).
Each block is a proportional, implicitly stratified sample on its own, so Stage A (block A) and any union of blocks
are representative. Duplicates across blocks are resolved by taking the next unused session in sort order.
"""
from __future__ import annotations

import hashlib
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src")); sys.path.insert(0, str(HERE.parent / "regime")); sys.path.insert(0, str(HERE.parent / "e1"))
import features as FT  # noqa: E402
import dbquote  # noqa: E402

SEED, BLOCK, BLOCKS = 20261109, 20, ("A", "B1", "B2", "B3")
DATASET, SCHEMA, SYMBOL, STYPE = "GLBX.MDP3", "mbp-1", "NQ.c.0", "continuous"


def population(m):
    f, _ = FT.compute(m)
    ok = m.tradeable & (m.split == "DEV") & f["rv20"].notna().values
    P = pd.DataFrame({"s": np.flatnonzero(ok)})
    P["day"] = [str(m.days[s].date()) for s in P.s]
    P["year"] = [m.days[s].year for s in P.s]
    P["rv20"] = f["rv20"].values[P.s]
    return P.sort_values(["year", "rv20"]).reset_index(drop=True)


def systematic(P, rng, used):
    N = len(P); step = N / BLOCK
    start = rng.uniform(0, step)
    out = []
    for i in range(BLOCK):
        j = int(start + i * step)
        while j in used:
            j = (j + 1) % N
        used.add(j); out.append(j)
    return out


def window(day):
    a = pd.Timestamp(f"{day} 09:30", tz="America/New_York").tz_convert("UTC")
    b = pd.Timestamp(f"{day} 16:00", tz="America/New_York").tz_convert("UTC")
    return a.strftime("%Y-%m-%dT%H:%M:%SZ"), b.strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    m = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    assert set(np.unique(m.split)) == {"DEV"}
    P = population(m)
    rng = np.random.default_rng(SEED)
    used, rows = set(), []
    for blk in BLOCKS:
        for order, j in enumerate(systematic(P, rng, used)):
            r = P.iloc[j]
            a, b = window(r.day)
            rows.append(dict(block=blk, order=order, session=r.day, year=int(r.year), rv20=float(r.rv20),
                             rv20_pop_pctile=round(j / len(P), 4) if False else None, start_utc=a, end_utc=b,
                             dataset=DATASET, schema=SCHEMA, symbols=SYMBOL, stype_in=STYPE))
    S = pd.DataFrame(rows).drop(columns=["rv20_pop_pctile"])
    # representativeness (ex-ante variables only)
    rep = {"population_sessions": len(P), "population_year_share": P.year.value_counts(normalize=True).sort_index().round(3).to_dict(),
           "population_rv20_quartiles": P.rv20.quantile([.25, .5, .75]).round(7).tolist(),
           "population_weekday_share": pd.to_datetime(P.day).dt.dayofweek.value_counts(normalize=True).sort_index().round(3).to_dict()}
    for blk in BLOCKS + ("A+B1",):
        sub = S[S.block.isin(blk.split("+"))]
        rep[blk] = dict(n=len(sub), year_share=sub.year.value_counts(normalize=True).sort_index().round(3).to_dict(),
                        rv20_quartiles=sub.rv20.quantile([.25, .5, .75]).round(7).tolist(),
                        weekday_share=pd.to_datetime(sub.session).dt.dayofweek.value_counts(normalize=True).sort_index().round(3).to_dict())
    # fresh official quotes per window (free metadata endpoints)
    q = []
    for r in S.itertuples():
        p = dict(dataset=DATASET, start=r.start_utc, end=r.end_utc, symbols=SYMBOL, schema=SCHEMA, stype_in=STYPE,
                 stype_out="instrument_id")
        q.append((float(dbquote.call("get_cost", **p)), int(dbquote.call("get_billable_size", **p))))
    S["quote_usd"], S["billable_bytes"] = [x[0] for x in q], [x[1] for x in q]
    S.to_csv(HERE / "f1f2_sample_all_blocks.csv", index=False)
    A = S[S.block == "A"].drop(columns=["quote_usd", "billable_bytes"])
    A.to_csv(HERE / "STAGE_A_MANIFEST.csv", index=False)
    sha = hashlib.sha256((HERE / "STAGE_A_MANIFEST.csv").read_bytes()).hexdigest()
    quotes = {blk: dict(sessions=int((S.block == blk).sum()), usd=round(float(S.loc[S.block == blk, "quote_usd"].sum()), 4),
                        gb=round(float(S.loc[S.block == blk, "billable_bytes"].sum()) / 1e9, 3)) for blk in BLOCKS}
    quotes["cumulative_usd"] = {"A": quotes["A"]["usd"], "A+B1": round(quotes["A"]["usd"] + quotes["B1"]["usd"], 4),
                                "A+B1+B2": round(sum(quotes[b]["usd"] for b in BLOCKS[:3]), 4),
                                "A+B1+B2+B3": round(sum(quotes[b]["usd"] for b in BLOCKS), 4)}
    quotes["stage_A_max_session_usd"] = round(float(S.loc[S.block == "A", "quote_usd"].max()), 4)
    quotes["quoted_utc"] = pd.Timestamp.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    out = dict(representativeness=rep, quotes=quotes, stage_A_manifest_sha256=sha)
    json.dump(out, open(HERE / "f1f2_sample_quotes.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
