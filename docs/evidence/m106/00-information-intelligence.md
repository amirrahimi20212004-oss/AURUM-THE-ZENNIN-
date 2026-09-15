# M106 — Information Intelligence Layer

**Date:** 2026-09-15
**Published artifact:** https://claude.ai/artifact/1cnbz8yCXe9MyzVxffUDQr
**Reproduce:** `apps/core/scripts/research/m106/audit.py`
**Deliverables:** [Information Audit](INFORMATION_AUDIT.md) ·
[Participant Matrix](PARTICIPANT_INPUT_MATRIX.md) ·
[raw JSON](information_audit.json)

> ## The finding
>
> M105 concluded "no measurable edge exists" and recommended acquiring new
> information. **That recommendation was aimed at the wrong problem.**
>
> **527,818,234 rows of non-price information are already reachable under
> the existing key. Seventeen of twenty-one non-price sources have never
> been referenced by a single line of code.**
>
> Aurum did not run out of information. It ran out of the information it
> had thought to look for.

---

## 1. Information audit

Every dataset was called before being recorded. See
[INFORMATION_AUDIT.md](INFORMATION_AUDIT.md) for the full register of 29
sources with rows, coverage, history, endpoint and usage.

| | |
|---|---|
| Catalogue entries | 22,966 |
| Sources registered | 29 |
| Verified by a real call | 29 |
| **Never referenced in code** | **20 of 29** (17 of 21 non-price) |
| Rows in never-used non-price sources | **527,818,234** |
| Endpoints confirmed absent | `/trades`, `/ticks`, `/quotes`, `/depth`, `/book` |

## 2. Information registry

`aurum_core.information_registry` — a leaf module (contract added;
**54 kept, 0 broken**) holding `InformationSource`, `InformationObservation`,
`InformationCapability`, `InformationAssessment`, `InformationGap` and
`ResolutionPath`.

Two constructor rules do the real work. A source marked `verified` with no
endpoint is refused — verification means a call succeeded, so the call must
be named. And a `ResolutionPath` requires all four of forecast question,
resolving observation, baseline and horizon: it is easy to justify acquiring
data on the grounds that it *should* help, and impossible once you must name
in advance how you will find out.

## 3. Gap analysis — all seventeen categories

| Status | Count | Categories |
|---|---:|---|
| **AVAILABLE** | 12 | PRICE, VOLATILITY, OPTIONS, YIELD_CURVES, REAL_RATES, CREDIT, MACRO, EARNINGS, POSITIONING, PARTICIPANT, FUND_FLOWS, ALTERNATIVE_DATA |
| **PARTIAL** | 1 | VOLUME — present on equities, ETFs, crypto, metals; absent on FX spot, which has no consolidated tape |
| **MISSING** | 3 | ETF_FLOWS (creation/redemption baskets not offered), ANALYST_REVISIONS (estimate revisions not offered), SENTIMENT (no news or survey feed) |
| **UNOBSERVABLE** | 1 | ORDER_FLOW — no trades or depth endpoint; per-trade aggressor side cannot be identified |

**Twelve of seventeen categories are already available and unused.** The
three MISSING categories are the only ones that would require a new vendor.

## 4. Information taxonomy

Each source is mapped to one of the seventeen categories and to the platform
layers it could feed (`InformationCapability`). Capability is a claim about
*fit*, never about value: a source may support forecasting and carry nothing.

## 5. Priority rankings

Every component is a measurement. `novelty_score` is a grep result;
`availability_score` comes from verification, history length and coverage;
`quality_score` from row count and depth; `validation_speed` from
observation frequency. The weights are equal and disclosed as equal — any
other weighting would be a coefficient chosen to produce a preferred
ordering, which is the parameter search this programme forbids.

| # | Source | Category | Rows | History | Score |
|---:|---|---|---:|---:|---:|
| 1 | `sovereign_yields` | YIELD_CURVES | 11,126,482 | 6,100d | **1.990** |
| 2 | `credit_indices` | CREDIT | 5,249,304 | 6,094d | 1.983 |
| 3 | `fx_derivatives` | POSITIONING | 2,242,706 | 4,274d | 1.970 |
| 4 | `insider_trades` | PARTICIPANT | 13,142,050 | 8,301d | 1.920 |
| 5 | `bond_yields` | YIELD_CURVES | 716,820 | 13,401d | 1.852 |
| 6 | `options_flow_1m` | OPTIONS | 255,655,788 | 256d | 1.740 |
| 8 | `options_flow` | OPTIONS | 230,813,092 | 81d | 1.726 |
| 9 | `economic_calendar` | MACRO | 139,826 | 4,365d | 1.714 |
| 22 | `cot` | POSITIONING | 34,307 | 4,263d | 0.971 |

**`forecast_value_score` is a prior and says so.** It is derived from two
measurable properties — does the source resolve, and is it independent of
the OHLC series M105 exhausted — and it is not evidence. M105 tested 145
candidates whose priors were all plausible; 143 died.

## 6. Acquisition roadmap

**Nothing needs to be acquired.** The roadmap is an *integration* order, and
every item on it is already paid for:

1. **`sovereign_yields`** — 88 curves, 16 years, daily. Slope and level are
   the canonical macro state variable and are not derivable from any price
   series Aurum holds.
2. **`credit_indices`** — 79 series, 16 years. The other half of risk
   pricing.
3. **`fx_derivatives`** — 63 series. Forward points are the cost of carry,
   which moves with aggregate demand to hold a position.
4. **`insider_trades`** — 13.1M rows, 22 years. The only *identified*
   participant class anywhere in the vendor surface.
5. **`economic_calendar`** — surprise is directly computable as
   `actual − consensus`, and the release timestamp gives an exact resolution
   point.
6. **Options flow** — the richest data by far, and the shortest record.

Only ETF flows, analyst revisions and sentiment would need a new vendor, and
none of them is the first thing to try.

## 7. Participant intelligence matrix

See [PARTICIPANT_INPUT_MATRIX.md](PARTICIPANT_INPUT_MATRIX.md). Three of
M103's six "unobservable" participant behaviours have verified inputs that
need no trades or depth endpoint; three remain genuinely unobservable.

## 8. Governance review

Five rules, executable rather than documented:

| Rule | Mechanism |
|---|---|
| No feature without source | `check_integration(None, …)` refuses |
| No forecast without source | same gate |
| No source without registry entry | `registered=False` refuses |
| No integration without validation plan | `ResolutionPath` required, all four fields non-empty |
| No source survives if it cannot be resolved and scored | `rows <= 0` refuses; resolution path names the scoring |

**13 of 29 sources may be integrated today.** The other 16 fail at least one
rule, and every failure is reported rather than the first — an auditor needs
the whole list.

## 9. Highest-EV data source

### `sovereign_yields` — 11.1M observations, 88 curves, 16 years, daily.

It ranks first on measured properties, and three qualitative facts support
the ranking:

- **It is genuinely exogenous.** M105 exhausted daily OHLC on 13
  instruments. A yield curve is not a function of those prices.
- **It is testable immediately.** 16 years of daily observations is enough
  history to run M105's own census harness without waiting.
- **It has an obvious resolution path**, already recorded in the register:
  *P(equity index up over h | 10y−2y slope change)*, resolving on the index
  close at t+h, against `climatology/2.0`.

**What would make this wrong:** if slope changes turn out to be a linear
function of the equity and bond prices Aurum already holds, the source is
`SYNTHETIC` in substance even though it is exogenous in origin — and M105
measured what synthetic information is worth. That is the first thing M107
should check, and it is cheap to check.

## 10. Recommended M107

**Run the M105 census harness unchanged against the five top-ranked
sources.**

The harness already exists, is validated, and measures out of sample with a
verified-clean split, rotation nulls and family-wide correction. Nothing new
needs building. The change is the *input*, which is the whole point of this
milestone.

M107 should:

1. Ingest `sovereign_yields`, `credit_indices`, `fx_derivatives`,
   `insider_trades` and `economic_calendar`.
2. Before testing any of them, check whether each is linearly recoverable
   from prices already held — a source that is, is `SYNTHETIC` and should be
   dropped without spending a test on it.
3. Run the census on what survives, with the family sized to include every
   test.
4. Accept that the answer may again be nothing. The difference is that it
   would then be a statement about *information*, not about *search*.

**Do not start with options.** They are the richest data in the vendor
surface and the shortest record — 81 days for `options_flow`. Depth of data
is not length of record, and a study that cannot reach significance is not
worth running first.

---

## Standing of the claims

**VERIFIED FACT.** 29 sources were called and returned data. 527,818,234
rows of non-price information are reachable under the existing key, across
17 non-price sources that no line of code references.

**VERIFIED FACT.** `/ref/cot`, `/ref/economic_calendar`,
`/ref/insider_trades`, `/options/flow`, `/options/chain` and sub-minute
candles all return data. M103 concluded participant data was unobservable
without calling any of them.

**VERIFIED FACT.** `/trades`, `/ticks`, `/quotes`, `/depth` and `/book`
remain absent. ORDER_FLOW is still unservable and per-trade aggressor side
is still unobservable.

**VERIFIED FACT.** COT has already been tested — M86 Phase 1, pre-registered,
block-permutation null, held-out validation — and all three cells that beat
the permutation ceiling flipped or vanished out of sample.

**NOT ESTABLISHED.** That any ranked source contains predictive
information. Every `forecast_value_score` is an ex-ante prior derived from
measurable properties, and the register exists so that priors get replaced
by measurements rather than repeated. **The ranking is a queue, not a
finding.**

**NOT ESTABLISHED.** That integrating these sources will produce an edge.
M105's verdict stands for daily OHLC and is unchanged by this audit. What
changed is the recommendation attached to it: the next step is not to buy
data, it is to use the data already bought.
