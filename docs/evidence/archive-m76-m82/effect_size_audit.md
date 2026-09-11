# EDC-02 PHASE 7 — EFFECT SIZE AUDIT

(Produced late — see `governance_failure_report.md` violation 1.)

Friction from M77's disclosed cost model: spread 0.15 + 2 x slippage 0.05 =
**0.25 price units** round trip, plus the ~46% stop-overshoot rate M77 replicated
on two independent samples.

| horizon | IC | expected edge (decile, median ATR) | friction | friction/edge | verdict |
|---|---|---|---|---|---|
| 1 (5m) | 0.0318 | 0.0452 | 0.25 | **5.5x** | economically useless |
| 12 (60m) | 0.0182 | 0.0965 | 0.25 | **2.6x** | economically useless |
| 72 (360m) | 0.0102 | 0.1478 | 0.25 | **1.7x** | economically useless |

After Attack 3.1 removes the shared-price component, the h=1 edge falls from
0.0452 to ~0.0104 and friction/edge rises to **~24x**.

**Variance explained**: IC^2. At the best horizon that is 0.0318^2 = **0.10%**.
After the artifact correction, **0.005%**.

Every relationship is *statistically real and economically useless*. None is
economically uncertain. None is economically meaningful.
