# TPI Stage I: Frozen Event Definitions (committed BEFORE the catalogue is built on any market data; 2026-11-17)

**Authority.** Owner message "AUTHORISATION: TPI STAGE I — OUTCOME-BLIND TRAP EVENT CATALOGUE".

**Source.** The definitions implement `TPI_RESEARCH_ARCHITECTURE.md` §4.1–§4.2 exactly. Where §4.1 left a detail open,
the resolution is stated below (marked **R#**), made before any data was processed, and applied unchanged. There is
no parameter sweep and no tuning. Each parameter has one value.

## 1. Data, sessions, protections

| Item | Rule |
|---|---|
| Segments | **2010-06-07 → 2016-12-30**: CME NQ.FUT 1m, calendar front (`jdata.calendar_front` / `front_minutes`). **2017-04-03 → 2021-12-31**: CME NQ.c.0 1m |
| Protection | Every loader asserts all timestamps < 2022-01-01 UTC. A path guard refuses the 10 protected mbp-1 files, the 8 protected LSE tick files and any file whose name carries a 2022+ date. No mbp-1 or tick file is opened in Stage I; only coverage metadata (file name, start time, duration) is read |
| Trading day | CME rule: a bar starting ≥ 18:00 ET belongs to the next day |
| RTH | 09:30–15:59 ET, 390 one-minute bars. The bar time is the bar **open** (Databento `ts_event`). An event at bar index j is known at the bar's close, `t_event = open(j) + 60 s` |
| Overnight (ON) | The trading day's Globex bars before 09:30 ET |
| Session exclusions | (a) < 380 RTH bars. (b) 2017–2021: more than one `instrument_id` within the trading day (ON + RTH). (c) Sessions without 20 prior included sessions (no volatility unit) |
| Prior-day levels | PD and VA are **disabled** (not generated) on a session whose prior included session is a different contract (2010–2016 `contract_change`; 2017–2021 `instrument_id` differs) or is not the immediately preceding trading day in the data (**R1**) |
| Missing minutes (**R2**) | Internal gaps: a flat bar at the previous close with volume 0, flagged `imputed`. Leading gaps (before the first traded minute) stay empty, and no rule fires on them. **No backward fill** (it would leak a later price) |

## 2. Volatility units (point in time)

* **u30** = median of non-overlapping 30-min RTH ranges (13 per session) over the 20 prior included sessions.
* **u1** = median 1-min true range over the same sessions. Within a session, TR = max(h, c₋₁) − min(l, c₋₁); the first
  bar uses h − l.

## 3. Reference levels

| Type | Price | Side tested (**R3**) | Available from (bar index) | Arming bars from |
|---|---|---|---|---|
| PD_H / PD_L | Prior RTH session high / low | H: upside; L: downside | 0 | 0 |
| ON_H / ON_L | Overnight high / low | as above | 0 | 0 |
| VAH / VAL | Prior RTH value area: 1m volume at the 1m **close** price (tick bins), POC + 70% expansion with Aurum's frozen `engine._value_area` algorithm (copied verbatim; identity tested) | as above | 0 | 0 |
| OR30_H / OR30_L | High / low of bars 0–29 | as above | 30 | 0 |
| SWING_H / SWING_L | 15-min RTH bars (09:30-aligned). Pivot j: high strictly above the 2 bars on each side (low mirrors). Confirmed at the close of 15m bar j + 2 | as above | 15·(j + 3) | 15·j |
| SESSION_H / SESSION_L | Running RTH high (low) of all **previous** bars of the session (**R4**: the level is the value at the breach; between events it rises silently with new highs while not armed) | as above | 1 | 0 |

**R3.** High-type levels are tested for upside breaches only; low-type levels for downside only. "Downside mirrors"
in §4.1 is read as the mirror for low levels.

## 4. Breach-episode state machine (one per level instance and side; upside shown)

Parameters: **A = 0.5·u30**; tick = 0.25.

| State / event | Rule |
|---|---|
| ARMED | A bar close ≤ L − A at or after the arming start, after the previous episode ended |
| BREACH (episode opens; not a row) | First bar i ≥ availability, while armed, with high ≥ L + 1 tick. L is fixed for the episode |
| **ACCEPTANCE** | Within bars i … i + 30 (**R5**: the breach bar plus 30 bars), 5 consecutive closes ≥ L + 1 tick, reached before any failure. Event at the 5th close |
| **FAILED_BREAKOUT** | Within bars i … i + 30, a close ≤ L − 1 tick before acceptance (the breach bar itself counts) |
| **BREACH_UNRESOLVED** | Neither by bar i + 30. Event at bar i + 30; the episode ends (**R6**: a later acceptance needs re-arming) |
| **FAILED_ACCEPTANCE** | After ACCEPTANCE at bar a: a close ≤ L − 1 tick within bars a + 1 … a + 60 |
| **ACCEPTANCE_HELD** | No such close by bar a + 60. Event at a + 60 |
| **RECLAIM** (**R7**) | After FAILED_ACCEPTANCE at bar f: 5 consecutive closes ≥ L + 1 tick within bars f + 1 … f + 60. Event at the 5th close. If none, no row is written. The FAILED_ACCEPTANCE row never records whether a reclaim followed (that would be hindsight) |
| *_CENSORED | The session ends before the state resolves: BREACH_CENSORED, ACCEPTANCE_CENSORED |

After any terminal event the level is **disarmed**. A new episode needs a new arming close (≥ A away). Downside
episodes mirror every inequality.

## 5. Touches, repeated tests, sweeps, weakening (fixed levels; SESSION excluded, **R8**)

| Concept | Rule |
|---|---|
| Touch bar | high ≥ L − 1 tick (upside levels) |
| Touch episode | Starts at a touch bar; ends when a later close ≤ L − A occurs (the separating excursion). Counted from the arming start |
| Reaction r_k | (L − minimum low between the last touch bar of episode k and the first touch bar of episode k + 1) / u30 |
| **REPEATED_TEST** row | At the first touch bar of every episode k ≥ 2 that is at or after availability. Fields: test number, the last ≤ 3 reactions, `weakening` |
| `weakening` | The episode is test ≥ 3 and r_{k−2} > r_{k−1} (strictly decreasing over the last 3 tests) |
| `prior_touch_count` (on breach rows) | Touch episodes strictly before the breach episode (for SESSION: computed with L fixed at the breach value) |
| **Liquidity sweep** | FAILED_BREAKOUT with prior_touch_count ≥ 2 (subtype `LIQUIDITY_SWEEP`) |
| **Fatigue break** | ACCEPTANCE whose breach episode is a test ≥ 3 with `weakening` (subtype `FATIGUE_BREAK`) |

## 6. Displacement and rapid rejection (level-free)

| Concept | Rule |
|---|---|
| **DISPLACEMENT** | At bar i, the smallest k ∈ {1, 2, 3} such that bars i − k + 1 … i have net move c_i − o_{i−k+1} ≥ 3·u1 (or ≤ −3·u1) and c_i lies in the extreme quarter of the run's range. The run must start after the previous displacement's last bar (**R9**, non-overlapping) |
| **RAPID_REJECTION** | Within bars i + 1 … i + 10, a close at or beyond the 50% retracement of [run open, extreme]. The extreme is the running high (up) up to the previous bar (**R10**, causal) |
| **DISPLACEMENT_HELD** | No such close by bar i + 10. DISP_CENSORED if the session ends first |

## 7. Cross-market divergence (2017–2021 only; **R11**)

For breach-based rows at PD, ON, VA and OR30 levels:
* ES analogous levels are built with identical rules from the LSE ES (S&P 500) 1m bars.
* `es_divergence` = True if ES has **not** traded ≥ its analogous level + 1 tick (mirror for lows) at any RTH bar
  from the level's availability up to and including NQ's breach bar.
* NA when: the ES session is missing or has < 380 bars; the day is an expiry-week day (prior Friday → expiry Friday;
  the ES roll minute is unverifiable, as in H-XI-1 Stage 0); the ES level is unavailable; or for SWING/SESSION levels.

## 8. Positioning-inference fields (all rows from breach episodes; computed from bars ≤ the event bar)

| Field | Definition | Label |
|---|---|---|
| `beyond_lo`, `beyond_hi` | Price range traded beyond L during [breach bar, event bar] | OBSERVED |
| `tv_beyond` | Σ bar volume × fraction of the bar's range beyond L (fraction = (h − L)/(h − l), clipped to [0, 1]; for h = l, 1 if beyond) over [breach bar, event bar] | PROXY |
| `vwap_beyond` | Volume-weighted midpoint of the beyond-L part of each bar | PROXY |
| `underwater_u1` | For FAILED_BREAKOUT / FAILED_ACCEPTANCE: side · (vwap_beyond − event close) / u1 | PROXY |
| `tv_cohort` | FAILED_BREAKOUT / FAILED_ACCEPTANCE: = tv_beyond. RECLAIM: volume traded on the inside of L over [failed-acceptance bar, event bar] (same approximation). RAPID_REJECTION: volume traded beyond the 50% retracement price over [run start, event bar − 1]. Otherwise NA | PROXY |
| `cohort` | Event type → cohort map (§9) | INFERRED |
| `trap_role` | TRAP / CONTROL / INTERMEDIATE / STATE / CENSORED | INFERRED (for TRAP) |

**No field in Stage I is INTERPRETED.** Interpretation requires Layer 3 evidence, which is not authorised.

## 9. Cohort map (INFERRED; never a statement of actual positions)

| Event | trap_role | Cohort (inferred) |
|---|---|---|
| FAILED_BREAKOUT (upside / downside) | TRAP | Breakout buyers / sellers who entered beyond L; plus stop holders beyond L if LIQUIDITY_SWEEP |
| FAILED_ACCEPTANCE | TRAP | Confirmation (late) breakout entrants who joined after acceptance |
| RECLAIM | TRAP | Premature reversal traders who faded the failed acceptance |
| ACCEPTANCE with FATIGUE_BREAK | TRAP | Level defenders (passive liquidity / reversal traders at L) |
| RAPID_REJECTION | TRAP | Displacement chasers |
| ACCEPTANCE (other), ACCEPTANCE_HELD, BREACH_UNRESOLVED, DISPLACEMENT_HELD | CONTROL / INTERMEDIATE | None primary (accepted-break and unresolved controls for Stage II) |
| REPEATED_TEST | STATE | Level defenders (vulnerability state, not a trap) |
| DISPLACEMENT | INTERMEDIATE | — |
| *_CENSORED | CENSORED | — |

PD-level rows carry "prior-day high/low traders". OR30 rows carry "opening-range breakout traders on the wrong side".
VA rows carry "out-of-value acceptance traders".

## 10. Not implemented in Stage I (no frozen definition exists)

* M4 late momentum entrants ("final leg", "last pullback extreme" are undefined).
* M13 CFTC crowding (external data).
* M14 (covered by ON levels).
* M15 (blocked).
* The Layer 2 "flow/liquidity change" row of §4.1: it is an order-flow calculation, and Stage I forbids those.
  Stage I records order-flow **coverage** only.

## 11. Overlap, duplicates, coverage (metadata only)

| Item | Rule |
|---|---|
| Coincident-level cluster | Rows in the same session, side, event type and event bar whose levels lie within 1 tick. Primary = first in precedence PD > ON > VA > OR30 > SWING > SESSION |
| Overlap count | For TRAP rows: the number of other TRAP rows in the same session whose [breach/start bar, event bar] intersects |
| Repeat visit | Episode number for the level and side within the session |
| Order-flow coverage | From `held_mbp1_dev_file_stats.csv` (587 DEV E1 pieces; start, duration) merged per session (gaps ≤ 1 s joined), and the 20 Stage-A full RTH sessions (`STAGE_A_MANIFEST.csv` UTC bounds). Per row: `cov_source`, and seconds of continuous coverage before and after `t_event` (`cov_pre_s`, `cov_post_s`) |
| **E1 exposure** | The 681 E1 Stage-1 signals (`stage1_features.csv` keys s, k, dir; dates from `cme_dev_bv2va_signals.csv`). A VA FAILED_BREAKOUT matches when it has the same date and fade direction and \|(event bar + 1) − k\| ≤ 5 minutes. **Every E1 signal, matched or not, is listed separately as PREVIOUSLY SELECTED AND OUTCOME-EXPOSED. It is never an independent sample.** Rows inside E1 windows or Stage-A sessions are flagged `exposure` = `E1_OUTCOME_EXPOSED_WINDOW` / `STAGE_A_OFI_UNBLINDED` |

## Amendment A1 (2026-11-17, before any catalogue output existed)

The first build aborted at load: 21 of the 681 E1 signal session ids (`s`) are missing from
`cme_dev_bv2va_signals.csv`, so the s → date map in §11 was incomplete. The map now comes from
`ie_session_order.csv` (the E1 Stage-1 session order file). It covers all 681 signals and agrees with the old file on
every one of the 588 shared ids. This is a metadata source change only; no event definition or parameter changed.
