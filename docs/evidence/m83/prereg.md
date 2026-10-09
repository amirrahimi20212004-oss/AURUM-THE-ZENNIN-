# M83 PRE-REGISTRATION

Written before any M83 result was examined, and before the M82 cross-asset
session test (already running at the time of writing) was opened.

## Subject

The sole survivor of M80-M82:
`distance_from_prev_low` (= C_t - L_t-1) -> negative forward return,
measured on contamination-free labels (anchored C_t+1, M81).

## Horizon selection — fixed now to prevent cherry-picking

M82 found the effect peaks at h=3. Selecting h=3 *because* it is strongest
would be post-hoc selection. Therefore **every criterion below must hold at
BOTH h=3 (15 min) and h=12 (60 min)**. A criterion passing at one horizon and
failing at the other counts as FAILED.

## Reference value

The full-corpus XAU/USD IC at each horizon is the reference. Retention is
`|IC_subset| / |IC_reference|`.

## Grades (user-specified; recorded verbatim, not reinterpreted)

- **A** — sign preserved everywhere; retention >= 70%; survives session removal;
  survives instrument removal; survives market-type removal. Economics may still
  be insufficient.
- **B** — sign preserved; one dependency remains; no reversals.
- **C** — depends on a specific session, regime or instrument.
- **D** — sign reversal anywhere.
- **F** — disappears after removing one dependency.

## Operational definitions, fixed now

- **Sign preserved**: same sign as the XAU/USD full-corpus reference.
- **Sign reversal**: opposite sign in any partition with n >= 5,000. Partitions
  below that size are reported as UNDERPOWERED and cannot trigger a reversal,
  because a near-zero effect in a small sample flips on noise alone.
- **Disappears**: retention < 30%, or sign reversal, in a partition with
  n >= 5,000.
- **Dependency**: a partition whose removal drops retention below 70%.
- **Survives session removal**: the non-New York subset preserves sign AND
  retains >= 70% at both horizons.
- **Survives instrument removal**: preserves sign on EUR/USD AND NAS100
  individually.
- **Survives market-type removal**: preserves sign within 24h-OTC (XAU, EUR)
  AND within exchange-traded (NAS100).

## Phase 4 — directional symmetry: what each outcome means

- If `distance_from_prev_low` survives and `distance_from_prev_high` does not,
  the mechanism is **asymmetric** and specific to the low side.
- If both behave alike, the effect is **generic short-horizon reversion** and
  the "low" framing carries no information.
Neither outcome is preferred; both are reported.

## Phase 7 — economics use MEASURED numbers only

From M77, replicated on two independent samples:
- round-trip friction **0.25 price units** (spread 0.15 + 2 x slippage 0.05)
- realised payoff **+1.750R / -1.193R**, not the designed 2:1
- **~46%** of stops overshoot by >= 0.15R
Break-even win rate is therefore **40.5%**, not 33.3%. Both the raw
friction/edge ratio and the ratio inflated by realised loss (1.193/1.000) are
reported. No theoretical spread, no vendor marketing figure.

## Prohibited in M83

No new features, thresholds, signals, optimisation or parameter search. M83 may
only subtract explanations from an existing effect.
