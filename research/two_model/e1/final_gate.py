"""E1 final cost & validity gate (free metadata + local audits only; no billable request; no outcomes).

A. Subtract held pilot intervals (ts_recv-sliced, [start,end)) from the CME DEV exact windows -> missing pieces.
B. Official get_cost + get_billable_size for every missing piece (exact; unaligned quotes are upper bounds).
C. Audits: trade/quote event ordering (pilot data), duplicate / two-sided bars, overlapping windows, cluster structure.
D. MDE under the actual clustered event structure (no outcome data used).
"""
from __future__ import annotations

import json
import math
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "src"))
from dbquote import call  # noqa: E402

OUT = {}


def subtract(intervals, holes):
    """intervals, holes: lists of (a, b) int ns, half-open. Returns pieces of intervals not covered by holes."""
    holes = sorted(holes)
    res = []
    for a, b in intervals:
        cur = a
        for h0, h1 in holes:
            if h1 <= cur or h0 >= b:
                continue
            if h0 > cur:
                res.append((cur, h0))
            cur = max(cur, h1)
            if cur >= b:
                break
        if cur < b:
            res.append((cur, b))
    return res


def main():
    ex = pd.read_csv(HERE / "cme_dev_exact_windows.csv", parse_dates=["start", "end"])
    held = pd.read_csv(HERE / "held_pilot_windows_verified.csv", parse_dates=["start", "end"])
    H = [(pd.Timestamp(a).value, pd.Timestamp(b).value) for a, b in zip(held.start, held.end)]
    pieces = []
    for r in ex.itertuples():
        for a, b in subtract([(r.start.value, r.end.value)], H):
            pieces.append(dict(s=int(r.s), start=pd.Timestamp(a, tz="UTC"), end=pd.Timestamp(b, tz="UTC")))
    P = pd.DataFrame(pieces)
    P["minutes"] = (P.end - P.start).dt.total_seconds() / 60
    # gap check: union(held ∩ window, pieces) == window, for every window
    gaps = 0
    for r in ex.itertuples():
        cov = sorted([(max(a, r.start.value), min(b, r.end.value)) for a, b in H if a < r.end.value and b > r.start.value] +
                     [(p.start.value, p.end.value) for p in P[P.s == r.s].itertuples() if p.start.value < r.end.value and p.end.value > r.start.value])
        cur = r.start.value
        for a, b in cov:
            if a > cur:
                gaps += 1
                break
            cur = max(cur, b)
        if cur < r.end.value:
            gaps += 1
    OUT["A_subtraction"] = dict(dev_exact_windows=len(ex), dev_exact_minutes=float(ex.minutes.sum()),
                                held_files=len(held), held_minutes_total=float(((held.end - held.start).dt.total_seconds() / 60).sum()),
                                held_minutes_overlapping_dev_windows=float(ex.minutes.sum() - P.minutes.sum()),
                                missing_pieces=len(P), missing_minutes=float(P.minutes.sum()), windows_with_gaps_after_stitching=gaps,
                                pieces_shorter_than_1min=int((P.minutes < 1).sum()))
    P.to_csv(HERE / "final_missing_pieces.csv", index=False)
    # ---------------- B. official quotes for missing pieces only (checkpointed)
    ck = HERE / "final_missing_quotes.jsonl"
    done = {}
    if ck.exists():
        for line in ck.read_text().splitlines():
            if line.strip():
                x = json.loads(line); done[(x["s"], x["start"])] = x

    def q(r):
        p = dict(dataset="GLBX.MDP3", start=r.start.isoformat(), end=r.end.isoformat(), symbols="NQ.c.0", schema="mbp-1",
                 stype_in="continuous", stype_out="instrument_id")
        return dict(s=int(r.s), start=r.start.isoformat(), cost=float(call("get_cost", **p)), bytes=int(call("get_billable_size", **p)))
    todo = [r for r in P.itertuples() if (int(r.s), r.start.isoformat()) not in done]
    with ThreadPoolExecutor(4) as pool, open(ck, "a") as fh:
        for rec in pool.map(q, todo):
            done[(rec["s"], rec["start"])] = rec
            fh.write(json.dumps(rec) + "\n"); fh.flush()
    Q = pd.DataFrame([done[(int(r.s), r.start.isoformat())] for r in P.itertuples()])
    OUT["B_official_quote_missing_pieces"] = dict(pieces_quoted=len(Q), total_usd=round(float(Q.cost.sum()), 4),
                                                  billable_bytes=int(Q.bytes.sum()), billable_gb=round(Q.bytes.sum() / 1e9, 3),
                                                  max_piece_usd=round(float(Q.cost.max()), 4))
    # ---------------- C1. event ordering on held pilot data
    ordc = dict(trade_records=0, prebbo_matches_prior_book_state=0, events_with_book_before_trade=0, events_with_trades=0)
    for f in sorted(Path("/home/user/aurum_data/databento/mbp-1").glob("*.dbn.zst")):
        a = db.DBNStore.from_file(str(f)).to_ndarray()
        act = a["action"]; isT = act == b"T"
        bpx, apx, bsz, asz = a["bid_px_00"], a["ask_px_00"], a["bid_sz_00"], a["ask_sz_00"]
        ts = a["ts_event"].astype("int64")
        # vectorised: state of the most recent non-trade record before each trade record
        idx = np.arange(len(a))
        nonT_idx = np.where(~isT, idx, -1)
        prev_nonT = np.maximum.accumulate(nonT_idx)
        ti = np.flatnonzero(isT)
        pv = prev_nonT[ti]
        okm = pv >= 0
        m = ((bpx[ti][okm] == bpx[pv[okm]]) & (apx[ti][okm] == apx[pv[okm]]) & (bsz[ti][okm] == bsz[pv[okm]]) & (asz[ti][okm] == asz[pv[okm]]))
        ordc["trade_records"] += int(okm.sum()); ordc["prebbo_matches_prior_book_state"] += int(m.sum())
        # within an event (same ts_event): does any book record precede the first trade record?
        df = pd.DataFrame({"ts": ts, "T": isT, "i": idx})
        g = df.groupby("ts")
        firstT = df[df["T"]].groupby("ts").i.min()
        firstB = df[~df["T"]].groupby("ts").i.min()
        both = firstT.index.intersection(firstB.index)
        ordc["events_with_trades"] += int(len(firstT)); ordc["events_with_book_before_trade"] += int((firstB.loc[both] < firstT.loc[both]).sum())
    OUT["C1_event_ordering"] = dict(**ordc, prebbo_match_share=ordc["prebbo_matches_prior_book_state"] / max(1, ordc["trade_records"]),
                                    book_before_trade_share=ordc["events_with_book_before_trade"] / max(1, ordc["events_with_trades"]))
    # ---------------- C2. duplicates, two-sided bars, overlapping windows (CME DEV signals)
    mc = pickle.load(open("/home/user/aurum_data/market_cme_dev.pkl", "rb"))
    F = mc.F
    h, l, c_ = F["high"], F["low"], F["close"]
    q_ = np.arange(78)[None, :]
    base = (q_ >= 2) & (q_ <= 65) & mc.tradeable[:, None] & (mc.split == "DEV")[:, None]
    vah, val = mc.prior(mc.vp["vah"])[:, None], mc.prior(mc.vp["val"])[:, None]
    pdh = mc.prior(mc.rth_high)[:, None]
    base &= ~np.isnan(vah) & ~np.isnan(pdh)
    lo = base & (l < val) & (c_ >= val) & (c_ <= vah)
    sh = base & (h > vah) & (c_ <= vah) & (c_ >= val)
    w = pd.read_csv(HERE / "cme_dev_signal_windows.csv", parse_dates=["start", "end"])
    w = w.sort_values(["s", "start"])
    ov = []
    for s, g in w.groupby("s"):
        st, en = g.start.values, g.end.values
        for i in range(len(g)):
            ov.append(bool(((st < en[i]) & (en > st[i])).sum() > 1))
    w["overlaps_other"] = ov
    # excursion clusters = signals whose windows chain-overlap (identical to merged exact windows)
    ex["n_signals"] = [int(((w.s == r.s) & (w.start >= r.start) & (w.end <= r.end)).sum()) for r in ex.itertuples()]
    sig_per_session = w.groupby("s").size()
    OUT["C2_signal_structure"] = dict(
        signals=len(w), duplicate_session_bar=int(w.duplicated(["s", "k"]).sum()),
        two_sided_bars_before_dedupe=int((lo & sh).sum()),
        note_two_sided="model_b2_candidates keeps dir=-1 (short) when a bar qualifies both ways (sort+drop_duplicates)",
        signals_overlapping_another_window=float(np.mean(ov)),
        consecutive_bar_signals_same_dir=int(((w.groupby("s").k.diff() == 5) & (w.groupby("s").dir.diff() == 0)).sum()),
        clusters_excursions=len(ex), signals_per_cluster_mean=float(ex.n_signals.mean()), signals_per_cluster_max=int(ex.n_signals.max()),
        sessions=int(w.s.nunique()), signals_per_session_mean=float(sig_per_session.mean()),
        signals_per_session_p90=float(sig_per_session.quantile(0.9)), signals_per_session_max=int(sig_per_session.max()))
    # ---------------- D. MDE under actual cluster structure (no outcomes): effective units = clusters
    sd = 0.0885 / 1.96 * math.sqrt(1234)
    zb = 0.84162
    rows = []
    for name, p, za in (("A1", 0.069, 1.95996), ("A1 low", 0.039, 1.95996), ("A2", 0.126, 1.64485), ("A2 low", 0.083, 1.64485)):
        for unit, K, m_ in (("signal (independent)", len(w), 1.0), ("excursion cluster", len(ex), len(w) / len(ex)),
                            ("session cluster (rho=1 within session)", int(w.s.nunique()), len(w) / w.s.nunique())):
            # equal-cluster approximation: absorbed share p of units; per-unit SD = sd (rho=1 inside the unit)
            n1, n0 = p * K, (1 - p) * K
            rows.append(dict(condition=name, unit=unit, units=K, absorbed_units=round(n1),
                             MDE_R=round((za + zb) * sd * math.sqrt(1 / n1 + 1 / n0), 3)))
    OUT["D_mde_clustered"] = dict(sd_R=round(sd, 3), table=rows,
                                  note="True intra-cluster correlation is unknown without outcomes; signal-level MDE is a lower bound, "
                                       "session-level (rho=1) an upper bound. The analysis will use day-block (session) bootstrap.")
    json.dump(OUT, open(HERE / "final_gate.json", "w"), indent=1, default=str)
    print(json.dumps(OUT, indent=1, default=str))


if __name__ == "__main__":
    main()
