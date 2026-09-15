# M105 — Edge Census

**Date:** 2026-09-15
**Published artifact:** https://claude.ai/artifact/6SSw4KaXdiShJgTG78Vbks
**Reproduce:** `apps/core/scripts/research/m105/census.py`
**Raw output:** [`census_result.json`](census_result.json)

> ## Research verdict
>
> # No measurable edge currently exists.
>
> 145 candidate edges were measured out of sample across 8 families, 31
> signals, 13 instruments and 5 horizons. **Zero are SUPPORTED.** Two
> reached CANDIDATE, and both were then investigated and found to be
> artifacts of the measurement rather than properties of markets.
>
> **Recommendation: stop signal research on this data.** Every family here
> is a function of the same daily OHLC series, and the census has now
> searched that series broadly enough to say the exercise is not
> information-limited by cleverness. It is information-limited by data.

---

## 1. What ran, and why this way

| | |
|---|---|
| Instruments | 13 — FX (4), metals (2), crypto (2), equity (2), rates (TLT), credit (HYG), gold (GLD) |
| Bars | 57,299 |
| Signals | 31 across 8 families |
| Horizons | 1, 3, 5, 10, 20 days |
| **Candidate edges measured** | **145** |
| Rotations per screened signal | 100 |
| Family-wide Bonferroni bar | **0.05 / 145 = 0.000345** |
| Empirical p floor at 100 rotations | 0.0099 |

**No new systems were built.** Forecasts come from `forecast.producers`,
scores from `forecast.scoring`, lift from `forecast.knowledge`, the paired
comparison from `forecast.skill`, economics from `forecast.expectancy`, and
multiplicity control from `causal_discovery`. This milestone contributed
signal definitions and a harness.

**Strict train/test split, not a walk-forward.** Every distribution is
estimated once on the first 70% of history and applied unchanged to the last
30%. The brief requires out-of-sample survival, and an expanding window
leaves every measurement partly in-sample.

The split was verified rather than asserted:

| Check | Result |
|---|---|
| Corrupt the **training** period → does the fitted forecast change? | **Yes** (z +0.000 vs −3.555) — the fit is live |
| Corrupt the **test** period → does the score change? | **Yes** (z −10.665) — the scoring is live |
| Corrupt the **test** period → does the *fitted forecast* change? | **No — byte-identical.** No leakage |
| Replay | Identical |

The middle check matters: a harness that always returned zero would pass a
leakage test vacuously. It does not.

**Empirical p-values throughout.** M104 established that the null
distribution of conditional lift is not standard normal on this data. Every
p-value here comes from rotating the signal's own series, preserving its
autocorrelation and destroying only its alignment with returns.

**Two corrections made to this milestone's own harness before the final run:**

1. **The significance test had no power on most signals.** The first version
   tested directional lift, which is identically zero whenever the
   conditional distribution leans the same way as its baseline — 19 of 26
   signals in the pilot. Those signals had their log-loss improvement
   measured and never tested. The primary statistic is now the **paired
   proper-scoring-rule comparison** (`forecast.skill`), which has power on
   all 26.
2. **The family was being shrunk.** `assess_family` was called on only the
   screened p-values, which loosens every threshold — the exact failure
   `test_shrinking_the_family_loosens_every_threshold` pins in the test
   suite. Bonferroni is now computed against the true family size of 145.

**Economic value is measured against the baseline's own trade.** The first
version reported +8 to +17 bps for signals with negative lift. That was
market drift: over a rising test window, any signal whose forecast says
"long" earns basis points whether or not it carries information. The column
now reports the difference between what the signal earned and what
climatology earned on **the same bars**, both after a 10 bps round trip.

---

## 2. Ranked table of candidate edges

Top 25 of 145 by \|z\|. Full table in `census_result.json`.

| Signal | Horizon | n | Lift | ΔBrier | ΔLogLoss | Econ (bps) | p | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `B_meanrev_stretch` | 20d | 2513 | +0.0521 | +0.0077 | +0.0069 | +10.04 | 0.00990 | CANDIDATE |
| `F_dow_fri` | 1d | 2981 | +0.0282 | +0.0739 | +0.1138 | +0.29 | 0.00990 | CANDIDATE |
| `D_xa_crypto_to_risk` | 1d | 1884 | +0.0000 | -0.0099 | -0.0265 | -3.17 | 0.06579 | DEAD |
| `F_dow_wed` | 1d | 3019 | +0.0066 | +0.0067 | +0.0145 | +3.89 | 0.07921 | DEAD |
| `F_dow_tue` | 1d | 3026 | +0.0026 | +0.0046 | +0.0098 | +0.00 | 0.08911 | DEAD |
| `F_dow_mon` | 1d | 2894 | -0.0176 | +0.0027 | +0.0073 | -0.32 | 0.21782 | DEAD |
| `D_xa_crypto_to_risk` | 5d | 1872 | +0.0000 | -0.0171 | -0.0336 | -6.04 | — | DEAD |
| `H_vol_persistence` | 1d | 563 | +0.0000 | +0.0042 | +0.0150 | +0.00 | — | DEAD |
| `B_meanrev_below_20d` | 1d | 7988 | -0.0601 | +0.0007 | +0.0028 | +0.00 | — | DEAD |
| `F_dow_thu` | 10d | 2965 | -0.0132 | -0.0010 | -0.0006 | -1.57 | — | DEAD |
| `D_xa_crypto_to_risk` | 3d | 1878 | +0.0000 | -0.0099 | -0.0257 | +0.00 | — | DEAD |
| `E_regime_low_vol` | 1d | 8687 | -0.0260 | -0.0001 | +0.0004 | -0.91 | — | DEAD |
| `C_vol_compression` | 5d | 7903 | -0.0338 | -0.0019 | -0.0028 | +1.96 | — | DEAD |
| `B_meanrev_stretch` | 1d | 2538 | -0.0106 | -0.0015 | -0.0025 | +0.00 | — | DEAD |
| `F_turn_of_month` | 1d | 2362 | +0.0140 | +0.0011 | +0.0020 | -0.35 | — | DEAD |
| `E_regime_low_vol` | 10d | 8626 | -0.0175 | -0.0024 | -0.0029 | +0.00 | — | DEAD |
| `D_xa_crypto_to_risk` | 10d | 1857 | +0.0000 | -0.0228 | -0.0361 | -5.44 | — | DEAD |
| `E_regime_low_vol` | 5d | 8655 | -0.0289 | -0.0010 | -0.0015 | +0.11 | — | DEAD |
| `F_dow_thu` | 1d | 2987 | -0.0090 | +0.0015 | +0.0066 | -1.61 | — | DEAD |
| `B_meanrev_below_60d` | 1d | 7754 | -0.0622 | +0.0006 | +0.0024 | +0.00 | — | DEAD |
| `E_regime_ranging` | 3d | 8879 | -0.0076 | -0.0008 | -0.0011 | +0.51 | — | DEAD |
| `C_vol_compression` | 10d | 7874 | -0.0231 | -0.0047 | -0.0053 | -3.06 | — | DEAD |
| `A_momentum_1d` | 1d | 8911 | +0.0192 | -0.0002 | -0.0007 | +0.40 | — | DEAD |
| `C_vol_compression` | 3d | 7918 | -0.0181 | -0.0011 | -0.0018 | +0.00 | — | DEAD |
| `A_momentum_5d` | 1d | 9057 | -0.0032 | +0.0002 | +0.0002 | -0.13 | — | DEAD |

`Econ (bps)` is per occurrence, net of a 10 bps round trip, **relative to
what the baseline earned on the same bars**. `p` is empirical, from 100
rotations; `—` means the signal was not among the 6 screened, its \|z\|
being too small to reach any threshold.

---

## 3. Edge survival table

| Status | Count | Meaning |
|---|---:|---|
| **SUPPORTED** | **0** | survives its own null, costs, and the family-wide correction |
| **CANDIDATE** | **2** | survives its own null and costs, but not 0.05/145 |
| **DEAD** | **143** | fails significance, or costs, or was never in contention |

### By family

| Family | Edges | Best \|z\| | Best signal | Supported |
|---|---:|---:|---|---:|
| Momentum | 25 | 1.72 | `A_momentum_1d@1d` | 0 |
| Mean Reversion | 20 | 19.48 | `B_meanrev_stretch@20d` | 0 |
| Volatility | 10 | 2.38 | `C_vol_compression@5d` | 0 |
| Cross Asset | 20 | 4.26 | `D_xa_crypto_to_risk@1d` | 0 |
| Regime | 20 | 2.46 | `E_regime_low_vol@1d` | 0 |
| Seasonality | 30 | 8.79 | `F_dow_fri@1d` | 0 |
| Relative Strength | 10 | 0.96 | `G_rs_top_decile@1d` | 0 |
| Persistence | 10 | 2.99 | `H_vol_persistence@1d` | 0 |

**Momentum — the most-studied family in the literature and the largest here
at 25 edges — peaks at \|z\| = 1.72.** Relative strength peaks at 0.96.
Neither reaches the uncorrected 1.96, let alone the family bar.

Economic value across all 145 edges: median **+0.00 bps**, 55 exactly zero
(the signal never changed the trade decision), range −49.60 to +15.10.

---

## 4. Edge opportunity ranking, and why it is empty

Ranked by expected economic value after costs, both survivors:

| Rank | Signal | Econ (bps) | Empirical p | Verdict after investigation |
|---|---|---:|---:|---|
| 1 | `B_meanrev_stretch@20d` | +10.04 | 0.0099 | **Artifact — KF-012** |
| 2 | `F_dow_fri@1d` | +0.29 | 0.0099 | **Artifact — KF-011** |

Neither survives inspection, so the opportunity ranking is empty. Both
mechanisms are now recorded as known failures because both will recur.

### `F_dow_fri@1d` — a bar-count horizon is not a constant-length horizon

A "1-day" forecast made on a Friday resolves on Monday. Measured on SPY:

| Weekday | Mean calendar days to next bar |
|---|---:|
| Monday | 1.01 |
| Tuesday | 1.01 |
| Wednesday | 1.03 |
| Thursday | 1.10 |
| **Friday** | **3.09** |

Conditioning on Friday silently conditions on **horizon length**. The
conditional distribution correctly learns "bigger moves, fewer flats" and
scores far better than an all-weekday baseline — log-loss improvement
reached +0.519 on GBP/USD. It carries no directional information: lift is
exactly 0.0000 on 11 of 13 instruments, and economic value is +0.00 bps on
12 of 13.

### `B_meanrev_stretch@20d` — denominator collapse in the skill statistic

The combined z of 19.48 comes from one cell:

| Instrument | skill z |
|---|---:|
| **ETH/USD** | **+67.83** |
| USD/JPY | +0.87 |
| XAU/USD | +0.67 |
| every other instrument | −0.15 … +0.49 |

On ETH/USD the conditional distribution is P(up) = 0.5236 against a baseline
of 0.5220. The paired log-loss differences across 120 test windows take
**exactly two distinct values** — 0.002937 and 0.003157. Their variance is
near zero, so the t-statistic's denominator collapses and z explodes on a
mean effect of **+0.003**. The difference is real and utterly consistent;
it is also worth nothing.

The economic figure is similarly concentrated: +132.07 bps on TLT, +23.32 on
USD/JPY, −16.65 on HYG, and 0.00 on eight of thirteen.

**No minimum-effect-size gate was added.** Choosing that threshold on the
data that motivated it is the parameter search this programme forbids. The
artifact is documented instead, with the diagnostic that identifies it.

---

## 5. Standing of the claims

**VERIFIED FACT.** 145 candidate edges were measured out of sample with a
verified-clean train/test split. Zero reached SUPPORTED. The two that
reached CANDIDATE were investigated and both are measurement artifacts with
identified mechanisms.

**VERIFIED FACT.** Momentum, across 25 edges and five horizons on 13
instruments, peaks at \|z\| = 1.72 — below the uncorrected 1.96 threshold
before any multiplicity correction is applied.

**VERIFIED FACT.** For 55 of 145 edges the economic value against baseline
is exactly zero: the signal never changed the trade decision. The median
across all 145 is +0.00 bps.

**NOT ESTABLISHED.** That no edge exists in markets. What is established is
that no edge is measurable *in this data* by *these methods*: daily OHLC on
13 instruments, eight signal families, five horizons. M103 already
established that the inputs most likely to carry participant information —
aggressor flow, order-book depth — are not obtainable from this vendor at
all.

**NOT ESTABLISHED.** That `B_meanrev_stretch` or any DEAD signal is
worthless. The census is powered to reject and, at 100 rotations against a
0.000345 bar, is not powered to confirm anything. That limit is arithmetic,
not opinion: certifying one signal would need roughly 2,900 rotations.

---

## 6. Recommendation

**Stop signal research on this data until a new information source is
added.**

The case is not that the search was unlucky. It is that four milestones have
now converged on the same finding from different directions:

- **M102** — conditioning on observable state makes forecasts *worse*, mean
  skill z −0.666 over 84 cells.
- **M103** — the inputs most likely to carry information are not observable
  from this vendor: no trades, ticks, quotes, depth or book endpoints.
- **M104** — every apparent discovery dissolved under a correct null.
- **M105** — a broad census of eight families finds nothing, with the
  largest family peaking below the uncorrected significance threshold.

Every signal in this census is a function of the same daily OHLC series.
More functions of that series will not help, and the machinery to test them
is now good enough to say so quickly and cheaply: **the next candidate can
be measured in under an hour, and will be rejected if it deserves to be.**

What would change the answer is new information — intraday microstructure
from a venue feed, positioning data, fundamentals, or anything not derivable
from a daily bar. That is a data-acquisition decision, not a research one.
