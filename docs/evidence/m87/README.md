# M87 — Participant Feature Layer

The missing component identified in M86: a catalogue of participant-derived
features, audited against what Aurum can actually obtain. No strategy rules, no
entries, no return estimates.

Every classification was verified against a live API response, a downloaded
file, or committed source. Nothing is asserted from expectation.

| section | contents |
|---|---|
| [A — Data Audit](section-a-data-audit.md) | 18 sources classified across Phases 1–3, each with update frequency, sample size, earliest history, complexity and leakage risk |
| [B — Feature Catalogue](section-b-feature-catalogue.md) | 19 features: ID, mechanism, formula, normalisation, horizon, validation risk |
| [C — Prioritisation Matrix](section-c-prioritisation.md) | Ranked on information gain, cost, replication probability, data quality |
| [D — Research Roadmap](section-d-roadmap.md) | Sequenced by information gain per engineering hour, with calendar latency as a first-class cost |
| [E — Recommended M88](section-e-m88.md) | Dealer Quote Behaviour and the Measured Cost of Trading |

## The four findings that shaped the roadmap

**1. Aggressor side is unavailable from LSE — for every asset class.** The
crypto tick schema carries a `side` column that the commodity schema lacks, but
on 2,500,000 consecutive BTC/USD ticks it is **0 in 100.00% of rows**, and the
live WebSocket omits the field entirely. `price` never equals `ask`, so it is the
bid rather than a trade price, and Lee-Ready cannot be applied either. **Delta,
CVD, absorption, imbalance and depth collapse are unbuildable on LSE data.**

*This corrects a claim made in the previous milestone's closing summary, that
LSE crypto ticks would support delta and CVD. They do not.*

**2. Phase 2 is viable on free venue data.** Coinbase is reachable and returns
per-trade `side` plus an L2 book of **20,811 bid / 21,118 ask levels** with
per-level order counts, free and keyless. Kraken and Bitfinex also respond.
Binance is geo-blocked from this environment.

**3. A verified sign trap in that data.** Coinbase's trade `side` is the
**maker's** side. Tested on 1,000 consecutive trades using the trade sequence
alone: `side="sell"` precedes an uptick **94.3%** of the time against **7.5%**
for `side="buy"`. So `side="sell"` means the **aggressor bought**. A naive delta
inverts the sign on ~94% of ticks and produces a confident, perfectly reversed
CVD. Any implementation must ship the uptick test as a unit test.

**4. LSE has no options open interest; CBOE gives it free.** No `open_interest`
field exists in either LSE options endpoint, so gamma exposure is not computable
from LSE at any price. CBOE's public delayed-quotes JSON returns **21,842 SPX
contracts carrying open interest**, with full greeks, IV, and **bid/ask sizes —
which LSE does not provide anywhere** — verified 200 for SPX, QQQ and GLD.

## The scheduling fact that reordered the roadmap

Neither Phase 2 nor Phase 3 has a free historical archive. Both are snapshot
sources whose sample accrues **one day per day, starting when a recorder starts**.

Recording costs 6–10 hours. Waiting costs months. So the recorders rank first
despite producing no immediate finding, and the analysis that runs on data
Aurum already owns proceeds in parallel rather than after.

## Recommended M88

**Dealer Quote Behaviour and the Measured Cost of Trading** — EUR/USD
(**890,901,860 ticks, 17 years** of tick-level bid/ask) and XAU/USD.

Chosen because its primary deliverable **cannot fail**: it replaces the
round-trip friction constant of 0.25 — which DOC-11 §5/§11 explicitly defers as
unmeasured — with a measured distribution. The median is **0.61** and p95 is
**2.55**. M84's break-even shortfalls move from 7.2×/4.1×/2.1× to
**17.9×/10.3×/5.3×**.

Aurum has been grading five milestones of research against a number it invented.
