# M90 — Dealer Quote Behaviour and the Measured Cost of Trading

A **measurement study**. The objective was to replace Aurum's configured
friction constant with measured distributions, and it succeeds whether or not
any predictive information is found.

| section | contents |
|---|---|
| [A — Quote Corpus Audit](section-a-quote-corpus-audit.md) | Coverage, tick counts, missing bid/ask, timestamp quality, session coverage |
| [B — Spread Distributions](section-b-spread-distributions.md) | Whole sample, by month, by session — no averaging across regimes |
| [C — Execution Reality Surface](section-c-execution-reality.md) | Cost under 0.25 / 0.50 / 1.00 / measured |
| [D — Stability Analysis](section-d-stability.md) | Year and month distributions, structural breaks, stability score |
| [E — Impact on Aurum Metrics](section-e-impact.md) | M77 break-even recomputed under measured friction |
| [F — M91 Recommendation](section-f-m91.md) | The two-state cost model |
| [Validation](section-validation.md) | No-look-ahead, no-survivorship, reproducible counts |

## The headline: the distribution is bimodal, so a distribution is also the wrong object

XAU/USD, **9,554,056 ticks**, zero missing bid, zero missing ask, zero negative:

```
median 0.60   p75 0.64   p90 0.90   |   p95 2.75   p99 2.95   max 3.01
                                    ^
                     the cost TRIPLES between p90 and p95
```

That is not a fat tail. It is **two quoting regimes** — a normal one near 0.60
and a wide one near 2.75–3.00 — with very little between them. Aurum's
configured constant of 0.25 is **2.4× too low in the normal regime and 11× too
low in the wide one**.

## What the configured constant costs the programme

M77 published break-even at 40.54% against an observed 29.20% win rate. Those
R-multiples were net of a cost model charging 0.25; the measured median is 0.60,
so **0.35 price units per round trip was never charged to any trade**.

The risk unit is not recorded in M77, so it is swept rather than assumed:

| stop | break-even @ measured median | @ p95 |
|---|---|---|
| 0.5 ATR | 62.91% | *200.38%* |
| **1.0 ATR** | **51.73%** | *120.46%* |
| 2.0 ATR | 46.13% | 80.50% |
| 3.0 ATR | 44.27% | 67.18% |

*Italics exceed 100% — not win rates, but **unwinnable at any win rate**.*

At a 1 ATR stop: break-even rises **+27.6%** (40.54% → 51.73%), the shortfall
against observed win rate **doubles** (11.34 pp → 22.53 pp), and expectancy goes
from −0.334R to **−0.663R, 98.7% worse**.

**This strengthens the programme's conclusions.** Every economic verdict from
M82 to M86 found that nothing came close to paying friction, using 0.25. At 0.60
those verdicts hold by a wider margin.

## Three findings beyond the headline

**1. The wide regime is episodic, not ambient.** The entire second mode falls in
**June 2026**: its p90 is 2.87 against 0.64 in May and 0.637 in July. A spread
model fitted on the median would have shown no instability while the actual cost
of trading quadrupled for a month.

**2. Session medians are identical; session tails are not.** Every session quotes
a median of 0.60–0.64. But New York's p90 is **2.10** against London's **0.769** —
the wide regime is nearly three times more likely in NY hours. This inverts the
common assumption that Asia is the expensive session: Asia's p90 (0.86) is the
second *tightest*.

**3. Gold is cheaper than EUR/USD typically and three times worse in the tail.**
In basis points of price, the only comparable unit:

| instrument | median bp | p95 bp | p99/median |
|---|---|---|---|
| XAU/USD | **1.426** | **6.820** | **5.03** |
| EUR/USD | 1.885 | 2.249 | **1.28** |

So bimodality is **not a general property of quote data**. EUR/USD has almost no
second mode. It is a property of the instrument Aurum has spent nine milestones
on, and it was invisible for all nine because no spread data existed.

## Honest limitations

- **Slippage is unmeasured and cannot be measured** without execution records.
  Every figure here is the quoted spread and is therefore a **floor** on true
  round-trip cost, not an estimate of it.
- **XAU/USD has no year-over-year evidence** — 2.6 months in a single year.
- **The EUR/USD 17-year pull was still running at commit time**: 3 of 17 years
  retrieved, the rest accruing against the vendor's 5-exports/hour cap. The
  multi-year FX result is the part of Section D still outstanding.
- **Regime partitioning was not performed** — the regime reconstruction covers
  2021–2024 and the tick window is 2026. They do not overlap, so it was deferred
  rather than manufactured.

## Reproducing

```
export WORK=<output dir>
INSTRUMENT="XAU/USD" TICKS="<dir>/*.parquet" \
  python apps/core/scripts/research/m90/spread_analysis.py
python apps/core/scripts/research/m90/execution_impact.py
```

Sessions come from the production `intelligence.sessions.classify_session`, so
every partition here is directly comparable with M83's rather than approximately so.
