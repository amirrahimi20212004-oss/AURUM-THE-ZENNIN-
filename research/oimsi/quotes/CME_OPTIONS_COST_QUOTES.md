# CME Options Historical Data: Indicative Cost Quotes (AR-7)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner decision AR-7: "APPROVED FOR COST QUOTES ONLY" |
| What was done | Databento `metadata.get_cost` and `metadata.get_billable_size` calls (free metadata endpoints; existing proxy-injected access). Two public web searches for other providers. **No purchase, no download, no paid dataset accessed.** Cost £0 |
| Raw quote output | `research/oimsi/quotes/cme_options_quotes_2026-11-20.json` |
| Period quoted | 2013-01-01 → 2022-01-01 (end exclusive; **the protected period is excluded**) |

## 1. Databento (GLBX.MDP3: CME Globex MDP 3.0)

**Symbols** (parent symbology):

| Product | Parent symbols |
|---|---|
| E-mini Nasdaq-100 options | NQ, QNE, QN1–QN5 (Friday weeklies), Q1A–Q5A (Monday), Q1C–Q5C (Wednesday) |
| E-mini S&P 500 options | ES, EW, EW1–EW4, E1A–E5A, E1C–E5C |

Roots without listings in a period contribute nothing.

| Schema | Content | NQ options, 2013–2021 | ES options, 2013–2021 | Billable size (NQ / ES) |
|---|---|---|---|---|
| `definition` | Contract specs, strikes, expiries | $26.08 | $53.25 | 16.5 GB / 33.6 GB |
| `statistics` | **Open interest**, settlement prices, cleared volume (venue-published) | $111.82 | $105.02 | 120 GB / 113 GB |
| `ohlcv-1d` | Daily OHLCV per option | $11.53 | $73.94 | 0.07 GB / 0.42 GB |
| `trades` | Every trade with **aggressor side** | $4.78 | $88.31 | 0.18 GB / 3.4 GB |
| `bbo-1m` | Full-chain best bid / offer, 1-minute | **$16,427.75** | **$24,650.08** | 980 GB / 1,470 GB |

**Data characteristics:**

| Item | Detail |
|---|---|
| Coverage | CME options on futures, from 2010-06 (repository audit `research/volatility_edge/options_data_audit.json`) |
| Intraday granularity | Trades: per event (ns). Quotes: bbo-1m / bbo-1s from 2010; cbbo-1m from 2017-05; MBO from 2017-05 |
| Open interest | Yes (`statistics`, official CME values). Per Databento docs, cleared volume and OI publish on the next UTC date (Friday → Sunday). Preliminary vs final timing must be checked per stat record (`ts_recv`) |
| Greeks / IV | **Not provided.** Must be computed in-house (Black-76) from quotes or settlement prices |
| Timestamp quality | `ts_event` (exchange) and `ts_recv` (capture, ns) on every record. Point-in-time reconstruction is possible from `ts_recv` |

### Study-level cost scenarios (estimates from the quotes above)

| Scenario | Content | Estimated cost |
|---|---|---|
| **A. Daily (EOD) study** | definition + statistics + ohlcv-1d. Walls and GEX from the prior-day settlement IV and OI | NQ $149.43 + ES $232.20 = **$381.63** |
| **B. A + trades** | Adds flow-based dealer-sign inference (S-F) | **$474.72** |
| **C. Full intraday chain** | A + full bbo-1m | **≈ $41,460**: prohibitive |
| **D. Near-money intraday subset** | A + bbo-1m for near-the-money instruments only | **Not quotable now.** A subset needs instrument IDs from the definitions, which would have to be bought first. The repository's earlier narrow quotes (≈ $0.03–0.09 per day per root, `options_data_audit.json`) suggest ≈ **$400–1,200** extra [estimate, unverified] |

**Prices change.** These are 2026-11-20 indicative quotes and must be re-quoted immediately before any approved
purchase (GR-15).

## 2. Other providers (public information only; no quote obtained)

| Provider | Product | Coverage / content (per public pages) | Greeks / IV | OI | Price |
|---|---|---|---|---|---|
| CME Group (DataMine) | EOD settlement files; "Options Analytics: Greeks and Implied Volatility" (historical and real-time); EOD IV curves for E-mini Nasdaq-100 | CME products | **Yes** (CME-calculated) | Yes (settlement files; preliminary at the end of the trade date, final the next morning when OI is adjusted) | **Not published; quote from CME required** |
| OptionMetrics | IvyDB Futures (v3) | 100+ liquid futures options (CME, ICE, Eurex), US from 2005. E-mini Nasdaq coverage not confirmed | **Yes** (IV, Greeks, daily surfaces) | Yes (daily) | Not published (academic / commercial licence) |
| QuikStrike (Bantix) via CME | Volatility curves | E-mini Nasdaq listed | Yes | — | Not published |

## 3. Conclusion (for the owner's decision; nothing purchased)

* A **daily-granularity** OIMSI study (IV walls and dealer exposure from settlement IV and official OI) is quotable at
  about **$380–475** for NQ and ES 2013–2021. The ES side is about 60% of that.
* **Intraday** recalculation is the expensive dimension:
  * full-chain quotes are prohibitive (≈ $41k);
  * a near-money subset is plausible but needs a definitions purchase before it can be quoted.
* No provider supplies **dealer positioning**. All options remain estimates (WS-B §5.2).
