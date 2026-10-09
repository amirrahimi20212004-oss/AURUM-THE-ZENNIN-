# M92 — Updated Research Roadmap

## The success condition, answered

The brief asks:

> Which findings survive bid, mid, ask, validation, regime changes, instrument
> changes, measured costs and known artifacts, and therefore deserve further
> research?

**No tradeable edge survives. One cost result does.**

| Finding | Verdict |
|---|---|
| F-01 `distance_from_prev_low` | **ARCHIVED** — KR-1, KR-2, KR-5 |
| F-02 `distance_from_prev_high` / `candle_return` | **ARCHIVED** — same relationship as F-01 |
| F-03 `session = new_york` drift | **ARCHIVED** — KR-5 (4.9× short at measured cost) |
| F-10 execution-state long memory | **SURVIVES** — instrument-local, small, not directional |

Everything else the programme produced is a measurement fact rather than a
market claim: how to label without contaminating (F-04), how not to normalise
(F-05), what the vendor's fields mean (F-07, F-12, F-13, F-14, F-15, F-20,
F-21), what execution costs (F-08), and that volatility clusters (F-06).

## What this changes about M84's decision

M84 chose **E — stop market-edge discovery** and named its own weakness: the
largest term in the stopping criterion was assumed, not measured. Its strongest
rival was *"acquire quote-level data"*, precisely because concluding "stop" from
an assumed number would repeat the failure M80 caught.

M92 removed the assumption. The measured spread is **0.60**, four times the
0.15 the M83 decomposition supposed and 2.4× the whole configured constant — and
that is quoted spread alone, before any slippage.

**M84's decision holds, now on measured friction, live-spread data, horizons out
to 60 hours, and three instruments.** The one thing it said it could not do has
been done, and it did not change the answer.

---

## Recommended next work

### Do not do

**Do not resume edge discovery.** Part 2's failure pattern is scattered across
different branches, which is what a set of findings with no underlying edge
looks like — not a single fixable obstacle. Part 4 closes the long-horizon
escape route: the noise ceiling *rises* with horizon while the effect falls.

**Do not spend on institutional data yet.** The staged plan's own logic applies:
prove something can be extracted from the free layers first. Nothing has been.

**Do not build strategy on F-10.** It is worth 0.074 px of expected spread
difference at ten minutes. It belongs in a cost model, not a signal.

### Do — in priority order

**1. Close B-03's spread half. (Ready now.)**
DOC-11 has carried B-03 since it was written: no bid/ask series, so no spread
magnitude, so `CostModel` has no defaults. Aurum now has real tick bid/ask for
three instruments. The measurement exists; it needs to become configuration,
with M91's two constraints attached — usable history begins **2026-07-22**, and
the pinned era before it carries no tick-level spread information.
The slippage half stays open: it needs fills, not quotes.

**2. Wire `validation_rules.yaml` into ingestion. (Ready now.)**
Ten machine-readable checks exist and none runs automatically. VR-001
(pinned-fraction) and VR-002 (spread density gap) would each have caught a
2026 artifact before it reached a milestone report. An artifact caught in a
research script is caught once.

**3. Keep the recorders running. (Ready now, and time-sensitive.)**
Coinbase trades, Coinbase L2 depth, CBOE option open interest. None can be
reconstructed later; every day not recorded is gone. This is the only work whose
value strictly decreases with delay.

**Deployment constraint, stated plainly:** the recorders are built and tested but
this environment is ephemeral, so nothing is accumulating yet. They need a
persistent host and a scheduler. Until that exists, Parts 7–9 are capability,
not collection.

**4. Accumulate live-spread history. (Passive, 12 months.)**
Participant linkage of execution state is blocked on overlap, not analysis: the
M89 corpus is 2021–2024, live spread starts 2026-07-22, and COT is weekly, so
the current window holds 2–3 releases. Roughly 12 months gives ~50. Nothing to
decide; the data needs to exist.

**5. Answer F-03's open question. (Small, bounded.)**
Is the New York drift a clock property or vendor quote-density? It is archived on
cost, so this does not revive it — but it is the only Class A finding with a
clean sign record across three instruments and four years, and nobody knows
whether it was ever real. The tick data to test it now exists.

**6. Publish the methodological result.**
M83 named this the programme's one output worth defending in five years, and it
is still spread across milestone reports. The claim is:

> A labelling convention that shares a single price between a state and its
> outcome manufactures apparent predictive structure of the same magnitude as
> everything the programme had discovered.

M80 predicted all ten IC signs from the formulas before looking. M92 adds three
companions: the ATR denominator inverting four of four volatility relationships;
a vendor spread field that is hour-stamped for two months and live thereafter,
with no field distinguishing them; and a price-definition test that could not
fail because 84% of its window made the two series affine shifts of each other.

The through-line is not "we found no edge". It is **how many ways a measurement
can look correct and be arithmetic**, and each was caught by a test designed to
be capable of failing.

---

## Proposed M93

**M93 — Measurement Infrastructure Consolidation.** Not a discovery milestone.

| Section | Deliverable |
|---|---|
| A | Close B-03's spread half: measured spread into `CostModel`, with the 2026-07-22 boundary enforced |
| B | `validation_rules.yaml` wired into ingestion, VR-001 and VR-002 blocking |
| C | Recorders deployed to a persistent host with a scheduler; first 30 days of accumulation verified |
| D | F-03's clock-vs-vendor question answered on tick data |
| E | The methodological result written as a single standalone document |

**Success condition:** no new market claim is made. Every deliverable is
infrastructure, a closed blocker, or a written-up result that already exists.

**The question M93 does not ask is whether there is an edge.** M92 answered
that, and the answer does not improve by being asked again with the same data.
