# AREE — Early Research-Feasibility Screen (owner Decision C) and Re-ranking (Decision E)

**Code:** `feasibility.py`, about 150 lines, one pure function `screen()`.
**Tests:** `test_aree_feasibility.py`, 5 tests.
**Application:** `feasibility_candidates.py` → `feasibility_screen.json`.

**When it runs:** before any implementation and before any outcome test.

## 1. Inputs (all declared; none observed)

| # | owner criterion | field(s) |
|---|---|---|
| 1 | target instrument, intraday compatibility | `intraday_executable`, `aurum_market`, `instrument` |
| 2 | plausible opportunity frequency | `events_per_year` with `frequency_source` (signals-only count, or a stated structural estimate) |
| 3 | effective independent sample | `historical_years`, `cluster_m_star`, `icc` → n_eff = n / (1 + (m* − 1)·ICC) |
| 4 | minimum detectable economically meaningful effect | `event_sd`, `plausible_effect` (declared prior ceiling) → MDE = 2.80·SE, compared with the plausible effect and with cost |
| 5 | execution-cost uncertainty | `cost_low`, `cost_high`, `cost_status` (MEASURED / ASSUMED / UNKNOWN) |
| 6 | data exposure, independent validation | `data_available`, `guard_ceiling` (from guard2), `unread_period_available` |
| 7 | implementation complexity | `effort_days` |
| 8 | information gain per unit effort | bits = ½·log2(1 + τ²/SE²) with the declared `prior_sd` τ, divided by `effort_days` |
| 9 | value even if it fails | `value_if_fails` (reported alongside the class) |

**There is no outcome field.** A test fails if any field name suggests
returns, P&L, profit, expectancy, Sharpe, outcome, result or win rate.

Prior SEEN evidence may bound the declared plausible effect. It must be
labelled in `notes`, and it can only *lower* a candidate's prospects.
**Protected-data outcomes can never enter.**

## 2. Classes (first rule that fires; the order is part of the spec)

| order | class | rule |
|---|---|---|
| 1 | **Not worth further work** | outside Aurum's intraday scope |
| 2 | **Requires better data** | data unavailable, or guard2 DENIED |
| 3 | **Scientifically interesting but economically unsuitable** | plausible effect ≤ measured mid cost, **or ≤ the lowest cost when costs are unmeasured** |
| 4 | **Requires cost measurements** | costs not MEASURED and the cost band ≥ ½ the plausible effect |
| 5 | **Requires forward evidence**, or **not worth further work** | historical MDE > plausible effect: forward data can detect it within 3 years, or it cannot (not worth further work) |
| 6 | **Researchable now** | otherwise, ranked by bits per effort day. If capped at EXPLORATORY with no unread period, confirmation is forward-only |

**Rule 3 was corrected during its first application (RE-37).** It
originally compared the effect with the *midpoint* of an assumed cost
band, so an unmeasured cost could condemn a candidate. Now only a
measured midpoint, or the cheapest plausible cost, can.

**Calibration:** fed only what was known about C3 before its outcomes,
the screen returns "requires cost measurements" (test). It would have
stopped C3 before the adapter work.

## 3. Re-ranking after S03 (`feasibility_screen.json`)

| candidate | class | key reason |
|---|---|---|
| **C2 / S03** month-end last hour | **closed** by its own exploratory run (`22`) | NOT SUPPORTED; non-executable gross (+0.18 bp); about 11 events a year |
| **C3** gold failed breakout | requires cost measurements, **and archived** (`23`) | cost band 0.03–0.22 R versus a plausible 0.15 R |
| **C4** market intraday momentum (ES) | **not worth further work** | historical MDE ρ 0.069 > plausible ρ 0.03 (bounded by SEEN P904 A1, t +0.71). Forward detection would take about 35 years |
| **C5** OPEN_DRIFT (FTMO US500/US100.cash, pooled as in P912) | **requires cost measurements** | plausible 0.05 R inside an unknown 0.02–0.12 R cost band. P912's frozen gate: terminate if the lower 90% bound of round-trip cost > 3.29 bp. **Read-only quotes give the spread, a lower bound on cost, so they can terminate C5 but never confirm it** (slippage needs fills, which Decision D excludes). No historical sample remains (SEEN or CONSUMED), so any confirmation is forward-only |
| **C1** FX month-end fix | requires better data | registry C10 PROTECTED (PEI-Q1) |
| **Unread-period candidates** (FX outside the fix 2008–2015; EU/JP indices before 2016) | requires better data | vendor intraday coverage unverified. This is the **only** historical route to discovery *and* validation both unseen |

**Nothing is researchable now.** Every live candidate is blocked on
measured costs or on data availability. That is an honest finding about
the programme, not a failure of the screen.

## 4. Next three priorities

| # | priority | why it ranks here | owner / AREE |
|---|---|---|---|
| 1 | **FTMO read-only cost measurement** (`25`) | unblocks C5 at once (P912 gate), fixes C3's economic threshold, and replaces the 1 bp FTMO assumption used in S03. It consumes no hypothesis and no data partition | owner collects; AREE analyses (`ftmo_quotes.py`, ready) |
| 2 | **Unread-data coverage audit** | find instrument-periods with vendor intraday coverage and no registry cell: FX outside the fix 2008–2015, GER40/UK100/JP225 before 2016. Coverage counts only, no prices. Each verified period moves candidates from "requires better data" to screenable with **independent** validation | AREE |
| 3 | **Apply P912's frozen cost gate to C5 OPEN_DRIFT** | one comparison: measured US500/US100.cash 09:35 and 15:55 spreads against 3.29 bp. With read-only data this can only **terminate** C5 (spread > break-even). If spreads are below it, C5 stays unresolved: fills would be needed, outside Decision D. It closes the last drift family cheaply, or narrows it | AREE, after priority 1 |

**Deliberately not prioritised:**
- C4: a seen null.
- C2/S03: closed.
- C3: archived.
- C1: PEI-Q1's.
- Any new narrative hypothesis that does not pass the screen.
