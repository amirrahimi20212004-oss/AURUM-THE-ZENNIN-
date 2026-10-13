# Data needed: MNQ session fair-price research

This lists the data required to run `RESEARCH_PROTOCOL.md` v1.0. Nothing here has been obtained. Vendor product names and pricing change, so confirm them on the vendor's own site before buying anything. That is a decision for you, not for this research.

## 1. Instrument and contract method

- **Instruments:**
  - CME **MNQ** (Micro E-mini Nasdaq-100) individual quarterly contracts (H/M/U/Z), from the May 2019 launch to the present;
  - CME **NQ** (E-mini Nasdaq-100) individual quarterly contracts, from 2015-01-01 if possible. Two uses: (a) the optional early check, and (b) an MNQ-vs-NQ consistency check over overlapping dates.
- **Per-contract data, not a pre-stitched series.** We need each contract's own bars, labelled with its contract code (e.g. `MNQZ4`), so the protocol's own roll can be applied:
  - fixed rule: switch 8 calendar days before last trade, plus a volume-based sensitivity run;
  - unadjusted prices.
- A vendor "continuous" symbol is acceptable only if the vendor documents the roll rule **and** each bar identifies the underlying contract. An example is Databento continuous symbology such as `MNQ.v.0` (volume-ranked) or `MNQ.c.0` (calendar), which resolves to instrument IDs.
- Back-adjusted (Panama or ratio) series are **not** acceptable for P&L. They may be used only for charts.

## 2. Timeframe and history

| Requirement | Minimum | Preferred |
|---|---|---|
| Bar size | 1 minute | 1 minute **plus** 1-second bars or trades (see §4) |
| MNQ history | 2019-06-01 → at least 2026-06-30 | to the latest complete month |
| NQ history | — | 2015-01-01 → present |
| Sessions | full Globex day (Sunday–Friday, 18:00–17:00 ET) | same |

The protocol uses only 09:30–16:00 ET, but full-day bars are needed for:
- `V` warm-up checks;
- clock and DST verification against the 17:00 ET break;
- early-close detection.

## 3. Session and timezone handling

- Timestamps must be **UTC with documented bar labelling** (bar *start* time preferred) at **nanosecond or second precision**.
- We convert to `America/New_York` with the IANA tz database. That conversion is tested on known DST transition weeks: the 09:30 bar must show the opening volume spike, and the 17:00–18:00 ET halt must be visible.
- Early closes (e.g. the day after Thanksgiving, Christmas Eve) and holidays must be identifiable. Sessions with an early close are excluded by the protocol.

## 4. Are minute bars sufficient?

**1-minute OHLCV is sufficient for the frozen baseline (B0).** It always assumes the stop was hit first when a bar touches both levels (protocol §4.5). That makes it conservative but valid.

**Trades or 1-second bars are needed to:**
- resolve ambiguous bars, as a separate experiment. For example, if `V` were 300 points (a hypothetical figure, not measured), `S = 0.08·V` would be 24 points (96 ticks). Many 1-minute bars would then not straddle both levels, but high-volatility bars could.
- run the tight-stop and high-frequency variants (V05, V10, V14) without the bar ambiguity dominating the result.

**Top-of-book quotes** (Databento `mbp-1`/`tbbo`, or equivalent best bid/ask with sizes) are needed to **measure** spread and slippage instead of assuming it. Until then, protocol §6 costs are labelled assumptions.

## 5. Expected fields

| Field | Type | Notes |
|---|---|---|
| `ts_event` | UTC timestamp (ns or s) | bar start |
| `symbol` / `instrument_id` | text / int | contract-level (e.g. `MNQZ4`) |
| `open`, `high`, `low`, `close` | decimal, in index points | unadjusted, tick 0.25 |
| `volume` | integer contracts | **real exchange volume**; required for FP-C and the volume roll |
| *(preferred)* trades: `ts_event`, `price`, `size`, `side` | | for bar-order resolution |
| *(preferred)* top of book: `bid_px`, `ask_px`, `bid_sz`, `ask_sz` | | for slippage measurement |
| Contract metadata | | expiration / last trade date per contract |

Store files outside the repository. Record each file's sha256 and source in `DATA_AUDIT.md`. Raw licensed data must not be committed.

## 6. Data checks to run on receipt (before any backtest)

1. Count missing 1-minute bars per RTH session, and list sessions with more than 5 missing.
2. Check for duplicate or out-of-order timestamps.
3. Check OHLC consistency (`low ≤ open, close ≤ high`) and the tick-grid multiple of 0.25.
4. Verify DST: the 09:30 ET bar volume spike, and the 17:00–18:00 ET halt, in March/November transition weeks for each year.
5. Check that roll dates match the rule, and report the price gap at each roll.
6. Compare MNQ with NQ for overlapping dates: correlation of 1-minute returns, and the median absolute close difference in ticks.
7. Summarise coverage by period (train, validation, holdout) against protocol §8.

## 7. Lawful ways to obtain it

Options are in rough order of fit. Check each vendor's current licence: most allow personal research but forbid redistribution, so the raw files must not be committed.

1. **Databento: CME Globex MDP 3.0 dataset (`GLBX.MDP3`).**
   - Schemas: `ohlcv-1m`, `ohlcv-1s`, `trades`, `tbbo`/`mbp-1`, `definition`.
   - Continuous symbology resolves to contract IDs.
   - Usage-based pricing, with sign-up credits stated by the vendor.
   - Fits every requirement above. Needs an account and an API key, which you would create and supply; this research will not create accounts.
2. **CME Group DataMine:** official CME historical data (market depth, top of book, end of day). Authoritative; paid.
3. **Your own futures broker or platform history:** e.g. Rithmic-, CQG- or Tradovate-based platforms. Allowed only if their terms permit export for personal analysis. Coverage is often limited to recent years.
4. **Other commercial vendors** offering CME futures minute data with contract-level files (e.g. Kibot, FirstRate Data, Portara/CQG). Check that they provide **unadjusted contract-level** data and a licence for personal research.

**Not acceptable:**
- Yahoo `NQ=F` (about 30 days of 1-minute history, no contract identity, terms restrict automated use);
- HistData, Dukascopy, FTMO or any CFD feed;
- TradingView exports;
- synthetic or "reconstructed" bars.

## 8. What cannot be tested without it

- Every signal, entry, exit and P&L figure in the protocol, so whether any edge exists at all.
- Real MNQ volume, so FP-C (VWAP) and the volume-based roll.
- Spread, slippage and fill quality. Even with minute bars, costs remain assumptions until top-of-book or trades are available.
- Intraday adverse excursion per day, needed for the prop-firm model's intraday drawdown rules.
- Whether frequency (H3) adds edge or only correlated drawdown.
- Any prop-firm fit. `PROP_FIRM_FIT.md` is created only after a PASS.

## 9. Once data is available

1. Supply the files, or an API key set in the shell (never committed).
2. I write `DATA_AUDIT.md` §1–3 from the actual files and run the §6 checks.
3. If the coverage supports protocol §8, I write `backtest_mnq_session_strategy.py` exactly to the frozen protocol. I can also write it beforehand and test it on hand-built toy bars only.
4. I then produce `trade_log.csv`, `daily_pnl.csv` and `performance_report.md`. The holdout is unlocked only after `selection.json` is written.

## 10. Exact files to supply (input contract of `backtest_mnq_session_strategy.py`)

Put three files in one folder **outside the repository**, for example `~/aurum-data/mnq/`.

**1. Bars: `mnq_nq_ohlcv_1m.csv`** (several files are allowed, each listed in the manifest)

- CME Globex 1-minute OHLCV for **every outright MNQ quarterly contract** from 2019-05-06 to the latest complete month, at least 2026-06-30.
- Optionally, every **NQ** quarterly contract from 2015-01-01 to 2019-06-30 (early check only).
- One row per contract per minute.
- **Header exactly includes:** `ts_event,symbol,open,high,low,close,volume`.
  - Extra Databento columns (`rtype,publisher_id,instrument_id`) are fine.
  - Columns named bid, ask or spread are rejected.
- `ts_event`: bar start, UTC, either ISO 8601 with `Z` (e.g. `2024-07-01T13:30:00Z`) or integer nanoseconds since epoch.
- `symbol`: the raw contract code, e.g. `MNQZ4` or `NQM9`. Continuous tickers (`MNQ.v.0`, `NQ=F`), cash-index symbols and CFD names are rejected. Calendar-spread rows (`MNQZ4-MNQH5`) are skipped and counted.
- Prices: unadjusted, either decimal (e.g. `19875.25`) or Databento fixed-point integers (×1e9). Real exchange volume.
- Databento example: dataset `GLBX.MDP3`, schema `ohlcv-1m`, symbols `MNQ.FUT` (and `NQ.FUT`) with `stype_in=parent`, CSV encoding, with symbols mapped to raw contract codes.

**2. Definitions: `mnq_nq_definitions.csv`**

- Header `symbol,last_trade_date` with dates as `YYYY-MM-DD`, or `symbol,expiration` with a UTC timestamp. One row per contract.
- From Databento's `definition` schema, or CME contract specifications. If a contract is missing, the third Friday of its month is used.

**3. Manifest: `data_manifest.json`**

```json
{
  "source": "databento:GLBX.MDP3",
  "venue": "CME Globex",
  "schema": "ohlcv-1m",
  "price_format": "decimal",
  "license_note": "Databento licence: personal research, no redistribution",
  "obtained_on": "YYYY-MM-DD",
  "bars": [{"path": "mnq_nq_ohlcv_1m.csv", "sha256": "<sha256 of the file>"}],
  "definitions": {"path": "mnq_nq_definitions.csv", "sha256": "<sha256 of the file>"}
}
```

- Accepted `source` values: `databento:GLBX.MDP3`, `cme:datamine`, `broker-export:CME-Globex`.
- Compute each sha256 with `shasum -a 256 <file>` on macOS.

**Then run**, without committing any data:

```bash
python3 docs/evidence/mnq-edge-research/backtest_mnq_session_strategy.py audit --manifest ~/aurum-data/mnq/data_manifest.json
python3 docs/evidence/mnq-edge-research/backtest_mnq_session_strategy.py run   --manifest ~/aurum-data/mnq/data_manifest.json
# only after reviewing train/validation and selection.json:
python3 docs/evidence/mnq-edge-research/backtest_mnq_session_strategy.py run   --manifest ~/aurum-data/mnq/data_manifest.json --unlock-holdout
```
