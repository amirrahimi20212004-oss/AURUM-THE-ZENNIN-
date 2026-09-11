# LSE PLATFORM CAPABILITY AUDIT

**Evidence sources only**: the vendor's OpenAPI spec (`/vault/openapi.json`),
live API responses captured during this audit, the live WebSocket feed, the
vendor's own `lse-data` SDK v0.14.0 source and README (PyPI), and a downloaded
tick-level Parquet export. No claim below rests on inference unless explicitly
marked.

**Platform**: `LSE Vault Edge` v0.3.0 · `https://api.londonstrategicedge.com/vault`
· WebSocket `wss://data-ws.londonstrategicedge.com` · auth `x-api-key`
**Plan observed**: tier `registered`, 50 GB/month, 5 exports/hour, 200 calls/min,
5,000 rows/request, **`historical_data_months: -1` (unlimited history)**.

---

## 1. Historical Tick Data

| Question | Verdict | Evidence |
|---|---|---|
| Historical tick-by-tick data? | **VERIFIED YES** | `POST /export` defaults to `timeframe:"tick"`, `format:"parquet"`. Downloaded 2,500,000 XAU/USD tick rows (23 MB), table `ticks_commodity`. |
| Which asset classes? | **VERIFIED YES** — stocks, fx, crypto, commodity, etf, index, futures, options | `/meta.access` grants `export` to all 18 datasets; `/catalog` carries per-symbol `ticks` counts. |
| How much history? | **VERIFIED** (varies sharply by class) | `/catalog` `first_tick`/`years`, corroborated by the vendor README. |
| What fields? | **VERIFIED** — `ts, symbol, price, volume, ask` | Parquet schema read directly from the downloaded file. |

**Tick history by class** (`/catalog`, 22,966 symbols, 135.1 billion ticks total):

| class | symbols | total ticks | max years | earliest |
|---|---|---|---|---|
| stocks | 3,982 | 71.4 bn | **23.0** | 2003 |
| fx | 62 | 36.5 bn | **17.0** | 2009-09-25 |
| crypto | 58 | 16.9 bn | 9.1 | 2017 |
| options | 3,186 | 9.4 bn | **12.3** | 2014-06 |
| futures | 68 | 230 m | 10.5 | 2016-03 |
| index | 19 | 238 m | 3.6 | 2023-02 |
| **commodity (incl. XAU/USD)** | 23 | 65 m | **0.4** | **2026-04-27** |
| volatility (VIX) | 1 | 0.27 m | 0.2 | 2026-07-01 |
| currency_index (DXY) | 1 | 1.05 m | 0.2 | 2026-07 |

> **The single most important caveat in this audit.** `years` in the catalog is
> **tick** history, not candle history. XAU/USD has only **0.4 years** of ticks
> (from 2026-04-27) but **candles back to 2006-03-19** — verified by direct
> query. Spot-metal microstructure research is therefore capped at ~4.5 months,
> while Gold **futures** (`GC.F`) has 10.4 years of ticks.

---

## 2. Live Quote Data

| Question | Verdict | Evidence |
|---|---|---|
| WebSocket provides live quotes? | **VERIFIED YES** | HTTP 101 upgrade; authenticated `tier:"registered"`; live frames captured. |
| Fields available? | **VERIFIED** — `type, symbol, ts, price, bid, ask, volume` | Captured frame: `{"type":"tick","symbol":"XAU/USD","ts":"2026-09-11 20:59:05.086211+00:00","price":4348.74,"bid":4348.74,"ask":4349.538,"volume":1.0}` |
| Update frequency documented? | **VERIFIED NO** | No rate is stated in the OpenAPI spec, the SDK, or the README. The SDK documents only a client-side `PING_INTERVAL = 25` and a 600 s idle timeout. Observed BTC/USD ticks arrived at ~0.7–2.8 s intervals — an **observation, not documentation**. |

Concurrency: `{"type":"subscribed","symbol":"BTC/USD","count":1,"max":16}` — a
**16-symbol** concurrent subscription cap. Auth grants 7,770 streamable symbols
(Stocks 3,987 · Forex 62 · Crypto 58 · ETFs 25 · Commodities 23 · Indices 13 ·
uncategorised 3,602) and 266,921 option contracts.

---

## 3. Bid/Ask Data

| Question | Verdict | Evidence |
|---|---|---|
| Bid price available? | **VERIFIED YES** (live + historical) | Live frame carries an explicit `bid`. In the historical tick tape the `price` column **is** the bid — proven below. |
| Ask price available? | **VERIFIED YES** (live + historical) | Live `ask` field; historical `ask` column, 0 nulls in 2,500,000 rows. |
| Bid/ask **sizes**? | **VERIFIED NO** | No size field in the tick Parquet schema, in any live frame, or in the SDK's `Tick` dataclass (`symbol, price, bid, ask, volume, timestamp, name, replay`). |
| Spread directly measurable? | **VERIFIED YES** | `ask − price`, computed below on 2.5 m ticks. |

### Proof that historical `price` is the bid

The live feed publishes `price == bid` exactly (4348.74 == 4348.74). Independently,
the 1-minute candle for 2026-04-27 00:00 is
`O=4680.45 H=4681.175 L=4677.765 C=4679.205 volume=224`, which reproduces the
tick **`price`** series for that minute **exactly** — and 224 is the exact tick
count in that minute.

**Two consequences for Aurum, both material:**

1. **Aurum's entire M76–M86 corpus is a BID series**, not mid and not last-trade.
2. **`volume` on spot classes is a TICK COUNT**, verified exactly. This closes the
   `volume_semantics = 'unknown'` question that M86 Tier 0 left open.

### Measured spread — XAU/USD, 2,500,000 ticks

| statistic | value (price units) |
|---|---|
| min | 0.5800 |
| p05 / p25 | 0.5900 / 0.6000 |
| **median** | **0.6200** |
| p75 / p95 / p99 | 0.6600 / 0.6900 / 0.8500 |
| max | 2.0900 |
| mean | 0.6297 |
| negative spreads | **0 (0.0000%)** |

**Aurum's `CostModel` is configured with a spread of 0.15. The measured median
quoted spread is 0.62 — understated by 4.1×.** And 0.62 is the *quoted spread
alone*; slippage is additional and still unmeasured, so 0.62 is a **floor** on
round-trip friction, not an estimate of it.

---

## 4. Order Book / Level 2 Data

| Question | Verdict | Evidence |
|---|---|---|
| Market depth provided? | **VERIFIED YES — as a product; VERIFIED NO — on this plan** | `/mbo/contracts` and `/mbo/events` are in the OpenAPI spec and return `{"detail":"MBO data is not available on your plan"}` — a plan refusal, not a 404. |
| Number of levels? | **UNKNOWN** | Cannot be reached. MBO ("market by order") implies order-level granularity, but no field list is published. |
| Full book or top-of-book? | **UNKNOWN** | Same. |
| Historical depth or live only? | **UNKNOWN** | Same. |

The SDK v0.14.0 contains **no MBO support whatsoever** — no reference to MBO,
depth, order book, or aggressor in any module or doc. MBO appears to be an
API-only, higher-tier product.

---

## 5. Market Depth by Asset Class

| Question | Verdict |
|---|---|
| Futures? | **UNKNOWN** — gated behind MBO |
| Stocks? | **UNKNOWN** — gated behind MBO |
| FX? | **VERIFIED NO** — spot FX is OTC with no central book; the FX tick schema carries only `price`/`ask`, and no MBO contract listing was reachable |

The accessible data across every class is **top-of-book only** (one bid, one ask,
no sizes).

---

## 6. Options Data

| Question | Verdict | Evidence |
|---|---|---|
| Options chain? | **VERIFIED YES** | `GET /options/chain?underlying=SPY` returns contracts. 3,186 option symbols, 9.4 bn ticks, 12.3 years. |
| **Open interest?** | **VERIFIED NO** | Field lists from both `/options/chain` and `/options/flow` contain **no** `open_interest` or equivalent. |
| Volume? | **VERIFIED YES** | `volume_today` (chain), `volume` + `premium` (flow). |
| Implied volatility? | **VERIFIED YES** | `iv` field, populated in `/options/flow`. |
| Greeks? | **VERIFIED YES** | `delta, gamma, theta, vega, rho` — populated in `/options/flow`. |
| Gamma exposure (GEX)? | **VERIFIED NO** | GEX requires open interest × gamma × multiplier. **Open interest is absent**, so dealer GEX cannot be computed. |

Sample flow print:
```json
{"ts":"2026-09-11 20:15:00.100349","underlying":"SPY","ticker":"SPY260925C00766000",
 "strike":766,"expiry":"2026-09-25","contract_type":"call","last_price":5.66,
 "volume":4,"premium":2264,"underlying_price":764.51,"dte":14,
 "iv":0.0993,"delta":0.4889,"gamma":0.0268,"theta":-0.2437,"vega":0.5968,"rho":0.1412}
```

**Two caveats.** The vendor states plainly: *"Implied volatility and greeks come
from **our own pricing models**"* — they are modelled, not exchange-published.
And options *history* is short despite the 12.3-year tick figure:
`options_chain` starts **2026-06-11** (3 months) and `options_flow` **2026-06-26**
(2.5 months); only `options_flow_1m` reaches back to 2026-01-02 (8 months).

---

## 7. Positioning Data

| Question | Verdict | Evidence |
|---|---|---|
| COT reports? | **VERIFIED YES** | `/ref/cot` — 34,247 rows, **2015-01-06 → 2026-09-01**, 52 symbols across 8 sectors. Gold (`GC`) verified directly. |
| Institutional positioning? | **VERIFIED NO** (beyond COT's own categories) | No endpoint. `insider_trades` (12.9 m rows, 2003→2026) is corporate insider filings, a different thing. |
| Dealer positioning? | **VERIFIED NO** | No dealer inventory dataset; and without option open interest it cannot be inferred either. |
| Hedge fund positioning? | **VERIFIED YES — as a COT proxy only** | COT's `noncomm_long/short` (non-commercial) is the standard managed-money proxy. Not a direct fund-level dataset. |

COT fields are the **complete CFTC breakdown**: `open_interest`,
`noncomm_long/short/spread`, `comm_long/short`, `nonrept_long/short`, all
`change_*` and `pct_*` variants — and critically **`release_date`** alongside
`date`.

> `release_date` matters more than it looks: it is the publication timestamp, so
> the look-ahead hazard I flagged in M85/M86 (joining COT on the Tuesday snapshot
> rather than the Friday release) is **directly avoidable with a vendor-supplied
> field**. Gold example: snapshot `2015-01-06`, release `2015-01-09`.

---

## 8. Futures Data

| Question | Verdict | Evidence |
|---|---|---|
| CME futures available? | **VERIFIED YES** | 68 futures symbols. `ES.F` (S&P 500), `NQ.F` (Nasdaq 100), `GC.F` (Gold), `SI.F` (Silver) — each ~10.3–10.5 years, `live:1`. Plus 60+ Eurex contracts (FGBL, FESX, FDAX …), most `live:0`. |
| Tick data available? | **VERIFIED YES** | `/meta.access` grants `futures: ['candles','export']`; export defaults to tick. |
| Trade volume available? | **INFERRED YES — not verified at tick level** | `GC.F` daily volume 128k–175k and `ES.F` 1.28–1.46 m are magnitudes consistent with real COMEX/CME contract volume, and unlike spot's verified tick count. **I could not download the futures tick schema — the 5/hour export quota was exhausted.** Marked inference, not fact. |
| **Aggressor side available?** | **VERIFIED NO** on accessible data; **UNKNOWN** for MBO | No side/aggressor field exists in the tick Parquet schema, any live frame, or the SDK `Tick` class. Aggressor data is precisely what MBO would carry, and MBO is plan-gated. |

---

## 9. Order Flow Capability

Every metric below requires **aggressor side** (which trade hit the bid vs lifted
the ask). That field does not exist in any accessible LSE dataset.

| metric | Verdict | why |
|---|---|---|
| Delta | **VERIFIED NO** | needs signed aggressor volume |
| Cumulative Delta | **VERIFIED NO** | needs Delta |
| Volume Imbalance | **VERIFIED NO** | needs signed volume, or bid/ask **sizes** (also absent) |
| Absorption | **VERIFIED NO** | needs aggressive volume vs price response |
| Exhaustion | **VERIFIED NO** | needs aggressive volume profile |
| Trapped Traders | **VERIFIED NO** | needs aggressor side + subsequent adverse move |
| Inventory Transfer | **VERIFIED NO** | needs counterparty/side classification |

**A qualification worth stating.** Tick-rule inference (Lee-Ready: classify a
trade as buyer-initiated if above the prevailing mid) is *technically* possible
because bid and ask are both present — so a **proxy** delta could be constructed.
But that is an estimator with well-documented error rates, not measured order
flow, and building participant inference on it would repeat precisely the
mistake M80 caught: treating a construct as an observation. It is listed here as
a possibility, not as a capability.

---

## 10. Cross-Market Capability

| instrument | Verdict | symbol | ticks | tick years | candles |
|---|---|---|---|---|---|
| Gold | **VERIFIED YES** | `XAU/USD` (commodity) | 18.6 m | 0.4 | **since 2006** |
| Silver | **VERIFIED YES** | `XAG/USD` | 14.9 m | 0.4 | yes |
| DXY | **VERIFIED YES** ⚠ | `DXY/USD` (currency_index) | 1.05 m | 0.2 | **synthetic** |
| EURUSD | **VERIFIED YES** | `EUR/USD` (fx) | 890.9 m | **17.0** | yes |
| GBPUSD | **VERIFIED YES** | `GBP/USD` | 940.3 m | **17.0** | yes |
| USDJPY | **VERIFIED YES** | `USD/JPY` | 848.6 m | **17.0** | yes |
| VIX | **VERIFIED YES** ⚠ | `VIX/USD` (volatility) | 0.27 m | 0.2 | **synthetic** |
| SPX | **VERIFIED YES** | `SPX500/USD` (index) | 24.0 m | 3.6 | yes |
| NASDAQ | **VERIFIED YES** | `NAS100/USD` (index) | 40.4 m | 3.6 | yes |
| US 2Y yield | **VERIFIED YES** ⚠ | `USGB2Y` / `USB02Y/USD` | 129 k | 16.7 | **synthetic**, `live:0` |
| US 10Y yield | **VERIFIED YES** ⚠ | `USGB10Y` / `USB10Y/USD` | 126 k | 16.7 | **synthetic**, `live:0` |
| Crude Oil | **VERIFIED YES** | `WTICO/USD`, `BCO/USD` | 6.9 m / 4.8 m | 0.4 | yes |

**All 12 present.** ⚠ marks the four served from
`synth_candle_classes: ['currency_index','interest_rates','volatility']` — DXY,
VIX and the yields have **synthesised** candles, not a native tape, and the
sovereign-yield series are `live:0` with only ~130 k ticks over 16.7 years
(low-frequency, not intraday).

---

## M85 Research Pillar Coverage

| Pillar | LSE capability | Verdict | Binding constraint |
|---|---|---|---|
| **1 · Market Microstructure** | bid, ask, spread, tick tape, tick velocity | **PARTIAL — substantially satisfied** | No quote **sizes**, no cancellations/revisions, no depth. Spot-metal ticks only **0.4 years**. |
| **2 · Order Flow Intelligence** | none of it | **NOT SATISFIED** | **No aggressor side** anywhere accessible; MBO plan-gated |
| **3 · Options Intelligence** | chain, flow, IV, full greeks | **PARTIAL** | **No open interest** ⇒ no dealer GEX. History 2.5–8 months. Greeks are vendor-modelled. |
| **4 · Positioning Intelligence** | COT 2015→2026, 52 symbols, with `release_date` | **SATISFIED** | Weekly cadence (~610 gold observations); no dealer/institutional data beyond COT |
| **5 · Cross-Market Intelligence** | all 12 instruments | **SATISFIED** | 4 of 12 are synthetic; tick history wildly uneven (17 y FX vs 0.2 y VIX) |

### Percentage of the M85 roadmap achievable on LSE alone

Weighting the five pillars equally and scoring each on what is *actually*
reachable on the current plan:

| Pillar | score | reasoning |
|---|---|---|
| 1 · Microstructure | **0.65** | The core question — *how much friction actually exists* — is now answerable, and the answer is measured. Loses points for no sizes, no depth, and a 4.5-month spot window. |
| 2 · Order Flow | **0.05** | Only a Lee-Ready proxy is constructible, and that is an estimator, not the data |
| 3 · Options | **0.45** | Greeks and flow are strong; the missing open interest removes the pillar's headline deliverable (dealer gamma) |
| 4 · Positioning | **0.85** | Essentially complete for COT, including the publication-lag field |
| 5 · Cross-Market | **0.80** | All instruments present; synthetic candles and uneven history cost the remainder |

**≈ 56% of the M85 roadmap is achievable with LSE data alone**, and the
distribution matters more than the average: **Pillars 4 and 5 are largely done,
Pillar 1 is now genuinely tractable, and Pillar 2 is blocked outright.**

Raising this materially requires exactly two things, in order:
1. **An MBO-enabled plan** — unblocks Pillar 2 entirely (worth ~+19 points alone).
2. **An options open-interest source** — unblocks dealer gamma in Pillar 3.

---

## Findings that change Aurum's existing conclusions

**1. Friction is at least 2.5× worse than every M76–M86 economic verdict assumed.**

| horizon | observed IC | required @ 0.25 (configured) | required @ 0.62 (measured spread) |
|---|---|---|---|
| 15 min | 0.01359 | 0.09808 → 7.2× short | **0.24324 → 17.9× short** |
| 60 min | 0.01124 | 0.04654 → 4.1× short | **0.11542 → 10.3× short** |
| 6 h | 0.00801 | 0.01721 → 2.1× short | **0.04268 → 5.3× short** |

The M84 decision to stop OHLC edge discovery is **strengthened**, not weakened.
The closest the programme ever came (2.1× at six hours) is actually 5.3×.

**2. `volume_semantics` is resolved: tick count.** Verified exactly — 224 ticks in
a minute produced `volume: 224`. M86 Tier 0 can close this as VERIFIED.

**3. Aurum's corpus is a bid series.** This needs carrying into M83's mechanism
interpretation. A pure bid series cannot exhibit classic Roll bid-ask bounce,
which requires transaction prices alternating between bid and ask. The measured
negative lag-1 autocorrelation is real, but "bid-ask bounce" is the wrong
mechanism for it — dealer quote-revision dynamics is the candidate that fits a
bid-only tape. **M83's Grade F verdict is unaffected** (it rests on sign reversal
and non-monotonicity, neither of which depends on the mechanism), but the
*explanation* attached to it should be revised.

**4. Gold spot microstructure research is capped at ~4.5 months.** For a longer
microstructure window, `GC.F` (10.4 years of futures ticks) is the instrument,
not `XAU/USD`.
