# 84 — Strategy Research Laboratory (P835)

| Field | Value |
|---|---|
| Status | **Implemented; research blocked on data.** No experiment has run on real market data. |
| Directive | P835 — Autonomous multi-strategy research, discovery, testing and validation |
| Module | `apps/core/src/aurum_core/strategy_lab/` (ADR-0067) |
| Date | 2026-10-25 |
| No-profit clause | Nothing in this document, the module, or its outputs claims or implies profitability (P-14). "No edge found" is a valid, expected outcome. |

## 1. What this is, in one paragraph

A research laboratory that takes a registry of strategy hypotheses, real
market datasets with provenance manifests, and an owner-written cost
assumption per instrument, and then — unattended, in parallel, under a
hard budget — tests every eligible hypothesis on a development window,
compares it with matched random-entry controls, corrects for the number of
variants tried, gives the best candidate of each family **exactly one** look
at a disjoint validation window, diagnoses failures, proposes bounded
follow-ups, and records every step in append-only, hash-chained ledgers. It
cannot place an order, cannot read a holdout without a named human, and
cannot be imported by any live module.

## 2. Repository audit (Phase A)

**Existing and reused, unchanged:** DOC-07 session definitions (London
08:00-16:30, New York 08:00-17:00, Asia 00:00-08:00 London, 17:00 New York
trading-day boundary); DOC-11's conservative fill rules; ADR-0016's
one-unlock-per-family holdout rule; `marketdata.dataset_contract.
SourceOrigin` (`real_market` / `sample` / `synthetic`) and the
"only real_market can be evidence" gate; `marketdata.MarketView` as the only
read path for exported data; the Trend Pullback / Failed Breakout / Opening
Drive specifications (registered as `AURUM-01..03`, run through their own
Decimal pipeline, not re-implemented).

**Existing but unable to do P835's work:** `research_scheduler` is a single
tick with zero executors and no loop; `research_runner` runs one fixed
pipeline; `research.execution` has no time, session, trailing or partial
exits (DOC-11 forbids them on the live path); the whole core is Decimal and
Postgres-bound. Hence a separate, quarantined module (ADR-0067).

**Not found anywhere in either repository:** the "existing 10R strategy
research", "prop-firm capital-acquisition strategies" and "execution-model
findings" the directive refers to. They are registered (`AURUM-14..17`,
source `SRC-OWNER-REPORTED`) so they are not lost, and are not treated as
evidence. Supply the notes to register their rules.

**Real data:** commit `67d497b` (made on the owner's MacBook) records four
years of real XAU/USD history ingested into the owner's local Postgres. That
is the one authorised real dataset known to exist; it is on the MacBook, not
in this repository. `scripts/strategy_lab_export.py` exports it (§11).

## 3. Architecture

```
strategy_lab/
  vocabulary.py         closed status/class/level vocabularies + legal transitions
  registry/             catalogue (119 entries), sources, queries, TSG crawler
  data/                 bars (Decimal-parsed CSV/Parquet), manifests (fingerprint,
                        provenance), quality audit, DST sessions, splits + holdout
                        ledger, LSE diagnosis
  indicators.py         causal indicators (proved by truncation)
  strategies/           34 registered signal generators (+ pairs, ML, selector)
  engine/               bar simulator (conservative + optimistic bounds), pairs
  regime/               point-in-time, overlapping regime axes
  validation/           §20 metrics, block bootstrap, Holm/BH, deflated Sharpe,
                        pre-registered verdict rules
  ml/                   purged/embargoed CV, models, meta-labelling, selector
  portfolio/            portfolio + prop-firm analysis (downstream of validation)
  orchestration/        experiment specs, SQLite store, parallel scheduler,
                        evidence ledger + research memory, MLflow mirror,
                        plans, priorities, the research loop, config
  reporting.py          dashboard (HTML), daily summary, cumulative findings
  cli.py                python -m aurum_core.strategy_lab <command>
```

Import contracts (both kept): `strategy_lab` imports nothing else in
`aurum_core`; nothing in `aurum_core` imports `strategy_lab`.

## 4. Strategy registry (Phase B)

119 entries: 42 Trading Strategy Guides candidates, 28 labelled research
reconstructions, Raschke A/B, NASDAQ-A, FTSE Monday, the Flow VWAP / options
split (FLOW-A..E), eleven quant branches, the five intraday families, 17
existing-Aurum entries, six controls and the adaptive selector.
`python -m aurum_core.strategy_lab registry` lists them.

**Provenance classes** (directive §3): A exact (none — no source was
verifiable), B partially specified (5), C research reconstruction (28), D
original Aurum hypothesis (23), E blocked by data (5), and **unclassified**
(58): an unread source's rules are unknown, so calling them "partially
specified" would itself be an invented claim.

**Trading Strategy Guides audit: BLOCKED.** On 2026-10-25 the build
session's network policy refused `tradingstrategyguides.com` (shell: CONNECT
403; fetch tool: DNS failure); web search returned no page from the domain.
**Zero pages were read.** Every TSG candidate is therefore `INACCESSIBLE`,
unclassified and not implemented under its own name. Where a concept is
standard (RSI extremes, Bollinger re-entry, three inside up, FVG...), a
`RECON-*` entry implements Aurum's own objective definition, links to the
candidate via `reconstruction_of`, and lists every rule it had to fill in.
`crawl-tsg` performs the audit on a machine that can reach the site:
robots.txt first (fail-closed if unreadable), on-domain, rate-limited,
headings and hashes only (no article text stored in the repository),
provisional classification for human review.

**Duplicates:** 15 groups (e.g. `DG-SILVER-BULLET`: TSG-01, TSG-02,
RECON-SILVER-BULLET; `DG-RANDOM`: TSG-40 "Random Walk Trading" vs BASE-01, a
name collision, not a duplicate). Variants that share a generator (RASCHKE-A,
LAB sweep reversal and I5-D all use `prev_day_level`) are flagged so the
same experiment is never run twice — experiment ids are content-addressed.

## 5. Data readiness (Phase C)

### 5.1 London Strategic Edge — exact findings

1. **The API generation Aurum and `lse-data` 0.14.0 use is retired.** Every
   `/vault/*`, `/iso/*` and `/v1/*` path returns `HTTP 410 Gone` with
   `Deprecation: true` and `Link: <https://londonstrategicedge.com/docs/api>;
   rel="successor-version"`. This is independent of any key: no key can make
   the current adapters work. The new documentation is on a host this
   session cannot reach, and 0.14.0 is the latest SDK on PyPI.
2. **The credential this session's proxy injects is rejected** (`401`) on
   every non-retired path probed. Whether that is the same key that returned
   "api key inactive" is unknowable from here.
3. **A precedence trap that matches "api key inactive":** the `lse` CLI reads
   `LSE_API_KEY` from the environment *before* `~/.lse/config.json`. A key
   regenerated and saved with `lse auth` is silently overridden by an older
   one still exported in `~/.zshrc`. `python -m aurum_core.strategy_lab
   lse-diagnose` reports both sources, whether they differ, which wins, and
   the vendor's answer — without ever printing the key.
4. "api key inactive" itself is a provider-side state (account verification,
   plan, revoked key). Regenerating repeatedly will not change it.

**Blocker:** activation and the new API's documentation are needed from the
provider. The adapters (`marketdata.dataset_vendor_lse`,
`adapters.london_strategic_edge`) must be ported to the successor API once
its documentation is read. Nothing here bypasses provider access controls.

### 5.2 Other sources

The build session's network allows only GitHub, PyPI and the LSE API host;
Coinbase, Kraken, Frankfurter, FRED, Dukascopy, Yahoo, Stooq and the TSG site
were all refused. No data was substituted, invented or taken from a
third-party bundle of unknown provenance.

### 5.3 Gates every dataset passes

Manifest required (no manifest, no load) → SHA-256 fingerprint must match →
`source_origin` must be `real_market` → quality audit must not `FAIL`
(duplicates, non-monotonic or misaligned timestamps, NaN/non-positive prices,
OHLC inconsistency, ask < bid; `WARN` on zero-volume share, tick-volume
semantics, weekend bars, long gaps, extreme moves, futures without a roll
method, non-UTC source timezone, CFD prices, missing licence) → the
strategy's minimum data level must be present (L1 OHLC < L2 bid/ask < L3
trades < L4 depth; L5 options is its own axis). CFD and futures datasets
are different instruments and are never pooled.

## 6. Execution model

Inherited from DOC-11: no fill on the decision bar; stop entries that gap
through fill at the worse open; limits need trade-*through*; targets never
fill better than their price; same-bar stop and target = stop (conservative);
unresolved trades are excluded and counted. Added for research:

- **Book-side triggers**: buys at the ask (mid + half spread), sells at the
  bid; L2 datasets use their own measured spread.
- **Two bounds per trade**: conservative (headline) and optimistic (target
  first), plus a gross (pre-cost) R on the same path. A verdict is refused
  when more than 25% of trades are ambiguous.
- **Fill-bar resolution** (absent from `research.execution`, see §9).
- Time, session-close (DST-correct), signal-driven, ATR-trailing (from
  completed bars only) and partial exits; OCO brackets with same-bar
  ambiguity bounded; a market order does not fill across a gap longer than
  three timeframes (weekends).
- Costs: no defaults (DOC-11 §5). The owner's config declares spread,
  slippage and commission per instrument; every experiment re-runs at 0x
  (diagnostic only), 0.5x, 1x, 1.5x, 2x, 3x and reports the break-even
  multiplier.

## 7. Scientific governance

| Stage | What runs | Can conclude |
|---|---|---|
| Development | Stage-1 entry grid (<= 12 variants) with a default exit; if anything clears the rules, stage-2 exit grid on the best variant; one round of diagnosis-driven follow-ups | FAILED, INCONCLUSIVE, *eligible* |
| Validation | **One** pre-selected candidate per (strategy, instrument), once, on a disjoint window; then cross-family Benjamini-Hochberg | PROMISING, INCONCLUSIVE, FAILED |
| Holdout | Only after `unlock-holdout` by a named human; consumed once | VALIDATED, FAILED |

Rules (`validation/verdict.py`, version `verdict-rules-v1`), all
pre-registered before any real result: >= 30 / 20 / 20 trades; net
expectancy > 0 after costs and >= 0.05R; still positive at 1.5x costs;
block-bootstrap p < 0.05; beats >= 39 matched random-entry controls at
p < 0.05; family BH q < 0.10 over **every** trial counted; no more than 60%
of positive R from one year; ambiguity <= 25%. VALIDATED means the
pre-registered independent requirements were met — not "profitable".

Controls are matched on trade count, long share, median stop distance in ATR
units and New York minute-of-day exposure. A second control keeps the
strategy's own timing and randomises direction. The engineering power test
(§10) shows why: with a strongly persistent series, random entries plus a
trailing stop also make money, so the control correctly refused to credit
the entry rule.

Failure diagnosis → follow-up (directive §14): works gross, fails net →
test a longer holding period (execution, not new entries); one regime bucket
works where the whole does not → the same rule filtered to that
point-in-time regime, as a new counted trial; too few trades → widen to other
datasets, never loosen rules; fails validation → recorded, no
re-optimisation (the window is spent). Follow-ups are one level deep.

## 8. Parallel scheduler

Bounded worker processes (spawn context; default CPUs - 1, capped at 6);
memory and disk floors checked before every dispatch; hard caps on
experiments and wall time; persistent SQLite queue with priorities,
dependencies, leases, bounded retries, crash recovery (RUNNING rows of a dead
session are re-queued), content-addressed deduplication, cancellation (a
`CANCEL` file or `cancel` command), `progress.json` after every completion,
pool rebuild if a worker dies. Workers only compute; every write happens in
one process, so results are bit-identical whatever the worker count (tested:
1 worker vs 2).

## 9. Findings made while building this

| # | Finding | Where | Status |
|---|---|---|---|
| F1 | `/vault` API retired (410); injected credential 401 | LSE | Blocker, §5.1 |
| F2 | `LSE_API_KEY` env var silently overrides `lse auth` key | `lse-data` CLI | Diagnosable with `lse-diagnose` |
| F3 | `research.execution.ExecutionSimulator` never checks stop/target on the fill candle (it `continue`s after filling), so a stop-entry whose own bar reached the stop survives that bar — optimistic, in a module documented as conservative-by-construction | Aurum research + paper path | **Fixed in P836** as `doc-11-v2` (DOC-11 §4.5); v1 kept for replay; mixed-version pooling refused; 12 regression tests |
| F4 | `tests/test_intelligence_feature_view.py::test_feature_view_feature_vector_reassembles_all_entries` asks for `fv-v1` while the engine writes `fv-v4` (bumped in `c6bb8f0`); with `fv-v4` the entry count also differs | Aurum tests | **Fixed in P836**: the test was stale (fv-v1 had 10 entries; fv-v4 has 13) and passed only against old rows left in a shared database. Now bound to the current schema with the exact ordered entry set, plus a superseded-schema test |
| F5 | Two research-runner tests fail `ruff` I001 under ruff 0.17 (the `>=0.7,<1.0` range now resolves there) | Aurum tests | Fixed in a separate commit |
| F6 | `barar_zenin/data/` (`lse.py`, `rates.py`, `sources.py`) was **never committed** in any revision: the `.gitignore` line `data/` matches the package | BARAR-ZENIN | `.gitignore` fixed; the files exist only on the owner's machine |
| F7 | The lab's own look-ahead test could not detect a one-bar peek (it never let a decision happen on the truncated series' last bar) | this module | Fixed; a mutation test now proves a leaky generator is caught |
| F8 | Pairs z-score leaked `(1 - beta_t) log A` (price level) into the spread | this module | Fixed: regression residual with intercept |
| F9 | ML model name differed from its registry key, so a development-selected model could not be rebuilt for validation | this module | Fixed and tested |
| F10 | With fewer than 19 controls no permutation p can reach 0.05; with one calendar year, "one-year concentration" fired trivially | this module | Fixed: 39-control minimum, rule needs >= 2 years |
| F11 | Three generators sized order validity by counting future bars | this module | Fixed: validity from the clock only |
| F12 | *(found in P836)* The simulator released the concurrency slot only for resting orders that later **filled**, so whether a later signal was taken depended on future prices; a limit-entry strategy (RECON-FVG-CE) showed +0.10R gross on a random walk | this module | Fixed: engine v2, pending orders occupy the slot until fill or expiry; future-mutation property test (docs/85 §7, E3) |
| F13 | *(found in P836)* Synthetic bars drew highs/lows as independent wicks beyond open/close, giving resting limits free fills | `synthetic.py` | Fixed: exact continuous Brownian-bridge extremes (docs/85 §7, E1/E2) |
| F14 | *(found in P836)* Matched controls were simulated without the strategy's exit masks, so every signal-exit experiment (RASCHKE-B default plan) raised | `experiment._controls` | Fixed and tested |

None of F7-F13 raised an exception; each produced plausible output — the
BARAR-ZENIN P-05 pattern again.

## 10. Verification

- 143 lab tests: 20 hand-computed engine cases; 58 look-ahead checks
  (every indicator, the regime engine, all 34 generators, plus the mutation
  check); data/provenance/holdout; statistics and verdict rules; registry,
  crawler, LSE redaction; store, ledger tamper detection, crash recovery,
  dedup, budgets, cancellation, parallel = serial, MLflow; ML (purging,
  embargo, NO TRADE, calibration), pairs, portfolio, prop-firm, reporting.
- **Engineering null/power test** (synthetic, never evidence): on a random
  walk every strategy loses roughly its costs *(corrected in P836: false for
  resting limit entries until F12/F13 were fixed — RECON-FVG-CE showed
  +0.12R; docs/85 §7)*; with planted persistence
  momentum is found (dev +0.30R, family q = 0.001), reversal fails, the exit
  grid runs, exactly one validation look is taken, and the control refuses
  to credit an entry rule whose edge came from the exit.
  `python -m aurum_core.strategy_lab selftest` reproduces it.
- `ruff`, `black`, `mypy --strict` clean; 51 import contracts kept.

## 11. Operator guide (MacBook)

```bash
cd AURUM-THE-ZENNIN-
make setup                                  # installs the lab extras too
cd apps/core

# 1. Diagnose the LSE key (never prints it)
.venv/bin/python -m aurum_core.strategy_lab lse-diagnose

# 2. Export the real XAU/USD history already in your local Postgres (make up first)
.venv/bin/python scripts/strategy_lab_export.py --instrument "XAU/USD" --timeframe 5m \
    --start 2022-01-01T00:00:00Z --end 2026-08-09T00:00:00Z \
    --provider london_strategic_edge --source-origin real_market --contract-type spot \
    --licence "LSE account terms" --out ~/Aurum-Research/data/xauusd_5m.csv
#    (repeat for 1m / 1h; any other CSV: `import-csv` writes its manifest)

# 3. Copy docs/examples/strategy_lab_config.example.json, set your own cost
#    assumptions, then:
.venv/bin/python -m aurum_core.strategy_lab run --config ~/Aurum-Research/lab_config.json
.venv/bin/python -m aurum_core.strategy_lab status --state ~/Aurum-Research/lab_state
.venv/bin/python -m aurum_core.strategy_lab report --state ~/Aurum-Research/lab_state
open ~/Aurum-Research/lab_state/reports/dashboard.html

# Stop safely at any time (running work finishes; resume with `run` again)
.venv/bin/python -m aurum_core.strategy_lab cancel --state ~/Aurum-Research/lab_state
```

`unlock-holdout` exists for one decision only you can make; the loop never
calls it.

## 12. Acceptance criteria (directive §29)

| # | Criterion | Status |
|---|---|---|
| 1 | Existing Aurum tests pass | 17,050 pass on `e1ff3f4` (two full runs) with **1 pre-existing failure (F4)**; after P836 (docs/85 §2): **17,106 pass, 0 fail** |
| 2 | All research families registered | Done (119 entries) |
| 3 | Website archive audited | **BLOCKED** (network policy); crawler implemented and tested offline |
| 4 | Source provenance recorded | Done, including failed access attempts |
| 5 | Duplicates identified | Done (15 groups; TSG duplicates provisional until read) |
| 6 | Implementations deterministic | Done (parallel = serial, seeded) |
| 7 | Missing rules never silently invented | Done (unread sources unimplemented; reconstructions list filled rules) |
| 8 | Data-quality checks pass | Implemented and tested; **BLOCKED** for real data in this session |
| 9 | Look-ahead safeguards effective | Done (truncation + mutation tests) |
| 10 | Parallel execution works | Done |
| 11 | Resource budgets enforced | Done |
| 12 | Interrupted experiments resume safely | Done |
| 13 | MLflow records experiments | Done (local SQLite store, mirror of the ledger) |
| 14 | Research memory persists | Done (hash-chained) |
| 15 | Statistical validation reproducible | Done (seeded; recorded) |
| 16 | Execution costs included | Done (owner-declared, sensitivity grid) |
| 17 | Multiple-testing risk addressed | Done (family BH, cross-family BH, deflated Sharpe available) |
| 18 | Holdout governance preserved | Done (one human unlock, consumption recorded) |
| 19 | Reports separate exploration from validation | Done |
| 20 | No live-trading permissions introduced | Done (structural, both import directions) |

**Research results: none.** Not one experiment has run on real market data,
so no strategy has a research status other than UNTESTED or BLOCKED.

## 13. Remaining limitations

- No real data was reachable from the build session; every research
  criterion that depends on data is BLOCKED, not complete.
- Cost assumptions in the example config are placeholders; until the owner
  replaces them with broker-measured numbers, every net figure carries that
  assumption (the sensitivity grid shows how much).
- The Aurum XAU/USD export carries no volume (MarketView serves none), so
  volume-based families (FLOW-A/B, LAB-VOLUME-BREAKOUT) are blocked on it.
- L2-L5 research (order flow, depth, options/gamma, scalping realism) is
  blocked by data level; nothing substitutes OHLC for it.
- NFP and other event studies need a verified calendar dataset.
- The holdout path for pairs and ML experiment kinds is not implemented (they
  stop at validation).
- Lab results are float64 research numbers; nothing promoted from here is
  live-grade until re-implemented through the Decimal pipeline.
- The lab does not yet mirror into `research_registry`; its ledgers are
  self-contained.
- F3 (fill-candle optimism in `research.execution`) was fixed in P836 as
  `doc-11-v2`; see docs/85 §2.

## 14. Continuation checkpoint

Exactly where the next session starts:

1. On the MacBook: `lse-diagnose`; fix any env/config key mismatch; ask the
   provider whether the key is active and for the successor API docs.
2. `make up`, then export XAU/USD 1m/5m/1h with `strategy_lab_export.py`.
3. Write `~/Aurum-Research/lab_config.json` from the example with measured
   costs; `run`; read the dashboard's diagnostic columns before any R.
4. Allow `tradingstrategyguides.com` (or run `crawl-tsg` locally), review the
   inventory, and replace candidate entries' `None` classes with what the
   pages actually say.
5. Port the LSE adapters to the successor API once its docs are read; then
   add GC, ES, NQ, FTSE, EURUSD, GBPUSD and silver datasets.
6. ~~Decide F3 and F4.~~ Done in P836 (docs/85 §2).

## 15. Parameter register — every constant is UNVALIDATED

These set how evidence is gathered and judged; none is a claim about
markets. Changing any verdict rule bumps `VERDICT_RULES_VERSION` (results
record the version they were judged under) and changes experiment ids.

| Constant | Value | Where | Role |
|---|---|---|---|
| Development / validation / holdout split | 60% / 20% / 20% of calendar time, snapped to UTC midnight | `data/splits.py` | Evidence budget per stage; fixed once per instrument |
| Entry gap tolerance | 3 timeframes | `engine/simulator.py` | Market orders do not fill across weekends |
| Trailing-stop ATR period | 14 | `engine/simulator.py` | Volatility trailing exits |
| Cost multipliers | 0, 0.5, 1, 1.5, 2, 3 | `orchestration/experiment.py` | Sensitivity grid; 0 is diagnostic only |
| Minimum trades | 30 dev / 20 validation / 20 holdout | `validation/verdict.py` | Below this: INCONCLUSIVE |
| Economic floor | 0.05R net per trade | `validation/verdict.py` | Inside the cost assumptions' own error |
| Stress cost | 1.5x | `validation/verdict.py` | Edge must survive it |
| Alpha / FDR q | 0.05 / 0.10 | `validation/verdict.py` | Bootstrap, controls / Benjamini-Hochberg |
| Minimum controls | 39 | `validation/verdict.py` | Smallest p attainable = 1/(K+1) = 0.025 |
| Max ambiguous share | 25% | `validation/verdict.py` | Above it, bar data cannot carry a verdict |
| One-year concentration | 60% of positive R (needs >= 2 years) | `validation/verdict.py` | Structural-instability flag |
| Sharpe meaningful | >= 60 active days | `validation/metrics.py` | Otherwise reported as `None` |
| Block length | round(n^(1/3)) | `validation/statistics.py` | Circular block bootstrap |
| Stage-1 variants | <= 12 per (strategy, instrument) | `orchestration/plans.py` | Bounds the search |
| Follow-up bucket | >= 30 trades | `orchestration/loop.py` | Regime-conditioned follow-ups |
| Mechanism priors | 0.2-0.6 per plan | `orchestration/plans.py` | Priority only |
| Priority weights | see `WEIGHTS` | `orchestration/priorities.py` | Ten §26 criteria |
| Regime thresholds | ER(48) >= 0.30 trend; RV(48) percentiles 0.3/0.7; RV(12)/RV(96) 0.7/1.3; lag-1 autocorr(240) < -0.05; jump 6 sigma within 12 bars; spread 1.5x; relative volume 0.5/1.5; cross-market corr(96) < 0.2; transition within 12 bars | `regime/features.py` | Bucket definitions |
| ML | 5 purged folds; 1-day embargo; threshold quantiles 0-0.9; >= 20 taken trades; 200 random filters | `ml/meta.py`, `orchestration/ml_runs.py` | Meta-labelling |
| Selector | ridge l2 = 10; refit every 5 days; >= 60 training days; 1-day embargo | `ml/selector.py` | Adaptive selection |
| Pairs | lookback 500; entry/exit/stop z 2.0/0.5/4.0; max hold 288 bars | `engine/pairs.py` | Spread rules |
| Scheduler | workers = CPUs - 1 (cap 6); 1.5 GB memory floor; 75% memory ceiling; 2 GB disk floor; 30-min experiment timeout; 2 attempts; 3 pool restarts | `orchestration/scheduler.py` | Laptop safety |
| Cost assumptions | owner-declared per instrument | your `lab_config.json` | No defaults (DOC-11 §5) |

Replication and falsification capacity (directive §26) is structural, not
a budget share: every verdict-eligible experiment carries >= 39 matched
controls, and a PROMISING result enqueues frozen-parameter replications on
every other matching dataset at the highest priority.
