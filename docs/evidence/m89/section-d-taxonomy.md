# SECTION D — PARTICIPANT STATE TAXONOMY

Every state is a **threshold on a measured, trailing-normalised quantity**.
No definition is subjective, and every boundary is quoted with its realised
occupancy in the T1 corpus so nothing is defined into or out of existence.

## Design rule

Boundaries are set at **decile edges of the trailing-normalised feature**, not
at round numbers chosen for appearance. A trailing percentile is uniform by
construction *in a stationary series*, so decile edges give ~10% occupancy
where the feature behaves — and where they do not, the departure is itself
informative.

---

## Axis 1 — Positioning state (from `cot_index`)

| state | definition | realised occupancy |
|---|---|---|
| **Positioning Extreme Long** | `cot_index ≥ 0.90` | **2.89%** (7,043) |
| **Positioning Elevated** | `0.70 ≤ cot_index < 0.90` | ~9% |
| **Positioning Neutral** | `0.30 ≤ cot_index < 0.70` | ~48% |
| **Positioning Depressed** | `0.10 ≤ cot_index < 0.30` | ~20% |
| **Positioning Extreme Short** | `cot_index ≤ 0.10` | **19.68%** (47,958) |

**The asymmetry is real and must be carried into any study.** These are not
balanced classes: extreme-short outnumbers extreme-long **6.8 : 1** in this
window, because gold speculative positioning spent 2021–2024 in the lower half
of its 2015–2024 range. A study comparing the two tails compares 7,043 states
against 47,958, and the smaller class governs the power.

---

## Axis 2 — Activity state (from `tick_activity_pct`)

| state | definition | realised occupancy |
|---|---|---|
| **Activity Expansion** | `tick_activity_pct ≥ 0.90` | **10.53%** |
| **Activity Elevated** | `0.70 ≤ pct < 0.90` | ~20% |
| **Activity Normal** | `0.30 ≤ pct < 0.70` | ~40% |
| **Activity Subdued** | `0.10 ≤ pct < 0.30` | ~20% |
| **Activity Compression** | `pct ≤ 0.10` | **10.79%** |

Near-symmetric, as a trailing percentile on a well-behaved series should be.
This doubles as the standing check that N-TRAIL is working.

---

## Axis 3 — Dealer state (from spread; **T2 only, not in T1**)

Defined here for completeness and to fix the definitions before the data is
opened. **Not computable on the T1 corpus** — the spread history is disjoint.

| state | definition |
|---|---|
| **Dealer Stress** | `spread_pct ≥ 0.90` **and** `spread_tail_share ≥ 0.90` |
| **Dealer Widening** | `Δspread` z-score ≥ +1 over the prior k bars |
| **Dealer Neutral** | `0.30 ≤ spread_pct < 0.70` |
| **Dealer Expansion (liquidity abundant)** | `spread_pct ≤ 0.10` |

Measured reference from the 3.4-month XAU tick sample: median spread **0.6100**,
p05 0.4560, **p95 2.5500**. The p95 estimate moved from 0.69 on a 3-week sample
to 2.55 on 3.4 months, so any threshold on the tail needs a long window.

---

## Axis 4 — Cross-market state (from peer returns)

| state | definition | note |
|---|---|---|
| **Coupled** | \|trailing corr(gold, peer)\| ≥ 0.70 | requires overlapping session |
| **Decoupled** | \|trailing corr\| ≤ 0.30 | |
| **Divergent** | `\|z(r_gold − β·r_peer)\| ≥ 2` | β trailing, fixed window |

Computable only within the **27.98%** of states where the peer market is open.

---

## Composite states

Composites are the *point* of a participant corpus — the single-axis states are
mostly available already. Occupancy is reported because small cells are the
programme's recurring failure mode.

| composite | definition | realised occupancy |
|---|---|---|
| **Crowded Long × Activity Expansion** | Extreme Long ∧ Activity Expansion | **575 states (0.24%)** |
| **Crowded Short × Activity Expansion** | Extreme Short ∧ Activity Expansion | **4,306 states (1.77%)** |
| Crowded Long × Compression | Extreme Long ∧ Activity Compression | small |
| Dealer Stress × Crowded | *T2 only* | — |

**A warning the corpus itself supplies.** The most interesting composite —
crowded positioning meeting an activity surge — occupies **575 states, 0.24%**
of the corpus. At n=575 the size-matched permutation ceiling is ≈ 2.888/√575 ≈
**0.120**, roughly nine times the largest contamination-free effect this
programme has ever measured.

**So the headline composite state is, on this corpus, untestable.** Not
unpromising — untestable. Any study proposing it must either pool instruments,
extend history, or state plainly that it is underpowered before it runs. This is
the same trap that made M86's COT study a null-from-weakness, and the corpus now
makes it visible in advance rather than after.
