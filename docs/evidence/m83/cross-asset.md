# M83 PHASE 2 — CROSS-ASSET SESSION REPLICATION

Same subject, same clean labels, same 2021-01-01 → 2024-07-01 window, same
holdout. Each instrument's own full-corpus IC is the retention denominator
for its internal partitions; the verdict column is against the XAU/USD
reference, because the pre-registered criterion is **sign preserved** on
EUR/USD and NAS100 individually.

## Full-corpus replication

| instrument | n | IC h=3 | IC h=12 | vs XAU h=3 | vs XAU h=12 |
|---|---|---|---|---|---|
| XAU/USD (reference) | 243,676 | −0.01359 | −0.01124 | — | — |
| EUR/USD | 262,950 | −0.01365 | −0.01351 | HOLDS (100.4%) | HOLDS (120.2%) |
| NAS100 | 67,056 | −0.00349 | −0.00705 | DISAPPEARS (25.7%) | WEAKENED (62.7%) |

EUR/USD reproduces XAU/USD to three decimal places at h=3 (−0.01365 vs
−0.01359) on a completely independent instrument and an independent 262,950
states. That is the strongest replication anywhere in the programme.

## Session structure, per instrument (`distance_from_prev_low`)

| session | XAU h=3 | XAU h=12 | EUR h=3 | EUR h=12 | NAS h=3 | NAS h=12 |
|---|---|---|---|---|---|---|
| asia | −0.01017 | −0.00479 | −0.00766 | −0.00719 | — | — |
| london | −0.01970 | −0.01140 | −0.01127 | −0.01318 | — | — |
| london_ny_overlap | −0.00111 | **+0.00282** | −0.01587 | −0.00204 | **+0.00270** | **+0.00831** |
| new_york | −0.01557 | −0.02863 | −0.01358 | −0.02233 | −0.00450 | −0.00945 |
| none | −0.05863 | −0.05017 | −0.02737 | −0.02268 | — | — |
| non_ny_hours | −0.01658 | −0.00921 | −0.01254 | −0.01391 | n = 0 | n = 0 |

Bold = sign reversal in a partition with n ≥ 5,000.

## What replicates and what does not

**Replicates on both OTC instruments (XAU/USD, EUR/USD):**
- the sign, at both horizons, on the full corpus
- the magnitude, to within 21% at both horizons
- New York amplification at h=12 (XAU 254.8% of own reference, EUR 165.3%)
- the `none` bucket carrying the largest IC of any session (XAU 4.3×, EUR 2.0×)
- survival of the non-New-York subset at both horizons

**Does not replicate on NAS100:**
- h=3 retention is 25.7% of the XAU reference — below the pre-registered
  30% "disappears" floor
- `london_ny_overlap` reverses sign at **both** horizons, n = 20,226
- NAS100 has no `asia`, `london` or `none` states at all: it trades 14:30–21:00
  UTC, so the session partition cannot be constructed. `non_ny_hours` is
  **n = 0**. The pre-registered session-removal test is therefore *undefined*
  on this instrument — reported as such, not scored as a pass.

## Verdict

Instrument removal: **FAILED**. Sign is preserved on EUR/USD and on the
NAS100 full corpus, but reverses inside NAS100's only multi-session
partition, and NAS100's h=3 retention falls below the "disappears" floor.
The split is not random: it is OTC (passes) versus exchange-traded (fails),
which Phase 3 tests directly.
