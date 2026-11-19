# AMEV-1 BigQuery Access and Dry-Run Cost Report (2026-11-19)

**Authority.** Owner message "AMEV-1 — BIGQUERY DATA ACCESS AND FIRST SCREEN AUTHORIZATION". Spending authorisation:
£0.

**What ran.**
* Only **dry runs**. They validate SQL, report bytes and return the output schema. Nothing executes, nothing is billed.
* Free **metadata reads** (`tables.get`, `tables.list`, `projects.list`).
* **No query was executed and no outcome was seen.**

## Phase A: access

| Item | Finding |
|---|---|
| Project | The owner's **BigQuery sandbox project** (no billing; ID kept out of the repository; passed as `BQ_PROJECT`). A sandbox project cannot be charged. Queries beyond its free limits fail instead |
| Credential | An OAuth access token for `bigquery.googleapis.com`. The owner entered it through the secure form, and the session proxy injects it, so the value never entered code or logs. It is short-lived (about 1 h), so execution later needs a fresh token |
| Permission | `bigquery.jobs.create` in the owner's project (any project owner has it). Running jobs under `bigquery-public-data` itself is denied (verified) |
| Datasets | `bigquery-public-data.crypto_ethereum` (Ethereum-ETL schema) and `bigquery-public-data.goog_blockchain_ethereum_mainnet_us` (Google-managed; adds `receipts`, `decoded_events` and lossless numerics). **All tables in both are views** (definitions last modified 2026-09-01 and 2026-08). The views give **identical byte counts**, so they are consistent with one shared, current underlying dataset |
| Partition pruning | Works on `block_timestamp` for transactions, logs, traces and receipts (for example, logs: 63.3 GB full column vs 0.086 GB for one day). **`blocks` is not partitioned**: every scan reads about 0.2–0.4 GB, which is small |
| Coverage | **Every day of D, V and O (74 days) has non-empty partitions** in transactions, logs and traces. Per-day bytes: transactions 0.024–0.036 GB, logs 0.074–0.148 GB, traces 0.189–0.318 GB |
| Schemas | Saved in `table_metadata.json` (all fields) |

### Fields available

| Need | Field |
|---|---|
| In-block order | `transactions.transaction_index` |
| Gas used | `receipt_gas_used` |
| Price paid | `receipt_effective_gas_price` |
| Base fee | `blocks.base_fee_per_gas` |
| Priority-fee cap | `max_priority_fee_per_gas` |
| Builder payment | Priority fee = (effective − base) × gas, **plus** coinbase transfers: `traces` calls with value to `blocks.miner` (the fee recipient, usually the builder) |
| Success / revert | `receipt_status` |
| DEX events | `logs.topics` / `data`: Uniswap V2 / V3 / V4, Curve, Balancer swaps; ERC-20 Transfer; WETH Deposit / Withdrawal (topic hashes verified with keccak-256, `queries/common.txt`) |

### Not observable

* Pending-time visibility: no mempool in these datasets. Mempool Dumpster needs an Analytics Hub subscription (owner
  step).
* Losing bids and bundles.
* Submission times and latency.
* Bundle membership.
* Private order flow.
* Off-chain builder–searcher payments.
* The builder's identity when it differs from the fee recipient.

## Phase B: dry runs (`dryrun_report.json`; SQL in `queries/`)

Cost figures say what an execution **would** cost on a billed project: $6.25 per TiB on demand. GBP uses an assumed
0.79 £/$.

| Query | Purpose | Tables accessed | Window | Bytes scanned | If billed |
|---|---|---|---|---|---|
| `q2_candidates.sql` | Multi-pool swap transactions + gas + coinbase payment + token flows + preceding same-block swap | crypto_ethereum: logs (×2), transactions, traces, blocks | D 2025-06-02..06-15 | **46.7 GB** | $0.27 (£0.21) |
| | | | V 2025-07-01..07-30 | **108.3 GB** | $0.62 (£0.49) |
| | | | O 2025-09-01..09-30 | **140.7 GB** | $0.80 (£0.63) |
| `q3_reverted.sql` | Landed reverted transactions per contract and day (failed-attempt gas) | transactions, blocks | D / V / O | 2.2 / 4.3 / 4.7 GB | $0.01 / 0.03 / 0.03 |
| `q4_ethusd.sql` | ETH/USD every 5 min from the USDC/WETH 0.05% V3 pool | logs | D / V / O | 18.9 / 45.0 / 62.2 GB | $0.11 / 0.26 / 0.35 |
| **Total (9 queries)** | | | | **433 GB = 0.39 TiB** | **$2.46 if fully billed; $0 within the 1 TiB per month free tier; £0 in the sandbox** |
| `q5_mempool_visibility.sql` | Public-mempool first-seen for back-run victims | Mempool Dumpster linked dataset | — | **Not dry-runnable**: needs an owner-approved Analytics Hub subscription | — |

**Why Q4 is costly for such small output.** Filtering by pool address does not prune the `data` column. A cheaper
variant is to pull V3 Swap events for that address in the same scan as Q2. Optional.

### Expected output sizes (estimates, not measured; dry runs do not return row counts)

| Query | Estimate |
|---|---|
| Q2 | About 30k–80k multi-pool swap txs per day × about 1–2 KB per row (token-flow arrays) ≈ 0.4–2.2 GB for D and 1–5 GB each for V and O. **Run D first and measure** |
| Q3 | About 10⁵ rows, about 10 MB per window |
| Q4 | 288 rows per day: 4k / 9k / 9k rows, under 5 MB each |

Results can be fetched through free paged `tabledata.list`. The container has about 27 GB free disk.

## Dry-run attempts (all preserved)

| Attempt | Outcome | File |
|---|---|---|
| 1 | Q2 SQL error: ambiguous `USING` join. Fixed with explicit `ON` joins; no definition changed | `dryrun_report_attempt1_q2_sql_error.json` |
| 2 | Proxy connection reset. A network retry was added | `dryrun_attempt2_proxy_reset.log` |
| 3 | Complete | `dryrun_report.json` |
