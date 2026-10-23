# AREE N1 — Preregistration DRAFT: Gotobi Demand into the Tokyo Fix (USD/JPY)

> **Audit note (2026-10-23, `32`):** the decision α here (one-sided 0.05) differs from the z = 2.80 used for power in `29`; `32` §2 restates power under this document's convention. The month-end (L5) and holiday-shift (L6) rules remain unverified assumptions. Still DRAFT.

**Status: DRAFT. Not frozen, not hash-pinned, not approved for outcome
testing.**

**It cannot be frozen until all of these are met:**
- (P1) a primary-source Japanese bank-holiday calendar is available;
- (P2) the full texts of Ito & Yamada (2017) and Bessho, Sugimoto &
  Suzuki (2023) have been read, to confirm definitions and set
  literature-based priors;
- (P3) PEI-Q1's exposure declaration (`30`) has been received, or the
  owner rules to proceed with independence = UNKNOWN.

**Every element below is fixed from documentary reasoning (`29`). None
was chosen from outcomes.**

## 1. The one canonical hypothesis

**H-N1.** On Japanese gotobi business days, the USD/JPY mid-price return
from 09:00 to 09:55 JST is **higher** than on other Japanese business
days.

**Mechanism:** importers' USD purchases priced at banks' 09:55 TTM
fixing, with banks pre-buying ahead of it (Ito & Yamada 2017; Bessho et
al. 2023).

**This is a market-mechanism claim, not a trading or profitability
claim.**

## 2. Definitions

| element | definition |
|---|---|
| Japanese business day | a weekday that is not a Japanese national holiday or bank holiday (including 31 Dec and 1–3 Jan), from a primary-source calendar whose hash is pinned (P1) |
| Gotobi date | days 5, 10, 15, 20, 25 and 30 of each month, **and the last calendar day of the month**. If the date is not a Japanese business day, the **preceding** Japanese business day. Duplicates are merged |
| Other (control) day | every Japanese business day that is not a gotobi day |
| Excluded days | days with no TTM fixing (non-business days); days failing the data-quality rule (§5) |
| Observation window | **09:00:00 → 09:55:00 JST** (00:00 → 00:55 UTC; Japan has no DST) |
| Outcome y(d) | ln(close of the 1m bar starting 00:54 UTC) − ln(open of the 1m bar starting 00:00 UTC), in bp |
| Signal direction | positive: USD/JPY rises into the fix on gotobi days |
| Pre-decision information | the calendar only (known years ahead). No price input |
| Primary instrument | USD/JPY (Aurum major FX) |

## 3. Partitions

| partition | dates | registry status | use |
|---|---|---|---|
| DISCOVERY | 2008-01-01 → 2011-12-31 | C12 SEEN (unknown exposure); also within the published Ito & Yamada sample (1999–2013) | exploratory estimate |
| EXPLORATORY VALIDATION | 2012-01-01 → 2015-12-31 | C12 SEEN; 2012–13 inside Ito & Yamada's sample | one read, exploratory |
| not used | 2016–2022 | SEEN (C08) | — |
| not used | 2023-01 → 2026-09 | CONSUMED | refused |
| FORWARD CONFIRMATION | from the registration date (§8, `29`) | FORWARD | the only independent route today |

**No historical result is described as confirmatory.** If PEI-Q1
declares no exposure, the ADR route is described in `30`.

## 4. Inference

- **Model:** y(d) = α + β·G(d) + ε(d), over all business days in a
  partition.
- **Primary test:** one-sided H1: β > 0.
- **Standard errors:** Newey–West HAC, lag 5 business days. Gotobi
  dates recur about every 5 business days, and a day's window can
  correlate with its neighbours.
- **Cross-check:** a month-block bootstrap, 2,000 resamples, fixed seed.
- **Decision α:** 0.05, one-sided, on the primary test in VALIDATION.
  DISCOVERY is reported, not gated.
- **Effect target, fixed before any data and cost-independent:** β = 2
  bp (the centre of a 1–3 bp range, `29` §4).

## 5. Data quality (outcome-independent; logged)

- **Vendor:** 1m USD/JPY candles, served as provided; the price type
  (bid/mid/last) is recorded as unknown.
- **A day is dropped if** either endpoint bar (00:00 or 00:54 UTC) is
  missing, or fewer than 50 of the 55 window bars exist.
- **Drop counts are reported by gotobi status.** A difference in drop
  rates between groups is itself a reported finding.
- **Clock:** the 1m clock is cross-checked against another JPY pair, as
  in C3's provenance method.
- **Bar-presence coverage is already verified:** 98.8–100% density in
  sampled weeks (`coverage_audit.json`).

## 6. Falsification tests (fixed now; none can rescue H-N1)

| id | test | the mechanism is contradicted if |
|---|---|---|
| F1 placebo calendar | replace G with "the business day **after** each gotobi day" (non-gotobi by construction) | the placebo coefficient is ≥ the primary and significant |
| F2 currency without JPY | the same model on EUR/USD in the same window | its β is significant with the same sign and ≥ half of USD/JPY's (a generic Asian-morning USD effect, not Japanese settlement) |
| F3 weekend-shifted gotobi | among gotobi dates that fell on a weekend, compare the preceding business day (gotobi) with the following business day | the effect appears on the following day and not on the preceding one (wrong settlement convention) |
| F4 post-fix reversal (secondary H-N1b) | the same model for 09:55 → 10:30 JST | not a falsifier alone. A significant *positive* post-fix β contradicts the "temporary pre-positioning" reading |
| F5 regime split (descriptive) | the effect in 2008–2011 vs 2012–2015 | reported, never used to choose a period |

**Secondary hypotheses (bounded):**
- H-N1b, the post-fix reversal (β < 0 for 09:55–10:30);
- H-N1c, month-end gotobi larger than other gotobi (dose).

Both get Holm (k = 2) within the secondary family. They cannot change
the primary verdict.

## 7. Explicit rejection conditions for the mechanism

**The mechanism is REJECTED (for this data) if any of:**
- **(R1)** the VALIDATION one-sided 95% upper bound on β is **< 1 bp**,
  so any effect is smaller than plausible costs;
- **(R2)** F1 or F2 fires;
- **(R3)** F3 shows the effect only on the wrong side of weekend
  shifts.

**SUPPORTED (EXPLORATORY)** only if:
- β > 0 at p < 0.05 in VALIDATION;
- no falsifier fires;
- the DISCOVERY estimate has the same sign.

Otherwise the result is **UNRESOLVED**, reported with its CI.

## 8. What is not claimed

- No trading rule, no costs, no profitability.
- No economic validation (`29` §5).
- No independence for any 2008–2015 result.
