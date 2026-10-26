# /docs/85-p836-real-market-activation.md

# Project Aurum — P836: Real-Market Activation and Conditional Edge Discovery

| Field | Value |
|---|---|
| Document ID | DOC-85 |
| Status | Built and verified; **real-market execution BLOCKED** — the gold history is unreachable from the build session (§3) |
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
validation, feature view). Full-suite results are in §11.

## 3. The gold dataset: located, not reachable from here

**Where it is.** Commit `67d497b` (2026-08-09, on the MacBook) records "four
years of real XAU/USD history was ingested into the shared Postgres". It
lives in the MacBook's `marketdata` schema (`raw_bars` → `normalised_bars`
→ `candles`, vendor `london_strategic_edge`, 5m and 1h). No copy exists in
either repository, by design (data is never committed).

**What this session could see.** `scripts/strategy_lab_inventory.py` (new,
read-only, SELECT only) against this container's database found **15
candles in two series, both test fixtures** (13 synthetic bars from one
day, 2 bars from another) — after hiding the ~480,000 fixture rows the test
suite writes (`XAU/USD-PAPER-full-<hex>`, `TEST/RUNNER-…`). There is no real
history here. The network policy allows only GitHub, PyPI and the LSE API
host, and LSE's `/vault` path is retired (410, docs/84 §5.1), so the data
cannot be fetched either. **No substitute data was used.**

**The audit, as implemented** (`python -m aurum_core.strategy_lab audit-data
<file> --out audit.json`; also section 3 of the P836 report):

| P836 item | How it is measured |
|---|---|
| Date coverage | first/last bar UTC, span in days and years (`data.profile`) |
| Instruments | manifest instrument + contract type; the inventory script lists every series in the store |
| Timeframes | manifest timeframe; one dataset per timeframe |
| Timezones | bar opens in UTC; sessions resolved DST-correct via IANA; a source timezone other than UTC is a warning |
| Missing observations | expected bars under a stated 24x5 calendar (Sun 18:00 – Fri 17:00 New York, daily 17:00–18:00 break) vs present; by year, by New York hour; the ten longest holes with timestamps. Holidays are not modelled, so they show as missing — reported, not hidden |
| Duplicates | `duplicate_timestamps` (FAIL) and non-monotonic times (FAIL) |
| Provenance | provider, source origin, contract type, licence, lineage, certification, fingerprint |
| OHLC consistency | low/high bracket open/close; finite, positive prices (FAIL) |
| Execution-data limitations | no bid/ask (spread is a declared constant), volume type, bar-level intrabar ambiguity, spot/CFD is not the future, no depth |

**What the export can and cannot carry.** `MarketView` serves no volume, so
the export writes `volume_type="none"` rather than inventing one. Volume
exists in the `candles.volume` column (LSE's own field, semantics for spot
gold unverified — likely tick counts); exporting it needs `MarketView` to
serve it, a separate change. Bid/ask does not exist at any layer (DOC-11
§11).

**What is eligible on that export** (computed by the loop's own rules on a
dataset of the export's shape; pinned by
`test_gold_shaped_dataset_runs_the_p836_priorities`): **32 families**, among
them every P836 priority that the data supports —

| P836 priority | Families |
|---|---|
| 1 momentum | QUANT-03, I5-A, RECON-MACD-TREND, RECON-ADX-TREND, RECON-MA-CROSS |
| 2 mean reversion | QUANT-04, RECON-ZSCORE-MR, RECON-RSI-EXTREME, RECON-BB-BOUNCE, RECON-STOCH-CROSS, RECON-CCI |
| 3 breakouts | I5-D, LAB-VOL-BREAKOUT, RECON-DONCHIAN-CHANNEL |
| 4 previous-day high/low | RASCHKE-A (breakout), LAB-INTRADAY-REVERSAL-AFTER-SWEEP (failed break) |
| 5 Raschke gold volatility expansion | RASCHKE-A's `vol_filter` grid (ATR, realised vol, range expansion) |
| 6 trend pullbacks | LAB-MOMENTUM-PULLBACK, I5-C |
| 7 VWAP | FLOW-A, FLOW-B — **BLOCKED: no volume in the export** |
| 8 ICT/SMC (deterministic) | RECON-SILVER-BULLET, RECON-FVG-CE, RECON-SMC-CHOCH, RECON-PREMIUM-DISCOUNT |
| 9 short holding periods | exit grids include 5- to 240-minute holds (RASCHKE-A 5–120 minutes) |
| 10 existing Aurum strategies | run through `research.backtest`, not the lab (the lab cannot import Aurum modules); now under `doc-11-v2` |

Registry scope changes made for this (Aurum's own class C/D definitions,
so the scope is Aurum's decision): `XAUUSD` added beside `GC` to QUANT-03,
QUANT-04, I5-A, I5-C, LAB-MOMENTUM-PULLBACK, FLOW-A, FLOW-B,
LAB-VOLUME-BREAKOUT and RECON-SILVER-BULLET. Families carry the instrument
key (`XAUUSD|spot|…`), so a spot-gold result can never be read as a GC
futures result. Source-defined class-B entries (QUANT-11, RASCHKE-B, I5-B,
FTSE-MON) were left as their sources scope them. Two P835 entries,
QUANT-02 (`"NQ+ES"`) and QUANT-10 (`"GC/XAUUSD"`), named compound strings
that matched no dataset, so they could never run; fixed, with a test.

## 4. Real-market experiments executed: **0**

Every real-market deliverable (strategy-by-strategy performance,
conditional findings, recency comparisons, cost sensitivity on real
data, MLflow records of real runs, verdicts) is **BLOCKED on §3**. None is
estimated, simulated on substitute data, or carried over from elsewhere.
The machinery that produces them is built, tested, and has run end to end
on labelled engineering data (§7). One command produces all twelve
deliverables once the export exists (§10).

## 5. Conditional edge discovery (P836 priority 4)

`strategy_lab.conditional`, run as the governed experiment kind
`conditional_edge` in its own `COND::<strategy>@<instrument>` family (so it
neither dilutes nor inflates the base family's multiple-testing count).
The loop enqueues it for every family once its development stage
concludes — **whether or not the family works unconditionally**.

| P836 step | Implementation |
|---|---|
| A unconditional expectancy | mean net R, gross R, block-bootstrap CI, cost sensitivity |
| B performance by condition | terciles / categories on the whole development sample — labelled DESCRIPTIVE, IN-SAMPLE, never evidence |
| C do conditions predict? | 6-fold expanding walk-forward, purged (train trades must exit before the fold) with a 1-day embargo; bucket edges *and* the chosen bucket fitted on training trades only; out-of-sample rank IC with the sign learned in training |
| D simple models | ridge regression of winsorised net R on all conditions; per-regime (trend × volatility) mean |
| E NO TRADE | a fold whose best training bucket / prediction does not clear 0.05R takes nothing; recorded, never overridden |
| F filtered vs unfiltered | same out-of-sample trades; control = random filter keeping the same number of trades *per fold* (500 draws) |
| G chronological validation | the walk-forward, then one frozen look at the validation partition for a PROMISING filter (fitted on all development, applied unchanged) |
| H cost sensitivity | every filtered figure at 0.5×–3× costs (fills held fixed — stated) |

Conditions: momentum (12/48 bars, trade-aligned), trend slope, efficiency
ratio, volatility percentile, range expansion (short/long vol, today's
range / ATR), New York hour, session, previous-day position and
direction, VWAP distance (**real volume only** — otherwise listed as
unavailable), plus generator annotations (P836-ORB). Every condition is
taken at the decision bar from bars 0..decision.

A filter is PROMISING only if: filtered expectancy > 0 and ≥ 0.05R;
improvement ≥ 0.05R; ≥ 30 filtered trades; BH q < 0.10 across the
experiment's ~15 filters; helped in ≥ half the folds; positive at 1.5×
costs; bootstrap CI above zero — **and** the lab's standard verdict rules
agree (the stricter wins).

**Engineering calibration** (hand-built trade tables; procedure
properties, not market facts): on pure noise, 2 of 60 runs had any filter
PROMISING at the development stage (3.3%, before the validation look); 0 of
40 when the base strategy was already positive. Power: a planted
+0.2R-on-one-third edge was found 6/30 times; +0.35R and +0.5R 30/30.

## 6. Recency-aware validation (P836 priority 5)

`strategy_lab.conditional.recency`, experiment kind `recency_study`
(development only; a methodology comparison that never promotes on its own).

- Schemes: **long** (all history before the block), **rolling 3/6/12/24
  months**, **regime-conditioned** (all history, same trend×volatility
  regime only). Same model (ridge expectancy, NO TRADE below 0.05R) in all.
- Outer loop: calendar-month test blocks after a 3-month warm-up; training
  trades must have exited before the block minus a 1-day embargo.
- **Nested selection**: a seventh row picks a scheme per block from the
  previous 6 blocks' out-of-sample results, counting only trades already
  closed when the block opens; `long` by default with < 3 inner blocks. Its
  result is the honest estimate of "choose a lookback".
- Repeated testing: per-block difference vs `long`, one-sided block
  bootstrap, Holm across the six alternatives.
- **Abstaining is not skill** (finding E4): "beats long" also needs ≥ 30
  taken trades, filtered expectancy above 0.05R, and ≥ 12 test blocks. Each
  scheme reports its abstention share.

Holdout governance is untouched: both studies read development (and, for
a PROMISING filter, one validation look); holdout requests are refused.

## 7. Engineering findings made while building this

| # | Finding | Effect | Fix |
|---|---|---|---|
| E1 | `synthetic_bars` drew highs/lows as independent wicks beyond open/close | a resting limit filled by a wick sat below a close that never revisited it: free edge for limit entries on a "random walk" | highs/lows from a Brownian bridge |
| E2 | the first fix used a 16-step discrete bridge | paths jumped *through* stops, which then exited at their level: +0.10R on random market entries | exact continuous-bridge extremes (closed-form max/min distribution); verified E[close − L │ touched L] = 0 |
| E3 | the lab simulator released the one-position slot only for resting orders that later **filled** | whether a later signal was taken depended on whether an earlier order eventually filled — future prices. RECON-FVG-CE: **+0.10 to +0.14R gross on a random walk, 4–5 SE** | engine v2: a resting order occupies the slot until it fills or expires; future-mutation property test (fails on v1, passes on v2) |
| E4 | the recency comparison let a scheme that never traded "beat" long history on a losing strategy | false "rolling 3m beats long" on null data (Holm p < 0.05, abstention 100%) | the abstention rule in §6; two reproductions as regression tests |
| E5 | matched controls were simulated without the strategy's exit masks | every signal-exit experiment (RASCHKE-B default plan) raised instead of running | masks passed through; regression test |
| E6 | QUANT-02 / QUANT-10 scopes were compound strings | the two families could never be scheduled, silently | plain symbols + aux mapping; test |

E3 is the important one: it is a genuine look-ahead in the P835 engine,
found only because an engineering run produced a too-good number on data
with no edge in it (BARAR-ZENIN P-05). P835's documented claim that "on a
random walk every strategy loses roughly its costs" was false for resting
limit entries until E1 and E3 were fixed (corrected in docs/84 §10). No
real-market result was ever produced with the v1 engine, so none needs
revisiting; experiment ids include the engine version, so v1 and v2 results
can never be confused.

## 8. P836-ORB — conditional opening-range breakout (priority 6)

`strategies/orb.py`, catalogue entry `P836-ORB` (class D, NQ only), plan
with 12 stage-1 variants:

- opening range: first **5 / 15 / 30** minutes of the 09:30 New York cash
  session (incomplete ranges skipped, never guessed);
- entries: **immediate** (OCO stops through the range), **candle-close
  confirmation** (market after a close beyond it), **break and retest**
  (limit back at the broken level, strict trade-through), **momentum-
  confirmed** (close beyond, body ≥ k × ATR, closing in its outer part) —
  one trade per day;
- exits: **1R, 1.5R, 2R, 3R** to the cash close, fixed **15/30/60/120-minute**
  holds, cash close only;
- conditions attached at the decision bar: range size / ATR, overnight gap
  (09:30 open vs previous cash close), breakout minute, relative volume
  over the range (real volume only), **NQ vs ES alignment** (ES log return
  since 09:30, signed with the trade; optional ES aux series); previous-day
  direction, volatility and VWAP distance come from the generic table.

**Guard**: the generator refuses any instrument that is not Nasdaq-100
(`InstrumentMismatchError` → BLOCKED); the catalogue scope keeps it off
gold in the loop. **Execution: BLOCKED** — no NQ data is registered. Its
look-ahead check (including annotations) and mechanics tests run on
synthetic bars *labelled* NQ (engineering only).

## 9. Parameter register (P836 additions) — every value UNVALIDATED

| Constant | Value | Role |
|---|---|---|
| `conditional.analysis.N_BUCKETS` | 3 | terciles per numeric condition |
| `MIN_BUCKET_TRAIN_TRADES` | 30 | a bucket must have this many training trades to be chosen |
| `N_RANDOM_FILTERS` | 500 | random-filter control draws |
| `RIDGE_ALPHA` | 10.0 | ridge penalty on standardised conditions |
| `WINSOR_QUANTILES` | 1% / 99% | target clipping for the ridge fit |
| `MIN_MODEL_TRAIN_TRADES` | 50 | fewer → NO TRADE for the fold |
| `MIN_STABILITY` | 0.5 | share of folds where filtering helped |
| `DEFAULT_FOLDS` / embargo | 6 / 1 day | walk-forward |
| `conditional_runs.MIN_BASE_TRADES` | 100 | below → the study is BLOCKED |
| `recency.ROLLING_MONTHS` | 3, 6, 12, 24 | candidate windows, not assumptions |
| `recency.MIN_TRAIN_TRADES` | 50 | per scheme per block |
| `recency.WARMUP_MONTHS` | 3 | before the first test block |
| `recency.INNER_BLOCKS` / min | 6 / 3 | nested selection |
| `recency.MIN_BLOCKS_FOR_COMPARISON` | 12 | below → no "beats long" |
| `features.MOMENTUM_SHORT/LONG` | 12 / 48 bars | momentum conditions |
| `orb` defaults | range 15, valid 120 min, retest 6 bars, body 0.15 ATR, close fraction 0.3 | ORB variants |

Reused, not new: the 0.05R economic floor, 30 trades, α 0.05, BH q 0.10,
1.5× stress (verdict-rules-v1).

## 10. The whole programme, end to end, on data with no edge in it

`python -m aurum_core.strategy_lab p836` on two synthetic random-walk
datasets (420 weekdays of 5-minute bars, one labelled XAUUSD, one NQ, so
the ORB branch is exercised), `engineering_mode`, 3 parallel workers,
MLflow on. This is the test that found E3–E6; the numbers below are from
the final code. **They describe the procedure, never a market.**

| | Result |
|---|---|
| Experiments | 402 completed (279 strategy development, 1 validation, 61 conditional, 61 recency) + 20 pre-registered blocks (base strategy < 100 trades) |
| Errors | 0 |
| Strategy families | 74: **0 PROMISING**, 45 INCONCLUSIVE, 29 FAILED |
| Validation looks | 1 (LAB-VOLUME-BREAKOUT@NQ, best development variant +0.675R on 85 trades): **FAILED** on validation at −0.193R — the gate doing its job |
| Conditional studies | 61: **0 PROMISING** (3 filters passed the filter-level rule; the stricter verdict rules downgraded all three) |
| Recency studies | 61: **no scheme beats long history**; nested selection picked long 231×, rolling 3m 64×, regime-conditioned 60×, rolling 6m 11× |
| Blocked, reported | QUANT-02, QUANT-10 (no aux series configured); 20 conditional/recency studies (too few base trades) |
| Records | 402 MLflow runs; 422 evidence-ledger and 467 memory records, both hash chains verified |
| Report | all twelve sections rendered; "Real-market experiments: 0" stated in section 4 |

A null world produced no false discovery at any stage. That is necessary,
not sufficient: power on real effects is the calibration in §5, and only
real data can say whether any effect exists.

## 11. Verification

- Lab tests: **184 pass** (P835: 143). New: conditional/recency 22, ORB 11,
  engine E1–E3 3, orchestration P836 wiring + E5 2, registry E6 + gold
  eligibility 2, causality now covering ORB annotations. Each fix's test
  was confirmed to fail on the old code.
- Aurum F3/F4: 14 new tests (execution 11, paper 1, reports 1, feature view 1) plus the corrected F4 test; 98 targeted tests pass.
- `make lint` clean; `mypy --strict` clean (818 source files);
  `lint-imports` 51 contracts kept.
- Full suite on the final code (`0d69a0e`): **17,106 passed, 2 skipped (opt-in live-LSE smoke tests), 0 failed** (40m46s, fresh test database). The P835 baseline was 17,050 passed + 1 failed (F4); 17,051 + 41 + 14 new tests = 17,106.
- Note for the next session: the shared test database accumulates fixture rows across full runs (~480k bars after three); a later run on it took more than twice as long. Recreate the `aurum_db_data` volume when it gets slow — it holds test fixtures only.

## 12. Deliverables (P836 "required deliverables")

| # | Deliverable | Status |
|---|---|---|
| 1 | Verified execution-model status | **Done**: `doc-11-v2` (Aurum) and `strategy-lab-engine-v2` (lab), both with regression tests |
| 2 | F3/F4 resolution and regression results | **Done** (§2) |
| 3 | Gold dataset audit | Tooling **done**; the audit itself **BLOCKED** (data unreachable, §3) |
| 4 | Real-market experiments executed | **0** (§4) |
| 5 | Strategy-by-strategy performance | **BLOCKED**; 32 families ready on the export |
| 6 | Conditional performance findings | **BLOCKED**; programme built and calibrated (§5) |
| 7 | Recent vs long-history comparisons | **BLOCKED**; study built (§6) |
| 8 | Transaction-cost sensitivity | **BLOCKED** on real data; computed for every experiment (0.5×–3×) |
| 9 | MLflow experiment records | Mirror **working** (402 engineering runs); no real runs |
| 10 | Scientific verdicts | None on real data. No strategy is profitable on the evidence available, because there is no evidence |
| 11 | Remaining data blockers | §13 |
| 12 | Exact next research priorities | §14 |

## 13. Remaining limitations and blockers

- **The real gold history is on the MacBook.** Nothing in P836 that needs
  it has run. This is the only thing between the lab and real results.
- No NQ (or ES) data anywhere: P836-ORB, RECON-NQ-ORB, QUANT-11 and the NQ/ES
  alignment condition are BLOCKED.
- The export carries no volume (MarketView serves none) and no bid/ask
  (none exists at any layer): VWAP strategies, VWAP distance and relative
  volume conditions are BLOCKED on it; costs are declared constants.
- Spot gold is not the GC future; any result transfers to futures only
  after retesting on futures data.
- Conditional cost sensitivity scales costs with fills held fixed (stated);
  the base experiment re-simulates at each multiple.
- Max and min of each synthetic bar are sampled independently (each
  marginal exact, joint law approximate); it affects only engineering data.
- `doc-11-v1` evidence on the MacBook database must be rerun before it is
  pooled with anything new (the guard refuses otherwise).
- LSE's `/vault` API is retired; the adapters need porting to the successor
  API (docs/84 §5.1) before new data can be ingested at all.

## 14. Next actions, in order

On the MacBook (`cd apps/core`):

1. `.venv/bin/python scripts/strategy_lab_inventory.py` — confirm what the
   store holds (instrument, timeframes, date range, row counts).
2. Export 5m and 1m (if present) with `scripts/strategy_lab_export.py`
   (README "Next step" has the exact command). Spot, `real_market`, your
   LSE licence terms.
3. `.venv/bin/python -m aurum_core.strategy_lab audit-data <csv> --out audit.json`
   and read it before anything else (P-03).
4. Copy `docs/examples/strategy_lab_config.example.json` to
   `~/Aurum-Research/lab_config.json`; replace the placeholder costs with
   your broker's measured spread/slippage.
5. `.venv/bin/python -m aurum_core.strategy_lab p836 --config ~/Aurum-Research/lab_config.json`
   — runs every eligible workstream and writes
   `lab_state/reports/p836_report.md`. Read section 4's error counts and
   section 3's warnings before any R.
6. Rerun any `doc-11-v1` family you rely on (§2.1 query).
7. For the ORB branch: an NQ futures 1m/5m dataset with a declared roll
   method, plus ES for the alignment condition.
