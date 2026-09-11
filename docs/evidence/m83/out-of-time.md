# M83 PHASE 6 — OUT-OF-TIME REPLICATION

XAU/USD, one year per row, **no pooling**. 2024 is H1 only (the holdout
boundary is 2024-07-01). Reference: h=3 −0.01359, h=12 −0.01124.

## `distance_from_prev_low`

| year | n | IC h=3 | ret | verdict | IC h=12 | ret | verdict |
|---|---|---|---|---|---|---|---|
| 2021 | 70,458 | −0.01394 | 102.5% | HOLDS | −0.01432 | 127.5% | HOLDS |
| 2022 | 70,591 | −0.01152 | 84.7% | HOLDS | **−0.00424** | **37.7%** | **WEAKENED** |
| 2023 | 70,312 | −0.01381 | 101.7% | HOLDS | −0.01500 | 133.5% | HOLDS |
| 2024 H1 | 32,315 | −0.01883 | 138.5% | HOLDS | −0.01498 | 133.3% | HOLDS |

**h=3 replicates in every year** (84.7%–138.5%, no sign failure). This is
the strongest out-of-time result in the programme.
**h=12 does not**: 2022 retains 37.7%, a third of the reference.

Because the pre-registration requires *both* horizons to hold, out-of-time
replication is **FAILED as specified** — while recording plainly that the
h=3 reading passed cleanly and it is only h=12 that broke.

## Year × session — is the New York amplification itself stable?

| year | new_york h=3 | n | new_york h=12 | non_ny_hours h=3 | n | non_ny_hours h=12 |
|---|---|---|---|---|---|---|
| 2021 | −0.01305 | 16,311 | −0.02943 | −0.01720 | 43,139 | −0.01532 |
| 2022 | −0.01587 | 16,385 | −0.01656 | −0.01474 | 43,204 | **−0.00293** |
| 2023 | −0.01347 | 16,279 | −0.03203 | −0.01565 | 43,083 | −0.01241 |
| 2024 H1 | −0.03073 | 7,436 | −0.05443 | −0.02144 | 19,755 | −0.00419 |

New York holds at both horizons in all four years. The 2022 h=12 failure is
entirely outside New York hours (−0.00293, 26% retention — below the
"disappears" floor), and 2024 H1 outside New York is also weak (−0.00419).

So the h=12 reading depends on New York in a way the h=3 reading does not.
The h=3 effect is present in every year and in both session groups; the
h=12 effect is present in every year *only* inside New York.

## Other features, same test (h=12)

| year | `dist_prev_high` | ret | `candle_return` | ret |
|---|---|---|---|---|
| 2021 | −0.02115 | 232.3% | −0.01398 | 180.1% |
| 2022 | −0.00773 | 84.9% | −0.00451 | 58.2% |
| 2023 | **−0.00107** | **11.8%** | −0.00556 | 71.6% |
| 2024 H1 | −0.00327 | 35.9% | −0.00743 | 95.7% |

Each of the three features fails out-of-time at h=12 in a *different* year
(low: 2022; high: 2023; return: 2022). A shared underlying mechanism with
year-to-year noise on top produces exactly this pattern; three independent
effects would not be expected to fail in a rotating fashion.

## Verdict

Out-of-time replication: **PASSED at h=3, FAILED at h=12**, therefore
FAILED under the pre-registered both-horizons rule.
