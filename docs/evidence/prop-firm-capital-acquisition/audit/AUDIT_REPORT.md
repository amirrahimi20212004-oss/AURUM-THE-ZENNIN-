# PROJECT AURUM — Capital Acquisition Adversarial Audit (2026-10-14)

## Scope and protections

**Scope:** an independent audit of the Capital Acquisition Master Directive deliverables (`../01_…` to `../18_…`, `../results/`).

**Protections for the original evidence:**
- **Not modified.** The original evidence, model and results were left untouched. `ORIGINAL_EVIDENCE_SHA256.txt` records the SHA-256 of all 97 original files, taken before the audit began.
- **Separate output.** The audit writes only to `audit/`.
- **Additive banners only.** The original documents receive a one-line banner pointing here. Nothing in them was overwritten.
- **Nothing committed or pushed.**

**Machinery (independent of the study's engine `pcae`):**

| File | What it is |
|---|---|
| `exact_dp.py` | Exact Markov-chain (dynamic-programming) value of a single FTMO attempt on a ±1-step lattice. No Monte Carlo. |
| `indep_sim.py` | A second simulator written from the contract text. Scalar per-path loop, a full ledger for every path, exact (Clopper–Pearson) binomial CIs. |
| `run_audit.py` | Experiments A3, A4, B1–B5 and F → `results/*.json` |
| `reconcile_ledgers.py` | Section E: transition-by-transition ledger checks, of both the independent simulator and the original engine's own ledger |
| `summarise_audit.py` | Writes `results/AUDIT_TABLES.md`. Every number below is copied from that file or from the stated JSON. |
| `a3_large_n_check.py` | The 100,000-path engine vs. independent check (`results/A3_large_n_check.txt`) |
| `C_FTMO_RULE_RECHECK_2026-10-14.md` | Rule recheck against current official FTMO pages and the GTC dated 12 Oct 2026 |

**Default seeds and paths:**
- 20,000 paths per Monte Carlo cell (50,000 for B1).
- Standard risk 1.25% of the initial balance per trade, i.e. 8 losses exhaust the 10% allowance.
- 252 trading days ≈ 365 calendar days.

---

## Bottom line

1. **The zero-alpha positive EV is mathematically genuine for the contract as modelled.** It is not a simulation bug.
   - Three independent methods reproduce the engine within Monte Carlo error: an exact DP, a closed form, and a second simulator.
   - **The source is a genuine contractual payoff asymmetry.** The trader's loss is capped at the fee (about 7% of the drawdown allowance). A fair coin reaches funding 33–39% of the time. A funded account then pays out about the whole allowance × split before it dies (optional stopping).
2. **The study overstated it.** Under the verified contract the zero-alpha EV is roughly **25–90% smaller** than reported, from four causes:
   - a **missing verified cost** (FTMO's 0.7% FX adjustment on USD P/L for GBP accounts);
   - a **withdrawal policy FTMO does not offer** (keep part of the profit as a cushion);
   - a **favourable Monte Carlo seed** (+1.3 to +1.8 s.e. on the 1-Step and Instant headline cells);
   - **trade paths without slippage tails.**
3. **The surviving EV sits in a narrow corner.** All of the following must hold at once:
   - execution cost plus slippage ≤ about 0.03–0.04 R;
   - losses hard-capped near 1R;
   - risk at the top of FTMO's recommended range (≥ 1.25%). At 0.5–0.75% every product is negative;
   - payouts honoured (≥ 90%) under a discretionary regime that explicitly forbids "account rolling" and activity "analogous to gambling".
   
   **None of these is measured or verifiable today.**
4. **Two "improbable" headline results were misreported or misread:**
   - **"0% budget exhaustion at £500"** was wrong. The engine's own result is 2.7%, and over three years it is 27–32%.
   - **"92–97% probability of first payout"** reproduces numerically, but 45–48% of those paths still end the year net negative.
5. **S1 is UNVALIDATED.** It is a re-parameterisation of the opening-range-breakout family that P802–P834 had already rejected. Its full-sample t is 1.21, and removing its best 1% of trades makes it negative. **Route C's £3,340 is reproducible (£3,334 ± 50) but rests on S1** and is REJECTED as a purchase justification.
6. **Decision: NO PURCHASE.** Aurum has found a **real but fragile mathematical property of the FTMO contract** (a free option written by the firm), not a business. Whether it is exploitable depends on three measurable facts and one unmeasurable one (FTMO's conduct discretion).

---

## A · Audit of the zero-alpha claim

### A1. The mechanism, derived

Units: one step = the risk per trade = D/8, where D = 10% of the initial balance.

**(i) Probability of reaching funding.** Exact first-passage with a fair coin (p = ½), or with drift (x = (1−p)/p):

| Product | Closed form | p = 0.5 | p = 0.4875 (≈ −0.025 R) | p = 0.4695 (≈ −0.061 R) |
|---|---|---|---|---|
| **1-Step** (EOD trailing, target = D). From each new high, P(+1 before −8) = (1−x⁸)/(1−x⁹), raised to the 8th power | (8/9)⁸ at p = ½ | **0.3897** | 0.3146 | 0.2200 |
| **2-Step** (static; targets 8 then 4 steps): (1−x⁸)/(1−x¹⁶) × (1−x⁸)/(1−x¹²) | ½ × ⅔ at p = ½ | **0.3333** | 0.2401 | 0.1360 |

The exact DP over 252 days gives 0.3897 / 0.3146 / 0.2200 for 1-Step, **identical**. For 2-Step it gives 0.3267 / 0.2356 / 0.1342; the difference is horizon truncation only.

**(ii) Value of a funded account.** Under a martingale with a static floor, withdrawing all profit at each Reward, optional stopping gives:

> E[total withdrawn] = E[B₀ − B_τ] = D, when the account eventually dies at the floor.

So E[cash | funded] → split × D (+ the refunded fee on 2-Step). Trailing floors and the 252-day horizon reduce this to ρ·D with ρ < 1. The exact DP gives ρ(252 days) = 0.83 for 2-Step (6.67 of 8 steps) and 0.84 for 1-Step.

**(iii) Single-attempt EV.**

> E[net] = P(fund) × split × ρ × D (+ refund × P(first payout)) − fee

For FTMO 1-Step 10K: 0.39 × 0.9 × 0.84 × £1,000 ≈ £294 received, against a **£66.72 fee**. The exact DP value is £228 net. **The fee is about 7% of D**, while a fair coin funds about 39% of the time. That is the whole source of the EV.

**Why a firm can sell this.** The calculation assumes a disciplined, zero-cost, fixed-risk trader whom the firm pays without discretion. Real participants:
- are worse than random after costs;
- over-size and breach daily limits;
- are subject to conduct review.

FTMO's GTC lets it deny Rewards for activity "analogous to gambling" and for "account rolling" (`C_…`). The study priced that risk only as a denial probability.

### A2. Reconciliation against independent calculations

**Engine vs exact DP vs independent simulator, Z0 (fair coin, no cost), one purchase:**

| Product | Exact DP E[net] | Original engine E1 (10k paths) | Independent simulator (20k paths) | P(first payout): DP / engine / indep. |
|---|---|---|---|---|
| 1-Step 10K | £226.6 | £230 ± 6 | £226.9 ± 4.5 | 28.35% / 29.0% / 28.66% |
| 2-Step 10K | £162.0 | £164 ± 5 | £158.9 ± 3.8 | 25.70% / 26.0% / 25.50% |
| Instant 4K | £64.0 | £67 ± 2 | £66.6 ± 1.7 | 60.72% / 61.5% / 60.66% |

**With the study's 0.025 R cost (Z0c), all 12 E1/E2 cells were re-run** in the independent simulator (A3, `AUDIT_TABLES.md`):
- **2-Step:** the two simulators agree within 0.4 s.e.
- **1-Step and Instant:** the independent values are 1.1–2.1 s.e. lower.
- **A 100,000-path rerun with fresh seeds resolved the gap:**
  - engine 1-Step 10K: £108.9 ± 1.5 and £110.2 ± 1.5 (two seeds);
  - independent: £109.3 ± 1.5;
  - Instant 4K: engine £33.5 / £34.3, independent £34.8.
- **The implementations agree.** The original seed (20261014) drew +1.3 to +1.8 s.e. high on these cells, so **the published 1-Step and Instant zero-alpha figures are about 5–7% high from seed noise alone**. The 10K and 70K rows share a seed, so this is one draw, not several.

### A3. The ten candidate sources of the positive EV, checked one by one

| Candidate | Finding | Effect |
|---|---|---|
| Genuine contractual payoff asymmetry | **Yes: this is the source** (A1). The exact DP reproduces it without simulation. | — |
| Incorrect treatment of simulated funded capital | **No.** Cash = received − fees only. Funded balances are never counted, and open balances at the horizon are excluded, which is conservative. Verified on 1,200 engine and 18,000 independent ledgers (E). | none |
| Missing evaluation or activation costs | FTMO charges a one-time fee only (VERIFIED). **But a verified running cost was missing:** GTC 5.3.4, a "flat adjustment fee of 0.7%" of realised P/L for USD-quoted US100.cash on GBP accounts, ≈ −0.007 R per trade. | **−20% to −88%** of zero-alpha EV, together with the withdrawal correction (A3 vs A4: 1-Step −20% to −23%, Instant 20K −27%, 2-Step 70K −41%, Instant 4K −88%) |
| Unrealistic funded-stage payout eligibility | 14-day first Reward ✔; consistency ✔; $20 minimum ✔. Processing 2 days is optimistic against "typically 1–2 business days after invoice approval" (small; a 21-day delay is tested in F). **The `keep_room` policy, withdrawing only part of the profit, is not supported by FTMO's text.** | Instant −4% (exact DP); 1-Step +0.6% |
| Incorrect drawdown reset mechanics | **No.** 1-Step EOD trail fully resets after a Reward; 2-Step static; Instant closed-balance trail never resets (all VERIFIED and modelled). | none |
| Ignored spread or slippage | **Partly.** 0.025 R is an assumption, not a measurement. The spread is not published. Bar replay and the binary model contain **no slippage tail**. | **Decisive**: see A4 and F |
| Missing account termination conditions | Inactivity and the "8–10% loss for more than 30 days" rule cannot bind at 1.25% daily risk. **Termination without cause (5 business days) and conduct termination are unmodellable.** | unpriceable |
| Incorrect withdrawal accounting | **No.** Every receipt = split × requested amount (+ 2-Step refund once), arriving exactly 2 days later. 0 errors in 19,200 checked paths. | none |
| Excessive assumed payout reliability | **Yes.** 100% honour is assumed by default. The FTMO Account T&C (the funded contract) is **not published**, so refusal grounds are UNKNOWN. | 10% denial: −39% (1-Step 70K) to more than −100% (2-Step 70K, Instant 4K); 25% denial: every product except 1-Step 70K negative |
| Optimistic trade-path generation | **Yes.** No gaps through stops, symmetric ±1R. 5% of losses gapping to −2R removes 60–100% of the EV. 10% gapping to −3R makes every product strongly negative (−£724 to −£767). | **Decisive** |

### A4. Corrected zero-alpha economic model

**Corrected model:** whole-profit withdrawal (FTMO's literal Reward) plus the verified 0.7% FX adjustment. Everything else is as verified. Results are E[net], £ (`results/A4.json`, 20,000 paths).

| Product, £1,000 budget with re-buys | Study (Z0c) | **Corrected, 0.025 R** | + 5% of losses gap to −2R | Corrected, 0.061 R | 0.061 R + gaps | Corrected, 10% denial | Corrected, 25% denial |
|---|---|---|---|---|---|---|---|
| 1-Step 10K | £249 | **£183 ± 5** (median −£50) | £27 ± 4 | −£81 | −£198 | £84 | −£34 |
| 1-Step 70K | £1,538 | **£1,143 ± 29** (median −£843) | £471 | £69 ± 19 | −£279 | £700 | £205 |
| 2-Step 70K | £437 | **£250 ± 20** | −£200 | −£435 | −£639 | −£57 | −£361 |
| Instant 4K | £63 | **£7 ± 3** | −£139 | −£224 | −£356 | −£140 | −£341 |
| Instant 20K | £538 | **£359 ± 12** | £28 | −£147 | −£324 | £18 | −£318 |

| One purchase only | Study (Z0c) | **Corrected, 0.025 R** | + gaps | 0.061 R |
|---|---|---|---|---|
| 1-Step 10K (£67 at risk) | £116 | **£85 ± 3** | £35 | £7 |
| 1-Step 70K (£421) | £861 | **£639 ± 22** | £292 | £98 |
| Instant 4K (£143) | £36 | **£22 ± 1** (median +£11) | −£4 | −£20 |
| Instant 20K (£633) | £261 | **£192 ± 7** (median +£138) | £59 | −£17 |

**Corrected statement of the zero-alpha economics:**

> E[net] ≈ P_fund(c_eff) × split × ρ(H, c_eff) × D − fee
>
> c_eff = spread + slippage + 0.007 (FX) + E[gap excess per trade]

- **Positive on 1-Step only while c_eff ≲ 0.06 R.** At about 0.03 R the margin is already thin for 1-Step 10K and 2-Step 70K.
- **2-Step needs c_eff ≲ 0.04 R.**
- **Instant 4K is ≈ 0 even at the study's assumed cost.**
- **It also needs risk ≥ 1.25% per trade** (F).
- **And it needs ≥ 90% payout honour.**

---

## B · Investigation of the five improbable results

### B1. "0% probability of budget exhaustion for 1-Step 10K with £500"

**Configuration:**
- FTMO 1-Step 10K, fee £66.72;
- re-buy on failure while budget − fees + received ≥ fee;
- Z0c (p = ½, ±1R − 0.025 R);
- 1.25% risk; 252 days.

**Code:**
- engine `pcae/engine.py`, `exhausted = (active_end == 0) & ~(cash() − fee ≥ 0 & can_buy_more)`;
- independent `indep_sim.run_path`.

| Budget, horizon | Original engine (10,000 paths) | Independent, study conventions (50,000) | Independent, corrected model (50,000) |
|---|---|---|---|
| £500, 252 days | **273/10,000 = 2.73%** (E15 JSON) | 1,324/50,000 = 2.65% [2.51%, 2.79%] | 1,729/50,000 = 3.46% [3.30%, 3.62%] |
| £500, 756 days (3 yrs) | not run | 13,437/50,000 = **26.9%** [26.5%, 27.3%] | 15,780/50,000 = **31.6%** [31.2%, 32.0%] |
| £1,000, 252 days | 0/10,000: 95% upper bound 0.037% | 0/50,000: upper bound **0.0074%** | 0/50,000: upper bound 0.0074% |
| £1,000, 756 days | not run | 1,820/50,000 = **3.6%** [3.5%, 3.8%] | 2,546/50,000 = **5.1%** [4.9%, 5.3%] |

**Findings:**
- **The documents' "0% at budgets ≥ £500" (`12_…`, `17_…` Q11) contradicts the study's own output** (2.73% at £500). It is a **reporting error**.
- **The zero at £1,000 is a horizon artefact,** not a property of the product:
  - £1,000 covers 14 fees of £66.72, so exhaustion needs 14 consecutive attempts that never fund (or fund and never pay);
  - an attempt cannot fail in fewer than 8 trading days, and averages about 20–40;
  - so 252 days is too short;
  - an independent lower bound on eventual exhaustion is 0.70¹⁴ ≈ 0.7% (no attempt ever funds; P(pass) ≈ 0.30 at 0.025 R), and the 3-year simulation shows 3.6–5.1%.
- **A zero failure count is not zero probability.** At 252 days the defensible statement is "< 0.04% (95%)".
- **"Losing the budget" is the wrong risk metric anyway.** P(net ≤ 0 after a year) is 50–53%.

### B2. "92–97% probability of first payout" (1-Step 10K £500 + Instant 4K £500)

**Configuration:**
- two ring-fenced legs;
- Z0c; 1.25% risk;
- re-buys funded by each leg's own cash;
- coupling either a shared daily signal (realistic) or independent signals.

**Code:** `run_audit.section_jobs("B2")`; original `run_experiments.e11_portfolio`.

| Cell (20,000 paths) | P(any first payout) [95% CI] | E[net] | Median net | P(net > 0) | Median first payout | **P(got a payout but ended net ≤ 0)** |
|---|---|---|---|---|---|---|
| Shared signal, study conventions | 95.2% [94.9, 95.5] | £303 ± 8 | −£1 | 50.0% | £167 | **45.2%** |
| Shared signal, corrected | 94.4% [94.0, 94.7] | £203 ± 7 | −£98 | 46.4% | £166 | **48.0%** |
| Independent, corrected | 95.9% [95.6, 96.2] | £217 ± 6 | +£64 | 53.2% | £166 | 42.6% |
| Instant 4K alone (£500) | 92.4% [92.0, 92.8] | £69 ± 3 | +£15 | 50.7% | £166 | 41.7% |

**Independent calculation:**
- One Instant 4K attempt pays a first Reward with p ≈ 0.57 (exact DP 0.6072 at no cost).
- £500 buys ≥ 3 attempts, plus re-buys from Rewards: 1 − 0.43³ ≈ 0.92 from that leg alone.
- With the 1-Step leg, independent coupling gives 1 − 0.08 × 0.41 ≈ 0.97.

**Verdict:**
- **The number is real.**
- **The economic reading is not.** It is the probability that one of several cheap tickets pays *something* (median £166). Nearly half of those paths still end the year at a loss.
- Only one Instant account may be active at a time. The sequence is legal but is exactly the repeat-purchase pattern the conduct rules target.

### B3. Route C: £3,340 expected annual net cash

**Configuration:**
- FTMO 1-Step 70K (£1,500 sub-budget) + 1-Step 10K (£500) + 2-Step 10K (£500);
- one signal shared by all accounts;
- 1.25% risk; 252 days; 20,000 paths.

**Code:** `run_audit.section_jobs("B3")`; original `run_experiments.e11_portfolio` (legs simulated separately, then coupled).

| Trade model | E[net] | Median | p10 | P(net > 0) | E[net] 90 d / 180 d |
|---|---|---|---|---|---|
| **S1 iid bootstrap, full sample** (study's input) | **£3,334 ± 50** (reproduces £3,340) | −£486 | −£1,899 | 48.1% | −£414 / £745 |
| S1 **chronological replay** (keeps the 2016–19 regime together) | £2,761 ± 43 | −£1,127 | −£1,965 | 42.9% | −£605 / £55 |
| S1 discovery-period trades only (2016–21) | **£638 ± 34** | −£1,682 | −£2,041 | 28.6% | −£718 / −£336 |
| Zero alpha (Z0c), study conventions | £2,048 ± 42 | −£1,032 | −£2,032 | 42.5% | −£537 / £315 |
| **Zero alpha, corrected model** | **£1,599 ± 39** | −£1,334 | −£2,041 | 39.0% | −£585 / £142 |

**Decomposition:**
- About £1,600–2,000 of Route C is the **contract option**, which needs no trading edge but needs the A4 conditions.
- About £1,300 is **S1's assumed edge**, which is unvalidated (D).
- **The median outcome is a loss of about £1,000–1,700 in every variant.**
- **Sensitivity:**
  - S1 − 0.05 R on a single 70K leg: £2,071 → £299 (F);
  - 10% of losses gapping to −3R: every leg strongly negative.

**Verdict:** the number is reproducible; the purchase justification is REJECTED.

### B4. Negative 90-day but positive 365-day results

**Exact DP, one purchase, literal withdrawal** (`results/B4.json`). Each cell is E[net] with P(first payout) in brackets:

| Product, p | Day 21 | Day 42 | **Day 63 (≈ 90 d)** | Day 126 (≈ 180 d) | Day 252 (≈ 365 d) | Median day of first payout |
|---|---|---|---|---|---|---|
| 1-Step 70K, p = 0.4875 | −£419 (0.1%) | −£263 (6.1%) | **−£35** (12.1%) | £569 (20.3%) | £899 (21.3%) | 58 |
| 2-Step 70K, p = 0.4875 | −£456 (0.0%) | −£430 (1.1%) | **−£345** (4.3%) | £40 (12.8%) | £506 (17.5%) | 92 |
| Instant 20K, p = 0.4875 | −£361 (28.4%) | −£97 (44.6%) | **£39** (50.0%) | £174 | £189 | 20 |

**Cause: pure timing.**
- The fee is paid on day 0.
- Cash needs evaluation time plus ≥ 10 funded trading days plus processing. The median first payout is on trading day 58 (1-Step) or 92 (2-Step).
- E[net](t) is monotone, and the DP has no sampling error.

**Verdict: VALIDATED (genuine).** Strategy-independent, and not an artefact. It also means **any 90-day cash target is unlikely to be met**.

### B5. Negative minimum trading edge for some FTMO products

**Exact single-attempt break-even net edge per trade** (lattice DP, literal withdrawal; bisection on p; `results/B5.json`):

| Product | Exact break-even edge (R/trade) | Engine E14 (£1,000 budget, re-buys) |
|---|---|---|
| 1-Step 10K | **−0.078** | −0.056 |
| 1-Step 70K | **−0.083** | −0.073 |
| 2-Step 10K | **−0.051** | −0.025 |
| 2-Step 70K | **−0.056** | −0.041 |
| Instant 4K | **−0.043** | −0.034 |
| Instant 20K | **−0.058** | −0.056 |

**Meaning:** a trader who *loses* up to 0.04–0.08 R per trade still has positive expected cash, because the loss per attempt is capped at the fee while the payoff is an option on the allowance.

**Why the two columns differ:** the engine's E14 uses re-buys and the continuous cost model, so it is less negative (re-buys at a negative edge dilute the value).

**Sensitivity:** subtract the verified FX adjustment (0.007 R) and any slippage tail directly from these margins.

**Verdict:** the mathematics is VALIDATED; the real-world opportunity is CONDITIONAL.

---

## C · Product rules: rechecked against current official sources

See `C_FTMO_RULE_RECHECK_2026-10-14.md` for the full table, with verbatim quotes and URLs.

**Confirmed (VERIFIED and correctly modelled):**
- targets;
- minimum days;
- daily loss on intraday equity from the 00:00 CE(S)T balance (hard breach);
- 1-Step EOD trailing max loss with full reset after a Reward;
- 2-Step static max loss;
- Instant closed-balance trailing with no reset;
- 50% / 30% consistency (Consistency replaced the Best Day rule for 1-Step orders from 12 Oct 2026);
- 14-day first Reward;
- $20 minimum;
- 90% / 80% splits;
- 2-Step refund;
- all EUR list prices.

**Corrections and new findings:**
1. **Missing cost:** 0.7% FX adjustment on realised P/L (GTC 5.3.4). Now in the corrected model.
2. **Partial withdrawal not offered.** The study's `keep_room` policy is not supported. The corrected model withdraws all profit.
3. **Material UNKNOWNs:**
   - the **FTMO Account T&C (funded contract) is not published** ("sample… on request"), so the grounds for refusing or reducing a Reward are unknown;
   - **US100.cash spread** not published (commission 0 VERIFIED);
   - **GBP checkout price** not public ("The Fee is stated in EUR");
   - Reward cadence after the first, and the processing time, are not guaranteed.
4. **Conduct and discretion (VERIFIED, material):**
   - "account rolling", "one-sided bets", "overleveraging" are forbidden (FTP);
   - "activities we deem analogous to gambling… at our sole discretion" (GTC 7.4);
   - "cancellation of all of your FTMO Accounts or rewards thereunder" (GTC 7.6.4);
   - termination without cause on 5 business days' notice (GTC 13.2.4);
   - "gap trading": no opening trades when major macro events "are scheduled";
   - ±2-minute news blackout on the FTMO Account and Instant.
   
   **A no-edge strategy re-bought after every failure is close to the plain meaning of "account rolling".**
5. **No FTMO product is removed** from the simulation set, because all mechanics are VERIFIED. **None may be ranked unconditionally,** because points 3 and 4 are material.
6. **Not re-checked here,** so they stay out of the verified commercial rankings:
   - futures firms;
   - Lucid (price UNKNOWN);
   - QT Instant (CONFLICTING);
   - FundedNext Rapid (availability CONFLICTING).

---

## D · S1 strategy provenance

| Item | Finding |
|---|---|
| Specification | `../STRATEGY_PREREGISTRATION.md` (frozen 2026-10-14, sha256 `aadcc535…`): ORB30-EOD. 09:30–09:59 ET range; entry on the first 1-min close beyond it, 10:00–11:59; stop at the opposite side; exit 15:55; one trade a day; skip if the range is < 0.1% of price |
| Origin | **Not new research.** It is a new parameterisation of the **opening-range-breakout family** studied in P802–P834 (Sept 2026). That programme ended with P834's pre-registered 52-instrument test: +0.0014 R, day-clustered t +0.36, "**Nowhere this study can defend. Verdict A**". Also: P818, "best of 6,510 cells t = 2.61… net-negative"; P810, post-publication +0.0173 R (t 0.89). The S1 choices (30-minute range, wide opposite-side stop, end-of-day exit) were made with knowledge of P807 ("wide side beats narrow") and P809 (opening drift). **The effective multiple-testing family is in the thousands. The Holm correction over 3 strategies understates it.** |
| Overlap with the six rejected US100 configurations | **None in rules.** P0–P5 were session fair-price *reversion* rules (`us100-cfd-proxy-screen/PROXY_RESEARCH_PROTOCOL.md`, sha `aeb216a9…`). **Same data file** (LSE NQ.F 1-min) as the rejected E-LSE-2 screen, which was used for different rules. |
| Data | LSE `NQ.F` continuous 1-min bars, 2016-05-29 → 2026-09-30, 3,604,213 bars. Vendor licence UNVERIFIED; roll method undocumented; bars, not ticks. |
| Period and trades | 2,390 trades: discovery 2016–21 n = 1,291; validation 2022–23 n = 472; holdout 2024 → 2026-09 n = 627 |
| Gross expectancy | +0.0525 R (full) |
| Net expectancy | **+0.0279 R, s.e. 0.0231, t = 1.21** (full) |
| By split | Discovery −0.0129 (t −0.41); validation +0.0764 (t 1.47); **holdout +0.0755 (t 1.66; bootstrap p 0.038; Holm 0.114)** |
| Execution | Next-bar-open entry +1 tick; stop exit +2 ticks; time exit +1 tick; 0.62 pt commission (MNQ). Mean cost 0.0245 R/trade. **The median stop widened from 43 points (discovery) to 132.5 (holdout).** Fixed point costs in R therefore fell about 3× over the sample, mechanically flattering later periods. **No trade lost more than 1.14 R:** bar replay cannot show gaps or slippage tails. |
| Outlier dependence | Top 1% of trades (24) = +113.5 R, against a total of +66.8 R. **Without them the mean is −0.020 R. Without the top 5% it is −0.127 R.** |
| Concentration | 2024 = 54% of net. 2016–2019 all negative (−42.3 R). Maximum chronological drawdown **45.7 R**. |
| Venue transfer | Measured on CME NQ with MNQ costs. FTMO trades the US100.cash CFD (spread unpublished, 0.7% FX adjustment, news and gap-trading rules). **Net R at FTMO is unmeasured.** |
| **Classification** | **UNVALIDATED.** It fails 3 of 5 pre-registered criteria and comes from an already-rejected family. Its positive performance assumptions must not justify any purchase. |

---

## E · Independent cash-flow reconciliation

### Checks run

**Every transition was checked on every path:**
- purchase only with no open account, with cash ≥ fee, and at exactly the fee;
- phase pass and funding only on an open account;
- Reward request only on a funded account with ≥ 10 funded trading days in the cycle, a positive amount, and not leaving equity at or below the limit;
- receipt exactly 2 (+ delay) days after its request, equal to split × gross (+ the 2-Step fee refund once);
- denial closes the account and pays nothing;
- running totals and path totals agree;
- net = received − fees.

### Results

| Scenario (3,000 paths each) | Paths with any error | Purchases | Failed evaluations | Funded | Funded breached before a Reward | Rewards received | Accounts with ≥ 2 Rewards | Denied |
|---|---|---|---|---|---|---|---|---|
| 1-Step 10K £1,000, corrected | **0** | 14,042 | 8,553 | 3,424 | 1,112 | 4,485 | 1,117 | 0 |
| 1-Step 10K £1,000, study conventions | **0** | 13,545 | 7,980 | 3,559 | 1,126 | 4,886 | 1,215 | 0 |
| 2-Step 10K £1,000 (refund path) | **0** | 10,146 | 6,219 | 1,474 | 324 | 3,294 | 711 | 0 |
| Instant 4K £500 | **0** | 16,339 | n/a | (instant) | 6,581 | 13,935 | 3,475 | 0 |
| 1-Step 10K, 25% denial, +5-day delay | **0** | 14,244 | 8,374 | 3,720 | 1,165 | 2,765 | 698 | 888 |
| 1-Step 10K + Instant 4K, shared signal | **0** | 29,808 | 8,140 | 3,482 | 7,358 | 19,104 | 4,792 | 0 |

**Original engine, unmodified `pcae`** (400 logged paths each for 1-Step 10K, 2-Step 10K and Instant 4K, £1,000):
- **0 paths with errors;**
- `reconcile()` maximum |Δ| ≤ 2.3 × 10⁻¹³.

### Worked examples (corrected model, 1-Step 10K, £1,000; full ledgers in `results/E.json`)

**Repeated withdrawals and replacement (path 0):**

| Day | Event | Amount | Cumulative |
|---|---|---|---|
| 0 | Purchase | £66.72 | fees £66.72 |
| 55 | Evaluation breach | — | — |
| 56 | Purchase | £66.72 | fees £133.44 |
| 84 | Funded | — | — |
| 94 | Request | gross £710.13 | — |
| 96 | **Received £639.12** (= 0.9 × 710.13) | | received £639.12 |
| 119 | Request | £283.07 | — |
| 121 | Received £254.76 | | received £893.88 |
| 140 | Funded breach | — | — |
| 141 | Purchase (replacement) | | … |
| end of path | — | — | **net +£1,041.08** = £1,307.96 − £266.88 |

**The day-55 breach is a verified rule at work.** The trade that day was a *winner* (+0.97 R). From a balance of −£845 its floating low (−0.42 R) touched −£898, below the −£870 trailing limit. FTMO tests the max loss on equity including floating P/L, so the account was breached even though it closed that day higher.

**Other path types:**
- **Failed evaluation then replacements** (path 1): breaches on days 76, 169 and 246 → net −£266.88 (4 fees, nothing received).
- **Funded account terminated early** (path 5): funded on day 97, breached on day 118 before any Reward; funded again on day 145, breached on day 175 → net −£400.32.
- **Funded with no payout yet** (path 4): five failed evaluations, then funded on day 251 → net −£400.32 at the horizon.
- **2-Step refund** (path 0 of the 2-Step run): first Reward of gross £710.13 → received £643.27 = 0.8 × 710.13 + £75.17 refund.
- **Denial** (1-Step 10K, 25% denial, +5-day delay, path 0): request of £315.62 on day 120 → denied on day 127, account closed, nothing paid. A new purchase follows on day 128.

---

## F · Stress tests

**Settings:** corrected model, £1,000 budget, 20,000 paths (`results/F.json`). Values are E[net].

| Stress | 1-Step 10K | 1-Step 70K | 2-Step 70K |
|---|---|---|---|
| **Base (corrected, 0.025 R)** | **£183 ± 5** | **£1,143 ± 29** | **£250 ± 20** |
| Higher spread, 0.04 R | £61 | £618 | −£106 |
| Higher slippage: 10% of losses gap to −3R | **−£724** | **−£767** | **−£731** |
| Lower frequency (half the trading days) | £6 | £382 | −£351 |
| Delayed withdrawals (+21 days) | £65 | £738 | −£84 |
| Reduced payout reliability (25% denied) | −£34 | £205 | −£361 |
| More conservative sizing, 0.75% | **−£56** | **−£67** | **−£544** |
| More conservative sizing, 0.50% | **−£90** | **−£513** | **−£604** |
| Rule change: split −10 points | £127 | £898 | £113 |
| Strategy: S1 chronological replay | £290 | £2,071 | £2,084 |
| Strategy deterioration: S1 chronological − 0.05 R | −£108 | £299 | £22 |
| Heavy tails, correlated failures, rule changes: original E7, E9, E18 | (`../14_…`) | | |

**The conservative-sizing result is the most important new finding.**
- The positive EV exists **only at aggressive sizing.** Below about 1% risk, every product is negative even at zero alpha.
- The option needs variance to reach the target before costs bleed the account.
- So the "opportunity" requires exactly the behaviour (maximum recommended risk, repeated re-purchase) that the firm's discretionary rules police.

---

## G · Final verdicts

| # | Positive-EV claim (original location) | Verdict | Reason |
|---|---|---|---|
| 1 | FTMO contracts give positive EV at zero alpha (`05`, `17` Q1) | **CONDITIONAL** | Mathematically genuine: exact DP, closed form and three implementations agree. Real only if c_eff ≲ 0.03–0.06 R, losses capped near 1R, risk ≥ 1.25%, and Rewards honoured. None is verified. |
| 2 | 1-Step 70K: £1,538 at zero alpha (£1,000) | **CONDITIONAL** (overstated) | Corrected £1,143 (−26%). Survives 0.061 R only marginally (£69 ± 19) and 25% denial (£205). Fails gap tails and conservative sizing. |
| 3 | 1-Step 10K: £249 at zero alpha; "safest downside" | **CONDITIONAL** (weak, overstated) | Corrected £183. Negative at 0.061 R, at 25% denial and below 1% risk. |
| 4 | 2-Step 70K: £437 at zero alpha | **REJECTED** (at zero alpha) | Corrected £250; negative under every single stress except a split cut. |
| 5 | Instant 4K: £63 (£1,000) / £36 (single); "Route A" | **MODEL_ARTEFACT** | Corrected £7 / £22. The value came from the missing FX cost and unsupported partial withdrawals; negative with 5% gap tails. |
| 6 | Instant 20K: £538; "Route B" | **CONDITIONAL** (weak) | Corrected £359 (£1,000) / £192 single. Negative at 0.061 R or 25% denial. |
| 7 | "0% budget exhaustion at ≥ £500" (`12`, `17` Q11) | **MODEL_ARTEFACT** | Reporting error at £500 (2.7%); horizon artefact at £1,000 (< 0.04% in 1 year, 3.6–5.1% over 3 years). |
| 8 | "92–97% P(first payout)" for 1-Step 10K + Instant 4K (`11`, `17` Q7) | **MODEL_ARTEFACT** (metric) | The number reproduces (94–96%), but 45–48% of those paths end net ≤ 0 and the median first payout is £166. It is not evidence of a good route. |
| 9 | Route C: £3,340 per year (`15`, `17`) | **REJECTED** (as justification) | Reproduces (£3,334 ± 50). About £1,300 of it is S1's unvalidated edge; median −£486 to −£1,334 across variants; discovery-era S1 gives £638. |
| 10 | Negative 90-day / positive 365-day (`15`, `17` Q12) | **VALIDATED** | Exact DP; a timing effect. |
| 11 | Negative minimum edge for FTMO (`05` §5, `17` Q8) | **VALIDATED** (mathematics) / CONDITIONAL (practice) | Exact break-even −0.043 to −0.083 R/trade (single attempt). |
| 12 | S1 as a positive-expectancy strategy (`06`, `07`, every S1 row) | **REJECTED** as an edge (UNVALIDATED) | t = 1.21; negative without its top 1% of trades; a re-parameterised member of a rejected family. |
| 13 | S1 × FTMO 2-Step / 1-Step scorecard rows ("CONDITIONAL") | **REJECTED** | Inherit item 12. Chronological S1 − 0.05 R: £22 on 2-Step 70K. |
| 14 | Futures plans (all negative) | **REJECTED** (unchanged; not re-run) | Original evidence stands. |
| 15 | Lucid break-even fees | **INCONCLUSIVE** | Prices UNKNOWN. |

### G4 · Corrected account-strategy scorecard

**Status: no row is an executable recommendation.**

| Rank | Firm / product | Cost (EUR → GBP, ASSUMED) | Strategy | Risk | Corrected E[net], one purchase | Corrected E[net], £1,000 | Breaks at | Evidence grade | Recommendation |
|---|---|---|---|---|---|---|---|---|---|
| 1 | FTMO 1-Step 70K | €499 → £421 | Card Z (zero-alpha benchmark) | 1.25% | £639 ± 22 (median −£421) | £1,143 ± 29 (median −£843; 68% exhausted) | 0.061 R + gaps; < 1% risk; 25% denial + delay | STRUCTURAL BENCHMARK | **CONDITIONAL — NO PURCHASE until gates G1/G2 pass** |
| 2 | FTMO 1-Step 10K | €79 → £67 | Card Z | 1.25% | £85 ± 3 (median −£67) | £183 ± 5 (median −£50) | 0.061 R; 25% denial; < 1% risk | STRUCTURAL BENCHMARK | **CONDITIONAL** (weak) |
| 3 | FTMO Instant 20K | €749 → £633 | Card Z | 1.25% | £192 ± 7 (median +£138) | £359 ± 12 | 0.061 R; 10–25% denial | STRUCTURAL BENCHMARK | **CONDITIONAL** (weak) |
| 4 | FTMO 2-Step 70K | €540 → £456 | Card Z | 1.25% | (study £405; not re-run single) | £250 ± 20 | 0.04 R; any denial; gaps | STRUCTURAL BENCHMARK | **NO PURCHASE** |
| 5 | FTMO Instant 4K | €169 → £143 | Card Z | 1.25% | £22 ± 1 | £7 ± 3 | any gap tail; 0.061 R | STRUCTURAL BENCHMARK | **NO PURCHASE** |
| — | Any FTMO product | — | Card A (S1) | 1.0–1.25% | — | — | — | UNVALIDATED | **NO PURCHASE** (no validated strategy) |
| — | All futures firms, Lucid, QT | — | any | — | — | — | — | — | **NO PURCHASE** (negative / unknown / conflicting) |

### G5 · Revised purchase decision

**NO PURCHASE.** The previous decision stands and is strengthened.

- **What Aurum has:** a real mathematical property of FTMO's contract, a fee-capped option on the drawdown allowance.
- **What Aurum does not have:** a business. After the verified FX cost, its value at the study's assumed cost is about **£85 per £67 attempt** (1-Step 10K) or **£640 per £421 attempt** (1-Step 70K).
- **The median participant loses the fee.**
- **The value disappears** at modestly worse costs, with realistic slippage tails, at conservative sizing, or with 10–25% payout refusal.
- **No validated strategy exists.**

### G6 · The single highest-value next experiment

**Measure FTMO's effective execution cost distribution on US100.cash, in R, at the strategy's stop distances, on the free demo.** No purchase is involved; the operator must sign up for the Free Trial.

**What to record** (ledger fields, as in `../18_…` plus the tail fields):
- spread at entry;
- entry and stop-fill slippage;
- **the share of stop-outs that fill beyond 1.2 R and beyond 2 R**;
- the 0.7% FX adjustment as shown in the account statement.

At least 40 round trips.

**Why this one:** the corrected model changes sign inside the plausible range of exactly these two numbers (A4, F):

| Measured | Decision |
|---|---|
| Effective cost ≤ 0.03 R **and** no fill beyond 2 R | The contract option survives on 1-Step 70K / 10K. Proceed to the conduct and contract questions. |
| Effective cost ≥ 0.05 R **or** gap fills ≥ 5% of losses | **Close the FTMO line of work.** |

**Not substitutes:**
- Requesting the FTMO Account T&C sample from FTMO is an outward contact, and the operator's call.
- Forward-testing S1 is far slower (≈ 470 trades ≈ 2 years).

---

## Errata to the original documents (the originals are not edited; a banner points here)

| Document | Statement | Correction |
|---|---|---|
| `12_…` "Reading the table"; `17_…` Q11 | "P(exhausted) = 0% for 1-Step 10K at every budget ≥ £500" | 2.7% at £500 (the engine's own E15 output). 0/10,000 at £1,000 within 252 days means < 0.04% (95%), rising to 3.6–5.1% over 3 years. |
| `05`, `10`, `12`, `15`, `16`, `17` | Zero-alpha E[net] for FTMO products | Overstated: seed +5–7% (1-Step, Instant); missing 0.7% FX adjustment; unsupported partial withdrawal. Corrected values in A4. |
| `09_…` | `keep_room` partial withdrawal policy | Not supported by FTMO's Reward text. The literal rule is a whole-profit withdrawal. |
| `17_…` Route A (Instant 4K +£36) | — | Corrected +£22 single (median +£11); negative with 5% gap tails → NO PURCHASE. |
| `11_…`, `17_…` Q7 | "P(any first payout) 92–97%" | Correct number; 45–48% of those paths end net ≤ 0; the median first payout is about £166. |
| `08_…` | "EV rises with risk up to the cap" | Confirmed, and its corollary was missing: **every product is negative at ≤ 0.75% risk**. |
| `17_…` Route C | £3,340 | Reproduces, but rests on S1 (unvalidated); corrected zero-alpha component £1,599. |
| `03_…`, `13_…` | FTMO costs | The 0.7% FX adjustment (GTC 5.3.4) was omitted. The FTMO Account T&C is unpublished: material UNKNOWN. |

---

**Files changed outside `audit/`:** a one-line banner was prepended to `README.md`, `12_BUDGET_ALLOCATION.md`, `16_FINAL_ACCOUNT_STRATEGY_RANKINGS.md` and `17_CAPITAL_ACQUISITION_DECISION.md`. Nothing else outside `audit/` was modified. Their pre-audit SHA-256 values are in `ORIGINAL_EVIDENCE_SHA256.txt`.

**Reproduce:**

```
cd audit
python exact_dp.py dp_results.json
python run_audit.py            # A3, A4, B1–B5, F  (~15 min on 4 cores)
python reconcile_ledgers.py    # E (needs numpy and scipy for the engine part)
python summarise_audit.py      # results/AUDIT_TABLES.md
```
