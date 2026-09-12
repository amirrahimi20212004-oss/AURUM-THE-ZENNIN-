# SECTION C — FEATURE PRIORITISATION MATRIX

Four axes, each 1–5.

- **EIG — Expected Information Gain.** How much Aurum learns from running it,
  *including from a null*. A test that cannot produce an informative null scores low.
- **Cost — Implementation Cost** (1 = cheapest). Includes **calendar latency**,
  not just engineering: a feature needing six months of recording is expensive
  however simple its code.
- **Rep — Replication Probability.** Prior odds of surviving cross-year and
  cross-instrument replication, given this programme's own base rate:
  **0 of ~1,280 conditions tested has ever beaten its pre-registered bar.**
- **DQ — Data Quality.** Verified-and-clean scores high; semantically
  ambiguous or snapshot-only scores low.

| ID | Feature | EIG | Cost | Rep | DQ | Score* | Verdict |
|---|---|---|---|---|---|---|---|
| **PF-05** | **Effective-cost state** | **5** | **1** | **5** | **5** | **25.0** | **Build first** |
| **PF-01** | **Quoted spread** | **4** | **1** | **5** | **5** | **20.0** | **Build first** |
| **PF-20** | Lead-lag coefficient | 5 | 2 | 3 | 4 | 10.0 | Build now |
| **PF-03** | Spread tail frequency | 4 | 1 | 3 | 4 | 12.0 | Build now |
| **PF-02** | Spread expansion rate | 4 | 1 | 3 | 4 | 12.0 | Build now |
| **PF-42** | Strike concentration | 4 | 3 | 3 | 4 | 5.3 | Record now, test later |
| **PF-04** | Tick arrival intensity | 3 | 1 | 2 | 2 | 6.0 | Build now, low expectation |
| **PF-21** | Cross-market divergence | 3 | 2 | 2 | 4 | 4.0 | Build after PF-20 |
| **PF-30** | Trade-signed delta | 5 | 4 | 3 | 4 | 3.8 | Record now, test in ~6 months |
| **PF-31** | CVD | 4 | 4 | 2 | 4 | 2.0 | Record now |
| **PF-40** | Net dealer GEX | 5 | 4 | 2 | 3 | 1.9 | Record now, test later |
| **PF-33** | Order-book imbalance | 4 | 5 | 2 | 3 | 1.0 | Defer |
| **PF-10** | COT crowding index | 3 | 2 | 2 | 4 | 4.0 | **Blocked on backfill** |
| **PF-43** | Vol term structure | 3 | 3 | 2 | 3 | 1.5 | Record now |
| **PF-32** | Absorption | 3 | 5 | 2 | 3 | 0.7 | Defer |
| **PF-34** | Depth collapse | 3 | 5 | 2 | 2 | 0.5 | Defer |
| **PF-41** | Gamma flip level | 3 | 4 | 1 | 3 | 0.6 | Defer |
| **PF-11** | COT acceleration | 2 | 2 | 1 | 4 | 1.3 | Defer |
| **PF-12** | Comm–spec divergence | 2 | 2 | 1 | 3 | 1.0 | Defer |

\* Score = EIG × Rep × DQ / (Cost × 5), a convenience ordering — the reasoning
below governs, not the arithmetic.

## Why the top of the table is not a prediction feature

**PF-05 outranks everything, and it is not a signal at all.** It is a
*measurement* that replaces a configured constant.

Every economic verdict from M82 through M86 rests on a round-trip friction of
0.25 price units that **nobody ever measured** — DOC-11 §5/§11 defers both
spread and slippage to B-03, and the `CostModel` has no defaults. The measured
median is **0.61**, with p95 at **2.55**.

Its EIG is maximal because it changes the answer to every economic question the
programme has already asked; its cost is minimal because the data is downloaded;
its replication probability is 5 because it is an observation, not a
correlation. **No candidate signal in this catalogue can be evaluated correctly
until PF-05 exists.**

## Why order flow ranks lower than its mechanism deserves

PF-30/31 have the best *mechanism* in the catalogue — aggressive volume is the
literal footprint of participants demanding immediacy — and PF-30 scores EIG 5.
It ranks low only on **cost**, and that cost is calendar, not code: there is no
free historical L2 or trade archive, so the sample accrues at one day per day.

This is why "record now, test later" appears so often. **Recording is cheap;
waiting is the expense**, and waiting starts only once the recorder does.

## Why COT is blocked rather than rejected

PF-10 is marked blocked, not dead. Phase 1 rejected it, but the rejection was a
**power failure**: 104 usable discovery observations against a permutation
ceiling of 0.15–0.58. An IC of −0.69 was observed and still failed to replicate.

The CFTC publishes COT free back to **1986**; the vendor carries 2015+. A
backfill quadruples the sample and roughly halves the ceiling. **PF-10 should
not be re-tested until that backfill exists** — re-running it on the same 609
points would be re-rolling a die and reporting the second throw.
