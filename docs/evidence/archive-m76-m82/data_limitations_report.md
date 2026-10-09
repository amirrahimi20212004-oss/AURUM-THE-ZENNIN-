# M80 PHASE 5 — DATA LIMITATION AUDIT

| limitation | can conclude | cannot conclude | what would resolve it |
|---|---|---|---|
| **No bid/ask** (B-03 open; DOC-11 §11, confirmed M77) | That 64-77% of measured short-horizon structure is shared-price arithmetic. | Whether the residual is real mean reversion or bid-ask bounce. **This is the single most consequential gap in the platform.** | A vendor publishing bid/ask, plus persistence columns (the L1 contract already models `bid`/`ask`). |
| **No quote updates** | Nothing about intra-bar price formation. | Any claim about execution timing, queue position, or realistic fill probability. | Tick or quote-level data. |
| **No order book** | Nothing about liquidity or depth. | Whether "liquidity sweep" behaviours (M78 B-03) exist at all -- they are currently undefinable, not merely unmeasured. | L2 book data. |
| **Holiday handling** | Gaps are fail-closed and itemised; 1.6% of candles excluded. | Whether holiday-adjacent states behave differently -- the sample is deliberately excluded. | A vendor-confirmed holiday calendar (DOC-07 §10 leaves this open). |
| **Session boundaries** | `session_id` uses only timestamps, so it carries no price leakage. | Whether the daily 17:00-18:00 NY pause distorts adjacent bars -- M79 confirmed the pause is real in the data but its edge effects are unmeasured. | Quote data across the pause. |
| **One instrument for discovery** | XAU/USD results only. | Any cross-asset persistence claim. EUR/USD and NAS100 have L1 but **no L2 candles built**. | ~35 minutes of already-proven L2 build tooling. |

## The structural problem

Aurum can measure **what price did**. It cannot measure **what price was
quoted**. Every artifact class that matters -- bounce, spread, fill realism --
lives in the gap between those two, and no amount of further analysis on OHLC
data closes it.
