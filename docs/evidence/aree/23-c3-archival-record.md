# AREE C3 — Archival Record (owner Decision B, 2026-10-23)

| field | value |
|---|---|
| Experiment | C3: canonical DOC-24 Failed Breakout on XAU/USD, intraday |
| Status | **ARCHIVED. Mechanism UNRESOLVED, not disproven** |
| Outcomes consumed | **none.** No fill, return or R was ever computed for any C3 candidate |
| Reserve status | gold 2009–2015 stays RESERVED (registry C06) and SEEN through GLD (C05). Nothing unlocked |
| Engineering | stopped. Resume only if new information changes feasibility (§6) |

## 1. The hypothesis as specified (DOC-24 v0.1.0-PROPOSED, `486b1d5`)

- **The pattern:** a sweep beyond a reference level (previous day,
  session, or prior swing) → a close back inside → a retest → a
  structural trigger.
- **Gating:** only in `balanced_range` or `compression` regimes **on
  15m** (DOC-24 §3–§4, DOC-17).
- **Exits:** entry at trigger close ± 0.10 ATR, stop 0.15 ATR beyond
  the sweep extreme, target 1.5 R.
- **Invalidation and limits:** I-01, **I-02**, **ATT-01** and **DUP-01**.

## 2. The implementation divergence (preserved, not corrected)

The canonical code (`strategies/failed_breakout`, `0.1.0-research`)
takes the regime from the **5m** event stream. Milestone 9's DOC-10 made
that the activation default. It is **unratified**: there is no ADR, and
DOC-24 and DOC-17 were never updated. Measured signals-only
(`18` §4):
- the 5m and 15m regimes admit setups that overlap with Jaccard 0.42–0.43;
- they embody different hypotheses: about a 100-minute range versus
  about a 5-hour range.

## 3. Unresolved specification items

| rule | spec | code | status |
|---|---|---|---|
| Regime timeframe | 15m | 5m (pipeline) | owner ruling outstanding |
| I-02 regime-change invalidation | specified; scope (span) unspecified | **not implemented** | I-02a (rejection → trigger) proposed; ruling outstanding |
| ATT-01 max 2 attempts per level | specified | **not implemented** (`FP-1214` never read) | open |
| DUP-01 one candidate per (kind, level, direction) | specified | **not implemented** (pipeline leg key only) | open |
| Regime engine | DOC-17 14-input engine | DOC-10 reduced engine, research-default thresholds (B-06) | cannot be reconciled with present code |

**The proposed 15m research implementation:** harness `aree-c3-fbr1`
(`20` §2.6). Not built. Its acceptance would require exact reproduction
of v1 with its additions switched off.

## 4. Counts and power (signals only; `c3_funnel.json`, `information_value.json`)

| | DISCOVERY 2016–19 | VALIDATION 2020–22 |
|---|---|---|
| Structurally valid setups (legs) | 1,966 | 1,430 |
| Removed by the 5m regime gate | 92.1% | 90.9% |
| Emitted → executable (after the FX-fix mask) | 155 → 130 | 130 → 113 |
| 15m-admitted setups (upper bound before I-02 and ATT-01) | 269 | 208 |

**Detection limits:**
- VALIDATION: MDE 0.33 R, power 0.13 at 0.10 R.
- Pooled: MDE 0.23 R.
- The 15m upper bound on the pooled sample gives MDE ≥ 0.18 R.

## 5. Execution-cost limitations

- Cost per trade in R, from planned geometry: base 0.034 R, conservative
  0.099 R, **stress 0.22 R**. Stops are tight, about 18 bp.
- XAU/USD spreads outside 09:30–16:00 ET are **unmeasured**. The vendor
  candle price type (bid / mid / last) is unknown.
- Execution is a 5m OHLC simulation, not tick-accurate, and
  production-equivalence is PROVISIONAL (no replay parity).

## 6. Conditions that would reopen C3 (all required)

1. Owner rulings on the regime timeframe and on the I-02 scope.
2. Measured FTMO XAUUSD spreads by session (Decision D). These fix the
   economic gross threshold.
3. Regime thresholds (B-06) validated, or explicitly accepted as an
   untested component.
4. Harness R1 built, with v1-reproduction parity.
5. A design whose MDE is at or below the cost-anchored threshold. On
   present frequency that likely means **forward** data or more
   instruments, not 2016–2022 XAU alone.

**Preserved artifacts:**
- `15-c3-preregistration.md` (v1, frozen, never run);
- `c3_signals.json`, `c3_funnel.json`, `c3_candidate_manifest.json`,
  `information_value.json`;
- `16`, `18`, `20`;
- the code: `c3_adapter.py`, `c3_exec.py`, `c3_signals.py`,
  `c3_funnel.py`, `c3_information.py`, `c3_run.py` (gated).
