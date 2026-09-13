# M92 Part 3 — Price-Definition Robustness

**Result: the effect PASSES. It is not price-definition dependent.**

But M86 Phase 1's *evidence* for the same conclusion was largely mechanical, and
that needed correcting before the conclusion could be relied on.

Reproduce: `apps/core/scripts/research/m92/price_definition.py`.

---

## 1. Why M86 Phase 1 had to be redone

M86 Phase 1 built BID, MID and ASK series from the same ticks, measured a
0.1–0.2% change in IC, and concluded the effect belongs to the price process
rather than the quote side — falsifying M83's Roll bid-ask-bounce mechanism.

That test ran on **2026-04-27 → 2026-08-07**. M91 subsequently established that
the LSE spread field was **hour-stamped on every day through 2026-07-17**
(`data_quality/encoding_changes.yaml` EC-001). Where the spread is constant
across an hour:

```
mid_t − mid_{t−1}  ==  bid_t − bid_{t−1}     exactly
```

so `distance_from_prev_low = C_t − L_{t−1}` is **identical between the bid and
mid series by construction**. About 84% of M86 Phase 1's window was
hour-stamped. Its near-zero attenuation was therefore mostly arithmetic, not
evidence. (Its sample also spanned Artifact A — its reported p95 of 2.55 is that
window.)

This is exactly the failure mode Part 3 exists to catch: a test that cannot fail.

## 2. The redone test

Live-spread era only, **2026-07-23 → 2026-09-12**, where the spread changes on
~91% of ticks and the three series genuinely differ. 1-minute OHLC bars built
from the same ticks under three price definitions; M81 label convention (anchor
`C_{t+1}`); block permutation with block = h, 400 draws.

| | value |
|---|---|
| Bars (identical across all three series) | 50,646 |
| Horizons | h = 3, h = 12 |
| KR-3 threshold, pre-registered | >20% change in \|IC\|, or any sign change |

## 3. Result

| h | BID | MID | ASK | max \|Δ%\| vs BID | KR-3 |
|---|---|---|---|---|---|
| 3 | −0.01006 | −0.01024 | −0.01037 | **3.07%** | **pass** |
| 12 | −0.00751 | −0.00754 | −0.00765 | **1.98%** | **pass** |

Sign is identical in all six cells. The largest attenuation is 3.07%, about
one-sixth of the pre-registered threshold.

**M86 Phase 1's conclusion survives on data that could have refuted it.** The
attenuation rose from 0.1–0.2% (mechanical) to 2–3% (genuine), which is what a
real price-process effect should look like: small but non-zero, since the three
series are no longer affine shifts of one another. The Roll bid-ask-bounce
mechanism remains **falsified**, now on evidence that could have shown otherwise.

## 4. The other half of the table — and it is not good news

| h | series | ratio to ceiling | permutation p |
|---|---|---|---|
| 3 | BID | **1.075** | **0.0399** |
| 3 | MID | 1.025 | 0.0449 |
| 3 | ASK | 1.048 | 0.0424 |
| 12 | BID | **0.601** | **0.2219** |
| 12 | MID | 0.619 | 0.1995 |
| 12 | ASK | 0.628 | 0.1845 |

M86 Phase 1 reported 1.12–1.14 across all six cells. On live-spread data the
h=3 ratio falls to 1.03–1.08 and **h=12 falls to 0.60–0.63 — below the
permutation ceiling**.

The permutation p-values say the same thing more directly. At h=3 the effect is
**marginally** distinguishable from block-permuted noise (p ≈ 0.04, against 400
draws). At h=12 it is **not distinguishable at all** (p ≈ 0.18–0.22): roughly one
block permutation in five produces a correlation this large with the
relationship destroyed.

So the effect passes the price-definition branch while sitting at or beneath its
own noise floor in this sample. Passing an invariance test is not the same as
being measurable: Part 3 says the effect is not an artifact of which side of the
quote you build from, and says nothing about whether it is large enough to
matter. Part 4 answers that, and the answer is no.

## 5. Verdict for the invariance matrix

| Branch | Verdict | Evidence |
|---|---|---|
| Bid | **PASS** | −0.01006 (h=3), −0.00751 (h=12) |
| Mid | **PASS** | −0.01024 / −0.00754, 1.8% and 0.4% from bid |
| Ask | **PASS** | −0.01037 / −0.00765, 3.1% and 1.9% from bid |

`distance_from_prev_low` is **not** PRICE-DEFINITION DEPENDENT and is not
archived under KR-3.

It is archived under KR-2 for the horizon branch (Part 4) and under KR-1 for
sign reversal across market type (M83). Surviving one branch does not rescue it.
