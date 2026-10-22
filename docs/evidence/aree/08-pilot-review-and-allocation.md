# AREE — Scientific Review of Pilot S01 and Next Research Allocation

**Date:** 2026-10-22.

**Inputs** (all committed):
- `04` (frozen preregistration);
- `05` and `pilot_s01_results.json` (S01 results);
- `power_audit_s01.json`;
- `design_study_open_drift.json` (new; EXPLORE-only power calibration,
  `design_study.py`);
- `inventory.json`;
- `eager:docs/evidence/p904/stage3_h1.json`.

**Rules held:**
- No new experiment was run.
- No CHECK, reserved, consumed or forward data was read.
- No frozen file was modified.
- Nothing of PEI-Q1's was touched.

The design study reads only EXPLORE (2008–2016), which S01 had already
read in full. **Its numbers calibrate designs. They are in-sample on
P808's calendar and are not evidence of an edge.**

---

## 1. The first pilot

| item | value | source |
|---|---|---|
| Strategy | **EDGE-OD-V1** (P911 `open_drift` defaults): d = sign(close 09:34 − open 09:30); market entry 09:35; stop 0.5×D20 from the fill; no target; exit 15:55; one trade per instrument per day | `04` §1 |
| Original hypothesis | Under-reaction to opening-auction information: the opening direction drifts to the close | P808; `inventory.json` AUR-S14 |
| Original gross / net (prior evidence) | P808 QQQ 2008–26: +5.3 bp to the close, t 2.99. P912 repaired CFD pre-holdout: gross +0.070 R, base +0.046 R (t 1.78), holdout +0.060 R | `eager:docs/evidence/p808/…`, `…/p912/06-…` |
| S01 gross / net | EXPLORE: gross +0.046 R (t 2.31), base +0.028 R (t 1.37), conservative +0.008 R. CHECK: gross +0.036 R (t 1.40), base +0.013 R (t 0.51), conservative −0.007 R | `05` §2 |
| Instruments, periods | SPY and QQQ, LSE 1-minute. EXPLORE 2008–2016, CHECK 2017–2022 | `04` §2–3 |
| Observations | 7,287 trades on 3,720 dates; EXPLORE 4,326 on 2,226 | `pilot_s01_results.json` |
| **Independent observations** | SPY/QQQ same-day R correlation **ρ = 0.52**. Variance design effect **1.50**, so EXPLORE's 4,326 trades carry the information of **~2,876 independent trades**. It is one bet per day, not two | `design_study_open_drift.json` decomposition |
| Failure mechanism | Not a defect (hash, leakage, partition and session audits pass). The **unconditional** rule is too small for its noise after cost. The **conditional** scan's minimum detectable difference (0.14–0.20 R) was 4–6× the base effect | `05` §1, §3 |
| Conditional hypotheses | 31 pre-entry cells: calendar (day of week, turn of month, opex); signal (strength, opening range, path consistency, opening volume); environment (gap alignment and size, volatility expansion and level, trend, prior range and return, location vs prior extremes); SPY/QQQ agreement | `04` §5 |
| Exploratory results | 0/31 survive Holm (min raw p 0.017 → Holm 0.51). 5 raw p < 0.05 against 1.55 expected under the null (correlated cells). The top cells' signs contradict the sibling-ORB priors | `05` §3 |
| Effect sizes / uncertainty | Unconditional EXPLORE base +0.028 R, SE 0.020, 95% block CI −0.009 … +0.066. Largest cell difference −0.098 R ± 0.041 | `05` |
| Execution-cost assumptions | **All ASSUMED.** Round trip / stop slippage in bp: gross 0/0, optimistic 0.3/0, base 1.0/0.5, conservative 2.0/1.0. One spread per round trip. No venue measured. Break-even 2.39 bp (EXPLORE) and 1.69 bp (CHECK) | `04` §4; `05` §2 |
| Genuinely new information? | **Yes, three items.** (i) The gross drift appears on exchange ETF prints, not only CFD quotes. Not independent: QQQ is P808's sample. (ii) Single-feature conditioning cannot rescue the rule at this sample size. (iii) **New in this review:** the trade wrapper (stop + R units) loses more than half the phenomenon's signal-to-noise (§1.2). **And one correction:** `05`'s "QQQ-only" reading is wrong for the phenomenon (§1.3) |

### 1.1 Why confirmation takes 10.5–398 years

**The formula.** For a one-sided 5% test at 80% power:

```
dates needed  =  ( (z_0.95 + z_0.80) × σ_date / μ )²     with z-sum = 2.486
years         =  dates needed / dates per year            (247 dates a year)
```

Here μ is the mean outcome per trade and σ_date is the effective
per-date SD, after SPY/QQQ dependence. In EXPLORE, σ_date ≈ 0.95 R for
every cost scenario: cost shifts the mean and leaves the spread
unchanged (`power_audit_s01.json`, MDE 0.0500 → 0.0501).

| scenario | μ (R per trade) | dates needed | years |
|---|---|---|---|
| gross | +0.0464 | ~2,580 | **10.5** |
| optimistic | +0.0422 | ~3,120 | 12.6 |
| base | +0.0276 | ~7,300 | 29.7 |
| conservative | +0.0075 | ~98,000 | **398** |

The required sample scales with **1/μ²**. Costs act only through μ:

- **Base costs** cut μ by 40%. That multiplies the years by
  (0.046/0.028)² ≈ **2.8**.
- **Conservative costs** cut μ by 84%. That multiplies them by ≈ **38**.

The 398 years is not a variance problem. It is a near-zero mean.

### 1.2 Separating the five limitations (EXPLORE, quantified)

| limitation | measured | contribution to the years |
|---|---|---|
| **Low signal strength** | per-trade signal-to-noise **0.043 gross** (+0.046 R against an SD of 1.08 R) | Sets the floor. Even the cleanest measurement of the phenomenon needs **~4.8 years** of two ETFs |
| **High variance** | SD 1.08 R per trade. A six-hour hold in R units of half a daily range. **Part of it is self-inflicted:** the stop exits 36% of trades and the R scaling adds noise. The signed, stop-free bp measurement has signal-to-noise **0.072 per date**, against **0.049** for the gross R trade | the trade wrapper costs **×2.2** (4.8 → 10.5 years) |
| **Low frequency** | one event per instrument per day, 247 dates a year. More entries per day would be the same daily event | fixed. Only new *independent* markets or forward time add events |
| **Dependence** | ρ(SPY, QQQ) = 0.52; design effect 1.50 | **×1.5.** Without it, gross would need ~7 years, not 10.5 |
| **Execution costs** | base −0.019 R; conservative −0.039 R per trade | **×2.8** (base) to **×38** (conservative) |

**Chain:**
- 4.8 years: the phenomenon, best measurement, both ETFs.
- × 2.2 for the trade wrapper → **10.5** (gross trade).
- × 2.8 for base costs → **29.7**.
- × 13.4 more at conservative costs → **398**.

### 1.3 Correction to `05` (recorded, not hidden)

`05` §2 said the drift "lives almost entirely in QQQ" and "points to
something Nasdaq-specific". That reading was taken from the S01 *trade*
(SPY −0.006 R). The *phenomenon*, measured directly in EXPLORE, is
present in both:

| instrument | 09:35 → 10:05 | 09:35 → 15:55 |
|---|---|---|
| SPY | +2.6 bp (t 3.07) | +4.6 bp (t 2.18) |
| QQQ | +3.5 bp (t 3.32) | +8.6 bp (t 3.67) |

SPY's drift is erased by the trade's stop and R scaling, not absent. This
is a measurement artefact of the same class as RE-6: the instrument
measured the wrapper, not the market. It is logged as **RE-16**.

---

## 2. Can the same hypothesis be tested more efficiently?

Each option was assessed on EXPLORE only. The verdict is about **design
efficiency**, never about profitability. Every option that would change
the *strategy* is a new version, with its own preregistration and
confirmation on data this study did not see.

| option | evidence | efficiency | valid without weakening standards? | verdict |
|---|---|---|---|---|
| **Primary statistic = the mechanism measurement**: signed gross drift in bp, 09:35 → 15:55, no stop | t 3.41 vs 2.31 (gross R) on identical days | **~2.2× fewer dates** | **Yes.** It is the quantity the hypothesis is about (P808's own statistic). It separates *phenomenon* from *trade*, as the brief's three-level distinction requires. No parameter is fitted | **ADOPT** for any confirmation of the phenomenon. The economic test stays a separate, second question |
| Shorter horizon (09:35 → 10:05) | signal-to-noise 0.075 vs 0.072. The mechanism predicts a front-loaded ramp (P809) | ~1.1× | Only if chosen before data. Here it was seen in EXPLORE, so choosing it now would be selecting on in-sample results | **Do not switch.** Keep the full session (the original hypothesis). Report 30 min as secondary, Holm k = 2 |
| Ex-ante volatility weighting (bars 0–4 range) | t 3.63 vs 3.41 | ~1.13× | Yes: the weights are known at 09:35 | **ADOPT as secondary** (one extra estimator, Holm) |
| Opening-move *size* as a continuous predictor | slope t 1.19 vs sign-only t 3.22, same target | **worse** | — | **REJECT.** The information is in the sign, not the size |
| More US index ETFs (IWM, DIA, sector ETFs) | ρ ≈ 0.5 even between SPY and QQQ | each adds well under one independent observation per day | valid but weak | **LOW VALUE.** More trades ≠ more independent evidence |
| Other markets with their own opening auctions (European, Japanese, Australian index futures or ETFs) | P911's GER40 transfer: +0.012 R (t 0.45), repaired +0.036 (t 1.21). Weak | potentially large: different clocks, so low same-day correlation | **Partly contaminated.** P817/P818/P834 ran the same direction signal (ORB) on 28–52 instruments 2016–2026. GER40's P911 holdout was read | **CONDITIONAL.** Only instruments and periods with no committed ORB or OPEN_DRIFT read; an inventory of those is needed first |
| Single-stock cross-section (idiosyncratic opening drift) | not measured | very large N per day | valid as a **mechanism** test. LSE's stock panel is **survivorship-biased** (phase2 D-2). Low prop relevance | **DEFER.** Mechanism only, high data cost |
| More entries per day | — | none | not independent | **REJECT** |
| Untouched data | Reserved SPY/QQQ 2005–07 ≈ 750 dates. Expected t at the in-sample signal-to-noise ≈ 0.072 × √750 ≈ **1.97** → **power ≈ 0.63**, lower after winner's-curse shrinkage. Forward data: ~247 dates a year | — | Yes. The reserve needs an owner unlock (MP-3) | **The reserve alone cannot confirm.** Reserve + ~2 years forward could, at the in-sample effect |

**Net assessment for OPEN_DRIFT.**
- **A better design exists for the phenomenon.** It is ~2.5× more
  efficient when the volatility weighting is added.
- **No valid design makes the *trade* confirmable in a useful horizon.**
  Costs dominate, and the only untouched data are a small reserve plus
  forward time.
- **Two facts about the wrapper:**
  - Signed drift net of a flat 2 bp round trip is still +4.6 bp
    (t 2.37, in-sample). The value loss is in the stop/R wrapper as much
    as in costs (inventory diagnosis **D**, poor exit design).
  - P911/P912's perturbation grid preferred a *tighter* stop (0.35×D20)
    on CFDs. The exit question is therefore **unresolved and
    conflicting**, not a free gain.
  - Any exit change is a V3 with its own preregistration.

---

## 3. The five-strategy rehabilitation shortlist

**Feasibility** = signal-to-noise per independent event × events a year,
plus untouched data. **Computed in gross terms, before costs (MP-6).**

| rank | family (inventory id) | original failure | mechanism worth investigating | data | strategy-specific conditional hypotheses | feasibility | smallest informative next experiment |
|---|---|---|---|---|---|---|---|
| **1** | **MONTH_END_REBAL** (AUR-S20) | P904 FAIL under its registration. The per-split 100-cluster guard made monthly cells unreadable (RE-8). The control GLD−TLT shared the TLT leg | Balanced-fund and pension rebalancing against equity–bond drift. Named payer. **Independent publication** (Harvey, Mazzoleni & Melone, NBER w33554) | LSE SPY, QQQ, TLT, IEF, GLD daily and 1m from 2005; P904's 2008–26 all read | Dose (month-to-date equity−bond gap). **Quarter-end > month-end** (the paper's prediction, never tested by Aurum). Volatility regime. The paper's threshold rule vs its calendar rule | **Highest signal-to-noise per event:** 63.4 bp gross, t 3.20 over 224 months → **≈ 0.21** (vs OPEN_DRIFT 0.07). Monotone dose quintiles −21 / +35 / +59 / +95 / +148 bp. **But 12 events a year:** confirmation at the in-sample effect ≈ 135 events ≈ 11 years; ~45 years at half the effect. Pre-2008 months were never read by P904, but **LSE coverage of TLT before 2008 is unverified** (only SPY/QQQ 1m from 2005 was probed). If 2005–07 exists, that is 36 months → expected t ≈ 0.21 × √36 ≈ 1.3 | **Falsification first, on 2008–2022, before any economics.** (a) A control with **no shared leg** (GLD−cash; and SPY−TLT in mid-month placebo windows). If the controls show the same effect, the mechanism dies. (b) A dose-response slope (1 df). (c) Quarter-end vs other month-ends. Gross power section per MP-6. About 1 preregistration + 1 run |
| 2 | OPEN_DRIFT (AUR-S14) | INCONCLUSIVE. Holm fails; tail and 2018 dependence; costs. S01: no conditional structure | Under-reaction at the open, now separated from the trade wrapper | SPY/QQQ 1m. Untouched: reserve 2005–07 (owner) + forward | Superseded by §2: use the phenomenon measurement first; conditioning comes later, if at all | Phenomenon signal-to-noise 0.072/date → ~4.8 years in-sample; reserve power ~0.63. Trade: 30–400 years | **No more historical runs.** Preregister a *forward* monitoring test of the phenomenon (bp, full session, volatility weighting secondary). Zero cost; accrues. Plus the **owner's FTMO cost measurement** (P912 §C), which can still kill the trade |
| 3 | Morning-move continuation (mirror of AUR-S15) | H2 reversion lost −0.103 R (t −2.59), worse than random direction | Large morning moves continue (consistent with S14 and Gao et al.) | SPY/QQQ 1m 2008–22 (a different instrument from P911's CFDs; same calendar) | Displacement size; agreement with the 09:35 sign; volatility regime | P911: about 75 events a year; per-date signal-to-noise ≈ 2.59/√601 ≈ 0.11 → ~7 years. **Likely the same bet as S14** | One run of the inverted rule, unchanged parameters, **plus the correlation of its daily P&L with S14**. Archive as a duplicate if ρ > 0.5 |
| 4 | Gap fade on ETFs (AUR-S17) | Never run (the CFD "gap" was an artefact) | Over-reaction to overnight information, liquidity at the open | SPY/QQQ 1m (real exchange gaps) | Gap size in D20 units; weekend gaps; with or against the prior trend | Unknown signal-to-noise. **Predicted to fail** (the continuation evidence) | One frozen rule. About a day of work. Archive either way |
| 5 | Failed breakout on gold (AUR-S03) | Never tested on gold; the index relative (P911 H3) was rejected | Stop-run rejection in a dealer market | XAU/USD candles 2006+; GC.F 2016+ | Session; sweep depth in ATR; level age | Unknown | **Blocked:** it overlaps PEI-Q1's London-fix territory. Waits for PEI-Q1's boundary |

**Ranking rationale.**
- **MONTH_END ranks first on information gain, not historical
  profitability:**
  - it has the strongest mechanism (a named, mandated payer);
  - its signal-to-noise per event is about 3× OPEN_DRIFT's;
  - it has an untested out-of-sample prediction (quarter-end) from an
    independent source;
  - a cheap falsification (the controls) can kill it.
- **Its economic relevance is limited:**
  - 12 events a year;
  - overnight holding, so FTMO-style accounts only;
  - a slow overlay, not a payout engine (P904 Phase 9).
- **OPEN_DRIFT ranks second.** Its remaining questions are best answered
  by forward data and the owner's cost measurement, not by more
  historical analysis.

---

## 4. The published research candidates

| | **P-1: Market intraday momentum** | **P-2: Rebalancing pressure** | **P-3: Intraday periodicity** |
|---|---|---|---|
| Source | Gao, Han, Li & Zhou (2018), JFE 129(2) 394–414, doi:10.1016/j.jfineco.2018.05.009 | Harvey, Mazzoleni & Melone (2025, rev. 2026), NBER w33554; SSRN 5122748 | Heston, Korajczyk & Sadka (2010), JF 65(4) 1369–1407, doi:10.1111/j.1540-6261.2010.01573.x |
| Claim | SPY first half-hour (+ overnight) return predicts the last half-hour. Stronger on volatile, high-volume, recession and news days. 1993–2013, plus 10 ETFs | When equities are overweight versus benchmark, funds sell equities and buy bonds: next-day equity about −17 bp. Concentrated at month-end, stronger toward quarter-end | Same-half-hour return continuation at daily multiples, for up to 40 days. **Cross-section of individual stocks** |
| Evidence level | (ii) predictability, plus a timing strategy | (ii); front-running discussed | (ii) cross-sectional; **ETF time-series use is a transfer hypothesis** |
| Aurum prior | P800 WEAK. P904 A1 (a different 09:30–15:30 signal): close-window continuation present in ETFs to ~2016, **decayed** by 2021, **absent in ES/NQ** | P904 H1: sign-consistent, defective registration (→ shortlist #1) | None |
| Replication requirements | Reproduce the paper's regression on SPY over the in-paper overlap; LSE 1m starts 2005. **2005–07 is reserved** because P-1's signal shares the open-drift information set. So a re-examination on 2008–13, then a separate post-publication read 2014–22. A "replication" claim requires the paper's exact return definitions | Rebuild the paper's overweight signal (equity−bond drift against a 60/40 benchmark). A calendar rule and a threshold rule. Next-day equity return. Exact replication needs their fund-flow proxies; **a partial replication** with price-only signals is what LSE supports | Not replicable on two ETFs (needs a cross-section). Only the transfer can be tested |
| Datasets available | LSE SPY/QQQ 1m (cached 2008–22); ES/NQ 1m 2016+ | LSE SPY, TLT, IEF daily/1m from 2005 | LSE SPY/QQQ 1m (cached) |
| Practical execution limits | Last-30-minute trade, flat by close: fits futures firms and FTMO. P904 measured close-window costs of 0.13–0.41 bp, **so cost is not binding; magnitude and decay are** | Overnight, about 12 times a year: FTMO-style only, swaps apply. Front-running by others may already compress it | Many small half-hour trades: costs likely dominate |
| Expected information | Mainly a **decay measurement**. Strong negative prior after 2014 | High: merged with shortlist #1 | Low. Cheap; archive on failure |

---

## 5. Recommendation: **B**, move to MONTH_END_REBAL, with P-2 merged in

| option | what it would buy | cost | verdict |
|---|---|---|---|
| **A. Improve the S01 pilot** | Historical work on 2008–2022 re-reads P808's sample. Conditioning is underpowered (MDE 0.14–0.20 R). The better phenomenon design (§2) needs **untouched** data, which is only the small reserve (power ~0.63, owner unlock) and forward time. The trade's binding unknown is cost, which only the owner's FTMO measurement resolves | high (historical runs), low information | **No more historical runs.** Keep A only as zero-cost background: preregister forward monitoring of the phenomenon measurement, and await the owner's cost data |
| **B. A more informative historical strategy** | MONTH_END: about 3× OPEN_DRIFT's per-event signal-to-noise, monotone dose response, a named payer, an independent paper. Above all, **cheap falsification tests that P904 never ran** (controls with no shared leg, the quarter-end prediction). If the controls show the same effect, a whole family closes for about 1 run | 1 preregistration + 1 run; daily ETF data, a handful of API calls | **CHOSEN** |
| **C. Paper replication pilot** | P-1 has a strong negative Aurum prior (A1 decay, absent in futures); its value is mainly confirming decay. P-3 is a low-prior transfer. P-2 is already inside B | 1–2 runs each | **Folded into B (P-2); P-1 and P-3 stay queued** |

**Why B is justified by the evidence, not by profitability:**
- B is the only option where a **single, cheap, preregistered run can
  change a family's status in either direction**:
  - the controls fail → archive;
  - the controls pass and quarter-end > month-end → the strongest
    mechanism-backed discovery in the inventory.
- B still cannot *confirm* an edge on its own. Confirmation would need
  pre-2008 months (owner unlock) and forward months.
- B's economic ceiling (12 events a year, overnight) is stated up front.
  It is the leading candidate for information, not for payouts.

**Governance and the RE-15 review flag** (P910-X notice). B's
preregistration will:
- set its power target in **gross** terms before writing cost scenarios
  (MP-6);
- include a **gate-satisfiability** section showing that every gate is
  readable at 12 events a year (MP-1);
- report its MDE against the base effect (MP-5);
- use no reserved, consumed or forward data, and no P910-X code.

## Evidence paths

- S01: `docs/evidence/aree/04-pilot-s01-preregistration.md`,
  `05-pilot-s01-results.md`, `pilot_s01_results.json`,
  `pilot_s01_opportunity_ledger.csv.gz`
- Power: `docs/evidence/aree/power_audit_s01.json`
  (`apps/core/scripts/research/aree/power_audit.py`)
- Design calibration: `docs/evidence/aree/design_study_open_drift.json`
  (`apps/core/scripts/research/aree/design_study.py`)
- Inventory: `docs/evidence/aree/inventory.json` (AUR-S14, S15, S17, S20,
  S03)
- MONTH_END effect: `eager:docs/evidence/p904/00-forced-flow-validation.md`,
  `eager:docs/evidence/p904/stage3_h1.json` (at `db00d8c`)
- Ledger: `docs/evidence/aree/07-methodology-ledger.md` (RE-15, RE-16,
  MP-1/5/6)

## Exact next executable step

Write and freeze **S02 MONTH_END_REBAL**:
`docs/evidence/aree/09-s02-month-end-preregistration.md` plus
`apps/core/scripts/research/aree/s02_month_end.py`, with the SHA pinned.

**Contents:**
- **Data:** SPY, TLT, IEF and GLD daily, 2008-01-01 → 2022-12-31, through
  `lse.guard`.
- **Gross-terms power section.**
- **Primary tests (Holm k = 3):**
  - (a) the SPY−TLT month-end effect;
  - (b) the dose-response slope;
  - (c) quarter-end minus other month-ends.
- **Falsification controls that must fail:**
  - GLD−cash at month-end;
  - SPY−TLT mid-month placebo windows.
- **Costs** from P904's measured close-window spreads, reported
  separately.

Commit and push the freeze, then run once.

Not started, pending acknowledgement of this review.
