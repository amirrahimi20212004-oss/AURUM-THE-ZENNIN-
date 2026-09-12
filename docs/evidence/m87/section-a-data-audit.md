# SECTION A — DATA AUDIT

Every classification below was verified against a live API response, a
downloaded file, or committed source during this milestone. Nothing is asserted
from expectation.

## Classification key

- **Available now** — in Aurum's database, or retrievable today with the
  existing key and no new code beyond a read.
- **Requires ingestion** — obtainable free, but needs a new connector and (for
  snapshot-only sources) a recorder plus elapsed calendar time.
- **Requires purchase** — exists, gated behind money.
- **Not realistically obtainable** — no accessible source at any reasonable cost.

---

## PHASE 1

| Source | Status | Update freq | Sample available | Earliest | Complexity | Leakage risk |
|---|---|---|---|---|---|---|
| **COT** | **Available now** | weekly (Fri release, Tue snapshot) | 609 obs/instrument, 52 symbols | 2015-01-06 | **Low** — `/ref/cot` | **HIGH if joined on `date`.** Snapshot precedes publication by 3 days. Vendor supplies `release_date`; using `date` is look-ahead. |
| **Bid** | **Available now** | tick | XAU 18.6 m ticks; **FX 890 m** | XAU 2026-04-27; **FX 2009** | Low — export `price` col | Low |
| **Ask** | **Available now** | tick | same | same | Low — export `ask` col | Low |
| **Mid** | **Available now** (derived) | tick | same | same | Low — `(bid+ask)/2` | Low |
| **Spread** | **Available now** (derived) | tick | same | same | Low — `ask−bid` | Low |
| **Tick activity** | **Available now** | per bar | XAU 247,737 bars at 5m | **2006** | **None** — it is the `volume` column | **MODERATE.** Non-stationary by 14× across adjacent quarters; global ranking encodes calendar. |
| **Tick volume** | **Available now** | tick | as above | as above | None | **HIGH — semantic trap.** On spot classes `volume` is a **tick count** (verified: 224 ticks → `volume: 224`). On crypto it is **real traded size**. Same column, different meaning. |
| **Cross-market state** | **Available now** | 1s–1mo | 12/12 instruments | 2002–2006 (candles) | Low | **MODERATE.** 4 of 12 (DXY, VIX, US2Y, US10Y) are `synth_candle_classes` — synthesised, not a native tape. |

**Phase 1 is entirely unblocked.** Every source is readable today.

---

## PHASE 2

| Source | Status | Update freq | Sample available | Earliest | Complexity | Leakage risk |
|---|---|---|---|---|---|---|
| **Delta** | **Requires ingestion** | trade | Coinbase: live only | **none historical** | **Medium** | **CRITICAL — sign inversion.** See below. |
| **CVD** | **Requires ingestion** | trade | derived from Delta | none | Medium | inherits Delta's |
| **Absorption** | **Requires ingestion** | trade + book | none | none | Medium-High | definitional; needs pre-registered thresholds |
| **Liquidity withdrawal** | **Requires ingestion** | book snapshot | none | none | **High** — needs a recorder | survivorship across reconnects |
| **Order-book imbalance** | **Requires ingestion** | book snapshot | Coinbase: **20,811 bid / 21,118 ask levels**, free | none | Medium | depth beyond top-of-book is largely non-executable |
| **Depth collapse** | **Requires ingestion** | book snapshot | as above | none | High | same |

### The decisive Phase 2 finding: LSE cannot support it, and I was wrong to suggest otherwise

I stated at the end of Phase 1 that LSE crypto ticks would support delta and CVD
"in a way they are not for gold." **That was wrong, and this audit corrects it.**

The LSE crypto tick schema does carry a `side` column — `ts, symbol, price,
volume, side (uint8), ask` — which the commodity schema lacks. But on
2,500,000 consecutive BTC/USD ticks, **`side` is 0 in 100.00% of rows**. The
live WebSocket carries no `side` field at all (`ask, bid, price, symbol, ts,
volume`). And `price` never equals `ask` (0.000% of ticks), so it is the bid,
not a trade price — which means Lee-Ready cannot be applied either.

**Aggressor side is unavailable from LSE for every asset class.** Delta, CVD,
absorption, imbalance and depth collapse are therefore all unbuildable on LSE
data, for crypto exactly as for gold.

### Phase 2 is still viable — on free venue data, not LSE

Verified reachable and free, no key:

| venue | aggressor side | depth | status |
|---|---|---|---|
| **Coinbase Exchange** | **YES** — `side` per trade | **YES** — L2, 20k+ levels each side, with per-level order counts | **verified 200** |
| Kraken | yes (`Trades`) | yes | verified 200 |
| Bitfinex | yes | yes | verified 200 |
| Binance | — | — | **geo-blocked from this environment** (HTTP 451-equivalent) |

**A verified sign trap, which would have inverted an entire research
programme.** Coinbase's trade `side` is the **maker's** side, not the
aggressor's. Tested on 1,000 consecutive trades using the trade sequence alone
(no external quote, so no drift contamination):

| `side` | n | mean tick | % upticks |
|---|---|---|---|
| buy | 656 | −0.0725 | **7.5%** |
| sell | 343 | +0.1455 | **94.3%** |

`side="sell"` precedes an uptick 94.3% of the time. The resting ask was the
maker; the **aggressor bought**. So **delta must map `side="sell"` → BUY flow**.
A naive implementation gets the sign backwards on ~94% of ticks — and would
produce a confident, perfectly reversed CVD.

### The binding constraint on Phase 2 is calendar time, not engineering

Coinbase's book endpoint is a **snapshot**; there is no free historical L2
archive. Trades paginate but BTC-USD prints ~1 m trades/day, making REST
backfill of even one year impractical. **Phase 2 data accrues only from the
moment a recorder starts.** That is a latency cost no amount of engineering
removes, and it is the single most important scheduling fact in this audit.

---

## PHASE 3

| Source | Status | Update freq | Sample available | Earliest | Complexity | Leakage risk |
|---|---|---|---|---|---|---|
| **Options open interest** | **Requires ingestion** (free) | daily (delayed) | **21,842 SPX contracts with OI**, live | **none historical** | **Low-Medium** | stale/delayed snapshot; OI is prior-day settled |
| **Dealer positioning proxies** | **Requires ingestion** | daily | derived | none | Medium | **HIGH** — rests on a *dealer-is-short-calls* assumption that is unobservable |
| **Gamma estimates** | **Available now (partial)** | tick/daily | LSE greeks populated in `/options/flow` | 2026-06-26 | Low | **HIGH** — LSE greeks are *"from our own pricing models"*, vendor's words. CBOE publishes its own. Two sources will disagree. |
| **Volatility term structure** | **Available now** | daily | LSE chain: strike + expiry + iv | 2026-06-11 (3 months) | **Low** | moneyness/expiry interpolation choices dominate |

### LSE has no open interest; CBOE gives it free

Verified absent from **both** LSE options endpoints — no `open_interest` field
in `/options/chain` or `/options/flow`. Gamma exposure is therefore
**not computable from LSE at any price**, because GEX = OI × gamma × multiplier.

CBOE's public delayed-quotes JSON supplies exactly the gap, free and keyless:

```
https://cdn.cboe.com/api/global/delayed_quotes/options/_SPX.json   -> 200
fields: open_interest, volume, iv, delta, gamma, theta, vega, rho,
        bid, ask, bid_size, ask_size, last_trade_price, theo, ...
SPX: 29,162 contracts, 21,842 carrying open_interest
```

Verified 200 for **SPX, QQQ and GLD** — the three the brief names. `bid_size`
and `ask_size` are also present, which **LSE does not provide anywhere**.

FX options: **not realistically obtainable** free at contract level.

Like Phase 2, this is a snapshot with no free archive: **Phase 3 history also
accrues only from the moment a recorder starts.**

---

## Summary

| | Available now | Requires ingestion (free) | Requires purchase | Not obtainable |
|---|---|---|---|---|
| **Phase 1** | **8 of 8** | — | — | — |
| **Phase 2** | 0 of 6 | **6 of 6** (Coinbase/Kraken) | — | — |
| **Phase 3** | 2 of 4 (partial) | 2 of 4 (CBOE) | — | FX options chains |

**Nothing in Phases 1–3 requires purchase.** The MBO/depth products LSE gates
behind a plan, and CME's institutional feeds, remain the only paid tier — and
Phase 4 already forbids buying them without prior evidence.
