# 01 · Repository discovery

**Date:** 2026-10-14.

**What was inspected:**
- the working branch `claude/determined-volta-rjn9xh`, including uncommitted files;
- `main`;
- the unmerged research branch `origin/claude/eager-tesla-90orqs`, which holds P350–P912.

The full history recovery, which quotes paths and figures, is in `data/history_recovery_p350_p912.md`.

## Existing capabilities found

| Capability | Where | State | Reused here? |
|---|---|---|---|
| Futures prop-firm rule set: 7 firms, 97 plan rows, official sources dual-verified 2026-10-12, unknown rules refused | `docs/evidence/prop-firm-payout-feasibility/` (`plan_rules.json`, `rules_matrix.csv`, `payout_feasibility_model.py`, 35 tests) | committed | **Yes.** Loaded through that model's own `compile_plan`, so refusals are identical: 51 of 97 rows load, 46 refused. Its rule semantics (lock, buffer, post-payout lock, soft and hard daily limits) are kept exactly. |
| Packaged capital engine `aurum_core.capital` (`challenge.py`, `elce.py`) and `aurum_core.geometry` (firms, verification gate, allocation) | branch `eager-tesla`, P350–P401, about 67 tests | unmerged | Its conventions are reused (the `require_verified` idea becomes "unknown price ⇒ no EV ranking"; gambler's-ruin validation). Not imported: it is not on this branch, and it has no fee ledger or multi-account support. |
| P905/P906 ECAV programme engine (evaluation + funded, every drawdown kind, payout gates, rebuys, Gaussian-copula multi-account correlation, denial, bans, delay) | `apps/core/scripts/research/p906/engine.py` (eager-tesla), 19 test cases in `test_p910_capital_gate.py` | unmerged research script | **Used as an independent cross-check** (see below). |
| Real-trade replay engine with measured adverse excursion | `scripts/research/p900/sim.py` (ES ORB, eager-tesla) | unmerged | Its idea is reused: the new engine replays real trades with their measured MAE/MFE. |
| Strategy evidence: ORB (P802–P834), forced flows (P903/P904), trend (P907/P908), opening drift (P911/P912) | eager-tesla | conclusions recovered | **Yes**, as the prior for strategy discovery. No validated edge exists (P834 "Verdict A"; P911/P912 INCONCLUSIVE). |
| Cost measurements: 1-second spreads for 31 instruments (P831), stop slippage (P833), FTMO official commission and swap tables (P910) | eager-tesla | recovered | **Yes**: cost assumptions in R. |
| LSE market data: NQ.F 1-minute bars 2016-05 → 2026-09 (3.6 M bars), NAS100/USD ticks | `docs/evidence/us100-lse-proxy-screen/` (uncommitted, 2026-10-13); raw data in the session scratchpad only | audited | **Yes**: strategy validation on NQ.F. The LSE key was deleted after use, so no new LSE data can be fetched (gold is blocked). |
| FTMO US100 tick screen and MT5 quote recorder | `docs/evidence/us100-cfd-proxy-screen/`, `tools/p912_quote_recorder/` | built; raw data on the operator's Mac | Not needed. That hypothesis was REJECTED on LSE data (2026-10-13). |
| Risk and capital governance | `apps/core/src/aurum_core/portfolio/` (risk and capital governance engine), `research/gates.py`, `validation_intelligence/` | committed | Its governance principles are applied as **conduct and compliance filters** (below). They are not called directly, because they price portfolios of signals, not prop contracts. |
| Experiment registries and pre-registration practice | `docs/evidence/*/…PROTOCOL.md`, `…DECLARATION.md` with sha256 freezes | practice | **Yes**: `STRATEGY_PREREGISTRATION.md`, frozen and hashed before any run. |

## Gaps that had to be filled

1. **No single engine on this branch did everything required.** None combined:
   - multi-stage evaluations;
   - unlimited payout cycles with a split schedule;
   - intraday floating-loss paths from real trades;
   - stage-specific dynamic risk;
   - payout policies;
   - finite-budget acquisition with reinvestment;
   - correlated parallel accounts;
   - a cash ledger that reconciles.

   The previous model stops at the first payout and works on daily P&L, one path at a time.
2. **FTMO's current products were not in the rule set.** That covers FTMO 2-Step, 1-Step and the new FTMO Instant, the Lucid lines, QT Instant and the 2026-10-14 price changes. They were added from today's official-source verification (`data/verified_products_2026-10-14.json`).
3. **No pre-registered strategies existed for the account-specific question.** Three were frozen and tested (`STRATEGY_PREREGISTRATION.md`).

## Implementation decisions

- **New package `pcae/` (Prop Capital Acquisition Engine), with:**
  - typed configuration models (`models.py`);
  - a vectorised lifecycle and cash-flow engine, all paths advanced in lock-step (`engine.py`);
  - the product library (`products.py`), which reuses the 2026-10-12 compiler;
  - pre-registered strategies on NQ.F (`strategies.py`);
  - shared experiment definitions, compliance and feasibility filters (`experiments.py`).

  It lives with the evidence, as the previous studies do, so it does not create a disconnected runtime system inside `apps/core`. Promoting it into `aurum_core.capital` is a follow-up that needs its own review.
- **Cash and equity are separate state.** Only fees and received payouts move cash. `ACTUAL NET CASH = PAYOUTS RECEIVED − ALL FEES` is enforced by a ledger reconciliation test.
- **Validation of the new engine (all automated, in `tests/test_pcae_engine.py`, 28 tests):**
  - **Closed forms:** gambler's ruin, symmetric and drifted.
  - **Optional stopping:** a zero-alpha static account extracts about D, its drawdown, over its life.
  - **An independent brute-force reference:** the vectorised engine matches a plain-Python simulator within Monte Carlo error.
  - **Deterministic rule tests:** for every drawdown, daily-loss, consistency, payout and fee mechanic.
- **Cross-check against the P906 engine.** Both ran the FTMO 2-Step zero-alpha scenario (fair coin, 1% risk, £/$1,000 budget, 252 days):

  | | P906 (N = 20,000) | PCAE (N = 20,000) |
  |---|---|---|
  | P(first payout) | 0.247 | 0.249 |
  | Expected net | $1,092 ± 29 | $1,039 ± 29 |
  | Mean income | $1,719 | $1,666 |

  - **These agree** within about 1.3 combined standard errors.
  - **Bugs this caught in the new engine, all fixed before any experiment:**
    - a two-step slot passing both stages on the same day;
    - a pass day counted as a funded cycle day;
    - a zero-dollar "payout" that reset the payout cycle.
  - **Open discrepancy in P906:** on a funded-only static account it counts about 19% more payout events than the brute-force reference, while its first-payout probability and net agree within about 5%. P906's per-payout counts should be treated with caution; PCAE matches the reference.
