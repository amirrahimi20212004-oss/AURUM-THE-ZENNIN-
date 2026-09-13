# Aurum Edge Discovery Phase 2

**Governing principle:** Phase 1 (M76–M92) tested what is in the price path of
one instrument and found it, at every horizon and every price definition, at or
below its own noise floor. Phase 2 tests **how trades happen** rather than
**what prices did**, on the deepest survivorship-free data available, and is
ordered by how fast each milestone can be decisively wrong.

Every milestone below states a kill criterion that can fire. A milestone whose
kill criterion cannot fire is not a milestone, it is an expectation.

---

## M93 · Generalise or kill F-10 on seventeen years of FX

**The cheapest decisive test available, run first for that reason.**

F-10 — execution-state long memory — is the programme's only surviving finding.
It rests on **52 days of XAU/USD**, an instrument with 0.4 years of tick history.
EUR/USD has **17.0 years and 891 million ticks**, is never hour-stamped (0.00%
pinned) and was M91's own control for Artifact A.

| | |
|---|---|
| **Question** | Is execution-state long memory a property of dealer-quoted markets, or of XAU/USD in 2026? |
| **Method** | M91's pipeline, methodology frozen: exclude pinned stretches, p75/p90 thresholds from a training slice, Markov-surrogate excess at k ∈ {1,5,30,60}, run-permutation null, full-shuffle negative control. Extend across 62 pairs and 17 years. |
| **Datasets** | `fx` — held. No new access. |
| **Infrastructure** | Export pacing already solved (13 min/export, 5/hour). Bulk retrieval of 17 years × 62 pairs needs a **queue with resumability** — the only new component. |

**Success:** the Markov excess reproduces with the same sign in ≥90% of
pair-years across ≥10 years, on frozen thresholds.

**Kill:** the excess collapses toward zero or reverses sign on the deep sample.
F-10 is then archived as instrument- and period-specific, **and Phase 2 begins
with zero surviving findings** — which is itself the most informative outcome
available and must be reported as such, not softened.

**Secondary output:** a decade-scale answer to whether the 2026 hour-stamping
artifact has analogues in FX history. Every other Phase 2 milestone inherits it.

---

## M94 · The execution cost surface — 62 pairs × 17 years

| | |
|---|---|
| **Question** | What does trading actually cost, as a function of instrument, session, volatility regime and time, measured rather than configured? |
| **Method** | M90's spread measurement at scale, with M91's two mandatory exclusions (pinned stretches, density-gap quarantine) applied automatically via `validation_rules.yaml`. |
| **Datasets** | `fx` (held), `commodity` and `index` post-2026-07-22 for continuity with M90/M91. |
| **Infrastructure** | **VR-001 and VR-002 wired into ingestion as blocking checks.** M92 wrote ten machine-readable rules and none runs automatically. |

**Success:** `CostModel` receives measured spread magnitudes per instrument,
closing the spread half of **B-03** — open since DOC-11 was written. Slippage
stays open; it needs fills, not quotes, and no quote data substitutes.

**Kill:** none applicable. This is measurement, not hypothesis. Its risk is
irrelevance, not error — and irrelevance is ruled out because every other
milestone's economics depend on it.

**Why second:** no domain can be evaluated for profitability against a cost
surface covering one instrument for 52 days.

---

## M95 · The liquidity provision inversion

**The most important conceptual change in Phase 2.**

M90 measured the spread as a **cost**: 0.60 price units, 2.4× the configured
constant. Every firm named in the Phase 2 brief that actually makes money in
this market earns that number rather than paying it. Aurum has spent seventeen
milestones modelling itself exclusively as the taker.

| | |
|---|---|
| **Question** | Would passively providing liquidity, at measured spreads with worst-case queue assumptions, have had positive expected value? |
| **Method** | Reconstruct hypothetical resting orders from the quote series; a fill requires price to trade through the level. **Assume worst-case queue position throughout**, giving a strict lower bound on fill rate and therefore a conservative P&L. Measure adverse selection directly: do fills predict subsequent moves against the provider? |
| **Datasets** | `fx` quote series (held). Coinbase trades, for aggressor-labelled validation on the one venue where labels exist. |
| **Infrastructure** | None new. |

**Success:** a signed, bounded answer with an explicit adverse-selection term.
"Provision is negative after adverse selection, by this much" is a full success —
it converts an open strategic question into a measured one.

**Kill:** if fill reconstruction cannot be validated against any ground truth,
the study is **unfalsifiable and must be abandoned rather than reported**. The
honest constraint: without queue position (MBO), fill inference is a bound, not
a measurement, and the report must say which.

**Why third:** it is the highest-value question Aurum has never asked, and it is
answerable from held data — but its precision is capped until Domain B's data
exists.

---

## M96 · Volatility structure — is F-06 monetisable?

| | |
|---|---|
| **Question** | F-06 measured volatility clustering at **IC +0.318**, ~25× any directional effect the programme produced, then set it aside as "non-directional". Is that a property of the effect or of instrument access? |
| **Method** | Realized-volatility term structure and regime transitions on 17 years of FX; persistence and transition analysis reusing M91's framework, which was built for exactly this shape of question. Compare the realized surface against implied where implied exists. |
| **Datasets** | `fx` (held) for realized. **Implied is the constraint** — VIX 0.2 years, `options` 12.3 years of contract ticks, CBOE open interest forward-only. |
| **Infrastructure** | Options recorder deployed and accumulating (see below). |

**Success:** a characterised volatility regime structure with out-of-sample
validation on the M93 standard — frozen thresholds, separate period, sign
retention.

**Kill:** if realized-vol structure shows no persistence beyond a first-order
Markov surrogate — the same test that established F-10 — the domain closes.

**Explicit scope limit:** the variance risk premium **is not computable from
held data**. Any claim requiring an implied-vol history is out of scope for M96
and must not be smuggled in.

---

## M97 · Order book pilot — gated

| | |
|---|---|
| **Gate** | **Price the LSE MBO upgrade before Phase 2 is finalised.** It is a plan change with an existing vendor, not a new integration (D-3). If affordable, M97 moves to Priority 1 and this ordering changes. |
| **Question** | Does order book structure — queue dynamics, cancellation, replenishment, absorption, sweeps — carry information above measured friction? |
| **Method** | Bounded pilot on one instrument and one month before any commitment to scale. Book reconstruction validated against the trade tape as a correctness check before any predictive question is asked. |
| **Datasets** | LSE MBO (gated). Coinbase `level3`/`full` WebSocket as the ungated fallback — forward-only, crypto only. |
| **Infrastructure** | Book reconstruction from events; message-rate handling at a scale Aurum has never run; queue-position inference. **This is the largest engineering step in Phase 2 and should not be attempted before M93–M94 have validated the tick pipeline at scale.** |

**Success:** book-derived features exceed their permutation ceiling by a margin
that survives the M92 invariance matrix — all eight branches.

**Kill:** if book features sit at or below their permutation ceiling on a
correctly reconstructed book, **the last open structural class is closed**, and
the correct conclusion is that Aurum should not be in prediction at all and
should redirect entirely to execution and provision.

---

## Cross-cutting infrastructure

Required regardless of which milestone runs first.

| # | Change | Why | Status |
|---|---|---|---|
| I-1 | **Deploy the recorders to a persistent host with a scheduler** | Coinbase trades, Coinbase L2, CBOE option OI. None can be reconstructed later; **every day not recorded is permanently gone.** Built and tested in M92; nothing is accumulating. | **Critical path, not started** |
| I-2 | **Wire `validation_rules.yaml` into ingestion** | Ten machine-readable checks exist, none runs automatically. VR-001 and VR-002 would each have caught a 2026 artifact before it reached a milestone report. | Rules written, unwired |
| I-3 | **Resumable bulk export queue** | 17 years × 62 pairs against a 5-exports/hour cap is a multi-week job that must survive restarts. Current scripts are single-run shell loops. | Not started |
| I-4 | **Close B-03's spread half** | `CostModel` has had no defaults since DOC-11 was written. M94 supplies the measurement. | Blocked on M94 |
| I-5 | **Price the MBO upgrade** | Determines whether B is Priority 1 or Priority 5. Costs a conversation. | **Do this first** |

**I-1 is the only item whose value strictly decreases with delay.** It should
start before M93, because it costs nothing to run in parallel and everything to
postpone.

---

## What Phase 2 deliberately does not do

- **No indicator research, no retail TA, no pattern matching, no candle-based
  edge hunting, no feature mining without a structural mechanism.** Every
  milestone above names a market mechanism and tests it; none screens a feature
  space.
- **No attempt to rescue F-01, F-02 or F-03.** They are archived. If new
  evidence appears it will be new evidence, not a reinterpretation of the old.
- **No cross-sectional equity work** until a delisting-inclusive universe
  exists (D-2).
- **No variance-risk-premium claims** until implied-vol history exists (D-4).
- **No single-instrument directional studies at any horizon.** DC-1 and DC-4
  closed that class with adequate power, and repeating it with a new feature
  name is the same study.
