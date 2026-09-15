# M106 — Information Audit

**Date:** 2026-09-15
**Published artifact:** https://claude.ai/artifact/1cnbz8yCXe9MyzVxffUDQr
**Method:** every dataset called before being recorded. Nothing here is read
from documentation.
**Reproduce:** `apps/core/scripts/research/m106/audit.py`
**Raw output:** [`information_audit.json`](information_audit.json)

> **Headline.** M105 recommended acquiring new information. This audit was
> run before acting on that and found it aimed at the wrong problem.
>
> **527,818,234 rows of non-price information are already reachable under
> the key Aurum has used since M98. Seventeen of twenty-one non-price
> sources have never been referenced by a single line of code.**
>
> The bottleneck is not acquisition. It is utilisation.

## How this audit differs from M103

M103 probed `/trades`, `/ticks`, `/quotes`, `/depth` and `/book`, found all
five absent, and concluded that participant and positioning data were
unobservable. Four of those five findings stand. The conclusion drawn from
them does not.

M103 never called `/meta`, which advertises — and this audit verified by
calling each one:

| Advertised in `/meta` | M103's conclusion | Verified in M106 |
|---|---|---|
| `cot` | "COT … cannot be extended to spot FX or crypto" | **Reachable at `/ref/cot`.** 34,307 rows, weekly since 2015, 52 instruments mapped to tradable `lse_symbol` including EUR/USD and AUD/USD |
| options `flow` | dealer positioning "not observable" | **Reachable at `/options/flow`.** Trade-level, 230.8M rows, with `delta`, `gamma`, `vega`, `theta`, `iv`, `premium`, `volume` per contract |
| `economic_calendar` | not considered | **Reachable at `/ref/economic_calendar`.** 139,826 events since 2015 with `actual`, `consensus`, `forecast`, `previous` — surprise is computable |
| `insider_trades` | not considered | **Reachable.** 13.1M rows since 2003 |
| `1s`–`30s` candles | tested only to `1m`; "no microstructure" | **Reachable.** 1s, 5s and 30s OHLCV all return data |

**What M103 got right and this audit confirms:** there is still no trades,
ticks, quotes, depth or book endpoint. Per-trade aggressor side on the
underlying tape remains unobservable, and `ORDER_FLOW` is still the one
category nothing can serve.

**The lesson is about method, not about M103's diligence.** It probed the
endpoints it expected to exist and concluded from their absence. The
register now requires that a source be *verified by a successful call*
before it counts as available, and `check_integration` refuses an
unverified source — because documentation is not availability, and the
absence of the endpoints you thought of is not the absence of data.

## Vendor surface, measured

| | |
|---|---|
| Catalogue entries | 22,966 |
| Datasets | 18 price/series classes + 12 reference datasets |
| Timeframes | 1s, 5s, 15s, 30s, 1m, 3m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, 1mo |
| Endpoints verified | `/candles`, `/series`, `/ref/<dataset>`, `/options/flow`, `/options/chain`, `/catalog`, `/meta`, `/reference`, `/usage` |
| Endpoints confirmed absent | `/trades`, `/ticks`, `/quotes`, `/depth`, `/book` |

### Full source register

| Source | Category | Rows | Coverage | History | Verified | Endpoint | Used |
|---|---|---:|---:|---:|---|---|---|
| `sovereign_yields` | YIELD_CURVES | 11,126,482 | 88 | 2010-01-01 (6100d) | yes | `/series` | **never** |
| `credit_indices` | CREDIT | 5,249,304 | 79 | 2010-01-04 (6094d) | yes | `/series` | **never** |
| `fx_derivatives` | POSITIONING | 2,242,706 | 63 | 2015-01-01 (4274d) | yes | `/series` | **never** |
| `insider_trades` | PARTICIPANT | 13,142,050 | 0 | 2003-12-23 (8301d) | yes | `/ref/insider_trades` | **never** |
| `bond_yields` | YIELD_CURVES | 716,820 | 0 | 1990-01-01 (13401d) | yes | `/ref/bond_yields` | **never** |
| `options_flow_1m` | OPTIONS | 255,655,788 | 3186 | 2026-01-02 (256d) | yes | `/options/flow` | **never** |
| `bonds` | YIELD_CURVES | 716,820 | 202 | 1990-01-01 (13401d) | yes | `/series` | **never** |
| `options_flow` | OPTIONS | 230,813,092 | 3186 | 2026-06-26 (81d) | yes | `/options/flow` | **never** |
| `economic_calendar` | MACRO | 139,826 | 0 | 2015-01-01 (4365d) | yes | `/ref/economic_calendar` | **never** |
| `corporate_bonds` | CREDIT | 3,266,877 | 192 | 2020-01-01 (2448d) | yes | `/series` | **never** |
| `stocks` | PRICE | 71,495,280,614 | 3982 | 2003-09-10 (8406d) | yes | `/candles` | **never** |
| `financial_reports` | EARNINGS | 2,061,937 | 0 | 1984-12-31 (15340d) | yes | `/ref/financial_reports` | **never** |
| `bond_futures` | YIELD_CURVES | 144,703 | 2 | 2010-01-04 (6097d) | yes | `/series` | **never** |
| `interest_rates` | REAL_RATES | 1,552,331 | 4 | 2026-06-30 (77d) | yes | `/candles` | **never** |
| `options_chain` | OPTIONS | 2,165,379 | 3186 | 2026-06-11 (96d) | yes | `/options/chain` | yes |
| `dividends` | FUND_FLOWS | 926,329 | 0 | 1970-01-19 (20898d) | yes | `/ref/dividends` | **never** |
| `etf` | PRICE | 286,501,471 | 25 | 2026-04-27 (140d) | yes | `/candles` | **never** |
| `currency_index` | PRICE | 1,071,860 | 1 | 2026-06-30 (77d) | yes | `/candles` | **never** |
| `economics` | MACRO | 3,436,384 | 14911 | 1900-01-01 (46445d) | yes | `/series` | yes |
| `futures` | PRICE | 230,203,158 | 68 | 2016-03-27 (3824d) | yes | `/candles` | yes |
| `fx` | PRICE | 36,528,630,103 | 62 | 2009-09-25 (6199d) | yes | `/candles` | yes |
| `crypto` | PRICE | 16,977,737,203 | 58 | 2017-08-17 (3316d) | yes | `/candles` | yes |
| `stock_splits` | ALTERNATIVE_DATA | 46,561 | 0 | 1970-01-01 (20762d) | yes | `/ref/stock_splits` | **never** |
| `volatility` | VOLATILITY | 272,764 | 1 | 2026-07-01 (75d) | yes | `/candles` | yes |
| `cot` | POSITIONING | 34,307 | 0 | 2015-01-06 (4263d) | yes | `/ref/cot` | yes |
| `index` | PRICE | 239,684,673 | 19 | 2023-02-14 (1309d) | yes | `/candles` | yes |
| `commodity` | PRICE | 67,062,677 | 23 | 2026-04-27 (141d) | yes | `/candles` | yes |
| `stock_fundamentals` | EARNINGS | 8,304 | 0 | none (0d) | yes | `/ref/stock_fundamentals` | **never** |
| `company_profiles` | ALTERNATIVE_DATA | 8,304 | 0 | none (0d) | yes | `/ref/company_profiles` | **never** |

### Priority ranking

| # | Source | Category | Novelty | Avail | Quality | Fcst prior | Speed | Score |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 | `sovereign_yields` | YIELD_CURVES | 1.0000 | 0.9760 | 1.0000 | 1.0000 | 1.0000 | **1.9904** |
| 2 | `credit_indices` | CREDIT | 1.0000 | 0.9580 | 1.0000 | 1.0000 | 1.0000 | **1.9832** |
| 3 | `fx_derivatives` | POSITIONING | 1.0000 | 0.9260 | 1.0000 | 1.0000 | 1.0000 | **1.9704** |
| 4 | `insider_trades` | PARTICIPANT | 1.0000 | 0.8000 | 1.0000 | 1.0000 | 1.0000 | **1.9200** |
| 5 | `bond_yields` | YIELD_CURVES | 1.0000 | 0.8000 | 0.8301 | 1.0000 | 1.0000 | **1.8520** |
| 6 | `options_flow_1m` | OPTIONS | 1.0000 | 0.7210 | 0.6281 | 1.0000 | 1.0000 | **1.7396** |
| 7 | `bonds` | YIELD_CURVES | 1.0000 | 1.0000 | 0.8301 | 0.5000 | 1.0000 | **1.7320** |
| 8 | `options_flow` | OPTIONS | 1.0000 | 0.7067 | 0.6089 | 1.0000 | 1.0000 | **1.7262** |
| 9 | `economic_calendar` | MACRO | 1.0000 | 0.8000 | 0.4839 | 1.0000 | 1.0000 | **1.7136** |
| 10 | `corporate_bonds` | CREDIT | 1.0000 | 0.9012 | 0.8683 | 0.5000 | 1.0000 | **1.7078** |
| 11 | `stocks` | PRICE | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 1.0000 | **1.6000** |
| 12 | `financial_reports` | EARNINGS | 1.0000 | 0.8000 | 1.0000 | 1.0000 | 0.0159 | **1.5263** |
| 13 | `bond_futures` | YIELD_CURVES | 1.0000 | 0.8040 | 0.4868 | 0.5000 | 1.0000 | **1.5163** |
| 14 | `interest_rates` | REAL_RATES | 1.0000 | 0.5143 | 0.6084 | 0.5000 | 1.0000 | **1.4491** |
| 15 | `options_chain` | OPTIONS | 0.0000 | 0.7079 | 0.6105 | 1.0000 | 1.0000 | **1.3274** |
| 16 | `dividends` | FUND_FLOWS | 1.0000 | 0.8000 | 0.9558 | 0.5000 | 0.0159 | **1.3087** |
| 17 | `etf` | PRICE | 1.0000 | 0.5615 | 0.6153 | 0.0000 | 1.0000 | **1.2707** |
| 18 | `currency_index` | PRICE | 1.0000 | 0.5083 | 0.6084 | 0.0000 | 1.0000 | **1.2467** |
| 19 | `economics` | MACRO | 0.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0476 | **1.2190** |
| 20 | `futures` | PRICE | 0.0000 | 0.9360 | 1.0000 | 0.0000 | 1.0000 | **1.1744** |
| 21 | `fx` | PRICE | 0.0000 | 0.9240 | 1.0000 | 0.0000 | 1.0000 | **1.1696** |
| 22 | `crypto` | PRICE | 0.0000 | 0.8885 | 0.9634 | 0.0000 | 1.0000 | **1.1408** |
| 23 | `stock_splits` | ALTERNATIVE_DATA | 1.0000 | 0.8000 | 0.4279 | 0.5000 | 0.0040 | **1.0928** |
| 24 | `volatility` | VOLATILITY | 0.0000 | 0.5082 | 0.1719 | 1.0000 | 1.0000 | **1.0720** |
| 25 | `cot` | POSITIONING | 0.0000 | 0.8000 | 0.4206 | 1.0000 | 0.2063 | **0.9708** |
| 26 | `index` | PRICE | 0.0000 | 0.6456 | 0.7435 | 0.0000 | 1.0000 | **0.9556** |
| 27 | `commodity` | PRICE | 0.0000 | 0.5576 | 0.6155 | 0.0000 | 1.0000 | **0.8692** |
| 28 | `stock_fundamentals` | EARNINGS | 1.0000 | 0.5000 | 0.0050 | 0.5000 | 0.0159 | **0.8083** |
| 29 | `company_profiles` | ALTERNATIVE_DATA | 1.0000 | 0.5000 | 0.0050 | 0.5000 | 0.0000 | **0.8020** |

### Gap analysis — all seventeen categories

| Category | Status | Best source | Reason |
|---|---|---|---|
| PRICE | **AVAILABLE** | `stocks` | 8 verified dataset(s); best is stocks with 71,495,280,614 observations over 8406 days |
| VOLUME | **PARTIAL** | `stocks` | present on equities, ETFs, crypto and metals; absent on FX spot, which has no consolidated tape. Measured in M103 and unchanged. |
| VOLATILITY | **AVAILABLE** | `volatility` | 1 verified dataset(s); best is volatility with 272,764 observations over 75 days |
| OPTIONS | **AVAILABLE** | `options_flow_1m` | 3 verified dataset(s); best is options_flow_1m with 255,655,788 observations over 256 days |
| FUND_FLOWS | **AVAILABLE** | `dividends` | 1 verified dataset(s); best is dividends with 926,329 observations over 20898 days |
| ETF_FLOWS | **MISSING** | `etf` | creation/redemption baskets are not offered. ETF prices and volume are available; the flow that moves them is not. |
| YIELD_CURVES | **AVAILABLE** | `sovereign_yields` | 4 verified dataset(s); best is sovereign_yields with 11,126,482 observations over 6100 days |
| REAL_RATES | **AVAILABLE** | `interest_rates` | 1 verified dataset(s); best is interest_rates with 1,552,331 observations over 77 days |
| CREDIT | **AVAILABLE** | `credit_indices` | 2 verified dataset(s); best is credit_indices with 5,249,304 observations over 6094 days |
| MACRO | **AVAILABLE** | `economics` | 2 verified dataset(s); best is economics with 3,436,384 observations over 46445 days |
| EARNINGS | **AVAILABLE** | `financial_reports` | 2 verified dataset(s); best is financial_reports with 2,061,937 observations over 15340 days |
| ANALYST_REVISIONS | **MISSING** | `economic_calendar` | consensus estimate revisions are not offered. economic_calendar carries macro consensus, which is the same shape for a different universe. |
| POSITIONING | **AVAILABLE** | `fx_derivatives` | 2 verified dataset(s); best is fx_derivatives with 2,242,706 observations over 4274 days |
| SENTIMENT | **MISSING** | `—` | no news, text or survey feed is offered by this vendor. |
| PARTICIPANT | **AVAILABLE** | `insider_trades` | 1 verified dataset(s); best is insider_trades with 13,142,050 observations over 8301 days |
| ORDER_FLOW | **UNOBSERVABLE** | `options_flow` | no trades, ticks, quotes, depth or book endpoint exists; per-trade aggressor side cannot be identified for any instrument. Confirmed again in this audit. Options flow is trade-level but covers options, not the underlying's tape. |
| ALTERNATIVE_DATA | **AVAILABLE** | `stock_splits` | 2 verified dataset(s); best is stock_splits with 46,561 observations over 20762 days |

## Prior work the audit surfaced

**COT has already been tested, properly, and failed.** M86 Phase 1 ran a
pre-registered study with a block-permutation null (13-week blocks, 2,000
draws), discovery on 2015–2019, validation on 2020–2023, and a holdout that
was never opened. Three cells beat the permutation ceiling in discovery —
E6@4 (ratio 1.11), E6@13 (1.19), B6@13 (1.43) — and **all three flipped or
vanished in validation**: E6@13 went from IC −0.4266 to +0.2862.

This is why `novelty_score` is measured by grep rather than assumed. COT is
reachable, high quality and well covered, and it ranks 22nd of 29 precisely
because the platform has already spent its attempt on it. **An audit that
recommended re-testing COT would be recommending work already done.**

## Governance

Thirteen of twenty-nine sources may be integrated today — registered,
verified by a real call, and carrying a resolution path that names the
forecast, the resolving observation, the baseline and the horizon. The other
sixteen fail at least one rule, and `check_integration` reports every
failure rather than the first.
