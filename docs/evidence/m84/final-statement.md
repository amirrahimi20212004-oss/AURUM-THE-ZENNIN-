# M84 PHASE 8 — FINAL STATEMENT

## 1. What did M76–M83 actually prove?

**Four things, in descending order of confidence.**

**That Aurum's own execution model behaves in a specific, measurable, adverse
way.** ~46% of stops overshoot their intended level by ≥0.15R, consuming 41% of
net loss in 2021 and 96.1% in 2022-H1. Realised payoff is 1.750R : 1.193R, not
the designed 2:1, which raises break-even from 33.33% to 40.54%. Replicated on
two independent samples, measured from realised fills, immune to any
feature/label construction. This is the most trustworthy knowledge the programme
produced, and it is knowledge about Aurum, not about gold.

**That a shared-price labelling convention manufactures predictive structure of
the same magnitude as everything the programme had discovered.** M80 predicted
all ten feature IC signs from source formulas alone, with no market data. M81
changed one label anchor and 78% of the headline finding evaporated while the
baseline moved 0.3%. This is the programme's one durable result.

**That a small, real, non-tradeable regularity exists in dealer-quoted price
series.** IC ≈ −0.0136 on XAU/USD and −0.0137 on EUR/USD at 15 minutes — two
independent instruments agreeing to three decimal places, across four years and
every market regime. It is non-monotone, it tracks the Roll (1984) bid–ask
bounce, and it reverses on the one exchange-traded instrument. It is a property
of quoting, not of the market being quoted.

**That conditioning does not help.** 0 of ~1,020 EDC-02 cells and 0 of 130 M81
cells beat a pre-registered, size-matched, empirically calibrated bar. Every
partition Aurum has tried — session, regime, year, market type, volatility —
leaves the structure where it found it.

## 2. What did they disprove?

- **That Trend Pullback's losses are an execution problem.** Its 29.2% win rate
  is below the 33.3% it would need with flawless execution and the designed 2:1
  intact. Execution made a loser worse; it did not create one.
- **That short-horizon mean reversion in gold is exploitable at IC −0.032.**
  68–77% of it was subtraction.
- **That conditioning on market state strengthens predictive structure.**
- **That `distance_from_prev_low` is a distinct signal.** M83 Phase 4 showed it
  is indistinguishable from `distance_from_prev_high` and from `candle_return`
  on both OTC instruments.
- **That session effects exceed feature effects**, that `close_price` predicts,
  that `regime=uncertain` carries expectancy — all measurement artifacts with
  identified mechanisms.
- **That more data would help.** Another 1,000,000 states moves the 60-minute
  gap from 17.4σ to 39.4σ *away* from break-even.
- **That the answer lies at a higher timeframe.** Per unit of calendar time, 5m
  carries the most information of any timescale measured. Where friction becomes
  affordable, seven of seven cells sit below their own noise ceiling.

## 3. What remains unknowable?

**Unknowable with this data, and named precisely rather than gestured at:**

- **Whether the residual −0.008 IC is genuine mean reversion or residual
  microstructure noise.** Requires a quote series. The corpus has none. This has
  been the same open question since M80 and no amount of OHLC analysis closes it.
- **Anything about liquidity, depth, queue position, or fill realism.** "Liquidity
  sweep" behaviours are *undefinable* here, not merely unmeasured.
- **Whether multi-day horizons contain tradeable structure.** Not unknown because
  it was tested and failed — unknown because 3.5 years yields 3,170 four-hour
  observations against a noise ceiling 2–5× any effect present. Answering it needs
  20–244 years of history.
- **Whether gold has a daily-timescale structure at all.** `build_daily_candles`
  considered 538 windows and built 0: the 17:00–18:00 NY pause leaves 23 bars in
  a 24-hour window and the builder refuses to fabricate. A whole timescale is
  closed to this platform.
- **What `volume` counts.** Populated on all 247,737 XAU/USD 5m candles,
  `volume_semantics = 'unknown'`, `metadata_version = 'v1-unverified'`.

**Not unknowable, just never done:** the spread. 0.15 of the 0.25 friction has
never been measured. Phase 7 shows it cannot change the verdict — even at an
impossible zero it leaves the best measurable horizon 1.66× short — but the
stopping criterion should not contain an assumed number.

## 4. If Aurum had another year of research budget, where should every hour go?

**Not into finding an edge.** That is the decision, and the honest consequence
is that most of a research year should not be spent at all.

Concretely, for the hours that are spent:

**~40 hours — close the open measurements.** Measure the spread against a quote
source. Confirm `volume_semantics` with the vendor. Both are bounded tasks with
definite ends, and both exist so the conclusion rests on measurement rather than
assumption. Neither is permitted to reopen the search.

**~80 hours — publish the methodological result.** It currently lives across
fifty scratch files. It is the programme's only output with value to anyone
outside it: a labelling convention that manufactures structure indistinguishable
from discovery, a prediction of ten artifact signatures made in advance and
confirmed, and a residue that proved to be a property of quoting. Any other
research group can reproduce it, attack it, and use it — and it would have saved
this programme most of a year had it been known at the start.

**~0 hours — feature screens, conditional searches, new instruments, strategy
construction on anything in M76–M83.**

**The rest of the year: change what Aurum is for.** The trust scoreboard
partitions perfectly. Every finding scoring 4–5 is about Aurum's own execution
model; every finding scoring 0 is about the market. The platform measures itself
reliably and the market unreliably — and it was the only thing in the programme
that caught its own 78% error.

That is not a failed strategy platform. It is a working measurement instrument
that has been pointed at the wrong question. A year spent making it the thing it
is demonstrably good at — an adversarial measurement harness that catches
contamination, calibrates its own nulls, pre-registers before it looks, and
refuses to fabricate a candle from a partial window — is worth more than a year
spent asking it again for an edge it has now told us, five times, is not there.

The programme's most valuable moment was M81: one changed label anchor, 114
seconds of sampling, no new data, and 78% of the headline finding gone. Fund
more moments like that, and stop funding the search.
