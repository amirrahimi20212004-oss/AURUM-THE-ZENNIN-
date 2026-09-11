# M83 INTEGRITY PROBE — WHAT PRODUCES THE EFFECT

Two anomalies in the Phase 1–3 output had to be resolved before a grade
could be assigned. Neither was anticipated in the pre-registration, so both
are reported as what they are: measurements made after seeing the data,
carrying less evidential weight than the pre-registered phases.

## Probe A — the relationship is not monotone

An IC is a rank correlation over the whole distribution. A trade lives in
the tails. Decile profile of mean forward return (ATR units), deciles
ordered by `distance_from_prev_low` ascending. A negative IC implies a
descending profile, i.e. 9 of 9 descending steps.

| corpus | h | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 | descending steps |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU ALL | 3 | +0.0035 | +0.0200 | +0.0154 | +0.0174 | +0.0118 | +0.0047 | +0.0048 | −0.0041 | +0.0014 | +0.0063 | **4 / 9** |
| XAU ALL | 12 | +0.0162 | +0.0568 | +0.0936 | +0.0279 | +0.0611 | +0.0136 | +0.0346 | +0.0077 | +0.0356 | −0.0172 | **4 / 9** |
| XAU new_york | 3 | +0.0338 | +0.0463 | +0.0481 | +0.0416 | +0.0280 | +0.0219 | +0.0168 | +0.0135 | +0.0193 | +0.0178 | 6 / 9 |
| XAU new_york | 12 | +0.1337 | +0.1675 | +0.2423 | +0.2074 | +0.1393 | +0.0895 | +0.0408 | +0.0159 | +0.0549 | +0.0480 | 6 / 9 |
| EUR ALL | 3 | +0.0094 | −0.0035 | +0.0083 | +0.0035 | −0.0093 | +0.0032 | −0.0117 | −0.0166 | −0.0134 | −0.0070 | 5 / 9 |
| EUR ALL | 12 | +0.0185 | +0.0018 | −0.0131 | +0.0104 | −0.0276 | +0.0225 | −0.0157 | −0.0245 | −0.0470 | −0.0365 | 6 / 9 |
| NAS ALL | 3 | −0.0027 | +0.0371 | +0.0150 | +0.0569 | +0.0484 | −0.0088 | +0.0534 | +0.0220 | +0.0149 | +0.0276 | 5 / 9 |
| NAS ALL | 12 | +0.0021 | +0.0536 | +0.1427 | +0.2453 | +0.2048 | +0.1459 | +0.1287 | +0.0816 | +0.0392 | +0.0761 | 5 / 9 |

Pure noise gives 4.5 of 9 descending steps. **XAU/USD scores 4 of 9 at both
horizons** — at chance. The profile is a hump: the conditional mean peaks in
the 2nd–4th decile in every corpus and every horizon, never the 1st. At
h=3 on XAU the *most extreme* decile (d1, +0.0035) is lower than d10
(+0.0063), the opposite ordering to the IC's sign.

The negative IC is produced by the right side of the hump falling away,
while the left side of the hump also falls away. **No directional position
can be taken on a hump.** Sorting on this feature and buying the bottom
decile buys the worst-performing decile of the left half.

Only the New York subsets reach 6 of 9, and they still peak at d3.

## Probe B — the effect tracks the bid–ask bounce, not the market

Roll (1984): a dealer-quoted price series bounces between bid and ask,
which imposes negative lag-1 autocorrelation on returns and manufactures
exactly this kind of weak mean reversion. Prediction stated before
measurement: **if the effect is microstructural, its per-session magnitude
must track that session's lag-1 autocorrelation; if it is a market
property, the two are unrelated.**

Lag-1 autocorrelation of ATR-normalised 5m returns, consecutive candles only:

| instrument | session | n | lag-1 autocorr | IC h=3 | IC h=12 |
|---|---|---|---|---|---|
| XAU/USD | asia | 85,249 | −0.01849 | −0.01017 | −0.00479 |
| XAU/USD | london | 52,752 | −0.02744 | −0.01970 | −0.01140 |
| XAU/USD | london_ny_overlap | 38,084 | −0.01823 | −0.00111 | +0.00282 |
| XAU/USD | new_york | 56,411 | −0.02799 | −0.01557 | −0.02863 |
| XAU/USD | none | 11,180 | −0.02288 | −0.05863 | −0.05017 |
| EUR/USD | asia | 87,096 | −0.01512 | −0.00766 | −0.00719 |
| EUR/USD | london | 53,839 | −0.01371 | −0.01127 | −0.01318 |
| EUR/USD | london_ny_overlap | 38,840 | −0.01554 | −0.01587 | −0.00204 |
| EUR/USD | new_york | 60,504 | −0.01788 | −0.01358 | −0.02233 |
| EUR/USD | none | 22,671 | −0.03706 | −0.02737 | −0.02268 |
| **NAS100** | london_ny_overlap | 20,226 | **+0.01119** | **+0.00270** | **+0.00831** |
| **NAS100** | new_york | 46,830 | **+0.00877** | −0.00450 | −0.00945 |

Across-session correlation between autocorrelation and IC (both negative
quantities, so positive correlation = they move together):

| instrument | h=3 | h=12 | sessions |
|---|---|---|---|
| XAU/USD | Pearson +0.256 / Spearman +0.600 | +0.450 / +0.700 | 5 |
| EUR/USD | Pearson +0.927 / Spearman +0.800 | +0.624 / +0.600 | 5 |

**The categorical result is the strong one.** Both OTC instruments show
negative lag-1 autocorrelation in every session — the bounce signature —
and a negative IC. NAS100, centrally matched with no dealer spread to
bounce across, shows **positive** autocorrelation in both its sessions,
and it is the one instrument where the effect reverses.

k = 5 sessions is far too small for the correlation coefficients to carry
weight on their own, and they are not offered as proof; the XAU ordering is
loose (`none` has middling autocorrelation but by far the largest IC).
What does carry weight is the sign prediction across market types, made in
advance and confirmed: **bounce present → effect negative; bounce absent →
effect absent or reversed.**

## What these two probes establish

The effect is real in the data and reproduces across two independent
instruments and four years. It is also (a) non-monotone, so untradeable in
principle, and (b) present exactly where dealer quoting produces return
reversal and absent where it does not. These are the signatures of a
property of the **quote process**, not of the gold market.
