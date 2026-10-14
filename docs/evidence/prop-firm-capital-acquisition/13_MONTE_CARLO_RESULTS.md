# 13 · Monte Carlo results: index of E1–E20

**Code and data:**
- Engine: `pcae/engine.py` (vectorised over N paths × S slots, day by day and trade by trade).
- Runner: `run_experiments.py`.
- Tables: `build_reports.py` → `results/tables/*.md`.
- Manifest: `results/manifest.json`, which holds the pcae code SHA-256, seed 20261014, path counts, product list, refused products, trade models, GBPUSD, risk grid, budgets and per-experiment runtimes.

**Reproducibility:**
- **Re-running every experiment** after the lint-only code changes gave **bit-identical means** for every one of the 2,550 scenario cells checked (E1–E12). E13–E20 were re-run under the same seeds.
- **Monte Carlo error** is reported as a standard error on every mean and probability.
- **Strategy uncertainty** is reported separately, as alternative trade distributions (S1 discovery / full / holdout and degraded variants; `14_…`).

## Index

| Exp. | Question | Status | Paths per cell | Output | Headline |
|---|---|---|---|---|---|
| E1 | Zero-alpha evaluation economics (single purchase) | **RAN** | 10,000 | `e01_e02_zero_alpha.json`; `tables/zero_alpha.md` | 16/66 products positive at 0.025 R; 5 at 0.061 R; all FTMO except FN-DIRECT-50K |
| E2 | Zero-alpha first-payout probability (£1,000 budget, re-buy) | **RAN** | 10,000 | same | 10/66 positive at 0.025 R (all FTMO); 2 at 0.061 R (1-Step 70K/140K) |
| E3 | One- vs two-step vs instant | **DERIVED** from E1/E2/E4/E7/E13 (no separate run) | — | `10_…` | 1-Step best at zero alpha; 2-Step best for S1; Instant fastest but fragile |
| E4 | Risk sizing optimisation (0.1–2.0%) | **RAN** | 5,000 | `e04_risk_grid.json`; `tables/risk_grid.md` | EV rises to the 1.5% cap for zero alpha; S1 on 1-Step peaks at 1.0% (consistency) |
| E5 | Stage-specific and dynamic risk | **RAN** | 10,000 | `e05_stage_risk.json`; `tables/stage_risk.md` | `cap_to_target` best for Z0c; `post_payout_half` / 1.0% for S1 on 1-Step |
| E6 | Static vs trailing drawdown | **RAN** | 10,000 | `e06_…`; `tables/static_vs_trailing.md` | Static +$2,098 vs intraday trailing −$201 (same 50K account, 1% risk) |
| E7 | Account-specific strategy compatibility | **RAN** | 5,000 | `e07_…`; `tables/account_strategy.md` | S1 fits 2-Step best; S1 negative on Instant; futures negative except optimistic S1-holdout cells |
| E8 | Payout timing | **RAN** | 10,000 | `e08_…`; `tables/payout_policy.md` | Earliest-max best; retiring after 1 payout destroys value |
| E9 | Sequential vs parallel | **RAN** | 10,000 | `e09_…`; `tables/parallel.md` | ρ = 1 parallel scales the mean, not safety |
| E10 | Account recycling | **RAN** | 10,000 | `e10_…`; `tables/recycling.md` | 2–5 re-buys optimal; never re-buy Instant with S1 |
| E11 | Multi-firm portfolio construction | **RAN** (added in this session; ring-fenced legs, independent and comonotone couplings) | 10,000 | `e11_portfolio.json`; `tables/portfolio.md` | FTMO-only portfolios best; adding a futures leg hurts |
| E12 | Trading-cost sensitivity | **RAN** | 10,000 | `e12_costs.json`; `tables/costs.md` | Break-even cost 0.043–0.077 R for FTMO top products |
| E13 | Payout reliability | **RAN** | 10,000 | `e13_…`; `tables/payout_reliability.md` | 25% denial removes the zero-alpha value except 1-Step 70K/140K |
| E14 | Minimum required edge | **RAN** (bisection) | 5,000 per step | `e14_min_edge.json`; `tables/min_edge.md` | FTMO −0.074 to +0.011 R net; futures +0.024 to +0.30 R |
| E15 | Optimal purchase sequence by budget | **RAN** | 10,000 | `e15_e16_budget.json`; `tables/budget.md` | Mean favours large accounts; downside favours 10K (`12_…`) |
| E16 | Budget-exhaustion risk | **FOLDED into E15** (P(budget exhausted) column) | — | same | 0% for 1-Step 10K at ≥ £500; 64–80% for 70K–140K at £1,000 |
| E17 | Strategy degradation | **RAN** | 10,000 | `e17_…`; `tables/degradation.md` | Removing S1's best 5% of trades makes every product negative |
| E18 | Contract rule changes | **RAN** | 10,000 | `e18_…`; `tables/rule_changes.md` | A 1%-of-size payout cap or a 20% smaller drawdown are the most damaging |
| E19 | Multiple testing and overfitting | **RAN** | 10,000 (fresh seed) | `e19_overfitting.json`; `tables/overfitting.md` | Monte Carlo selection bias +£5.6 average; strategy-subset swing up to £6,000 |
| E20 | Long-term net cash (90/180/365 days) | **RAN** | **40,000** | `e20_long_term.json`; `tables/horizons.md` | `15_…` |

**Scorecard (doc 16)** is `tables/scorecard.md` and `results/scorecard.json`. It is generated from E7 and E2 with explicit recommendation gates in `build_reports.py`.

## Engine validation, before any experiment (`tests/test_pcae_engine.py`, 30 tests pass)

- **Analytic anchors:**
  - gambler's ruin 0.4036 vs 0.4000;
  - drifted ruin within 4 s.e.;
  - optional stopping: E[withdrawn] ≈ D within 8%.
- **A brute-force per-path reference implementation** agrees with the vectorised engine.
- **Every listed rule mechanic is tested:** static, EOD, intraday and closed-balance trailing; floating loss; daily loss; two-step; consistency; minimum days; refund; denial; monthly billing; budget exhaustion; correlation; seeds; invalid and missing rules; cycle minimums; reset-trail; keep_room.
- **Ledger invariant:** NET = RECEIVED − FEES, reconciled per path.
- **Cross-check against the earlier P906 engine:**
  - P(first payout) 0.247 (P906) vs 0.249 (this engine);
  - net $1,092 ± 29 vs $1,039 ± 29;
  - the gap is traced to P906 counting about 19% more payout events than the brute-force reference (`01_…`).

## Known modelling limits (each one stated where it matters)

- **One trade per day; bar-level (not tick) path replay.** Each S1 trade carries its own MAE/MFE.
- **Futures cycle-minimum-profit rules from the 2026-10-12 set are not all encoded.** This makes the futures results **optimistic**, which only strengthens their rejection.
- **FTMO payout processing time:** 2 trading days, ASSUMED.
- **FTMO GBP prices:** EUR × 0.8446, ASSUMED.
- **Payout denial** is a modelled probability, not an observed rate.
