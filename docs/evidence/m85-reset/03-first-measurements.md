# M85 RESET — PART 3: THE FIRST MEASUREMENTS

Concrete, pre-registerable first questions for each pillar. Each is stated with
the measurement, the falsifiable prediction, and what result would kill it —
written this way so they can be pre-registered before data is opened, as M82 and
M83 were.

---

## Tier 0 · Volume — the data Aurum already owns

**Blocker: one vendor question.** `volume_semantics = 'unknown'`. Tick count,
notional and contract volume imply different participant models, so the
interpretation of every result below depends on the answer.

### V-1 · Is the M83 effect a liquidity artifact? *(direct test of an open question)*

M83 established the surviving OHLC effect is strongest where quote traffic is
thinnest (`session=none`, IC −0.0586) and absent where it is deepest
(`london_ny_overlap`, −0.0011). That ordering was measured **only through
session as a proxy**. Volume measures it directly.

- **Measurement:** partition states by volume decile; compute the IC of
  `distance_from_prev_low` within each.
- **Prediction (stated in advance):** if the effect is microstructural, |IC|
  falls monotonically with volume. If it is a market property, |IC| is flat
  across volume deciles.
- **Kills it:** a flat profile falsifies the quote-process interpretation that
  M83 concluded on and that M84 built its decision on. **This is the cheapest
  available test of the programme's own central interpretation** — and it should
  be run for that reason alone, independent of the reset.

### V-2 · Does the non-monotone hump decompose by participation?

M83 found a hump-shaped conditional mean and explicitly could not decompose it
(decomposition would have been discovery). A hump is consistent with two
opposite-signed sub-populations superposed.

- **Measurement:** decile profile of the feature, computed separately in
  high-volume and low-volume states.
- **Prediction:** if the hump is two populations, one partition is monotone.
- **Kills it:** both partitions humped ⇒ the non-monotonicity is intrinsic and
  no conditioning variable rescues it.

### V-3 · Volume as a participant observable in its own right

- **Measurement:** IC of volume, volume change, and volume relative to its
  rolling median against forward returns; plus the **mutual information** of
  each, bias-corrected by seeded shuffles at matched n.
- **Context from M84:** `atr` carries more MI about forward outcomes than any
  directional feature at every timeframe — but it is *magnitude* information,
  not direction. Volume will likely behave the same way. **Report MI and IC
  separately and never let MI stand in for tradeability.**

---

## Tier 0 · Regime transitions — no new data required

### R-1 · What changes before a regime changes?

- **Measurement:** for every transition in the reconstructed regime series
  (97.1% coverage), the trajectory of ATR, range, volume and session composition
  over the *k* bars preceding it, against a matched sample of non-transitions.
- **Prediction:** if transitions are anticipable, pre-transition trajectories
  separate from matched controls.
- **Contamination hazard, flagged now:** the regime classifier consumes six
  C_t-derived features. Any "predictor" built from those same features predicts
  the classifier, not the market. **Pre-transition features must be drawn from
  outside the classifier's own input set** — volume and session qualify;
  ATR and range do not.

This hazard is exactly the M80 error in a new costume, and it would be easy to
commit without noticing.

### R-2 · Transition probabilities and dwell

- **Measurement:** empirical transition matrix and dwell distribution per regime.
- **Value:** descriptive, honest, and cheap. This is a **data fact** in Phase 3's
  taxonomy — durability 2 — not a prediction.

---

## Tier 1 · COT positioning — free, public, weekly

### C-1 · Do positioning extremes precede reversals?

- **Measurement:** managed-money net positioning as a percentile of its
  trailing 3-year range; forward returns at 1, 2, 4 and 12 weeks.
- **Two hazards that must be handled before any result is believed:**
  1. **Publication lag.** COT snapshots Tuesday, publishes Friday. Joining on
     the snapshot date is look-ahead. **Join on publication timestamp.**
  2. **Weekly resolution.** ~180 observations in 3.5 years. At n=180 the block-
     permutation ceiling is ≈ 0.15 — an order of magnitude above any IC the
     programme has ever measured. **COT is almost certainly underpowered on
     Aurum's current history**, and needs decades, which CFTC happens to publish.
- **This pillar is only viable on long history.** Acquire the full archive, not
  the window matching existing candles.

---

## Tier 1 · Cross-market — same vendor, more symbols

### X-1 · What does gold react to?

- **Measurement:** lead-lag cross-correlation of ATR-normalised returns between
  XAU and each of DXY, US2Y, US10Y, real yields, SPX, VIX, at lags −12…+12 bars.
- **Hazards:**
  - **Epps effect** — non-synchronous trading manufactures apparent lead-lag at
    fine sampling. Measure at multiple sampling intervals; a genuine lead
    survives coarsening, an Epps artifact does not.
  - **Session misalignment** — US yields do not trade in the Asia session.
    Restrict to overlapping sessions or the result is a trading-hours artifact.
- **Prediction:** if gold is a reactor, at least one series leads at a lag that
  is stable across years and survives coarsening.

### X-2 · Breadth as evidence

Once ≥ 10 instruments exist, re-run the surviving OHLC relationship across all
of them. Under Pillar 9's logic, sign consistency across many instruments is
evidence; mean |IC| is not. **The pre-registered instrument list must be fixed
before the first result is seen.**

---

## Tier 2 · Microstructure — gated on B-03

### Q-1 · Settle the question M80 could not

> *"Whether the residual mean reversion is genuine or microstructure noise
> requires bid/ask. The corpus has none. The question is not open pending
> analysis — it is unanswerable with this data."* — M80 §4

- **Measurement:** recompute the surviving relationship on **mid-quote** returns
  instead of trade/close prices. Bid-ask bounce lives in the trade series and
  not in the mid.
- **Prediction:** if M83's interpretation is right, the effect largely vanishes
  on mid-quote returns.
- **This is the single highest-information measurement in the entire reset.**
  It converts the programme's central interpretation from inference to fact, in
  one test.

### Q-2 · Measure friction, finally

- **Measurement:** realised round-trip spread by session, volatility state and
  volume decile.
- **Consequence:** every economic verdict in M82–M84 rests on a configured 0.25.
  Break-even sits at ≈ 0.035 (15 min) and ≈ 0.060 (60 min) price units. **Q-2
  decides whether the programme's economic conclusion was right for the right
  reason.**

---

## Tier 3 · Order flow and options

Both are large commitments and neither should start before Q-1 and Q-2 return,
for a specific reason: **order flow and options positioning are the two surfaces
where a contamination error would be hardest to detect.** Dealer gamma is an
estimate built on assumptions about who holds what; aggressor-side classification
is itself an inference from tick rules. Building L-C inference on top of L-B
derivations that have never been validated against a measured L-A would repeat
the programme's original error at two levels of abstraction instead of one.

The first order-flow question, when it comes, should be the one with the
cleanest falsifiable signature:

### O-1 · Does failed aggression precede reversal?

- **Measurement:** identify bars with high aggressive volume in one direction
  and a close against that direction (absorption); measure forward returns
  against a matched sample of high-aggression bars that closed *with* direction.
- **Why this one first:** it has a clear mechanism (trapped participants forced
  to unwind), a clear falsifiable signature, and it does not require dealer
  inference — only the tape.
