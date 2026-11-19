# AMEV-1: Ethereum MEV Profitability, Research Design (DESIGN ONLY; 2026-11-19)

**Authority.** Owner message "PROJECT AMEV-1 — ETHEREUM MEV PROFITABILITY RESEARCH".

**Safety and spending.**
* All work is read-only, offline or simulation-only.
* No wallet, key, ETH, contract, transaction submission, live or paper trading.
* No paid API or data. No protected Aurum data. No frozen Aurum experiment touched.

**Status.** No market data exists in this environment (Phase 0 audit), so **no outcome has been measured.** Three
primary hypotheses are frozen below, before any data.

## 0. Answer to the central question (now)

> Can Aurum identify and capture genuine Ethereum MEV opportunities with positive expected net profitability after
> execution costs and competition?

**Unknown, and not measurable today.** No Ethereum data path is open (`AMEV1_PHASE0_INFRASTRUCTURE_AUDIT.md`).

**The prior is low.** Measurement studies describe these markets as highly concentrated:
* a few searchers capture most value;
* some builders run integrated searchers;
* exclusively integrated searchers can share most of their revenue with builders.

A new entrant without latency, exclusive order flow or builder integration should expect to win only contests in which
it out-pays an incumbent. That would leave little or no net profit.

**The design is built to test this cheaply and decisively** before any realistic-execution work:
* one necessity screen per mechanism;
* an "outbid upper bound" that is optimistic for the entrant by construction.

If even the optimistic bound cannot cover operating costs, the strategy is NO-GO without further spending.

## 1. Infrastructure audit and 2. data availability and cost (summary)

See `AMEV1_PHASE0_INFRASTRUCTURE_AUDIT.md`.

* **Available.** No Ethereum code, node, data or library. The container has about 27 GB of disk.
* **New in this design.** An offline, exact Uniswap-V2 arithmetic and arbitrage core (`amev_sim/`, 13 tests,
  including the seven Uniswap v2-core reference vectors).
* **Free but blocked** by the environment allowlist:
  * public RPCs;
  * Flashbots relay data APIs;
  * Flashbots Mempool Dumpster (public mempool archive, CC-0);
  * Etherscan free tier;
  * MEV classification sites.
* **Metered:** BigQuery public `crypto_ethereum` (1 TiB per month free, then $6.25 per TiB; needs a billing
  project). Provider archive RPC (free tiers with limits; paid above).
* **Unobservable:** private order flow, builder-exclusive flow, searchers' off-chain payments to builders.

## 3. Strategy specifications (three separate mechanisms)

**Common definitions.**

| Term | Definition |
|---|---|
| Token amounts | Exact integers |
| Valuation | Profits valued in ETH at the block of inclusion: WETH directly; other tokens via the same block's deepest WETH pool mid price |
| Gas cost | gas_used × base_fee |
| **Builder payment W** | Coinbase transfer to the block's fee recipient + priority_fee × gas_used |
| **ε (entrant outbid margin)** | 0.1 gwei × gas_used + 1% of W (a priori; frozen) |

### A. DEX arbitrage (atomic, DEX ↔ DEX)

| Item | Specification |
|---|---|
| Mechanism | The same token pair trades at different prices in different pools (Uniswap V2/V3, Sushi, Curve, …). One transaction that buys in the cheap pool and sells in the dear one, atomically, captures the difference |
| Opportunity | At a state S (block boundary or intra-block position): a cycle X → … → X over ≥ 2 pools whose exact-arithmetic gross (after LP fees and slippage) is > 0 at its optimal size (`amev_sim/arb.py` for V2; EVM simulation for V3 / Curve) |
| Costs | Gas; builder payment W (competitive); flash-loan fee if used (Uniswap flash swaps: the pool fee; Balancer / Aave: their fee); token transfer taxes; failure (reverts are free under bundle revert protection, paid in the public mempool) |
| Execution probability | Won only if W_entrant > every competing bid for the same state and the bundle reaches the builder before its cutoff |
| Competition | First-price auction among searchers via builders. Incumbents' winning bids are **observable after the fact** on-chain |
| Net | gross − gas − W − fees, accounting for every failed or lost attempt |

### B. Back-running

| Item | Specification |
|---|---|
| Mechanism | A user swap V moves pool P's price away from other pools. A transaction placed **immediately after V** in the same block arbitrages P back. Requires seeing V before inclusion: public mempool, or an order-flow auction such as MEV-Share |
| Survival tests | (i) After V, does a profitable cycle exist (exact pool math at the post-V state)? (ii) Does the arbitrage restore the discrepancy? (iii) Does gross exceed gas + W + fees? (iv) Atomic bundle [V, backrun] feasibility: the bundle must include V unchanged. Bundles are all-or-nothing, so the back-run fails safely if V is not included |
| Observability | V counts as **publicly visible** only if it appears in Mempool Dumpster with a first-seen time before its inclusion slot's start. Otherwise it is private order flow (unobservable) and excluded |
| Competition | As in A. Order-flow auctions return part of the value to the user, which reduces the searcher's share |

### C. Sandwich economics (historical measurement only)

| Item | Specification |
|---|---|
| Mechanism | A searcher sees a pending swap V with slippage tolerance. It buys before V (pushing the price up), lets V execute at the worse price, then sells after V. The victim's loss is the searcher's gross |
| Scope boundary (binding) | Aurum will **measure realised historical sandwiches only**, from on-chain ordering. It will **not** build tools that size, optimise or execute a front-run against another user's pending transaction, and it will never deploy one. The owner prohibited live sandwiching. The activity harms users directly, its legal and regulatory treatment is unsettled, and it conflicts with Aurum's safety rules. **This mechanism is NO-GO for any deployment regardless of measured economics** |
| Detection (ex post) | Same block; transactions F, V, B with F < V < B in block order; F and B share a sender or contract S, and V's sender ≠ S; F and V swap the same direction in the same pool, B swaps back; S's net change in the start token > 0 |
| Measured | Gross (S's token gain); gas of F and B; W (coinbase + priority); realised net; reverted or failed attempts visible on-chain; the victim's execution shortfall versus its no-front-run counterfactual (reconstructed by exact pool math = R label) |
| Video | No video or transcript exists in the repository. The mechanism above is the standard description. If the owner wants a specific claim checked, the transcript is needed |

## 4. Historical testing feasibility (Phase 2) and the evidence labels

**Rule.** Every record carries exactly one of these labels. Results are never pooled across labels without saying so.

| Label | Meaning | Examples |
|---|---|---|
| **O: Observable historical** | Recorded on-chain or in a public archive | Blocks, tx order, receipts, logs, traces, base fee, coinbase payments, relay-delivered payloads; Mempool Dumpster first-seen times (incomplete) |
| **R: Reconstructed hypothetical** | Computed by Aurum from O | Pool state at a position; the optimal cycle and its gross; victim counterfactuals |
| **X: Actual historical execution opportunity** | An R-opportunity that an incumbent **did capture** (an O transaction exploits it) | Arbitrage and back-run transactions seen on-chain |
| **P: Unobservable private flow** | Exists but is not visible | Private-RPC transactions, exclusive builder flow, off-chain builder–searcher payments |
| **B: Assumed builder ordering and competition** | A modelling assumption | Would the builder have included our bundle; what the incumbent would have bid had we competed |

**Feasibility by strategy.**

| Strategy | Feasibility |
|---|---|
| A | **Feasible** with O + R. Captured arbitrages (X) give empirical competitor bids. Uncaptured R-opportunities are suspect: often unprofitable after gas, or stale state |
| B | **Feasible only from the Mempool Dumpster start date (about 2023)**, and only for publicly visible victims. Before that, visibility is P |
| C | **Measurement feasible** (O + R). No entrant simulation is done (scope boundary) |

**What historical data cannot provide:**
* whether Aurum's bundle would have been seen in time;
* the incumbent's reaction to competition;
* private payments.

**Every entrant result is therefore an upper bound.**

## 5. Simulation architecture

```
ingest (O)   : blocks, txs (position, gas, effective price), receipts, logs (V2 Sync/Swap, V3 Swap/Mint/Burn, ERC20 Transfer),
               traces (coinbase transfers), relay payloads, Mempool Dumpster first-seen times
state (R)    : pool reserves at block boundaries and at intra-block positions (V2 from Sync; V3 from events or archive eth_call)
detect       : A: cycle search over the pool graph; B: price-moving public swaps + same-block arbitrage after them;
               C: F < V < B pattern
classify (X) : match each R-opportunity to the O transaction that captured it (same pools, same block, after state)
simulate     : V2 exact (amev_sim); V3 / Curve / multi-hop via EVM fork (revm or anvil) at the block state (needs archive)
compete (B)  : entrant must pay > incumbent's W + eps; latency and cutoff scenarios; incumbent-response scenarios
cost         : amev_sim/costs.py (net_success, expected_net, outbid_upper_bound, stressed)
ledger       : every candidate incl. lost, unprofitable, reverted and failed simulations; label O/R/X/P/B per field
statistics   : day-block bootstrap; validation / out-of-sample windows; programme-wide alpha
```

## 6. Realistic execution-cost model (`amev_sim/costs.py`)

* **Net if won** = gross (after LP fees and slippage, exact) − gas_used × (base_fee + priority_fee) − coinbase payment
  − flash-loan fee − token taxes.
* **Expected net** = p_win · net_success − p_landed_revert · gas_revert · (base_fee + priority_fee).
  * Bundles with revert protection: p_landed_revert ≈ 0.
  * Public mempool: > 0, and a public arbitrage is itself front-runnable.
* **Entrant bound** for a captured opportunity: U = gross_entrant − (W_incumbent + ε) − gas_used × base_fee. This is
  optimistic: it assumes the incumbent does not raise its bid, the entrant detects in time, and builders rank by
  payment.
* **Off-chain payments.** Where the incumbent pays the builder off-chain (integrated builder–searchers), W is
  understated and U is **overstated**. That is conservative for a NO-GO and liberal for a GO, and is reported.
* **Stress grid** (frozen):
  * base fee × {1, 2, 3};
  * incumbent bid × {1.00, 1.10, 1.25} (the entrant must beat an incumbent who would have paid more);
  * ε × {1, 2};
  * an operating-latency loss: drop the 50% / 75% of opportunities with the smallest gross-to-gas margin.

## 7. Profitability and minimum viable capital methodology

**Metrics** (all per window, and per stress cell):
* candidates;
* successful and failed simulations;
* net per opportunity (mean, median, distribution);
* **net per day**;
* capital;
* return on deployed capital (ROC);
* maximum drawdown of cumulative daily net (`max_drawdown`).

**Capital.**

| Execution style | Capital |
|---|---|
| Atomic with flash swaps / loans (A, B) | Gas buffer (the 99th percentile of daily gas spend at 3× base fee × 30 days) + contract deployment gas + operating infrastructure. Trade inventory is not needed |
| Inventory-based | Per-pair inventory = the 95th percentile of optimal trade size |

* ROC = annualised net / capital. With flash loans, ROC is dominated by infrastructure cost, so **net per day vs
  operating cost** is the binding metric.
* **Minimum viable daily threshold M** (frozen placeholder; the owner may revise **before** execution):
  **M = 0.03 ETH per day**. It stands for a low-latency node or provider, a server and monitoring. It is not
  derived from data.

## 8. Data gaps and limitations

1. **Private order flow** (P) is invisible. Back-run and sandwich populations cover public flow only.
2. **Off-chain builder–searcher payments** bias W downward, so entrant bounds are optimistic.
3. **Mempool Dumpster** is incomplete and starts in about 2023. "First seen" depends on its observers' locations.
4. **Counterfactual inclusion** of an entrant bundle and the incumbent's reaction are assumptions (B).
5. **Latency** cannot be measured historically. It is treated as a scenario.
6. **V3 / Curve exactness** needs EVM simulation on archive state. That is not available here.
7. **No data at all** is reachable in this environment until the owner opens a path.
8. **Market structure drifts** (builder concentration, protocol upgrades, order-flow auctions). Results are
   window-specific.
9. **Legal and regulatory review** would be required before anything beyond research. Sandwiching is excluded
   outright.

## 9. Frozen primary hypotheses (one per strategy; frozen 2026-11-19 before any data)

**Windows.** All windows are post-Pectra (May 2025) mainnet and disjoint:

| Window | Dates | Use |
|---|---|---|
| D (development) | 2025-06-02 → 2025-06-15 | Classifier building and debugging; outcome-exposed |
| V (validation) | 2025-07-01 → 2025-07-30 | — |
| O (out-of-sample) | 2025-09-01 → 2025-09-30 | — |

**Unit and statistic.**
* Unit: block-day (UTC).
* Daily statistic: S_day = Σ over opportunities of max(U_i, 0) under the base stress cell (incumbent bid × 1.0, base
  fee × 1, ε × 1).

**Decision rules** (identical for each hypothesis). The interval is a one-sided 95% day-block-bootstrap interval for
mean S_day, with 10,000 resamples. The GO bound is evaluated at the programme-wide α below.

| Verdict | Condition |
|---|---|
| **NO-GO** | Upper bound of mean S_day < M in **V** |
| **PROCEED_TO_REALISTIC_EXECUTION** | Lower bound > M in V **and** in O, with the same sign under the incumbent-bid × 1.10 stress |
| **INCONCLUSIVE** | Otherwise |

The rules are applied separately to each hypothesis:

| ID | Population | Statistic |
|---|---|---|
| **H-AMEV-A** | Atomic DEX–DEX arbitrage transactions captured on-chain (≥ 2 swaps on ≥ 2 distinct pools; cycle start token = end token; positive net for the sender or contract; excluding transactions classified as back-runs or sandwich legs) | S_day as above |
| **H-AMEV-B** | Back-runs: atomic arbitrages placed directly after a **publicly visible** (Mempool Dumpster, first seen before the slot start) DEX swap that moved a pool the arbitrage uses, in the same block | S_day as above. Context: count of public price-moving swaps with no same-block back-run |
| **H-AMEV-C** (measurement only) | Detected sandwiches (§3C) | Realised incumbent net margin = Σ(gross − gas − W) / Σ gross, and S_day for information. **No deployment regardless of result** |

**Multiple testing.**
* Holm across H-AMEV-A and H-AMEV-B. H-AMEV-C is descriptive.
* **Programme-wide:** a GO bound must hold at α_prog = 0.05 / (K + 1), with K = the number of Aurum registry rows that
  are completed tests at execution freeze (72 at the time of writing).

**Complete accounting.** Every candidate is retained, including lost, unprofitable, reverted and failed ones.
Reverted on-chain arbitrage attempts are counted as incumbent costs.

**No profitability claim is permitted from these screens.** A PROCEED verdict only licenses a realistic-execution study
(§10, step 2). That study needs separate approval.

## 10. Recommended first experiment

**AMEV-A0/B0, "incumbent margin and entrant-bound screen":** observable data only, read-only, offline analysis.

1. **Data access (owner decision; one of):**
   * (a) a BigQuery billing project. Dry runs estimate scan size free before any query; the three windows of logs,
     transactions and traces are expected near or above the 1 TiB per month free tier, and an exact estimate comes
     from the dry run.
   * (b) allowlisting a public RPC plus `boost-relay.flashbots.net` and `mempool-dumpster.flashbots.net` (free, slow,
     no traces). Coinbase transfers would then be inferred from fee-recipient balance changes, which is less exact.
2. **Build and freeze** the classifiers (A, B, C) on window D only, with the synthetic and labelled tests.
3. **Run once** on V and O. Report the frozen statistics, all metrics in §7 and the stress grid.
4. **Decide.**
   * NO-GO ⇒ close the strategy.
   * PROCEED ⇒ a separate proposal for realistic execution: EVM-exact simulation on archive state, latency and
     competition models. Data cost would be quoted first.

**Why this first.** It is the cheapest decisive test. If incumbents' margins after builder payments are near zero, no
latency or engineering investment can make an equally positioned entrant profitable.

## 11. GO / NO-GO

| Item | Verdict |
|---|---|
| AMEV-A0/B0 screen | **GO**, conditional on the owner opening one free or near-free data path. No outcome analysis until then |
| Any live, paper or on-chain activity (wallet, contract, bundle or transaction submission) | **NO-GO**; not requested and not permitted |
| Sandwich strategy | **NO-GO** for any deployment in all circumstances. Historical measurement is optional and lowest priority |
| Profitability claim | **None.** No strategy may be called profitable before passing realistic execution testing |

## Sources

* [Measuring CEX-DEX Extracted Value and Searcher Profitability (arXiv 2507.13023; AFT 2025)](https://arxiv.org/html/2507.13023v2): concentration; exclusive searchers share most revenue with builders
* [Empirical Analysis of Cross Domain CEX <> DEX Arbitrage on Ethereum (ethresear.ch)](https://ethresear.ch/t/empirical-analysis-of-cross-domain-cex-dex-arbitrage-on-ethereum/17620)
* [Non-Atomic Arbitrage in Decentralized Finance (arXiv 2401.01622)](https://arxiv.org/pdf/2401.01622.pdf)
* [Ethereum PBS market study (IACR ePrint 2023/760)](https://eprint.iacr.org/2023/760.pdf)
* [MEV in Binance Builder (arXiv 2602.15395)](https://arxiv.org/html/2602.15395v1): builder capture on BSC
* [searcher_database (GitHub)](https://github.com/winnsterx/searcher_database): bribe measurement methodology
* Mempool and pricing sources: see the Phase 0 audit
