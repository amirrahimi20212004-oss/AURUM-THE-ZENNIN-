# M-R1.1 Report — market conditions and research knowledge (2026-11-11)

**Scope:** within the M-R1 authorisation. $0. Held and free data only. No language model. No protected data, no
purchases, no live trading. The forecast and the decision rule are **unchanged**. Nothing here is a trading system.

## 1. Status before this change

Re-verified on the unchanged code: 21 / 21 M-R1 tests pass, and the leakage audit passes on preserved runs 2 and 3.

| Part | State before | Gap addressed here |
|---|---|---|
| Point-in-time observation | Store with event / publication / availability times and revisions; one NQ observation per session close | No description of market conditions |
| Historical replay | Strict clock, hash-chained logs, deterministic | — |
| Forecast | Baseline with intervals and abstention; no skill (Brier 0.264 vs 0.25) | Unchanged on purpose |
| Decision evaluation | Per-decision scores, simulated execution with costs | — |
| Failure investigation | Mechanical attribution, proposals never auto-accepted | Did not consult earlier research findings |
| Research knowledge | None in M-R1 | ONZ had nowhere to go |

## 2. What was added (`mr1/`)

| Module | Function | Reuse |
|---|---|---|
| `conditions.py` | Point-in-time description of the market at each decision: trailing returns (20/60/252 sessions), realised volatility and its one-year percentile, drawdown, and a regime label. Contract changes are removed from the history using only data up to each change. Short history gives `insufficient_history` / `uncertain`, never a guess | Governed `aurum_core.intelligence.regime` taxonomy and DOC-10 condition table, and the governed `features` (true range, ATR, rolling range, EMA). Applied to session-scale candles: an M-R1 adaptation, tagged **unvalidated** |
| `knowledge.py` | Research knowledge base. A finding is visible only from the moment it was learned, is scoped to an instrument and to the market conditions its evidence covered, and gives **advisories only** | Governed `aurum_core.research_registry` lifecycle (legal transitions), confidence guard and `EvidenceReference`. Points at `EXPERIMENT_REGISTRY.csv` rows; does not replace them |
| `knowledge_base/KB-ONZ-2026-11.json` | The ONZ finding (§3) | Built by `build_onz_finding.py` from the frozen ONZ output files |
| `cycle.py`, `replay.py`, `investigate.py` | Every decision record now carries the conditions block and the knowledge advisories. Every proposal is tagged and checked against prior findings | — |
| `knowledge_demo.py` | Seven illustrative contexts showing when the ONZ finding applies | — |

**Rules the knowledge base enforces** (tested):
* **Clock.** A finding is invisible before `learned_at`, and can never be learned before its own evidence window
  ends. The 2026 ONZ finding therefore never reaches a replayed 2019 decision.
* **No permanent rules.** A finding is refused at load unless it lists what its evidence does not cover, what would
  justify revisiting it, and a review date, and sets `permanent_rule: false`.
* **Advisory only.** Advisories never reach the forecast or the decision rule. A test injects a matching finding into
  a replay and confirms forecasts, decisions and outcomes are identical with and without it.
* **Scope.** An advisory is IN_SCOPE only for the same instrument and for market conditions that made up at least
  10% of the evidence (provisional threshold). Otherwise it is OUT_OF_SCOPE and says why. Unknown conditions are
  OUT_OF_SCOPE, not assumed covered.
* **Proposals.** A proposal repeating a negative finding *inside its scope* is marked as needing a new economic
  hypothesis. Outside the scope the finding is information, not a veto.

## 3. ONZ in the knowledge base

`KB-ONZ-2026-11`: outcome `no_incremental_edge`, validation status `exploratory_not_validated`, governed lifecycle
created → running → completed → reviewed → rejected (the trading hypothesis; the study itself is preserved). All 14
numeric claims are read from the frozen files with their source paths, and a test re-checks each one.

| Lesson | Content |
|---|---|
| High completion probability | After a meaningful rebound price returned to the zone in 94% of cases and closed through it in 77% within five days (59% within a day) |
| Completion is not expectancy | The 240-minute move after the first break was −0.12 U [−0.38, +0.13]; entry policies made −1.97, −1.45 and −1.36 points per trade |
| Controls challenged the signal | Against matched random entries: −0.19 U [−0.48, +0.06]. 66% of first breaks were reclaimed within a day, versus 62% of matched entries moving the same distance |
| Scoped negative result | One instrument, one zone definition, a rising market: **none of the 491 signals came while the trailing one-year return was negative, and only 2 of 1,163 sessions were**. It does not show the sequence fails in falling markets. Review date 2027-11-11 |

The post-hoc observation that plain zone breaks leaned positive is stored as `POST_HOC_LEAD_NOT_A_FINDING`.

**Registry:** ONZ-SEQ and ONZ-P1–P3 are marked CLOSED, with the owner's condition (no further variants or validation
spend without a new economic hypothesis).

**How it applies** (`mr1_output/knowledge_demo.json`, illustrative contexts):

| Context | Result |
|---|---|
| Replayed decision in 2019 | Not visible |
| NQ, rising market, zone-break idea | IN_SCOPE; a proposal to trade it is marked as needing a new economic hypothesis |
| NQ, falling market | OUT_OF_SCOPE: falling markets were 0% of the evidence |
| A different instrument | OUT_OF_SCOPE |
| Conditions unknown | OUT_OF_SCOPE: coverage cannot be confirmed |
| Unrelated decision | No advisory |
| After 2027-11-11 | IN_SCOPE, flagged REVIEW_DUE |

## 4. Tests and audit

| Check | Result |
|---|---|
| `test_mr1.py` (existing) | 21 / 21 pass |
| `test_conditions.py` (new) | 7 / 7: prefix and future-perturbation invariance, incomplete session refused, no label on short history, independent recomputation, roll adjustment, governed taxonomy reused, descriptive only |
| `test_knowledge.py` (new) | 20 / 20: the four lessons, every claim equals its source, registry links, coverage, clock, no hindsight in replay, scope, review date, proposal check, no effect on forecast or action, eight refusal cases |
| Demonstration rerun → `run4_frozen_v0.3`, `run5_mechanics_probe_v0.3` | 21 / 21 forecasts and 21 / 21 decisions identical to preserved runs 2 and 3. No finding visible in any 2019 decision |
| Leakage audit v0.3 (`leakage_audit_v0.3.json`) | **PASS** for both runs, now including the conditions block and the knowledge advisories, and a check that no finding is ever visible ahead of the clock |
| Preserved | Runs 1–3, `demo_report.json`, `leakage_audit.json` unchanged |

Demonstration conditions: trailing one-year trend up on all 21 sessions; volatility low, normal and high; regime labels
bull trend, balanced range, bear trend, bull and bear expansion.

## 5. What remains unproven

* **Any predictive skill.** The forecast is the same no-skill baseline.
* **Whether conditions labels carry information.** They are descriptive. The governed thresholds were set for intraday
  XAU/USD candles and are unvalidated at session scale.
* **The 10% coverage threshold** for scope is provisional.
* **Knowledge-base value.** It has one entry. Its usefulness can only be shown over many future assessments.
* Everything listed as unproven in `MR1_REPORT.md` §7 still is.

## 6. Next step (needs owner decision)

Unchanged from `MR1_REPORT.md` §8: **M-R2**, the first genuine predictive test on never-used 2010–2016 data, which
needs a small data purchase (about $0.39 for NQ hourly bars) and a preregistration. The conditions block would let
M-R2 report results by market condition from the start.
