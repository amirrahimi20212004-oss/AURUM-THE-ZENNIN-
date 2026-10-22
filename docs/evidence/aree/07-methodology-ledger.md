# AREE Methodology Ledger (Phase 8)

Append-only. This ledger is about **how Aurum researches**, not about
markets.

**Rules for changes:**
- AI may propose entries and regression tests.
- Changes to governance (thresholds, holdout rules, partitions) need the
  owner's explicit approval, recorded here with a name and a date.
- No entry weakens a statistical threshold or a holdout protection.

## A. Recurring research errors (inherited, from the evidence record)

Each line has a guard. Where AREE has an automated regression test, it
is named.

| # | error | sightings (evidence) | AREE guard |
|---|---|---|---|
| RE-1 | Bar-resolution look-ahead: the bar that sets direction also scores it | 9 (P911 §lessons; P834 ladder) | entry strictly at bar k after signal bars < k; `View` raises at k; `test_view_refuses_entry_bar` |
| RE-2 | Shared loader leaked future data (P816–P819) | 1, lasting 3 milestones | structural future-poisoning on synthetic **and real** sessions before any statistic (`test_future_poisoning…`, `pilot.leakage_gate`) |
| RE-3 | Forward-filled bars used as executable prices | P911 (found in P912) | sessions need all 390 minutes; nothing filled (`test_incomplete_session_is_dropped_not_filled`) |
| RE-4 | Vendor clock mis-documented (HistData "EST without DST") | P911 | bar 0 checked at 09:30 ET in winter and summer (`test_bar_zero_is_0930…`); clock = IANA tz, never a fixed offset |
| RE-5 | Costs mis-specified: two spreads per round trip, slippage double-counted, configured costs called "measured" | P822, P831, P832; M85 Phase 5 | one spread per round trip (`test_time_exit_and_costs…`); every cost labelled ASSUMED or MEASURED |
| RE-6 | Shared-price arithmetic mistaken for predictability | EDC-01 (68–77% of the IC) | features are ratios of *earlier* prices to D20; no feature shares a price with the outcome |
| RE-7 | Test arithmetically incapable of passing (p floor above the Bonferroni bar; power 0.155) | M105, P500, P600 | report MDE and forward-trades-needed for every candidate; analytic clustered p-values, not 100 rotations |
| RE-8 | Registration that cannot read its own out-of-sample cells (a monthly mechanism under a 100-cluster-per-split guard) | P904 H1 | before freezing, check that each gate is **satisfiable** at the mechanism's event frequency (to add: a satisfiability test per prereg) |
| RE-9 | Pipeline placebo "validates" null data 23% of the time | P834 | matched random-abstention null in S01; full-pipeline placebo planned for S02+ |
| RE-10 | Out-of-sample t > 2 that shrinks as the sample widens | P822–P834 | INCONCLUSIVE is not "promising"; forward confirmation required |
| RE-11 | Effects decay by era | P904 (close window gone by 2021) | report by year and by partition; the confirmation set is the most recent untouched data |
| RE-12 | Research memory lost with ephemeral scratchpads | M76–M82 scripts, P911 raw tapes, E-LSE raw data | code and frozen plans committed before the run; raw data recorded by sha256 manifest |
| RE-13 | Typing calendars from memory (FOMC) | P818 notes it is fallible | AREE does not test calendar events without a sourced list (FOMC deferred) |
| RE-14 | Conditional scan whose MDE is several times the base effect (31 cells, Holm, n ~ 4,300 for a ~0.03 R effect) | AREE S01 | preregistration must state the conditional MDE and compare it to the base effect (MP-5) |

## B. Experiment entries

### AREE-E001: S01 OPEN_DRIFT conditional pilot

**Run:** 2026-10-22. **Trial count:** 31 cells, plus candidates' check
tests.

1. **Predicted.** Written into `04` before the run. If any conditional
   structure exists, the most likely carriers are:
   - the volatility regime, because 2018 dominated P912;
   - gap alignment, a sibling-rule prior.

   Most cells were expected to be null. The prior expectation was that
   **no cell survives Holm at this power**.
2. **What happened.** 0/31 cells survive Holm (min raw p 0.017, Holm 0.51).
   - The design's MDE for a conditional difference was 0.14–0.20 R,
     4–6× the unconditional drift.
   - The unconditional gross drift reappears on ETFs (+0.046 R gross,
     t 2.31, in EXPLORE) but sits almost entirely in QQQ.
3. **Lesson (new, RE-14).** A wide single-feature scan with Holm over many
   cells is the wrong instrument for a small base effect. A conditional
   design should be sized so that its MDE is comparable to the effect it
   hopes to find:
   - few pre-specified monotone tests;
   - per-instrument where the mechanism predicts it.
4. Items 3–10 of the Phase 8 checklist are answered in `05` §4.

## C. Proposed methodology changes (awaiting owner approval)

| id | proposal | why | status |
|---|---|---|---|
| MP-1 | Make "gate satisfiability at event frequency" a required preregistration section | RE-8 cost Aurum its strongest calendar signal | PROPOSED |
| MP-2 | Keep one AREE-wide trial counter across all families, published with every result | P911 could only *disclose* earlier search, not absorb it | PROPOSED |
| MP-3 | Treat SPY/QQQ 2005–2007 as a **single-use pre-sample confirmation set**, unlockable once per family by the owner under ADR-0016 | It is the only historical period never read by the open-drift family. It is weaker than forward data for current tradability (era), but it is available now | PROPOSED: needs an owner decision |
| MP-4 | Replace S01 gate 5 (point-total comparison) with a clustered test of the total-R difference | the smoke test showed that a real planted effect can fail it by chance | PROPOSED, for S0x |
| MP-5 | A conditional preregistration must show its MDE per cell versus the base effect, and justify k | RE-14 | PROPOSED |
