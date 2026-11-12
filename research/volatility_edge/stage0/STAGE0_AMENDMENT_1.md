# Stage 0 Amendment 1 (2026-11-12, before any purchase)

**Authority.** Owner message "AURUM — CONDITIONAL STAGE 0 APPROVAL".

**Timing.** Written before any option quote was purchased or viewed.

**What is preserved.** The scientific question, the structures, the rule and the five gates.

**Original files kept verbatim:**
* `STAGE0_SPEC_v1.0.md`
* `stage0_v1.0.py`
* `FREEZE_RECORD_STAGE0_v1.0.json`

## 1. Mathematical audit of the payoff and power calculations (owner items 1–2)

**What v1.0 computes.**
* For each date it gives the expected P&L of the iron fly (IFLY) and the long straddle (LSTR) under one **fully
  specified** distribution of the 15:55 price:
  * remaining variance V = f·ρ, with ρ drawn from MMF's empirical out-of-sample ratios;
  * given V, a conditionally log-normal martingale path to 15:55;
  * legs valued at 15:55 by Black–Scholes on the residual variance.
* This is not "expected variance alone". The whole payoff distribution follows from the mixture.
* **Basis for conditional normality:** intraday returns divided by their realised volatility are close to Gaussian
  (Andersen, Bollerslev, Diebold and Labys, 2000–2001).

**What it cannot claim.** v1.0 called the result an *upper bound* on economic value. **That claim is withdrawn.**
The value depends on assumptions that can push the true expectation either way:

| Assumption | Effect if wrong |
|---|---|
| The return shape given V (normal; no skew or leverage effect) | Wing and straddle values move both up and down |
| The dispersion of ρ, which includes realised-variance measurement noise | Too much dispersion lowers the value of E\|move\| (Jensen) and tilts the rule toward selling |
| MMF is "right" and the market wrong | If implied volatility is informative, the real edge shrinks. It could also exceed the scenario if the market errs in ways MMF does not capture |
| Choosing the better structure on the same model, and the per-date standard error from the model | SE assumes the model's per-date variance and independence across dates (dates are a week apart). Realised P&L tails will make a real Stage 1 test weaker than z suggests |

**Relabelled.** The result is now a **scenario-based feasibility estimate** with four pre-specified scenarios. Their
parameters are fixed a priori, never tuned to outcomes.

| Scenario | Definition | Role |
|---|---|---|
| **SA favourable** (the v1.0 model) | MMF predictive distribution exact; conditional normal | **Gates evaluated here.** If even this fails, the route closes |
| SB realised-variance noise removed | log ρ dispersion shrunk by √(1 − 0.20²/s²), keeping its mean (measurement error of 72-return RV) | Sensitivity |
| SC fat conditional tails | Conditional shock a variance-matched normal mixture (10% with 2× s.d.; kurtosis 6), martingale-corrected per draw | Sensitivity |
| SD half information | Centre of V = √(f · v_implied) (MMF and the market equally informative; market not bias-corrected) | Realism check |

**Gates G1–G5: unchanged.** The verdict now reads "GO_TO_STAGE1_DESIGN (favourable-scenario feasibility only)". A GO
means only that Stage 1 *could* be informative.

## 2. 15:55 exit spreads (owner item 3)

**Never observed in Stage 0.** No 15:55 quote is purchased.

| Case | Exit half-spread | Fees per contract per leg per side | Role |
|---|---|---|---|
| base | 1.0 × entry | $0.70 | gated (G2, G4, G5) |
| stress | 1.5 × entry | $1.00 | gated (G3) |
| wide2 | 2.0 × entry | $1.00 | reported |
| wide3 | 3.0 × entry | $1.00 | reported |

## 3. Limitations kept explicit (owner item 4)

* **QQQ vs NQ basis.**
  * MMF forecasts NQ-front variance; the options are on QQQ.
  * Equal intraday variance is **assumed**, and tracking noise between the ETF and the future is not modelled.
  * The ratio of about 40.8 is used only to locate strikes ex ante; the forward comes from QQQ put–call parity.
* **Measure.** Implied variance is risk-neutral, MMF is real-world. Their gap combines the risk premium and MMF's
  error, and Stage 0 does not separate them.
* **In-window ratios.** MMF's ratios come from the same 2012–2016 window, which makes them mildly optimistic.
* **Deployment.** Options are generally not permitted in futures prop-firm accounts, and naked short options are never
  deployable.

## 4. Data sufficiency (owner item 5)

**Record fields** (verified in the installed `databento_dbn` `CBBOMsg`): `bid_px_00`, `ask_px_00`, `bid_sz_00`,
`ask_sz_00`, `ts_event`, `ts_recv`, `instrument_id`; the symbol comes from the request.

**Contract identity.** Strike, expiry and call/put come from the OSI symbol. Only standard roots exist, multiplier 100,
so no definitions are needed.

**Documented behaviour** (Databento docs via web search; databento.com itself is not reachable from this session):
* A cbbo-1m record is printed **only if a quote update or trade occurs** in the minute.
* For OPRA, `ts_recv` holds the event time.

**Consequences, all handled before any data:**
* The guard now refuses a record if **either** `ts_event` or `ts_recv` is at or after 10:03 ET.
* Strikes with no update in 09:58–10:01 are simply missing. This is conservative and can only reduce the number of
  usable dates.
* The iron-fly wings must exist within max(0.50, 0.25 × wing distance) of their targets, or the date is unusable.
  The ±6% band covers 1.5 implied s.d. except on extreme days, which are then unusable rather than distorted.

## 5. Licensing (owner item 6): not confirmed

**Evidence found** (web search only; primary pages blocked from this session):
* Databento's licensing FAQ states that historical data (more than 24 hours old) needs no exchange licence.
* Databento lists OPRA under its historical service.
* Third-party guides say OPRA non-display fees target real-time use.

**Not confirmed.** The formal Databento terms and OPRA's fee schedule could not be read. **Permission is not
inferred from API access.** The owner's confirmation is required before purchase.

## 6. Tests and freeze (owner item 7)

**Tests:** 14 synthetic tests pass (`stage0_tests.log`). The 3 new ones cover the `ts_recv` guard, the fat-tail
shock's martingale and variance, and that scenarios and wider exit costs are reported, with each wider cost or shared
information only lowering the estimate.

**Freeze:** `FREEZE_RECORD_STAGE0.json` is replaced by the Amendment 1 record. The v1.0 record is preserved and
referenced by its hash.
