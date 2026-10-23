# AREE C3 — Preregistration (DRAFT FOR REVIEW): Gold Failed Breakout, DOC-24 canonical

**Status: DRAFT, not frozen.** It **cannot** be frozen until the owner
decides the three specification gaps in §4. DOC-24 is incomplete on
points that matter for an intraday, governance-constrained test, and the
owner instructed AREE not to invent a replacement. After those decisions
it is frozen (sha pinned in a `c3_run.py` to be written), reviewed, and
only then may run.

**Evidence status: EXPLORATORY** on 2016–2022, which X06 already SEEN.
Confirmation is possible only on the proposed reserve 2009–2015
(owner unlock) or on forward data.

## 1. Recovered specification: nothing invented

| element | source | value |
|---|---|---|
| Strategy | `main:docs/24-strategy-failed-breakout.md`, spec v0.1.0-PROPOSED (§16 unsigned) | gold failed breakout: sweep beyond a reference level → close back inside → retest → structural trigger |
| Canonical implementation | `apps/core/src/aurum_core/strategies/failed_breakout/` (`STRATEGY_VERSION = "0.1.0-research"`, Milestone 6), imported read-only at `a4cb5b1`; **never modified by AREE** | as written in DOC-24 §5–§9, including open items |
| Reference levels | D-01 previous UTC day high/low; D-02 most recent completed **London (08:00–16:30 London)** or **New York (08:00–17:00 ET)** session high/low (`intelligence.sessions`); D-03 prior confirmed swing (k = 3) | tie-break: most recently established, then previous-day > session > swing (OD-3 proposed default) |
| Sweep | SW-01 begins at the first close-confirmed candle with high > R; extreme X | — |
| Sweep magnitude | SW-02 X − R ≥ 0.15 × ATR(14); SW-03 X − R ≤ 1.5 × ATR | defaults FP-1203/1204 |
| Time outside the level | SW-04 rejection within 6 five-minute candles, else "accepted" | FP-1205 |
| Re-entry | RJ-01 first close ≤ R | — |
| Retest | RT-01 within 12 candles, low ≤ R + 0.20 × ATR, high not above X | FP-1206/1207 |
| Trigger | TR-01 close < retest-candle low and < R; expiry 6 candles | FP-1213 |
| Regime gate | R-01: only `balanced_range` or `compression` (15m), from `intelligence.RegimeEngine` v1 (DOC-10 0.2.0 **research-default thresholds**; M68 descriptive validation) | the regime engine is canonical. Its thresholds are unvalidated, and that is recorded |
| Volatility floor | C-05 `atr_floor` = 0. OD-2 is open; the code's honest "never filters" placeholder | not resolved by AREE |
| Entry | E-01 market at the trigger close + 0.10 × ATR in the trade direction (OD-1 open) | FP-1209 |
| Stop | S-01 X + 0.15 × ATR (short; mirrored for longs) | FP-1210 |
| Target | T-01 1.5R (`min_rr` 1.5); no management (M-01) | FP-1211/1212 |
| Duplicates and attempts | DUP-01; ATT-01 max 2 attempts per level | FP-1214 |
| Spread, news, risk | **not part of the strategy** (DOC-24 §12). Spread enters only as the cost model (§6) | — |

## 2. Hypotheses: bounded

| id | hypothesis | role |
|---|---|---|
| **H-C3-1** | The canonical rule, under the governance constraints of §4, has net expectancy > 0 R per trade | primary (Holm k = 2) |
| **H-C3-2** | The same rule with the scope-conformant intraday exit (§4 G1) has net expectancy > 0 R | primary (Holm k = 2) |

**The owner's research dimensions are pre-specified descriptive
breakdowns.** They are not filters, they are not optimised, and no
conditional policy is formed from them in C3:
- level kind (previous-day / London session / NY session / swing);
- sweep magnitude (X−R)/ATR, in terciles within the SW-02..03 band;
- time outside the level (bars to rejection);
- re-entry speed (bars rejection → retest);
- ATR percentile (trailing 250 sessions);
- session of the trigger and hour;
- the spread regime (session-based, from M90/P831);
- holding time;
- stop-exit gap-through magnitude (slippage behaviour);
- the regime label.

Any conditional policy would be a later, separate preregistration (MP-5),
limited to ≤ 3 monotone tests chosen from these breakdowns *before*
looking at their outcomes in validation.

**Robustness** (reported, not selected): one-at-a-time endpoints of
DOC-24 §11 for four parameters:
- `min_sweep_atr` 0.05 / 0.40;
- `max_sweep_atr` 0.8 / 3.0;
- `sweep_timeout` 3 / 12;
- `retest_window` 6 / 24.

That is 8 cells. The plateau rule: ≥ 2/3 of cells share the primary's
sign. **No cell may replace the defaults.**

## 3. Partitions and exposure (`12`, `13`, `c3_guard.py`)

| partition | dates | status | use |
|---|---|---|---|
| DISCOVERY | 2016-01-01 → 2019-12-31 | SEEN (X06 ORB, all-day XAU/GC outcomes) | estimate; exploratory |
| VALIDATION | 2020-01-01 → 2022-12-31 | SEEN (X06; X01 2021–22) | one read; exploratory |
| CONFIRMATION | 2009-01-01 → 2015-12-31 | **proposed reserve R02.** Unread intraday in the committed record (caveat X00); daily XAU seen (X03, weak) | **refused by `c3_guard.check_partition` until an owner unlock** |
| — | 2023-01 → 2026-09 | refused by `lse.guard` (global) | — |
| FORWARD | ≥ 2026-10-01 | FORWARD | monitoring |

`aree_data.fetch(..., family_floor=2016)` never downloads 2009–2015 for C3
(tested).

## 4. Specification gaps: owner decisions required before freezing

| id | gap | why it matters | AREE proposal (not adopted until approved) |
|---|---|---|---|
| **G1** | DOC-24 has **no time exit**: M-01 means no management; exits are stop or target only | Positions can be held overnight and over the daily break, which conflicts with the intraday scope | Report the canonical rule (H-C3-1) **and** one scope variant (H-C3-2): **flat at 16:55 ET**, before the CME and FTMO daily break. A single fixed time, not tuned. Report the share of canonical trades that would cross 17:00 ET |
| **G2** | The protected FX-fix window (owner Decision 1) is not part of DOC-24 | Governance requires signals and trades to exclude it | **Mandatory for both hypotheses.** (a) 5m candles overlapping 15:30–16:30 London are withheld from **every** signal input (levels, ATR, regime features, swing detection). The canonical code sees a data gap and handles it canonically (no special-casing). (b) No trigger is evaluated inside the window. (c) Any open position is closed at 15:30 London (`c3_guard.must_be_flat_by`). Tested in both DST regimes. **This exclusion is not a proof of independence from PEI-Q1**: gold co-moves with USD, and PEI-Q1's use of gold is unknown |
| **G3** | Fill semantics are external (E-01 depends on B-09) | The entry price and stop fills need a definite rule | Entry price = trigger close ± 0.10 ATR (the spec), timestamped at the trigger close. Stop and target resolved on later 5m bars, stop-first on ambiguous bars, gap-through stop fills at the bar open (P911/P912 conventions). Costs per §6 on top |

**Harness gap** (engineering, not spec). The canonical replay path,
`research.backtest.run_backtest`, runs the live coordinator against a
certified dataset in Postgres, and this container has neither.

**Proposal:**
- **Route R2:** an in-memory `MarketViewLike` / `FeatureViewLike`
  adapter that feeds the unchanged `FailedBreakoutStrategy.evaluate` and
  the unchanged `RegimeEngine.classify` with intelligence-module features.
- **Acceptance before any real-data run:**
  - (i) it reproduces every outcome in
    `tests/test_strategies_failed_breakout_strategy.py` and
    `_rules.py` fixtures;
  - (ii) it reproduces `run_backtest` on the committed fixture
    `tests/support/fixtures/marketdata/XAUUSD_1m.csv` wherever Postgres
    is available (CI);
  - (iii) a poison-the-future test: every trade's signal is identical
    when all candles after its trigger close are overwritten.

## 5. Statistics

- **Unit:** the trade, in R (|entry − stop|). Clustered by trading date
  (London date). Month-block bootstrap CI.
- **Primary:** one-sided t of the mean net R (base cost) in VALIDATION,
  with **Holm over H-C3-1 and H-C3-2**. DISCOVERY is read first, and its
  estimate is reported, not gated.
- **Controls:**
  - (a) **Random direction:** the same trades with direction mirrored
    about the entry bar's open, 1,000 draws.
  - (b) **Stale levels:** the same rule with every reference level taken
    from 5 London days earlier, so there is no live structure.

  The real rule must beat both at p < 0.05.
- **Multiple testing, research-wide:** disclosed, not absorbed. Gold was
  part of X06 (P818 9,450 cells, P834 236 cells, which reported a gold
  ORB cell at t 2.69) and of X01 (≈ 1,020 cells).
- **Power:** the trade count is unknown before running, so MDE is stated
  as a function of it. Per-trade SD ≈ 1.25 R for a 1.5R-target, 1R-stop
  rule (outcomes about −1 and +1.5 R). MDE (80%, one-sided α = 0.025
  Holm step) ≈ 2.80 × 1.25 / √n_eff:

  | n_eff | 100 | 300 | 1,000 | 3,000 |
  |---|---|---|---|---|
  | MDE (R) | 0.35 | 0.20 | 0.11 | 0.064 |

  If VALIDATION yields fewer than about 300 trades, C3 can only detect
  effects ≥ 0.2 R. It is then labelled underpowered, never "no effect".
- **Fixed effect target (MP-6, cost-independent): +0.10 R per trade
  gross.**

## 6. Execution-cost model (all labelled)

| component | value | status |
|---|---|---|
| XAU/USD effective spread, NY morning | 0.27 bp (10:00–11:00 ET); 0.55 bp (09:30–09:35) | MEASURED, P831, 1-second lab, 2025-09 → 2026-09 |
| GC.F effective spread | 0.49 bp | MEASURED, P831 |
| Spread in Asia, London, overnight | — | **UNMEASURED.** M90 shows quoted spreads are bimodal by session. Scenarios: NY value ×1 (base), ×3 (conservative), ×6 (stress) outside NY hours |
| FTMO XAUUSD commission | 0.28 bp round trip | PUBLISHED, P910 |
| Stop slippage | 0 / 0.5 / 2 bp extra on stop fills | ASSUMED scenarios |
| Swap | 0 intraday (H-C3-2). Applies to H-C3-1 trades held past 17:00 ET: long −5.49%/yr, short −0.37%/yr | PUBLISHED, P910 |

Break-even cost is reported in bp. All results are shown in R and in bp.

## 7. Prop-rule feasibility (descriptive)

- **FTMO:** XAUUSD available, leverage 1:50, intraday allowed. The
  2-minute news restriction applies only on Standard funded and Instant
  accounts. H-C3-2 respects the daily break.
- **Futures firms:** GC/MGC intraday, flat by the firm's cut-off; the
  16:55 ET exit satisfies typical rules.
- **Frequency:** unknown until run. The structure suggests several
  setups a week at most. No pass probability is computed without a
  validated edge.

## 8. Data requirements before any run

1. `c3_provenance.json`: coverage, clock, gaps, mask fraction, for
   XAU/USD and GC.F 5m, 2016–2022.
2. The vendor price type of XAU/USD candles (bid / mid / last) is
   **unknown**. Costs treat it as mid plus half the spread each side.
   This stays an open data item.
3. ATR and the regime run on the vendor 5m and 15m series. The
   intelligence-module feature definitions are used unchanged.
4. The harness acceptance tests (§4).

## 8a. Provenance findings (`c3_provenance.json`, 2016–2022; no signals or outcomes)

| check | XAU/USD 5m | GC.F 5m |
|---|---|---|
| Rows / span | 495,796; 2016-01-01 → 2022-12-30 | 466,029; from 2016-05-01 |
| Duplicates, OHLC violations, off-grid timestamps | 0, 0, 0 | 0, 0, 0 |
| Weekly closure | Fri 22:00 → Sun 22:00 UTC, with no bars inside (as expected) | same |
| Gaps > 60 min | 1,807 (daily breaks and weekends) | 1,739 |
| 10–15 minute holes | 285 | 3,393 (no-trade bars in thin hours) |
| Clock vs the other series | **lag 0 in 210 / 210** sampled weeks | — |
| Level check XAU/GC (median, p1, p99) | 0.999, 0.990, 1.001: consistent with spot vs front future | — |
| Bars removed by the FX-fix mask | 4.4% | 4.4% |

**Still open:** the XAU/USD candle price type (bid / mid / last).

## 9. Exact safe next step

1. **The owner decides G1–G3** (and approves or amends the R02 reserve
   and the harness route).
2. AREE builds the R2 adapter, its acceptance tests, `c3_run.py` (audit,
   and run gated on `AREE_C3_APPROVED`) and `c3_power.py`.
3. AREE freezes this document, then submits it for review.
4. **No historical outcome is computed before the owner's run approval.**
