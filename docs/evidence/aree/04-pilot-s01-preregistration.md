# AREE Pilot S01 — Preregistration: conditional research on EDGE OPEN_DRIFT

**Frozen:** 2026-10-22, before any strategy return was computed on any data
in this pilot. Its sha256 is pinned in
`apps/core/scripts/research/aree/pilot.py` (`PREREG_SHA`). `pilot.py run`
refuses to run if this file changes. Any change after the run is a new,
dated experiment (version S01-A1, …), never an edit here.

**Status of this pilot: DISCOVERY ONLY.** It cannot validate anything. Its
strongest possible outcome is `DISCOVERY CANDIDATE`, which means "worth a
separate confirmation preregistration on untouched data". It never means
"edge".

## 0. What was already seen (disclosed)

- **The unconditional rule on this calendar.** P808 measured the opening
  direction drift on QQQ 2008–2026 (+5.3 bp, t 2.99). P911/P912 tested
  the same rule on US500/US100 CFD quotes 2015–2026: INCONCLUSIVE,
  repaired pre-holdout +0.046 R (t 1.78). So 2008–2022 is **not**
  untouched for the unconditional effect. This pilot asks a different
  question: *where* the effect lives, conditionally.
- **Sibling-rule conditional evidence.** P812/P813/P815 found that the
  5-minute ORB (same direction signal, different stop/target) does better
  on large-gap, wide-range mornings and "after quiet". Any gap or range
  finding here is therefore partly a **replication of a prior on a sibling
  rule**, not a naive discovery. It is labelled as such in the results.
- **Data shape only (no returns):** 2008 SPY 1-minute row count (98,154)
  while the download ran. No feature or outcome was computed before
  freezing.
- **Not seen, and structurally unreadable by this pilot** (`lse.guard`,
  tested): 2005–2007 (RESERVED), 2023-01-01 → 2026-09-30 (CONSUMED by
  P911's holdout), ≥ 2026-10-01 (FORWARD).

## 1. Object

**EDGE-OD-V1** — P911 `rules.open_drift` with its defaults, unchanged:
- d = sign(close of bar 4 − open of bar 0), with bar 0 the 09:30 ET
  one-minute bar;
- market entry at the open of bar 5 (09:35:00 ET);
- protective stop 0.5 × D20 from the fill, where D20 is the mean
  high–low range of the 20 prior valid sessions; no target;
- market exit at the open of bar 385 (15:55 ET);
- one trade per instrument per session; flat overnight.

The pilot asks whether a **participation policy** (EDGE-OD-V2 candidate) built
from pre-entry information separates good opportunities from bad ones.
The rule itself is not touched.

## 2. Data

- **Feed:** LSE Vault `/candles`, timeframe `1m`, symbols **SPY** and
  **QQQ** (exchange-traded ETFs with real volume). Raw rows stay outside
  the repository; their sha256 go into `pilot_s01_results.json`.
- **Clock:** vendor timestamps are UTC bar opens, converted with
  `zoneinfo` America/New_York.
- **Session validity (P912 repair rule):** all 390 minutes 09:30–15:59 ET
  present. Nothing is forward-filled. Early closes and outage days drop.
- **Why ETFs, not the CFDs FTMO sells:** HistData (P911's feed) is
  blocked by this environment's network policy. ETFs are the instrument
  P808 measured. Transfer to CFDs or futures is a separate question.

## 3. Partitions (chronological)

| partition | dates | use |
|---|---|---|
| EXPLORE | 2008-01-01 → 2016-12-31 | every cell tested; tercile cut points fixed here |
| CHECK | 2017-01-01 → 2022-12-31 | only explore survivors are read here |
| CONSUMED | 2023-01-01 → 2026-09-30 | refused by the loader |
| RESERVED | 2005-01-01 → 2007-12-31 | refused by the loader; needs a human unlock (ADR-0016) |
| FORWARD | ≥ 2026-10-01 | refused by the loader; confirmation data |

## 4. Costs (round trip bp of price, extra stop slippage bp)

gross 0/0 · optimistic 0.3/0 · **base 1.0/0.5** (primary) ·
conservative 2.0/1.0. One spread per round trip. All four are
**ASSUMED**; none is a measured cost for any venue.

## 5. Feature family (all observable at 09:35:00 ET)

Read only bars 0–4 of the day (through `View(s, 5)`, which raises on any
later bar) and earlier sessions. A feature that lacks history is `None`
and that trade is left out of that feature's test only.

| level | feature | cells tested |
|---|---|---|
| L1 calendar | day of week | Mon, Tue, Wed, Thu, Fri (each vs the rest) |
| L1 | turn of month (first 3 / last 2 **weekdays**, holidays ignored) | tom = 1 |
| L1 | monthly options expiry (3rd Friday) | opex = 1 |
| L2/L4 signal | signal strength \|c4 − o0\| / D20 | low, high tercile |
| L2/L4 | opening 5-minute range / D20 | low, high tercile |
| L2/L4 | path consistency (bars 0–4 closing in direction d) | = 5; ≤ 3 |
| L2 | opening volume / its 20-session mean | low, high tercile |
| L3 environment | overnight gap aligned with d (\|gap\| < 0.1 D20 = 0) | −1, 0, +1 |
| L3 | \|gap\| / D20 | low, high tercile |
| L3 | D20 / D100 (volatility expansion) | low, high tercile |
| L3 | D20/price percentile vs 250 prior sessions | low, high tercile |
| L3 | 20-session trend aligned with d | = 1 |
| L3 | prior session range / D20 | low, high tercile |
| L3 | prior session return aligned with d | = 1 |
| L4 | 09:34 close vs prior extreme (+1 beyond in d, −1 beyond against) | +1; −1 |
| L4 | SPY and QQQ signals agree | = 1 |

**31 cells.** No interactions are tested in S01 (§9).

**Deferred, not tested:** FOMC days. The repository's calendar covers only
2016+; typing 2008–2015 dates from memory would fabricate data (P-11).
CPI/NFP days: same reason.

## 6. Tests and decision rule (mechanical, `pilot.evaluate`)

**Leakage gate (before any statistic).** On real 2010 sessions, every bar at
or after bar 5 is overwritten with 1e9. The trade and the entire feature
vector must be identical. If not: `INVALID IMPLEMENTATION`, nothing else
runs.

**Stage 1, EXPLORE.**
- For each cell: diff = mean net R (base) in the cell − mean outside it.
  OLS on an indicator, with a CR1 standard error clustered by date.
  Two-sided p.
- **Holm across all 31 cells.** A cell with Holm p < 0.05 becomes a
  candidate.
- Policy direction: diff > 0 → *participate only in the cell*;
  diff < 0 → *exclude the cell*.

**Stage 2, gates for each candidate.** All of these must hold:
1. EXPLORE: the policy beats **matched random abstention** (the same
   number of trades kept at random, 2,000 draws), p < 0.05.
2. CHECK: the diff has the same sign, with one-sided p < 0.05 after
   **Holm across the candidates**.
3. CHECK: the policy beats matched random abstention, p < 0.05.
4. CHECK: the policy mean under conservative costs is > 0.
5. CHECK: the policy's conservative-cost **total** R is above the
   unfiltered rule's conservative-cost total R. A higher expectancy that
   loses total return does not pass.
6. CHECK: at least 40 trades a year (SPY + QQQ pooled).
7. The policy is net positive (base) in ≥ 60% of calendar years, in both
   EXPLORE and CHECK.

All seven pass → **DISCOVERY CANDIDATE**. Otherwise → **NOT SUPPORTED**,
with the failed gates listed. No cell clears stage 1 → the pilot's
answer is "no detectable single-feature conditional structure at this
power".

**Reported, not gated:**
- unconditional V1 results by partition and cost;
- the block-bootstrap CI;
- maximum drawdown;
- the forward trades and years needed to confirm the CHECK effect at
  80% power.

## 7. Economic minimums

The pilot is judged against these minimums:
- **P911/P907's +0.02 R:** the minimum economically meaningful edge.
- **P912's break-even, 3.29 bp:** the round-trip cost at which the
  repaired CFD rule breaks even.

A DISCOVERY CANDIDATE whose CHECK base mean is below +0.02 R is reported
as economically marginal, whatever its p-value.

## 8. What a result can and cannot mean

- A DISCOVERY CANDIDATE is not validated. It is eligible for its own
  confirmation preregistration. That confirmation would use either:
  - FORWARD data, or
  - the RESERVED 2005–2007 data, after a human unlock.
- NOT SUPPORTED does not reject the OPEN_DRIFT hypothesis.
- No result here changes H1's P912 status (INCONCLUSIVE). It does not
  affect the pending FTMO cost measurement either.

## 9. Research budget

- **S01 is one run.** Any re-run with changed features, cut points or
  gates is S01-A*n*. It is logged in the methodology ledger and counts
  toward the family's trial total.
- **Interactions** may be tested only in a later preregistration, and
  only between S01 DISCOVERY CANDIDATEs that have a stated economic
  rationale.
- **Budget for the OPEN_DRIFT conditional family:** at most 3 further
  preregistered runs before the family is archived or confirmed.
