# AREE S02 — Preregistration: MONTH_END_REBAL (exploratory falsification run)

**Status:** FROZEN for review.
- **Written:** 2026-10-22, before any S02 outcome was computed.
- **Hash:** this file's sha256 is pinned in
  `apps/core/scripts/research/aree/s02_month_end.py` (`PREREG_SHA`).
- **Run gate:** `run` refuses unless that hash matches **and** the
  environment variable `AREE_S02_APPROVED` equals it. That is the owner's
  explicit approval.
- **Changes:** any change after approval is S02-A*n*, never an edit here.

**Evidence status: EXPLORATORY.** Every 2008–2022 month in this design
was read by P904 for the same stock–bond month-end relation, across all
of P904's splits. S02 cannot confirm anything (§9).

---

## 0. What was already seen (disclosed)

| item | seen | by |
|---|---|---|
| SPY−TLT and QQQ−TLT month-end windows, 2008–2026 | yes: slope t, sign trade (+63.4 bp gross, t 3.20, 224 months), dose quintiles | P904 (`eager:docs/evidence/p904/stage3_h1.json`) |
| Data provenance: coverage, timestamps, adjustment | yes | `09-s02-data-provenance.md` |
| Overnight gaps on ex-dates (adjustment test) | yes: SPY 60 and TLT 180 ex-dates; TLT's are in the signal window | `s02_provenance.json` |
| S02 signals x on real data | **computed in the causality audit; values not inspected** (the audit compares each signal with its poisoned copy) | `s02_causality_audit.json` |
| Any S02 outcome y, slope, placebo, falsifier or economic number | **no** | — |
| Synthetic power and falsifier behaviour | yes (no market data) | `s02_power.json` |

**Design change made before freezing, on synthetic evidence only.** The
first falsifier battery gated on point-estimate signs. On synthetic data
with a true effect (ρ = 0.15) it passed only 33% of the time: it would
have killed a true mechanism. It was replaced by significance-based
falsifiers (§5). No market data informed this change.

---

## 1. Three claims, kept separate

| claim | statement | what S02 can say |
|---|---|---|
| **A: relationship** | Month-to-date stock–bond relative performance, measured before the last-week window, is negatively related to the stock–bond spread return over that window | SUPPORTED (EXPLORATORY) or NOT SUPPORTED |
| **B: mechanism** | The relationship has the specific signature of calendar portfolio rebalancing: month-end timing, a dose response, both legs moving, robustness to event definition and to crisis episodes, not weaker at quarter-ends, absent from mid-month placebo windows | CONSISTENT (EXPLORATORY), INCONSISTENT (a named falsifier fired) or UNRESOLVED. **A does not imply B** |
| **C: exploitability** | A real account could trade it profitably after costs and rules | **DESCRIPTIVE ONLY.** S02 reports gross and net sign-trade numbers and a prop-rule feasibility table. **No positive number in S02 is a deployability claim** |

## 2. Data (see `09`)

- **Feed:** LSE `/candles` 1d plus `/ref/dividends`, 2008-01-02 →
  2022-12-30, through `lse.guard`.
- **Instruments:** SPY (equity), TLT (bonds, the only Treasury instrument
  the vendor serves), QQQ (variant V6), GLD (reported only).
- **Calendar:** the NYSE rule calendar (`s02_data.sessions`); 3,777
  sessions, matching vendor coverage exactly.
- **Prices are raw.** Every return is a **total return**, with the
  distribution added at its ex-date: TR[t] = TR[t−1]·(close[t] + div[t])
  / close[t−1].
- **"Close" means the vendor's last RTH minute close (16:00 ET).** It is
  not a verified closing-auction print.

## 3. Signal construction and causality

**Events.** For each month m from 2008-02 to 2022-12 (179 events, 60
quarter-ends):
- E = the last session of m, and E(m−1) = the last session of m−1;
- D = E − 5 sessions;
- the position is taken at the close of D and closed at the close of E
  (sessions D+1 … E).

**Signal:**

```
x = ln TR_SPY[D−1]/TR_SPY[E(m−1)] − ln TR_TLT[D−1]/TR_TLT[E(m−1)]
```

**Outcome:**

```
y = ln TR_SPY[E]/TR_SPY[D] − ln TR_TLT[E]/TR_TLT[D]
```

**Prediction under rebalancing:** β < 0 in y = a + βx. When equities
outperformed month to date, funds sell equities and buy bonds into
month-end.

**Change from P904.** P904 computed the signal from the close of D and
measured from that same close, so a trade at that close would need the
signal before the price existed. S02 ends the signal at **D−1**, one full
session before entry. P904 also used raw prices (`09` §5).

**Feature availability** (every input used by any signal):

| input | source | latest source timestamp | earliest valid decision |
|---|---|---|---|
| E(m−1), D, E, quarter-end flag | NYSE holiday rules, published about a year ahead | ex ante | any time. **Exception:** October 2012. The unscheduled Sandy closures (29–30 Oct) were unknown when D was due, so the rule calendar places D on 22 Oct where real time would have used 24 Oct. 1 of 179 events; reported without it as R4 |
| TR_SPY, TR_TLT at E(m−1) | closes + ex-date ≤ E(m−1) | 16:00 ET, E(m−1) | after 16:00 ET, E(m−1) |
| TR_SPY, TR_TLT at D−1 | close of D−1 | **16:00 ET, D−1** | after 16:00 ET D−1 plus vendor latency |
| distributions in the signal | ex-dates ≤ D−1 | the ex-date (an amount is announced on or before its ex-date; the vendor's declaration_date is mostly null) | ≤ D−1 |
| **x** | derived | 16:00 ET, D−1 | **position at the close of D**: one full session later |
| V4 trailing signal | closes D−22 … D−1 | 16:00 ET, D−1 | close of D |
| V5 signal | closes through D | 16:00 ET, D | close of D+1 |
| placebo signal | closes through session 7 of the month | 16:00 ET, session 7 | close of session 8 |

**What never enters a signal:**
- any close at or after D;
- any distribution with an ex-date at or after D;
- fund flows, AUM or holdings data (none exist in this design; "overweight"
  is inferred only from realised returns);
- auction prints;
- the outcome y.

**Enforcement:**
- Signals read prices only through `s02_core.View`, which raises on any
  index ≥ D.
- `s02_month_end.py audit` overwrote every value after D−1 with 1e9 for
  all 716 events (month-end, placebo, k = 3, k = 10, MTD and trailing):
  **0 violations** (`s02_causality_audit.json`).
- `test_signal_ignores_everything_after_d_minus_1` repeats the check on
  synthetic data in CI.

## 4. Primary tests (Holm, k = 2, one-sided α = 0.05)

| id | test | statistic |
|---|---|---|
| **A1** | β < 0 | OLS of y on x; Newey–West HAC SE (Bartlett, lag 3 months) |
| **B1** | β(month-end) − β(placebo) < 0 on the same months | per-month influence functions of both slopes; Newey–West on the paired difference (lag 3) |

**The placebo window.** The same construction anchored mid-month:
- the signal runs from the previous month-end to session 7;
- the position is held over sessions 9–13;
- it never overlaps the month-end window (tested).

**Effect sizes reported:**
- β with its 95% CI;
- β × 100 (bp of y per 100 bp of x);
- the correlation ρ(x, y);
- the sign-trade gross bp.

## 5. Falsification protocol (fixed before any outcome; no control added later)

**The firing rule.** A falsifier **fires** only on significant contrary
evidence: |t| ≥ 2.45, about one-sided 0.05/7 (Bonferroni over the
battery), or the stated count/sign rule. If any falsifier fires, claim B
is **INCONSISTENT**, naming it.

| id | test | why the mechanism predicts no contrary effect | fires if |
|---|---|---|---|
| F1 | Last month's signal x(m−1) predicts this month's y(m) | Calendar rebalancing trades last month's drift *at* last month's end. A lagged effect points to slow information diffusion, not flow | \|t\| ≥ 2.45 |
| F2 | Mid-month placebo slope (sessions 9–13, signal to session 7) | Calendar rebalancers trade at month-end. A same-sized mid-month reversal would mean a generic stock–bond reversal, not a calendar flow. Threshold rebalancers could produce a small mid-month effect, so only a *significant* one falsifies | t ≤ −2.45 |
| F3 | Excluding crisis episodes (2008-09 → 2009-06, 2020-02 → 2020-06, all of 2022: 27 months) | Rebalancing flows exist in calm months too. An effect that only exists in a crisis is a crisis effect | β(excl) ≥ 0 |
| F4 | Alternative event definitions: V1 window 3 sessions; V2 window 10; V3 outcome through the next month's first session (the paper's next-day effect); V4 trailing-21-session signal (threshold rebalancers); V5 signal through close D, entry at close D+1; V6 QQQ−TLT | A flow mechanism is robust to how the window is drawn. One specific definition carrying it means a fitted artefact | fewer than 5 of 6 have β < 0 |
| F5a | Symmetry: the slope among x > 0 months and among x ≤ 0 months | Rebalancing sells the outperformer either way. A one-sided effect suggests something else, such as month-end equity selling for cash | either side t ≥ 2.45 |
| F5b | Dose response: top-quintile-x months minus bottom-quintile months, mean y | Larger drift means a larger trade. A reversed dose contradicts flow | contrast t ≥ 2.45 |
| F6 | Legs: the equity leg alone, and the bond leg alone, regressed on x | The trade is *sell equities and buy bonds*. A significantly wrong-signed leg contradicts it | equity t ≥ 2.45, or bond t ≤ −2.45 |
| F9 | Quarter-end interaction γ (y on Q, x, x·Q) | Harvey, Mazzoleni & Melone predict stronger effects toward quarter-end (benchmark reviews) | γ t ≥ +2.45 (significantly *weaker* at quarter-ends) |

**Reported, never gating (why they are not valid negative controls):**

- **R1: GLD's own month-to-date drift → GLD's last-week return.**
  - Gold is absent from most balanced-fund policy weights, which is why
    one might call it a control.
  - But it co-moves with real yields (the bond leg). Some multi-asset and
    risk-parity funds hold it. Month-end gold-ETF flows exist.
  - So a null would not support B and an effect would not falsify it.
    **It is not classified as a negative control.**
- **R2: the stock–bond signal → GLD's return.** Spillover through real
  rates. Descriptive.
- **R3: the next month's first 5 sessions on x.** Temporary price
  pressure predicts partial reversal (β ≥ 0). A permanent information
  effect predicts ≈ 0. Descriptive evidence on B's *type*. Not gated,
  because both outcomes fit some rebalancing story.
- **R4: A1 without October 2012** (the calendar look-ahead, §3).

**Claim B's status rule:**
- A not supported → NOT EVALUATED.
- Any falsifier fires → INCONSISTENT.
- B1 significant (Holm) and none fire → CONSISTENT (EXPLORATORY).
- Otherwise → UNRESOLVED.

## 6. Statistical validity

| issue | treatment |
|---|---|
| About 12 events a year | 179 monthly events. The target is set in correlation units. The power was checked by simulation before freezing |
| Serial dependence | Newey–West, lag 3 months, on every slope and on the paired difference |
| Overlapping positions | None. Month-end windows are disjoint across months, and placebo windows never overlap them (tested). V3 extends one session into the next month, still before the next window's D |
| Cross-asset correlation | The spread is analysed as one series. Legs (F6) and QQQ (V6) are robustness checks, **not independent evidence**: QQQ−TLT shares TLT and correlates with SPY. GLD is excluded from inference |
| Multiple testing, within S02 | Holm k = 2 for the primary tests. Bonferroni-scaled thresholds for the 8 falsifiers. The 6 variants enter only through F4's count rule |
| Multiple testing, research-wide | **Not absorbed by these p-values.** Disclosed: P904's 48-cell registered family with 1,000 null permutations; Aurum's wider search (P818 9,450 cells, P828 1,936, P834 236, M105 145); AREE so far (S01: 31 cells). This is why S02's status is capped at EXPLORATORY |

**Scientific effect target: ρ = −0.15. It is fixed independently of any
cost assumption (MP-6).**
- It is about 55% of the in-sample size implied by P904: sign-trade
  signal-to-noise 0.21 ≈ ρ·√(2/π) → ρ ≈ 0.27, shrunk for winner's curse.

**Power** (`s02_power.py`; synthetic; 2,000 runs per row; same
estimators; Holm k = 2):

| true ρ | A1 power | B1 power | battery passes (false-kill = 1 − this) | P(claim B CONSISTENT) |
|---|---|---|---|---|
| 0 (null) | **0.043** (size) | 0.039 | — | **0.021** |
| 0.10 | 0.29 | 0.21 | 0.77 | 0.17 |
| **0.15 (target)** | **0.56** | **0.37** | **0.91** | **0.34** |
| 0.20 | 0.79 | 0.59 | 0.95 | 0.56 |
| 0.27 (P904-sized) | **0.97** | 0.82 | 0.96 | 0.79 |
| generic reversal at all windows, 0.27 | 0.97 | **0.05** | 0.10 | **0.025** |

**Reading the table:**
- **Minimum detectable effect** (A1, 80%, Holm first step α = 0.025):
  **ρ ≈ 0.21**.
- **S02 reliably detects a P904-sized effect** (power 0.97).
  **It cannot reliably detect the target ρ = 0.15** (power 0.56).
- **It rarely misattributes a generic, non-month-end reversal to
  rebalancing** (2.5%).
- **It can therefore falsify P904's reading, but cannot establish a
  small true effect.**

## 7. Trading feasibility (claim C): separate from the anomaly

**What S02 reports, descriptively:**
- the sign trade (−sign(x) on the SPY−TLT spread, close of D → close of
  E): gross bp, net of P904's **measured** close-window costs
  (SPY 0.148 bp + TLT 0.655 bp round trip) and of 5× those;
- the SPY leg alone;
- an FTMO US500.cash leg net of published swaps plus an **assumed** 1 bp
  spread;
- events a year; calendar nights held; the worst event.

**Practical constraints, verified from the record:**

| venue | can it express the trade? | binding constraint |
|---|---|---|
| CME futures prop firms (Topstep, Apex, MFF, FundedNext, Tradeify) | ES/MES leg yes; Treasury futures exist on CME | **Overnight holding is forbidden** at every futures firm Aurum registered (P904 §9; P816). A 5-session hold is incompatible. FTMO's futures products: overnight rules **UNVERIFIED** |
| FTMO CFD (1-Step, 2-Step) | **Equity leg only.** FTMO lists no bond CFDs (P910 ledger: 11 index CFDs, 10 FX, 2 metals, 2 crypto). The stock–bond spread cannot be built | US500.cash swaps are charged both ways: −4.18% a year long, −3.75% short. That is about 7–8 bp over a ~7-night hold, before spread. Holding through market breaks over 2 hours (weekends) is restricted on Standard funded and Instant accounts (verified 2026-10-14), so a swing-type account is needed. The 09:35-style spread is unmeasured (P912 §C pending) |
| Frequency | ~12 events a year | Below P800's ≥ 6 firings per 90 days for a first-payout race. At best a slow overlay on an account running something else |

**No prop pass probability is computed.** There is no validated edge (P912
policy). Even if A and B are supported, **C stays undecided**: the
instrument that carries the mechanism (the bond leg) is not offered by
the venue, and the remaining leg pays a swap comparable to a fraction of
the effect.

## 8. Outputs

`run` writes `docs/evidence/aree/s02_results.json`, containing:
- A1, B1;
- every falsifier statistic and verdict;
- R1–R4;
- claim C economics;
- the causality audit;
- the preregistration sha;
- `status` (claim A, claim B, claim C, overall).

A results document `11-s02-results.md` follows the run, with a Phase 8
postmortem.

## 9. Exploratory vs confirmatory

- **S02 is exploratory, whatever its outcome.**
- A "CONSISTENT" claim B would make MONTH_END_REBAL a candidate for
  confirmation. **Confirmation needs data no Aurum study has read for
  this relation:**
  - **Forward months** (≥ 2026-10; about 12 a year). At ρ = 0.15, 80%
    power needs about **275 months**; at ρ = 0.27, about **85 months**
    (~7 years).
  - **Pre-2008 TLT history** (TLT lists from 2002-07). LSE coverage
    before 2008 is **unverified**. 2005–2007 lies inside the reserve the
    owner asked to keep closed, and `lse.guard` refuses all pre-2008
    data. **Using it would require an explicit owner decision under
    ADR-0016. S02 does not request it.**
- An INCONSISTENT or NOT SUPPORTED result archives the P904 H1 reading,
  with the falsifier named.

## 10. Exact execution command (after approval only)

```bash
cd apps/core/scripts/research/aree
python3 s02_month_end.py audit      # optional re-check; signals only
AREE_S02_APPROVED=<sha256 of this file> python3 s02_month_end.py run
```

**Budget:** this is 1 of the 2 runs allotted to MONTH_END_REBAL in `06`.
