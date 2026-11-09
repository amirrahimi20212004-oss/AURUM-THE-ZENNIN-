# E-ECON-0 Results — exploratory economic-necessity screen (2026-11-09)

Run once, exactly as frozen in `E_ECON_0_PREREG.md` / `econ0.py` (commit `2b1f1ce`, pushed before the run).
Raw output is in `econ0_results.json`, `econ0_log.txt` and `econ0_trades_*.csv`.

* $0, no download, 20 Stage A sessions only (DEV 2017–2021).
* No 2022–2026 data.
* Nothing changed after results.
* The scoped unlock was retired afterwards (`ECON0_UNLOCK_USED.json`), so the lock is re-engaged.
* **The 20 sessions are now EXPLORATORY** (un-blinded).

## Decision: **STOP**

The aggressive 60-second top-of-book OFI line is closed as economically non-viable.

## Predictive strength (frozen OFĨ₆₀ beyond baseline B1, 42,782 decision points, G = 20)

| | Estimate | One-sided 95% interval |
|---|---|---|
| **Partial ρ** | **−0.0082** | CR1: [−0.023, **+0.0067**]; bootstrap: [−0.023, +0.0052] |
| Clustered slope t (one-sided H₁: β > 0) | −0.95 (p = 0.82) | — |
| Bootstrap 95% two-sided | — | [−0.026, +0.008] |

The upper bound (+0.0067) is far below:
* the stress break-even, 0.104;
* the base break-even, 0.057;
* F1's scientific detection target, 0.03.

The point estimate has the "wrong" sign: no continuation.

**By year** (4 sessions each; descriptive):

| | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| Partial ρ | +0.021 | −0.044 | −0.022 | −0.034 | +0.007 |

No year comes close to break-even.

## Realistic net trading (Amendment 2: forward-only, causal eligibility and gap handling)

Forward-only training uses ≥ 16 earlier sessions, so only the 4 latest (2021) sessions trade.

| Variant | Trades | Trades/session | Net pts/trade [95% CI] | Net pts/session | Hit rate |
|---|---|---|---|---|---|
| Base, κ = 0 (frozen rule) | 155 | 38.8 | **−0.28** [−1.14, +0.33] | −11.0 | 47.7% |
| Base, κ = 2 abstention | 176 | 44.0 | −0.47 [−0.99, −0.25] | −20.5 | 43.2% |
| **Stress**, κ = 0 | 155 | 38.8 | **−0.73** [−1.40, −0.13] | −28.3 | 42.6% |
| Stress, κ = 2 | 176 | 44.0 | −1.00 [−1.49, −0.87] | −44.0 | 38.6% |
| Sensitivity: frozen cross-fitted, base | 518 | 25.9 (20 sessions) | −0.82 [−1.14, −0.51] | −21.3 | 43.4% |

Cross-fitted by year: 2018 +4.9 (5 trades); 2019 −0.94; 2020 −1.09; 2021 −0.70.

No exits were delayed by gaps.

The κ = 2 rule traded *more*, because the estimated coefficient was negative: shrinking it toward 0 moved forecasts
across the cost threshold. That is inherent to the preregistered rule, not a change.

## Decision criteria (frozen)

| Criterion | Value | Met? |
|---|---|---|
| STOP: upper bound < 0.104 | 0.0067 (the more conservative bound) | **Yes → STOP** |
| CONTINUE: ρ̂ ≥ 0.104 & lower bound ≥ 0.057 & forward base net > 0 | −0.008; −0.023; −0.28 | No |

## Consequences

* **F1/F2 is closed.** Purchasing the remaining 60 sessions is no longer justified, because the economically
  relevant region is decisively excluded.
* The frozen F1/F2 documents, the manifest and the lock are preserved for the audit trail.
* F2 (sweeps) was not analysed. It remains untested and is not pursued, since it shares the same cost and latency
  hurdle and was under-powered.
* The research ledger gains E-ECON-0 (exploratory). Microstructure spend totals $5.90 (Stage A), with Aurum's
  cumulative worst case at about $25.00.
* **Scope of the closure:** linear top-of-book OFI, 60-s horizon, 1-lot aggressive execution at ≥ 250 ms latency on
  CME NQ 2017–2021. It does not test passive or colocated execution, multi-level depth, cross-asset OFI or non-linear
  models.
