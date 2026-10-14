# US100.cash CFD proxy screen: research protocol

- **Version:** 1.0, **frozen 2026-10-13, before any US100 result was computed or viewed.** No tick of the sample has been seen by the author of these rules.
- **What this is:** a **CFD proxy screen**. It is not futures data, and its result can never be evidence of an MNQ edge or a reason to pick a prop account.
- **Relationship to the MNQ protocol:** separate. `docs/evidence/mnq-edge-research/RESEARCH_PROTOCOL.md` v1.0 (sha256 `325dfd42…b3b`) is not changed. Its definitions are reused where possible; every difference is listed in §3.
- **Changes:** any change after the first result is viewed is a new, dated experiment in §9. It is never an edit to §1–§8.

## 1. Data

- **Source:** FTMO `US100.cash` historical bid/ask ticks, run `20261010T132047Z-002007`.
  - 11 non-continuous sample weeks, Nov 2021 to Jul 2026, in 55 chunks.
  - **10,229,203 rows** expected; any other recount stops the analysis.
- **Fields used:** UTC tick time, bid and ask. Flags and audit fields are carried, but not used for signals.
- **Raw ticks stay on the local machine, outside the repository.** They are streamed and never copied into the repo.
- **Time:** UTC internally. Session logic converts each tick to `America/New_York` with the IANA tz database, which is DST-aware.

## 2. Integrity checks (all before any strategy computation)

1. Each chunk's row count matches its manifest, and the total equals 10,229,203. **Hard stop if not.**
2. Timestamps are non-decreasing within and across chunks. **Hard stop if not.**
3. Invalid quotes: a non-finite or non-positive bid or ask is counted (expected 0). Any non-zero count stops the analysis.
4. `bid ≤ ask`: rows with ask < bid are counted (expected 0) and stop the analysis. `bid == ask` is counted and reported.
5. Exact duplicates, meaning rows identical in every field, are counted (expected 0) and stop the analysis.
6. Gaps of more than 60 s between consecutive ticks are listed (expected 50). Each is classed as inside or outside the NY cash session, and all are kept. A mismatch with 50 is reported prominently but does not stop the run, because the original gap rule is not documented here.
7. **Clock check:** the median per-session tick count in 09:30–09:34 NY, relative to 09:00–09:29, must be higher than the same ratio at 08:30 and at 10:30, and at least 1.3. If not, the "UTC" timestamps are not trusted and the run stops.
8. **Sample weeks:** distinct ISO weeks of NY session dates are reported. 11 are expected.

## 3. Mapping from the MNQ protocol (CFD proxy, declared)

| MNQ protocol v1.0 | This proxy | Reason |
|---|---|---|
| CME 1-minute OHLCV trade bars | 1-minute bars built from ticks. **Signals use the bid OHLC.** | No trades in a CFD quote stream. The bid is the recorded series, not a constructed mid. |
| `V` = mean RTH range of the previous 20 eligible sessions | `V` = mean RTH bid range of the **previous eligible sessions in the same sample week** (1–4 sessions). Sessions with none are not traded. | The sample weeks are non-continuous; a 20-session window would mix years. |
| Stop distance `max(s·V, 8 ticks = 2.0 pts)` | `max(s·V, 2.0 index points)` | Same index scale. |
| Entry at the next bar's open plus slippage | Entry at the **first tick at or after the next minute's start**: **long at the ask, short at the bid** | Executable recorded quote. |
| Exits resolved on 1-minute bars, stop-first | Exits resolved **tick by tick in recorded order**. Stop triggers on the **exit-side quote** and fills at that tick's quote, which may be worse than the stop. The target fills at the target price when the exit-side quote reaches it. | Real sequencing. No midpoint fills, no unexecutable fills. |
| Target needs a 1-tick trade-through | Executable-quote touch (bid ≥ target for a long; ask ≤ target for a short) | A CFD quote at the limit is executable. There is no exchange queue. |
| Time exit at the 15:55 bar open | First tick at or after 15:55:00 NY, on the exit-side quote | Same time. |
| Commission $1.00 per side, slippage in ticks | Commission 0 (not assumed elsewhere). **Costs are the actual bid/ask** plus the sensitivities in §5. | P&L is in US100 price units for 1 unit. |
| FP-A / FP-B / FP-C | FP-A baseline, FP-B variant. **FP-C not run**: a CFD has no exchange volume, and a tick-count VWAP is not a VWAP. | Declared before results. |
| News filter NONE / PROXY | NONE only | Not in the declared comparison set. |
| Contract roll | Not applicable (cash CFD) | — |

Everything else is unchanged from MNQ protocol §3–§4:
- **Session times:** RTH 09:30–15:59 NY; signal window 09:45–15:29; last entry 15:30; flat at 15:55.
- **Eligibility:** at most 5 RTH minutes without ticks, and the 09:30 minute must have ticks.
- **Fair price:** FP-A is the first bid of 09:30; FP-B is the bid opening-range midpoint over 09:30–09:44.
- **Arming:** displacement arms at a close ≥ FP + k·V (mirrored below FP).
- **Disarm:** at a close back at or past FP.
- **H1 trigger:** a close beyond the previous 5 bars' low (or high) while still on the displaced side of FP.
- **Per-trade rules:** one position at a time; no averaging, martingale or scaling; cooldown 5 bars after an exit.
- **Trade limits:** at most M trades per session; daily loss stop at −3·S points.

## 4. Frozen baseline and the declared comparison set (6 configurations)

| ID | Definition |
|---|---|
| **P0 (baseline)** | FP-A, k = 0.15, s = 0.08, **r = 1.0**, n = 5, **M = 3**, H1, no news filter |
| P1 | P0 with r = 1.5 |
| P2 | P0 with r = 2.0 |
| P3 | P0 with M = 1 (low frequency) |
| P4 | P0 with M = 10 (higher frequency) |
| P5 | P0 with FP-B |

No other configuration is run. All six are reported in full, failures included.

## 5. Execution cost levels

| Level | Effective quotes used for every fill and trigger |
|---|---|
| **base** | the recorded bid and ask |
| W25 | bid − 0.25·spread, ask + 0.25·spread (each side worse by 25% of the prevailing spread) |
| W50 | bid − 0.50·spread, ask + 0.50·spread |
| W25+slip | W25, and market fills (entry, stop, time exit) 0.25 points further against the trade |

Each trade reports three numbers:
- **gross** = (exit mid − entry mid) × direction, using the mid at the two fill ticks. This is a decomposition only, never a fill price.
- **net** = (exit fill − entry fill) × direction.
- **spread/execution cost** = gross − net.

## 6. Analyses (baseline at base cost unless stated)

**Breakdowns:**
- by each of the 11 sample weeks;
- by year;
- by NY entry hour;
- long vs short;
- by spread regime (terciles of entry spread across P0 base trades);
- gap-adjacent vs normal (a trade is gap-adjacent if a gap over 60 s occurs between 5 minutes before its signal bar and its exit);
- **early vs late:** the first 6 sample weeks chronologically, against the last 5.

**Metrics:**
- trades, win rate, average win and loss, profit factor;
- net P&L in US100 points;
- maximum intraday and cumulative drawdown;
- longest losing streak;
- spread cost;
- cost sensitivity across all four levels for all six configurations;
- **concentration:** the share of net P&L from the best week and from the best day.

## 7. Conclusion rules (applied mechanically to P0)

**`REJECTED AS A CFD PROXY — DO NOT BUY CME DATA FOR THIS HYPOTHESIS YET`** if P0 net P&L at base is ≤ 0.

**`CANDIDATE ONLY — REQUIRES CME MNQ CONTRACT-LEVEL VALIDATION`** only if every one of these holds:
1. P0 net > 0 at base (actual bid/ask);
2. P0 net > 0 in more than half of the sample weeks that had trades;
3. at least 4 of the 6 configurations have net > 0 at base, so the result does not depend on one parameter choice;
4. P0 net > 0 at **W25** (modestly worse execution);
5. P0 net > 0 after excluding gap-adjacent trades;
6. the best week contributes less than 50% of P0 net, and the best day less than 30%.

**`INCONCLUSIVE`** otherwise.

The word "edge" is not used in any outcome. Even a CANDIDATE result proves nothing about MNQ futures or prop-firm payouts.

## 8. Phase 2 and prop firms

- **Phase 2:** a `CONTINUOUS NQ SCREEN ONLY` plan on London Strategic Edge is prepared, but not run, **only if** §7 returns CANDIDATE.
- **Prop firms:** no account type is recommended at any stage of this screen.

## 9. Amendment log

| Date | Experiment ID | Change | Results viewed before the change? |
|---|---|---|---|
| — | — | none | — |
