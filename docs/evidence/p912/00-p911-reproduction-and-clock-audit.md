# P912 Phase 0 — P911 Reproduction and Clock Audit

**Scripts:** `apps/core/scripts/research/p912/`
- `reproduce.py` writes `reproduction.json`;
- `clock_verify.py` writes `clock_verification.json`;
- `calendar_audit.py` writes `calendar_audit.json`;
- `breakeven.py` writes `breakeven.json`.

**Inputs:**
- the committed P911 code (imported unchanged);
- the 60 HistData zips, every sha256 re-verified against
  `p911/hd_manifest.json` (0 mismatches);
- the Dukascopy cache.

All ten P911 documents were read before this work.

## 1. Where H1 is implemented

- **Rule:** `apps/core/scripts/research/p911/rules.py::open_drift`, using
  the defaults w = 5, stop_mult = 0.5, anchor = 0.
- **Execution:** `sim.py::resolve`.
- **Sessions:** `tape.py::hd_sessions`, under the measured clock.
- **Costs:** `sim.SCENARIOS`.
- **Run:** `run.py`. The executed configuration is fixed by P911's
  sha256-pinned preregistration `1823f7ce…` (commit `5cbcaff`).

## 2. Reproduction: every trade, every headline number

**All P911 trades (discovery, validation and holdout, all three
hypotheses) were recomputed from the raw data and are identical to the
committed ones.** Maximum absolute difference: 0. The holdout was
re-read for reproduction only; P911's `holdout_lock.json` was not
touched.

| P911 figure | reproduced | source |
|---|---|---|
| H1 discovery base | +0.0300 R, t 1.00, CI −0.020 … +0.079 | `reproduction.json` H1.discovery |
| H1 validation base | +0.0182 R, t 0.50 | H1.validation |
| H1 discovery + validation base | +0.0252 R, t 1.09, CI −0.015 … +0.064; gross +0.0502 (t 2.17); conservative −0.0003 | H1.disc_val |
| H1 holdout base | +0.0523 R, t 1.52, CI −0.0005 … +0.109; conservative +0.0234 | H1.holdout |
| Holm-adjusted p | discovery 0.474, validation 0.929 (H2 and H3 1.0), identical to committed | H1.holm |
| mean excluding top 1% (disc + val) | −0.0216 R | describe_base |
| **2018 contribution** | **80.4% of the disc + val summed R; without 2018 the mean is +0.0056 R** | by_year_sum_base |
| worst trade | −3.4916 R, US500, 2015-08-24 | worst_trade |
| "break-even ≈ 2.4" | 2.366 × the base scenario (linear) | p911_breakeven_x_base |
| GER40 transfer | disc + val +0.012 (t 0.45); holdout +0.009 (t 0.21) | transfer_GER40_committed |
| controls | random direction p 0.011; day shift −0.032 (t −1.41); midday −0.014 (t −0.80) | controls_committed |

**Discrepancies, recorded rather than reconciled:**
1. **2018.** P911 wrote that 2018 "accounts for most of the pre-holdout
   mean". The exact share is **80%**, and without 2018 the
   pre-holdout mean is **+0.006 R**.
2. **"≈ 2.4 bp".** P911's figure is a multiple of a two-part scenario,
   not a round-trip spread. Corrected in `02`.
3. **The −3.49 R trade is a data artefact.** It was described in P911 as
   "a gap-through a stop". See `06`; the defect invalidates part of
   P911's H1 evidence.

## 3. Clock audit

**P911's adopted convention:**
- **Through 2018:** New York wall time. Verified independently in 2015
  against Dukascopy (UTC), with correlation 0.95–0.99 at lag 0 in winter,
  the US–EU gap weeks and summer.
- **From 2019:** London − 5 h. In P911 this was **inferred** from market
  signatures (the CME halt and the Xetra open), **not** from an
  independent clock.

**New in P912: an independent check for 2019+.** Dukascopy US500 bid
minutes are stamped in UTC by the vendor. 33 days were fetched slowly.

| window | New York | EST fixed | London − 5 h (adopted) |
|---|---|---|---|
| spring gap 2021 (10 days) | 1.00 at lag **+60** | 1.00 at lag 0 | **1.00 at lag 0** |
| spring gap 2024 (13 days) | 1.00 at lag **+60** | 1.00 at lag 0 | **1.00 at lag 0** |
| summer 2024 (10 days) | 1.00 at lag 0 | 1.00 at lag **−60** | **1.00 at lag 0** |

**The adopted convention is now independently verified for 2015 and for
2019+ (2021, 2024).** Only 2016–2018 still rests on signatures (the CME
halt at a constant 17:00 and the Xetra open at 04:00 in the gap weeks).

**Exposure and consequence of the unverified years.**
- 78 H1 trades fall in the 2016–2018 US–EU gap weeks.
- Rebuilt under the alternative clock, the pre-holdout pooled mean moves
  from **+0.0252 to +0.0235 R** (+0.0231 if those trades are dropped).
- **Immaterial.**

**Side finding: the two feeds are not independent from 2019.** HistData
and Dukascopy minute changes correlate at **1.000** from 2019 onward.
- The two are almost certainly the same upstream feed.
- So P911's Dukascopy-based conservative spread is the quoted spread of
  that same feed in 2015–16.
- "Independent feed" in P911 means independent of LSE (P808), **not** of
  Dukascopy.

## 4. Calendar, holidays, outages

- **Time zones are kept separate.** UTC is the internal key. Exchange
  time uses `zoneinfo` America/New_York (US500, US100) or Europe/Berlin
  (GER40). The file clock is converted explicitly, with a different
  conversion before and after 2019. DST is never handled as a fixed
  offset.
- **NYSE calendar** (full holidays, 13:00 early closes, and the closures
  on 2018-12-05 and 2025-01-09): **no valid US500 or US100 session falls
  on a holiday or early-close day**, and no H1 trade does. The 95%
  minute-coverage rule excludes them all.
- **Missing sessions are absent, not zero-return.** A session that fails
  validity produces no trade. Tested since P911.
- **Valid-session share by year (US500):**
  - 2015: 0.89; 2016: 0.83; **2017: 0.43**; 2018: 0.91; 2019: 0.93;
  - 2020–22: ≥ 0.98; **2023: 0.56**; 2024–26: ≥ 0.98.
  - US100 is ≥ 0.97 except **2023: 0.56**.
  - The losses are vendor outages. They depend on the feed, not on
    prices.
- **Does the clock correction introduce look-ahead?** No. It changes
  which wall-clock minute is labelled 09:30. All signals still read
  bars before the entry bar (P911's future-poisoning test).
- **Does it select the sample?** Only through the coverage rule, which
  is outcome-independent.

## 5. Conclusion of Phase 0

- **The inherited H1 numbers reproduce exactly, and the clock is
  verified.**
- **The −3.49 R trace exposed a separate implementation defect:**
  forward-filled bars were used as executable prices.
- That defect, not the clock, is what requires the corrected
  reassessment preregistered in `01` (section B) and reported in `06`.
