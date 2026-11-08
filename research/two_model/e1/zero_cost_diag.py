"""E1 zero-cost diagnostic. Uses ONLY data already held (119 Databento mbp-1 pilot windows; LSE 1m bars and ticks).
No billable call, no holdout, no returns/exits. Writes zero_cost_diag.json."""
from __future__ import annotations

import collections
import glob
import json
from pathlib import Path

import databento as db
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/databento/mbp-1")
TICK = Path("/home/user/aurum_data/tick")
TK = 0.25


def load(f):
    a = db.DBNStore.from_file(str(f)).to_ndarray()
    d = pd.DataFrame({
        "ts": a["ts_event"].astype("int64"), "recv": a["ts_recv"].astype("int64"), "seq": a["sequence"].astype("int64"),
        "iid": a["instrument_id"].astype("int64"), "act": a["action"].astype("U1"), "side": a["side"].astype("U1"),
        "px": a["price"].astype("int64") / 1e9, "sz": a["size"].astype("int64"),
        "bpx": a["bid_px_00"].astype("int64") / 1e9, "apx": a["ask_px_00"].astype("int64") / 1e9,
        "bsz": a["bid_sz_00"].astype("int64"), "asz": a["ask_sz_00"].astype("int64"), "flags": a["flags"].astype("int64")})
    return d


def third_friday(y, m):
    d = pd.Timestamp(year=y, month=m, day=1)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7 + 14)


def main():
    pw = pd.read_csv(HERE / "e1_pilot_exact_windows.csv", parse_dates=["start", "end"])
    sig = pd.read_csv(HERE / "e1_signal_windows.csv", parse_dates=["start", "end"])
    lse = pd.concat([pd.read_parquet(f"/home/user/aurum_data/raw/{f}") for f in ("NQ_1m_2017_2021.parquet", "NQ_1m_2022_2026.parquet")])
    lse = lse.set_index("time").sort_index()
    held = {p.stem[8:]: p for p in TICK.glob("NQ_tick_*.parquet")}
    out = {}
    bars_all, ident, vol_rows, match_rows, unmatched_desc, vap_rows, flips, audit, ep_rows = [], [], [], [], [], [], [], [], []
    for r in pw.itertuples():
        f = RAW / f"NQ_mbp-1_{r.s}_{pd.Timestamp(r.start).strftime('%Y%m%dT%H%M')}.dbn.zst"
        d = load(f)
        T = d[d.act == "T"]
        day_et = pd.Timestamp(r.start).tz_convert("America/New_York")
        ident.append(dict(s=r.s, date=str(day_et.date()), iids=sorted(T.iid.unique().tolist())))
        # ---------- 1. one-minute bars from CME trades (ts_event, UTC, minute = [t, t+60s))
        tsm = pd.to_datetime(T.ts, utc=True).dt.floor("1min")
        b = T.assign(m=tsm).groupby("m").agg(o=("px", "first"), h=("px", "max"), l=("px", "min"), c=("px", "last"),
                                                   v=("sz", "sum"), n=("px", "size"))
        j = b.join(lse[["open", "high", "low", "close", "volume", "trades"]], how="inner")
        j["s"] = r.s
        bars_all.append(j)
        # session boundary check
        et = pd.to_datetime(T.ts, utc=True).dt.tz_convert("America/New_York")
        mins = et.dt.hour * 60 + et.dt.minute
        # ---------- 2. volume composition
        ev = T.groupby("ts").agg(nrec=("px", "size"), evsz=("sz", "sum"), nlev=("px", "nunique"))
        vol_rows.append(dict(s=r.s, cme_vol=int(T.sz.sum()), lse_vol=int(j.volume.sum()), cme_v_joined=int(j.v.sum()),
                             minutes=len(j), outside_rth=int(((mins < 570) | (mins >= 960)).sum()),
                             cme_trades=len(T), cme_events=len(ev), multi_rec_event_share=float((ev.nrec > 1).mean())))
        date = str(day_et.date())
        if date in held:
            tk = pd.read_parquet(held[date])
            tk["t"] = pd.to_datetime(tk["time"], utc=True).astype("int64")
            tk = tk[(tk.t >= pd.Timestamp(r.start).value) & (tk.t < pd.Timestamp(r.end).value)]
            # offset search: matched volume at same (time bucket, price) for candidate offsets (us)
            bb = pd.DataFrame({"k": tk.t.values // 1000, "px": tk.price.values, "v": tk["size"].values}).groupby(["k", "px"]).v.sum()

            def mvol(clock, off):
                a = pd.DataFrame({"k": (T[clock].values + off * 1000) // 1000, "px": T.px.values, "v": T.sz.values}).groupby(["k", "px"]).v.sum()
                m = pd.concat([a.rename("c"), bb.rename("l")], axis=1).fillna(0)
                return float(np.minimum(m.c, m.l).sum())
            best = max(((mvol(c, o), c, o) for c in ("ts", "recv") for o in range(-5000, 5001, 100)))   # coarse: +-5ms
            best = max(((mvol(best[1], o), best[1], o) for o in range(best[2] - 100, best[2] + 101, 5)))  # fine: 5us
            mv, clock, off = best
            a = pd.DataFrame({"k": (T[clock].values + off * 1000) // 1000, "px": T.px.values, "v": T.sz.values,
                              "side": T.side.values, "ts": T.ts.values})
            ga = a.groupby(["k", "px"]).agg(c=("v", "sum"), side=("side", "first"), ts=("ts", "first"))
            gb = pd.DataFrame({"k": tk.t.values // 1000, "px": tk.price.values, "v": tk["size"].values}).groupby(["k", "px"]).v.sum().rename("l")
            m = ga.join(gb, how="outer").fillna({"c": 0, "l": 0})
            m["matched"] = np.minimum(m.c, m.l)
            m["cme_unmatched"] = m.c - m.matched
            m["lse_unmatched"] = m.l - m.matched
            evinfo = ev.reindex(m.ts.dropna().astype("int64").values)
            match_rows.append(dict(s=r.s, clock=clock, offset_us=off, cme_vol=float(m.c.sum()), lse_vol=float(m.l.sum()),
                                   matched_vol=float(m.matched.sum()), lse_unmatched_vol=float(m.lse_unmatched.sum())))
            # characterise unmatched CME volume: by trade-size bucket, side, event type
            ca = a.merge(m[["cme_unmatched", "c"]].reset_index(), on=["k", "px"])
            ca["unm_frac"] = ca.cme_unmatched / ca.c
            ca["uv"] = ca.v * ca.unm_frac
            ca = ca.merge(ev.reset_index()[["ts", "nrec", "nlev", "evsz"]], on="ts")
            ca["szb"] = pd.cut(ca.v, [0, 1, 2, 5, 10, 50, 10_000], labels=["1", "2", "3-5", "6-10", "11-50", ">50"])
            ca["evb"] = np.where(ca.nlev > 1, "multi-level sweep", np.where(ca.nrec > 1, "multi-fill same price", "single record"))
            unmatched_desc.append(ca[["szb", "evb", "side", "v", "uv"]])
            # volume-at-price shape (window) CME vs LSE
            vc = T.groupby("px").sz.sum(); vl = tk.groupby("price")["size"].sum()
            vv = pd.concat([vc.rename("c"), vl.rename("l")], axis=1).fillna(0)
            vap_rows.append(dict(s=r.s, corr=float(np.corrcoef(vv.c, vv.l)[0, 1]) if len(vv) > 2 else np.nan,
                                 ratio_cv=float((vv.l / vv.c.replace(0, np.nan)).std() / (vv.l / vv.c.replace(0, np.nan)).mean()),
                                 poc_diff=float(vv.c.idxmax() - vv.l.idxmax()), levels=len(vv)))
        # ---------- 3. signal eligibility using LSE-derived level, CME vs LSE minute values (covered minutes only)
        bb = b.copy()
        for q in sig[(sig.s == r.s) & (sig.start >= r.start) & (sig.end <= r.end)].itertuples():
            base = pd.Timestamp(q.end) - pd.Timedelta(minutes=5)
            mm = [base + pd.Timedelta(minutes=i) for i in range(5)]
            cov = [x for x in mm if x >= pd.Timestamp(q.start)]
            lv = q.level
            cme_l = bb.reindex(cov)
            lse_l = lse.reindex(cov)
            if q.dir > 0:
                anc_c = bool((cme_l.l <= lv - TK).any()); anc_l = bool((lse_l.low <= lv - TK).any())
            else:
                anc_c = bool((cme_l.h >= lv + TK).any()); anc_l = bool((lse_l.high >= lv + TK).any())
            last = mm[-1]
            cc, lc = bb.c.get(last, np.nan), lse.close.get(last, np.nan)
            vah = lv if q.dir < 0 else None
            flips.append(dict(s=q.s, k=q.k, dir=q.dir, anchor_cme=anc_c, anchor_lse=anc_l,
                              close_cme=float(cc), close_lse=float(lc), close_diff=float(cc - lc),
                              reclaim_cme=bool((cc >= lv) if q.dir > 0 else (cc <= lv)),
                              reclaim_lse=bool((lc >= lv) if q.dir > 0 else (lc <= lv)),
                              covered_minutes=len(cov)))
        # ---------- 5. audit of book semantics (bid side; asks symmetric)
        Tsell = T[(T.side == "A")]
        same_px = Tsell[Tsell.px == Tsell.bpx]
        g = same_px.groupby(["ts", "px"])
        multi = g.filter(lambda x: len(x) > 1)
        const_within_event = multi.groupby(["ts", "px"]).bsz.nunique().eq(1).mean() if len(multi) else np.nan
        audit.append(dict(s=r.s, sell_at_prebid=float((Tsell.px == Tsell.bpx).mean()) if len(Tsell) else np.nan,
                          prebid_size_ge_fill=float((same_px.bsz >= same_px.sz).mean()) if len(same_px) else np.nan,
                          multi_fill_events=int(multi.groupby(["ts", "px"]).ngroups) if len(multi) else 0,
                          bsz_constant_within_event=float(const_within_event) if const_within_event == const_within_event else None))
        # ---------- 5b. episode accounting at the defended level (signals in this window)
        nonT = d[d.act != "T"].reset_index(drop=True)
        for q in sig[(sig.s == r.s) & (sig.start >= r.start) & (sig.end <= r.end)].itertuples():
            a0, a1 = pd.Timestamp(q.start).value, pd.Timestamp(q.end).value
            W = d[(d.ts >= a0) & (d.ts < a1)]
            ep_rows.extend(episodes(W, q.level, q.dir, q.s, q.k))
    # ---------------- aggregate
    B = pd.concat(bars_all)
    out["1_bars"] = dict(minutes=len(B),
                         close_gt1tick=float(((B.c - B.close).abs() > TK).mean()), open_gt1tick=float(((B.o - B.open).abs() > TK).mean()),
                         high_gt1tick=float(((B.h - B.high).abs() > TK).mean()), low_gt1tick=float(((B.l - B.low).abs() > TK).mean()),
                         lse_high_above_cme=float((B.high > B.h).mean()), lse_low_below_cme=float((B.low < B.l).mean()),
                         lse_range_within_cme=float(((B.high <= B.h) & (B.low >= B.l)).mean()),
                         vol_ratio_lse_cme_median=float((B.volume / B.v).median()), vol_ratio_cv=float((B.volume / B.v).std() / (B.volume / B.v).mean()),
                         trades_ratio_lse_cme_median=float((B.trades / B.n).median()))
    I = pd.DataFrame(ident)
    I["date"] = pd.to_datetime(I.date)
    I = I.sort_values("date")
    I["iid"] = I.iids.str[0]
    I["n_iids"] = I.iids.str.len()
    # identity check: instrument changes only across a quarterly expiry
    exp = sorted(third_friday(y, mo) for y in range(2017, 2024) for mo in (3, 6, 9, 12))
    I["contract_period"] = np.searchsorted(np.array(exp, dtype="datetime64[ns]"), I.date.values.astype("datetime64[ns]"), side="right")
    per = I.groupby("contract_period").iid.nunique()
    out["1_identity"] = dict(windows=len(I), windows_with_multiple_instruments=int((I.n_iids > 1).sum()),
                             distinct_instruments=int(I.iid.nunique()), contract_periods=int(I.contract_period.nunique()),
                             periods_with_more_than_one_instrument=int((per > 1).sum()))
    V = pd.DataFrame(vol_rows)
    out["2_volume"] = dict(lse_over_cme_pooled=float(V.lse_vol.sum() / V.cme_v_joined.sum()),
                           lse_over_cme_window_median=float((V.lse_vol / V.cme_v_joined).median()),
                           lse_over_cme_window_iqr=[float((V.lse_vol / V.cme_v_joined).quantile(q)) for q in (0.25, 0.75)],
                           trades_outside_rth=int(V.outside_rth.sum()),
                           cme_multi_record_event_share_median=float(V.multi_rec_event_share.median()))
    M = pd.DataFrame(match_rows)
    out["2_trade_matching"] = dict(windows=len(M), best_clock=M.clock.value_counts().to_dict(),
                                   offset_us_median=float(M.offset_us.median()), offset_us_range=[int(M.offset_us.min()), int(M.offset_us.max())],
                                   matched_share_of_cme=float(M.matched_vol.sum() / M.cme_vol.sum()),
                                   matched_share_of_lse=float(M.matched_vol.sum() / M.lse_vol.sum()),
                                   lse_volume_not_in_cme=float(M.lse_unmatched_vol.sum() / M.lse_vol.sum()))
    U = pd.concat(unmatched_desc)
    out["2_unmatched_profile"] = dict(
        by_trade_size=(U.groupby("szb", observed=True).uv.sum() / U.groupby("szb", observed=True).v.sum()).round(3).to_dict(),
        by_event_type=(U.groupby("evb").uv.sum() / U.groupby("evb").v.sum()).round(3).to_dict(),
        by_side=(U.groupby("side").uv.sum() / U.groupby("side").v.sum()).round(3).to_dict(),
        volume_share_by_event_type=(U.groupby("evb").v.sum() / U.v.sum()).round(3).to_dict())
    out["3_vap_shape_PA"] = pd.DataFrame(vap_rows).describe().round(3).to_dict()
    Fl = pd.DataFrame(flips)
    out["3_signal_flips"] = dict(signals=len(Fl), anchor_disagree=float((Fl.anchor_cme != Fl.anchor_lse).mean()),
                                 reclaim_disagree=float((Fl.reclaim_cme != Fl.reclaim_lse).mean()),
                                 either_disagree=float(((Fl.anchor_cme != Fl.anchor_lse) | (Fl.reclaim_cme != Fl.reclaim_lse)).mean()),
                                 decision_close_absdiff_quantiles=Fl.close_diff.abs().quantile([0.5, 0.9, 0.99]).to_dict(),
                                 covered_all5_share=float((Fl.covered_minutes == 5).mean()))
    A = pd.DataFrame(audit)
    out["5_book_semantics"] = dict(sell_at_prebid_median=float(A.sell_at_prebid.median()),
                                   prebid_size_ge_fill_median=float(A.prebid_size_ge_fill.median()),
                                   multi_fill_events=int(A.multi_fill_events.sum()),
                                   bsz_constant_within_event_median=float(A.bsz_constant_within_event.dropna().median()) if A.bsz_constant_within_event.notna().any() else None)
    E = pd.DataFrame(ep_rows)
    E.to_csv(HERE / "zero_cost_episodes.csv", index=False)
    if len(E):
        out["5_episodes"] = dict(signals_with_defended_episode=int(E.groupby(["s", "k"]).ngroups),
                                 episode_ratio_quantiles=E.ep_ratio.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(2).to_dict(),
                                 pooled_ratio_quantiles=E.pooled_ratio.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(2).to_dict(),
                                 pooled_over_episode_median=float((E.pooled_ratio / E.ep_ratio.replace(0, np.nan)).median()),
                                 episodes_per_level_median=float(E.n_episodes_at_level.median()),
                                 identity_residual_share_positive=float((E.hidden_residual > 0).mean()),
                                 hidden_residual_median=float(E.hidden_residual.median()),
                                 executed_exceeds_start_share=float((E.executed > E.start_display).mean()),
                                 of_those_explained_by_refills=float(((E.executed <= E.start_display + E.refills) & (E.executed > E.start_display)).sum() / max(1, (E.executed > E.start_display).sum())),
                                 ep_ratio_ge5_share=float((E.ep_ratio >= 5).mean()))
    json.dump(out, open(HERE / "zero_cost_diag.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


def episodes(W, level, direction, s, k):
    """Episode accounting at the defended price P (the price <= level (long) with the most sell-aggressor volume
    executed while P was the pre-trade best bid). An episode = maximal run of book-update records with best bid == P.
    start_display = displayed size on the first book record of the episode (BEFORE any execution in it);
    refills = sum of positive size increments at P between book records; executed = aggressor volume at P while P was
    best bid, during the episode. Only records with ts < decision are in W."""
    side_ag, pxc, szc = ("A", "bpx", "bsz") if direction > 0 else ("B", "apx", "asz")
    T = W[(W.act == "T") & (W.side == side_ag) & (W.px == W[pxc])]
    T = T[(T.px <= level) if direction > 0 else (T.px >= level)]
    if T.empty:
        return []
    P = T.groupby("px").sz.sum().idxmax()
    pooled_exec = int(T[T.px == P].sz.sum())
    first_disp = int(T[T.px == P][szc].iloc[0])
    bp, bs = W[pxc].values, W[szc].values
    is_book = (W.act != "T").values
    is_exec = ((W.act == "T") & (W.side == side_ag) & (W.px == P) & (W[pxc] == P)).values
    szv = W.sz.values
    eps, cur = [], None
    for i in range(len(W)):
        if is_book[i]:
            if bp[i] == P:
                if cur is None:
                    cur = dict(start_display=int(bs[i]), last=int(bs[i]), refills=0, executed=0, n_book=0)
                else:
                    inc = int(bs[i]) - cur["last"]
                    if inc > 0:
                        cur["refills"] += inc
                    cur["last"] = int(bs[i])
                cur["n_book"] += 1
            elif cur is not None:
                eps.append(cur); cur = None
        elif cur is not None and is_exec[i]:
            cur["executed"] += int(szv[i])
    if cur is not None:
        eps.append(cur)
    eps = [e for e in eps if e["executed"] > 0]
    if not eps:
        return [dict(s=s, k=k, P=P, ep_ratio=0.0, pooled_ratio=pooled_exec / max(1, first_disp), start_display=0,
                     executed=0, refills=0, hidden_residual=0, n_episodes_at_level=0)]
    e = max(eps, key=lambda x: x["executed"])
    return [dict(s=s, k=k, P=P, ep_ratio=e["executed"] / max(1, e["start_display"]),
                 pooled_ratio=pooled_exec / max(1, first_disp), start_display=e["start_display"], executed=e["executed"],
                 refills=e["refills"], hidden_residual=e["executed"] - (e["start_display"] + e["refills"]),
                 n_episodes_at_level=len(eps))]


if __name__ == "__main__":
    main()
