# EDC-01 PHASE 1 — Baseline (Null Model)

Corpus: XAU/USD 5m, certified LSE data, in-sample 2021-01-01 .. 2024-07-01.
Holdout (2024-07-01 onward) never read, including indirectly via forward labels.
Sampling is unconditional: every eligible candle is a state; no strategy, no
coordinator, no candidate generation. Outcome unit = forward_return / ATR at
the state (a volatility-normalised return, not a trade R-multiple).
Seed=79079. CI rule: analytic for n>=5000, else seeded bootstrap (2000 resamples).


This is the unconditional forward expectancy of simply being long the
instrument at a random eligible moment. Every edge claim anywhere in Aurum
is measured against this and not against zero.


| horizon (bars) | minutes | n | mean | median | sd | %positive | 95% CI of mean | method |
|---|---|---|---|---|---|---|---|---|
| 1 | 5 | 243,690 | +0.00269 | +0.00118 | 0.7627 | 50.01% | [-0.00034, +0.00572] | analytic |
| 3 | 15 | 243,690 | +0.00812 | +0.00724 | 1.3381 | 50.20% | [+0.00281, +0.01343] | analytic |
| 6 | 30 | 243,690 | +0.01625 | +0.00952 | 1.9412 | 50.22% | [+0.00854, +0.02396] | analytic |
| 12 | 60 | 243,690 | +0.03299 | +0.01902 | 2.8428 | 50.33% | [+0.02170, +0.04428] | analytic |
| 24 | 120 | 243,690 | +0.06919 | +0.03808 | 4.2437 | 50.50% | [+0.05234, +0.08604] | analytic |
| 72 | 360 | 243,690 | +0.17292 | +0.06681 | 7.7663 | 50.50% | [+0.14208, +0.20375] | analytic |

## Reading

- h=1 (5m): mean +0.00269 ATR, CI includes zero.
- h=3 (15m): mean +0.00812 ATR, CI excludes zero.
- h=6 (30m): mean +0.01625 ATR, CI excludes zero.
- h=12 (60m): mean +0.03299 ATR, CI excludes zero.
- h=24 (120m): mean +0.06919 ATR, CI excludes zero.
- h=72 (360m): mean +0.17292 ATR, CI excludes zero.

A positive baseline means passive long exposure had positive drift over this
period. Any strategy must beat this, not zero, before it has shown anything.
