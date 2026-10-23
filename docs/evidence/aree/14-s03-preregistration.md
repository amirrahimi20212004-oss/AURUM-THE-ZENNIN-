# AREE S03 — Preregistration: Month-End Last-Hour US-Index Pressure (EXPLORATORY)

**Status: FROZEN for review.**
- The sha256 is pinned in `apps/core/scripts/research/aree/s03_month_end.py`.
- `run` refuses unless the hash matches **and** `AREE_S03_APPROVED`
  equals it (the owner's approval). It refuses before any data is loaded.
- **No S03 outcome has been computed.**

**Target market (RE-19 statement):**
- **Instrument:** US500 via CME **ES.F**, with US100 via **NQ.F** as
  secondary.
- **Execution venues:** CME futures, or FTMO US500.cash.
- **Entry:** 15:00:00 ET. **Exit:** close of the 15:59 bar (16:00:00 ET).
  Intraday.
- **SPY and QQQ are supporting evidence only.** They neither decide nor
  substitute for the target.

**Evidence status: EXPLORATORY.** Every 2008–2022 US-index intraday window
is SEEN in the exposure ledger:
- X06: ORB all-day outcomes on ES, NQ and ETFs;
- X07: P904's unconditional 15:30–16:00 close windows on all days,
  including month-ends.

Confirmation can come only from forward months (≥ 2026-10).

## 0. Already seen (disclosed)

| item | seen | by |
|---|---|---|
| Unconditional close-window (15:30–16:00) index returns 2008–2026, every day | yes | P904 A1/H2 (X07) |
| SPY−TLT month-end 5-session windows | yes | P904 H1 (X07) |
| Data properties of ES.F/NQ.F 1m 2016–2022 (coverage, clock, volume, contract switching) | yes | `s03_provenance.json`, §2 |
| S03 signals on real data | computed in the causality audit; values not inspected | `s03_causality_audit.json` |
| **The S03 relation** (month-end last-hour return conditioned on month-to-date stock–bond drift) | **no** | — |
| Synthetic power and falsifier behaviour | yes | `s03_power.json` |

## 1. Claims, kept separate

| claim | statement | S03 can say |
|---|---|---|
| A | On the last session of the month, US500's last-hour return is negatively related to month-to-date stock−bond drift | SUPPORTED (EXPLORATORY) / NOT SUPPORTED |
| B | The relation is specific to month-end (absent on control days) and survives the falsifiers. That is the signature of calendar rebalancing | CONSISTENT (EXPLORATORY) / INCONSISTENT / UNRESOLVED |
| C | Tradeable after costs and prop rules | descriptive only |

## 2. Data

Verified in `s03_provenance.json` and `09-s02-data-provenance.md`. The
summary of `s03_provenance.json` is in §2a.

- **ES.F, NQ.F:** vendor 1m, 2016–2022, continuous contract (vendor roll,
  undocumented).
- **SPY, QQQ:** 1m (S01 cache).
- **SPY, TLT:** daily, with distributions; total returns (`09`).
- **No bar is filled.**
  - An event day needs the 15:00 bar, the 15:59 bar, and ≥ 55 of the 60
    minutes.
  - Variant windows apply the same 90% rule.
  - This rule is outcome-independent, and drops are logged.
- **Calendar:** the NYSE rule calendar.
  - Early-close days (13:00) have no 15:00–15:59 RTH window and drop
    automatically.
  - Disclosed calendar look-ahead: none for month-end placement. The last
    session of a month is known ex ante; Oct 2012 is outside 2016–2022.

### 2a. Provenance findings (`s03_provenance.json`, before freezing)

| check | ES.F | NQ.F |
|---|---|---|
| Span | 2016-05-31 → 2022-12-30 (1,660 NYSE sessions; about 80 month-ends) | same |
| Sessions with no RTH bars | 0 | 2 (2020-02-28, a **month-end event day**, and 2020-03-02). They drop under §2's rule |
| Complete 15:00–15:59 window | 1,643 / 1,660 | 1,635 / 1,660 |
| Duplicates, OHLC violations | 0, 0 | 0, 0 |
| Clock (best lag vs SPY/QQQ, 280 sampled sessions) | **0 in 280 / 280** | **0 in 280 / 280** |
| Median RTH volume per minute, by year | 1.7k–2.9k contracts: plausible. The earlier "11 contracts" (`11` §2) was one isolated bar | 0.3k–1.0k |
| Bars 16:00–16:14 ET | present (1,647 sessions) | present |
| Intraday futures/ETF basis jumps | median 2.4 bp. Largest are March 2020 circuit-breaker days (519 bp on 2020-03-16) | median 2.2 bp. 2018-09-14 shows 27.7 bp **near the quarterly roll**: a possible mid-session contract switch. **Rolls never fall on month-end days**, so the S03 window is unaffected; recorded |

**Volume is not used by S03.**

## 3. Definitions (`s03_core.py`)

- **Event days:** the last NYSE session of each month.
- **Control days:** sessions 5 … n(m)−4 of each month (1-based), i.e.
  more than 4 sessions from either month boundary.
- **Signal:** x(d) = ln TR_SPY[d−1]/TR_SPY[E(m−1)] − ln TR_TLT[d−1]/TR_TLT[E(m−1)].
  - The latest input is 16:00 ET on d−1. Entry is 15:00 ET on d, 23
    hours later.
  - Signals read through `s02_core.View`, which raises on index ≥ d.
  - The real-data poison audit gives 0 violations
    (`s03_causality_audit.json`).
- **Outcome:** y(d) = ln close(15:59 bar) − ln open(15:00 bar), on the
  instrument under test.
- **Prediction:** β < 0 (equities outperformed, so funds sell equities
  into the close).

**Feature availability:**

| input | latest source timestamp | decision |
|---|---|---|
| E(m−1), d, month-end and control flags | NYSE rules (ex ante) | any time |
| TR_SPY, TR_TLT through d−1 (closes and ex-dates ≤ d−1) | 16:00 ET, d−1 | entry 15:00 ET, d |
| Variant x′: x + the target's own return 09:30 → 14:59 on d | close of the 14:59 bar | entry at the open of the 15:00 bar |
| Variant trailing-21 signal | 16:00 ET, d−1 | 15:00 ET, d |

No future flow, auction print, settlement price or post-15:00 bar enters
any signal.

## 4. Tests (primary: ES.F, 2016–2022; Holm k = 2, one-sided α = 0.05)

| id | test | statistic |
|---|---|---|
| **A1** | β < 0 on event days | OLS y on x; Newey–West HAC, lag 3 months |
| **B1** | β(event) − β(control) < 0 | influence functions summed by month for both slopes; Newey–West (lag 3) on the monthly difference |

**Falsifiers.** They fire only on significant contrary evidence, using
`s02_core.falsifier_verdicts` (|t| ≥ 2.45, or the stated rule), shared
with S02 and unchanged:

| id | test | fires if |
|---|---|---|
| F1 | Last month's event signal predicts this month's event return | \|t\| ≥ 2.45 |
| F2 | Control-day slope (a generic last-hour reversal on every day) | t ≤ −2.45 |
| F3 | Excluding the crisis months (2008-09 → 2009-06, 2020-02 → 2020-06, 2022) | β ≥ 0 |
| F4 | Six variants: 15:30–15:59; 14:00–15:59; day E−1; the other index (NQ for ES); the signal plus same-day move to 14:59; a trailing-21 signal | fewer than 5 of 6 have β < 0 |
| F5a | Symmetry (x > 0 vs x ≤ 0 slopes) | either side t ≥ 2.45 |
| F5b | Dose (top vs bottom x-quintile event returns) | t ≥ 2.45 |
| F9 | Quarter-end interaction | t ≥ +2.45 (weaker at quarter-ends) |
| F6 | legs | **not applicable** (single-index outcome); its inputs are set neutral, and that is recorded |

**Secondary and supporting** (reported, never gating claims about the
target):
- NQ.F 2016–2022: the full analysis.
- SPY 2008–2022 and SPY 2008–2015 (pre-futures): the full analysis.
- **Supporting results can only lower confidence.** A target result
  contradicted by SPY over the overlapping years is reported as a
  conflict.

**Claim status** (mechanical, `s03_month_end.status`):
- A not supported → B NOT EVALUATED.
- A falsifier fires → B INCONSISTENT.
- B1 Holm-significant and no falsifier fires → B CONSISTENT.
- Otherwise → B UNRESOLVED.
- **Overall: EXPLORATORY.**

## 5. Effect target, power, dependence

**Target: correlation ρ = −0.15** between x and the last-hour return,
fixed independently of costs (MP-6).

**Dependence and frequency:**
- one event a month;
- months are the HAC unit;
- control days are aggregated by month, so their within-month dependence
  (shared month-to-date signal) cannot inflate their weight;
- ES and NQ (and SPY) are the same market on the same days, **not
  independent evidence**.

**Power** (`s03_power.py`, synthetic, 1,500 runs per row; same estimators
and falsifiers):

| sample | true ρ | A1 | B1 | battery passes | P(B CONSISTENT) |
|---|---|---|---|---|---|
| ES, ~80 months | 0 | 0.040 | 0.043 | — | 0.036 |
| ES, ~80 months | **0.15** | **0.34** | 0.33 | 0.78 | 0.31 |
| ES, ~80 months | 0.27 | 0.76 | 0.74 | 0.93 | 0.69 |
| ES, ~80 months | 0.40 | 0.97 | 0.97 | 0.94 | 0.91 |
| ES, generic reversal at all days, 0.27 | | 0.73 | 0.07 | 0.00 | **0.000** |
| SPY 179 (supporting) | 0.15 | 0.55 | 0.53 | 0.91 | 0.50 |

- **MDE** (80%, Holm first step): ρ ≈ 0.31 on ES and ρ ≈ 0.21 on SPY.
- **S03 on the target instrument is underpowered for the target effect.**
  It can detect a large month-end pressure (ρ ≥ 0.3).
- It almost never mistakes a generic last-hour reversal for month-end
  pressure.
- A NOT SUPPORTED result therefore means **not resolvable at ρ < 0.3**,
  not "absent".

**Research-wide multiplicity** (disclosed, not absorbed): X06 and X07
(P904's 48-cell family on these same close windows, and the ORB family).

## 6. Execution cost (all labelled; claim C only)

| component | value | status |
|---|---|---|
| ES.F close-window round trip | 0.409 bp | MEASURED (P904 closespread) |
| NQ.F close-window round trip | 0.266 bp | MEASURED (P904) |
| Futures commission | about 0.45 bp | ASSUMED (ES ≈ $4.5 a round trip on $100–250k notional) |
| FTMO US500.cash | 1.0 bp | ASSUMED (unmeasured; P912 §C pending) |

**Sensitivity:** ×1, ×2, ×5 of each. Also reported: the sign trade
−sign(x) gross and net, events per year (12), worst event.

**Prop feasibility:**
- One trade a month, closed by 16:00 ET. It meets every futures firm's
  flat rule and FTMO's.
- CFDs cannot fill at the closing auction, so they exit on the 15:59 bar.
- **About 12 events a year** cannot be a payout engine. At best it is an
  overlay, or an input to intraday strategies (§7).

## 7. Why this test matters even at low frequency

A month-end close pressure, if real, would matter beyond its own trade:
- it is a **conditioning variable** for every intraday US-index strategy
  in the queue;
- for example, OPEN_DRIFT trades on month-end days;
- for example, C4's last half-hour.

If it fails, the rebalancing family is archived as background research.

## 8. Exact execution command (after review and approval only)

```bash
cd apps/core/scripts/research/aree
python3 s03_month_end.py audit
AREE_S03_APPROVED=<sha256 of this file> python3 s03_month_end.py run
```
