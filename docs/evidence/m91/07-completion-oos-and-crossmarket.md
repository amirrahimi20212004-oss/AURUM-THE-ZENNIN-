# M91 Completion — Out-of-Sample Confirmation and Cross-Market Propagation

Written after the post-encoding-change sample grew from 16 days to ~52, which
made both of M91's open items answerable.

Reproduce: `apps/core/scripts/research/m91/oos_and_crossmarket.py`.

---

## 1. Sample

M91's original result rested on 2026-07-22 → 2026-08-07. The extension
(2026-08-07 → 2026-09-12) was pulled afterwards and **had never been looked at**
when the result was established.

| Window | Varying ticks | Pinned |
|---|---|---|
| In-sample 2026-07-22 → 08-07 | 2,499,997 | ~0% |
| **Out-of-sample 2026-08-07 → 09-12** | **5,489,326** | 0.00–0.06% |

The out-of-sample window is **2.2× larger than the window the finding came
from**. Thresholds (p75 = 0.6270, p90 = 0.7030) are taken from the in-sample
window and applied **unchanged**, so nothing is fitted on the data it is scored
against.

## 2. Out-of-sample result — H1/H2/H3 confirmed

Excess of empirical k-step persistence over the first-order Markov prediction:

| k | state | in-sample | **out-of-sample** | sign |
|---|---|---|---|---|
| 1 | all three | +0.0000 | +0.0000 | identity, by construction |
| 5 | NORMAL | +0.0934 | **+0.0883** | ok |
| 5 | ELEVATED | +0.2405 | **+0.2243** | ok |
| 5 | STRESSED | +0.3394 | **+0.3399** | ok |
| 30 | NORMAL | +0.1170 | **+0.1099** | ok |
| 30 | ELEVATED | +0.1998 | **+0.1886** | ok |
| 30 | STRESSED | **+0.4169** | **+0.4127** | ok |
| 60 | NORMAL | +0.1023 | **+0.0975** | ok |
| 60 | ELEVATED | +0.1633 | **+0.1581** | ok |
| 60 | STRESSED | +0.3691 | **+0.3646** | ok |

**Zero sign reversals in 9 of 9 comparable cells.** Magnitudes agree within
about 5%, and the largest single effect — STRESSED at k=30 — reproduces to
within 1% (+0.4169 → +0.4127).

This is the strongest validation M91 has. The earlier walk-forward folds all sat
inside one 16-day window and could only show the result was not an artifact of
where the thresholds were estimated. This is a separate month, more data than
the original, scored with frozen thresholds.

**H4 (stability) is upgraded** from "confirmed within a 16-day scope" to
confirmed across two non-overlapping periods spanning 52 days.

## 3. Section 4b — cross-market propagation: H5 FAILS

Both peers carry a live spread field from 2026-07-22 (§4 below). States are
aligned on a shared one-minute grid — the state of the last tick in each minute,
never filled forward — and only minutes present in both instruments are compared.

| | EUR/USD | NAS100/USD |
|---|---|---|
| Shared minutes | 16,489 | 12,409 |
| XAU marginals (N/E/S) | 0.730 / 0.171 / 0.099 | 0.717 / 0.182 / 0.101 |
| Peer marginals (N/E/S) | 0.829 / 0.107 / 0.064 | 0.810 / 0.112 / 0.078 |
| Agreement observed | 0.6466 | 0.6536 |
| Agreement under independence | 0.6294 | 0.6089 |
| **Excess over chance** | **+0.0172** | **+0.0446** |
| **Cramér's V** | **0.0633** | **0.1413** |

Agreement by lag (XAU at minute *m* against the peer at *m + lag*):

| lag (min) | −30 | −10 | −5 | −1 | **0** | +1 | +5 | +10 | +30 |
|---|---|---|---|---|---|---|---|---|---|
| EUR/USD | 0.6477 | 0.6497 | 0.6476 | 0.6483 | **0.6466** | 0.6470 | 0.6514 | **0.6527** | 0.6506 |
| NAS100 | **0.6557** | 0.6490 | 0.6513 | 0.6528 | **0.6536** | 0.6544 | 0.6538 | 0.6481 | 0.6507 |

**The verdict is FAIL, and the lag curve is why.** Genuine propagation would put
a peak at or near lag 0 and fall away on both sides. Instead the curve is flat —
a total range of 0.006 for EUR and 0.008 for NAS across a ±30-minute window —
and its maximum sits at lag +10 for EUR and lag −30 for NAS. Those maxima are
noise, not transmission; they point in opposite directions.

What remains is a small contemporaneous co-movement (+0.017 and +0.045 over
chance, Cramér's V 0.06 and 0.14, both weak). Its flatness across lags is the
signature of a **shared clock**, not a shared shock: all three instruments
widen around session boundaries and tighten through London/New York, and that
pattern varies over hours, so shifting by ±30 minutes barely changes the
agreement.

**Execution state does not propagate between instruments in any usable sense.**
It is an instrument-local property with a weak common-session component.

## 4. NAS100 switched on the same day as XAU/USD — EC-002 resolved

`data_quality/encoding_changes.yaml` recorded EC-002 as UNKNOWN: whether
NAS100/USD left the hour-stamped encoding when XAU/USD did. Measured:

| Day | XAU/USD pinned | NAS100/USD pinned |
|---|---|---|
| … through 2026-07-17 | 100.00% | 100.00% |
| **2026-07-22** | **20.55%** | **19.36%** |
| 2026-07-23 onward | 0.00% | 0.00% |

Both instruments switch on **the same date, with a near-identical mixed day**.
The change is dataset-wide rather than instrument-specific. EUR/USD (`fx`) was
never stamped and is unaffected.

## 5. Final hypothesis status

| # | Hypothesis | Status |
|---|---|---|
| H1 | Execution state is persistent | **CONFIRMED**, in and out of sample |
| H2 | Persistence decays monotonically | **CONFIRMED** |
| H3 | Persistence exceeds a null | **CONFIRMED** — ~5× the first-order Markov prediction at k=30, reproduced out of sample |
| H4 | Transition matrix stable | **CONFIRMED** across two non-overlapping periods, 52 days |
| H5 | State propagates across instruments | **FAILED** — weak contemporaneous association, no lead/lag structure |
| H6 | Not an artifact of one episode | **CONFIRMED BY CONSTRUCTION** |

One hypothesis killed, five confirmed. The killed one is reported as killed.

## 6. What is still not claimed

The economic size is unchanged by any of this: expected quoted spread ten
minutes ahead still differs by only ~0.074 units between starting in NORMAL and
starting in STRESSED (`03-section5-predictability.md`). More data made the
result more certain, not larger.
