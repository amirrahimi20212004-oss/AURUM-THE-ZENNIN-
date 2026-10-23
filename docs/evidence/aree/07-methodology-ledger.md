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
| RE-15 | **Power or intake adequacy that eases as assumed cost rises:** a higher execution cost makes an otherwise underpowered design look acceptable | **reported by PEI-Q1, 2026-10-22, in the P910-X research-intake power rule.** Not in any ref AREE can read; **unverified by AREE** | `power_audit.py` cost-monotonicity invariant, with two tests: `test_s01_adequacy_numbers_never_ease_as_cost_rises` and `test_power_audit_catches_a_cost_defined_target`. Design rule MP-6 |
| RE-16 | Reading a property of the **trade wrapper** (stop + R scaling) as a property of the **market**: S01's 'QQQ-only' drift. Measured directly, SPY drifts too | AREE S01 `05` §2, corrected in `08` §1.3 | Report the mechanism measurement (signed gross bp, no stop) next to every trade result; `design_study.py` |
| RE-17 | **Raw (unadjusted) prices in a calendar study around distribution dates.** P904 H1 used raw closes. TLT's ex-dates are the first session of each month (165/180), inside the month-to-date signal; SPY's quarterly ex-dates fall in quarter-end months' signals | P904 (found by AREE S02 provenance, `09` §5) | Total-return construction from the vendor dividend table; ex-date gap test proves the bars are raw (`s02_provenance.py`); `test_total_return_adds_distribution_on_ex_date_and_never_fills` |
| RE-18 | **A falsification battery that kills true effects.** Point-estimate sign rules (e.g. Spearman of 5 noisy quintile means) passed a true rho 0.15 mechanism only 33% of the time | AREE S02 draft, caught before freezing on synthetic data | Falsifiers fire only on significant contrary evidence (`s02_core.falsifier_verdicts`, T 2.45); battery false-kill measured by simulation before any freeze (MP-7) |
| RE-19 | A sound design for an out-of-scope trade (S02: multi-day ETF spread) | AREE S02, owner scope correction N-002 | Every preregistration states its target instrument, intraday entry and exit, and venue before any data work |
| RE-20 | **An inventory built from evidence documents alone missed an implementation.** AUR-S03 said Failed Breakout was "never implemented"; Milestone 6 had built and pipeline-run it (zero trades, regime gate) | AREE inventory, corrected 2026-10-23 | Inventory rows must also check `apps/core/src/aurum_core/strategies/` and the main README milestone log, not only `docs/evidence` |
| RE-21 | **A proxy carried exposure that an instrument-keyed record missed.** R02 (gold 2009-2015) was declared unread because no study read XAU/USD intraday before 2016, but P804/P810 traded ORB on **GLD** intraday 2008-2026 (4,490 trades, US hours) | AREE, found while building the ADR-0067 registry | Exposure is recorded per **equivalence class** (`partition_registry.json`); `guard2` resolves every alias to its class and fails closed on unknown symbols |
| RE-22 | **Design contamination by a seen neighbour.** S03's signal (SPY-TLT month-to-date) was chosen because P904 H1 looked promising on seen data (t 3.95; holdout read diagnostically). Disclosed in S03 section 0, but the implication was not stated | AREE S03 final audit | A design whose ingredients came from a seen result states in its claims: "consistent with a seen mechanism in neighbouring form", never "new" |
| RE-23 | **Partial verification broke a repo gate.** AREE tests across four commits failed the repo's strict mypy (107 errors) because only ruff, black and pytest were run, not `make check`'s typecheck | AREE, found 2026-10-23 | Run the repo's full check set (lint, typecheck, import contracts, tests) before every commit; fixed with annotations, no exemptions |
| RE-24 | **Spec and code disagree on an input.** DOC-24 section 3 names a 15m regime; the live coordinator classifies the regime from the event-timeframe (5m) vector | AREE C3 adapter | Follow the live code in research and raise the divergence for an owner ruling before approval (C3 Q1) |
| RE-25 | **A frequency rationale contradicted by measurement.** C3 was ranked partly for setup frequency; the canonical R-01 gate admits ~6.5% of 5m bars, giving ~38 eligible setups a year and an MDE of ~0.33 R against a 0.10 R target | AREE C3 signals-only audit | Count setups (signals only, no outcomes) and compute the MDE **before** ranking or freezing an event-driven rule |
| RE-26 | **A governance overlay silently changed the "canonical" rule.** The FX-fix mask forces every position flat daily at 10:30 ET (11:30 ET in DST-mismatch weeks), so the canonical variant is no longer purely canonical | AREE C3 | Any overlay that can close or block a position is reported as part of the variant's definition, with its binding frequency |
| RE-27 | **Withholding prices to enforce an exclusion fabricates inputs.** The draft G2 removed masked candles from every signal input, which creates false session highs and lows and artificial gaps | AREE C3 draft, replaced under owner G2 | Exclusions act on decisions (no signal formed across, no entry into, flat before the window), never on the price series |
| RE-28 | **Exit logic that only checks bars that exist.** The first C3 execution draft checked the mask and the 16:55 deadline only on existing bars, so a data gap could carry a position through either; its gap detector also ignored single missing bars | AREE C3, caught by writing gate-6 tests before any real-data use | Forced exits test the whole interval between consecutive bars (`mask_between`, `flat_deadline`); property tests on data with random gaps |
| RE-29 | **One vendor, two session conventions.** QQQ 1m carries extended-hours bars on 811 sessions; SPY has none | AREE S03 final audit | Never take "the first/last bar of the day"; index bars by exchange-local minute (S01 and S03 already do) |
| RE-30 | **More spec/code divergences in the canonical strategy.** DOC-24 I-02 (invalidate on regime change) is not implemented; DOC-24 section 3 and the strategy docstring still say the regime engine "always returns uncertain", which is stale | AREE C3 integrity gate | Before testing a canonical rule, diff its spec's rule table against the code, rule by rule, and list every gap in the preregistration |
| RE-31 | **A bar-level rate reported as the cause of rarity.** "R-01 rejects 93.5% of bars" hid that structure alone triggers on ~1.1% of bars; R-01 removes ~92% of the resulting setups | AREE C3 funnel | Report funnels at both bar level and setup level; use a counterfactual (gate forced open, code unchanged) to attribute rejections to gates that pre-empt others |
| RE-32 | **Unmeasured costs as large as the detectable effect.** C3 cost per trade ranges 0.03 R (base) to 0.22 R (stress) because stops are tight (~18 bp); the MDE is 0.23-0.33 R | AREE C3 information gate | Compute cost in R from planned geometry (signals only) before freezing; if the cost band is comparable to the MDE, a net claim needs measured costs first |
| RE-33 | **AREE's own exposure record was incomplete.** S02 provenance read GLD/TLT 1m RTH bars for June 2008, 2015 and 2022 (daily-open convention check); X10 listed daily data only. June 2015 lies inside the later R02 gold reserve period | AREE S03 run checks | Every script that reads data registers each instrument x resolution x period it touched, including data-property samples |
| RE-34 | **A verification step read data the guard refuses.** Checking the S03 v1.1 loader, AREE called the frozen S02 loader, which loaded cached GLD (and QQQ) daily into memory. Nothing computed; already SEEN (X03, X10) | AREE S03 blocker | Verification code reads only the series under test; route every read, including checks, through guard2 |
| RE-35 | **Declared but unimplemented rules.** DOC-24 ATT-01 (max attempts per level) and DUP-01 (one candidate per kind/level/direction): `FP-1214` is declared and never read; only the pipeline leg key substitutes | AREE DOC-24 reconciliation | A parameter that no code reads is a test failure: assert every declared rule parameter is consumed |
| RE-36 | **A candidate ranked without checking its nearest seen neighbour.** C4 (market intraday momentum) was ranked in the intraday top five, but P904 A1 already regressed the close window on the day's return and found it absent in ES/NQ, through its holdout | AREE allocation review | Before ranking a hypothesis, search the exposure ledger for tests of the same predictor-outcome pair in any neighbouring form |
| RE-37 | **A screen rule that let an assumed number decide.** The first feasibility screen called C5 economically unsuitable because its plausible effect sat below the *midpoint* of an *assumed* cost band | AREE feasibility screen, first application | With unmeasured costs only the cheapest plausible cost may condemn a candidate; otherwise the class is "requires cost measurements" (test-enforced) |
| RE-38 | **An interval published in a transformed coordinate.** S03's CI [-0.10, +0.39] was in reversal-magnitude units (-rho) beside a signed estimate of -0.143; the chat report then dropped the label | owner numerical audit (`26`) | Intervals are published in the estimate's signed coordinate; transformed bounds are labelled and given with their signed form |
| RE-39 | **Masked failing checks.** A commit's check chain piped lint and typecheck through `tail`, so their non-zero exits did not stop the commit | AREE, commit `ee6bf77`, fixed in `8c7cb1e` | Check chains run with `set -eo pipefail` (fail-fast) |
| RE-40 | **Independence nearly inferred from unopened files.** The first hypothesis screen declared FX 2009-2015 an unread period because no committed study opened it, although PEI-Q1's FX periods are unknown (X11) | AREE hypothesis screen, caught before reporting | Registry cell C12 (unknown exposure counts as SEEN; tightening). An unread route needs positive evidence of non-exposure, never absence of a record |
| RE-41 | **Power computed for the wrong test.** N1's screen used a one-sample test against zero (MDE 1.45 bp, forward 1.5 years, about 2 bits) while the scientific contrast is gotobi minus non-gotobi days; events were also undercounted (60 vs about 77 a year). Corrected: MDE 2.3 bp per partition, forward 2.4-38 years, 0.65-1.9 bits | AREE N1 design gate (`29`) | Declare `event_sd` as the SD of the actual contrast (σ·√(1 + n_g/n_c) for a two-group design); count events with the exact calendar; report ranges, not points. N2's figures need the same audit before use |
| RE-42 | **Point power figure with inconsistent inputs.** N1's "5.4 forward years" (`29`) used 73/188 gotobi/control days a year, while the calendar gives 76.75/184.25 (the screen used 77/184); no holidays were applied; z = 2.80 was used although the prereg declares one-sided alpha 0.05. Also `hypotheses_screen.py` cited the wrong document for the RE-41 correction | AREE research allocation gate (`32`) | Every power figure states its test convention, derives counts from the calendar code, and is reported as a range over declared factors (`power_design_audit.py`). Corrected: central 4.2 years, range 1.6-18.6 |
| RE-43 | **Power computed for a quantity that is not an estimand.** N2's MDE 0.54 bp and forward 2.0 years (`28`) were for the mean pre-auction drift, whose sign the hypothesis does not fix | AREE research allocation gate (`32` §5) | Before any power calculation, write the estimand with its pre-entry sign or conditioning variable; for N2 it is the post-auction reversal slope. Quantify mechanical biases (bid-ask bounce) against the MDE |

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

### AREE-E002: S03 v1.1 month-end last-hour pressure (one exploratory run)

**Run:** 2026-10-23, once, under owner Decision A. Pre-run state committed
at `ee06b7f` (amendment `21`); results at `40e37ba` (`22`).

1. **Design.** Frozen v1 (`14`) with the daily inputs reduced to SPY and
   TLT (v1.1). Power at the target ρ 0.15 was 0.27-0.34 and was disclosed
   in advance. The run was declared a large-effect screen.
2. **What happened.**
   - Claim A NOT SUPPORTED: ES ρ̂ −0.143, Holm p 0.249.
   - Large effect not excluded on ES (upper |ρ| 0.347). SPY, supporting
     only, excludes it (0.221).
   - Month-end specificity not supported: control-day slopes are as
     large.
   - No falsifier fired, but the estimate rests on episode months (F3).
   - ES gross +0.18 bp per event, below every cost scenario.
3. **Lessons.**
   - **A design with power about 0.3 produced the predicted
     indeterminate answer.** The feasibility screen (`24`) now blocks
     such designs before they are built.
   - **A guard condition caught an unused input that would otherwise
     have gone unexamined** (`19`).

## C. Proposed methodology changes (awaiting owner approval)

| id | proposal | why | status |
|---|---|---|---|
| MP-1 | Make "gate satisfiability at event frequency" a required preregistration section | RE-8 cost Aurum its strongest calendar signal | PROPOSED |
| MP-2 | Keep one AREE-wide trial counter across all families, published with every result | P911 could only *disclose* earlier search, not absorb it | PROPOSED |
| MP-3 | Treat SPY/QQQ 2005–2007 as a **single-use pre-sample confirmation set**, unlockable once per family by the owner under ADR-0016 | It is the only historical period never read by the open-drift family. It is weaker than forward data for current tradability (era), but it is available now | PROPOSED: needs an owner decision |
| MP-4 | Replace S01 gate 5 (point-total comparison) with a clustered test of the total-R difference | the smoke test showed that a real planted effect can fail it by chance | PROPOSED, for S0x |
| MP-5 | A conditional preregistration must show its MDE per cell versus the base effect, and justify k | RE-14 | PROPOSED |
| MP-7 | Every falsification battery is simulated before freezing. Report its false-kill rate under the target effect, and its false-attribution rate under the main alternative explanation | RE-18 | PROPOSED; applied in S02 |
| MP-6 | Every AREE preregistration states its power target in **gross or fixed-R terms, chosen before cost scenarios are set**. Its power section must be shown cost-monotone: a higher assumed cost may never lower the required sample, raise the reported power, or turn "unpowered" into "powered". This applies to AREE designs only. **It does not touch P910-X or any frozen rule** | RE-15 | PROPOSED; adopted provisionally for AREE's own unfrozen designs, pending owner approval |

## D. External methodology notices

### N-001: P910-X intake power rule (from PEI-Q1, 2026-10-22)

**Notice.** Higher execution costs can make an otherwise underpowered
design appear acceptable. PEI-Q1 owns the investigation.

**What AREE did:**
- Searched every ref of the repository (`main`, `eager-tesla`,
  `determined-volta`, this branch) for P910-X. It is **absent**.
- `eager:docs/evidence/p910/` (the cost audit and capital-acquisition
  gate) contains no power or intake rule.
- So the rule exists only in PEI-Q1's unpublished workspace. AREE did
  **not** look there, did not reproduce it, and did not modify any P910
  or P910-X code or frozen rule.

**AREE's guess at the mechanism.** Unverified and not PEI-Q1's
statement: the power target is defined *through* cost. One example is
"powered to detect the break-even effect". Raising the cost then raises
the target, so a fixed sample looks adequate. This is recorded only so
the guard has something concrete to test against
(`test_power_audit_catches_a_cost_defined_target`).

**Audit of completed AREE work** (`power_audit_s01.json`, from the
committed S01 ledger):
- **No violation.** As cost goes gross → optimistic → base →
  conservative:
  - the net effect falls monotonically;
  - the years needed to confirm it rise (EXPLORE 10.5 → 12.6 → 29.7 →
    398; CHECK 18.9 → 29.0 → 140 → unattainable);
  - the MDE is cost-invariant (0.0500 → 0.0501 R).
- S01's gates were fixed-α Holm on base-cost differences, with power
  *reported*, never gated. The fixed minimum is +0.02 R, independent of
  cost.
- **The S01 conclusion stands unchanged.**

**Audit of inherited evidence AREE relies on** (read-only):

| evidence | how adequacy was set | exposed to RE-15? |
|---|---|---|
| P911 MDE table, status rule | MDE against a fixed +0.02 R | no |
| P912 forward power table | dates needed for a given **net** effect | no: higher cost → smaller net → more dates |
| P912 cost decision rule | cost compared with break-even; not a power rule | no, but see the review flag on Q1 |
| P907 ranking (P(reaches +0.02 R net)) | judgement-based prioritisation, not a power gate | not a power rule |
| Inventory statuses | none was assigned through P910-X (no committed trace) | **unknown** if P910-X screened intake upstream. Re-check when PEI-Q1 reports |

**Planned designs flagged for review** (none is frozen yet; mirrored in
`06` and `02`):

| design | flag | required before freezing |
|---|---|---|
| Q2 S01-A1 (QQQ, 3 monotone tests) | REVIEW | MDE versus the gross base effect (MP-5, MP-6) |
| Q3 MONTH_END_REBAL | **REVIEW: highest exposure** | P904's "+63 bp vs 0.8 bp cost" is an economic margin, not power. The power section must be computed at the event level (~12/yr) on the **gross** effect, before cost scenarios are written. Low frequency makes it the design most likely to look adequate only through a cost-shaped target |
| Q4 morning continuation | REVIEW | MP-6 power section |
| Q5 gap fade on ETFs | REVIEW | MP-6 power section |
| Q6 P-1 intraday momentum | **REVIEW** | power against the **post-publication** effect, not the paper's in-sample effect, and not against a cost-defined target |
| Q7 P-3 periodicity transfer | REVIEW | MP-6 power section |
| Paper pipeline TRIAGE stage (`03`) | REVIEW | add "power target fixed before costs" to the triage gate (MP-6) |
| Q1 FTMO cost measurement (P912 §C) | **no AREE change** | It is frozen and not AREE's. Its INSUFFICIENT DATA rule is count-based. Noted for PEI-Q1 and the owner only: the measured cost feeds no power calculation in AREE |

### N-002: permanent intraday scope correction (owner, 2026-10-23)

**Directive.** Aurum researches intraday strategies in:
- XAUUSD;
- US100 and US500;
- major FX;
- liquid futures and indices.

Stocks and ETFs are supporting evidence only. There is no overnight or
multi-day optimisation, and an ETF result is not an Aurum success unless
its mechanism validates intraday in a target market.

**What AREE did:**
- Re-scored every queued candidate on the owner's eight criteria
  (`11` §3).
- Withdrew the S02 five-session approval request. S02 is preserved, not
  run.
- Identified two intraday expressions of the rebalancing mechanism (C1 FX
  fix, C2 last hour).
- Probed target-market 1m coverage instead of assuming it.

**Lesson (RE-19): research scope must be checked against the owner's
objective before a design is frozen, not after.** S02 was a sound design
for an out-of-scope trade. That cost one preregistration cycle.
- **Guard:** every new preregistration states its target instrument, its
  intraday entry and exit times, and its venue before any data work.
- If the instrument is not a target market, the preregistration must say
  which target-market test it supports.

**New constraint recorded:** C1 and C3 depend on PEI-Q1's boundary
("London fix": LBMA gold/silver, and possibly the WM/R FX 4pm fix). AREE
will not infer that boundary by reading PEI-Q1. It is an owner question.

### N-003: owner allocation decision (2026-10-23)

1. **PEI-Q1 owns the 4pm London FX fix, including EURUSD reversal
   behaviour.** C1 is coordination-blocked. Historical FX-fix data are
   NOT claimed untouched.
2. **C3 (gold failed breakout) is unblocked.** Its signals and trades must
   exclude the protected FX-fix window. The exclusion is **not** treated
   as proof of independence.
3. **S03 drafting is approved**; it must not run before review.
4. **The family-specific holdout design is approved as a proposal only.**
   No protection is modified.
5. **Trade frequency is a factor, never the ranking criterion.**

**AREE actions:**
- S03 frozen for review (`14`), with causality audit 0/3,577.
- C3 draft (`15`): canonical spec recovered, three gaps put to the owner,
  mask and partitions implemented and tested.
- Exposure ledger (`12`, 15 rows, evidence-verified).
- Holdout architecture proposal (`13`).
- Requirements and next steps (`16`).

