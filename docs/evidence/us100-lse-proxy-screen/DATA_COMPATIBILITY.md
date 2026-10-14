# LSE data vs the frozen US100 proxy protocol: compatibility

**Status:** first written as a desk assessment before key access, then **checked against keyed data the same day** (2026-10-13). Where the data changed a classification, it is marked **[verified]** in the outcome section at the end.

**Frozen protocol:** `docs/evidence/us100-cfd-proxy-screen/PROXY_RESEARCH_PROTOCOL.md` v1.0, located and **unchanged**, sha256 `aeb216a93de9127d9b1473315587fc9c706699cf4f4e65f5a068e4a318f16f09`. The six configurations (P0–P5), the entry and exit rules, the four cost levels and the §7 verdict rules are preserved. Nothing below changes them.

## Two candidate LSE datasets, kept strictly separate

| ID | Dataset | Instrument | What it can support |
|---|---|---|---|
| **L1** | `NAS100/USD` tick export: `ts, price` (= bid), `ask`, `volume` (= tick count) | Nasdaq-100 **index quote** from a data vendor (CFD-like, not exchange-traded) | the **same tick-sequenced bid/ask method** as the FTMO screen |
| **L2** | `NQ.F` 1-minute candles, OHLC + volume | CME Nasdaq-100 **futures, continuous ticker**, roll undocumented | only a **separate bar-based screen** with **assumed** costs |

L1 and L2 results would never be pooled with each other, or with the FTMO result. Each would be labelled with its instrument.

## Requirement-by-requirement classification

| Frozen requirement (protocol section) | L1 `NAS100/USD` ticks | L2 `NQ.F` 1-min candles |
|---|---|---|
| Instrument: FTMO `US100.cash` CFD (§1) | **Acceptable research proxy.** Same underlying index, different quote source and spreads. | **Acceptable research proxy for the price path only.** Futures carry basis, trade nearly 23 h, and have a continuous-ticker roll. |
| Data identity: run `20261010T132047Z-002007`, 10,229,203 rows, manifest recount (§1, §2.1) | **Unsupported**, being a different dataset. Replaced by the export's own row counts plus file sha256. **Running it is a new, dated experiment**, not protocol v1.0's FTMO screen. | **Unsupported**, as for L1 |
| UTC timestamps, DST-aware NY conversion (§1, §2.7) | **Acceptable research proxy.** The timezone of the export `ts` is unverified; the §2.7 09:30 tick-rate clock check decides. | **Acceptable research proxy.** Candle timestamps carry no timezone (ADR-0024 B-08). The clock check would use volume at 09:30 ET. |
| Ordering, invalid quote, ask < bid, duplicate checks (§2.2–2.5) | **Exact match**, with the same checks | ordering and duplicates: **exact match**. Quote checks: **unsupported** (no quotes). |
| Gaps over 60 s listed and flagged (§2.6, §6) | **Exact match** | **Acceptable proxy.** Missing 1-minute bars, not tick gaps. |
| Signals on 1-minute **bid** bars (§3) | **Exact match**, built from ticks | **Acceptable research proxy.** Futures candles are trade-based, not bid-based (unverified; volume "inferred real"). |
| Entry at the first tick of the next minute, long at the ask and short at the bid (§3) | **Exact match** | **Unsupported.** Replaced by the next bar's open plus an **assumed** half-spread and slippage. |
| Stop/target resolved tick by tick on the exit-side quote (§3) | **Exact match** | **Unsupported.** Replaced by 1-minute bars, stop-first when a bar touches both, and a target needing a 1-tick trade-through (the MNQ protocol §4.5 conservative rule). |
| Costs = **observed** bid/ask, plus W25/W50/W25+slip (§5) | **Exact match in method.** The spreads are the vendor's quotes, **not FTMO's**. | **Unsupported as observed.** Every cost level would be an **assumed** spread, labelled simulated, never as observed. |
| Gross / spread / net decomposition (§5) | **Exact match** | **Acceptable proxy**, with the spread component assumed |
| `V` from previous eligible sessions in the same sample week (§3) | **Exact match**: the rule is applied unchanged. Continuous data also allows MNQ's 20-session `V`, but only as a **separately labelled secondary**. | **Exact match**, same as L1 |
| Eligibility: at most 5 missing RTH minutes, the 09:30 minute present, NYSE holidays and early closes excluded (§3) | **Exact match.** The NYSE list in code covers 2021–2026, which spans L1 (2023 onwards). | **Acceptable proxy.** The NYSE list would need extending to 2016–2020: planned work, not done. |
| FP-C (needs real volume) | not run, as frozen | not run, as frozen (only six configurations exist) |
| 11 sample weeks; early = first 6 weeks (§6) | **Unsupported as written.** The periods are declared in `LSE_EXPERIMENT_DECLARATION.md`. | same as L1 (the bars span 2016-05 → 2026-09) |
| §7 verdict rules | **Applicable unchanged** to the full L1 sample | **Applicable unchanged**, but criteria 1 and 4 rest on **assumed** costs. The verdict would therefore be **provisional**. |

## Pre-access verdict (conditional; superseded by the outcome section below)

- **L1 (`NAS100/USD` ticks) is the only LSE dataset that can test the frozen rules with observed bid/ask execution.**
  - It would be a new, dated experiment: same rules, different data identity.
  - It needs a data-identity adapter, now `lse_screen.py`.
  - *Pre-access expectation:* about 900 sessions from 2023-02. **Data showed only about 5 months of real quotes; see below.**
- **L2 (`NQ.F` candles) can only give a bar-based screen with simulated costs.** Any result from it is provisional and is **not** observed-spread evidence.
- **Neither is MNQ contract-level data.** The continuous `NQ.F` has no contract identity, so it cannot replace the frozen MNQ protocol's data requirement.

## Outcome after keyed verification (2026-10-13)

| Requirement | L1 `NAS100/USD` ticks | L2 `NQ.F` 1-minute bars |
|---|---|---|
| Observed bid/ask | **[verified] exact match only from 2026-04-28.** Before that the "ask" is synthetic (+0.10) or meaningless (+7 to 40 points). This is **unsupported** for 2023-02 → 2026-04-27. | **[verified] unsupported**: candles have no bid/ask, so costs are assumed |
| UTC timestamps | **[verified] acceptable research proxy.** Export `ts` is tz-tagged UTC. The cross-correlation with `NQ.F` peaks at lag 0 in every month. | **[verified] acceptable research proxy.** The 09:30 ET volume spike is 9.7× (vs 1.49× at 08:30). |
| §2 integrity hard stops | **[verified] fails as declared:** 1,418 exact duplicates and 9 null asks (outside RTH). E-LSE-1 stops. E-LSE-1b proceeds only with two relaxed stops, so it is **provisional**. | **[verified] passes**: 0 ordering, duplicate or OHLC defects; 0 roll-artifact sessions |
| Coverage | **[verified] about 5 months**, 65 traded sessions | **[verified] 10.3 years**, 1,982 traded sessions |
| Tick history for `NQ.F` | — | Ticks from 2025-09-19 only. The long history exists as candles. |

**Verdict.** E-LSE-2 is a valid **bar-based, assumed-cost** screen of the frozen rules on futures prices. The tick-level, observed bid/ask replication of the FTMO method is possible only on a short, defect-bearing window (E-LSE-1b). Neither replaces the FTMO run or contract-level MNQ data.
