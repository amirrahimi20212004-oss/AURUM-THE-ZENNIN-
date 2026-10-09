# SECTION B — PARTICIPANT FEATURE CATALOGUE

Every feature carries an exact formula, a normalisation method, and its
validation risk. No profitability is estimated anywhere.

**Two normalisation rules apply catalogue-wide**, both forced by findings this
programme paid for:

- **N-TRAIL** — any level-like quantity is converted to a percentile within a
  strictly trailing window before use. Aurum's tick-activity series is
  non-stationary by 14× across adjacent quarters; global ranking would encode
  calendar, which is how `close_price` produced a Simpson's paradox in EDC-01.
- **N-RAW** — any *magnitude* study uses raw returns, never `forward_return_atr`.
  M86 proved the ATR denominator inverts the sign of every volatility-correlated
  relationship (four of four cells flipped; +0.32 raw became −0.05 normalised).
  ATR normalisation stays permitted for *directional* work, where a positive
  denominator cannot change a sign.

---

## P1 — Dealer and quote behaviour (data available now)

### PF-01 · Quoted spread
- **Mechanism** — a dealer widens the quote when inventory risk or adverse-selection risk rises. Spread is the most direct published trace of dealer state.
- **Formula** — `spread_t = ask_t − bid_t`
- **Normalisation** — N-TRAIL percentile, 20-session window
- **Horizon** — 1–60 min
- **Validation risk** — **Low.** Directly observed, zero nulls in 2.5 m ticks, no negatives.

### PF-02 · Spread expansion rate
- **Mechanism** — the *change* in dealer caution leads the level. Widening is the act; width is the state.
- **Formula** — `Δspread_t = spread_t − median(spread over the prior k bars)`
- **Normalisation** — N-TRAIL, then divide by trailing spread sd
- **Horizon** — 1–30 min
- **Validation risk** — **Moderate.** Correlated with realised volatility; the M77 volatility control is mandatory or this becomes another "volatility effect in a structure costume".

### PF-03 · Spread tail frequency
- **Mechanism** — dealers do not widen smoothly; they step away. Tail frequency measures episodes of withdrawal rather than average caution.
- **Formula** — `share of ticks in bar t with spread > Q95(trailing 20 sessions)`
- **Normalisation** — N-TRAIL
- **Horizon** — 5–60 min
- **Validation risk** — **Low-Moderate.** Measured XAU spread p95 = 2.55 against a median of 0.61, so the tail is real and large — but the p95 estimate moved from 0.69 (3 weeks) to 2.55 (3.4 months), so the window must be long.

### PF-04 · Tick arrival intensity
- **Mechanism** — quote-update frequency proxies dealer attention and participant count.
- **Formula** — `n_ticks(t)` per fixed bar (= the `volume` column on spot classes)
- **Normalisation** — **N-TRAIL, mandatory**
- **Horizon** — 5–60 min
- **Validation risk** — **HIGH.** Non-stationary by 14×. Meaning differs by asset class (tick count on spot, traded size on crypto). Vendor declares `volume_semantics = 'unknown'`; Aurum verified tick-count semantics for spot empirically, not by documentation.

### PF-05 · Effective-cost state
- **Mechanism** — the friction a participant actually faces, as a state variable rather than a constant.
- **Formula** — `cost_t = spread_t + 2·slippage` (slippage still unmeasured)
- **Normalisation** — price units, reported raw
- **Horizon** — n/a — a gate, not a predictor
- **Validation risk** — **Low as measurement, HIGH as assumption.** Median 0.61 measured against 0.15 configured. This is a *replacement* for a configured constant, and it is the highest-value single output in Phase 1.

---

## P2 — Positioning (data available now)

### PF-10 · COT crowding index
- **Mechanism** — managed money at a positional extreme has an exhausted marginal buyer and is vulnerable to forced unwind. Commercials take the other side as hedgers, not directional speculators.
- **Formula** — `net_t = noncomm_long − noncomm_short`; `COT_index_t = percentile of net_t within trailing 156 weekly observations`
- **Normalisation** — N-TRAIL (the percentile *is* the normalisation)
- **Horizon** — 2–13 weeks
- **Validation risk** — **CRITICAL, and it is a timing risk.** Must attach at **`release_date`**, never `date`; the snapshot precedes publication by three days. Separately: **this feature is currently underpowered, not disproven** — 104 usable discovery observations against a ceiling of 0.15–0.58.

### PF-11 · COT positioning acceleration
- **Mechanism** — the rate of crowding may lead the level, as with spread.
- **Formula** — `ΔCOT_index over 4 weeks`
- **Normalisation** — N-TRAIL
- **Horizon** — 2–13 weeks
- **Validation risk** — **HIGH.** Inherits PF-10's power problem and adds a differencing step that amplifies noise on a 609-point series.

### PF-12 · Commercial–speculative divergence
- **Mechanism** — hedgers and speculators taking maximally opposed positions marks the most contested inventory state.
- **Formula** — `pct_comm_short − pct_noncomm_short` (vendor supplies both)
- **Normalisation** — N-TRAIL
- **Horizon** — 4–13 weeks
- **Validation risk** — **HIGH.** The two legs are near-mechanically complementary; the divergence may be an identity rather than a signal. **Must be tested against a shuffled-leg control before interpretation.**

---

## P3 — Cross-market state (data available now)

### PF-20 · Lead-lag coefficient
- **Mechanism** — information arrives in the most liquid venue first. Gold reacting to the dollar or to real yields is information transfer, not gold behaviour.
- **Formula** — `ρ(r_target,t , r_source,t−k)` for k ∈ [−12, +12] bars
- **Normalisation** — both legs ATR-normalised (directional, so N-RAW not required)
- **Horizon** — 5 min – 1 day
- **Validation risk** — **HIGH, two mechanisms.** (i) **Epps effect** — non-synchronous trading manufactures apparent lead-lag at fine sampling; a genuine lead must survive coarsening. (ii) **Session misalignment** — US yields do not trade in the Asia session, so unrestricted windows measure trading hours, not information flow.

### PF-21 · Cross-market divergence
- **Mechanism** — when a normally-coupled pair decouples, one leg has not yet priced information the other has.
- **Formula** — `z(r_target − β·r_source)`, β from a trailing window
- **Normalisation** — N-TRAIL on the residual
- **Horizon** — 30 min – 1 day
- **Validation risk** — **Moderate-HIGH.** β is estimated, so it is a fitted parameter — the trailing window must be fixed by pre-registration, never selected.

---

## P4 — Order flow (requires ingestion; not available on LSE)

### PF-30 · Trade-signed delta
- **Mechanism** — aggressive volume is the direct footprint of participants demanding immediacy and paying the spread to get it.
- **Formula** — `delta_t = Σ(size · aggressor_sign)` where, **on Coinbase, `side="sell"` ⇒ aggressor BOUGHT ⇒ sign +1**
- **Normalisation** — divide by total bar volume → bounded [−1, +1]
- **Horizon** — 1–30 min
- **Validation risk** — **CRITICAL.** Verified: the raw `side` field is the **maker's** side. A naive mapping inverts the sign on ~94% of ticks. **Every implementation must ship with the uptick test as a unit test.**

### PF-31 · Cumulative volume delta (CVD)
- **Formula** — running sum of PF-30 within a session, reset daily
- **Normalisation** — N-TRAIL on the session-end value
- **Horizon** — 30 min – 1 day
- **Validation risk** — **CRITICAL** — inherits PF-30's inversion, and accumulates it. A reset rule must be pre-registered; an unreset CVD trends mechanically.

### PF-32 · Absorption
- **Mechanism** — large aggressive volume that fails to move price means a passive participant is absorbing it — someone with size and a reason.
- **Formula** — bars in the top decile of |delta| whose |return| is in the bottom decile
- **Normalisation** — both legs N-TRAIL
- **Horizon** — 5–60 min
- **Validation risk** — **HIGH.** Two thresholds ⇒ a two-parameter search unless both are fixed in advance.

### PF-33 · Order-book imbalance
- **Formula** — `(Σ bid size − Σ ask size) / (Σ bid size + Σ ask size)` over the top N levels
- **Normalisation** — bounded by construction; N-TRAIL the depth total
- **Horizon** — 1–15 min
- **Validation risk** — **HIGH.** N is a free parameter — fix it in advance. Deep levels are largely non-executable and can be spoofed.

### PF-34 · Depth collapse
- **Formula** — `total depth within 10 bp of mid, relative to its trailing median`
- **Normalisation** — N-TRAIL
- **Horizon** — 1–30 min
- **Validation risk** — **HIGH.** Snapshot cadence bounds resolution; reconnect gaps look identical to genuine collapse and must be logged and excluded.

---

## P5 — Options positioning (requires ingestion; CBOE free)

### PF-40 · Net dealer gamma exposure (GEX)
- **Mechanism** — if dealers are net short gamma they must hedge *with* price moves, amplifying them; net long gamma means hedging *against* moves, suppressing them. This is the clearest mechanical participant-impact story in the catalogue.
- **Formula** — `GEX = Σ_k OI_k · γ_k · M · S² · sign_k`, `sign = +1` calls, `−1` puts
- **Normalisation** — divide by trailing 60-day |GEX| median
- **Horizon** — 1–5 days
- **Validation risk** — **HIGH, and it is an assumption not a measurement.** `sign_k` encodes *"dealers are short calls and long puts"*, which is unobservable and is the entire mechanism. Also: LSE greeks are vendor-modelled, CBOE publishes its own — **never mix the two sources within one GEX series.**

### PF-41 · Gamma flip level
- **Formula** — the spot price S at which `GEX(S)` changes sign
- **Normalisation** — expressed as distance from spot in ATR units
- **Horizon** — 1–5 days
- **Validation risk** — **HIGH** — inherits PF-40's dealer-sign assumption entirely.

### PF-42 · Strike concentration / pinning
- **Mechanism** — large open interest at a strike concentrates hedging flow near it into expiry.
- **Formula** — `OI at the nearest strike / total OI within ±2%`
- **Normalisation** — bounded [0, 1]
- **Horizon** — intraday into expiry
- **Validation risk** — **Moderate.** Needs no dealer-sign assumption — which makes it the **cleanest test in P5** and the right one to run first.

### PF-43 · Volatility term structure slope
- **Formula** — `IV(30d ATM) − IV(7d ATM)`, ATM by |delta − 0.5|
- **Normalisation** — N-TRAIL percentile
- **Horizon** — 1–10 days
- **Validation risk** — **Moderate.** Interpolation across strike and expiry dominates the estimate; the scheme must be fixed in advance.
