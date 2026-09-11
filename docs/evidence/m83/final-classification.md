# M83 PHASE 8 — FINAL CLASSIFICATION

Graded against `m83_prereg.md`, written and timestamped 2026-09-11 13:58:56Z
before the M82 cross-asset session result was opened and before any M83
measurement was taken. Every criterion had to hold at **both** h=3 and h=12;
sign reversals count only in partitions of n ≥ 5,000.

| Finding | Evidence | Replication | Integrity | Economics | Grade |
|---|---|---|---|---|---|
| **`distance_from_prev_low` → negative forward return** | XAU/USD IC −0.01359 (h=3) / −0.01124 (h=12), n=243,676, clean M81 labels | **Sessions:** holds in london, new_york, none; **reverses in london_ny_overlap** (+0.00282, h=12, n=38,084). **Instruments:** EUR/USD reproduces to 3 d.p. (−0.01365 h=3); NAS100 falls to 25.7% at h=3 and **reverses** in its only non-NY partition (n=20,226). **Market type:** OTC pooled −0.01501/−0.01334 (n=506,626) vs exchange **+0.00621/+0.00942** — sign reversal at both horizons. **Time:** h=3 holds all 4 years (84.7–138.5%); h=12 fails 2022 (37.7%). **Regime:** holds in every partition ≥5,000 — the one dependency it does not have | Decile profile is a **hump, not a gradient**: 4 of 9 descending steps on XAU at both horizons (chance = 4.5); conditional mean peaks at decile 2–4, never decile 1. NAS100's sign **flips under ATR normalisation on identical rows** (−0.00349 → +0.00621), so its apparent replication was carried by the volatility scale. Per-session magnitude tracks lag-1 return autocorrelation on both OTC instruments; NAS100 has *positive* autocorrelation and is the instrument that reverses | h=3 full corpus: extreme deciles ordered **the wrong way** — loses 0.00296 px/trade **before friction**. h=12: 7.1× short. Best case (NY, h=12) 1.76×, but **85% of it is the New York session drift**; the feature's own contribution is 0.021 px = **11.9× short** | **F** |
| **`distance_from_prev_high` and `candle_return`** | XAU h=3 −0.01455 / −0.01220; EUR h=3 −0.01610 / −0.01212 | Indistinguishable from the row above on both OTC instruments at both horizons; `dist_prev_high` is the **stronger** of the pair at h=3 on both | All three fail out-of-time at h=12 in *rotating* years (low 2022, high 2023, return 2022) — the signature of one mechanism with noise, not three effects. M82's promotion of `_low` over `_high` rested solely on a NAS100 sign flip, on the instrument whose own sign is scale-dependent | Same as above, weaker: 5.6× and 6.6× at h=12 (M82 model), wrong-signed deciles at h=3 | **F** (same relationship) |
| **`session = new_york` excess drift** | +0.0809 ATR over corpus baseline, n=56,411, h=12 | Positive on all three instruments (XAU +0.0809, EUR +0.0279, NAS +0.0291); no sign reversal anywhere; holds in all 4 years | `session_id` touches no price, so it was never exposed to the M80 shared-price contamination. Untested: whether it is a clock property or vendor quote-density | 2.06× short of friction on absolute drift, 2.91× on excess. Both deciles positive in NY, so there is no short side | **C** (session-dependent by construction) |
| **Quote-process explanation of row 1** *(explanation, graded on the same replication criteria)* | Prediction stated before measurement: effect magnitude tracks per-session lag-1 return autocorrelation | Both OTC instruments: negative autocorrelation in every session, negative IC. Cross-session Spearman +0.60/+0.70 (XAU), +0.80/+0.60 (EUR) | **Categorical confirmation:** NAS100, centrally matched with no dealer spread, shows *positive* lag-1 autocorrelation (+0.0112, +0.0088) and is the one instrument where the effect reverses. Bounce present → effect negative; bounce absent → effect reversed | n/a — an explanation, not a position | **B** (k=5 sessions is thin; the categorical result carries the weight, not the coefficients) |

**Grade F is assigned to the subject, not D.** Both pre-registered conditions
fire — D on sign reversal (three separate partitions) and F on "disappears
after removing one dependency" (Phase 3: removing the OTC quote process does
not weaken the effect, it reverses it at both horizons). The more severe
grade governs.

A further note on the scale itself: A–F presupposes a monotone directional
relationship whose strength can be retained or lost. The decile profiles show
no such relationship exists at any grade. Retention percentages above are
reported because they were pre-registered, not because a hump has a strength
to retain.

---

## 1. What survives

**No tradeable edge survives. One measurement and one explanation do.**

The measurement: on dealer-quoted instruments, a candle's close relative to
recent price carries a small negative rank correlation with its next 15
minutes of return — IC ≈ −0.0136 on XAU/USD and −0.0137 on EUR/USD, two
independent instruments agreeing to three decimal places, reproduced in all
four years and in every market regime. That is a real, replicated property
of the data.

The explanation: it is a property of the **quote process**, not the market.
It is strongest in the thinnest session (`none`, 4.3× the corpus IC),
weakest-to-reversed in the deepest (`london_ny_overlap`), tracks the lag-1
return autocorrelation that dealer bid–ask bouncing imposes, and **reverses
sign on the one instrument that has a central order book instead of a
dealer spread**. That last point was a prediction made before the
measurement, and it held.

Also surviving, separately: `session = new_york` carries genuine excess
drift on all three instruments with no sign failure anywhere. It is Grade C
because it is a session property by construction, and it is 2.06× short of
measured friction.

## 2. What dies

- **`distance_from_prev_low` as a distinct finding.** Phase 4 shows it is
  indistinguishable from `distance_from_prev_high` and from `candle_return`
  on both OTC instruments. M82's sole survivor was one reading of a
  three-way-degenerate relationship, selected on a criterion (a NAS100 sign
  flip) that Phase 3 shows NAS100 cannot adjudicate.
- **The entire M82 correlation survivor inventory** — all six entries are
  that same relationship, and it is graded F.
- **The "New York property" hypothesis.** The effect is present in London,
  in New York and in `none`, and *absent* in the London/NY overlap. New York
  amplifies the h=12 reading; it does not own the effect.
- **Any M84 built on this relationship.** A hump-shaped conditional mean
  admits no directional position, and the h=3 reading — the best-replicating
  one — is directionally wrong in its own tails before friction.

## 3. What remains uncertain

- **Whether the New York drift is a clock property or a vendor artifact.**
  Never tested. It is the only surviving candidate with a sign that holds
  everywhere, and 2.06× is the closest any measurement has come to friction.
- **EUR/USD and NAS100 friction.** Never measured. Phase 7's ratios exist
  for XAU/USD alone; the other two rows are edges without a denominator.
- **Whether the hump is one population or two.** A conditional mean peaking
  in decile 3 is consistent with two opposite-signed sub-populations
  superposed. M83 did not decompose it, and doing so would be discovery,
  which M83 forbade.
- **The exchange-traded category rests on one instrument**, n = 67,056, with
  only two sessions and no `asia`/`london`/`none` states at all. The
  market-type conclusion would be far stronger with a second exchange-traded
  instrument.
- **The 2022 h=12 failure** — a real regime event or the tail of a noisy
  estimator, undetermined.
- **The holdout (2024-07-01 onward) has still never been read.** Correctly.

## 4. If Aurum stopped all discovery today, which finding would still be worth defending publicly five years from now?

Not an edge. This one:

> **A labelling convention that shares a single price between a state and
> its outcome manufactures apparent predictive structure of the same
> magnitude as everything the programme had discovered — and when that
> convention is removed, the residue that remains is a property of how the
> instrument is quoted, not of the market being quoted.**

It is defensible because of how it was established, not because of what it
says. M80 predicted ten artifact signatures in advance and found all ten.
M81 rebuilt the corpus with the contamination removed and re-ran everything
rather than arguing about it. M82 and M83 were pre-registered before the
data was opened. The negative controls were reported in full when they
falsified a criterion I had written myself. And M83's central claim was put
at risk before measurement — *bounce present → effect negative, bounce
absent → effect reversed* — on an instrument that could have refuted it,
and did not.

Everything else in this programme is a number that will not survive contact
with a spread. This one is a result about measurement that any other
research group can reproduce, attack, and use — and it would have saved
this programme several months had it been known at the start.
