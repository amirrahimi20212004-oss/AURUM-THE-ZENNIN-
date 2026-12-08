# Phase 7: Cross-Architecture Contradiction Resolution (K-1 … K-12)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Base | `462d2e4` (Phase 6 user decision package) |
| Branch | `claude/wonderful-gauss-o1nb5r` |
| Type | **Review and proposal only.** Documentation; one new file (this report) |
| Not done | No code change. No governance ratification. No specification frozen or edited. No synthetic re-run. No market data. No external network. No purchase. No GMI-3, forecasting or trading. **A recommendation here is not an authorisation** |
| Existing wording | **Nothing is replaced.** Every earlier version stays in place at its commit. The canonical wordings below are *proposals* that take effect only if the owner approves them |

Calculations were made in a scratch interpreter from the documented assumptions only (§K-9). No data were read.

---

## 0. Summary

| # | Finding (short) | Proposed resolution | Needs |
|---|---|---|---|
| K-1 | Six GR-36 texts | Canonical = Phase 4 §B.1 text (`1d89bff`). It is the only text matching the code (`688933a`). The addendum text (`619f951`) back-dates, against ratified GR-04 | Owner choice |
| K-2 | Six GR-33 texts; scope and error metric differ | Canonical = Option T text, with an explicit programme-wide scope sentence | Owner choice of option and scope |
| K-3 | Three S-2 item-8 texts | Canonical = item 8 that names the GR-36 suites by reference | Owner choice |
| K-4 | Four C-1 … C-6 wordings | Canonical = addendum §4 (`619f951`), with C-2 reworded to the GR-33 option chosen | Owner choice |
| K-5 | GR-35 values mix five kinds of state | A layered taxonomy (§K-5). The Phase 6 "one-line alignment" is **not** recommended | Owner choice; no implementation |
| K-6 | B4-c needs per-replicate null rates that were never stored | A synthetic-only re-run request (§K-6.4). The re-run must replay the whole derivation RNG stream | Separate authorisation |
| K-7 | The SUI-1 G-6 freeze rule is not SUI-2 law | Four options compared. Recommendation: freeze at first real-data load, with versioned successors under new IDs | Owner choice |
| K-8 | Exploratory specs use significance language | A six-term vocabulary and replacement wording for E1 §5 / §7 / §9 and EID6 §4.5. Also a new finding, K-8b: "NEGATIVE" in EID6 conflicts with E1 | Owner choice; edits later |
| K-9 | E1 forward confirmation is infeasible as specified | Every figure was verified (one correction: the year counts depend on sessions per year). Options A–E are tabled. Recommendation: E, with A-type alpha and an optional preregistered paired estimator | Owner choice |
| K-10 | EID6 date range is too short for M_d | Coverage rules by security class. Four observation classes: complete, partial, proxy, unusable | Owner choice; no access |
| K-11 | "Third-party-timestamped location" is undefined | An evidence table. Now: self-attested time, labelled as such. Later: an RFC 3161 TSA plus one second mechanism, only under GR-32 authorisation | Owner choice |
| K-12 | Phase 4 B3 has no dependencies line | Errata record E4-1, plus E4-2 for the B4-c claim. The Phase 4 text is kept | Owner choice |

---

## K-1. GR-36: incremental–full equivalence (six versions)

### K-1.1 Versions

| V | Commit · file | Exact operative text (abridged only where marked …) | Behaviour it specifies |
|---|---|---|---|
| V1 | `f89d8dd` · `research/mission/ACI_ARCHITECTURAL_INTEGRATION_PROPOSAL.md` §11.2 l.526 | "**Batch equivalence** (LK-4) is part of the GMIS acceptance checklist" | None. A placement statement that would edit the ratified checklist |
| V2 | `9afa7de` · `research/gmi_review/GMI_CONSOLIDATED_REVIEW_2026-11.md` §8.1 | "…byte-identically…, where I(T) uses receipt-based availability in live mode. Test families INV-1 … INV-9 (WS-A §5.2) SHALL pass in CI…" | Receipt-based availability **in live mode only**. Frontier undefined |
| V3 | `619f951` · `research/mission/GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md` §1 | "…I(T) is every fact with available_time ≤ T as recorded in the store… In live operation, a fact keeps its source-defined availability only if it is received before the processed frontier (now − allowed lateness). Otherwise its availability is set to the frontier plus one tick and marked RESTAMPED_LATE. A fact is never back-dated. The test families INV-1 … INV-9 SHALL pass in CI…" | **v1.0 behaviour.** An on-time fact keeps its source time even if it was received later. Label RESTAMPED_LATE |
| V4 | `fbd2953` · `research/aci/TIMESTAMP_SPEC.md` v1.1 §4 (proposed sentence) | "effective_available_at = max(source availability, receipt time). If that value is at or behind the processed frontier, it is set to the frontier plus one tick and marked LATE_AFTER_FRONTIER…" | Receipt-based **always**. The frontier is supplied by the caller |
| V5 | `721e96f` · `research/gmi_review/OUTSTANDING_DECISIONS_2026-11-20.md` §B | V4 rule, plus "The test families INV-1 … INV-9 and the timestamp-integrity tests SHALL pass in CI…" | As V4 |
| V6 | `1d89bff` · `research/gmi_review/PHASE4_GOVERNANCE_DECISION_PACKAGE.md` §B.1 | V4 rule with a "**store-owned** processing frontier"; "Consumers SHALL commit the frontier before processing… durable hash-chained log… Corrections SHALL cite an admitted vintage v − 1… Conflicting deliveries… withdrawn (CONFLICTED)… never resolved by arrival order. The INV-1 … INV-9, timestamp-integrity and Phase-1 test suites SHALL pass…" | **v1.2.** Store-owned frontier, durable log, lineage, conflicts |

### K-1.2 Differences and the code

| Question | V3 (addendum) | V4 / V5 | V6 (Phase 4) |
|---|---|---|---|
| Effective time of an on-time fact received after its source time | Source time (**back-dated to before receipt**) | max(source, receipt) | max(source, receipt) |
| Who owns the frontier | "now − allowed lateness" (undefined owner) | Caller argument | Store-owned, committed before processing, logged |
| Late label | RESTAMPED_LATE (not in code) | LATE_AFTER_FRONTIER | LATE_AFTER_FRONTIER |
| Durability, lineage, conflicts | Silent | Silent | Specified |
| Code that implements it | None. The v1.0 code; its behaviour is the "receipt ignored" mutant, detected by `test_mutant_receipt_ignored_is_detected` | `fbd2953`. Superseded; the `TIMESTAMP_AUDIT.md` (`e76fe3d`) defects D-1 … D-4 | **`688933a` (current; 57 tests pass)** |

### K-1.3 Conflict with ratified governance

* **V3 conflicts with ratified GR-04** ("Historical replay must not expose future information").
  * Suppose a fact has source time s, is received at r > s, and r is before the frontier. V3 records it as available at s.
  * A replay at any T in [s, r) then sees a fact that the live system did not have at T.
  * That is look-ahead within replay.
* **V1 conflicts with GR-28.** It would edit the ratified checklist. C-4 already resolves this by S-2.
* **V2, V4, V5 and V6** do not conflict with ratified text. **V6 extends GR-04 and GR-29 and does not replace them.**

### K-1.4 Recommendation

* **Canonical text: V6, verbatim** (`1d89bff` §B.1, lines 150–165).
* Three **optional** precision amendments, each a separate choice. They are not part of the recommendation unless selected:

| ID | Proposed added text | Why |
|---|---|---|
| R36-a | "One tick is the store's time resolution (1 ns)." | "Tick" is undefined in every version. The code uses 1 ns |
| R36-b | "Arrival-order independence is required within a batch between two frontier commits. Across commits, results depend on the delivery timing recorded in the log." | States the proven scope (`TIMESTAMP_SPEC_v1_2.md` §6; Phase 1 report §4 item 5). It prevents an over-claim |
| R36-c | "The suites are those listed in the GR-36 test register (K-3)." | Ties GR-36 and S-2 to one list |

---

## K-2. GR-33: multiplicity (six versions)

### K-2.1 Versions

| V | Commit · file | Operative text | Scope | Error metric | Rate-limit unit |
|---|---|---|---|---|---|
| V1 | `f89d8dd` · ACI proposal §11.2 l.523 | "Primaries from the continuous loop use a predeclared online error-control procedure (for example alpha-investing or LORD), recorded in the ledger, within the existing rate limit (≤ k primaries per quarter…)" | Loop only | Examples control mFDR / FDR | **Primaries** |
| V2 | `9afa7de` · consolidated review §8.1 | "online error-control procedure (alpha-investing or LORD-type), whose type and target level are fixed at ratification… Holm…; rate limit k studies per quarter" | Loop | Open | Studies |
| V3 | `619f951` · addendum draft §1 | "Every primary hypothesis registered from the continuous loop SHALL be entered… an alpha allocation under one online error-control procedure, whose type (alpha-investing or LORD-type) and target level the owner fixes at ratification… (Holm within the family; Bonferroni-K where already used, GR-19)… at most k new primary studies per quarter… k fixed at ratification" | Loop (HDE drafts from ACI monitoring, investigations, OIMSI, EID-01) | Open | Studies |
| V4 | `721e96f` · Outstanding §B | Identical to V3 | As V3 | As V3 | Studies |
| V5 | `e76fe3d` · `DECISION_INDEX_2026-11-20.md` | Recommendation: "online alpha-spending at total α = 0.05 per year; k = 3" | Loop (implied) | FWER (alpha-spending) | Studies |
| V6 | `1d89bff` · Phase 4 §B.3 | Option T: "Confirmatory studies draw from an annual family-wise budget of 0.05, allocated quarterly (0.0125 per quarter…)… at most three confirmatory studies per quarter… one third of the quarter's pool, fixed at registration. Holm applies within a study. Alpha is spent once outcome data are accessed. Exploratory studies… report unadjusted results without significance claims." Alternatives: S (strict) and F (LORD++ at 0.10) | **All confirmatory studies** (tiers defined in the §B.3 table) | FWER per calendar year (union bound) | Confirmatory studies |

### K-2.2 Differences

1. **Scope.**
   * V1–V5 govern studies *originating in the continuous loop*.
   * V6 governs every *confirmatory* study, whatever its origin.
   * Under V3, a confirmatory study registered outside the loop (for example a hand-designed EID study) would fall under no online procedure. That is a gap.
2. **Error metric.**
   * The named examples do not control family-wise error. Alpha-investing controls the marginal FDR, and LORD controls FDR or mFDR.
   * V5 and V6 (alpha-spending with a union bound) control FWER.
   * Existing programme practice (Holm, Bonferroni-K) is family-wise.
3. **Exploratory treatment.**
   * V3 allocates alpha to *every* loop primary.
   * V6 allocates none to exploratory work and forbids significance claims there (K-8).
4. **Rate-limit unit.** V1 counts primaries, which blocks multi-primary studies (the original C-2). V2 onward count studies.
5. **The code** implements none of these. GR-33 is a governance rule only.

### K-2.3 Conflict with ratified governance

* **GR-19** ("Separate familywise corrections are never presented as programme-level control"):
  * V6 is consistent. Families own no alpha, and the budget is programme-level.
  * V1–V4 with an FDR-type procedure would not conflict with GR-19's text. But it would be a *weaker* guarantee than the family-wise practice now in use, and it must not be described as programme-level FWER.
* **GR-12** (chronology) and **GR-14** (independent-data budget): V6's tier definition relies on them, so it is consistent.
* **GR-21** (no re-test without fresh data): consistent in V6 (the "Amendments and repeats" row).
* **R5** ("Not authorised: … additional research experiments"): ratifying any version authorises no study (P-1).

### K-2.4 Recommendation

**Canonical text: V6 (Option T), plus one scope sentence and one reference sentence.** Proposed wording:

> **GR-33 Multiplicity.** This clause applies programme-wide to every study registered after ratification, whatever
> its origin (continuous loop, investigation, OIMSI, EID or other).
>
> Confirmatory studies draw from an annual family-wise budget of 0.05, allocated quarterly (0.0125 per quarter, with
> unused alpha rolling forward within the year only). Each of at most three confirmatory studies per quarter receives
> one third of the quarter's pool, fixed at registration. Holm applies within a study. Alpha is spent once outcome
> data are accessed. Exploratory studies are registered with family and K count, and report unadjusted results
> without significance claims.
>
> Tiers, cancellation, amendment and legacy rules are as defined in the GR-33 definition table (Phase 4 §B.3,
> `1d89bff`), which forms part of this clause.

**Unresolved questions:**
* The annual budget bounds the error per calendar year, not over the programme's lifetime. Expected false confirmatory claims grow by at most 0.05 per year.
* A designated single-study allocation (Phase 6 recommendation (ii)) would be an additional clause (K-9). It is not in this wording.

---

## K-3. S-2 checklist item 8 (three versions)

| V | Commit · file | Item 8 text |
|---|---|---|
| — | `f89d8dd` (origin) | "Batch equivalence (LK-4) is part of the GMIS acceptance checklist" (an edit-in-place proposal; superseded by C-4) |
| V1 | `619f951` · addendum §3 | "'GR-36 test families INV-1 … INV-9 pass for every new or changed derived stream.'" |
| V2 | `721e96f` · Outstanding §D | "'GR-36 test families INV-1 … INV-9 and the timestamp-integrity tests pass for every new or changed derived stream.'" |
| V3 | `1d89bff` · Phase 4 §C | "'GR-36 test suites pass for every new or changed derived stream.'" |

**Differences.**
* V1 omits the timestamp and Phase 1 suites. These are the suites that detect defects D-1 … D-4: the 5 mutation tests live in `test_phase1_corrections.py`.
* V2 omits the Phase 1 suite.
* V3 names no suite, so its content depends on whatever GR-36 says.

**Current code:** all three suite groups exist and pass (57 tests).

**Conflict with ratified governance:** none. S-2 extends §5 without editing it (GR-28; C-4).

**Recommendation:** use one list, held in one place and referenced from both GR-36 and S-2:

> **S-2.** "The GMIS acceptance checklist (`AURUM_GOVERNANCE_REQUIREMENTS.md` §5) is extended, by this addendum and
> without editing that document, with item 8: 'The GR-36 test suites (INV-1 … INV-9, timestamp-integrity and Phase-1
> ingestion-integrity suites, as listed in the GR-36 test register) pass for every new or changed derived stream.'"

**Proposed GR-36 test register.** The register lists files as they exist at `688933a`. A later change to the register is a governed change.

| Suite | Files |
|---|---|
| INV-1 … INV-9 | `research/aci/tests/test_inv1_determinism.py` … `test_inv9_causal_ordering.py` (9 files) |
| Timestamp integrity | `research/aci/tests/test_timestamps.py` |
| Phase-1 ingestion integrity (including the 5 mutation tests) | `research/aci/tests/test_phase1_corrections.py` |

---

## K-4. C-1 … C-6 (four wordings)

| Source | Form |
|---|---|
| `9afa7de` consolidated review §8.3 | Problem statements with recommendations. For example, C-4: "Ratify GR-31 … 37 in a **new versioned governance record**…"; C-6: "Harmless. Ratifying them now prevents retrofitting later" |
| `619f951` addendum §4 | The formal "Resolution in this draft" column and "Owner choice still needed" |
| `721e96f` Outstanding §C | Short paraphrases of the addendum |
| `1d89bff` Phase 4 §D | Quoted one-line paraphrases (for example, C-6: "Ratification authorises no implementation and does not lift GMI-3 (P-1)") |

**Substantive differences.** The wordings agree on substance, with two exceptions:
* **C-2:** every text speaks of "the online procedure across studies". Under Option T, the cross-study mechanism is a fixed alpha-spending budget, not an online FDR-type procedure. C-2 must follow the GR-33 choice.
* **C-1:** the Phase 4 paraphrase drops "live records are LIVE_OBSERVATION".

**Conflict with ratified governance:** none. Each resolution avoids editing ratified text (P-0, S-1, S-2).

**Recommendation: canonical = addendum §4 (`619f951`), with C-2 conditional on the GR-33 decision.**

| # | Canonical resolution (proposed) |
|---|---|
| C-1 | Addendum §4 verbatim: "GR-32 requires a separate authorisation. Until then no record is FORWARD_INDEPENDENT; live records are LIVE_OBSERVATION" |
| C-2 | If Option T: "Within-study family-wise control (Holm at the study's α_s) unchanged. Across studies, the GR-33 confirmatory budget. The rate limit counts confirmatory studies." If S or F: the addendum §4 text, naming the chosen procedure |
| C-3 | Addendum §4 verbatim |
| C-4 | Addendum §4 verbatim |
| C-5 | Addendum §4 verbatim |
| C-6 | Addendum §4 verbatim. Optionally append the Phase 4 sentence "Ratification authorises no implementation and does not lift GMI-3 (P-1)" |

---

## K-5. GR-35 vocabulary and the ACI implementation

### K-5.1 Sources

| Version | Values |
|---|---|
| `f89d8dd` §11.2 l.525 | UNAVAILABLE, UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE, INSUFFICIENT_EVIDENCE |
| `9afa7de` §8.1; `619f951` | As above, plus insufficient_data (without CONFLICTED) |
| `1d89bff` §B.1 l.137 | UNAVAILABLE, UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE, INSUFFICIENT_EVIDENCE, **CENSORED_\***, **CONFLICTED**, insufficient_data |
| Code `research/aci/schemas.py` | `IGNORANCE` = the `9afa7de` set; `QUALITY` = OK, DEGRADED, **UNAVAILABLE**, DELAYED_RECEIPT, LATE_AFTER_FRONTIER; store constants ADMITTED / CONFLICTED; statuses PENDING_CORRECTION, REJECTED_INVALID_CORRECTION; `LABELS` = OBSERVED, PROXY, INFERRED, INTERPRETED, RETROSPECTIVE, METADATA |
| SUI-2 (frozen) | CENSORED_SESSION_END ("Session ended before t₁ + C. Structural"); CENSORED_DATA ("Window contains invalid bars that make the decision value insufficient_data") (`SUI2_ARCHITECTURE.md` l.138–139) |

### K-5.2 Classification

| Value | Evidence | Data quality | Knowledge limitation | Processing | Decision eligibility | Primary class |
|---|---|---|---|---|---|---|
| CONFLICTED | The *disagreement* is an observed fact (two admitted deliveries differ) | — | The true value is unknown | **Yes:** the store withdraws the datum until a correction resolves it | Ineligible (consequence) | **Processing / provenance state of a datum** |
| CENSORED_SESSION_END | The partial path is observed | — | **Yes:** the outcome is unobserved for structural reasons | — | Counted as censored (GR-35) | **Outcome censoring** (structural) |
| CENSORED_DATA | The partial path is observed | **Caused by** invalid bars upstream | **Yes:** the outcome is unobserved | — | Counted as censored | **Outcome censoring**, with a data-quality cause |
| UNAVAILABLE | — | Used in `QUALITY` | Used in `IGNORANCE` | — | Ineligible | **Ambiguous.** One name for two meanings: "not delivered" and "delivered but unusable" |
| insufficient_data | — | Caused by invalid inputs | The computation has no valid input | — | Ineligible | **Missing information** (computed) |
| INSUFFICIENT_EVIDENCE | — | — | **Yes:** a study-level verdict (D2) | — | — | **Knowledge limitation** (inference) |
| UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE | — | — | **Yes** | — | Ineligible for confidence claims | **Knowledge limitation** |

**Conclusion.**
* GR-35 lists values from at least four different axes as one flat set.
* Adding CONFLICTED and CENSORED_\* to `IGNORANCE` (the Phase 6 "one-line alignment", register item GOV-GR35-K5) would make the code conflate them too.
* **Phase 7 therefore recommends against the one-line alignment.**

### K-5.3 Proposed layered taxonomy (no implementation)

Each record carries **one value per axis**. A value on one axis never replaces a value on another.

| Axis | What it answers | Values (existing names kept) |
|---|---|---|
| A. Evidence type | What kind of claim is this value? | OBSERVED, PROXY, INFERRED, INTERPRETED, RETROSPECTIVE, METADATA |
| B. Delivery quality | How good is a value that *was* delivered? | OK, DEGRADED, DELAYED_RECEIPT, LATE_AFTER_FRONTIER |
| C. Processing state | Where is the datum in ingestion? | ADMITTED, PENDING_CORRECTION, REJECTED_INVALID_CORRECTION, CONFLICTED (an identical duplicate is a no-op, not a state) |
| D. Missing information | Is there a value at all, and why not? | PRESENT; NOT_DELIVERED (today's UNAVAILABLE); WITHDRAWN (cause recorded from axis C); insufficient_data (cause: invalid inputs) |
| E. Outcome censoring | Was the outcome's follow-up complete? | UNCENSORED; CENSORED_SESSION_END; CENSORED_DATA (cause recorded from D) |
| F. Knowledge limitation | Can the system make the assessment even with data? | UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE, INSUFFICIENT_EVIDENCE |
| G. Decision eligibility | May this record enter a given decision? | ELIGIBLE or INELIGIBLE(reason). **Derived** from A–F by a stated rule, never stored as a substitute for them |

**Distinctions this preserves:**
* observed facts (A = OBSERVED);
* missing information (D);
* conflicts (C, with D = WITHDRAWN);
* censoring (E);
* inference (A = INFERRED; F = INSUFFICIENT_EVIDENCE).

**Proposed GR-35 wording.** It changes no value names, only their organisation:

> **GR-35 Ignorance outputs.** The values of the missing-information, outcome-censoring and knowledge-limitation axes,
> and the processing state CONFLICTED, as defined in the GR-35 taxonomy register, are valid results. They SHALL be
> recorded on their own axis, counted in every denominator to which they belong, and reported. No component SHALL
> replace them with a default, an imputed value or a silent omission, or record one axis's value in place of another.
> A confidence value SHALL be emitted only from a calibration record; otherwise the field is UNCALIBRATED.

**Implementation consequence (not authorised):**
* A later alignment would split `UNAVAILABLE` out of `QUALITY` into axis D and add axis fields.
* It would not extend the `IGNORANCE` tuple.
* That is a schema change needing its own authorisation, tests, and a check that the memory-seed hash is unaffected.

---

## K-6. SUI-2 B4-c: why the pooled null rates are insufficient

### K-6.1 What is stored and what B4-c needs

| Item | Fact |
|---|---|
| Gate rule (SS §1, l.16–23) | Pass iff observed ≤ p + 3·√(p̃(1 − p̃)·(1/n_gate + 1/n_deriv)); p̃ = min(max(p, 0.005), 0.995) |
| Derivation | `null_w4 = scen_null(rng, 1000, 40)`: 1,000 replicates × 40 sessions = 40,000 sessions (`derive_sui2.py` l.440) |
| Stored | `null_w4.sessions = 40000` and `confirmed_per_session` per transition: C→E 0.00030, N→E 0.02503, E→N 0.02688, B→D 0.00985, D→B 0.00895 |
| Not stored | Per-replicate counts, per-session counts, any variance |
| B4-c | SE = SD of per-replicate rates ÷ √(number of replicates), with the 3-SE rule kept |

**Why the pooled rate cannot give the SE.**
* A pooled rate is a mean. The between-replicate variance cannot be recovered from a mean except by *assuming* binomial independence across sessions.
* That assumption is exactly what B4 questions. Sessions in a replicate share rolling baselines (`make(..., nbase=20)`), so they are dependent.
* B4-c therefore needs new output from a simulation, not a re-summary.

### K-6.2 The re-run must replay the whole RNG stream

* `main()` draws every scenario from one generator: `rng = np.random.default_rng(np.random.SeedSequence(20261121))`.
* `null_w4` is drawn **after** seven scenarios of 4,000 replicates each (CE_onset_w4, NE_onset, CE_spike_normalisation, EN, DB_balance, DB_reversal, BD_onset).
* Reproducing the same null sessions therefore means replaying those seven scenarios first, in the same order.
* The window variants (w = 3, 5) and later scenarios come after `null_w4` and are not needed.

**Constraints.**
* `derive_sui2.py` is frozen (`FREEZE_RECORD_SUI2_SPEC.json`, sha256 `189f9310…`). It refuses to run if its output directory exists ("write-once").
* So the frozen file cannot be re-run in place. It must not be edited either.

### K-6.3 Assumptions tested, and what could change

| Assumption | How the re-run tests it | Possible consequence |
|---|---|---|
| Sessions within a replicate are independent | Compare SD of per-replicate rates with the binomial SD √(p(1−p)/40) | Overdispersion makes the B4-c thresholds **looser** than B4-a; underdispersion makes them **tighter** |
| Replicates are homogeneous | Distribution of per-replicate counts | Heavy tails would make a 3-SE normal rule inappropriate |
| The normal approximation holds at gate size | Expected gate counts at 8,000 sessions: C→E ≈ 2.4; the others ≈ 72–215 | **C→E is too rare for an SE rule.** Most replicates will have zero events, so the SD estimate is unstable. C→E may need its own rule (keep the p̃ clamp, or an exact Poisson bound). That would be a further v1.1 decision |
| NumPy reproduces the stream | The acceptance check below | If it does not reproduce, stop and report (defect protocol) |

**What could change:**
* the five null-gate thresholds, in either direction;
* possibly the C→E rule.

**What cannot change:**
* every derived expectation other than the null SEs;
* the frozen v1.0 files.

**Hence B4-c should be decided after the re-run, or decided as "B4-c, subject to the re-run outcome".**

### K-6.4 Synthetic-only re-run authorisation request (prepared; **not executed**)

| Field | Proposed content |
|---|---|
| ID | SUI2-NULL-REPLICATE-RERUN-1 |
| Purpose | Produce per-replicate null rates for the B4-c decision |
| Data | **Synthetic only.** Frozen generator (`sui1/synth.py`). GMI-1 isolation hook active. No file under `/home/user/aurum_data` |
| Code | A **new** wrapper script, reviewed and committed **before** the run. It imports the frozen `derive_sui2.py` functions unchanged. It calls the seven preceding scenarios and then `scen_null(1000, 40)` in the original order, on `SeedSequence(20261121)`. It records per-replicate (and per-session) confirmed counts by transition. No frozen file is edited |
| Seed | 20261121 (the derivation seed). **Not** the gate seed 20261122: the gate run is a separate execution and stays unrun |
| Output | A new write-once directory (proposed `research/mbil/sui2/out_null_replicates_v1/`) with its own hash record |
| Acceptance check (before any use) | The re-computed outputs of all seven preceding scenarios and the pooled `null_w4` rates equal the stored `out_derivations_v2` values **exactly**. On any mismatch: stop, report, ask |
| Single execution | One run. No parameter change. No re-run on failure without a new authorisation |
| Cost | £0. CPU only, of the same order as the original derivation (runtime not measured here) |
| Informs | B4 (a / b / c) and a possible separate C→E rule |
| Does **not** authorise | The SUI-2 gate run; SUI-2 v1.1 freeze; any real data; any change to SYN2 expectations other than the null SEs |
| Optional extension (separate request) | A power check that B4-c still detects a wrong engine (mutant-engine simulation) |

---

## K-7. Importing SUI-1 G-6 irreversibility into SUI-2

### K-7.1 Sources

* **SUI-1 G-6** (`research/mbil/SUI1_SYNTHETIC_REVISION_GOVERNANCE.md` l.25): "No real data has been loaded in any SUI-1 run. After the first D2 load, every definition is frozen permanently. A later change is a new study with a new ID".
* **Phase 4** l.16: "Under the A3 governance precedent, definitions become **permanently frozen at the first real-data load**". This is applied to SUI-2.
* **The SUI-2 v1.0 prereg contains no such clause.** The Phase 4 statement is therefore a proposed extension, not existing law.
* **Ratified GR-28:** "Frozen artefacts are never edited. Revisions are new versioned files with their own freeze records".

### K-7.2 Options

| Option | Rule | Reproducibility | Future learning | Correcting defects | Fit with existing law |
|---|---|---|---|---|---|
| 1. Permanent freeze now | SUI-2 v1.0 is final | Maximal | None within SUI-2 | **Blocks B1–B4.** v1.0 has known defects, so every fix becomes a new study (SUI-3) before any data. Cosmetic renumbering for no protection gain | Stricter than G-6 |
| 2. Freeze after preregistration (status quo under GR-28) | Each version frozen; revisions are new versions with freeze records, before *or after* data | High (every version hashed) | Unlimited | Easy | GR-28 only. **No protection against post-data revision under the same study ID** |
| 3. Freeze at first real-data load (G-6 analogue) | Versions v1.x revisable synthetically (G-1 … G-5) until the first real-data load; then permanent. A later change is a new study ID | High | Allowed before data. After data, only via a new study, which by GR-12 / GR-14 needs fresh data | Before data: by v1.x. After data: new study; the original verdict is kept and annotated (GR-28 decision-record precedent) | Matches SUI-1 G-6 and the Option T rule "amended after data access = new study" |
| 4. Versioned amendment with provenance (no permanent freeze) | Amendments at any time, each versioned, with provenance and justification; all results kept | High for records | Highest | Easiest | Needs extra rules to stop outcome-driven revision. With GR-12, GR-37 and Option T those rules force fresh data after any post-data amendment, so it **converges on option 3 in substance**, differing mainly in naming (same ID vs new ID) |

### K-7.3 Recommendation (not a selection)

**Option 3, with an explicit defect clause.** Proposed SUI-2 governance text, to sit in a new SUI-2 governance record and not in the frozen prereg:

> "SUI-2 definitions may be revised only as new frozen versions under the G-1 … G-5 procedure until the first load
> of real data by any SUI-2 version. After that load every definition of the loaded version is frozen permanently. A
> later change, including the correction of a defect found after the load, is a new study with a new ID; the original
> results and verdicts are preserved and annotated with the defect in a decision record."

**Main trade-off:**
* Options 3 and 4 give the same integrity if GR-12, GR-14 and GR-37 are enforced.
* Option 3 makes the separation visible in the study ID, and it matches the SUI-1 precedent.
* Option 4 keeps continuity of naming but relies on every reader checking the version history.

---

## K-8. Exploratory significance language

### K-8.1 Exact texts at issue

| Spec | Location | Text |
|---|---|---|
| OIMSI-E1 v0.3 | §5 l.89 | "Two co-primary contrasts (Δ_P1, Δ_P3), Holm at family-wise α = 0.05, inside programme family MECH-OPT (ledger K recorded)" |
| | §7 l.112 | "Two-sided; Holm first step α = 0.025; power 0.80" |
| | §7 l.129–131 | "NOT_RUN / INCONCLUSIVE-BY-DESIGN"; "An observed CI that includes 0 is **INCONCLUSIVE**, never 'no effect'" |
| | §9 l.149–150 | Exploratory stage "EXPLORATORY label"; Confirmation "≥ 250 forward sessions per instrument" |
| EID6-E1 prereg | §4.4 | "one-sided, H1: β < 0"; within-weekday permutation, 10,000 permutations |
| | §4.5 l.116–118 | "SUPPORTED_EXPLORATORY: β < 0, permutation p < 0.05, and the same sign in both sub-periods"; "NEGATIVE: β ≥ 0 or p ≥ 0.05"; "INCONCLUSIVE: Fewer than 500 primary days" |
| Option T (proposed) | Phase 4 §B.3 | Exploratory: "unadjusted p-values labelled 'exploratory, unadjusted'. **No significance or edge claim**" |

### K-8.2 The contradictions

* **K-8a (as in Phase 6).** Under Option T, both specs use significance-test language (α levels, a "SUPPORTED" verdict at p < 0.05) for analyses whose tier forbids significance claims.
* **K-8b (new).** EID6 "NEGATIVE: β ≥ 0 **or p ≥ 0.05**" treats a non-significant result as negative evidence. E1 §7 forbids exactly that ("never 'no effect'"). This conflict exists **whatever GR-33 option is chosen**.

### K-8.3 Proposed common vocabulary

| Term | Definition | Allowed outputs | Forbidden |
|---|---|---|---|
| **Descriptive result** | Estimates, counts and intervals with no hypothesis test | Point estimates, CIs, distributions | "significant", "supported", "effect exists" |
| **Exploratory analysis** | Preregistered analysis on explored or non-independent data (GR-12), drawing no alpha | Descriptive outputs; unadjusted p-values labelled "exploratory, unadjusted"; a predeclared **screening rule** | "significant"; any edge or skill claim |
| **Hypothesis generation** | The recorded output of an exploratory screen: a candidate hypothesis for later confirmation | An HDE draft citing the exploratory record. The generating data are marked unusable for its confirmation (GR-12) | Treating the screen as evidence of the effect |
| **Confirmatory analysis** | Preregistered, on independent data (GR-14; FORWARD_INDEPENDENT where required), with α_s allocated under GR-33 before data | A formal test decision at α_s | Re-use of generating data; post-hoc α |
| **Formal significance claim** | "H0 rejected at α_s = x (GR-33 allocation y; Holm within study)" | Only from a confirmatory analysis | Any other source |
| **Later independent confirmation** | A confirmatory study of a generated hypothesis, on data not used in its generation, with its own α_s | Confirms or fails to confirm | Pooling with the generating data |

Verdict words common to both specs, exploratory tier:
* **EXPLORATORY_SIGNAL**: the predeclared screen passed.
* **NO_EXPLORATORY_SIGNAL**: the screen failed. This is not evidence of no effect.
* **INCONCLUSIVE**: the sample is insufficient, or (E1) NOT_RUN by design.

### K-8.4 Proposed replacement wording (for later edits; **neither spec is modified**)

| Spec · location | Proposed replacement |
|---|---|
| E1 §5 Multiplicity | "Two co-primary contrasts (Δ_P1, Δ_P3), each reported with a 95% week-block CI and an unadjusted two-sided p-value labelled 'exploratory, unadjusted'. Predeclared screening rule: Holm at family-wise 0.05 across the two contrasts. Passing the screen generates a hypothesis for forward confirmation; it is not a significance claim. Programme family MECH-OPT; ledger K recorded." |
| E1 §7 MDE paragraph | "The n_eff target is set so that a true δ of 7.7 pp would pass the screening rule (Holm first step 0.025, two-sided) with probability 0.80. This is a precision and screening target, not a confirmatory test." |
| E1 §7 run conditions | Unchanged, but the verdict set becomes EXPLORATORY_SIGNAL / NO_EXPLORATORY_SIGNAL / INCONCLUSIVE ("an observed CI that includes 0 is NO_EXPLORATORY_SIGNAL, never 'no effect'") |
| E1 §9 Confirmation | "Forward-independent only. The number of forward sessions is computed at registration from the α_s allocated under GR-33, the target δ and the realised exploratory design quantities (K-9). It is stated with its expected calendar duration." |
| EID6 §4.5 | "EXPLORATORY_SIGNAL: β < 0, unadjusted one-sided permutation p < 0.05 (screening threshold, not a significance claim), and the same sign in both sub-periods. NO_EXPLORATORY_SIGNAL: the screening condition fails; reported with the CI for β; not evidence of no effect. INCONCLUSIVE: fewer than 500 primary days." |

**Dependencies:**
* K-8a applies only if Option T, or another option without exploratory significance, is ratified.
* K-8b applies in every case.
* Edits must be made **before** each spec's freeze, as new versions (E1 v0.4; EID6 prereg v1.1 or clarification v3).

---

## K-9. OIMSI-E1 forward-confirmation feasibility (mathematics only)

### K-9.1 Model (from E1 v0.3 §7, no data)

* n_eff per wall type = S × 0.40 (contact rate) × 2 (NQ + ES) ÷ 1.7 (DE = 1 + (2 − 1)·0.7).
* SE(Δ) = √(2·0.85 / n_eff), where 0.85 is Var(Y).
* δ = Δ / (2·0.85).
* Two-sided test; power 0.80 (z = 0.8416).
* **Check against v0.3:** n_eff = 940 at α 0.025 gives δ_MDE = 7.71 pp ✔ (v0.3: 7.7).

### K-9.2 Verification of each figure

| Claim (Phase 6) | Independent recomputation | Status |
|---|---|---|
| Annual budget A_y = 0.05; quarter pool 0.0125; α_s = 0.0125/3 | α_s = 0.004167; Holm first step (m = 2) 0.002083, z = 3.078 | ✔ |
| Maximum rolled-forward α_s ≈ 0.0167 | If Q1–Q3 are unspent, the Q4 pool is 0.05 and α_s = 0.0167; first step 0.00833, z = 2.638 | ✔. Note: this requires no confirmatory spending earlier in the year |
| 250 forward sessions → n_eff ≈ 118 | 250 × 0.8 / 1.7 = 117.6 | ✔ |
| δ_MDE ≈ 27.7 pp at 250 sessions | 27.7 pp (first step 0.00208) | ✔ |
| 7.7 pp needs ≈ 3,240 sessions | 3,239 (n_eff 1,524) | ✔ |
| ≈ 2,550 sessions at max rolled α_s | 2,553 | ✔ |
| ≈ 2,000 sessions (≈ 8.5 y) at a full-year allocation | 2,004 at first step 0.025 | ✔ |
| ≈ 8.5 / 10.9 / 13.8 years | At 235 sessions per year: 8.5 / 10.9 / 13.8 | ✔ arithmetic, **but the rate is an assumption** |

**Correction to the year figures.**
* v0.3 implies ≈ 2,000 eligible sessions over 2013–2021 (9 years), which is ≈ 222 per year. At that rate the durations are **9.0 / 11.5 / 14.6 years**.
* The "≈ 8.5" and "11–14" figures should be read as **≈ 8.5–9.0** and **≈ 11–15** years.

**Sensitivity (full-year allocation, 7.7 pp):**
* contact rate 0.30 → 2,672 sessions;
* ICC 0.5 → 1,768 sessions;
* ICC 0.9 → 2,240 sessions.

**All of these rest on unverified assumptions (v0.3 §7).**

### K-9.3 Options

Durations below are for δ = 7.7 pp at 222–235 sessions per year.

| Option | What changes | Sessions per instrument | Years | Integrity | Trade-offs |
|---|---|---|---|---|---|
| **A1** Strict α_s (0.0042), 2 co-primaries, longer horizon | Forward window only | 3,239 | 13.8–14.6 | Highest | Delivers nothing for over a decade. Needs a live feed, hosting and anchoring for the whole period (none authorised) |
| **A2** Rolled-forward α_s (0.0167) | Registration timing (Q4, no earlier spending) | 2,553 | 10.9–11.5 | High; within Option T | Uses the year's whole unspent budget. Feasible only in a year with no other confirmatory study |
| **A3** Designated full-year allocation (0.05) | A new GR-33 clause (Phase 6 recommendation (ii)) | 2,004 | 8.5–9.0 | High (FWER still ≤ 0.05 per year) | Blocks every other confirmatory study that year. Needs a governance clause |
| **B** One co-primary instead of two | Drops P1 or P3 from the confirmatory claim (the other becomes secondary) | 2,897 (strict) · 2,207 (rolled) · 1,655 (full year) | 12.3–13.0 · 9.4–9.9 · 7.0–7.5 | **Reduced:** the claim loses one falsification control (P1: realised-vol walls; P3: nearby levels) | A gain of only 10–17%, for a narrower claim |
| **C** Efficiency, same target | (i) Preregistered paired estimator: SE falls by √(1 − c), with c estimated, not assumed. (ii) Pre-contact covariate adjustment (§8 controls). (iii) Further index futures with listed options | (i) at c = 0.5: 1,620 strict · 1,002 full year | (i) 6.9–7.3 · 4.3–4.5 | High if preregistered and c is estimated from data | (i) The gain is unknown until c is observed; if c ≈ 0, no gain. (ii) Modest, unknown. (iii) High intraday correlation raises DE, so the gain is small; it needs new data purchases |
| **D** A different estimand or target | For example, confirm only δ ≥ 15 pp: 854 sessions strict (3.6–3.8 y), 528 full year (2.2–2.4 y) | — | — | Legitimate only if the target is fixed with a stated rationale. A target set from a large exploratory estimate inherits the winner's curse | Answers a different, narrower question (only large effects are confirmable) |
| **E** Separate exploratory discovery from independent confirmation | The historical 2013–2021 run becomes exploratory screening (K-8). Forward confirmation is designed only after an EXPLORATORY_SIGNAL, sized from a shrunk exploratory estimate, with the horizon stated honestly | Depends on the effect | 8.5–14.6 at 7.7 pp; shorter if larger | **Highest** (GR-12 respected; no α spent on screening) | Honest that small effects cannot be confirmed quickly. Needs forward infrastructure later |

**Excluded as weakening for convenience** (not recommended in any option):
* changing to one-sided after seeing the exploratory direction;
* α_s above the GR-33 allocation;
* replacing FWER by FDR for this study only;
* pooling forward and historical data.

### K-9.4 Recommendation (not a selection)

**E, with A-type alpha (A1, or A3 if that clause is ratified), and C(i) preregistered as the confirmatory estimator.**
* Replace "≥ 250 forward sessions" with a computed requirement (K-8.4, E1 §9).
* State plainly that **at 250 sessions only effects of about 28 pp are detectable**.

---

## K-10. EID6-E1 historical coverage for M_d

### K-10.1 What M_d requires

* **Definition** (Clarification §2.3): M_d = Σ over CUSIPs with `maturity_date` = d of Σ_auctions(`total_accepted` − `soma_accepted`), over all reopenings.
* **Sample:** settlement days 2010-06-07 … 2021-12-31 (prereg l.66).
* **Burn-in:** z_d uses the trailing 252 trading days strictly before d (prereg l.93). NS_d, and hence M_d and G_d, are therefore needed from about **2009-06** onwards.

So M_d needs **every original and reopening auction of every security that matures between about 2009-06 and 2021-12-31**, whenever it was auctioned.

| Security class | Original issue years needed (approximate; **[unverified]** against issuance history) | Principal measure |
|---|---|---|
| Bills (4–52 week, CMBs) | 2008-06 … 2021 | Face |
| 2-, 3-, 5-, 7-year notes | 2002 … 2019, by tenor | Face |
| 10-year notes | 1999 … 2011 | Face |
| 30-year bonds | 1979 … 1991 (30-year bonds maturing 2009–2021) | Face |
| Callable bonds (issued up to 1984) | 1970s … 1984 | **Maturity date ≠ redemption date** if called |
| TIPS (10-year from 1997; 5-year from 2004) | 1999 … 2016 | **Inflation-adjusted principal**, not face |
| FRNs (from 2014) | 2014 … 2019 | Face |

* **Neither stated range suffices.** AR-8 S1 uses 2010-01-01 … 2021-12-31; Clarification §1 uses 2009-01-01 … 2021-12-31.
* **Proposed range for the S1 request (unchanged from Phase 6):** auction dates from the dataset start through 2021-12-31, filtered to securities maturing or settling 2009-06 … 2021-12-31.
* **No protected information arises from this.** A security maturing on or before 2021-12-31 cannot be reopened after it matures.

### K-10.2 Observation classes (per settlement day d)

| Class | Condition | Use (proposal) |
|---|---|---|
| **Complete** | Every CUSIP maturing on d has all contributing auctions present, with `total_accepted` and `soma_accepted`; no callable, TIPS or buyback-affected CUSIP | Primary analysis |
| **Partial** | At least one contributing auction (typically a reopening) is missing, or `soma_accepted` is missing for one, while the original issue is present | M_d is a lower bound. Excluded from the primary analysis and counted (GR-35); sensitivity analysis only |
| **Proxy** | All auctions are present, but a known-bias approximation is used: QE-period secondary holdings (V2-4, V2-5); FIMA treated as private; TIPS at face; CUSIPs affected by the 2000–2002 buybacks at original award | Included with the PROXY label and the disclosed bias direction (M_d overstated). Robustness analysis excludes them |
| **Unusable** | A maturing CUSIP's original auction is absent (before the dataset start or not recorded); or a callable bond whose call may have been exercised; or the day fails the V2-1 availability assertion | Excluded and counted. Never imputed |

### K-10.3 Implications of missing older records

* Missing auctions understate M_d, so NS_d is overstated.
* The error is concentrated on **coupon maturity dates**: mid-month and month-end for notes, and the 15th of February, May, August and November for bonds.
* Those dates coincide with mid-month coupon settlements and corporate tax dates (V2-6).
* The error is therefore **structured, not random**, and could confound the dose with the tax-date control.
* This is why days with partial or unusable coverage must be excluded and counted, not filled.

**Unresolved until S1 VERIFY:** field availability for pre-2000 records; whether `soma_accepted` exists historically; how calls and buybacks are recorded.

---

## K-11. What timestamps actually prove

### K-11.1 Mechanisms

| Mechanism | Proves | Does not prove | Cost and action | Outward-facing |
|---|---|---|---|---|
| Git commit timestamps (author / committer) | Nothing about time to a third party: they are set by the client. Signed commits prove **who** signed | When the record existed | £0 | Only on push |
| Git push to a hosted remote (`f89d8dd` GR-32 example) | The host saw the commit by its receipt time (host-side records) | Durable, exportable time proof; the host is not a time authority, and event logs are not retained permanently | £0 | Yes |
| Internal hash chain (ingestion log, ledger) | Order and integrity after any anchored checkpoint; tampering is detectable | Absolute time; existence before a given external instant | £0; exists | No |
| Ingestion receipt timestamps (`received_at`) | The local clock's reading at ingestion, as recorded | Truth of the clock; no third-party evidence (Phase 1 §4 item 2) | £0; exists | No |
| Provider publication timestamps | When the provider says the data were published | When **we** received the data, or what we had recorded before | £0 | No |
| Signed external TSA (RFC 3161) | A trusted third party attests that a hash existed **no later than** time T | That the content is true; that it did not exist much earlier | Free public TSAs exist **[unverified for terms]** | Yes (hash only) |
| OpenTimestamps (Bitcoin-anchored) | The hash existed no later than the anchoring block's time (hours precision) | As for a TSA. The calendar servers make blockchain transactions on the user's behalf | Free | Yes. **Owner judgement needed against the "no wallets or transactions" constraint**, although no wallet is held |
| Independent immutable storage (public archive deposit, WORM bucket) | The depositor-independent storage time | Content truth | Archive: free. WORM cloud: paid infrastructure (excluded) | Yes |

**Proving "not earlier than T"** requires embedding unpredictable public data (for example a published price or a public beacon value). That is a separate design question.

### K-11.2 Recommendation (proportionate, £0, no infrastructure)

* **Now (no authorisation needed):**
  * The hash chain and git are internal integrity evidence only.
  * Records state "time: self-attested".
  * No record is FORWARD_INDEPENDENT (C-1).
* **When forward work is authorised (GR-32 authorisation naming location, cadence and mechanism):**
  * Chain-head hashes only, at a declared cadence before each target interval.
  * The primary mechanism is a free RFC 3161 TSA, with offline verification.
  * One independent second mechanism is used for redundancy: OpenTimestamps if the owner judges it compatible, otherwise a public archive deposit.
* **GR-32 wording proposal:** replace "third-party-timestamped location" with "a third-party time attestation (an RFC 3161 time-stamp authority or an equivalent mechanism named in the authorisation) that is verifiable without the programme's cooperation".

---

## K-12. Phase 4 B3 dependencies line

**Finding.**
* Phase 4 §A B3 (`1d89bff`, lines 52–64) ends with "Recommendation: a." but has no Dependencies or Irreversible lines, unlike B1, B2 and B4.
* Phase 6 §1.3 supplied the content in its own document, but Phase 4 readers do not see it.

**Proposed correction:** a separate errata record. The proposed file is `research/gmi_review/PHASE4_ERRATA.md`; it is **not created in this phase**. The Phase 4 file is not edited.

> **E4-1 (Phase 4 §A, B3).** The B3 block omitted two lines. They read:
> "* **Dependencies:** SUI-2 v1.1; derivation (DV) update; SYN2-14 re-check. None for ACI / OIMSI / EID.
> * **Irreversible:** nothing before the first real-data load; thereafter as decided under B5 (K-7)."
> The text of `1d89bff` is unchanged and remains the record of what was presented.

> **E4-2 (Phase 4 §A, B4-c).** The phrase "no new simulation needed if per-replicate rates are recomputed from the
> same seeds" is incorrect. Per-replicate rates are not stored, and recomputing them requires a synthetic re-run that
> replays the full derivation stream (Phase 7 K-6). B4-c dependencies therefore include
> SUI2-NULL-REPLICATE-RERUN-1. The text of `1d89bff` is unchanged.

---

## Dependencies between decisions

| Decision | Depends on |
|---|---|
| C-2 wording (K-4) | GR-33 option (K-2) |
| E1 / EID6 wording (K-8a) | GR-33 option (K-2). K-8b is independent |
| E1 forward design (K-9) | GR-33 option, and A3's extra clause if chosen |
| GR-36 precision amendments (K-1); S-2 (K-3) | The GR-36 test register (K-3) |
| B4 (K-6) | The re-run authorisation and its outcome |
| B3 erratum E4-1 | B5 / K-7 (for the "Irreversible" line) |
| S1 DOWNLOAD (K-10) | S1 VERIFY, then the coverage range |
| GR-32 mechanism (K-11) | A separate outward-facing authorisation |
| ACI vocabulary change (K-5) | The GR-35 taxonomy decision, then a separate implementation authorisation |

## Unresolved questions (not answerable in this phase)

1. Treasury field names and historical field coverage (K-10). These need S1 VERIFY.
2. The true values of the E1 contact rate, ICC and pairing correlation c (K-9). These are known only after data.
3. Whether NumPy reproduces the 2026-11 derivation stream in the current environment (K-6). This is known only at the re-run's acceptance check.
4. The terms of use of any free TSA and the compatibility of OpenTimestamps with the "no wallets or transactions" constraint (K-11). These are owner judgements.
5. Whether a lifetime (not annual) error bound is wanted for confirmatory claims (K-2).

---

## USER DECISIONS REQUIRED

Nothing below is selected. Each line needs an explicit owner choice. A recommendation in this report is not an approval.

| ID | Decision | Options | Approve | Reject | Amend | Defer |
|---|---|---|---|---|---|---|
| P7-K1 | Canonical GR-36 text | V6 (`1d89bff`) / V5 / V3 / other | [ ] | [ ] | [ ] | [ ] |
| P7-K1a | Precision amendment R36-a ("tick" = 1 ns) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K1b | Precision amendment R36-b (order-independence scope) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K1c | Precision amendment R36-c (refer to the test register) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K2 | GR-33 option | T / S / F / other | [ ] | [ ] | [ ] | [ ] |
| P7-K2s | GR-33 scope | Programme-wide (proposed sentence) / loop-only | [ ] | [ ] | [ ] | [ ] |
| P7-K3 | S-2 item-8 wording | Register-referencing text (K-3) / V1 / V2 / V3 | [ ] | [ ] | [ ] | [ ] |
| P7-K3r | Adopt the GR-36 test register (K-3 table) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K4 | C-1 … C-6 record wording | Addendum §4 with conditional C-2 / Phase 4 §D / other | [ ] | [ ] | [ ] | [ ] |
| P7-K4c6 | Append the Phase 4 sentence to C-6 | — | [ ] | [ ] | [ ] | [ ] |
| P7-K5 | GR-35 taxonomy | Layered axes A–G with the proposed GR-35 wording / flat list (Phase 4) / other | [ ] | [ ] | [ ] | [ ] |
| P7-K5i | Withdraw the Phase 6 one-line vocabulary alignment (GOV-GR35-K5) in favour of a later axis-level change | — | [ ] | [ ] | [ ] | [ ] |
| P7-K6 | Authorise SUI2-NULL-REPLICATE-RERUN-1 (synthetic only; §K-6.4) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K6t | Timing of the B4 decision | Before the re-run / after the re-run / conditional | [ ] | [ ] | [ ] | [ ] |
| P7-K7 | SUI-2 freeze rule | 1 permanent now / 2 status quo / 3 freeze at first real-data load / 4 versioned amendment | [ ] | [ ] | [ ] | [ ] |
| P7-K8 | Adopt the common exploratory / confirmatory vocabulary (K-8.3) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K8e | Authorise later edits to E1 (v0.4) and EID6 (new version) using the K-8.4 wording | — | [ ] | [ ] | [ ] | [ ] |
| P7-K8b | Resolve K-8b (EID6 "NEGATIVE" vs E1 "never 'no effect'") | K-8.4 wording / other | [ ] | [ ] | [ ] | [ ] |
| P7-K9 | E1 forward-confirmation design | A1 / A2 / A3 / B / C / D / E / combination | [ ] | [ ] | [ ] | [ ] |
| P7-K9g | Add a GR-33 designated single-study allocation clause (needed for A3) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K9y | Record durations as 8.5–9.0 / 10.9–11.5 / 13.8–14.6 years (sessions per year 222–235) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K10 | S1 coverage range and the four observation classes (K-10) | — | [ ] | [ ] | [ ] | [ ] |
| P7-K11 | Interim time-evidence labelling ("self-attested") | — | [ ] | [ ] | [ ] | [ ] |
| P7-K11m | GR-32 mechanism wording and the preferred mechanisms (no outward action authorised by this choice) | TSA + second mechanism / other | [ ] | [ ] | [ ] | [ ] |
| P7-K12 | Create `PHASE4_ERRATA.md` with E4-1 and E4-2 as worded | — | [ ] | [ ] | [ ] | [ ] |
