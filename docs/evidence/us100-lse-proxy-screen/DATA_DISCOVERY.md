# LSE data discovery for the US100 proxy screen (2026-10-13)

**Access: verified with a keyed, read-only session on 2026-10-13.**
- **Where the key lives:** it was supplied in chat and kept only in a permissions-600 file in the session scratchpad, outside the repository. It was never printed, logged or written to any deliverable. **Rotate it**, because it now appears in a chat transcript.
- **Allowance used:** about 0.7 GB of the 16 GB weekly allowance (6.1 GB was already used before this work), plus 16 tick exports.
- **Earlier same-day attempt:** before the key was supplied, no environment variable or file held one, and every data endpoint returned 401.

## 1. Endpoints and plan

| Item | Verified value |
|---|---|
| API | "LSE Vault Edge" v0.3.0, `https://api.londonstrategicedge.com/vault`, auth by `x-api-key` |
| Plan limits (`/usage`) | 50 GB per month, 16 GB per week, **5 exports per hour**, 200 calls per minute, 5,000 rows per `/candles` request, unlimited history months |
| Export row cap | **2,500,000 rows per export job** (observed; a longer window is silently truncated) |
| Tick export schema | `ts` (timestamp in µs, **tz = UTC**), `symbol`, `price` (= bid), `volume`, `ask` (nullable) |
| Candle schema | `ts` (no timezone marker; behaves as UTC per the clock checks), `open`, `high`, `low`, `close`, `volume`. **No bid/ask.** |

## 2. Nasdaq-100 datasets found (`/catalog`, all 22,966 rows searched)

| Symbol | Class | Catalogue tick history | Verified content |
|---|---|---|---|
| **`NAS100/USD`** | index | 45.9 m ticks, 2023-02-15 → today | **Not one series**, see §3 |
| **`NQ.F`** | futures | 111 m ticks, **from 2025-09-19 only** (the 2026-09-11 audit reported about 10.5 years) | **1-minute candles from 2016-05-29** (3,604,213 bars to 2026-09-30) with contract-scale volume; continuous ticker, roll undocumented |
| `NASCOMP/USD` | index | 19.6 m ticks, 2023-02 → 2026-06, `live:0` | Nasdaq Composite, not used |
| `QQQ`, `TQQQ`, `SQQQ` | etf | from 2026-04-27 only | not used |
| **MNQ** | — | **not listed** | — |
| **US100 / FTMO-style CFD** | — | not listed (`NAS100/USD` is the closest analogue) | — |

## 3. `NAS100/USD` changes source over time (verified on data)

| Period | Tick table | 1-minute candles |
|---|---|---|
| ticks 2023-02-15 → 2026-04-27; candles from 2016 | **cash index**: 1 row per second during RTH only, `volume` = 0. `ask` is either price + 0.10 (constant) or price + 7 to 40 points. **No real bid/ask.** | Through about 2025-09 the candles are cash-index RTH bars. From about 2025-10 they are 23-hour bars with large volumes, **while the tick table was still the 1 Hz cash index**: the two tables disagree. |
| **2026-04-28 → today** | **CFD-style quote**: 23 hours a day, `volume` = 1 per row, **median spread 1.2 points** (0.9–34.2 at P0 entries), quantised to 0.1 | 23-hour bars. Candle "volume" is **not** equal to the export row count: 0.23–0.96× in the first three export windows. |

**Data-quality defects found in the quote regime:**
- **1,418 exact duplicate rows**, identical to the microsecond.
- **9 null asks**, all on the daily 20:59:05 UTC close-out tick.
- **About 280 gaps longer than 60 s.** Several sessions also have more than 5 RTH minutes without ticks.

## 4. Coverage that is actually usable

| Use | Dataset | Coverage | Granularity |
|---|---|---|---|
| Observed bid/ask, tick-sequenced | `NAS100/USD` ticks | **2026-04-28 → 2026-09-30 (about 5 months; 65 traded sessions)** | ticks, at most about 4 per second |
| Long-history price path | `NQ.F` 1-minute candles | **2016-05-29 → 2026-09-30 (1,982 traded sessions)** | 1 minute, trade-based OHLCV |

## 5. Licence

**UNVERIFIED.** No terms text was retrievable. Raw ticks and candles are kept outside the repository. **The trade logs in this folder contain vendor bid/ask values at each entry and exit.** Confirm that the licence allows keeping them before any commit.
