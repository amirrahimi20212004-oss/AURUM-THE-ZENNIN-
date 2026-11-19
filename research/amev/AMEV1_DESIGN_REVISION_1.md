# AMEV-1 Design Revision 1 (before any outcome query; 2026-11-19)

**Authority.** Owner message "AMEV-1 — BIGQUERY DATA ACCESS AND FIRST SCREEN AUTHORIZATION", Phase C.

**Effect.** This revision **amends** `AMEV1_RESEARCH_DESIGN.md` §6–§9 before any outcome exists. No query has been
executed. The superseded text stays in place for audit; where they conflict, this file governs.

**Scope.** Per the owner's restated objective, it covers **DEX arbitrage (H-AMEV-A) and legitimate back-running
(H-AMEV-B)**. Sandwich measurement (H-AMEV-C) is **dropped from the screen**. No query for it was prepared, and the
no-deployment rule is unchanged.

## C1. The operating-cost hurdle (the 0.03 ETH/day placeholder is withdrawn)

**Status.** 0.03 ETH/day is **withdrawn as unjustified**. It was a placeholder with no cost basis. The hurdle is now an
explicit operating-cost model, stated in USD and converted to ETH at the window's on-chain ETH/USD price (Q4). **It is
provisional until the owner agrees the cost lines.**

**Cost lines** (indicative monthly USD; each needs a quote before any live decision):

| Cost line | Low | Base | High | Note |
|---|---|---|---|---|
| Execution node (self-hosted full node, NVMe ≥ 4 TB, close to builders) or premium RPC | 50 | 350 | 1,200 | Latency-competitive searching needs a self-hosted or colocated node; a shared RPC is slower |
| Searcher server / monitoring / alerting | 20 | 100 | 300 | — |
| Historical data / simulation infrastructure (archive access for EVM-exact simulation) | 0 | 50 | 500 | — |
| One-off: contract deployment gas, amortised over 12 months | 5 | 10 | 25 | Not incurred now (deployment prohibited) |
| **Total per month** | **75** | **510** | **2,025** | — |
| **Per day** | **$2.5** | **$17** | **$67.5** | — |

**Excluded and reported separately:** engineering and research time (owner decision), capital opportunity cost (small
for flash-swap strategies), legal review.

**Scale.** At mid-2025 ETH prices of roughly $2,500–4,500 (the exact window prices come from Q4), the base line is about
**0.004–0.007 ETH per day**. The withdrawn 0.03 ETH/day sat near or above the *high* line.

**Rule.** Every decision is computed at all three cost lines. **The base line is primary** unless the owner fixes
another before execution.

## C2. Research windows (verified)

* **Protocol regime.**
  * Fusaka activated 2025-12-03 (epoch 411392, Ethereum Foundation announcement).
  * Pectra activated in May 2025 (the 7 May date is from background knowledge, still to be confirmed against the
    Ethereum Foundation blog).
  * So **D (2025-06-02..06-15), V (2025-07-01..07-30) and O (2025-09-01..09-30) all lie in one regime, post-Pectra and
    pre-Fusaka.**
* **Data coverage.** Dry-run partition checks show every one of the 74 days present in transactions, logs and traces
  (`bq/dryrun_report.json` → `coverage_days_missing` = []).
* **Independence.** D is the development window: classifiers are built there, and it is outcome-exposed after use. V
  and O stay sealed until the frozen classifiers are committed.
* **Not verified.** Market-structure shocks inside the windows, such as builder-share changes or order-flow-auction
  adoption. Builder concentration per window will be reported descriptively from `blocks.miner`.

## C3. Can the data reconstruct ordering and competition? (partly)

| Element | Reconstructable? |
|---|---|
| Final in-block ordering | **Yes** (`transaction_index`) |
| Winning searcher's transaction, gas, priority fee, coinbase transfer | **Yes** (transactions, blocks, traces) |
| Landed failed attempts (reverted transactions that paid gas) | **Yes** (Q3) |
| The block's fee recipient (usually the builder) | **Yes**. The builder's identity when it pays a separate proposer: partly (fee-recipient conventions) |
| Losing bids / bundles, how many searchers competed, their bids | **No**: never on-chain |
| Submission and arrival times, latency | **No** |
| Whether a swap was public before inclusion | **Only with Mempool Dumpster**; incomplete; needs subscription |
| Private order flow, off-chain payments | **No** |

**Consequence.** Competition is observable only through its **winners**. Every entrant figure is a model output (label
B), not an observation.

## C4. Captured vs hypothetical opportunities

| Label | Meaning |
|---|---|
| **X (captured)** | Transactions in Q2 classified as cyclic arbitrage or back-run: net token change of the searcher (the tx `from` and `to` addresses combined) positive in exactly one token and not negative in any token beyond dust (1e-6 of the gross). The screen's primary populations are X only |
| **R (hypothetical)** | Opportunities computed from reconstructed pool state that nobody captured. **Excluded from the screen.** They need state reconstruction and EVM-exact simulation (a later phase), and are unprofitable or stale until shown otherwise |
| Back-run (B-population) | A captured arbitrage whose immediately preceding transaction (index − 1) swaps a shared pool from a different sender. Public visibility is **UNKNOWN** until Mempool Dumpster is joined, and is reported that way. Without that join, H-AMEV-B can only be evaluated on "all back-runs" as an upper bound, labelled accordingly |

## C5–C6. Execution model for a new entrant (replaces the single "outbid" bound)

Per captured opportunity i:
* G_i = gross (searcher's net token gain, valued in ETH);
* g_i = base_fee × gas_used (entrant gas is assumed equal to the incumbent's);
* W_i = incumbent builder payment = priority fee × gas + coinbase transfers;
* R_i = G_i − g_i − W_i = incumbent net margin, before its failed-attempt costs.

**The incumbent's payment W_i is NOT the entrant's cost.** It is a lower bound on what winning would have taken.

| Element | Model |
|---|---|
| Entrant payment to win | B_i = W_i + ε_i + φ · max(R_i, 0). φ ∈ {0, 0.5, 1} is the share of its own margin the incumbent would bid away if contested. φ = 0 is optimistic (no response); φ = 1 means the incumbent defends fully |
| ε | 0.1 gwei × gas + 1% of W_i (unchanged) |
| Entrant net if it wins | N_i = G_i − g_i − B_i = (1 − φ) · max(R_i, 0) − ε_i |
| Execution probability | p_i = π_detect × π_land, with π_detect ∈ {1, 0.5, 0.25} (share of opportunities seen in time; latency unobservable) and π_land ∈ {1, 0.9} (inclusion given the best bid) |
| Failed attempts | The entrant uses bundles with revert protection, so lost bids cost 0. Landed reverts are possible in degraded paths: cost = gas_revert × p_revert, p_revert ∈ {0, 0.05}. **Incumbents' real failed-attempt costs** (Q3, joined to their contracts) are subtracted to report the incumbent **true** margin Σ R − Σ revert gas |
| Daily expected entrant net | E_day = Σ_i p_i · max(N_i, 0) − M_day, where M_day is the C1 cost line in ETH. The entrant is assumed to contest only opportunities with N_i > 0. That selection is optimistic |

**Decisions per hypothesis** (H-AMEV-A; H-AMEV-B on public victims if visibility is available, otherwise flagged):

| Verdict | Condition |
|---|---|
| **NO-GO** | The one-sided 95% day-block-bootstrap **upper** bound of mean E_day < 0 in V at the **optimistic cell** (φ = 0, π_detect = 1, π_land = 1, p_revert = 0), at the base cost line |
| **PROCEED_TO_REALISTIC_EXECUTION** | The **lower** bound of mean E_day > 0 in V **and** O at the **pre-declared realistic cell** (φ = 0.5, π_detect = 0.5, π_land = 0.9, p_revert = 0.05), at the base cost line, at the programme α = 0.05 / (K + 1) (K counted at execution freeze) |
| **INCONCLUSIVE** | Otherwise |

Every stress cell is reported:
* φ × π_detect × π_land × p_revert;
* base fee × {1, 2, 3}, applied to g_i;
* cost line × {low, base, high}.

Holm across A and B; programme-wide α as above.

## C7. ETH and USD

* **ETH/USD.** Each opportunity's ETH value is converted at the last USDC/WETH (0.05% V3) pool price in the 5-minute
  bucket at or before its block timestamp (Q4; sqrtPriceX96 decoded offline).
* **Profit token.** The primary population is restricted to profit tokens in {ETH, WETH, USDC, USDT, DAI}. Stablecoins
  are converted at their same-bucket pool-implied price; $1 is the fallback, flagged. Opportunities with any other
  profit token are counted and their share reported, but excluded from the primary statistic.
* **Reporting.** Every result is in ETH **and** USD: per opportunity, per day, per window, and per stress cell.

## Remaining approvals before execution (none requested by this revision)

1. **Approve outcome queries Q2–Q4**, run first on D only. Within the free tier, £0 in the sandbox. A fresh token will
   be needed.
2. **Optionally approve subscribing to the Flashbots Mempool Dumpster Analytics Hub listing.** This creates a linked
   dataset in the owner's project; scan cost is to be dry-run after subscribing. It is needed to make H-AMEV-B
   specific to public victims.
3. **Agree the C1 operating-cost lines** (or substitute quotes).

**Profitability claim.** No strategy may be called profitable from this screen. PROCEED only licenses a
realistic-execution study.
