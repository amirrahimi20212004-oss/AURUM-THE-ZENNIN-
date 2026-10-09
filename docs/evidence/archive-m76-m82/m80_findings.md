# M80 FINDINGS — MEASUREMENT INTEGRITY

## 1. Which findings remain trustworthy?

Only the execution-model measurements, and they are trustworthy because they do
not depend on the feature/label construction at all:

- **Stops overshoot their intended level** (~46% by >=0.15R; 41-96% of net loss).
  Replicated on two independent samples. Measured from realised fills, not from
  a feature correlated against a forward return.
- **Realised payoff is 1.75:1.19, not the designed 2:1**, raising break-even win
  rate from 33.3% to 40.5%.
- **Trend Pullback's negative expectancy** (-0.335R, CI wholly below zero).
- **Regime reconstruction** (97.1% coverage, 92.96% agreement, zero
  definite-vs-definite conflicts, byte-identical on re-run).

## 2. Which findings are weakened?

- **Positive unconditional drift** (+0.033 ATR at h=12). The arithmetic is sound,
  but it is a baseline, not an edge, and it is one instrument over 3.5 years.
- **EDC-02's null result** (0 of ~1,020 conditional cells beat their size-matched
  null). The conclusion survives M80 -- if anything M80 strengthens it, since the
  conditioned signal was mostly artifact to begin with -- but it is a statement
  about a feature set now known to be contaminated.
- **"Only negative regimes clear correction."** True as measured, but the regime
  classifier consumes the same six C_t-derived features, so regime conditioning
  is not independent of the artifact.

## 3. Which findings are invalidated?

- **Short-horizon mean reversion at IC -0.032.** 64-77% is shared-price
  arithmetic. **10 of 10 features' IC signs are predicted from source formulas
  alone, with no market data.**
- **"Session effects exceed feature effects."** Sample-size illusion (EDC-02).
- **`regime=uncertain x close_price` (IC -0.096).** 100% of its states are in
  2021, 76% in one month; it is the EMA burn-in window.
- **`close_price` as a predictor.** Simpson's paradox; a non-stationary clock.
- **H-M76-1/2/4/5.** Already failed replication in M77; M80 supplies the
  mechanism for why they looked real.

## 4. Which questions are currently unanswerable?

- Whether the residual mean reversion (IC ~ -0.009 at k=1) is genuine or
  microstructure noise. **Requires bid/ask. The corpus has none.**
- Anything about liquidity, depth, queue position, or fill realism.
- Whether "liquidity sweep" behaviours exist -- currently undefinable, not merely
  unmeasured.
- Cross-asset persistence: EUR/USD and NAS100 have L1 but no L2 candles.

## 5. What additional data would most increase certainty?

**Bid/ask quotes, by a wide margin.** They would (a) settle whether the residual
is real, (b) replace the assumed 0.15 spread with a measured one, closing B-03,
and (c) make every future execution claim empirical rather than disclosed
assumption. The L1 contract already models `bid`/`ask`; the work is a vendor plus
persistence columns, not a redesign.

Second: L2 candles for EUR/USD and NAS100 (~35 minutes of proven tooling) to make
any cross-asset claim possible at all.

## 6. Is Aurum ready for further discovery work?

**No -- not with the current feature set.** Six of thirteen features are
rearrangements of C_t, and every label is anchored on C_t. Any discovery built on
that pairing will rediscover subtraction. The measurement framework must be fixed
before more measurement is done, or M80 will simply be repeated.

The fix is not difficult and does not require new data: label from C_t+1 forward
rather than C_t, so that no feature and no label share a price. The
counterfactual columns in Phase 4 show exactly what every result looks like under
that convention.

## 7. Is Aurum ready for strategy research?

**No.** Two independent reasons, either sufficient:

1. No relationship anywhere in M76-EDC-02 has an expected edge exceeding Aurum's
   own measured friction. Best case friction/edge is 1.7x; after the artifact
   correction it is ~24x at the horizon where signal is strongest.
2. The risk unit is not 1R. Until stop overshoot is understood, every backtest
   denominated in R is denominated in a unit that does not hold.

## 8. Highest-value next research milestone

**M81 — Label Reconstruction and Re-measurement.**

Re-label the existing 243,690-state corpus from C_t+1 (zero shared price), rerun
EDC-01's and EDC-02's screens unchanged against the clean labels, and publish the
delta against the contaminated results. It needs no new data, no new vendor, and
no new features; the sampler already exists and runs in 114 seconds.

It is the highest value available because every other avenue -- more features,
more instruments, more conditioning, strategy work -- inherits the contamination
until this is done. Measuring the same corpus correctly is worth more than
measuring a larger corpus incorrectly.

Bid/ask acquisition (B-03) ranks second: higher ceiling, but it depends on a
vendor and cannot start today. M81 can start immediately.
