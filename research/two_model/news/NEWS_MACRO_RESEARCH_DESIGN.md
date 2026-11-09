# News- and Macro-Conditioned Overnight / 1–5-Day Research Design (2026-11-09)

**Status: DESIGN ONLY — awaiting owner approval. Nothing has been executed, downloaded or tested.**

**Objective:** one validated, executable edge with a credible path to a first prop-firm payout.

The inputs used so far are zero-cost:
* free Databento quotes;
* unconditional descriptive price scales from held DEV bars, with no event or strategy conditioning;
* literature checks;
* a synthetic prop-path calculator.

Files: `news_history_quotes.json`, `news_scale_descriptive.json`, `news_prop_path_synthetic.json`.

---

## 1. Lessons carried over (why this direction, and its traps)

* **Microstructure is closed** (E-ECON-0 STOP: ρ upper bound 0.007 against a 0.104 break-even). Intraday rule
  families also failed (A/B/N1/V2, EX1).
* **Costs stop being the binding constraint at overnight horizons.** One MNQ round trip costs about $2, roughly
  0.007% of notional at NQ 15,000, against an overnight σ of 0.76% (DEV, unconditional). A few basis points of
  genuine edge would be net-positive.
* **The binding constraints become instead:**
  1. **statistical power** (one observation per night or per event);
  2. **post-publication decay** of the known anomalies;
  3. **prop-firm rules**: most futures firms force a flat book daily, and overnight gap risk must fit the
     maximum-loss rule.

## 2. Candidate mechanisms (economic rationale, evidence, status)

| ID | Mechanism | Economic rationale | Evidence | Decay / caveat | Fit |
|---|---|---|---|---|---|
| **NX1** | **Inventory-conditioned overnight drift** | Dealers who absorb net selling at the US close are compensated for inventory risk until overnight participants arrive | Boyarchenko, Larsen & Whelan, *RFS* 36(9) 2023: E-mini overnight returns, predictability from close order imbalance | NY Fed (Jul 2026): returns **flat at the European open in 2021–25**. Prior: weak | Primary candidate: largest n, low cost |
| **NX2** | **Pre-scheduled-macro-announcement overnight drift** (nights before 08:30 CPI/NFP and FOMC days) | Announcement-risk premium (Savor & Wilson 2013); pre-announcement drift (Kurov et al., KSSW 2017) | Pre-FOMC drift (Lucca & Moench 2015) | **Disappeared after 2015** (Kurov, Wolfe & Gilbert, *FRL* 2021). Prior: weak | Macro-conditioned; small n |
| **NX3** | **High-volatility short-term reversal (1–5 days)** after large index down days | Liquidity-provision premium rises when volatility and funding stress are high (Nagel 2012, *RFS*) | Documented in equities | Regime-dependent; crowded | Multi-session; small n per regime |
| (deferred) | Unscheduled news / sentiment | Information diffusion | — | Needs point-in-time timestamped news; no affordable reliable source verified | Not proposed |
| (deferred) | Megacap earnings after the close → NQ next day | Information diffusion across constituents | Index-level PEAD is weak | Needs a point-in-time earnings calendar | Not proposed |

**"Macro-conditioned"** here means only scheduled events whose calendar is public in advance: FOMC, CPI, NFP
release dates and times. Release *values* come from ALFRED vintages, i.e. what was known at the time. Consensus
forecasts (for surprises) are proprietary and **not** assumed.

## 3. Proposed hypotheses (3 primaries; frozen only at approval)

**H-NX1 (primary).** Long 1 MNQ from the RTH close (15:59 bar close, at the ask) to the next RTH open (09:30, at
the bid) on nights when the prior RTH session return is in the training-defined bottom tercile, i.e. dealers are
likely long after net selling.
* Endpoint: mean net overnight return (bps).
* Baseline: all nights (the unconditional drift) and a time-shifted placebo.

**H-NX2 (primary).** The same trade on nights before a scheduled 08:30 CPI/NFP release or an FOMC day, against all
other nights.

**H-NX3 (primary).** Long at the close after a session return ≤ −2 × rv20 when rv20 is in its training top tercile.
Hold 3 sessions; exit at the third close.

**Fixed rules for all three:**
* No parameter search: terciles and thresholds come from training data only.
* Executable at the bid/ask with $1.50 RT micro fees.
* Stress = +1 tick per fill, $2.50 RT, and the open/close bar extremes as adverse fills.
* **Abstention:** skip a trade if the scheduled exit falls on a market holiday or early close.

## 4. Data, splits and costs (official free quotes)

| Need | Source | Cost |
|---|---|---|
| NQ 1-min bars, discovery 2010-06 → 2017-04 (**never used**) | Databento `ohlcv-1m` `NQ.c.0` | **$7.75** |
| NQ 1-min bars, DEV 2017–2021 | Held | $0 |
| NQ 1-hour bars 2010–2021 (alternative) | `ohlcv-1h` | $0.41 + $0.28 |
| Validation 2022–2023 (one confirmation) | `ohlcv-1m` (quoted earlier) | $2.56 (later, separate approval) |
| FOMC dates/times; BLS CPI/NFP release schedules; ALFRED vintages | federalreserve.gov, bls.gov, api.stlouisfed.org (free FRED key) | $0, but **these hosts are blocked in this session**. They need an environment network change plus a FRED credential (request_credential) |
| Prop-firm rules (official) | Firm websites | $0, also blocked; must be verified from official rule pages |

**Splits:**

| Period | Role |
|---|---|
| Discovery 2010-06 → 2016-12 | Fit thresholds and estimate effects |
| DEV 2017–2021 | Out-of-sample replication. Its overnight returns have never been tested, but its bars were seen intraday |
| VAL 2022–2023 | One confirmation of frozen survivors |
| **Holdout 2024–2026** | **Locked** (and note that the NY Fed says the overnight drift was flat in 2021–25) |

## 5. Power and multiplicity

* **The research ledger becomes m = 40** (37 tested + 3). Holm's first step requires p ≤ 0.00125, i.e. one-sided
  z ≥ 3.02; for 80% power that is 3.86 SE.
* **H-NX1:** about 2,600 nights 2010–2021, about 870 in the bottom tercile, overnight σ ≈ 0.76%. **The minimum
  detectable effect (MDE) is ≈ 10 bps per night.** The literature's unconditional drift is a few bps, and the
  conditional effect was larger pre-2021. Power is adequate only if the conditional effect is ≥ 10 bps.
* **H-NX2:** about 32 events per year, ≈ 370 nights. **MDE ≈ 15 bps.**
* **H-NX3:** perhaps 60–120 events over 3-day holds, σ ≈ 2.3%. **MDE ≈ 0.8–1.1%** per trade. Plausible only for
  crisis-type reversals.
* **Implication:** this programme can detect only fairly strong effects. **Expect a likely negative.** The design
  is still the cheapest decisive test of the three best-motivated mechanisms.

## 6. Prop-firm compatibility (decisive for the payout objective)

* **Most futures prop firms require a flat book by the daily cutoff** (Topstep, Apex, FundedNext, Bulenox,
  Tradeify, per third-party summaries).
* **Reported exceptions** (unverified, from blogs):
  * Phidias Premium accounts (overnight and over-week);
  * Alpha Futures live accounts only;
  * FTMO 2-Step "Swing" (CFD US100: overnight, weekend and news allowed).
* **The CFD route carries a serious cost hurdle.** Overnight swap/financing of roughly the policy rate ÷ 365 (≈ 1–1.5
  bps per night) plus wider spreads could consume most of a 5-bps edge. Futures carry no swap. **The futures
  swing-allowed route is preferred, subject to official rule verification.**
* **Gap risk versus maximum loss:** the p99 absolute overnight gap is 2.75% (max 5.4%), about 410 NQ points or
  $825 per MNQ. A $2,000 maximum loss therefore allows 1–2 MNQ at most.

**Synthetic path to a first payout** (Brownian, generic 50K: target $3,000, max loss $2,000 static; ASSUMED rules,
no trailing drawdown):

| True net edge per night | 1 MNQ: P(pass), ~nights | 2 MNQ: P(pass), ~nights |
|---|---|---|
| 0 (after costs) | 0.36, ~114 | 0.38, ~29 |
| 2 bps | 0.49, ~117 | 0.45, ~29 |
| 5 bps | 0.69, ~111 | 0.55, ~29 |
| 8 bps | 0.83, ~97 | 0.65, ~28 |

* A genuine ≥ 5-bps nightly edge at 1 MNQ roughly doubles the pass probability over zero edge. It takes about
  5 months of trading nights, so evaluation subscription fees count.
* A trailing drawdown would lower every figure.
* **This is a requirement statement, not a discovered edge.**

## 7. Execution plan, if approved

1. **Gate 0 ($0):** owner allows the macro-calendar and prop-firm hosts (environment change) and a free FRED key.
   * Build the point-in-time event calendar (FOMC 2010–2023; CPI/NFP release dates).
   * Verify the official overnight-holding, maximum-loss and payout rules of the 2–3 candidate firms.
   * **STOP if no reputable futures firm allows overnight holds** with a compatible maximum-loss rule. (The CFD
     route would need its own swap-cost analysis.)
2. **Gate 1 (≤ $7.75 + 5%):** buy discovery 1-min bars (2010-06 → 2017-04).
   * Freeze H-NX1–3 and the code with synthetic tests.
   * Run discovery, then DEV replication once.
3. **Gate 2 ($2.56):** run a single VAL confirmation only for a survivor meeting all four:
   * Holm significance;
   * net ≥ 3 bps per night after stress costs;
   * same sign in discovery and DEV;
   * positive in ≥ 60% of years.
4. **Gate 3:** a prop-path simulation with the verified rules. Only then consider an evaluation purchase, which
   needs separate approval.

**Maximum spend before any confirmation: about $8.15.**

## 8. Recommendation on approval

Approve **Gate 0 only** first. It costs nothing and directly tests the payout path. Without a swing-compatible
futures firm, an overnight edge cannot produce a prop payout however strong it is, and Gate 1 would be pointless.
