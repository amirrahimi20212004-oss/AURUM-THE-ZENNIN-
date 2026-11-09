# F1/F2 Amendment 2 — causal executable trading evaluation (prospective, 2026-11-09)

**Status.** Prospective: written before any F1/F2 primary outcome or P&L has been computed, and with the primary
analysis locked.

**What is preserved.** These files are unchanged and byte-identical to the freeze:
* `F1F2_FROZEN_READY_SPEC.md`, `f1f2.py`, `f1f2_final.py`, `stage_a.py`, frozen at `74d4f35`;
* Amendment 1.

The predictive endpoints **F1-P, F2a, F2b-P** are untouched: their definitions, horizon, model, test, α and sample
manifest. This amendment changes **only the primary trading endpoints F1-E and F2-E**, at the owner's request.
The frozen cross-fitted F1-E/F2-E become *reported sensitivities*.

**Reason.** The Stage B audit found two departures from a causal, forward-looking trading test:
1. Cross-session cross-fitting lets coefficients come from later calendar sessions.
2. The frozen validity filter excludes decisions using **future** data availability.

The owner also asked for causal definitions of latency, order arrival, staleness and fills.

**Implementation.** `f1f2_amend2.py` is locked for market data like `f1f2_final.py`. It has 4 new synthetic tests;
the test suite totals 29 / 29.

| Element | Frozen (now a sensitivity) | **Amendment 2 primary F1-E / F2-E** |
|---|---|---|
| Model training | 5-fold cross-fitting across sessions | **Forward-only expanding window.** A session's forecast is fitted only on sessions with earlier calendar dates (≥ 16 training sessions; the first 16 sessions are not traded). Training rows need only outcomes already realised by then |
| Entry eligibility | Valid features **and** no gap/invalid book up to the exit time (future information) | **Causal only**, all of: valid book in the last state before t; that state no older than 5 s; no invalid interval overlapping [t − 300 s, t); t + 2L + h ≤ 15:59:00 |
| Order arrival and fill | Quote prevailing at t + L | Same: the live quote at arrival t + L (L = 0.25 s base, 1 s stress). **If the book is invalid at arrival, the order is not filled** |
| Exit | Quote prevailing at t + 2L + h (future gaps excluded upstream) | Exit order arrives at t + 2L + h. **If arrival falls inside a gap or invalid interval, it fills at the first valid quote after the interval.** A stale pre-gap quote is never used (a bug caught by the new test) |
| Costs, thresholds, E1–E4 | As frozen | Unchanged (fee $4.50; stress +1 tick per fill, $5.50, L = 1 s) |
| Sensitivities | — | The frozen cross-fitted F1-E/F2-E, plus Amendment 1 S-A1/S-A4, all reported only |

Tests:
* forward-only forecasts are unchanged when *later* sessions' outcomes change;
* eligibility is identical with or without a future gap, and the exit is delayed past the gap;
* no fill into a locked book at arrival;
* a stale (> 5 s) decision state is ineligible;
* the module refuses market data while locked.
