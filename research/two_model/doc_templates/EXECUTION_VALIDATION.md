# Execution Validation

Status of every cost result: **PROVISIONAL**. The free LSE plan has no historical bid/ask, so spread and impact are a
modelled tick allowance, not a measurement.

## 1. Data hygiene (measured)

* 3,363,947 one-minute bars, 2017-04-02 → 2026-11-06. The SHA-256 of both exports matches the vendor's checksum.
  0 bars violate OHLC ordering, 0 are off the 0.25 tick, 0 are non-positive.
* Unadjusted continuous series. Contract switches show as ~1% gaps at the 18:00 ET reopen, observed from the day
  before the roll Thursday (second Thursday) to the Wednesday/Thursday of expiry week (2023-09-13, 2023-12-13,
  2024-03-13, 2024-06-19, 2024-09-18, 2024-12-19, 2025-03-20, … 2026-03-18). Before 2022 the carry was small and the
  switch is not reliably visible. **Mitigation:** sessions from roll−1 to roll+8 calendar days (through expiry Friday)
  are excluded (298 sessions), and prior-day levels require the prior session to be ≤4 calendar days earlier.
* Sessions with <380 of 390 RTH minutes (holiday half-days, outages such as 2022-06-19/21 and 2026-10-09/12) are
  dropped: 2,362 usable sessions, 2,036 tradeable.
* Profile approximation check (Phase 8, `results/profile_check.json`, 20 random sessions, exact profiles built from
  vendor trade prints): tick volume equals 1m volume exactly. 1m-approximated vs exact POC/VAH/VAL median absolute
  error is 0.88 / 0.63 / 0.50 pts, and 85% / 90% / 95% fall within the 5-pt tolerance. The approximation does not
  explain Model B's results.

## 2. Modelled mechanics (identical for strategies and controls)

| Item | Model |
|---|---|
| Entry | market at next 1m open + 1 tick (decision at bar close → ≥1-bar latency) |
| Commission | $4.50 per NQ contract round trip ($1.50 MNQ, i.e. 0.75 pt per MNQ contract) |
| Stop-market | stop − 1 tick; +1 tick if bar range ≥3× median of prior 20 bars (volatility spike); gap through → bar open − 1 tick |
| Limit target / partial | filled only when price trades through by ≥1 tick (queue conservatism); touch = no fill |
| Break-even amendment | triggered by +1R (A: touch; B: partial fill), effective from the next bar |
| Partial fills | Model B is 2 equal halves; position-size effects are linear (no depth data to model impact; ≤10 NQ assumed fully fillable at 1 tick) |
| Time exit | 15:55 ET open − 1 tick |
| Intrabar ordering | pessimistic primary; optimistic bound reported |
| Liquidity constraints / latency spikes | not modelled beyond the spike tick — no depth or latency history |

Ground-truth tests: `tests/test_simulator.py` (14 cases: stop first, through-fill, break-even latency, same-bar
ambiguity, gaps, short mirror, costs, time exit, Model B partial/runner, profiles). All pass. They found and fixed one
real bug (Python `~bool` in the Model B tie-break) before any experiment ran.

## 3. Sensitivity (DEV mean net R; report-only, never used for selection)

{{EXEC}}

Readings:
* Even at **zero cost** no variant has a material positive expectancy (max +0.025R, A3). Costs are not what kills
  these strategies; the absence of a gross edge is.
* Intrabar ordering is immaterial: ≤1% of trades change outcome between the pessimistic and optimistic bounds, so 1s
  resolution would not change any conclusion (the Phase 8 uncertainty is closed).
* Neighbouring stops (20/30 pts; 10/15 pts), a 1R target, the fixed-2R runner and the 3/8-pt tolerance all stay
  negative, so the result is not an artefact of one parameter choice.
* MNQ costs are ~2× heavier in R than NQ costs. This matters for prop sizing, where MNQ is the natural unit.
