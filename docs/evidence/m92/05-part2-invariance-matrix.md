# M92 Part 2 — Invariance Matrix

Every Class A finding tested on all eight branches independently. **One FAIL
archives it.** Findings are not reinterpreted, rescued, or re-thresholded.

`UNKNOWN` does not archive, but it bars a finding from being called surviving —
it is held as UNRESOLVED with the missing test named.

---

## F-01 · `distance_from_prev_low` → negative forward return

```
F-01
├─ Bid                     PASS
├─ Mid                     PASS
├─ Ask                     PASS
├─ Validation Window       FAIL
├─ Cross Instrument        FAIL
├─ Cross Regime            PASS
├─ Measured Cost           FAIL
└─ Data Quality            PASS
```

| Branch | Verdict | Evidence |
|---|---|---|
| **Bid** | **PASS** | IC −0.01006 (h=3), −0.00751 (h=12) on live-spread 1m bars, M92 Part 3 |
| **Mid** | **PASS** | −0.01024 / −0.00754 — 1.8% and 0.4% from bid |
| **Ask** | **PASS** | −0.01037 / −0.00765 — 3.1% and 1.9% from bid. Max attenuation 3.07% against a 20% threshold; no sign change |
| **Validation Window** | **FAIL** | h=12 fails out-of-time in 2022 (37.7% retention, M83 Phase 6). Ratio to permutation ceiling falls below 1.0 from h=72 and reads 0.247 at h=720 (M92 Part 4) — the effect sits beneath its own noise floor |
| **Cross Instrument** | **FAIL** | EUR/USD reproduces (−0.01365 h=3) but **NAS100 reverses** in its only non-NY partition (n=20,226), and reverses again under ATR normalisation on identical rows (−0.00349 → +0.00621) |
| **Cross Regime** | **PASS** | Holds in every regime partition of n ≥ 5,000 (M83 Phase 5). The one dependency it does not have |
| **Measured Cost** | **FAIL** | 17.1× short at h=12, 35.0× at new_york h=3, best case 4.2× (M92 Part 10). At h=3 full corpus the edge is **negative before friction** |
| **Data Quality** | **PASS** | Established on 2021–2024 candles, which predate every catalogued 2026 tick artifact. Part 3 re-verified it on artifact-free live-spread data |

**Verdict: ARCHIVED.** KR-1 (sign reversal, three partitions), KR-2 (validation),
KR-5 (measured cost). Passing five branches does not rescue it; the rule is one
FAIL.

---

## F-02 · `distance_from_prev_high` / `candle_return`

**Verdict: ARCHIVED — not a distinct finding.** M83 Phase 4 shows all three are
indistinguishable on both OTC instruments at both horizons. Every branch
inherits F-01's verdict. Testing them separately would be counting one
relationship three times.

---

## F-03 · `session = new_york` excess drift

```
F-03
├─ Bid                     UNKNOWN
├─ Mid                     UNKNOWN
├─ Ask                     UNKNOWN
├─ Validation Window       PASS
├─ Cross Instrument        PASS
├─ Cross Regime            PASS
├─ Measured Cost           FAIL
└─ Data Quality            UNKNOWN
```

| Branch | Verdict | Evidence |
|---|---|---|
| **Bid / Mid / Ask** | **UNKNOWN** | Never tested. `session_id` touches no price, so a price-definition test is not obviously meaningful — but the *drift it measures* is a price quantity, and that was never re-measured on mid or ask |
| **Validation Window** | **PASS** | Holds in all four years |
| **Cross Instrument** | **PASS** | Positive on all three: XAU +0.0809, EUR +0.0279, NAS +0.0291 ATR. **No sign reversal anywhere** — the only Class A finding that can say this |
| **Cross Regime** | **PASS** | No reported reversal |
| **Measured Cost** | **FAIL** | 2.1× → **4.9×** short on absolute drift; 2.9× → 7.0× on excess (M92 Part 10) |
| **Data Quality** | **UNKNOWN** | **The open question M83 flagged and nobody answered: is this a clock property or vendor quote-density?** Never tested |

**Verdict: ARCHIVED** under KR-5.

This is the one that deserves a note. F-03 has the cleanest replication record
in the programme — three instruments, four years, no sign reversal — and it dies
on cost alone, at 4.9× short. Had friction been the configured 0.25 it would
have sat at 2.1× and stayed arguable. **The measurement is what closed it.**

Its data-quality branch is still UNKNOWN, and that is worth recording:
if the New York drift is partly vendor quote-density rather than market
behaviour, the finding was never real to begin with. Nobody knows. It is
archived on cost, not on that.

---

## F-10 · Execution state has long memory

**Not a Class A edge.** F-10 makes no directional claim, so the edge kill rules
do not apply. It is tested on the branches that are meaningful for it:

| Branch | Verdict | Evidence |
|---|---|---|
| **Bid / Mid / Ask** | **N/A** | The subject *is* the bid-ask spread; there is no alternative price definition of it |
| **Validation Window** | **PASS** | Out-of-sample on 5,489,326 ticks never previously examined, thresholds frozen: 9/9 cells same sign, magnitudes within 5%, largest effect within 1% |
| **Cross Instrument** | **FAIL** | Cramér's V 0.06 (EUR) and 0.14 (NAS100); lag curve flat across ±30 min with maxima at +10 and −30, pointing opposite ways |
| **Cross Regime** | **PASS** | Both available months agree; 36/36 walk-forward cells positive |
| **Measured Cost** | **N/A** | F-10 *is* a cost measurement |
| **Data Quality** | **PASS** | Measured only on live-spread data with Artifact A and all 531 pinned stretches excluded — 25.7% of the raw sample survives both filters |

**Verdict: SURVIVES as an instrument-local cost result.** Its cross-instrument
claim (H5) is dead and reported as dead. Its economic size is small: 0.074 px of
expected spread difference at a 10-minute horizon.

---

## Summary

| Finding | Bid | Mid | Ask | Validation | Cross-Inst | Cross-Regime | Measured Cost | Data Quality | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| **F-01** | PASS | PASS | PASS | **FAIL** | **FAIL** | PASS | **FAIL** | PASS | **ARCHIVED** |
| **F-02** | — | — | — | — | — | — | — | — | **ARCHIVED** (= F-01) |
| **F-03** | UNK | UNK | UNK | PASS | PASS | PASS | **FAIL** | UNK | **ARCHIVED** |
| **F-10** | N/A | N/A | N/A | PASS | **FAIL** | PASS | N/A | PASS | **SURVIVES** (cost result) |

**No candidate edge passes all eight branches. None passes even seven.**

### The pattern worth noticing

The three archived findings fail on **different** branches. F-01 fails
validation, cross-instrument and cost. F-03 passes every replication branch
there is and fails on cost alone. F-02 is not independent.

That matters because it rules out a single common cause. If everything had died
on cost, the reading would be "the effects are real but friction is too high" —
an argument for execution research. If everything had died on cross-instrument,
the reading would be "gold-specific structure". Instead the failures are
scattered, which is what a set of findings with no underlying edge looks like.

**M84 chose E — stop market-edge discovery — on assumed friction. M92 re-tested
its inputs on measured friction, on live-spread data, at horizons out to 60
hours, and across three instruments. The decision holds on every one of them.**
