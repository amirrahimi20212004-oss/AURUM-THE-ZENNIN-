# M93 — Hostile Audit

**Posture:** this document attacks M93. It was written after running six
adversarial measurements against the spec's own claims. One of them breaks the
decision gate.

**Tags:** [FACT] measured here or in this repository · [INFERENCE] reasoned from
measured facts · [ASSUMPTION] believed, untested, load-bearing · [OPINION]
judgement.

**Standing rule applied throughout: assume no edge exists until demonstrated,
and distinguish statistical from economic significance in every claim.**

---

# PART 1 — Assumption inventory

## 1.1 Proven — verified by measurement

| # | Claim | Evidence |
|---|---|---|
| P1 | Coinbase `level=3` returns full order-by-order state, free, unauthenticated | [FACT] 107,723 orders, all IDs unique, 6.6 MB |
| P2 | **Sequence numbers are per-product, not global** | [FACT] BTC 136.0B @423/s, ETH 102.8B @303/s, SOL 32.3B @306/s, DOGE 24.2B @48.7/s — different ranges *and* different rates |
| P3 | Snapshots understate book activity | [FACT] 48× in the original measurement; survives P2's attack |
| P4 | `full`/`level2`/`level3` require authentication | [FACT] error string read verbatim |
| P5 | `level2_batch` works unauthenticated | [FACT] 16.3 msg/s, 118 changes/s |
| P6 | Maker-side semantics inverted vs naive reading | [FACT] 89.5% vs 27.7%, permanent test |
| P7 | Snapshot is internally consistent | [FACT] not crossed, monotonic both sides, zero duplicate IDs, zero orders through the touch |
| P8 | Event stream compresses 4.39× | [FACT] measured on 1,698 captured messages |

**P2 was the highest-risk unverified assumption in the entire spec.** Had
sequences been global, the 48× headline would have been measuring
exchange-wide traffic against one product's book, and M93's central design
argument would have collapsed. It was never tested before this audit. **That it
survived is luck, not process.**

## 1.2 Measured but inferred — the number is real, the interpretation is not established

| # | Claim | Problem |
|---|---|---|
| I1 | "Event rate is 328/s" | [FACT] 328/s and **423/s** measured 40 minutes apart — **±30% variance from two samples.** Every storage and compute figure inherits it. |
| I2 | "99.8% of orders unchanged" | [FACT] true, and **[OPINION] misleading** — see §1.4 F1 |
| I3 | Sequence delta = `full`-channel message count | [ASSUMPTION] Never verified. Some sequence increments may not produce a client message. If the ratio is 0.5, storage halves and so does the 48×. |
| I4 | Venue is price-time FIFO | [ASSUMPTION] F2 (queue position) is **meaningless** if pro-rata. Not tested. |
| I5 | Coinbase API key is free and unrestricted | [ASSUMPTION] Inferred from "requires authentication". KYC, funding minimums or WS rate limits are all untested. |
| I6 | Snapshot is atomic | [ASSUMPTION] P7 shows *consistency*, which is necessary and **not sufficient**. A snapshot assembled over 0.6–0.9 s would pass every check in P7 and still be smeared across ~300 events. **This directly compromises Tier 2/3 validation ground truth.** |

## 1.3 Untested

| # | Assumption |
|---|---|
| U1 | That BTC-USD microstructure transfers to FX or metals — the entire basis of Decision 2 |
| U2 | That 1-second feature sampling is appropriate when state changes 328×/s — it discards ~99.7% of transitions, and was chosen without justification |
| U3 | That the effect-size floors (0.01 bits, 1% entropy, \|ρ\|≥0.02) are meaningful — [OPINION] they were asserted, not derived from any decision-relevant quantity |
| U4 | That `level2_batch` is an *independent* check on the order-level book — both are produced by Coinbase from the same matching engine. **Correlated errors are invisible to this test.** |
| U5 | That the synthetic-book control generates *valid* books — randomising events while preserving marginals can produce structurally impossible states, making the null too easy to beat |
| U6 | That REST rate limits permit a 15-minute checkpoint cadence for 30 days | [FACT] no rate-limit headers are exposed at all |

## 1.4 Potentially fatal

### F1 · The "99.8% static" statistic is dominated by irrelevant depth

[FACT] Churn stratified by distance from mid, 60.9 s, 107,720 orders:

| Band from mid | Orders | Turnover/min |
|---|---|---|
| **< 1 bp** | **35** | **100.0%** |
| 1–5 bp | 132 | 80.3% |
| 5–10 bp | 121 | 53.7% |
| 10–25 bp | 182 | 13.7% |
| 50–100 bp | 420 | 2.4% |
| **> 100 bp** | **106,599 (98.96%)** | **~0.0%** |

**Only 288 orders — 0.27% of the book — sit within 10 bp of mid, and they turn
over completely inside a minute.**

[OPINION] The 99.8%-unchanged headline is arithmetically correct and rhetorically
misleading. It is dominated by 97,174 orders parked beyond 500 bp that will never
trade. The correct statement is: *the economically relevant book is ~288 orders
and it replaces itself every minute*. The 48× conclusion survives; the framing
does not, and I wrote it.

**Consequence:** recording the full book for 30 days spends ~99% of 51 GB on
orders that never move. **[INFERENCE]** A touch-restricted recorder would capture
essentially all the information at ~1–2% of the storage.

### F2 · Fees exceed the spread by three to four orders of magnitude

[FACT] BTC-USD top-of-book, 665 ticker updates over 150 s:

| | abs $ | bps |
|---|---|---|
| median | 0.0100 | **0.0013** |
| p75 | 0.5500 | 0.0713 |
| p95 | 15.04 | 1.9512 |
| p99 | 27.30 | 3.5421 |
| mean | — | 0.2509 |

**The median spread is tick-locked at one cent on a $77,000 instrument.**

[ASSUMPTION] Published Coinbase fee tiers (exact values require verification;
the order of magnitude does not):

| Tier | Taker | vs median spread |
|---|---|---|
| retail | ~60 bps | **46,253×** |
| mid-volume | ~25 bps | 19,272× |
| **best published** | **~5 bps** | **3,854×** |

**[INFERENCE] This is the most serious finding in the audit.** Aurum's entire
cost framework — M90, M91, M92 — treats the *spread* as the friction to beat.
On Coinbase the spread is a rounding error and **the fee is the execution cost,
and it is ~4,000× larger.**

[FACT] Median size at the touch is 0.079 BTC ≈ **$6,097**. Capacity per quote is
negligible.

### F3 · The decision gate has an unreachable branch — a flaw in my own spec

M93 Part 8, Decision 2 ("acquire MBO") requires the effect to *"survive measured
friction"*.

[INFERENCE] On Coinbase, for a fee-paying taker, **no short-horizon order-book
effect can survive friction**, because a signal operating over seconds predicts
moves of order 1 bp while the round-trip fee is 10–120 bps. **Decision 2 is
therefore unreachable from M93 data by construction.**

The gate as written can only ever return Decision 1, 3, or remediation. **That
is a design error, and it was mine.** The fix is in Part 9 below.

---

# PART 2 — Every route to a false positive

| # | Mechanism | Detection | Mitigation |
|---|---|---|---|
| **FP1** | **Reconstruction artifact.** A systematic engine bug (e.g. mishandled `change`) creates spurious structure correlated with activity, which is correlated with everything. | Synthetic-book control; Tier 3.4 independent rebuild | Gate before features. **Weakness: U4 — `level2_batch` is not truly independent.** Add a third check: reconstructed trades vs REST `/trades` on `trade_id` (Tier 3.2), which *is* independent. |
| **FP2** | **Activity confound.** Nearly every feature rises with event rate; so does realised volatility (Y3) and trade intensity (Y4). Any feature "predicts" any target through shared activity. | Partial correlation conditioning on event rate | **Event rate must be in the `Z` baseline.** It currently is not. **Spec amendment required.** |
| **FP3** | **F-06 rediscovery.** [FACT] Aurum measured volume vs \|return\| at IC +0.318. F5, F16 and any activity-scaled feature can reproduce it under a new name. | Report every result conditional on F-06 | Already specified for F5; **must be extended to F16 and F8.** |
| **FP4** | **Microprice tautology.** F9 is a deterministic function of (P_b, P_a, V_b, V_a); so is F1. Conditioning `X` on a `Z` containing F9 while `X` is F1 tests nothing. | Rank-correlation matrix of all 16 features before testing | Publish the feature correlation matrix; **collapse any pair with \|ρ\| > 0.95 to one feature.** |
| **FP5** | **Multiple testing.** [FACT] 160 tests at q=0.05 → **8 expected chance passes.** | BH-FDR, already specified | Effect-size floor required in addition. Already specified. |
| **FP6** | **Sequence leakage.** Book state at `t` containing an event that also moved the target. | Tier 2.1 byte-identical replay | Sequence-boundary separation, specified |
| **FP7** | **Snapshot smearing** (I6). If `/book?level=3` is assembled over 0.6–0.9 s, ~300 events are smeared into the "ground truth", and reconstruction is validated against a corrupted reference — which could *pass* a wrong engine or *fail* a right one. | **Untested.** Fetch two snapshots 1 s apart and check whether the second is consistent with the first plus the intervening events. | **Must be tested in T-1. Currently unaddressed in the spec.** |
| **FP8** | **Survivorship in the order population.** Only orders that reach `open` are observable. F3 measures cancellation *of resting orders*, a biased subsample of all cancellations. | Compare `received` count to `open` count | Specified as a scope limit; **must appear in the F3 result, not only its definition** |
| **FP9** | **Regime-specific artifact.** 30 days of BTC could span one unusual regime. | Per-day reporting, specified | Specified |
| **FP10** | **Fitting the control.** The synthetic-book null (U5) may be *too weak* if it produces impossible books, making the real statistic look strong. | Validate synthetic books against Tier 1 invariants | **Not specified. Amendment required: synthetic books must pass the same invariants as real ones.** |
| **FP11** | **Tick-lock artifact.** [FACT] Median spread is locked at the 0.01 minimum. Any spread-derived feature is near-constant most of the time and jumps discretely — creating apparent "states" that are a tick-size artifact, not liquidity. | Distribution of spread in ticks; fraction at the minimum | **Not specified. F12's three-state scheme may be measuring tick-lock, not market state.** Amendment required. |

---

# PART 3 — Every route to a false negative

| # | Mechanism | Detection | Mitigation |
|---|---|---|---|
| **FN1** | **Sampling destroys the signal (U2).** Features sampled at 1 s while state changes 328×/s discard ~99.7% of transitions. A signal living at 10 ms is invisible. | Repeat the primary test at 10 ms and 100 ms sampling | **Amendment: sampling interval must be a reported dimension, not a fixed choice.** This is the most likely false negative in the design. |
| **FN2** | **Horizon floor too long.** Shortest tested horizon is 1 s. [INFERENCE] Book signals concentrate below that. | Add h = 50 ms, 100 ms | **Amendment: add sub-second horizons.** Cheap — same data. |
| **FN3** | **Conditioning on `Z` removes the effect.** If book features and price features share the signal, conditioning attributes it all to price. | Report unconditional MI alongside conditional | **Amendment: publish `I(X;Y)` and `I(X;Y\|Z)` side by side.** Currently only the conditional is headline. |
| **FN4** | **PCA on `Z` discards the relevant dimension.** 3 principal components may drop exactly the price structure that interacts with the book. | Variance explained by the 3 PCs; sensitivity at 5 and 10 | **Amendment: report the sensitivity.** |
| **FN5** | **Binning destroys a non-monotone effect.** 8 equal-frequency bins can wash out a threshold effect. | Compare against a k-NN MI estimator | [OPINION] Low priority; binning is conservative |
| **FN6** | **Effect-size floor too high (U3).** 0.01 bits was asserted. A real effect of 0.005 bits would be discarded as "economically trivial" without that ever being tested. | Report effect sizes continuously, not just pass/fail | **Amendment: publish the full effect-size distribution.** The floor governs the *decision*, not the reporting. |
| **FN7** | **Deep-book noise dilutes the touch (F1).** Features computed over 20 levels average 288 informative orders with 107,000 inert ones. | Report every depth feature at N = 1, 5, 10, 20 | Already specified for F11; **must extend to F8.** |
| **FN8** | **Wrong product.** BTC-USD may be the most efficient, therefore least informative, crypto book. | Run the primary test on a second, less liquid product | **Amendment: record a second product.** [FACT] DOGE-USD runs at 48.7/s vs BTC's 423/s — an order of magnitude less contested, and cheap to add. |
| **FN9** | **30 days spans one regime.** | Per-day reporting | Specified |
| **FN10** | **Gate failure masks a real effect.** Outcome D stops the milestone with no information statement — correct, but if the gate fails for a trivial reason the effect is never measured. | Diagnose gate failures by cause | Specified as M93-R |

**[OPINION] FN1 and FN2 together are the most likely way M93 returns a false
negative**, and both are free to fix: same data, different sampling.

---

# PART 4 — Assume perfect reconstruction. What is still structurally dead?

**Yes. Most of it, for a fee-paying taker on this venue.**

[FACT] Median spread 0.0013 bps. [ASSUMPTION] Best published taker fee ~5 bps.
[INFERENCE] Round-trip taker cost ≈ 10 bps ≈ **7,700× the median spread**.

| Feature | Signal horizon | Structurally dead as taker alpha? |
|---|---|---|
| F1 Order imbalance | sub-second | **Yes** — predicts sub-bp moves against a 10 bp cost |
| F2 Queue position | structural | **Yes as a signal.** It is not a prediction — it is the value of *already being* passive. Meaningless to a taker. |
| F6 Sweep detection | sub-second | **Yes** |
| F9 Microprice | sub-second | **Yes** |
| F7 Cancellation cascades | seconds | **Yes** |
| F3, F4 Withdrawal, replenishment | seconds–minutes | **Not as alpha. Live as cost-model inputs** — they change *when* you trade, not *whether* |
| F13 Hidden liquidity | minutes | **Not as alpha. Live as an execution input** |
| F15 Markout | structural | **Live** — it measures the cost of *being* a maker, which is the only viable posture |
| F12 Spread state | long | **Live as a cost model.** [FACT] Already F-10. Also at risk of measuring tick-lock (FP11) |
| F16 VPIN | — | **Dead twice** — contested, and duplicates F-06 |

**[INFERENCE] The structural argument, independent of any measurement M93 will
make:** order-book information is concentrated at horizons where the predictable
move is smaller than the fee by three to four orders of magnitude. **No
information content discovered by M93 can close that gap**, because the gap is
set by the fee schedule, not by the market.

**The only economically live posture on this venue is pure maker at a zero maker
fee**, which requires a volume tier Aurum will not reach, and offers [FACT]
~$6,097 of capacity per quote.

**[OPINION] This does not invalidate M93 as an information study — it explicitly
disclaims tradeability. It invalidates the inference path from M93 to a purchase
decision**, which is exactly F3.

---

# PART 5 — Feature ranking

**Expected Information Content** is conditional on reconstruction succeeding.
**Commercial Relevance** is relevance to *Aurum*, not to a colocated market
maker — the distinction is the point.

| Feature | Info content | Replication risk | Impl. complexity | Commercial relevance to Aurum |
|---|---|---|---|---|
| **F15 Markout** | **High** | Low — well-defined | Low | **High** — the only measurement that prices the one viable posture |
| **F4 Replenishment** | Medium-high | Medium — α is a choice | Medium | **High** — direct cost-model input |
| **F3 Withdrawal** | Medium-high | Low | Low | **High** — cost-model input, partly validated by F-10 |
| **F2 Queue position** | **High** | **High — I4 unverified.** Meaningless if not FIFO | **High** — per-level FIFO tracking | Medium — unusable without passive presence |
| **F13 Hidden liquidity** | Medium | Medium | Medium | Medium |
| **F7 Cascades** | Medium | **Low** — Hawkes structure is among the best-replicated microstructure facts | Medium | Low-medium |
| **F6 Sweeps** | Medium | Low | Low | Low — sub-second |
| **F12 Spread state** | **Known** | **Low** — already replicated OOS | Low | High — but already harvested, and see FP11 |
| **F1, F9, F11 Imbalance/microprice/depth** | Medium | **Very low** — universally replicated | Low | **Very low** — controls, not findings |
| **F5 Absorption** | Low-medium | **High** — F-06 confound | Low | Low |
| **F14 Inventory proxy** | **Low** | **Very high** — order IDs are per-order, not per-participant | High | Low |
| **F16 VPIN** | **Very low** | **Very high** — contested plus F-06 | Low | **None** |

**[OPINION] F14 and F16 should be cut from M93 entirely.** F14 stacks a
behavioural-clustering inference on an unobservable (participant identity); F16
has a contested literature and duplicates a relationship Aurum already measured.
Keeping them costs test-family budget — [FACT] each adds 8 tests to the
multiple-testing correction and raises the expected chance-pass count.

---

# PART 6 — How a sell-side microstructure desk would read this

[INFERENCE] throughout. I have no knowledge of any firm's internal work.

## Obvious

- Order imbalance, microprice, depth imbalance (F1, F9, F11). Published since
  at least 2014; every desk computes them before lunch on day one.
- Sequence-gap handling and snapshot resync. Standard feed-handler engineering.
- That book signals decay in milliseconds. This is why colocation exists.
- That fees dominate spread on retail crypto venues. **[OPINION] A desk would
  consider F2 above so obvious that its absence from the original spec would be
  the first thing questioned.**

## Novel — or at least unusually rigorous

- **The four-tier validation gate, especially Tier 4.8** — deliberately
  inverting the maker-side field and *requiring* detection. [OPINION] Injecting
  your own historical failure as a permanent test is better practice than most
  research codebases have.
- **Pre-registered effect-size floors alongside significance**, motivated by a
  measured case ([FACT] M92: MI at 30,000× null, zero accuracy gain).
- **The sealed holdout with loader-enforced access** and `holdout_accessed`
  written by the loader rather than the researcher.
- [OPINION] Not novel as microstructure. Novel as *research hygiene*, and that
  is where Phase 1's failures actually occurred.

## Misguided

- **Recording the full book.** [FACT] 98.96% of orders sit beyond 100 bp and
  turn over at ~0%/min. A desk would record the touch and a bounded depth
  window, not 107,000 orders.
- **1-second sampling on a 328/s process** (U2/FN1). [OPINION] A desk would
  regard this as discarding the phenomenon.
- **Targeting BTC-USD for microstructure research with an intent to trade it.**
  The fee-to-spread ratio makes it a laboratory, not a market.
- **F14 and F16.** Inventory attribution without participant IDs, and VPIN.
- **[OPINION] The 30-day duration.** It is justified by a power calculation over
  a conditioning design that is itself arbitrary (U3, FN4). A desk would run 48
  hours, look, and then decide how long to run.

---

# PART 7 — If M93 succeeds, what is M94?

**M94 · Adverse Selection.**

**Rationale.** [FACT] Part 4 establishes that every short-horizon book feature is
economically dead for a taker on this venue, and that the only live posture is
passive. [INFERENCE] The quantity that determines whether passive provision is
profitable is **adverse selection**: of the flow that fills you, what fraction
predicts a move against you?

It is the correct successor because:

1. It is the **binding economic term**, not an informational one. Provision
   revenue is spread minus adverse selection; [FACT] the spread is 0.0013 bps,
   so adverse selection is effectively the whole equation.
2. It is **measurable from M93's own data** — F15 markout on reconstructed
   matches. No new acquisition.
3. It **converts an information result into an economic one**, which is the step
   Phase 1 never took and M92 identified as the gap.
4. It is a **prerequisite for the MBO decision**. [INFERENCE] Buying order-level
   FX data to provide liquidity without knowing the adverse-selection cost of
   providing is the same ordering error as buying data before checking field
   coverage — which [FACT] Phase 3 caught me making.

**Rejected alternatives.** *Order-book structure* — M93 already covers it;
repeating is not a milestone. *Market making dynamics* / *liquidity provision* —
both require adverse selection as an input, so they are downstream of M94, not
alternatives to it. *Cross-venue microstructure* — [FACT] requires per-venue
feeds Aurum does not hold. *Execution intelligence* — valuable, but it optimises
a cost Aurum is not yet paying at scale.

---

# PART 8 — If M93 fails completely, what does that establish?

**The strongest available interpretation depends entirely on *how* it fails, and
the four modes have very different power.**

| Failure mode | Refutes | Strength |
|---|---|---|
| **Outcome D** — reconstruction fails the gate | **Aurum's architecture** | **Strong and immediately actionable.** [INFERENCE] An organisation that cannot correctly reconstruct a free book should not buy an expensive one. It refutes *capability*, not the thesis, and it is the cheapest possible discovery of that. |
| **Outcome C** — clean reconstruction, nothing clears | **Information-content assumptions**, narrowly | **Moderate.** [OPINION] It refutes "order-book state contains detectable information beyond price, *in BTC-USD, at 1–60 s, under this conditioning*". It does **not** refute the order-book thesis generally — FN1 and FN2 alone are sufficient alternative explanations. |
| **Outcome B** — sub-second only | **Retail accessibility** | **Strong.** [INFERENCE] The information is real and lives inside a latency band Aurum cannot reach. This is the most likely positive outcome and the most useful negative one. |
| **Combined C + already-known fees** | **The economic premise** | **Strongest.** |

**[OPINION] The highest-value conclusion available from failure is not any of
the four as written. It is this:**

> Aurum has now tested the price path exhaustively and the order book on perfect
> free data, and in both cases the binding constraint turned out to be
> **economic, not informational**. Phase 1 died on a 0.60-unit spread; Phase 3
> dies on a fee schedule 4,000× the spread it was measuring. **In neither case
> was the limiting factor a shortage of information or of research quality.**
>
> The correct inference is that Aurum's constraint is **structural position, not
> knowledge**. It is not a participant, so it pays taker fees, cannot rest
> passively at scale, and cannot observe its own fills. Every measurement it can
> make is of a market it can only watch.

**[OPINION] That conclusion is reachable today, before recording anything**,
which is what Part 9 is for. If it is correct, M93's 30 days would buy a
more rigorous version of something already knowable — and that is the definition
of a milestone worth killing early.

---

# PART 9 — The smallest experiment that moves the roadmap >50%

## M93-Zero · The Economic Feasibility Probe

**Duration: 1–2 days. Cost: $0. No recording. No reconstruction. No engineering.**

**Question, and it precedes every question M93 asks:**

> **Does any venue Aurum can access have an execution cost below the scale of
> the information order-book research could produce?**

**[INFERENCE] If the answer is no, M93's information result cannot change any
decision, and the milestone should not run.**

### Method

| # | Step | Cost |
|---|---|---|
| 1 | Measure the **fee-to-spread ratio** on every accessible venue and instrument — Coinbase (all liquid products), and the LSE instruments where spread is already measured | hours |
| 2 | Measure **markout (F15)** on public trade tapes: aggressor-signed price change at 1 s, 10 s, 60 s. [FACT] This needs only the free trade tape — no book, no auth, no recording | hours |
| 3 | Compare **markout magnitude against round-trip cost** per venue. This is the economic bar, measured rather than assumed | hours |
| 4 | Verify the four load-bearing assumptions: I3 (sequence-to-message ratio), I4 (FIFO), I5 (key is free), I6 (snapshot atomicity) | 1 day, authenticated |

### Why it has >50% falsification power

- **If markout < round-trip cost on every accessible venue** → [INFERENCE] no
  order-book information can be monetised by Aurum regardless of content. **M93
  is cancelled**, the MBO purchase is refused, and the programme redirects to
  cost modelling or to becoming a participant. **Direction change: total.**
- **If markout > cost on some venue** → that venue, not BTC-USD, is where M93
  should run. **Direction change: the instrument.**
- **If I4 fails (not FIFO)** → F2 is cut and the feature catalog shrinks.
- **If I6 fails (snapshot not atomic)** → the validation design needs
  rebuilding before any recording. **[OPINION] Discovering this after 30 days
  would be the single most expensive outcome available.**

### Why it dominates M93 as currently specified

| | M93 as written | M93-Zero |
|---|---|---|
| Duration | 30 days + 24 eng-days | **1–2 days** |
| Storage | 51 GB | **~0** |
| Blocked on | **persistent host (not done)** | **nothing** |
| Answers | does the book contain information | **can any information be used** |
| Can cancel the milestone | no | **yes** |

**[OPINION] M93 tests the information premise while assuming the economic
premise. The audit finds the economic premise is the weaker of the two and
costs two days to test. Testing the strong assumption first is the wrong order,
and it is the order I specified.**

---

## Required amendments if M93 proceeds regardless

1. **Add event rate to the `Z` baseline** (FP2) — currently absent; without it
   every result is confounded by activity.
2. **Add sub-second horizons and sampling intervals** (FN1, FN2) — free.
3. **Restrict recording to a bounded band around mid** (F1) — ~50× storage
   reduction for ~no information loss.
4. **Record a second, less contested product** (FN8) — DOGE-USD at 48.7/s.
5. **Test snapshot atomicity in T-1** (I6, FP7) — currently unaddressed and it
   compromises the validation ground truth.
6. **Cut F14 and F16** — they consume multiple-testing budget for negligible
   expected content.
7. **Publish unconditional alongside conditional MI** (FN3).
8. **Measure the tick-lock fraction before trusting F12** (FP11).
9. **Repair the decision gate** (F3) — Decision 2 is currently unreachable.
