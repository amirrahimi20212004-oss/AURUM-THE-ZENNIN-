# AREE — Intraday Data/Exposure Coverage Map, New Mechanism Hypotheses, Recommended Next Experiment

> **Audit note (2026-10-23, `32` §5, RE-43):** N2's MDE 0.54 bp and "forward about 2.0 years" are **withdrawn**: they refer to an unsigned drift, which is not an estimand. N1's figures were corrected in `29` (RE-41) and `32` (RE-42).

**Date:** 2026-10-23.
- **No historical outcome was computed.**
- Coverage was established from vendor metadata
  (`vendor_catalog_2026-10-23.json`, price fields stripped) and a
  bar-presence probe (`coverage_audit.json`: timestamps and counts only,
  prices discarded in code, fix window never requested, every request
  guarded).
- Gold 2009–2015 (RESERVED) and US indices (all SEEN) were **not
  probed**.

## 1. Coverage map

**Exposure kinds:**
- **direct:** the same instrument's outcomes were read;
- **proxy:** an equivalent instrument's were read;
- **indirect:** a related hypothesis or a coarser resolution was read;
- **unknown:** the record cannot rule it out;
- **prospective:** after 2026-10-01.

| instrument | period | data (1m/5m) | exposure | registry status | usable for |
|---|---|---|---|---|---|
| XAUUSD / GC | 2008 | not probed | proxy: GLD intraday ORB (P804/P810) | SEEN (C05) | exploratory |
| XAUUSD / GC | 2009–2015 | **not probed (reserve)** | proxy (GLD, RE-21) | **RESERVED** (C06) | nothing (no unlock) |
| XAUUSD | 2016–2022 | **available** (5m and 1h cached; 495,796 5m bars) | direct: X06 ORB after 09:30 ET, X01 state features 2021–24; C3 signals only | SEEN (C05) | exploratory (mechanism) |
| GC.F | 2016-05 → 2022 | available | direct: X06, X07 close windows | SEEN | exploratory |
| ES.F / NQ.F | 2016-05 → 2022 | **available** (1m) | direct: X05, X06, X07, X09, S03 (X14) | SEEN (C04) | exploratory |
| ES / NQ | 2008–2015 | futures **unavailable** at 1m; SPY/QQQ (supporting) available | proxy: SPY/QQQ (S01, P808, P810, P904) | SEEN (C04) | supporting only |
| US500 / US100 CFDs | 2015 → 2022 | available (P911) | direct (P911, X05, X08) | SEEN | exploratory |
| **FX majors and crosses** (EUR/USD, GBP/USD, USD/JPY, AUD/USD, USD/CHF, USD/CAD, NZD/USD, EUR/GBP, EUR/JPY, GBP/JPY) | **2008–2015** | **available, 98.8–100% density** in every sampled June week (00:00–14:00 UTC) | **unknown:** PEI-Q1's FX periods are unpublished (X11); lost work cannot be excluded (X00); daily returns seen (X03, indirect) | **SEEN by C12** (added today: unknown counts as seen) | **exploratory mechanism research.** Confirmation opens only after PEI-Q1 publishes its exposure, via an ADR |
| FX majors | 2016–2022 | available | direct: X06 ORB panel; X01 (EUR/USD) | SEEN (C08) | exploratory |
| FX, fix window 15:30–16:30 London | all | — | PEI-Q1 | **PROTECTED** (C10) | nothing |
| FDAX.F | 2008–2015 | **none** (0 bars) | — | — | — |
| FESX.F, DE30/EUR, EU50/EUR, UK100/GBP, JP225/USD | any | **not probed**: symbols absent from the registry alias table, so guard2 refuses them (fail-closed). Tick catalog starts 2024–2026 | unknown | refused until aliases are registered (an owner and ADR decision, because adding an alias is a relaxation) | — |
| **all** | **≥ 2026-10-01** | accrues prospectively | **prospective** | FORWARD (C03) | **the only independent-confirmation route available today** |

**What this means:**
- No historical Aurum-market intraday period can currently support
  independent confirmation.
- FX 2008–2015 is the one large, dense, possibly-unread sample. It
  becomes confirmatory-eligible only if PEI-Q1's exposure publication
  shows it untouched.
- **I flagged this today rather than inferring independence from
  unopened files.** That is the reason for registry cell C12, a
  tightening; ADR-0067 permits tightening.

## 2. Hypotheses (four; a fifth was rejected as recycled)

All effects, SDs and costs below are **declared assumptions** (`hypotheses_screen.json`), fixed before any outcome. Published magnitudes are to be verified from the papers themselves before any preregistration.

| | **N1 Gotobi Tokyo fix** | **N2 Gold London AM auction** | N3 FX time-of-day order flow | N4 08:30 ET release reversal |
|---|---|---|---|---|
| Mechanism | Japanese importers buy USD at the 9:55 JST Tokyo fix on 5/10-day settlement dates; a predictable demand imbalance should lift USD/JPY into the fix and partly reverse after it (published, e.g. Ito & Yamada 2017) | participants pre-position before the 10:30 London LBMA auction, so a price drift into the auction and a reversal after it (the PM-fix literature, e.g. Caminschi & Heaney 2014, predates the 2015 auction reform) | currencies weaken in their own working hours and strengthen in foreign hours, through order-flow patterns (Breedon & Ranaldo 2013) | scheduled US macro releases cause an overreaction that partly reverses in the first hour |
| Aurum instrument | USD/JPY (major FX) | XAUUSD | EUR/USD, GBP/USD, USD/JPY | US500/US100 (ES/NQ) |
| Pre-entry variables | calendar (gotobi date, Japanese business day), clock, the pre-window return | calendar, clock, the pre-auction return | clock and calendar only | release calendar, surprise sign |
| Frequency | about 60 a year | about 250 a year | 3 pairs × 250 days | about 60 a year |
| Effective n (historical) | 372 (2009-10 → 2015) | 1,750 (2016–2022) | 4,650 → n_eff about 2,325 (shared USD leg) | about 396 |
| MDE vs plausible gross | **1.45 bp vs 3 bp** | **0.54 bp vs 1 bp** | 2.32 bp vs 1.5 bp | 3.52 bp vs 3 bp |
| Cost band (ASSUMED / UNKNOWN) | 0.3–1.0 bp | 0.3–1.5 bp | 0.2–0.8 bp | 0.4–1.0 bp |
| Existing exposure | USD/JPY 2009–15 unknown (C12); 2016–22 ORB panel after 09:30 ET (the Tokyo window, 19:55/20:55 ET, is outside it); daily returns (X03). The Tokyo fix is **not** PEI-Q1's London 4pm fix, but coordinate first | XAU 2016–22 SEEN (C05), direct for ORB after 09:30 ET; the AM auction (05:30/06:30 ET) is outside that anchor; **indirect** via X01 (2021–24 all-hours features); 2009–15 RESERVED | FX 2009–15 unknown; 2016–22 direct (X06 ORB conditions on direction, not time of day): indirect | ES/NQ SEEN; X04 release windows (XAU/EUR) |
| Falsification tests | non-gotobi days (placebo); Japanese-holiday date shifts; the post-fix reversal sign; pre-fix vs post-fix windows; no effect in EUR/GBP (no JPY leg) | non-auction days and hours; the PM-auction window excluded (adjacent to C11); a sign test on the post-auction reversal; a 2016–19 vs 2020–22 split | the sign flips between local and foreign hours, by currency; DST-mismatch weeks (clock vs local hours) | needs a release calendar |
| **Permissions** (`feasibility.permissions`) | **MECHANISM ✓**, ECONOMIC ✗ (costs unmeasured, fidelity none), **CONFIRMATION ✓ (forward, about 1.5 years)** | **MECHANISM ✓**, ECONOMIC ✗, **CONFIRMATION ✓ (forward, about 2.0 years)** | ✗ ✗ ✗: underpowered at the plausible effect (forward needs about 15 years) | ✗: no calendar data (B-10) |
| Screen class | researchable now (exploratory) | requires cost measurements (economic claim only) | not worth further work | requires better data |
| Information gain (historical) | 2.0 bits, 0.40 bits per effort day | 1.9 bits, 0.48 bits per effort day | 0.65 bits | (0.9 bits; blocked) |
| Value if it fails | a clean null on a published, mechanism-backed fix anomaly | bounds auction pre-positioning after the 2015 reform | — | — |

**Rejected as recycled (not ranked):**
- an FX London-open range breakout (the ORB family, X06);
- intraday momentum on FX (the P904 A1 / C4 family);
- any month-end or fix-window idea (S02/S03/C1/PEI-Q1);
- any sweep-and-reject structure (C3, P911 H3).

## 3. Recommended next experiment: N1, the Gotobi Tokyo-fix mechanism study (mechanism permission only)

**What it is.** A preregistered, signals-free design, then **one**
historical mechanism test on USD/JPY. Gross bp only. No economic claim.
- **Discovery:** 2009-10 → 2012.
- **Validation:** 2013–2015.
- Both are labelled EXPLORATORY (C12).
- **Followed by** a prospective test from the approval date, which is
  the independent confirmation (about 1.5 years to the MDE at the
  assumed effect).

**Why its information value exceeds its cost:**
1. **About 2 bits for about 5 effort days.**
   - The data are already reachable (1m, dense).
   - The implementation is small: calendar logic and two fixed windows,
     no strategy engine.
   - N2 has slightly more bits per day (0.48 vs 0.40) under the same
     declared assumptions.
2. **N1 is preferred on evidence quality, which the bits figure
   misses:**
   - (a) It is the only candidate with an **upgrade path to historical
     independence**. If PEI-Q1's exposure publication clears FX
     2009–2015, the validation years can become confirmatory through an
     ADR. N2's only clean historical span (2009–2015) is reserved.
   - (b) **It has the sharpest falsifiers:**
     - a placebo calendar (non-gotobi days);
     - holiday shifts;
     - a currency without a JPY leg;
     - a signed post-fix reversal.
   - (c) **The payer is identifiable** (importers' USD settlement at
     the fix), so a positive result has a mechanism, not only a pattern.
3. **The plausible effect (3 bp) clears the assumed cost band (0.3–1.0
   bp) by a wide margin.** So a mechanism result would justify the
   economic stage: USD/JPY Tokyo-session spreads would be added to the
   FTMO measurement.
4. **Value even if it fails:** a clean null on a published anomaly,
   with its own falsifiers, is the programme's first test on a sample no
   AREE or Aurum study has opened.

**Risks, stated:**
- The published effect may have decayed. At a true effect of 1.5 bp the
  historical MDE (1.45 bp) is borderline.
- The effect and SD assumptions must be replaced by the papers' own
  numbers **before** freezing.
- **The owner must confirm two things first:**
  - that PEI-Q1 claims no Tokyo-fix work;
  - whether to request PEI-Q1's FX exposure publication.

**Not done:** no implementation, no signal code, no outcome read. It
awaits separate approval.

## 4. Separation of claims (owner F)

| level | N1 if approved |
|---|---|
| Predictive mechanism | the only claim the historical test can make, at most EXPLORATORY |
| Strategy implementation | none: calendar windows only, no strategy engine |
| Economic viability | not claimed. Needs measured USD/JPY Tokyo-session FTMO spreads and verified fidelity |
| Independent validation | prospective data only (or 2013–2015, if PEI-Q1 clears it and an ADR is approved) |
| Prop-firm compatibility | not assessed |
