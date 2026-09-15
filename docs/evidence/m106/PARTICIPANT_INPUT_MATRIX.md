# M106 — Participant Intelligence Input Matrix

**Date:** 2026-09-15
**Published artifact:** https://claude.ai/artifact/1cnbz8yCXe9MyzVxffUDQr
**Rule applied:** a participant behaviour may be supported only by an input
that was *verified by a successful call*. Anything resting on inference about
who traded is marked unobservable and stays that way.

## The matrix

| Participant behaviour | Verified input | Source | What it actually measures | Status |
|---|---|---|---|---|
| **Dealer behaviour** | Options flow with full Greeks | `options_flow` (230.8M rows) | Net `gamma` and `delta` exposure implied by traded contracts, aggregated by strike and expiry. Dealers are the residual counterparty to customer flow, so aggregate customer positioning constrains dealer inventory. | **SUPPORTED — measurable** |
| **Dealer behaviour (intraday)** | 1-minute options flow | `options_flow_1m` (255.7M rows) | Same, at minute resolution, 256 days of history | **SUPPORTED — measurable** |
| **Positioning / crowding** | CFTC Commitments of Traders | `cot` (34,307 rows) | `noncomm_long/short` vs `comm_long/short` vs `nonrept`, weekly, 52 instruments mapped to tradable symbols | **SUPPORTED — but already tested and failed (M86)** |
| **Positioning (FX)** | Forward points, swap spreads | `fx_derivatives` (2.2M rows, 63 series) | The cost of carrying a position, which moves with aggregate demand to hold it | **SUPPORTED — untested** |
| **Insider behaviour** | Insider transactions | `insider_trades` (13.1M rows since 2003) | Filed transactions by corporate officers. An *identified* counterparty class — the only one in the whole vendor surface. | **SUPPORTED — untested** |
| **Risk-on / risk-off** | Credit spreads, sovereign curves | `credit_indices` (5.2M), `sovereign_yields` (11.1M) | Cross-asset repricing of risk. Not a participant, but the state participants respond to. | **SUPPORTED — untested** |
| **Institutional behaviour** | — | — | No source identifies an institution. COT classifies *reporting obligations*, not participant type, and the distinction matters: a commercial is an entity above a reporting threshold, not a hedger by nature. | **UNOBSERVABLE as stated** |
| **Retail behaviour** | — | — | No data source identifies a counterparty as retail. | **UNOBSERVABLE** |
| **Liquidity conditions** | — | — | Requires resting depth. No `/depth` or `/book` endpoint exists. Sub-second candles give *realised* range, which is the consequence of liquidity, not a measure of it. | **UNOBSERVABLE** |
| **Aggressor flow (underlying)** | — | — | Requires per-trade maker/taker side. No `/trades` or `/ticks` endpoint exists. Confirmed again in this audit. | **UNOBSERVABLE** |

## What changed from M103, and what did not

M103 marked *all six* participant behaviours unobservable. Five of those
verdicts rested on the absence of a trades or depth endpoint, which this
audit confirms. But three behaviours have inputs that do not require either:

- **Options flow** is trade-level data with Greeks. It does not identify the
  counterparty, and it is not a substitute for the underlying's tape — but
  net gamma and delta exposure are computable observations, not inferences.
- **COT** is filed positioning by reporting category. Already tested.
- **Insider trades** are filed transactions by a named class of participant.

**The distinction that survives.** These sources say *what was traded* and,
for insiders, *by which class*. None says who was the aggressor on any given
trade in the underlying. "Dealer positioning" here means an exposure
computed from observed options positions, never a claim about a dealer's
intent — and the register's naming rule applies: a condition is named for
what it measures, not for what it is supposed to predict.

## The one honest caveat on options

`options_flow` carries 230.8M rows but only **81 days** of history;
`options_flow_1m` has 256 days. Both are rich and both are short. A study at
a 5-day horizon on 81 days of history has roughly 16 non-overlapping windows
per underlying — and M104 established that certifying anything against a
family-wide bar needs far more than that.

**So options rank sixth and eighth on the priority queue, not first.** The
depth of the data is not the same thing as the length of the record, and the
register scores them separately for exactly this reason.
