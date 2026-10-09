# M83 PHASE 4 — DIRECTIONAL SYMMETRY

Pre-registered reading, fixed before measurement:

> If `distance_from_prev_low` survives and `distance_from_prev_high` does
> not, the mechanism is **asymmetric** and specific to the low side.
> If both behave alike, the effect is **generic short-horizon reversion**
> and the "low" framing carries no information.

`candle_return` (= C_t − O_t) is carried alongside as a third reading of the
same underlying quantity: all three are "where did this candle close relative
to recent price".

| partition | h | `dist_prev_low` | `dist_prev_high` | `candle_return` |
|---|---|---|---|---|
| XAU/USD ALL | 3 | −0.01359 | −0.01455 | −0.01220 |
| XAU/USD ALL | 12 | −0.01124 | −0.00911 | −0.00776 |
| EUR/USD ALL | 3 | −0.01365 | −0.01610 | −0.01212 |
| EUR/USD ALL | 12 | −0.01351 | −0.01512 | −0.00967 |
| NAS100 ALL | 3 | −0.00349 | **+0.00782** | −0.00129 |
| NAS100 ALL | 12 | −0.00705 | **+0.01793** | **+0.00301** |
| XAU london | 3 | −0.01970 | −0.01977 | −0.01637 |
| XAU new_york | 12 | −0.02863 | −0.02108 | −0.01940 |
| XAU none | 3 | −0.05863 | −0.04363 | −0.04363 |
| XAU 2021 | 12 | −0.01432 | −0.02115 | −0.01398 |
| XAU 2023 | 12 | −0.01500 | −0.00107 | −0.00556 |

## Finding

**On both OTC instruments the three features are indistinguishable.** On
XAU/USD at h=3 they span −0.01220 to −0.01455; on EUR/USD at h=3,
−0.01212 to −0.01610. `distance_from_prev_high` is the **stronger** of the
pair at h=3 on both instruments, and stronger at h=12 on EUR/USD. There is
no low-side asymmetry to explain.

By the pre-registered reading this is the second branch: **generic
short-horizon reversion**. "Distance from the previous low" carries no
information that "distance from the previous high" and "this candle's
own body" do not carry equally.

## Consequence for M82

M82 promoted `distance_from_prev_low` to sole survivor and downgraded
`distance_from_prev_high` on one criterion: a NAS100 sign flip
(high: +0.0078 at h=3, +0.0179 at h=12). That distinction does not hold:

1. NAS100's own `distance_from_prev_low` sign is **not stable** — it flips
   under ATR normalisation on the identical rows (Phase 3), so NAS100
   cannot adjudicate between the two features.
2. NAS100's `distance_from_prev_low` reverses in its `london_ny_overlap`
   partition anyway (Phase 2), the same failure used to disqualify
   `distance_from_prev_high`.

M82's selection of this feature over its mirror was therefore an artifact
of a 67,056-state instrument whose sign is scale-dependent. The correct
statement is that **all three features are one relationship**, and it stands
or falls as one.
