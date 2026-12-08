# Aurum Minimal Replay Demonstration — Design (2026-11-09)

**Status: DESIGN ONLY. Not executed.** No outcome below is real: values are placeholders to be computed by the
engine. This document demonstrates *mechanics*, **not predictive performance**.

## 1. Scope

* **One market** (NQ) with ES/ZN as cross-asset context.
* **One horizon:** overnight (RTH close → next RTH open), with a next-session forecast as a secondary output.
* **Episodes:** the 10 sessions before and after one scheduled FOMC meeting inside DEV
  (**2019-07-31** decision; the replay window is 2019-07-17 → 2019-08-14).
* **Data permitted and already held:**
  * CME NQ 1-min DEV bars (`market_cme_dev.pkl`), used for everything NQ in the demo.
  * ES/ZN daily bars. ES/ZN are *not held*, so the demo either runs NQ-only or waits for the approved $0.03
    purchase.
  * FOMC calendar date/time: public and scheduled in advance. Entered manually from the official calendar with
    provenance once federalreserve.gov is reachable; until then it is marked `UNAVAILABLE`, and the demo shows
    the fail-closed path.
* **Why a DEV period:** DEV is permitted, but already explored. The demo's numbers are therefore **not evidence**,
  by construction.
* **Contamination note:** the designer and any LLM already know how markets behaved after this meeting. That is
  exactly why LLM output in historical replay is tagged `CONTAMINATED_HISTORICAL`.

## 2. Walk-through: what the engine would do at T = 2019-07-30 15:59:59 ET (FOMC T−1 close)

1. **Observe.** `as_of(T)` returns:
   * NQ bars up to 15:59:59;
   * prior-session statistics (return, range, rv20);
   * the overnight-gap history;
   * calendar facts: FOMC statement on 2019-07-31 at 14:00 ET (`available_time` = its publication date, weeks
     earlier).

   Not available: consensus surprise, options positioning. Both are listed under `unavailable`.
2. **Identify relevant information** (relevance engine, model trained on data with `available_time < T`):
   * context = {event_state: FOMC_T−1, vol_tercile: <computed>, trend_state: <computed>};
   * output: blocks ranked by the lower confidence bound of R. With only price data (and policy data if purchased),
     the expected honest output is *"no block demonstrably relevant beyond the baseline"*.
3. **Form a market opinion** (interpretation layer; optional; contaminated): competing explanations, e.g.
   "an easing priced in by fed funds futures → limited overnight information" versus "pre-announcement risk premium
   (literature, decayed after 2015)". It adds overlooked questions and invalidation conditions. It is text only.
4. **Generate a forecast:**
   * M0 unconditional overnight distribution and M1 price-only model, both trained on data before T;
   * output: P(up), quantiles and expected net bps after costs, with uncertainty.
5. **Make a hypothetical decision.** BUY only if expected net value − k·uncertainty > 0 and the prop rules permit
   overnight holding (`UNVERIFIED`, so a prop-mode run must WAIT). The expected result is **WAIT**. The decision
   record (replay design §5) is appended to the hash-chained log.
6. **Advance the clock** to 2019-07-31 09:30. The overnight outcome becomes visible only to the evaluator. The
   14:00 statement becomes visible only at 14:00.
7. **Reveal the outcome.** The evaluator scores the forecast (log score, PIT value, interval coverage) and the
   decision (realised net, counterfactual BUY/SELL).
8. **Investigate a failure.** Suppose a later decision in the window (e.g. the post-FOMC session) loses. The
   mechanical attribution table is produced: inside interval? calibrated bucket? missing information *available*
   at T? execution versus forecast? The LLM step then lists questions.
9. **Identify a potentially overlooked factor.** An illustrative example: *"the reaction of 2-year Treasury futures
   to the statement (policy-surprise sign) was available intraday but unused."* The fact pack confirms whether ZN
   or ZQ data existed in the store before the decision; if it did not, it is hindsight.
10. **Propose a hypothesis.** "After FOMC statements, the sign of the 30-minute ZN reaction predicts the NQ return
    from the statement to the next RTH close." It is falsifiable, with a horizon, required data and economic
    rationale (policy-surprise transmission). The registry first checks it against rejected ideas: pre-FOMC drift
    is related but different (post- versus pre-announcement), so it is allowed, but it counts in the "FOMC"
    multiplicity family.
11. **Explain independent validation:**
    * the 2019-07-31 episode is quarantined (`DEVELOPMENT_ONLY`);
    * the test uses all FOMC meetings in discovery 2010–2016 (≈ 56) with ZN/NQ hourly bars (≈ $0.76 combined);
    * the confirmation is on DEV 2017–2021 (≈ 40 meetings) excluding the trigger;
    * VAL (16 meetings) is used once, only for a survivor;
    * power is computed beforehand. ≈ 56 events can detect only large effects (correlation ≳ 0.5 at the Holm
      level), so a likely outcome is "not detectable", reported as such.

## 3. What the demonstration proves and what it does not

| Proves (if the build passes its acceptance tests) | Does not prove |
|---|---|
| Point-in-time discipline, fail-closed missing data, immutable logging, evaluator isolation, the investigation → hypothesis → quarantine → independent-test workflow, deterministic replay | Any predictive skill, any edge, any value of the LLM layer (contaminated period) |

## 4. Acceptance tests for the demo build

* The log hash is identical across two reruns.
* Prefix-invariance and future-perturbation tests pass for every decision.
* The evaluator cannot read the overnight outcome before 09:30 (seeded test).
* With the FOMC calendar `UNAVAILABLE`, the event-state feature is `UNAVAILABLE` (not "no event") and prop-mode
  decisions are WAIT.
* The investigation record contains the quarantine tags and a registry entry with a power calculation.
