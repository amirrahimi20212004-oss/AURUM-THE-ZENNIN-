"""AMEV-1 June: classification-independent OBSERVED quantities (builder payments, gas, landed reverts, concentration).
Offline. Writes june_observed_payments.json (write-once)."""
import json
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
OUT = HERE / "june_observed_payments.json"
if OUT.exists():
    raise SystemExit("REFUSED: exists")
R = Path("/home/user/aurum_data/amev/june")
q2 = pd.read_parquet(R / "q2_candidates_D.parquet", columns=["transaction_hash", "block_ts", "to_address", "fee_recipient", "receipt_gas_used",
                                                             "receipt_effective_gas_price", "base_fee_per_gas", "coinbase_wei"])
for c in ("receipt_gas_used", "receipt_effective_gas_price", "base_fee_per_gas", "coinbase_wei"):
    q2[c] = pd.to_numeric(q2[c], errors="coerce")
q2["day"] = pd.to_datetime(q2.block_ts.astype(float), unit="s", utc=True).dt.date.astype(str)
q2["cb"] = q2.coinbase_wei / 1e18
q2["prio"] = (q2.receipt_effective_gas_price - q2.base_fee_per_gas).clip(lower=0) * q2.receipt_gas_used / 1e18
q2["gas"] = q2.base_fee_per_gas * q2.receipt_gas_used / 1e18
q2["to"] = q2.to_address.str.lower()
fx = pd.read_parquet(R / "q4_ethusd_D.parquet")
fx["ethusd"] = fx.data.map(lambda d: 1e12 * 2 ** 192 / int(d[2:][128:192], 16) ** 2)
eth_usd_mean = float(fx.ethusd.mean())
per_c = q2.groupby("to").agg(n=("cb", "size"), cb_share=("cb", lambda s: float((s > 0).mean())), cb=("cb", "sum"))
builder_paying = set(per_c[(per_c.cb_share >= 0.5) & (per_c.n >= 20)].index)
bp = q2[q2.to.isin(builder_paying)]
q3 = pd.read_parquet(R / "q3_reverted_D.parquet")
q3["to"] = q3.to_address.str.lower()
q3["n_reverted"] = pd.to_numeric(q3.n_reverted); q3["cost"] = pd.to_numeric(q3.gas_cost_wei) / 1e18
rv = q3[q3.to.isin(builder_paying)]
res = dict(
    all_multi_pool_swap_txs=dict(n=int(len(q2)), coinbase_eth=float(q2.cb.sum()), priority_eth=float(q2.prio.sum()), base_gas_eth=float(q2.gas.sum()),
                                 coinbase_paying_txs=int((q2.cb > 0).sum())),
    builder_paying_contracts=dict(definition=">= 50% of a contract's multi-pool swap txs carry a coinbase transfer, >= 20 txs in D",
                                  contracts=int(len(builder_paying)), txs=int(len(bp)), coinbase_eth=float(bp.cb.sum()), priority_eth=float(bp.prio.sum()),
                                  base_gas_eth=float(bp.gas.sum()),
                                  per_tx=dict(coinbase_median_eth=float(bp.cb.median()), coinbase_p90_eth=float(bp.cb.quantile(0.9)),
                                              gas_median_eth=float(bp.gas.median())),
                                  per_day_eth=dict(coinbase=float(bp.groupby("day").cb.sum().mean()), base_gas=float(bp.groupby("day").gas.sum().mean())),
                                  top5_share_of_coinbase=float(bp.groupby("to").cb.sum().sort_values(ascending=False).iloc[:5].sum() / bp.cb.sum()),
                                  landed_reverts=dict(n=int(rv.n_reverted.sum()), gas_cost_eth=float(rv.cost.sum()),
                                                      reverts_per_success=float(rv.n_reverted.sum() / max(1, len(bp))),
                                                      revert_gas_share_of_success_gas=float(rv.cost.sum() / bp.gas.sum()))),
    fee_recipients=dict(distinct=int(q2.fee_recipient.nunique()),
                        top3_share_of_coinbase=float(q2.groupby("fee_recipient").cb.sum().sort_values(ascending=False).iloc[:3].sum() / q2.cb.sum())),
    eth_usd_window_mean=eth_usd_mean,
    note="Observed directly (O): payments to block fee recipients and gas paid. Independent of the arbitrage classifier.")
OUT.write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
