# M92 — Pre-Registration: Invariance Audit

**Registered 2026-09-12, before any M92 measurement.** Kill rules are taken
verbatim from the M92 brief and are binding. Where a result later triggers a
kill rule, the finding is archived as written — not reinterpreted, not rescued,
not re-thresholded.

---

## 1. Purpose

M92 does not look for alpha. It determines which observations from M76–M91
remain true after every known source of illusion has been removed.

A finding "survives" only by passing **every** branch of the invariance matrix.
One FAIL archives it. UNKNOWN does not archive, but it does bar the finding from
being called surviving — it is held as **UNRESOLVED** with the specific missing
test named.

## 2. Kill rules (binding, from the brief)

| # | Rule | Action |
|---|---|---|
| KR-1 | Sign reversal in any tested partition of n ≥ 5,000 | Archive |
| KR-2 | Failure in validation (walk-forward, out-of-time, holdout) | Archive |
| KR-3 | Price-definition dependence (bid vs mid vs ask changes the effect materially) | Archive |
| KR-4 | Depends on a known data artifact | Archive |
| KR-5 | Disappears under measured execution costs | Archive |
| KR-6 | A negative control ranks highly | Invalidate the whole campaign |
| KR-7 | Survives only in one isolated period | Archive |

**"Materially" for KR-3 is fixed now, before measurement:** a change in |IC| of
more than **20%** between any two of bid, mid and ask on identical rows, or any
sign change. M86 Phase 1 measured 0.1–0.2% for the main effect, so 20% is two
orders of magnitude of slack — chosen to be un-gameable, not tight.

**KR-6 "ranks highly" is fixed now:** a negative control whose statistic reaches
**≥ 50%** of the real finding's statistic on the same rows.

## 3. Invariance matrix — the eight branches

Every surviving finding is tested on all eight independently:

```
Finding
├─ Bid                     price series built from the bid
├─ Mid                     (bid+ask)/2
├─ Ask                     price series built from the ask
├─ Validation Window       out-of-time / walk-forward
├─ Cross Instrument        XAU/USD, EUR/USD, NAS100/USD
├─ Cross Regime            every regime partition of n >= 5,000
├─ Measured Cost           M90 median / p90 / p95 spread, M91-corrected
└─ Data Quality Robustness independent of every catalogued artifact
```

Each branch reports **PASS / FAIL / UNKNOWN** with the evidence that produced it.

## 4. Part 4 — the central question, stated before measurement

> Does the required significance ceiling decay faster than the observed
> predictive decay?

Two rates are reported:

- `observed_decay_rate` — how |IC| falls with horizon h
- `required_decay_rate` — how the significance ceiling falls with horizon h

The ceiling falls because the block-permutation null scales with the number of
**independent** blocks, which shrinks as h grows. If the ceiling falls faster
than the effect, long horizons become reachable. If the effect falls faster, or
both fall together, they do not.

**Pre-registered expectation, recorded before running it:** M84 measured
signal-to-noise flat at ~1.97× its block-permutation ceiling from 5 to 60
minutes, collapsing to 1.05× at six hours. Extrapolating that, M92 expects the
ratio at h=144, 288 and 720 to sit **at or below 1.0** — i.e. the effect is
below its own noise floor at every new horizon. If instead the ratio rises above
~1.3 at any new horizon, that contradicts M84's finding and is the single most
important result in M92.

Both outcomes are publishable. The expectation is recorded so it cannot be
retrofitted.

## 5. Negative controls (Part 11), pre-specified

Every campaign in M92 runs all three where applicable:

| Control | Construction | Expected |
|---|---|---|
| Label shuffle | permute the outcome vector across states | statistic → 0 |
| Feature shuffle | permute the feature vector across states | statistic → 0 |
| Time permutation | block-permute in time, block = horizon | statistic → the block ceiling |

Any control reaching ≥50% of the real statistic invalidates that campaign
under KR-6.

## 6. What M92 will NOT do

- No strategy construction, no trading rules, no return or Sharpe projections
  for any *proposed* system. (Parts 10's expectancy and Sharpe shifts are
  re-statements of existing M76–M83 findings under corrected costs, not new
  projections.)
- No parameter search, no threshold tuning, no indicator invention.
- No new edge discovery. The brief forbids it until the survival question is
  answered.
- Recorders built in Parts 7–9 make **no predictive claims** and are not wired
  into any decision path.

## 7. Accumulation parts (7, 8, 9) are exempt from kill rules

Parts 7–9 build collectors for data that cannot be reconstructed later
(Coinbase trades, Coinbase L2 depth, options open interest). They produce no
findings and therefore have nothing to kill. Their acceptance test is that they
record correctly and fail loudly when venue semantics change — not that they
predict anything.
