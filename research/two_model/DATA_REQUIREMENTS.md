# Data Requirements and Availability (verified 2026-11-08)

All availability statements below come from live, authenticated calls made this session to LSE Data 3.0
(`download.londonstrategicedge.com/v3`: `/usage`, `/markets`, `/tables`, `/pairs`, `/preview`, `/estimate`) and the
legacy `/vault` API. Authentication is proxy-injected; no key was read or logged.

## 1. What the account can use

Plan **`free`** (LSE Data 3.0): 60 calls/min, 12.5 GiB/week, 12.5M rows/day, 2.5M rows/export, one download at a time,
50 Mbit/s. CME Globex and Nasdaq TotalView are **not** in the plan.

| Dataset | Granularity | Coverage | Fields | Used for |
|---|---|---|---|---|
| `futures/NASDAQ100` (continuous NQ) | 1m candles (also 1s–1mo) | 2017-04-02 → 2026-11-06 | time (UTC), O/H/L/C, volume, trade count | **Both models — primary dataset** (3,363,947 bars; vendor SHA-256 verified) |
| `futures/NASDAQ100` tick slice | trade prints | same | time (ns), price, size, `kind` — **no aggressor side, no bid/ask** | volume-at-price validation (Phase 8) |
| `futures/MICRONASDAQ100` | 1m / tick | 2019-05 → 2026-11 | as above | MNQ sizing cross-check (not yet pulled) |
| `us_stocks/QQQ` | 1m / tick trades | 2003 → 2026-11 | trades only, no quotes | NQ↔QQQ level mapping (not yet pulled) |
| `us_options` (OPRA) | trades, candles, Greeks per traded minute | **2025-10 → 2026-11 only** | price, size, venue, IV, Greeks — **no open interest** | options-level proxy (deferred) |

Continuous-series caveats (measured, see EXECUTION_VALIDATION.md §1): unadjusted; contract switches appear as
~1% gaps at the 18:00 ET reopen, usually from the day before the roll Thursday to expiry week; the roll method is not
documented by the vendor. Some sessions have missing minutes or multi-day outages (e.g., 2022-06-19/21, 2026-10-09/12).

## 2. Blocked experiments: exact missing data

| Experiment | Missing dataset | Required granularity | Why it cannot proceed | Source that has it |
|---|---|---|---|---|
| A5, B-C options gamma/positioning | Point-in-time **open interest by strike/expiry** for QQQ (and ideally NDX/SPX), daily, for 2017→2026 | daily OI snapshot taken before 09:30 ET, per contract | GEX/positioning requires OI × gamma; OPRA trades give volume, not OI. Even the volume proxy exists only from 2025-10 (≈13 months, ~270 sessions). | OCC/OPRA OI history vendors; not in LSE free or paid tiers seen |
| B-D absorption | CME NQ **Level 3 order events** + **trades with aggressor side**, synchronised | per event, nanosecond timestamps | Absorption = executed aggressive volume at a price while displayed resting size is not depleted; requires both the book and the prints. OHLC candles cannot measure it and are not used as a proxy. | LSE `cme` market (orders from 2026-02, trades from 2014-06, quotes) — **CME Group Lite plan required** |
| B-D order-flow imbalance | Trades with **aggressor side** or synchronised **best bid/ask** | per trade | Tick-rule signing of `price,size` prints is possible but is an inference; it is not used for a decision-grade result. | LSE `cme` trades/quotes (paid) |
| B-D liquidity replenishment | L3 add/cancel/modify events at the level | per event | Needs order-level history. | LSE `cme` orders (paid; only ~9 months of history) |
| Execution realism (spread) | Historical NQ best bid/ask | per quote | Without it, spread and impact are a modelled 1-tick allowance; all cost results are PROVISIONAL. | LSE `cme` quotes (paid) |
| P1 verified prop-firm rules | Current official rule/fee pages of named firms | current documents | The firm hosts (e.g., help.topstep.com, intercom.help) are outside this environment's network allowlist; search-engine snippets were third-party and mutually inconsistent. | Firm websites — add hosts to the environment allowlist |

## 3. Sample-size notes for the paid feeds

* CME L3 orders exist only from 2026-02 (~190 sessions). Even if purchased, the absorption filter would have ~1/5
  of the history of the price-structure tests and no untouched multi-year holdout. Treat any result as exploratory.
* NQZ6 October 2026: 10.4M trades (≈0.65 GB CSV), 551M L3 order events (≈46 GB CSV) — a month of L3 is feasible on a
  paid plan (500 Mbit/s), years are not needed and not available.
