# M86 Tier 0 — VOLUME PARTICIPANT STUDIES (V-1, V-2, V-3)

Pre-registered in `docs/evidence/m85-reset/03-first-measurements.md`, commit
`b393fcf`, before any volume result existed.

All partitions use a **trailing 20-session volume percentile** (no look-ahead)
rather than a global rank, because the semantics probe found the raw series
non-stationary by a factor of 14 across adjacent quarters. An **ATR percentile
control**, constructed identically, is carried throughout because volume
correlates +0.684 with realised range.

XAU/USD only: NAS100 volume is zero for 2023–2024, EUR/USD has none.
243,676 of 243,676 states matched on `close_time` (100%).

---

## V-1 — Does the M83 effect weaken with participation?

**Pre-registered prediction:** *"if the effect is microstructural, |IC| falls
monotonically with volume. If it is a market property, |IC| is flat."*

IC of `distance_from_prev_low`, by trailing volume quintile:

| quintile | n | IC (h=3) | IC (h=12) |
|---|---|---|---|
| Q1 (thinnest) | 51,034 | −0.01727 | **−0.02158** |
| Q2 | 48,334 | −0.02253 | −0.01315 |
| Q3 | 46,760 | −0.01402 | −0.01186 |
| Q4 | 47,276 | −0.01767 | −0.01486 |
| Q5 (thickest) | 50,016 | **−0.00817** | **−0.00239** |
| | | Q5/Q1 = **0.47×** | Q5/Q1 = **0.11×** |
| | | 2 of 4 steps fall | 3 of 4 steps fall |

**The ATR control reproduces it:**

| quintile | IC (h=3) | IC (h=12) |
|---|---|---|
| Q1 (calmest) | −0.01606 | −0.01317 |
| Q5 (most volatile) | **−0.00614** | **+0.00279** |
| | Q5/Q1 = **0.38×** | Q5/Q1 = **0.21×** |
| | 2 of 4 steps fall | 2 of 4 steps fall |

### Verdict: neither branch of the prediction is satisfied

The effect is **not flat** — it falls by 53% (h=3) and 89% (h=12) from thinnest
to thickest participation, which is directionally what the microstructure
reading predicts.

But it is **not monotone** either (2 of 4 and 3 of 4 steps, where 4 of 4 was the
pre-registered form), and decisively: **the volatility control produces the same
decline, of the same magnitude, at both horizons.** Partitioning on volume is
largely partitioning on volatility.

**V-1 therefore does not deliver the clean confirmation it was designed for.**
The result is consistent with M83's quote-process interpretation and cannot
separate it from a volatility explanation. This is the H-M76-1 pattern — an
apparent structural gradient that dissolves into a volatility gradient when the
control is run — and it is reported as a failed discrimination, not as support.

---

## V-2 — Does the non-monotone hump decompose by participation?

**Pre-registered prediction:** *"if the hump is two populations, one partition
is monotone."*

Decile profiles of mean forward return (ATR units), feature ascending:

| partition | h | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 | descending |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| low volume | 3 | +0.0106 | +0.0531 | +0.0369 | +0.0168 | +0.0043 | +0.0174 | −0.0024 | +0.0065 | −0.0248 | +0.0063 | 5/9 |
| **low volume** | **12** | +0.0586 | +0.1395 | +0.0986 | +0.0577 | +0.0466 | +0.0635 | +0.0419 | +0.0418 | +0.0126 | +0.0059 | **7/9** |
| high volume | 3 | −0.0069 | −0.0060 | +0.0171 | +0.0137 | +0.0273 | +0.0001 | +0.0067 | +0.0264 | +0.0046 | +0.0224 | 3/9 |
| high volume | 12 | −0.0099 | −0.0346 | +0.0401 | +0.0079 | +0.0167 | +0.0198 | +0.0383 | +0.0592 | −0.0158 | +0.0341 | 3/9 |

### Verdict: partially confirmed, and this is the best profile the programme has produced

**Low volume at h=12 reaches 7 of 9 descending steps** against 4.5 by chance —
and it is the first time any partition in nine milestones has met M85's
pre-registered S-2 criterion (≥ 7 of 9). The high-volume partition is 3 of 9,
worse than chance. The hump does separate.

Three qualifications keep this from being a finding:

1. **It still peaks at decile 2, not decile 1.** The extreme decile
   (+0.0586) is below its neighbour (+0.1395), so a position taken at the
   extreme is still mis-specified.
2. **The economics do not change.** Bottom-to-top decile spread is +0.0527 ATR
   = 0.056 price units against 0.25 of configured friction — **4.5× short**,
   essentially where M83 left it.
3. **V-1 showed the volume partition is largely a volatility partition**, so the
   same separation may be obtainable from ATR without invoking participation.
   That test was not pre-registered and has not been run.

---

## V-3 — Volume as an observable in its own right

| feature | h | n | IC vs forward return | MI (bits) |
|---|---|---|---|---|
| volume percentile | 3 | 243,476 | **+0.00408** | 0.000417 |
| volume percentile | 12 | 243,476 | **−0.00022** | 0.002175 |
| ATR percentile | 3 | 243,476 | +0.00125 | 0.007561 |
| ATR percentile | 12 | 243,476 | −0.00185 | 0.015532 |

**Volume does not predict direction.** An IC of −0.0002 at h=12 is not a small
effect; it is the absence of one. Against a required IC of 0.047 at that
horizon, volume contributes nothing directional whatsoever.

The mutual-information figures are non-zero, which prompted the measurement
audit below.

---

## Governance outcome

| audit | V-1 | V-2 | V-3 |
|---|---|---|---|
| Formula | PASS | PASS | PASS |
| Dependency | **FAIL — control reproduces the effect** | not separated | PASS |
| Measurement | PASS | PASS | **FAIL — see artifact report** |
| Economic viability | n/a (explanatory) | **FAIL — 4.5× short** | **FAIL — no directional effect** |

**Edge-source classification (Pillar 7):** V-1 and V-2 are **class I (Unknown)**
pending a test that separates participation from volatility. Under M85's own
rule, class I expires after one milestone.
