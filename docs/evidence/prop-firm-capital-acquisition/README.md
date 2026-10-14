> **AUDIT 2026-10-14:** this document is superseded in part by `audit/AUDIT_REPORT.md` (adversarial audit). Several figures here are overstated or misreported; see the audit's errata table. The text below is the original, unedited.

# Prop-firm capital acquisition (PCAE)

**Status (2026-10-14): NO PURCHASE.** No strategy is VALIDATED. FTMO's 1-Step and 2-Step contracts show positive expected cash at zero or weak alpha, but only if execution costs are ≤ 0.04–0.07 R, losses are hard-capped near 1R, and payouts are honoured. All three are unmeasured. Every priced US futures plan is negative. Next action (free): measure FTMO costs and stop fills (`18_…`).

## Documents

| | |
|---|---|
| `01`–`04` | Repository discovery, firm inventory, verified products (2026-10-14), stochastic model |
| `05` | Zero-alpha contract economics |
| `06`, `07` | Strategy cards; pre-registered historical validation (`STRATEGY_PREREGISTRATION.md`, frozen) |
| `08`–`12` | Risk policy, payout extraction, one- vs two-step vs instant, multi-account model, budgets |
| `13` | Monte Carlo index E1–E20 (what ran, where the output is) |
| `14` | Robustness and falsification |
| `15` | 90/180/365-day horizons |
| `16` | Final rankings and the **mandatory scorecard** (generated) |
| `17` | Decision: routes A/B/C and the 15 answers |
| `18` | Next execution action |

## Code and data

| Path | Contents |
|---|---|
| `pcae/` | Typed models, vectorised lifecycle and cash-ledger engine, product loaders, strategy back-tests, experiment helpers |
| `configs/` | Product builder and the 23 JSON product configs (FTMO GBP, Lucid) |
| `data/` | Verified product terms with quotes and URLs; history recovery for P350–P912 |
| `run_strategy_validation.py` | Back-tests S0–S3. Needs NQ.F 1-minute bars **outside the repo** (not included; licence UNVERIFIED). |
| `run_experiments.py` | E1–E20. Writes `results/eXX_*.json` and `results/manifest.json` (code SHA-256, seed 20261014). |
| `build_reports.py` | Writes `results/tables/*.md`, `results/scorecard.json`, and splices the scorecard into `16_…` |
| `tests/` | 30 engine tests: analytic anchors, every rule mechanic, ledger invariant, brute-force reference |

## Reproduce (Python 3.12, numpy, scipy, pytest)

```
python -m pytest tests -q
python run_experiments.py          # ~10 min on 4 cores
python build_reports.py
```
