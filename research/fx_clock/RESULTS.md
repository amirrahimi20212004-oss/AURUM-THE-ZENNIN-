# FX-CLOCK-1 — Results

Pre-registration `PREREGISTRATION.md` (sha256 `c849cec2…`, written 2026-12-08 before any return was computed).
Code `fx_clock.py` (sha256 `58dafc6d…`), unchanged between the DEV run (02:36:14 UTC) and the single HOLDOUT run
(02:36:51 UTC). Data: LSE vault 5-minute USD/JPY and EUR/USD, 2016-12-08 → 2026-12-07 (UTC). Raw outputs:
`results_dev.json`, `results_holdout.json`. Price side of the vendor data (bid/mid) is UNVERIFIED.

## Verdict

**No setup passed the pre-registered test. There is no evidence of a tradeable edge under the pre-registered
rules.** Per §8 of the pre-registration, no further variants were tried after the HOLDOUT was opened.

| Setup | Selected on DEV (2017–21) | HOLDOUT 2022–26, realistic costs C1 | Needed | Verdict |
|---|---|---|---|---|
| T1 Tokyo long | T1c: 08:55 → 09:55 | −1.20 bp/trade, t = −1.54, n = 347 | p < 0.0167 | NOT SUPPORTED (wrong sign) |
| T2 Tokyo short | T2b: 09:55 → 11:00 | +1.34 bp/trade, t = 1.91, p = 0.029 | p < 0.0167 | NOT SUPPORTED |
| T3 London short | T3a: 09:00 → 13:00 (as written) | +0.52 bp/trade, t = 0.91, p = 0.18 | p < 0.0167 | NOT SUPPORTED |

## The strategy exactly as written (filter, stops, ~17× / 7× / 6× leverage), secondary

| Costs | Period | Equity multiple | CAGR | Max drawdown | Notes |
|---|---|---|---|---|---|
| C0 (author's: 0.1-pip spread) | 2016-12 → 2026-12 | 21.9× | 36% | 41% | Spread assumption is unrealistically tight |
| C1 (realistic: 0.8-pip spread+slippage) | 2016-12 → 2026-12 | 3.2× | 12.5% | 44% | |
| C1 | HOLDOUT 2022 → 2026 | 1.63× | 10.4% | 36% | 2022 +72%; 2023 −2%, 2024 −3%, 2025 +9%, 2026 −8% |

Almost all realistic-cost profit after 2021 comes from 2022, the year of the large USD rally (USDJPY up, EURUSD
down), which suits a long-USD/JPY and short-EUR book at high leverage. Since 2023 the as-written strategy is roughly
flat to negative under realistic costs, with drawdowns near 40%. The author's cost assumptions explain most of the
gap between the two cost rows. No stop was hit in any as-written trade (stops at 0.5% / 1% are far outside typical
25–240-minute moves).

## What held up and what did not (secondary, descriptive — not a decision)

* **Tokyo long before the fix (T1): did not survive.** On DEV, settlement-day longs beat ordinary days; in
  2022–26 the sign flipped (settlement-day gross −0.10 bp vs +1.13 bp on other days, Welch t = −2.08).
* **Tokyo short after the fix (T2): the only consistent pattern.** Settlement-day gross return of the as-written
  window exceeds ordinary days in both periods (DEV +2.10 vs +0.56 bp, t = 3.09; HOLDOUT +2.85 vs +0.40 bp,
  t = 3.61). The as-written T2a had HOLDOUT C1 +1.60 bp/trade (t = 2.76). **This was not the pre-selected variant,
  so it is not a confirmed result**; quoting it as one would be the selection bias the protocol exists to prevent.
  It is a hypothesis for a new, separately pre-registered test on data not used here.
* **London short (T3): weak in both periods**; positive mainly through 2022's EUR decline.
* The edge sizes are small (1–3 bp per trade before costs). A 0.8-pip round-trip cost already absorbs most of it;
  real spreads around the 09:55 Tokyo fix may be wider (UNVERIFIED).

## Limitations

* The 2017–2021 DEV period overlaps the author's 2012–2020 calibration, so DEV results are not independent.
* Vendor price side and real execution spreads at the fix are UNVERIFIED; slippage is modelled, not measured.
* Japanese holidays are not excluded (as written); the stop is evaluated on 5-minute bars.
* Nothing here authorises live trading.
