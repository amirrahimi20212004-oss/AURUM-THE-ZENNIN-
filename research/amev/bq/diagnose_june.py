"""AMEV-1 June diagnostic (offline, descriptive): decomposes the frozen-classifier 'captured arbitrage' population by
reconstruction-risk flags. Does NOT change the frozen definition. Writes june_diagnostic.json (write-once)."""
import json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
OUT = HERE / "june_diagnostic.json"
if OUT.exists():
    raise SystemExit("REFUSED: exists")
d = pd.read_parquet("/home/user/aurum_data/amev/june/june_captured_derived.parquet")
q2 = pd.read_parquet("/home/user/aurum_data/amev/june/q2_candidates_D.parquet", columns=["transaction_hash", "value", "to_address", "swap_logs"])
d = d.merge(q2, on="transaction_hash", how="left")
d["native_value"] = pd.to_numeric(d.value, errors="coerce").fillna(0) > 0
d["v4"] = d.swap_logs.str.contains("0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f", regex=False)
d["creation"] = d.to_address_y.isna() if "to_address_y" in d else d.to_address.isna()
d["paid_builder_directly"] = d.cb > 0
d["paid_priority"] = d.prio > 0
res = dict(rows=int(len(d)), G_sum_eth=float(d.G.sum()))
def seg(m, name):
    x = d[m]
    return dict(n=int(len(x)), share_n=float(len(x) / len(d)), G_sum_eth=float(x.G.sum()), share_G=float(x.G.sum() / d.G.sum()),
                G_median=float(x.G.median()) if len(x) else None, G_p99=float(x.G.quantile(0.99)) if len(x) else None,
                W_sum=float(x.W.sum()), coinbase_share=float((x.cb > 0).mean()) if len(x) else None)
res["by_flag"] = {k: seg(m, k) for k, m in dict(native_eth_value=d.native_value, v4_leg=d.v4, contract_creation=d.creation,
                                                 none_of_these=~(d.native_value | d.v4 | d.creation | d.flag_native_or_v4_or_curve)).items()}
clean = d[~(d.native_value | d.v4 | d.creation | d.flag_native_or_v4_or_curve)]
res["unflagged_top20"] = clean.sort_values("G", ascending=False).head(20)[["G", "W", "cb", "prio", "profit_token", "n_pools", "n_swaps", "backrun"]].round(6).to_dict("records")
pb = clean[clean.paid_builder_directly]
res["unflagged_and_coinbase_paid"] = dict(n=int(len(pb)), G_sum=float(pb.G.sum()), W_sum=float(pb.W.sum()), g_sum=float(pb.g.sum()),
                                          R_sum=float(pb.R.sum()), G_median=float(pb.G.median()), R_median=float(pb.R.median()),
                                          builder_share_of_gross=float(pb.W.sum() / pb.G.sum()),
                                          per_tx_builder_share_median=float((pb.W / pb.G).median()),
                                          G_p99=float(pb.G.quantile(0.99)), G_max=float(pb.G.max()))
res["note"] = ("Native ETH moved by tx.value or internal calls never appears in logs, so the frozen log-only classifier counts ETH-paid "
               "user swaps (and V4 native-ETH legs) as one-sided 'profit'. Diagnostic only; the frozen classifier is not modified.")
OUT.write_text(json.dumps(res, indent=1, default=str))
print(json.dumps(res, indent=1, default=str)[:7000])
