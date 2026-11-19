# AMEV-1 June 2025 Development Extraction: Report (2026-11-19)

**Authority.** Owner message "AMEV-1 — Authorization: June Development Data Extraction Only".

**Scope.**
* Executed: Q2–Q4 for D (2025-06-02..06-15) only.
* **Not touched:** July, September, Mempool Dumpster / Analytics Hub, or protected Aurum data.
* Billing stays disabled (BigQuery sandbox). **£0 spent.**
* No optimisation or tuning, no frozen definition changed, no profitability claim. No wallet, contract or transaction.

## Answer

> Is the historical data sufficiently complete and economically informative to justify the next research stage?

**The data source is complete. The frozen extraction is not sufficient for incumbent P&L.**

| Aspect | Finding |
|---|---|
| **Coverage and fields** | Complete: 14 of 14 days, every required column present, ETH/USD 4,032 of 4,032 five-minute buckets |
| **Observed payments are reliable and informative** | Builder-paying searcher contracts paid **358 ETH to block builders + 26 ETH priority + 40 ETH base gas in 14 days** (about **$66k per day** to builders at the window's mean ETH/USD of $2,589). Activity is concentrated in a few contracts and builders |
| **Gross and net profit are NOT reliably reconstructable from logs** | The frozen classifier (C4, token Transfer logs only) produced an implausible total of **391,347 ETH gross in 14 days (about $1.0B)**. Native ETH never appears in logs: transaction value, internal ETH calls and WETH unwrap/wrap. So ETH-paid user swaps and native-ETH legs look like one-sided "profit" |
| **Consequence** | The incumbent-margin and entrant-model figures computed under the frozen definitions are **invalid and are not reported as findings** (§4, §7). This is a **defect in a frozen definition**. Per Aurum practice it is reported, not silently fixed; a versioned correction needs owner approval (§8) |

## 1. Execution record (all attempts preserved in `bq/`)

| Attempt | What happened | Billed (notional, sandbox) |
|---|---|---|
| 1 | Q2 fresh dry run 47.05 GB > approved 46.70 GB → **stopped before submission** | 0 |
| 2 | Owner set the Q2 cap = fresh estimate (47,048,680,598). The table grew again before the run → **stopped before submission** | 0 |
| 3 | Q2 **ran** (fresh estimate 46.67 GB ≤ cap): **517,560 rows**, 46,665,826,304 bytes billed. Q3 was **rejected by BigQuery** (bytesBilledLimitExceeded: per-table MB rounding needed 2,213,543,936 > cap 2,213,277,928) | 46.67 GB |
| Q3/Q4 a | Owner allowed MB rounding. The token had expired (401) → stopped before submission | 0 |
| Q3/Q4 b | Fresh Q3 estimate drifted above its cap → stopped | 0 |
| Q3/Q4 c | Fresh Q4 estimate drifted (+1.1%) → stopped | 0 |
| Q3/Q4 d | Owner policy: cap = fresh dry run × 1.05, ceilings 2.5 GB / 21 GB. **Q3 ran** (17,095 rows, 1.69 GB billed, cap 2.32 GB). **Q4 ran** (4,032 rows, 18.45 GB billed, cap 20.11 GB) | 20.14 GB |
| **Total** | All inside the free tier (1 TiB per month); sandbox, no billing account | **66.8 GB ≈ 0.061 TiB; £0** |

* No job was ever resubmitted to get around a cap: job ids were deterministic.
* The token was re-entered by the owner through the secure form.
* The owner's account email and project ID were redacted from committed logs.

## 2. Row counts and output sizes

| Query | Rows | BigQuery result size | Raw file (zstd parquet, outside the repo) | SHA-256 |
|---|---|---|---|---|
| Q2 candidates | 517,560 | 1.69 GB | 174.0 MB `q2_candidates_D.parquet` | `ad8c4a87…3280c` |
| Q3 reverted | 17,095 | 2.3 MB | 0.6 MB `q3_reverted_D.parquet` | `48c7c149…dcdd26` |
| Q4 ETH/USD | 4,032 | 1.4 MB | 0.2 MB `q4_ethusd_D.parquet` | `6dabe9b0…779919` |

Raw files are in `/home/user/aurum_data/amev/june/`. SQL, execution metadata, timestamps, byte counts and caps are in
`bq/exec_june.json`, `bq/exec_june_q3q4.json` and the approved-cap files.

## 3. Data quality and missingness

| Check | Result |
|---|---|
| Days present (Q2) | 14 / 14 |
| ETH/USD buckets | 4,032 / 4,032. Range $2,397–$2,874; mean $2,589 |
| Q2 nulls | `to_address` 0.28% (contract-creation transactions swapping in a constructor, 28 of them in the classified set); all other used fields 0% |
| Q2 receipt_status | 100% success (reverted transactions emit no logs; they are counted separately in Q3) |
| Candidate rows with a Uniswap V4 leg / Curve leg / native ETH value | 23.4% / 7.3% / 29.2% |
| Rows carrying a coinbase payment | 9.2% (47,844) |

**Not in the data:**
* native-ETH internal transfers (not in Q2);
* pending-time visibility;
* losing bids and bundles;
* latency;
* private flow;
* off-chain payments;
* builder identity where it differs from the fee recipient.

## 4. June opportunity reconstruction under the frozen classifier (INVALID for P&L)

Frozen C4 rule: the net Transfer-log change of {tx.from, tx.to} is positive in exactly one token and negative in none.

| | Count |
|---|---|
| Multi-pool swap transactions | 517,560 |
| "Cyclic arbitrage", any profit token | 95,255 |
| …with profit in WETH / USDC / USDT / DAI | 77,403 (WETH 60,046; USDT 8,608; USDC 8,316; DAI 433) |
| …of which "back-run" (preceding tx at index − 1 by another sender sharing a pool) | 21,029 |
| Other profit tokens (excluded from primary) | 17,852 (18.7%) |

### Why these are not valid opportunities (`bq/june_diagnostic.json`)

| Subset of classified rows | Share of rows | Share of "gross" |
|---|---|---|
| Native ETH `tx.value` > 0 | 53% | 51% |
| Uniswap V4 leg (native-ETH pools) | 27% | 47% |
| None of these flags | 31% | 11% |

* **Unflagged rows are still implausible.** Gross p99 is about 2 ETH, but there is a run of near-identical **565–731 ETH**
  "profits" with tiny builder payments.
* **One identified leak:** WETH **unwraps** (`Withdrawal` events, which are not `Transfer`s). The 1,242.9 ETH case nets
  to **0.0012 ETH** once its unwrap is counted.
* **Unexplained leak:** the 565–731 ETH run shows no unwrap, so funds move through addresses or internal calls outside
  the frozen accounting. Resolving it needs traces (internal value transfers) and profit-receiver identification.

The medians (gross about 0.0018 ETH, net about 0.00016 ETH per transaction) may mostly reflect genuine small arbitrages,
but they are **unvalidated**.

## 5. Observed builder payments and gas (classification-independent; label O; `bq/june_observed_payments.json`)

**All 517,560 multi-pool swap transactions:**
* coinbase transfers 568.3 ETH;
* priority fees 844.3 ETH (most of it ordinary users' tips);
* base-fee gas 433.3 ETH.

**Builder-paying contracts** (≥ 50% of their transactions carry a coinbase transfer, ≥ 20 transactions in D):

| | ETH | USD at $2,589 |
|---|---|---|
| Contracts / transactions | 132 / 45,515 | — |
| Coinbase transfers to builders | **358.4** | about $928k |
| Priority fees | 26.0 | about $67k |
| Base-fee gas | 40.3 | about $104k |
| Per day: builder payments / gas | **25.6 / 2.9** | about $66k / $7.5k |
| Per transaction: coinbase median / p90; gas median | 0.00029 / 0.0060; 0.00042 | — |

**Concentration:**
* top 5 contracts = 47% of their builder payments;
* top 3 fee recipients (builders) = 79% of all coinbase payments;
* 820 distinct fee recipients appear.

**Reading.** These are payments that searchers chose to make. Each winning searcher's gross must at least cover its own
payment. **Their net margin is not measured** (§4).

## 6. Failed-attempt costs (observed landed reverts; Q3)

| Population | Landed reverts | Gas | Note |
|---|---|---|---|
| Builder-paying contracts | **717** | **0.34 ETH** | 0.016 reverts per success; revert gas = 0.85% of their success gas |
| The frozen classifier's contract set | 111,836 | 78.3 ETH | Includes user-facing routers misclassified in §4. Not a valid searcher figure |

**Lost bundles cost nothing on-chain and are invisible.** These figures cover landed failures only.

## 7. Hypothetical entrant-model estimates (label B): NOT VALID

* `bq/june_report.json` → `B_hypothetical_entrant` contains the entrant model evaluated exactly as frozen (C5–C6, all
  cells and cost lines). It inherits the invalid gross from §4. For example, the "optimistic" cell gives about
  27,923 ETH per day, which is absurd.
* **These numbers are retained for audit only.** They are not estimates of anything and must not be used.
* The operating-cost lines barely matter at that scale. That too shows the figures are dominated by misclassified gross.

## 8. Recommendation for the next stage (each step needs separate authorisation)

1. **Classifier v2.** The frozen C4 stays untouched as v1. A new, versioned, frozen classifier using only information
   in D. Five changes:
   * add native-ETH flows: `tx.value` and internal value transfers from `traces` to and from the searcher addresses;
   * count WETH `Deposit` / `Withdrawal` for those addresses;
   * identify the profit receiver: the address that funds the coinbase payment or receives the net gain, not only
     tx.from and tx.to;
   * require a coinbase or priority payment, or a known searcher-contract pattern;
   * apply a plausibility screen: gross vs payment ratio, and a flash-loan in/out match.
2. **Corrected D-only extraction (Q2b).** Add the traces columns `from_address`, `to_address`, `value` for candidate
   transactions. Traces are already scanned in Q2; a fresh dry run is needed first. Expected to stay inside the free
   tier.
3. **Validation before any V or O use.** Hand-check a seeded random sample of about 50 classified transactions in D
   against their full on-chain flows, and report the false-positive rate. Only a classifier that passes may be frozen
   for V and O.
4. July, September and Mempool Dumpster stay **closed** until steps 1–3 are approved and complete.

**Profitability.** None is claimed. The observed fact is that a concentrated set of searchers paid builders about
25.6 ETH per day. Whether any margin remains for a new entrant is **still unmeasured**.
