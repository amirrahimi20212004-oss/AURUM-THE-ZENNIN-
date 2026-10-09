# Aurum Edge Discovery Phase 2 — Research Roadmap

Produced after M92 closed Phase 1 with no surviving directional edge.

| # | Document |
|---|---|
| 00 | `00-data-reality.md` — the catalogue audit that reframes everything |
| 01 | `01-disproven-and-unexplored.md` — 8 disproven classes, 7 untested |
| 02 | `02-domain-evaluation.md` — domains A–E scored by information gain |
| 03 | `03-phase2-programme.md` — M93–M97, success and kill criteria |
| 04 | `04-what-the-named-firms-would-do.md` — the benchmark question |

## The four findings that set the roadmap

**D-1 · The programme researched the shallowest instrument on the platform.**
XAU/USD has 18.8M ticks over 0.4 years. EUR/USD has **891M ticks over 17.0
years** — 47× the data, 42× the history — and is already verified free of both
2026 artifacts. Every tick-level constraint that bounded M90 and M91 is a
property of the `commodity` dataset, not of the market.

**D-2 · The equity panel is survivorship-biased and cannot be used.** 71 billion
ticks, 23 years, 3,982 symbols — and every delisted name absent. Cross-sectional
research on it would manufacture structure from the universe definition. Closed.

**D-3 · Order book data is a plan upgrade, not a vendor hunt.** LSE MBO returns
*"not available on your plan"*. The adapter, credential and export mechanics are
already built. **Pricing this is the highest-value hour available.**

**D-4 · Every cross-asset link in the brief has a shallow leg.** Rates 0.2y,
VIX 0.2y, futures 1.3y and European-only. Only FX↔FX is well-matched.

## Domain ranking

| Domain | EIG | P(edge) | Priority |
|---|---|---|---|
| E · Execution | 8/10 | <5% edge, **>80% cost result** | **1** |
| B · Order Book | **9/10** | 25–35% | 2 (gated on D-3) |
| D · Volatility | 7/10 | 20–30% | 3 |
| A · Participant | 4/10 | 10–15% | 4 |
| C · Cross-Asset | 3/10 | 5–10% | 5 |

## Milestones

| # | Milestone | Kills if |
|---|---|---|
| M93 | Generalise or kill F-10 on 17 years of FX | Excess collapses or reverses → Phase 2 starts with zero survivors |
| M94 | Execution cost surface, 62 pairs × 17 years | n/a — measurement; closes B-03's spread half |
| M95 | The liquidity provision inversion | Fill reconstruction cannot be validated → abandon, do not report |
| M96 | Volatility structure — is F-06 monetisable? | No persistence beyond first-order Markov → domain closes |
| M97 | Order book pilot | Book features at or below ceiling → last structural class closed |

**Critical path item that is not a milestone:** deploy the M92 recorders to a
persistent host. Coinbase trades, L2 depth and CBOE option open interest cannot
be reconstructed later, and nothing is currently accumulating.
