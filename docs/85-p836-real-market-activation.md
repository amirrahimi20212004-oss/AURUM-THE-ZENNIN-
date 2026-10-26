# /docs/85-p836-real-market-activation.md

# Project Aurum — P836: Real-Market Activation and Conditional Edge Discovery

| Field | Value |
|---|---|
| Document ID | DOC-85 |
| Status | IN PROGRESS — execution integrity done; real-market execution BLOCKED (see §3) |
| Written | 2026-10-26 |
| Builds on | DOC-84 (strategy research laboratory), DOC-11 (execution model) |

## 1. Scope

P836 asked for four things in order: fix execution integrity (F3, F4),
activate the existing four-year gold dataset, run every eligible strategy
on it, and look for *conditional* edges — when a strategy works — with
recency-aware validation and a dedicated NASDAQ opening-range branch.

## 2. Execution integrity (F3, F4)

### 2.1 F3 — confirmed defect, fixed as `doc-11-v2`

**Finding.** `research.execution.ExecutionSimulator._on_candle_closed`
filled an entry and then `continue`d, so stop and target were first
checked on the candle *after* the fill. `paper.PaperBroker` did the same.
DOC-11 §1 requires every ambiguity to be resolved against the trader; this
one was resolved in the trader's favour. A long stop-entry at 1900 whose
own candle traded 1901 high / 1894 low with a 1895 stop survived that
candle, and if the next candle reached the target it was booked as a
win. That is a genuine execution-model defect, not a documentation
question: §4 says "for each subsequent candle", and the fill candle is
the first candle on which the position exists.

**Correction** (DOC-11 §4.5, `research.execution.resolve_fill_candle`):

| Entry | Stop on the fill candle | Target on the fill candle |
|---|---|---|
| market | whole candle is post-fill; normal §4 incl. gap rule | normal §4 |
| stop | assumed hit after the fill; exit at the stop level | credited: the path to it crossed the entry first |
| limit | as stop | never credited: it may have printed before the fill |

Stop-priority still applies when both are in range. MAE on the fill
candle uses the whole range (conservative); MFE uses only provably
post-fill levels.

**Versioning and preservation.**

- `EXECUTION_MODEL_VERSION` is now `doc-11-v2`; every new experiment
  records it (the challenger pipeline no longer hard-codes `doc-11-v1`;
  it records what the backtest actually ran).
- `doc-11-v1` stays selectable as
  `ExecutionSimulator(execution_model_version="doc-11-v1")` /
  `run_backtest(..., execution_model_version="doc-11-v1")`, only to replay
  evidence already on record. Unknown versions raise.
- No stored row is rewritten. Rows are distinguishable by
  `research.experiments.execution_model_version`.
- `research.require_single_execution_model` makes the two places that
  pool trades across a family's experiments (`research.reports`
  family report, `challenger.comparison`) refuse a family that spans both
  versions, instead of silently mixing fill rules. Trial counting for
  multiple testing still counts every trial, which only makes it stricter.
- The strategy lab's own engine (`strategy_lab.engine`) already resolved
  the fill bar (conservative bound) and is unaffected.

**Which findings may be affected.** Every experiment row with
`execution_model_version = 'doc-11-v1'` and every paper session that
filled a position. In this repository's own records the only real-data
campaign through `research.backtest` emitted zero candidates
(docs/14 §3–4: "no real trade has been produced by this strategy"), so no
published real-data result changes. On the MacBook database, list what is
on record before believing any older number:

```sql
SELECT family_id, partition, count(*) AS experiments
FROM research.experiments
WHERE execution_model_version = 'doc-11-v1'
GROUP BY 1, 2 ORDER BY 1, 2;
```

Any of those that matters should be rerun under `doc-11-v2` and both
results kept. The direction of the change is known — v2 can only turn a
v1 survivor into a stop-out or (for limits) withhold a fill-candle target,
so v2 results are never better than v1 on the same signals — but the size
is not, and is not guessed here.

**Regression tests** (`tests/test_research_execution.py`, 11 new;
`tests/test_paper_broker.py`, 1 new; `tests/test_research_reports.py`,
1 new): the F3 case itself, v1 replay reproducing the old optimistic
answer, unknown-version refusal, stop-entry target on the fill candle,
stop-priority on the fill candle, limit-target withheld (with MFE from the
close only), limit stop, the short mirror, the market gap-through-stop,
costs on both sides, paper parity, and mixed-version refusal. All 68
pre-existing execution/paper/backtest/challenger tests pass unchanged —
which is itself the finding: none of them ever exercised the fill candle.

### 2.2 F4 — the test was stale, not the implementation

`test_feature_view_feature_vector_reassembles_all_entries` asked for
vector schema `fv-v1` and expected 10 entries. The engine has written
`fv-v4` (13 entries) since Milestone 73; `fv-v1` was superseded in
Milestone 5. On a fresh database the test fails, as it did in every P835
run. On the owner's shared database it could pass, because the fixed
instrument name `XAU/USD-FV-VECTOR-TEST` still had `fv-v1` rows from an
old run — append-only storage kept the stale answer alive. Commit
`67d497b` documents the same shared-database effect on four other tests.

The implementation is correct (it writes the current schema, and asking
for an old one returns nothing). The test now binds to
`FEATURE_VECTOR_SCHEMA_VERSION`, asserts it is `fv-v4`, and checks the
**exact ordered `(feature_id, version)` set**, written out by hand — so a
future schema bump that forgets this test fails here. That is stricter
than the old entry count. A second test asserts that `fv-v1`…`fv-v3`
are never served for a freshly computed instrument.

### 2.3 Regression results

Targeted suites: 98 passed (execution, paper broker/execution, backtest,
challenger validation/comparison, research reports/experiments/
validation, feature view). Full-suite results are in §8.
