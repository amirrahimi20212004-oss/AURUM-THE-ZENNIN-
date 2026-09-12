# M86 Phase 1 — Existing LSE Data Intelligence Layer

Research on data Aurum already has, before any institutional purchase. Two
studies completed, both pre-registered, both reported against their criteria
rather than around them.

## The headline: M83's mechanism is falsified

M80 recorded the question as *unanswerable without bid/ask*. The LSE audit found
bid and ask in the tick tape. The answer is now measured, and it overturns a
conclusion this programme held for two milestones.

11,959,456 XAU/USD ticks; three 1-minute series built from the **same ticks over
the same window**, differing only in price definition:

| series | h=3 IC | h=12 IC | ratio to own ceiling |
|---|---|---|---|
| BID — what Aurum's corpus is | −0.00884 | −0.01042 | 1.13 / 1.14 |
| MID — (bid+ask)/2 | −0.00882 | −0.01041 | 1.14 / 1.13 |
| ASK | −0.00882 | −0.01040 | 1.12 / 1.14 |

A spread-driven effect must attenuate when the spread is averaged out. This one
moves by **0.2%**. **M83's Roll bid-ask-bounce mechanism is falsified.** The
effect is a property of the price process, identical on every side of the quote.

M83's Grade F is unaffected — it rests on sign reversal and non-monotonicity,
not on the mechanism. But the effect moves from class **H (artifact)** back to
class **I (Unknown)**: Aurum no longer has an explanation for it.

See [`mechanism-falsified.md`](mechanism-falsified.md).

## COT positioning: Reject, and the reason matters

[`cot-prereg.md`](cot-prereg.md) → [`cot-findings.md`](cot-findings.md).

Six instruments × four horizons, discovery 2015–2019 / validation 2020–2023,
joined on the vendor's **`release_date`** so no observation is used before it
was public. Of 24 cells, 3 cleared their discovery ceiling; 2 of those reversed
sign in validation; the survivor retained **3%** of its magnitude. Cross-instrument
sign consistency was 3 of 6 against a threshold of 4.

**Promotion: REJECT. The holdout was never opened.**

But the study could not have succeeded: the 156-week trailing window consumes
the first three years of a history that only starts in 2015, leaving **104
usable discovery observations** and a permutation ceiling of 0.15–0.58. An
IC of −0.69 was observed and still failed to replicate.

**This is a power failure, not a finding about COT.** The CFTC publishes COT
free back to **1986**; the vendor carries 2015+. A backfill would add ~1,500
observations per instrument and roughly halve the ceiling. Until then, no COT
result from this window carries weight in either direction — and this report
must not be cited as evidence that positioning lacks predictive content.

## Friction, measured rather than configured

From the same tick tape, XAU/USD spread over 3.4 months: median **0.6100**,
p05 0.4560, **p95 2.5500**. Aurum's `CostModel` is configured at 0.15.

The fat tail is new information: a 3-week sample put p95 at 0.69, and 3.4 months
puts it at **2.55**. Friction is not just larger than assumed, it is far more
variable than assumed.

## Reproducing

```
export AURUM_M86P1_KEY=<LSE key>   # never committed
python apps/core/scripts/research/m86-phase1/fetch_cot.py
python apps/core/scripts/research/m86-phase1/cot_study.py
python apps/core/scripts/research/m86-phase1/mid_vs_bid.py
```

Two integration notes worth keeping: Cloudflare rejects the default Python
`urllib` User-Agent with **error 1010** (the repo's own `_lse_http` client
already sets one), and a tight request loop earns a 403 — the fetch script
paces at ~1 req/s against a 200/min budget.

## Scope limits

- The mechanism test covers **2026-04-27 → 2026-08-07**, a different period and
  timeframe from M83 (2021–24, 5m). It tests the *mechanism*, and is not a
  re-run of M83.
- Spot-gold tick history is only ~4.5 months. Longer microstructure windows
  require `GC.F` (10.4 years).
- COT holdout (2024-01-01 →) remains unopened.
