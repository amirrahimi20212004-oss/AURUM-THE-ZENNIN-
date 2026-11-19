# AMEV-1 Phase 0: Infrastructure and Data Audit (2026-11-19)

**Authority.** Owner message "PROJECT AMEV-1 — ETHEREUM MEV PROFITABILITY RESEARCH".

**Scope of work.** Read-only inspection of the repository, the Python environment and network reachability, plus
public web documentation.

**Not done.**
* Nothing was purchased.
* No wallet, key, contract, transaction or paid API was touched.
* No protected Aurum dataset was read.

## 1. What Aurum already has

| Item | Finding |
|---|---|
| Ethereum / EVM code | **None.** A repository-wide search for ethereum, web3, uniswap, mempool, flashbots, solidity and evm found nothing |
| Architecture scope | Aurum's Version-1 architecture explicitly excludes crypto ("Forex, Metals, Indices — no stocks/options/crypto/live broker execution", `README.md`). AMEV-1 is therefore a **new research programme outside the production architecture**. It lives in `research/amev/` and touches no app or package code |
| Python libraries | `web3`, `eth_abi`, `eth_utils`, `rlp`, `hexbytes`, `websockets`: **not installed** (installable free from PyPI if needed). Present: `pyarrow`, `requests`, `aiohttp`, `numpy`, `pandas`, `scipy` |
| EVM tooling | No geth / erigon / reth / anvil / foundry. Node 22 and npm are present |
| Compute / storage | 4 CPUs, 15 GB RAM, **about 27 GB free disk**. An Ethereum archive node needs multiple TB of NVMe, so **self-hosting a node is impossible in this container** |
| Reusable Aurum assets | The research method: preregistration, freeze records, write-once outputs, the registry, programme-wide α. No market-data code is reusable |

## 2. Connectivity (probed 2026-11-19 with read-only requests)

| Endpoint | Purpose | Result |
|---|---|---|
| ethereum-rpc.publicnode.com, eth.llamarpc.com | Public JSON-RPC | **Blocked** by this environment's allowlist |
| boost-relay.flashbots.net (data API) | Relay bid traces / delivered payloads | **Blocked** |
| mempool-dumpster.flashbots.net | Public mempool archive | **Blocked** |
| api.etherscan.io | Explorer API | **Blocked** |
| data.zeromev.org | MEV classification | **Blocked** |
| bigquery.googleapis.com | Public `crypto_ethereum` dataset | Reachable, but **no Google Cloud credentials or project** (`gcloud auth list`: none) |

The environment's network policy is "limited". Its allowlist holds only the market-data and academic hosts used by
earlier Aurum work. **No Ethereum data source is currently reachable.** Opening any of them is an owner decision: an
environment allowlist change. No change has been requested.

## 3. Capability matrix

| Capability | Available now | External source | Cost (indicative; verify before approval) |
|---|---|---|---|
| Ethereum node / RPC | No | Public RPCs (free, rate-limited, no SLA); provider RPCs (Alchemy, Infura, QuickNode and similar; free tiers with limits, paid tiers above) | Free tier possible. Paid tiers are monthly subscriptions; **owner approval required** |
| Historical blocks / txs / receipts / logs | No | Provider RPC (`eth_getBlockByNumber`, `eth_getLogs`); BigQuery `bigquery-public-data.crypto_ethereum` | BigQuery on-demand: **first 1 TiB per month free, then $6.25 per TiB scanned** (Google pricing page). Needs a GCP project with billing; dry runs (free) give exact scan size |
| Historical state at block boundaries (pool reserves, V3 ticks) | No | **Archive** RPC (`eth_call` at block N), or reconstruction from Sync / Swap / Mint / Burn logs | Archive access is often a paid or limited tier; log reconstruction is cheaper |
| Traces (internal calls, coinbase transfers) | No | Archive RPC with `debug_trace` / `trace_*`; BigQuery `traces` | Heavy; trace calls are usually paid-tier |
| Pending tx / mempool, live | No | WebSocket RPC subscription | Not needed (no live work) |
| **Historical public mempool** | No | **Flashbots Mempool Dumpster**: free, CC-0, daily Parquet/CSV with first-seen times and source logs; also mirrored on BigQuery and Dune. About 1–2M unique transactions per day. Coverage start date to verify (believed August 2023). **It is not exhaustive**: an independent analysis found landed transactions missing from it | Free download; BigQuery scans billed as above |
| Builder / relay data | No | MEV-Boost relay data APIs (`proposer_payload_delivered`, `builder_blocks_received`; free, public, per relay) | Free |
| Gas / priority fee history | No | Block headers (base fee), receipts (effective gas price), BigQuery | Included in the above |
| Uniswap V2/V3 decoding | No | ABIs are public. Decoding needs `eth_abi` (free) | Free |
| Swap simulation | **Partial (built here):** exact Uniswap-V2 integer arithmetic and two-pool arbitrage (`amev_sim/`, offline) | Bit-exact V3 and multi-hop simulation needs an EVM (revm / anvil fork) plus archive state | Tools free; archive state access as above |
| MEV classification datasets | No | EigenPhi, ZeroMEV, libMEV, Dune community tables, academic datasets | Mostly free to view. API terms vary; verify |
| Historical transaction ordering | No | Block bodies (on-chain order is observable after the fact) | Included |
| Private order flow | **Unobservable** | Not available publicly (private RPCs, order-flow auctions, builder-exclusive flow) | — |

## 4. Implications

1. **Nothing can be measured today.** The first experiment needs one data path to be opened:
   * **(a)** allowlist a public RPC plus the Flashbots data hosts (free; rate limits make month-scale history slow); or
   * **(b)** a GCP project with billing for BigQuery (free to 1 TiB per month, then metered); or
   * **(c)** a provider archive-RPC plan (paid).

   Each is an owner decision.
2. **The disk constraint (about 27 GB)** rules out a local archive node. It favours query-side aggregation (BigQuery)
   or narrow log pulls.
3. **Public mempool history exists only from Flashbots' archive start (about 2023), and incompletely.** Before that,
   whether a transaction was publicly visible cannot be established.

## 5. Sources

* [Mempool Dumpster — a Free Mempool Transaction Archive (Flashbots forum)](https://collective.flashbots.net/t/mempool-dumpster-a-free-mempool-transaction-archive/2401)
* [flashbots/mempool-dumpster (GitHub)](https://github.com/flashbots/mempool-dumpster/)
* [GCP Mempool Dumpster Public Data (Flashbots forum)](https://collective.flashbots.net/t/gcp-mempool-dumpster-public-data/4730)
* [Dune: Flashbots community tables](https://docs.dune.com/data-tables/community/flashbots)
* [BigQuery pricing (Google Cloud)](https://cloud.google.com/bigquery/pricing)
* Completeness caveat: [hackmd analysis](https://hackmd.io/s8dlAhZYQ_2rBY-wSCdI0A) (as summarised by search; to verify)
