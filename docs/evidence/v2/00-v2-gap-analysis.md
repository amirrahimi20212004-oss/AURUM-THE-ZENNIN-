# Aurum V2 — Gap Analysis and Roadmap for the Forecast-First Reorientation

**Date:** 2026-09-14
**Published artifact:** https://claude.ai/code/artifact/2349d81e-8556-4714-9815-7246378becd5
**Reproducible basis:** `horizon_economics.py` in this directory; layer reachability from
`docs/evidence/programme-review/reachability.py`

**Verdict: adopt V2, with one non-negotiable addition.**

**The reorientation is economically correct, and by more than the brief claims.**
At 0.5 s a perfect directional forecast captures 0.9% of a 10 bps round trip; at
5 days on XAU it captures ~1,600%. Breakeven edge `d* = C/2M` falls from
unreachable to **3.1 percentage points** on 5-day gold.

**But the constraint moves rather than vanishes.** Small edges need enormous
samples and long horizons produce few forecasts per year. A 5-point edge needs
~1,565 resolved forecasts: **31 years on one instrument, 3.1 on ten, 0.8 on forty.**

**The addition: breadth is load-bearing.** It is the only mechanism that closes the
calibration loop inside a working lifetime. A forecast-first Aurum on 1–3
instruments cannot validate itself, ever.

**The gap, measured.** Layer reachability from any entry point that ever produced a
result:

| Layer | Reachable | V2 priority |
|---|---|---|
| 1 Forecast | **0%** | first |
| 2 Regime | 27% | second |
| 3 Edge | **0%** | third |
| 4 Participant | **0%** | fourth |
| 5 Execution | **87%** | last |
| 6 Risk | 30% | sixth |
| 7 Portfolio | 20% | seventh |

**The codebase is a precise inversion of the architecture V2 proposes.** V2 is not
a refactor; it is the first build of the system, on top of 79,067 lines that have
never executed.

**Highest-EV next action: M98, three days — count the effectively independent
instruments.** Under ~15 and V2 cannot validate its own forecasts inside a decade.

---

Execution Intelligence is 87% reachable. Forecast Intelligence is 0%. Edge Intelligence is 0%. The codebase is a precise inversion of the architecture V2 proposes — which means the reorientation is not a refactor, it is a construction project on top of a foundation nobody has poured.

The strategic direction is right and the arithmetic supports it more strongly than the brief claims. What the brief is missing is the constraint that replaces cost once you move to multi-day horizons, and that constraint dictates an architectural requirement the brief does not mention.

## Verdict: adopt it, with one non-negotiable addition

**The reorientation is economically correct and the measured evidence backs it hard.** At half a second, a perfect directional forecast captures 0.9% of a 10 bps round trip. At five days on gold it captures roughly 1,600%. Moving the alpha horizon from seconds to days improves the cost ratio by about three orders of magnitude, and turns cost from the binding constraint into a rounding error.

**But the constraint moves rather than vanishes.** A tradeable multi-day edge is small — three percentage points of probability on five-day gold clears costs — and small edges need enormous samples. A five-point edge needs about 1,565 resolved forecasts to establish. On one instrument at a five-day horizon that is **31 years**.

**The addition: breadth is not optional in V2. It is what makes the calibration loop close inside a human lifetime.** Across forty instruments the same test takes ten months. A forecast-first Aurum running on one to three instruments cannot validate itself, ever, and would spend years producing forecasts it can never score.

## Layer readiness, measured

Every module mapped to a V2 layer, with transitive reachability from any entry point that has ever produced a result. This is the gap analysis and the architecture diagram in one object.

*[figure: the seven V2 layers with reachability — Forecast 0%, Edge 0%, Participant 0%, Execution 87% — see artifact]* Reachable from a script, `main` or the API Partially reachable Inert — written, tested, never executed

*Transitive import-graph reachability across 51 modules, computed this session. Layer assignment is mine; a module serving two layers is counted once, in the higher one.*

## The reorientation is right, and here is the number

The case for moving the alpha horizon up is stronger than the brief states. It is also measurable from data Aurum already has.

| Horizon | Perfect foresight ÷ 10 bps round trip | Regime |
| --- | --- | --- |
| **0.5 seconds** | 0.009× | Cost is 11,400% of the entire available move |
| **5 minutes** | 0.39× – 0.73× | Cost still dominates. This is where Phase 3 died |
| **1 hour** | 1.9× – 4.5× | Crossover. Marginal |
| **1 day** | 11× – 47× | Cost becomes a minor term |
| **5 days** | 27× – 152× | **Cost is a rounding error** |

`[CAUTION]` Those ratios extrapolate a fit measured over 0.5–300 seconds. A direct sanity check from daily volatility agrees on direction and magnitude: five-day expected absolute moves are ~161 bps on XAU/USD, ~80 bps on EUR/USD, ~178 bps on SPX — that is **8× to 18× a 10 bps round trip**, against 0.009× at half a second.

#### What that buys, stated as a required edge

For a directional forecast at probability `0.5 + δ` on an expected move `M`, paying `C` round trip: `EV = 2δM − C`, so the breakeven edge is `δ* = C / 2M`.

on five-day XAU/USD at a 10 bps round trip. On twenty-day XAU it is 1.6 points. **At the sub-second horizons Phase 3 was built for, no achievable δ clears costs at all.** That is the whole reorientation in one number, and it is why V2 is right.

## The constraint moves from cost to sample size

This is the part the brief does not address, and it determines whether V2 is buildable.

A small edge is easy to trade and hard to *prove*. Distinguishing a forecaster with true rate `0.5 + δ` from one at `0.5` needs a sample that grows as `1/δ²` — and long horizons produce few forecasts per year.

| Claimed edge | EV per forecast(XAU 5-day) | Forecasts to establish | 1 instrument | 10 | 40 |
| --- | --- | --- | --- | --- | --- |
| 2 points | −4 bps | 9,806 | 195 yr | 19.5 yr | 4.9 yr |
| 3 points | −0 bps | 4,356 | 86 yr | 8.6 yr | 2.2 yr |
| **5 points** | **+6 bps** | **1,565** | **31 yr** | **3.1 yr** | **0.8 yr** |
| 8 points | +16 bps | 609 | 12 yr | 1.2 yr | 0.3 yr |
| 10 points | +22 bps | 388 | 7.7 yr | 0.8 yr | 0.2 yr |

#### The architectural requirement the brief is missing

**Breadth is load-bearing in V2.** It is not diversification, it is not a portfolio nicety — it is the only mechanism that makes the calibration loop close inside a working lifetime. Forty instruments turn a 31-year validation into ten months.

This has concrete design consequences the brief should absorb: the forecast object must be instrument-agnostic from the first line; the data layer must support forty-plus instruments before Layer 1 produces anything; and **Layer 7 stops being the last layer and becomes a Layer 1 prerequisite**, because cross-sectional independence is what determines the effective sample size.

### Three mitigations, honestly priced

- **Parallel instruments** — divides the wait by the number of genuinely independent instruments, which is always fewer than the number traded. Correlated instruments share information and do not divide cleanly.
- **Overlapping windows** — daily-start five-day forecasts give five times the count but share four days of data each. Effective sample size rises far less than nominal count, and naive treatment inflates confidence. Use a block bootstrap for the interval.
- **Backfilled resolution** — instant and radioactive. It reintroduces every bias that killed M76–M82. Permissible only under a pre-registered, frozen out-of-sample split reserved before any look.

#### The shortcut that actually works

**Calibration machinery is horizon-agnostic. Debug it where outcomes are cheap.**

Hourly forecasts resolve ~6,048 times per instrument-year against ~50 for five-day. They are economically worthless — M93-Zero put the viability crossover around 20 minutes — but they are *perfect* for proving that forecast → resolve → score → update actually runs, because a broken loop shows up in days instead of years.

**Validate the machinery on hourly. Run the alpha on multi-day.** That separation is the single highest-leverage decision in the V2 build order, and it is free.

## Three specifications

### Forecast Intelligence — Layer 1

The brief's forecast object is right and needs one correction plus two additions. **A producer cannot set its own `calibration_score`** — that is attached by the scorer, or the forecaster is marking its own homework.

```python

# aurum_core.forecast — a LEAF module, importing nothing from the domain.
# This is forced: edge already imports research, so a resolver that both
# can call must sit beneath both or the dependency graph cycles.

Forecast:
    forecast_id        # content hash of everything below
    forecast_time
    producer           # module + version, so a bad forecaster is identifiable
    instrument         # ADDED: breadth is the binding constraint; scope every forecast
    baseline_id        # ADDED: the simpler model this must beat (research rule 5)
    distribution
    uncertainty
    confidence
    decision_relevance
    resolves_at        # REQUIRED
    resolution_key     # REQUIRED
    # NO outcome. NO calibration_score. Those live in separate records.

Resolution:  forecast_id · resolved_at · observed_value · resolver
Score:       forecast_id · scored_at · metric · value · scorer_version

```

**`baseline_id` is the field that enforces the brief's own fifth research rule.** A forecast that does not name the simpler model it claims to beat cannot be judged against one, and "outperforms a simpler baseline" becomes an aspiration rather than a check.

### Execution Intelligence — Layer 5

The demotion is correct and the brief understates how much of it already works. `marketdata` and `pipeline` are 87% reachable — **they are the most production-ready code in the repository.** Keep them unchanged.

What changes is the contract. Execution's output must be an *expectancy delta*, not a signal: given an approved forecast, what does this entry timing add to or subtract from its EV, with a confidence interval? **If execution cannot demonstrate a measurable improvement against a naive immediate-fill baseline, it is ceremony** — and the naive baseline must be logged on every trade so the comparison is automatic rather than occasional.

Deprioritise, per the brief and per the measured evidence: queue-position optimisation, tick prediction, market making, HFT-style alpha. `[FACT]` M93-Zero measured passive margins of −0.07 bps on BTC and −0.21 bps on ETH at a *zero* maker fee — adverse selection exceeds the half-spread by 5× to 25×.

### Portfolio Intelligence — Layer 7, promoted

The brief places this last. **The sample-size arithmetic moves it to the front.** Portfolio construction is what determines how many independent forecasts per year the system generates, which determines whether Layer 1 can ever be validated.

Its first job is therefore not allocation. It is **selecting the instrument universe to maximise independent forecast throughput** — measured as effective sample size after accounting for cross-sectional correlation, not as instrument count. Allocation logic can wait; universe selection cannot, because every month spent forecasting three instruments is a month of un-validatable output.

The existing 9,173-line `portfolio` module is inert and was built for an edge that never existed. **Do not wire it. Read it for reusable primitives, then build universe selection as a small new component** against the forecast registry.

## Milestones, governance and debt

Ordered so that every milestone can fire a kill gate, and so the cheapest disqualifying test runs first.

| ID | Milestone | Effort | Kill gate |
| --- | --- | --- | --- |
| M98 | **Universe feasibility.** How many instruments can Aurum obtain clean daily data for, and what is their effective independent count after correlation? | 3 days | **Under ~15 effectively independent instruments → V2 cannot validate itself. Stop before building Layer 1** |
| M99 | **`aurum_core.forecast` leaf module** — three records, import-linter contract saying it imports nothing | 3 days | Any domain import appears → the design has already failed |
| M100 | **Hourly loop proof.** A deliberately trivial forecaster (climatology) on hourly horizons, resolved and scored end to end | 1 wk | PIT non-uniform on a known-good synthetic → the harness is broken. **Fix before any real forecaster exists** |
| M101 | **Baseline battery.** Climatology, random walk, and persistence, scored on every horizon. These are what everything must beat | 1 wk | Baselines cannot be beaten by a naive conditional model → the data has no exploitable structure at these horizons |
| M102 | **Multi-horizon forecaster v1**, conditional empirical distributions only. No latent states, no HMM, nothing that cannot be explained in one sentence | 3 wk | CRPS does not beat the M101 baselines out-of-sample → the layer has no content |
| M103 | **Regime layer**, only if M102 shows conditioning helps. Observed-state semi-Markov first; HMM only if it beats the observed chain | 4 wk | Latent states do not beat observed states → use observed. **This gate has never once been run in this programme and should be** |
| M104 | **Edge gate.** Wire the existing `edge/` calibration to the forecast registry. The mathematics exists; only the wiring does not | 1 wk | Brier still returns `None` on a production-shaped forecast → the wiring did not close |
| M105 | **Execution expectancy delta** against a naive immediate-fill baseline, logged on every trade | 3 wk | No measurable improvement over naive fill → Layer 5 is ceremony; keep the data plumbing, drop the intelligence |
| M106+ | **Unscheduled by design.** Risk and portfolio allocation only after a calibrated forecaster exists. Building them first is exactly how 79,067 inert lines came to be written | — | Any milestone proposed before M104 reports → reject on ordering grounds |

### Governance updates

- **A forecast without `resolves_at` and `resolution_key` cannot be constructed.** Enforce at the type, not in review. This is the brief's own rule made structural.
- **A forecast without `baseline_id` cannot be scored.** Rule 5 becomes automatic rather than aspirational.
- **Producers may not write scores.** Separate records, separate writers, append-only.
- **`UNRESOLVABLE` is a recorded state**, never a silent drop — otherwise the registry develops the survivorship bias M92 found in the equity panel.
- **New rule the brief should add: no module may be merged while unreachable from an entry point.** The single measurement that would have prevented 79,067 lines, and it is one CI check.

### Merge, deprecate, retain

#### Retain unchanged

- `marketdata`, `pipeline` — 87% reachable, the most production-ready code here
- `edge/calibration.py`, `probability/` — the mathematics is correct and tested; only the wiring is missing
- `risk` — reachable, and deterministic governance must stay machine-enforced
- `research/` — the harness, including the resolution machinery V2 needs

#### Deprecate now

- `paper`, `shadow`, `challenger` — 6,445 inert lines of execution ceremony
- `portfolio`, `portfolio_intelligence`, `strategy_evolution`, `alpha_discovery`
- `knowledge_graph` + `knowledge_graph_engine`, `causal_reasoning`, `symbolic_reasoning` — 7,422 lines serving a regime layer that should start as a transition matrix
- `analytics`, `operator` — 13,760 lines, unassignable to any V2 layer

### Technical debt, ranked

- **79,067 inert lines.** Archive on a branch, remove from the build. They are why a clean clone cannot run its own tests.
- **30 copies of `Base`, `get_engine` and `session_scope`** instead of one in `common/`. One day, no behaviour change, and it unblocks the ~74% of tests currently gated behind Postgres.
- **`EdgeObservation` fuses forecast and outcome** — `outcome` required, `expected_probability` optional. The new leaf module routes around it without a migration.
- **`edge` → `research` dependency direction** prevents the resolver from living in either. Already handled by the leaf design.

## Attacking V2, and this analysis

#### Against V2

- **Multi-day directional forecasting is the most crowded problem in finance.** Cost stops binding and competition starts. V2 trades a constraint Aurum measured for one it has not.
- **The layer stack is seven deep and each layer multiplies the ways to be wrong.** The brief's own rule five — beat a simpler baseline — should be applied to the architecture itself. A two-layer system of forecast plus risk would be far easier to validate.
- **Nothing here addresses whether Aurum has an information source others lack.** Forecast-first does not supply one; it relocates the question.
- **Scenario trees, distribution shape and expected holding period** are four more things to calibrate, each needing its own resolved-outcome stream. Ship a single scalar probability first.

#### Against this analysis

- **The horizon ratios extrapolate a 0.5–300 s fit by four orders of magnitude.** I cross-checked against daily volatility and the direction holds, but treat the magnitudes as indicative.
- **The sample-size table assumes independent forecasts.** Overlapping windows and correlated instruments both inflate nominal counts; the real wait is longer than the 40-instrument column suggests.
- **The layer mapping is my judgement**, not the repository's. A different assignment moves percentages, though not the 0% / 87% inversion.
- **Reachability is static.** Re-run with runtime coverage before archiving anything.

#### Highest-EV next action

**M98. Three days. Count the instruments.** How many can Aurum obtain clean, survivorship-free daily data for, and how many are effectively independent after correlation?

If the answer is under roughly fifteen, **V2 cannot validate its own forecasts inside a decade**, and that is worth knowing before Layer 1 exists rather than three years into producing unscoreable forecasts. If it is forty or more, the whole architecture becomes testable in under a year and everything else in this document is worth building.

`[OPINION]` This is the same lesson the programme has now learned four times in different clothing: **the cheapest disqualifying measurement goes first.** Here it costs three days and it gates a multi-year construction project.

**Measured this session:** transitive import-graph reachability across all 51 modules mapped onto the seven V2 layers; perfect-foresight cost ratios by horizon from `m93zero-result.json`, cross-checked against daily-volatility estimates; breakeven edge `δ* = C/2M` and the sample size required to establish it at 80% power, two-sided α = 0.05.

**Assumptions that carry the argument:** a 10 bps round trip, which no one has verified against an actual fee schedule and which scales every economic figure linearly; independent forecasts, which overlapping windows violate; and normally-distributed moves for the volatility cross-check, which understates tails and therefore understates `E|move|` — an error in V2's favour.

**What I would push back on hardest:** the brief asks to transform the platform. The measurement says the platform's forecast, edge and participant layers have never executed a single line. **V2 is not a transformation of a working system — it is the first build of one**, on foundations that happen to already contain excellent, tested, unreachable mathematics. Naming it that way changes the schedule, the risk, and what counts as progress. `[OPINION]` This is not an independent review; it was produced by the same system that wrote several documents it builds on.
