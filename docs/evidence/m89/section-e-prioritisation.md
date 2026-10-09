# SECTION E — RESEARCH PRIORITISATION

## Discovery readiness

| feature | status | why |
|---|---|---|
| **PF-04 tick activity** | **TESTABLE NOW** | attached, 99.92%, 243,476 states |
| **PF-10 positioning** | **TESTABLE NOW, but see power note** | attached, 100%, though only 609 independent weekly observations underlie it |
| **PF-20 cross-market** | **TESTABLE NOW, within 28%** | attached, bounded by NAS100 session |
| PF-01/02/03 spread | **needs T2 corpus** | history disjoint from T1; buildable on EUR/USD today |
| PF-05 effective cost | **needs T2 corpus** | same |
| PF-30/31/32 order flow | **needs recorder** | no aggressor side on LSE; ~6 months to sample |
| PF-33/34 book | **needs recorder** | ~6 months |
| PF-40/41/42 options | **needs recorder** | CBOE free, ~3 months to first test |
| PF-43 term structure | **needs history** | LSE options begin 2026-06-11 |

## The power note that governs everything on T1

The corpus has 243,676 **states**, but participant features do not have 243,676
**independent observations**.

| feature | nominal n | effective independent n | permutation ceiling |
|---|---|---|---|
| tick activity | 243,476 | large (bar-level) | ≈ 0.006 |
| **positioning** | 243,676 | **609 weekly reports** | **≈ 0.117** |
| cross-market | 68,180 | large | ≈ 0.011 |

**A COT feature attached to 243,676 states is still 609 observations wearing a
disguise.** Every state within a week carries the identical COT value; the state
count inflates nothing. Any IC computed across states must be calibrated by
**block permutation at the weekly block**, or it will report a ceiling roughly
14× too optimistic.

This is the single most important thing the corpus does *not* tell you by
itself, and it is why Section F does not recommend a positioning study.

## Ranked by information gain per engineering hour

| # | study | hrs | latency | EIG/hr | note |
|---|---|---|---|---|---|
| **0** | **Start the recorders** (Coinbase, CBOE) | 6–10 | starts clock | n/a | Option value only; unbackfillable later |
| **1** | **T2 corpus + measured friction** (EUR/USD, 17y bid/ask) | 8–12 | none | **highest** | Deliverable cannot fail; replaces a constant five milestones rest on |
| 2 | Dealer quote behaviour on T2 | 16–24 | none | high | First real participant question with deep data |
| 3 | Tick-activity dynamics on T1 | 8–12 | none | moderate | Attached and testable now; low prior |
| 4 | Cross-market lead-lag on T1 | 20–30 | none | moderate | Confined to the 28% overlap |
| 5 | COT backfill to 1986, then re-test | 10–16 | none | moderate | Converts a null-from-weakness into a real test |
| 6 | Pinning (PF-42) | 12–16 | ~3 mo | moderate | Only options test needing no dealer-sign assumption |
| 7 | Order flow (PF-30/31) | 20–30 | ~6 mo | moderate | Best mechanism; gated on sample |
| 8 | GEX (PF-40) | 20–30 | ~6 mo | lower | Rests on an unobservable assumption |

## Five first studies, specified

### S-1 · Measured cost of trading *(recommended — see Section F)*
- **Question** — what does trading actually cost, as a distribution across states?
- **H₀** — n/a. This is a measurement, not a test.
- **Sample** — EUR/USD ticks, 2009→present; XAU/USD 2026-04→ as replication.
- **Runtime** — hours.
- **Validation** — internal consistency: reconstructed bid candles must match the vendor's own to the digit, as already verified on XAU.
- **Replication** — two instruments, every year unpooled.
- **Holdout** — n/a.

### S-2 · Does dealer quote state precede volatility?
- **H₀** — forward realised volatility is independent of `spread_pct`.
- **H₁** — elevated `spread_pct` precedes higher forward realised volatility.
- **Sample** — EUR/USD, 17 years.
- **Validation** — within volatility terciles **and** against volatility residuals. An effect surviving only in one tercile is a volatility effect.
- **Replication** — XAU/USD 2026 window.
- **Holdout** — most recent 12 months, unopened.

### S-3 · Does tick-activity expansion precede trend acceleration?
- **H₀** — forward |return| is independent of `tick_activity_pct`.
- **H₁** — Activity Expansion precedes larger forward |return|.
- **Sample** — T1, 243,476 states.
- **Runtime** — under an hour.
- **Critical** — **raw returns, not `forward_return_atr`.** M86 showed the ATR denominator inverts precisely this relationship; +0.32 raw became −0.05 normalised. This study is the exact shape of that trap.
- **Validation** — ATR control; decile profile mandatory.
- **Holdout** — 2024-01→2024-07.

### S-4 · What does gold react to?
- **H₀** — no peer return at lag k > 0 carries information about gold's return.
- **H₁** — at least one peer leads at a lag stable across years.
- **Sample** — T1's 68,180 overlapping states.
- **Validation** — **Epps control** (a genuine lead survives coarsening; an artifact does not) and session restriction.
- **Holdout** — 2024 H1.

### S-5 · Positioning extremes *(deferred, deliberately)*
- **H₀** — forward returns independent of `cot_index`.
- **Sample** — 609 weekly observations; extreme-long is **7,043 states but ~17 weeks**.
- **Runtime** — minutes.
- **Why deferred** — M86 already ran this and rejected it on power: 104 usable discovery observations, ceiling 0.15–0.58, an IC of −0.69 that failed to replicate. Re-running on the same 609 points would be re-rolling a die and reporting the second throw. **Blocked until the CFTC 1986 backfill exists.**
