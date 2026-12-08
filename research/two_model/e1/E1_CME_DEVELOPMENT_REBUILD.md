# E1 — CME Development-Period Rebuild (2026-11-08)

**Status: outcome-blind.** No exit, return or post-decision price was computed for any E1 signal. No thresholds were
changed. No validation-period, holdout or order-book data was requested. Gate re-locked
(`APPROVAL_USED_dev_bars.json`; `fetch_bars.py` refuses).
Reproduce: `fetch_bars.py` (gated) → `cme_rebuild.py` → `cme_dev_windows_quote.py` (free metadata only).
Evidence: `cme_rebuild.json`, `cme_dev_windows_quote.json`, `dev_bars_quote.json`, `dev_degraded_days.json`.

## 0. Authorisation and credit usage

| Item | Value |
|---|---|
| Owner conditions | Portal confirmed ≥ $6.10 unexpired promotional credit **and** a historical monthly limit set (owner, via prompt) |
| Fresh official quote (`get_cost`, immediately before download) | **$5.9886** (1,640,351 records, 91.86 MB billable) |
| Hard cap enforced in code | $6.10 (re-quote ≤ cap checked; request hard-coded to DEV `ohlcv-1m` `NQ.c.0` 2017-04-02 → 2022-01-01) |
| Downloaded | 27.9 MB zstd DBN, one streaming request, 233 s |
| Exchange / licence / subscription charges | None indicated: historical usage-based data, no subscription, no venue fee for data older than 24 h (Databento licensing guide) |
| **Cumulative E1 credit usage (quoted)** | Pilot ≤ $2.69 + DEV bars $5.99 = **≤ $8.68**. Actual billing is on bytes sent; the exact balance is visible only on the portal Billing page |

## 1. Verification of the purchased bars

| Check | Result |
|---|---|
| OHLCV integrity | 1,640,351 bars, 2017-04-02 22:00 → 2021-12-31 21:59 UTC; 0 duplicate minutes; 0 OHLC violations; 0 off-tick prices; 0 non-positive volumes; all bars minute-aligned |
| Timestamp convention | `ts_event` = bar open. Against bars rebuilt from the pilot's raw trades: exact OHLC match **99.3%** of minutes where volume also matches (non-edge minutes); 87.7% over all overlapping minutes (window-edge minutes are partial) |
| Contract mapping | Metadata: `NQ.c.0` → 20 instrument intervals. 19 instrument changes, 0 sessions with two instruments |
| Roll handling | Every change takes effect on the **Sunday session after expiry Friday** (first new day = expiry + 2 calendar days, 19/19). Roll gaps range −655.5 to +67.5 pts (March 2020: −655.5) |
| Cross-contract prior day | The Monday after expiry would take its "prior day" from the old contract (Aurum's roll window ends at expiry Friday). **The preregistered rule ("a session whose prior session is on a different contract uses no prior-day level") was implemented for CME: 18 sessions lose prior-day levels.** This was latent and harmless on LSE, whose switch fell inside the exclusion window |
| Data quality | Databento flags 12 DEV days as "degraded"; the **10 affected sessions are excluded** (data-hygiene rule, decided before outcomes) |
| Sessions | RTH 09:30–16:00 ET, ≥ 380 bars, same rules as LSE. DEV tradeable: CME 992, LSE 991; both 970; CME-only 22; LSE-only 21 |

## 2. Prior-day reference levels: CME vs LSE (970 common DEV sessions)

| Level | median \|Δ\| | 90th pct | 99th pct | > 1 pt | > 5 pt |
|---|---|---|---|---|---|
| VAL | 0.25 | 2.0 | 35.1 | 16.4% | 6.1% |
| VAH | 0.25 | 2.0 | 34.5 | 14.3% | 5.7% |
| POC | 0.25 | 3.25 | 56.1 | 18.7% | 7.1% |
| Prior-day high | 0.25 | 0.25 | 4.0 | 1.1% | 1.0% |
| Prior-day low | 0.25 | 0.5 | 1.2 | 1.0% | 0.8% |

Prior-day extremes are robust; **value-area boundaries are not**. 42 sessions differ by > 10 pts in VAL:
* ~9 because the two feeds' session sets differ ("prior day" refers to different dates);
* ~33 because the 70% value-area expansion is discontinuous, so a tape with ~30% less and partly different volume
  flips the expansion to a different boundary (10–70 pts).

Same-day RTH closes agree within a tick on all but 4 sessions, so there is no contract mismatch.

## 3. Failed-auction (BV2-VA) signals: CME vs LSE (DEV, 970 common sessions)

| Measure | Value |
|---|---|
| LSE signals / CME signals | 3,366 / 3,311 |
| Identical (same session, 5m bar, direction) | 2,845 (Jaccard **0.742**) |
| LSE-only / CME-only | 521 (15.5% of LSE) / 466 (14.1% of CME) |
| Same time, opposite direction | 1 |
| LSE-only signals with a CME signal, same direction, within ±5 min / ±15 min | 42.4% / 62.0% (timing shifts within the same excursion) |
| All DEV CME signals (all 992 CME sessions) | 3,414 in 603 sessions |

**About one signal in seven changes between tapes.** Roughly 60% of the changes are timing shifts of the same excursion;
the rest are genuine eligibility differences, driven mainly by value-area boundary sensitivity (§2). Direction almost
never changes. The LSE-based BV2-VA baseline (DEV −0.085R) therefore does not transfer one-for-one. The base must be
re-baselined on CME signals as part of E1 (outcome computation deferred, per instruction).

## 4. Expected sample size and power of the frozen E1 (DEV, signal-level filter-vs-base)

Inputs: 3,311 common-session CME base signals (5.6 per signal-session); prevalence from the pilot (feature-only):
A1 = 6.9% [3.9, 12.0], A2 = 12.6% [8.3, 18.6]. R dispersion σ ≈ 1.59, from the already-published V2 BV2-VA-4R DEV
interval (not an E1 outcome). 80% power, one-sided α = 0.025 (A1, Holm) and 0.05 (A2).

| Condition | Prevalence | Absorbed signals | MDE (naive) | MDE (intra-session ρ = 0.1) |
|---|---|---|---|---|
| A1 primary | 6.9% | 228 | **0.31 R** | **0.37 R** |
| A1 primary | 3.9% (low) | 129 | 0.40 R | 0.48 R |
| A1 primary | 12.0% (high) | 397 | 0.24 R | 0.29 R |
| A2 secondary | 12.6% | 417 | 0.21 R | 0.25 R |
| A2 secondary | 8.3% (low) | 275 | 0.25 R | 0.30 R |

Implications:
* E1 can detect only **large** absorption effects, about +0.3–0.4 R per signal over the base. For the filtered set to
  pass G1 it must also overcome the base's negative expectancy (LSE-based −0.085 R).
* A1 risks the frozen < 5% prevalence rule: the pilot CI lower bound is 3.9%. The pre-declared fallback is A2.
* A null result would rule out *large* mechanical-absorption effects in 2017–2021 NQ. It would not rule out small
  effects or the trader's discretionary read.

## 5. Is the development order-book purchase scientifically worthwhile?

| Item | Value |
|---|---|
| Windows | 2,617 exact (35,853 min) for 3,414 CME DEV signals in 603 sessions; 96 exact windows already held from the pilot |
| **Official free quote** (`mbp-1`, 10-min-aligned = accurate upper bound) | **$49.98** (1,494 aligned windows) |
| Expected bill (exact windows, minus held) | **≈ $34.73** (estimate) |
| Remaining credit (if the account started at $125) | ≈ $116.3. Confirm on the portal |
| Monthly limit | The limit the owner set (e.g. $9) would **block** this request; it needs raising for the month to at least the approved cap |

**Assessment: worthwhile, with the limits stated in §4.** It is the only affordable direct test of the component the
trader credits for his payouts. Signals, levels and order flow now come from one exchange tape. The test design is
frozen and outcome-blind to this point, and the credit cost (~$35 expected, ≤ $50 bound) is a minority of the remaining
credit. It is decisive only for large effects. That matches the trader's own claims, whose 4R targets imply large
moves, but small edges would remain undetectable.

**Alternative (zero cost):** stop E1 here. Record that the CME rebuild changes ~15% of base signals and that
value-area levels are tape-sensitive, a robustness caveat for all earlier LSE-based Model B results.

## 6. Approval requested (not acted on)

`GLBX.MDP3` `mbp-1` `NQ.c.0`, the 2,617 exact DEV windows in `cme_dev_exact_windows.csv` minus the 96 already held.
**Cap $50.00**, checked against the official aligned quote. Preconditions: the portal shows ≥ $50 of unexpired credit,
and the historical monthly limit is raised to at least the cap for the month. No validation-period or holdout data.
After download: re-baseline BV2-VA on CME (first outcome computation), then run E1 v1.3 Stage 1 exactly as frozen.
