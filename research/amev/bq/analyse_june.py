"""AMEV-1 June 2025 (development window D) analysis. Offline: reads the raw June extracts in
/home/user/aurum_data/amev/june. No network, no further queries. Applies the frozen definitions in
AMEV1_DESIGN_REVISION_1.md (C4 classification, C5-C6 entrant model, C7 valuation) without tuning.

Labels: X = observed captured opportunities (incumbent economics, from on-chain data);
        B = hypothetical entrant-model estimates (assumptions phi, pi_detect, pi_land, p_revert, cost line).
Writes june_report.json (write-once) and a derived per-transaction table outside the repository.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = Path("/home/user/aurum_data/amev/june")
OUT = HERE / "june_report.json"
DERIVED = RAW / "june_captured_derived.parquet"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
V4_SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
CURVE = {"0x8b3e96f2b889fa771c53c981b40daf005f63f637f1869f707052d15a3dd97140", "0xd013ca23e77a65003c2c659c5442c00c805371b7fc1ebd4c206c41d1536bd90b",
         "0xb2e76ae99761dc136e598d4a629bb347eccb9532a5f8bbd72e18467c3c34cc98", "0x143f1f8e861fbdeddd5b46e844b7d3ac7b86a122f36e8c463859ee6811b1f29c"}
WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
STABLE = {"0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6), "0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6),
          "0x6b175474e89094c44da98b954eedeac495271d0f": ("DAI", 18)}
DUST = 1000                      # base units: net amounts with |x| <= DUST are ignored (intermediate-token dust)
COST_LINES_USD_DAY = {"low": 2.5, "base": 17.0, "high": 67.5}
CELLS = {"optimistic": dict(phi=0.0, pi_detect=1.0, pi_land=1.0, p_revert=0.0),
         "realistic": dict(phi=0.5, pi_detect=0.5, pi_land=0.9, p_revert=0.05)}


def addr(topic):
    return ("0x" + topic[-40:]).lower() if isinstance(topic, str) and len(topic) >= 42 else None


def ethusd_table():
    q = pd.read_parquet(RAW / "q4_ethusd_D.parquet")
    def px(d):
        w = d[2:]
        sp = int(w[128:192], 16)                     # 3rd 32-byte word: sqrtPriceX96 (token0 USDC, token1 WETH)
        return 1e12 * (2 ** 192) / (sp * sp)
    q["ethusd"] = q.data.map(px)
    q["bucket"] = pd.to_datetime(q.bucket, utc=True, format="mixed") if not q.bucket.str.match(r"^\d").all() else pd.to_datetime(q.bucket.astype(float), unit="s", utc=True)
    return q[["bucket", "ethusd"]].sort_values("bucket").reset_index(drop=True)


def classify(row):
    S = {str(row.from_address).lower(), str(row.to_address).lower()}
    net = {}
    for t in json.loads(row.transfers) if isinstance(row.transfers, str) else []:
        if t.get("topic0") != TRANSFER or not t.get("amount_hex") or t["amount_hex"] in ("0x", ""):
            continue
        h = t["amount_hex"][2:]
        if len(h) > 64:                               # non-standard Transfer data; skip
            continue
        amt = int(h, 16) if h else 0
        tok = str(t["token"]).lower()
        if addr(t.get("t2")) in S:
            net[tok] = net.get(tok, 0) + amt
        if addr(t.get("t1")) in S:
            net[tok] = net.get(tok, 0) - amt
    pos = {k: v for k, v in net.items() if v > DUST}
    neg = {k: v for k, v in net.items() if v < -DUST}
    return net, pos, neg


def main():
    if OUT.exists():
        raise SystemExit("REFUSED: june_report.json exists (write-once)")
    q2 = pd.read_parquet(RAW / "q2_candidates_D.parquet")
    q3 = pd.read_parquet(RAW / "q3_reverted_D.parquet")
    fx = ethusd_table()
    rep = {"labels": {"X": "observed captured opportunities (on-chain)", "B": "hypothetical entrant-model estimates"}}
    # ---------------- data quality
    q2["block_ts"] = pd.to_datetime(q2.block_ts.astype(float), unit="s", utc=True) if q2.block_ts.str.match(r"^[\d.E+]+$").all() else pd.to_datetime(q2.block_ts, utc=True)
    swap_logs = q2.swap_logs.map(lambda s: json.loads(s) if isinstance(s, str) else [])
    q2["has_v4"] = swap_logs.map(lambda L: any(x.get("topic0") == V4_SWAP for x in L))
    q2["has_curve"] = swap_logs.map(lambda L: any(x.get("topic0") in CURVE for x in L))
    q2["native_value"] = q2.value.fillna("0").map(lambda v: float(v) > 0)
    for c in ("receipt_gas_used", "receipt_effective_gas_price", "base_fee_per_gas", "coinbase_wei", "transaction_index", "prev_swap_index", "n_pools", "n_swaps"):
        q2[c] = pd.to_numeric(q2[c], errors="coerce")
    rep["data_quality"] = dict(
        q2_rows=int(len(q2)), q3_rows=int(len(q3)), q4_rows=int(len(fx)),
        q4_expected_buckets=14 * 288, q4_buckets_present=int(fx.bucket.nunique()),
        ethusd_range=[float(fx.ethusd.min()), float(fx.ethusd.max())],
        q2_null_share={c: float(q2[c].isna().mean()) for c in ("to_address", "transfers", "receipt_gas_used", "receipt_effective_gas_price", "base_fee_per_gas")},
        q2_status_values={str(k): int(v) for k, v in q2.receipt_status.value_counts().items()},
        days_present=int(q2.block_ts.dt.date.nunique()),
        share_with_v4_leg=float(q2.has_v4.mean()), share_with_curve_leg=float(q2.has_curve.mean()),
        share_with_native_eth_value=float(q2.native_value.mean()),
        coinbase_payment_share_of_rows=float((q2.coinbase_wei > 0).mean()))
    # ---------------- classification (C4)
    cls = q2.apply(classify, axis=1, result_type="expand")
    q2["net"], q2["pos"], q2["neg"] = cls[0], cls[1], cls[2]
    q2["n_pos"], q2["n_neg"] = q2.pos.map(len), q2.neg.map(len)
    arb = q2[(q2.receipt_status == "1") & (q2.n_pos == 1) & (q2.n_neg == 0) & (q2.n_pools >= 2)].copy()
    arb["profit_token"] = arb.pos.map(lambda d: next(iter(d)))
    arb["profit_raw"] = arb.pos.map(lambda d: next(iter(d.values())))
    prim = arb[arb.profit_token.isin([WETH] + list(STABLE))].copy()
    rep["classification"] = dict(
        multi_pool_swap_txs=int(len(q2)), succeeded=int((q2.receipt_status == "1").sum()),
        cyclic_arbitrage_all_tokens=int(len(arb)),
        cyclic_arbitrage_primary_tokens=int(len(prim)),
        primary_by_token={("WETH" if k == WETH else STABLE[k][0]): int(v) for k, v in prim.profit_token.value_counts().items()},
        other_profit_token=int(len(arb) - len(prim)),
        other_profit_token_share=float(1 - len(prim) / max(1, len(arb))),
        not_cyclic=int(len(q2) - len(arb)))
    # ---------------- valuation (C7)
    prim = prim.sort_values("block_ts")
    prim = pd.merge_asof(prim, fx.rename(columns={"bucket": "block_ts"}), on="block_ts", direction="backward")
    def gross_eth(r):
        if r.profit_token == WETH:
            return r.profit_raw / 1e18
        sym, dec = STABLE[r.profit_token]
        return (r.profit_raw / 10 ** dec) / r.ethusd          # stablecoin at $1 (fallback, flagged)
    prim["G"] = prim.apply(gross_eth, axis=1)
    prim["g"] = prim.base_fee_per_gas * prim.receipt_gas_used / 1e18
    prim["prio"] = (prim.receipt_effective_gas_price - prim.base_fee_per_gas).clip(lower=0) * prim.receipt_gas_used / 1e18
    prim["cb"] = prim.coinbase_wei / 1e18
    prim["W"] = prim.prio + prim.cb
    prim["R"] = prim.G - prim.g - prim.W
    prim["backrun"] = (prim.prev_swap_index == prim.transaction_index - 1) & (prim.prev_swap_from.str.lower() != prim.from_address.str.lower())
    prim["flag_native_or_v4_or_curve"] = prim.has_v4 | prim.has_curve | prim.native_value
    prim["day"] = prim.block_ts.dt.date.astype(str)
    usd = lambda col: prim[col] * prim.ethusd

    def dist(x):
        x = pd.Series(x).dropna()
        return dict(n=int(len(x)), sum=float(x.sum()), mean=float(x.mean()), median=float(x.median()),
                    p10=float(x.quantile(0.1)), p90=float(x.quantile(0.9)), p99=float(x.quantile(0.99)), max=float(x.max()))
    ex = dict(n=int(len(prim)), n_backrun=int(prim.backrun.sum()), n_atomic_non_backrun=int((~prim.backrun).sum()),
              G_eth=dist(prim.G), g_eth=dist(prim.g), W_eth=dist(prim.W), coinbase_eth=dist(prim.cb), priority_eth=dist(prim.prio),
              R_eth=dist(prim.R), G_usd=dist(usd("G")), W_usd=dist(usd("W")), R_usd=dist(usd("R")),
              builder_share_of_gross=float(prim.W.sum() / prim.G.sum()), gas_share_of_gross=float(prim.g.sum() / prim.G.sum()),
              incumbent_margin_share_of_gross=float(prim.R.sum() / prim.G.sum()),
              share_R_le_0=float((prim.R <= 0).mean()),
              per_tx_builder_share_median=float((prim.W / prim.G).replace([np.inf, -np.inf], np.nan).median()),
              flagged_native_v4_curve_share=float(prim.flag_native_or_v4_or_curve.mean()),
              R_eth_excluding_flagged=dist(prim[~prim.flag_native_or_v4_or_curve].R))
    for sub, m in (("backrun", prim.backrun), ("atomic_non_backrun", ~prim.backrun)):
        ex[sub] = dict(n=int(m.sum()), G_eth_sum=float(prim[m].G.sum()), W_eth_sum=float(prim[m].W.sum()), g_eth_sum=float(prim[m].g.sum()),
                       R_eth_sum=float(prim[m].R.sum()), R_eth_median=float(prim[m].R.median()) if m.any() else None,
                       builder_share_of_gross=float(prim[m].W.sum() / prim[m].G.sum()) if m.any() else None)
    # concentration
    bycon = prim.groupby(prim.to_address.str.lower()).agg(n=("R", "size"), R=("R", "sum"), G=("G", "sum"))
    top = bycon.sort_values("R", ascending=False)
    ex["concentration"] = dict(distinct_searcher_contracts=int(len(bycon)),
                               top1_share_of_R=float(top.R.iloc[0] / prim.R.sum()) if len(top) else None,
                               top5_share_of_R=float(top.R.iloc[:5].sum() / prim.R.sum()),
                               top10_share_of_count=float(top.sort_values("n", ascending=False).n.iloc[:10].sum() / len(prim)),
                               distinct_fee_recipients=int(prim.fee_recipient.nunique()),
                               top3_fee_recipient_share_of_txs=float(prim.fee_recipient.value_counts().iloc[:3].sum() / len(prim)))
    # failed attempts (Q3) joined to the arbitrage contracts
    q3["to_address"] = q3.to_address.str.lower()
    q3["gas_cost_eth"] = pd.to_numeric(q3.gas_cost_wei, errors="coerce") / 1e18
    q3["n_reverted"] = pd.to_numeric(q3.n_reverted, errors="coerce")
    cons = set(bycon.index)
    rv = q3[q3.to_address.isin(cons)]
    ex["failed_attempts"] = dict(reverted_txs_to_arb_contracts=int(rv.n_reverted.sum()), reverted_gas_cost_eth=float(rv.gas_cost_eth.sum()),
                                 reverted_gas_cost_share_of_R=float(rv.gas_cost_eth.sum() / prim.R.sum()),
                                 incumbent_true_margin_eth=float(prim.R.sum() - rv.gas_cost_eth.sum()),
                                 note="only LANDED reverts are observable; lost bundles cost nothing on-chain and are invisible")
    daily = prim.groupby("day").agg(n=("R", "size"), G=("G", "sum"), W=("W", "sum"), g=("g", "sum"), R=("R", "sum"), ethusd=("ethusd", "mean"))
    rvd = q3[q3.to_address.isin(cons)].groupby(q3.day.astype(str)).gas_cost_eth.sum()
    daily["revert_cost"] = rvd.reindex(daily.index).fillna(0.0)
    daily["true_margin"] = daily.R - daily.revert_cost
    ex["daily"] = {d: {k: float(v) for k, v in r.items()} for d, r in daily.iterrows()}
    rep["X_incumbent_economics"] = ex
    # ---------------- B: hypothetical entrant model (C5-C6), descriptive on D only (decisions apply to V)
    prim["eps"] = 0.1e-9 * prim.receipt_gas_used + 0.01 * prim.W
    ent = {}
    for name, c in CELLS.items():
        N = (1 - c["phi"]) * prim.R.clip(lower=0) - prim.eps
        p = c["pi_detect"] * c["pi_land"]
        contrib = (p * N.clip(lower=0)) - c["p_revert"] * prim.g        # revert cost approximated by the success-gas base fee
        d = contrib.groupby(prim.day).sum()
        out = {}
        for line, usd_day in COST_LINES_USD_DAY.items():
            m_day = usd_day / daily.ethusd
            e = d - m_day.reindex(d.index)
            rng = np.random.default_rng(20261119)
            boots = [rng.choice(e.values, len(e), replace=True).mean() for _ in range(10000)]
            out[line] = dict(mean_E_day_eth=float(e.mean()), mean_E_day_usd=float((e * daily.ethusd).mean()),
                             ci90_eth=[float(np.quantile(boots, 0.05)), float(np.quantile(boots, 0.95))])
        ent[name] = dict(params=c, by_cost_line=out, gross_contested_eth_per_day=float(d.mean()))
    for gm in (2, 3):                                                   # base-fee stress on the realistic cell, base line
        c = CELLS["realistic"]
        Rg = prim.G - gm * prim.g - prim.W
        N = (1 - c["phi"]) * Rg.clip(lower=0) - prim.eps
        d = (c["pi_detect"] * c["pi_land"] * N.clip(lower=0) - c["p_revert"] * gm * prim.g).groupby(prim.day).sum()
        e = d - (COST_LINES_USD_DAY["base"] / daily.ethusd).reindex(d.index)
        ent[f"realistic_basefee_x{gm}"] = dict(mean_E_day_eth=float(e.mean()), mean_E_day_usd=float((e * daily.ethusd).mean()))
    rep["B_hypothetical_entrant"] = dict(note="NOT observations. Model of a new entrant contesting the captured opportunities; D is the "
                                              "development window, so these figures are descriptive and carry no decision.", cells=ent)
    keep = prim[["transaction_hash", "block_number", "block_ts", "transaction_index", "from_address", "to_address", "fee_recipient",
                 "profit_token", "G", "g", "prio", "cb", "W", "R", "ethusd", "backrun", "flag_native_or_v4_or_curve", "n_pools", "n_swaps"]]
    keep.assign(block_ts=keep.block_ts.astype(str)).to_parquet(DERIVED, index=False)
    rep["derived_file"] = dict(path=str(DERIVED), sha256=hashlib.sha256(DERIVED.read_bytes()).hexdigest(), rows=int(len(keep)))
    rep["raw_files"] = {p.name: dict(bytes=p.stat().st_size, sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(RAW.glob("q*_D.parquet"))}
    OUT.write_text(json.dumps(rep, indent=1, default=str))
    print(json.dumps({k: v for k, v in rep.items() if k not in ("X_incumbent_economics",)}, indent=1, default=str)[:6000])
    print(json.dumps({k: v for k, v in ex.items() if k != "daily"}, indent=1, default=str)[:8000])


if __name__ == "__main__":
    main()
