# M92 — Invariance Audit, Participant Feature Expansion, Long-Horizon Discovery

**Objective:** determine which observations from M76–M91 remain true after every
known source of illusion has been removed. Not to find alpha.

**Answer: no tradeable edge survives. One cost result does.**

## Documents

| # | Document | Contents |
|---|---|---|
| 00 | `00-preregistration.md` | Kill rules KR-1…KR-7, the 8 invariance branches, the pre-registered expectation for Part 4 |
| 01 | `01-part4-horizon-expansion.md` | **Part 4** — the central question, answered |
| 02 | `02-part3-price-definition.md` | **Part 3** — bid/mid/ask on live-spread data |
| 03 | `03-part10-execution-reality.md` | **Part 10** — configured vs measured costs |
| 04 | `04-part1-finding-inventory.md` | **Part 1** — every finding M76–M91, classified |
| 05 | `05-part2-invariance-matrix.md` | **Part 2** — the 8-branch matrix |
| 06 | `06-part11-negative-controls.md` | **Part 11** — controls, including two that fired |
| 07 | `07-roadmap.md` | **Part 13** — the success condition and proposed M93 |

Data quality catalogue (**Part 5**): `data_quality/` at the repository root.

Code (**Parts 6–9**): `aurum_core.participants`, `aurum_core.orderflow`,
`aurum_core.options`.

## The four results worth knowing

**Part 4 — long horizons are not the escape route.** The required significance
ceiling does not decay faster than the effect. It does not decay at all: it
**rises** (exponent +0.18) while the effect falls (−0.23). The ratio crosses
below 1.0 between h=24 and h=72 and reads 0.247 at h=720. A structural finding
came with it — h ≥ 288 is unmeasurable on gap-free 5m windows, because 288 bars
is 24 hours and gold has a daily break.

**Part 10 — nothing is viable at measured cost.** Every finding is exactly 2.40×
worse. The most favourable figure the programme ever produced goes from 1.8× to
4.2× short. `session = new_york`, the only finding with no sign reversal
anywhere, dies here and only here.

**Part 3 — the effect passes, but M86's evidence for it did not.** M86 Phase 1's
bid/mid/ask test ran on a window that was ~84% hour-stamped, where a constant
spread makes mid−bid an exact affine shift and the feature identical by
construction — a test that could not fail. Redone on live data: 2–3%
attenuation, still far under the threshold. Conclusion stands, evidence replaced.

**Part 11 — two campaigns were invalidated by their own controls.** At h=12 the
block permutation reaches 166% of the real statistic; at h=720, 405%. Reported
as invalidated, not reinterpreted.

## What was built

| Part | Module | Tests |
|---|---|---|
| 6 | `aurum_core.participants` — COT on publication dates, tick activity, cross-market, leakage validator | 26 |
| 7 | `aurum_core.orderflow` — trades, signed volume, delta, CVD, maker-side guard | 11 |
| 8 | `aurum_core.orderflow.depth` — L2 snapshots, imbalance, slope, collapse | 12 |
| 9 | `aurum_core.options` — CBOE open interest, greeks, gamma exposure | 15 |

All ruff- and mypy-clean; 51 import contracts kept.

## Corrections this milestone makes

| Claim | Milestone | Status |
|---|---|---|
| 0.25 = "spread 0.15 + 2 × slippage 0.05, measured on gold fills" | M83 | **RETRACTED** — contradicts DOC-11 §5/AC-11-3; the whole 0.25 is configured |
| M86 Phase 1's 0.1–0.2% attenuation as evidence | M86-P1 | **SUPERSEDED** — mechanical on hour-stamped data |
| NAS100 encoding change date unknown (EC-002) | M91 | **RESOLVED** — same day as XAU, 2026-07-22, dataset-wide |
| Coinbase `side` semantics | M87 | **RE-VERIFIED** — the original was right; M92's first re-check was mis-specified |

## Standing constraints observed

No strategy construction, no trading rules, no return or Sharpe projections for
any proposed system, no parameter search, no threshold tuning, no indicator
invention. Recorders make no predictive claims and are not wired into any
decision path. Every kill rule was applied as written.
