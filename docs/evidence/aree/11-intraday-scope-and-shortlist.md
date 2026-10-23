# AREE — Intraday Scope Correction and Revised Top-Five Shortlist

**Date:** 2026-10-23. **Trigger:** the owner's permanent scope correction.

**Aurum researches intraday strategies** in:
- XAUUSD;
- US100 and US500;
- major FX;
- liquid futures and indices.

Positions open and close within the trading day.

**Stocks and ETFs are supporting evidence only.** They count only when
they explain or validate a mechanism that is then tested intraday in a
target market. No stock picking, no overnight or multi-day optimisation.

**What this document does not change:**
- No evidence was deleted or rewritten.
- S01 and S02 files are unchanged.
- No experiment was run for it.
- Every candidate below needs its own preregistration and the owner's
  approval before any run.

## 1. Consequences for existing work

| item | status under the corrected scope |
|---|---|
| **S02 five-session SPY−TLT design** (`10`, frozen, not run) | **DEPRIORITISED. The approval request is withdrawn.** The design, provenance (`09`), causality audit, power simulation and the P904 raw-price finding (RE-17) are kept as background research. **It will not be run merely because it is ready.** Its multi-day, overnight, ETF-spread implementation fails the scope |
| S01 OPEN_DRIFT findings and the `08` correction (SPY drifts too; the stop/R wrapper loses signal) | Preserved. OPEN_DRIFT is intraday and stays in the shortlist (C5) |
| SPY/QQQ 1m cache (2008–2022) | Supporting data for US500/US100 mechanisms only |
| Old shortlist (`02`) and papers (`03`) | Re-scored below. `02` and `03` are left as written |

**Does rebalancing have a defensible intraday expression?** Plausibly
yes, in two places. Both are hypotheses, not effects.
1. **Equity index, last hour of month-end** (C2). Calendar rebalancers
   commonly execute at or near the month-end close. If pressure exists,
   it should show as a last-hour index move conditioned on month-to-date
   stock−bond drift. It is tradeable in ES/NQ before the close.
2. **FX at the month-end 4pm London fix** (C1). Foreign holders of US
   equities rebalance currency hedges at the WM/Reuters fix. Melvin &
   Prins (2015) report that month-to-date equity appreciation predicts
   currency moves into the month-end fix.

**If both fail, the MONTH_END family is archived** as background research.

## 2. Data facts (probed 2026-10-23, not assumed)

| instrument (vendor symbol) | 1-minute history | notes |
|---|---|---|
| XAUUSD (`XAU/USD`) | **from at least 2009** | dealer-quote stream. M83: quote-process artefacts. Ticks only from 2026-04 (`lse-audit`) |
| Gold futures (`GC.F`) | **from 2016** (2009 empty) | continuous contract; roll handling undocumented |
| US500 futures (`ES.F`) | **from 2016** | **volume semantics unverified**: 11 contracts in the 09:30 ET minute on 2016-06-01 is far below real ES volume |
| US100 futures (`NQ.F`) | **from 2016** | same caveat. Used by volta E-LSE-2 |
| EUR/USD, GBP/USD, USD/JPY | **from at least 2009** | FX tick history with bid/ask from 2009 (`lse-audit`: 36.5bn FX ticks), so spreads are *measurable* |
| SPY, QQQ (supporting) | 2005 → (cached 2008–2022) | `lse.guard` refuses pre-2008 (reserve) and 2023+ |
| US500/US100 CFD candles (`US500/USD`) | **none** (404) | the FTMO-like CFD feed exists only as NAS100 ticks from 2025-12 (volta) |

## 3. Re-ranking method

Each candidate is scored 0–3 on the owner's eight criteria (24 maximum):
1. intraday applicability (IA);
2. mechanism strength (MS);
3. data quality for the target market (DA);
4. expected information gain (IG);
5. independent-validation feasibility, i.e. untouched data (VF);
6. realistic execution cost (EC);
7. prop-rule compatibility (PF);
8. potential to improve existing Aurum strategies (IE).

The scores are AREE's judgement, recorded so they can be challenged.

| candidate | IA | MS | DA | IG | VF | EC | PF | IE | **total** | gate |
|---|---|---|---|---|---|---|---|---|---|---|
| **C1** FX month-end 4pm-fix hedge rebalancing | 3 | 3 | 2 | 3 | **3** | 2 | 3 | 1 | **20** | **PEI-Q1 boundary** (§4) |
| **C2** US500/US100 month-end last-hour rebalancing pressure | 3 | 3 | 2 | 3 | 2 | 3 | 2 | 1 | **19** | none |
| **C3** XAUUSD session-extreme failed breakout (DOC-24) | 3 | 1 | 2 | 2 | 3 | 2 | 3 | 2 | **18** | **PEI-Q1 boundary** (gold) |
| **C4** US500/US100 market intraday momentum (first → last half-hour) | 3 | 2 | 3 | 1 | 2 | 3 | 3 | 1 | **18** | none |
| **C5** US100/US500 OPEN_DRIFT (phenomenon-first) | 3 | 2 | 2 | 2 | 1 | 1 | 3 | 3 | **17** | owner: FTMO cost measurement |
| morning-move continuation (old #3) | 3 | 2 | 2 | 1 | 1 | 2 | 3 | 2 | 16 | folded into C5 as a preregistered secondary |
| gap fade at the US open (old #4) | 3 | 1 | 3 | 1 | 2 | 2 | 3 | 0 | 15 | reserve |
| intraday periodicity transfer (paper P-3) | 3 | 1 | 3 | 1 | 2 | 1 | 2 | 0 | 13 | reserve |
| **S02 five-session SPY−TLT** | 0 | 3 | — | — | — | — | 0 | 0 | — | **out of scope** (multi-day, ETF spread) |

Ties are broken by IG, then IE.

**Untouched data is the main differentiator.**
- US equity-index intraday calendars are heavily read: P808, P834, P904,
  P911.
- FX month-end fix behaviour and gold failed breakouts have **never been
  studied by Aurum**. They support clean explore → validate → holdout
  partitions.
- That is why C1 and C3 outrank the US-index candidates, despite their
  gates.

## 4. The revised top five

### C1 — FX month-end hedge rebalancing at the 4pm London (WM/Reuters) fix

| | |
|---|---|
| Target instruments | EUR/USD, GBP/USD, USD/JPY, AUD/USD (FX majors); CME 6E/6B/6J as a futures venue |
| Intraday mechanism | Foreign investors hold hedged US-equity exposure. When US equities rise over the month, the USD exposure to hedge grows, and hedgers sell USD at the month-end 4pm fix (and the reverse). That is predictable, mandated flow at a known minute |
| Pre-entry signal | Month-to-date total return of the S&P 500 (SPY total return, supporting data) through the **previous** day's close, plus an optional same-day value at 14:00 London. Entry about 14:00–15:00 London on the last trading day; exit at or just before 16:00 London (the fix window is 15:57:30–16:02:30 since 2015) |
| Prior evidence | **Melvin & Prins (2015)**, *Equity hedging and exchange rates at the London 4pm fix*, J. Financial Markets 22:50–72, doi:10.1016/j.finmar.2014.11.001: equity appreciation over the month predicts currency depreciation before the month-end fix. **Evans, O'Neill, Rime & Saakvitne (2018)**, *Fixing the Fix?*, FCA Occasional Paper 46: the 2015 window lengthening changed spreads and price impact around the fix. **No Aurum test exists** (P911 FX_OPEN and P817 FX-ORB concern opening effects, not fix flows) |
| Required data | LSE FX 1m (2009+, verified) and FX ticks with bid/ask (2009+, for measured spreads); SPY daily total return (in hand); a London-time DST-aware calendar |
| Proposed experiment | **Gate first:** the owner confirms PEI-Q1's "London fix" scope is the LBMA gold (and silver) fix and excludes the WM/R FX fix. Then a preregistration (MP-1, MP-5, MP-6, MP-7 applied). **Primary:** slope of the pre-fix USD move on month-to-date equity return, pooled across pairs as one USD factor (the pairs are not independent). **Placebo:** the same window on non-month-end days. **Eras:** pre- and post-2015 fix reform reported separately (decay expected). **Partitions:** never read by Aurum, so explore 2009–2016, validate 2017–2021, holdout 2022–2026-09, one unlock, by the owner. **This needs a family-specific `lse.guard` table.** The current guard blocks 2023+ for every family because of P911's US-index holdout. That change itself needs owner approval, and it must not loosen any existing family's protection |
| Execution feasibility | **Good** for a few-hour intraday position: FX majors are among the cheapest instruments (FTMO FX commission about 0.45 bp a round trip plus spread; P910). Liquidity peaks at the fix, but so do spreads and price impact (Evans et al.). The exit must precede or avoid the fix window. **Frequency about 12 a year**: an overlay, not a payout engine |

### C2 — Month-end last-hour rebalancing pressure in US500/US100

| | |
|---|---|
| Target instruments | ES.F / NQ.F (US500/US100 futures). FTMO US500.cash/US100.cash for execution. SPY/QQQ 1m as supporting evidence 2008–2022 |
| Intraday mechanism | Calendar rebalancers (pensions, balanced and target-date funds) execute at or near the month-end close. After equities outperformed bonds month-to-date they sell equities into the close, and the reverse. This is the intraday expression of S02's mechanism |
| Pre-entry signal | S02's audited causal signal (month-to-date SPY−TLT total-return drift through the previous close), **plus** the same-day return to 15:00 ET. Position from 15:00 (or 15:30) ET to the close on the last trading day. A preregistered secondary covers the second-to-last day |
| Prior evidence | **P904:** H1 multi-day (sign-consistent, defective registration; raw-price defect, RE-17); A1 close-window continuation (unconditional; contradicted, absent in futures); H2 month-end liquidity (FAIL). **Harvey, Mazzoleni & Melone (NBER w33554):** a calendar signal concentrated at month-end. **The specific test, last-hour index return conditioned on month-to-date stock−bond drift, has never been run.** Its outcome windows were read unconditionally by P904 |
| Required data | SPY/QQQ 1m (cached); ES/NQ 1m 2016+ (volume caveat, §2); TLT daily with distributions (`09`) |
| Proposed experiment | **Preregistered S03, with the S02 machinery reused** (the signal, the causality audit, and falsifiers redesigned for intraday). **Primary:** slope of the last-hour index return on the signal, month-end days only. **Placebo:** the same window on non-month-end days with the same signal construction. **Dose response; quarter-end; legs not applicable.** **Instruments:** SPY 2008–2016 explore → SPY 2017–2022 and ES 2016–2022 check. Cross-instrument results are not independent. **Exploratory status:** the calendar was read by P904. Confirmation needs forward months |
| Execution feasibility | **Good:** flat by the close; the futures-firm flat rule (about 16:10 ET) is satisfied by a 15:59 exit. Measured close-window round trip: ES 0.41 bp, NQ 0.27 bp (P904). **Frequency 12–24 days a year: low.** CFDs cannot fill at the closing auction, so they exit before 16:00 |

### C3 — XAUUSD failed breakout of session extremes (Aurum spec DOC-24)

| | |
|---|---|
| Target instruments | XAUUSD; GC.F |
| Intraday mechanism | Stop-run rejection. A sweep beyond the Asian or London session extreme that fails back inside is liquidity-taking, not information, and partially reverses. This is Aurum's own founding gold spec, never confronted with data |
| Pre-entry signal | DOC-24 rules exactly as specified (trigger-candle close back inside; stop beyond the sweep extreme + buffer × ATR). Features observable at the trigger close |
| Prior evidence | **The only relative is P911 H3** (prior-day-extreme rejection on US indices): REJECTED, gross ≈ 0. M83: XAU dealer-quote artefacts in short-horizon features. **The prior is weak to negative. The value is closing the founding-spec chapter on its own market** |
| Required data | XAU/USD 1m (2009+); GC.F 1m (2016+) as a clean-print check; M90's measured XAU spread distribution |
| Proposed experiment | **Gate:** PEI-Q1's gold boundary. The 10:30 and 15:00 London LBMA fix windows are structurally excluded, the way `lse.guard` excludes reserved data. Then one preregistered V1 run: explore 2009–2016, validate 2017–2021, holdout 2022+ (family-specific guard, owner approval). Conditional research only if V1 gross > 0 in validation |
| Execution feasibility | Intraday, FTMO XAUUSD available, no swap within the day. Spreads are bimodal (M90), so cost must be session-specific. **Frequency:** several a week. Best of the five for payout cadence, *if* anything exists |

### C4 — Market intraday momentum in US500/US100

| | |
|---|---|
| Target instruments | ES.F / NQ.F; SPY 1m as supporting evidence |
| Intraday mechanism | Gao, Han, Li & Zhou (2018), JFE 129(2):394–414, doi:10.1016/j.jfineco.2018.05.009: the first half-hour return (plus the overnight return) predicts the last half-hour. Proposed causes: infrequent rebalancing and late-informed traders |
| Pre-entry signal | r(prior close → 10:00 ET), known at 10:00; position 15:30 → 16:00 |
| Prior evidence | P800 graded WEAK. **P904 A1** (a different signal, 09:30–15:30) found close-window continuation in ETFs to about 2016, **decayed** by 2021, and **absent in ES/NQ**. A strong negative prior, so the information is mainly about decay |
| Required data | SPY 1m 2008–2022 (cached; in-paper overlap 2008–2013); ES/NQ 1m 2016+ |
| Proposed experiment | Freeze the paper's rule. Report the in-paper years (SPY 2008–13), the post-publication years (SPY 2014–22) and the target futures (2016–22) separately. The paper's conditioners (volatility, volume, news days) become strategy-specific conditional research **only if** the base effect survives post-publication. Exploratory (calendar read by P904 A1) |
| Execution feasibility | Good: one 30-minute trade a day, flat by close, measured close costs 0.27–0.41 bp, fits every futures firm and FTMO |

### C5 — OPEN_DRIFT on US100/US500 (the existing lead)

| | |
|---|---|
| Target instruments | US100/US500 (FTMO .cash; NQ/ES futures); SPY/QQQ as supporting evidence |
| Intraday mechanism | Under-reaction to opening-auction information. The phenomenon is a signed drift from 09:35 to the close. **Morning-move continuation** (the old #3) is folded in as a preregistered secondary, with its correlation to OPEN_DRIFT reported |
| Prior evidence | P808, P911/P912 (INCONCLUSIVE; break-even 3.29 bp), S01 (no conditional structure; MDE 0.14–0.20 R), `08` (the phenomenon t 3.4 in-sample on ETFs; SPY and QQQ both drift; the stop/R wrapper loses about 2.2× signal-to-noise) |
| Required data | Forward data only, for validation. Historical US-index calendars are exhausted for this family |
| Proposed experiment | (a) **The owner's FTMO cost measurement** (P912 §C, frozen). It can terminate the family cheaply. (b) A **forward monitoring** preregistration of the phenomenon measurement (signed bp, full session, volatility weighting secondary) on US500/US100, with a futility rule. No more historical runs |
| Execution feasibility | Intraday, 1–2 trades a day, compatible with every venue. Economics hinge on the unmeasured CFD cost against a 1.7–3.3 bp break-even |

## 5. Recommendation and next step

- **Highest-ranked unblocked candidate: C2.** It also answers the owner's
  S02 question directly: does rebalancing have an executable intraday
  expression?
- **Highest-ranked overall: C1.** It has the only genuinely untouched
  multi-year data, in a target market. It is blocked on one fact AREE
  must not resolve by inspecting PEI-Q1: whether PEI-Q1's "London fix"
  includes the FX 4pm fix. C3 is blocked on the same boundary, for gold.

**Proposed sequence** (each step needs the owner's approval; nothing is
run before):
1. **Owner:**
   - confirm PEI-Q1's scope (LBMA gold/silver fix only, or also the WM/R
     FX fix?);
   - decide on a family-specific partition guard (needed for C1 and C3
     holdouts).
2. **AREE:** draft and freeze **S03 = C2**: provenance (ES/NQ volume
   semantics, the close timestamp), causality audit, synthetic power and
   falsifier simulation (MP-7). Submit for review, as with S02.
3. If the owner unblocks C1: draft S04 = C1. It is the most valuable
   validation opportunity in the queue.
4. In parallel, at zero AREE cost: the FTMO cost measurement (C5a).

## 6. Sources

- Melvin & Prins (2015), J. Financial Markets 22:50–72 —
  https://ideas.repec.org/a/eee/finmar/v22y2015icp50-72.html
- Evans, O'Neill, Rime & Saakvitne (2018), FCA Occasional Paper 46 —
  https://www.fca.org.uk/publication/occasional-papers/occasional-paper-46.pdf
- Gao, Han, Li & Zhou (2018) — https://profiles.wustl.edu/en/publications/market-intraday-momentum/
- Harvey, Mazzoleni & Melone, NBER w33554 — https://www.nber.org/papers/w33554

**Correction (2026-10-23, `s03_provenance.json`).** The ES.F volume caveat in §2 came from one bar. Median RTH volume is 1.7k–2.9k contracts a minute (2016–2022), which is plausible. The probe is left as written above.
