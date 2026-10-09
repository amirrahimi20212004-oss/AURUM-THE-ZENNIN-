# SECTION D — RESEARCH ROADMAP

Ranked by **expected information gain per engineering hour**, with calendar
latency treated as a first-class cost.

## The scheduling fact that reorders everything

Phases 2 and 3 have **no free historical archive**. Coinbase's book endpoint is
a snapshot; CBOE's options JSON is a delayed snapshot. Their samples accrue at
one day per day, and only from the moment a recorder starts.

Every day a recorder is not running is a day of Phase 2/3 sample permanently
lost. **Recording is a few hours of work; the wait is months.** So the recorders
belong at the top of the schedule *even though they produce no immediate
finding* — and the analysis that runs on data Aurum already owns should proceed
in parallel, not after.

## Ranked sequence

| # | Study | Hours | Latency | EIG/hr | Why here |
|---|---|---|---|---|---|
| **0** | **Start the recorders** — Coinbase trades + L2 book; CBOE daily OI for SPX/QQQ/GLD | **6–10** | **starts the clock** | n/a | Pure option value. Cheap now, impossible to backfill later. Blocks nothing. |
| **1** | **Measured friction model (PF-05, PF-01)** on XAU + EUR/USD ticks | **8–12** | none | **Highest** | Replaces the single most load-bearing unmeasured constant in the programme. Changes every prior economic verdict. |
| **2** | **Dealer quote behaviour (PF-01/02/03)** — does spread state precede volatility or returns? | 16–24 | none | High | First genuine participant question Aurum can answer with owned data. **FX gives 17 years of tick-level bid/ask.** |
| **3** | **Cross-market lead-lag (PF-20)** — what does gold react to? | 20–30 | none | High | Deepest history available (17 y FX ticks, 20 y candles). Reusable by every future study. |
| **4** | **COT backfill to 1986**, then re-test PF-10 | 10–16 | none | Moderate | Converts a null-from-weakness into a real test. Free data. |
| **5** | **Tick-activity dynamics (PF-04)** | 8–12 | none | Moderate | Cheap, but the series is non-stationary by 14× and semantically ambiguous. Low expectation. |
| **6** | **Strike concentration / pinning (PF-42)** | 12–16 | ~3 months | Moderate | The only P5 test needing **no dealer-sign assumption**. Run it before GEX. |
| **7** | **Order flow (PF-30/31)** — delta, CVD | 20–30 | **~6 months** | Moderate | Best mechanism in the catalogue; gated entirely on accumulated sample. |
| **8** | **Net dealer GEX (PF-40)** | 20–30 | ~6 months | Lower | Rests on an unobservable dealer-sign assumption. Only after PF-42 shows the OI data behaves. |
| **9** | **Book imbalance / depth collapse (PF-33/34)** | 30–40 | ~6 months | Lowest | Highest engineering cost, weakest priors, most spoofing exposure. |

## What must accompany every study

Non-negotiable, from M80–M86's record:

1. **Formula audit before computation** — write the feature and label formulas,
   predict the sign of their correlation from algebra alone. M80 did this and was
   right 10 of 10 with no market data. It is the cheapest test in the programme's
   history and it caught its largest error.
2. **Volatility control on every candidate** — H-M76-1 was a volatility effect in
   a structure costume; V-1 in M86 failed to discriminate for the same reason.
3. **Decile profile alongside every IC** — M83's Grade F turned on
   non-monotonicity, not on effect size. An IC without a monotone profile is not
   tradeable at any cost.
4. **Pre-registration before the data is opened**, with the abandonment condition
   fixed in advance. M86's transition pillar was abandoned by its own rule; that
   is the process working.
5. **Holdout untouched** until discovery and validation are both complete.

## What this roadmap deliberately does not do

- **No institutional purchase appears anywhere.** Phase 4's three questions
  remain unanswerable, because nothing has yet demonstrated an effect that
  additional CME data would sharpen.
- **No strategy design, no thresholds, no entries.** Every item above produces a
  *measurement* or a *classified effect*, never a rule.
