# M84 PHASE 1 — INFORMATION INVENTORY

Every entry verified against the database and the source tree, not against
prior milestone prose. Two entries contradict the brief's own framing and are
flagged where they do.

## Present

| Information Source | Present? | Used? | Could change M83? |
|---|---|---|---|
| **OHLC** | YES — certified L2, XAU/USD at 5m/15m/1h/4h (247,737 / 82,570 / 20,623 / 4,475 candles) | YES — all 13 features derive from it | **No.** It is what M83 measured. More of it cannot change what it says. |
| **Session** | YES — derived from `close_time` alone, no price | YES — M83 Phase 1, the primary partition | **No.** Already the strongest partition tested; it is where the sign reversal was found. |
| **Regime** | YES — reconstructed to 97.1% definite coverage | YES — M83 Phase 5 | **No.** Tested and settled: the effect is regime-independent. |
| **ATR** | YES | YES — but only as a *normaliser*, never as a conditioning variable | **Moderate.** Phase 4 finds `atr` carries more mutual information about the forward outcome than any other feature at every timeframe. That information is about the *magnitude* of the move, not its direction, so it cannot rescue a directional signal — but it was never examined. |
| **Range** (`true_range`, `rolling_range`) | YES | YES | No — tracked the same failures. |
| **Wick structure** (body, upper, lower) | YES | YES — both wicks fell below the clean null in M81 | No. |
| **Time** (timestamp, year, hour) | YES | PARTIAL — session and year used; **hour-of-day was UNTESTABLE** in M77 at n=12–25 per bucket | **Low**, and only because it is the one clean channel (no price touches it). |
| **Volume** | **YES — and the brief lists it as absent.** All 247,737 XAU/USD 5m candles populated (min 1, median 240, max 44,158, 5,782 distinct values). NAS100 61% populated. EUR/USD **zero**. | **NO — used in exactly zero analyses across M76–M83.** | **YES — the highest-value entry in this table.** See below. |

### The volume finding, stated precisely

Volume is present, fully populated for XAU/USD, and was never touched by any
milestone. But `instrument_metadata_versions` declares
`volume_semantics = 'unknown'` and `metadata_version = 'v1-unverified'` for all
three instruments, with `requires_provider_verification = true`. The
certification pipeline already emits `VOLUME_SEMANTICS_UNKNOWN` as a soft
warning.

So the honest statement is not "volume is absent" and not "volume is
available" — it is: **a populated, never-used information channel exists whose
units nobody has confirmed.** It could be tick count, notional, contracts, or a
vendor-synthesised figure, and those mean different things.

This matters because M83's central mechanism — that the effect is strongest
where quote traffic is thinnest (`none`, IC −0.0586) and absent where it is
deepest (`london_ny_overlap`, IC −0.0011) — is currently measured only by
*session as a proxy for liquidity*. Volume would test it directly. Unblocking it
costs a vendor metadata confirmation, not a data purchase.

## Absent

| Information Source | Present? | Used? | Could change M83? |
|---|---|---|---|
| **Bid** | NO — B-03 open. An optional `bid` field exists only on `QuotedBar` in the provider-*comparison* layer; `HistoricalBar`, L1 `normalised_bars` and L2 `candles` have no such column. | NO | **YES** — would convert M83's bounce mechanism from inference to direct measurement. |
| **Ask** | NO — same | NO | **YES** — same. |
| **Spread** | NO — **and this is load-bearing.** The whole 0.25 friction (spread 0.15 + 2 × slippage 0.05) is **configured, not measured**: `CostModel` has no defaults and DOC-11 §5/§11 defers both magnitudes to B-03. *(Corrected by M85 Phase 5, which found this audit had wrongly described the slippage as measured.)* | NO (assumed) | **YES** — every economic verdict in M76–M83 rests on it. |
| **Order book / depth** | NO | NO | **Low** — would make "liquidity sweep" definable rather than undefinable, which is a new programme, not a rescue of M83. |
| **Volume delta / trade direction** | NO | NO | **Moderate** — signed flow is the direct test of whether the residual is bounce or genuine pressure. |
| **Queue position** | NO | NO | **None** at the horizons studied. |
| **Liquidity** | NO — proxied by session only | PROXY ONLY | **Moderate** — same role as volume, one level deeper. |
| **Funding** | NO | NO | **None** for XAU/USD spot. |
| **Macro / economic calendar** | NO — **no calendar module exists anywhere in the source tree.** DOC-12 specifies news blackout rules that nothing implements. | NO | **Low** — prior evidence is strongly against conditioning helping (0 of 1,020 EDC-02 cells, 0 of 130 M81 cells), but scheduled events are the one partition never tested. |

## Two structural absences the brief did not list

| Gap | Status |
|---|---|
| **Daily candles for XAU/USD** | **Cannot be built.** `build_daily_candles` considered 538 windows and built **0**, rejecting all 538 as incomplete: gold's 17:00–18:00 NY pause leaves 23 hourly bars in a 24-hour window, and the builder correctly refuses to fabricate from a partial window. `expected_timeframes` declares `1d`; the platform cannot produce it. A whole timescale is unexaminable. |
| **1h L1 coverage** | 12,305 bars against 354,635 at 5m — roughly 1.4 years of the 3.5-year window. Every 1h and 4h result rests on a shorter history than the 5m results do. |
