# AREE Pilot S01 — Results: OPEN_DRIFT conditional discovery

**Run:** 2026-10-22, once, as frozen.
- Preregistration sha256 `1b3032f1…77cf`, committed in `9742537` and
  pushed **before** the run.
- `pilot.py run` checked the hash and passed the real-data leakage gate
  before any statistic.

**Machine-readable outputs:**
- `pilot_s01_results.json`: every cell, the data manifest with sha256,
  and the session audit;
- `pilot_s01_opportunity_ledger.csv.gz`: 7,287 opportunities. It holds
  derived values only (features, R, stop in bp), **no vendor prices**,
  because the LSE licence is unverified.

## Answer

**No pre-entry condition separates good OPEN_DRIFT days from bad ones at
this power.**
- **0 of 31 cells survive Holm in EXPLORE.** The smallest raw p is
  0.0165; its Holm p is 0.51.
- So no candidate exists, no policy was formed, CHECK was not read cell
  by cell, and the frozen status is **"no detectable single-feature
  conditional structure at this power"**.
- This was the outcome recorded as most likely before the run
  (`07-methodology-ledger.md`, E001).

**What it does not mean.** It does not show that OPEN_DRIFT has no
conditional structure. The test could only see large conditional
differences (§3).

## 1. Integrity

| check | result |
|---|---|
| Preregistration hash | matched |
| Leakage gate (real 2010 sessions, every bar ≥ 5 overwritten with 1e9) | pass |
| Offline structural tests | 17 pass |
| Partition guard | only 2008–2022 fetched; the forbidden windows are refused before any request (tested) |
| Sessions, SPY | 3,777 days seen; 38 incomplete (early closes, gaps) dropped, never filled; 0 duplicates; 0 bad OHLC; **3,739 valid** |
| Sessions, QQQ | 3,777 seen; 61 dropped; **3,716 valid** |
| Data distinctness | SPY and QQQ share the vendor minute grid but have distinct prices (spot-checked 2010, 2020, 2022) |

## 2. The unconditional V1 rule on ETFs (reported, not gated)

Net R per trade. t is date-clustered; the CI is a 95% month-block bootstrap.

| partition | cost | n (dates) | mean R | t | 95% CI | total R | max DD (R) |
|---|---|---|---|---|---|---|---|
| EXPLORE 2008–16 | gross | 4,326 (2,226) | +0.046 | 2.31 | +0.010 … +0.085 | +200.7 | 57.8 |
| | **base** | | **+0.028** | **1.37** | −0.009 … +0.066 | +119.2 | 85.7 |
| | conservative | | +0.008 | 0.37 | −0.031 … +0.046 | +32.6 | 122.0 |
| CHECK 2017–22 | gross | 2,961 (1,494) | +0.036 | 1.40 | −0.005 … +0.075 | +106.2 | 65.3 |
| | **base** | | **+0.013** | **0.51** | −0.027 … +0.052 | +39.0 | 81.4 |
| | conservative | | −0.007 | −0.26 | −0.047 … +0.032 | −19.5 | 96.3 |

**By instrument** (gross / base):

| | SPY | QQQ |
|---|---|---|
| EXPLORE | +0.014 / −0.006 (t −0.25) | **+0.079 / +0.062 (t 2.61)** |
| CHECK | +0.013 / −0.012 (t −0.42) | +0.058 / +0.038 (t 1.30) |

**By year.** Base summed R; total +158.2 R over 2008–2022.

| year | sum (R) |
|---|---|
| 2008 | +58.6 |
| 2009 | +3.3 |
| 2010 | −23.7 |
| 2011 | +22.3 |
| 2012 | −34.7 |
| 2013 | +11.4 |
| **2014** | **+91.7** |
| 2015 | −23.0 |
| 2016 | +13.2 |
| 2017 | −0.9 |
| **2018** | **+67.9** |
| 2019 | −5.5 |
| 2020 | +30.4 |
| 2021 | −43.8 |
| 2022 | −9.0 |

**Other facts:**
- Break-even round trip (stop slippage = ½): **2.39 bp** in EXPLORE,
  **1.69 bp** in CHECK. P912's CFD figure was 3.29 bp.
- EXPLORE mean excluding the top 1%: −0.011 R.
- Stop exits: 36%.
- Median stop: 59 bp.

**Reading.**
1. **The gross drift reappears on exchange-traded ETFs, at P911/P912's
   magnitude** (+0.04 to +0.05 R gross). That is consistency, **not
   independence**: QQQ 2008–2026 is P808's own sample.
2. **It lives almost entirely in QQQ.** SPY is ≈ 0 in both partitions.
   This agrees in sign with P911 (US100 +0.034 > US500 +0.015). It
   weakens a market-wide "opening auction under-reaction" story and
   points to something Nasdaq-specific. **Post hoc, not a finding.**
3. **The fragility signatures are unchanged.** Three years (2008, 2014,
   2018) carry more than the total. The ex-top-1% mean is negative. CHECK
   base is +0.013 R (t 0.51), and conservative costs erase it.

## 3. Conditional cells (EXPLORE, base cost; full table in JSON)

Top five by raw p. **None survives Holm.**

| cell | n in | diff (R) | t | raw p | Holm p |
|---|---|---|---|---|---|
| vol_expansion = low (D20/D100 < 0.87) | 1,390 | −0.098 | −2.40 | 0.017 | 0.51 |
| consistency = 5 (all 5 bars agree) | 172 | +0.226 | +2.16 | 0.031 | 0.93 |
| sig_strength = low | 1,442 | −0.073 | −2.05 | 0.040 | 1.00 |
| prev_ret_aligned = 1 | 2,079 | −0.082 | −2.04 | 0.041 | 1.00 |
| gap_aligned = −1 (opening against the gap) | 1,800 | +0.078 | +1.84 | 0.066 | 1.00 |

**How many raw p < 0.05 to expect.** Five cells have raw p < 0.05,
against 1.55 expected under the null. The cells are correlated (terciles
of related features), so this is weak, unadjusted evidence of
heterogeneity. It is not usable as a filter.

**Power** is the binding fact. The cell-difference SE is about 0.035 to
0.05 R. With Holm over 31 cells (α ≈ 0.0016 for the first step), the
minimum detectable conditional difference at 80% power is about
**0.14 to 0.20 R**. That is **four to six times the unconditional
drift**. Only an extreme concentration (a filter that turns +0.03 R into
+0.15 R) could have passed. Ordinary heterogeneity was invisible to this
design.

## 4. Postmortem (Phase 8 questions)

1. **What did we predict?** Most likely, no cell survives Holm. Plausible
   carriers: the volatility regime and gap alignment.
2. **What happened?** No survivor.
   - The two "plausible carriers" appear among the top raw-p cells, but
     with signs that **contradict the sibling-rule prior**.
   - Gap alignment: drift is better when the open moves *against* the
     overnight gap, not with it as P812 found for ORB.
   - Volatility regime: drift is worse after *contracting* volatility,
     not better "after quiet" as P815 found.
   - Unadjusted, post hoc.
3. **Why did the result differ from hope (not from prediction)?** The
   unconditional drift is about 0.03 R. Conditional differences large
   enough to clear a 31-cell Holm bar at n ≈ 4,300 would have to be
   implausibly large.
4. **Was the hypothesis wrong?** Not shown. The test resolves only large
   effects.
5. **Was the implementation flawed?**
   - No defect found: the hash, leakage, partition and session audits
     all pass.
   - **One design weakness was found before the run** (synthetic smoke
     test). Gate 5, conservative total R versus unfiltered, compares two
     noisy point totals. It can fail a genuine planted effect by chance.
     It was not exercised here (no candidates). It is recorded for S0x
     (MP-4).
6. **Was the data adequate?**
   - Adequate for the unconditional rule.
   - Inadequate for cell-level discrimination: two instruments, and the
     effect is concentrated in one of them.
7. **Did the design hide conditional effects?** Possibly, in two ways.
   - **(a) Pooling SPY with QQQ.** If the effect is QQQ-specific, every
     SPY trade in a cell dilutes it.
   - **(b) Terciles,** not a pre-specified monotone (dose-response) test.
     `sig_strength` low −0.073 / high +0.065 looks like a gradient, which
     a single trend test would have tested with one degree of freedom,
     not two.
8. **Did the method introduce bias?**
   - Tercile cut points come from EXPLORE only.
   - Features are causal (poison test).
   - No selection was made on outcomes.
   - No bias found.
9. **What new information was produced?**
   - **(i)** OPEN_DRIFT's gross drift reproduces on exchange-traded ETF
     prints, not only CFD quotes.
   - **(ii)** It is concentrated in QQQ; SPY ≈ 0.
   - **(iii)** At this n, single-feature conditioning cannot rescue it.
     Any conditional story needs a far more targeted, lower-multiplicity
     design.
   - **(iv)** Break-even on ETFs is 1.7–2.4 bp. That is below P912's
     3.29 bp CFD break-even, because the ETF stop is narrower in bp
     terms.
10. **The most informative next test is not another S01 variant.**
    - The FTMO cost measurement (P912 §C) can still terminate the whole
      family cheaply.
    - On the research side, it is at most **one** amendment, **S01-A1**,
      preregistered **before** reading CHECK further:
      - QQQ only (a disclosed, post-hoc restriction);
      - three pre-specified **monotone trend tests** (signal strength,
        volatility expansion, gap alignment) instead of 31 cells, so
        Holm runs over k = 3;
      - CHECK 2017–2022 as its one validation read.
    - Whether that amendment is worth its trial budget is an owner
      call. By the brief's "do not endlessly optimise" rule, AREE's
      recommendation is to **spend the next run on shortlist #2
      (MONTH_END_REBAL)** instead. It is a mechanism with a named payer
      and an independent publication.

## 5. Status changes

- **AUR-S14 OPEN_DRIFT:** unchanged at **INCONCLUSIVE** (P912).
  - Conditional research is now *performed* (S01: none detected at
    MDE ≈ 0.14–0.20 R).
  - The OPEN_DRIFT conditional family has used 1 of 4 budgeted runs.
- **No holdout or reserved data was consumed.** CHECK was read only
  unconditionally, for the reported summary. It was never read per
  cell.

## 6. Correction (2026-10-22, AREE review `08` §1.3)

§2 reading item 2 ("lives almost entirely in QQQ … points to something
Nasdaq-specific") is **withdrawn for the phenomenon**. It describes the
S01 *trade* only.

Measured directly (signed bp from 09:35, no stop, EXPLORE only;
`design_study_open_drift.json`), SPY carries the drift too:
- +2.6 bp at 30 minutes (t 3.07);
- +4.6 bp to the close (t 2.18).

The trade's stop and R scaling erase it. This section is appended; the
original text above is left as written.

