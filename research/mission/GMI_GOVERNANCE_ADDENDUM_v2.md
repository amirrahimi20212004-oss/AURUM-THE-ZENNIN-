# GMI Governance Addendum v2: clauses adopted by owner direction (Phase 8)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner Phase 8 instruction, §A directions A1–A9 and A15 ("The owner has reviewed the Phase 7 contradiction-resolution report and approves the following directions") |
| Basis | `research/gmi_review/PHASE7_CONTRADICTION_RESOLUTION_REPORT.md` (`5d8d021`), K-1 … K-5 and K-11 |
| Status | **Adopted by owner direction**, clause by clause, with the conditions stated in §0. This file records the adopted wording; it does not itself authorise any implementation, data access, execution or outward-facing action |
| Unchanged | `AURUM_GOVERNANCE_REQUIREMENTS.md` (GR-01 … GR-30 and the §5 checklist), `GMI_RATIFICATION_RECORD.md`, the other ratified mission documents, and `GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md` (`619f951`). **None is edited.** Earlier versions of every clause remain in place at their commits |

## 0. Adoption record

| Clause | Direction | Adopted wording | Condition or note |
|---|---|---|---|
| GR-36 | A1, A2, A3, A4 | §2: Phase 4 V6 verbatim, plus sub-clauses GR-36.a (tick), GR-36.b (order-independence scope), GR-36.c (register) | The authoritative test list is `GR36_TEST_REGISTER.md` |
| GR-33 | A5 | §3: Option T, programme-wide | **Subject to GR-33.L** (annual versus lifetime error). GR-33.L is worded here under A5; its wording is listed for owner confirmation in the Phase 8 report |
| S-2 | A6 | §4: register-referencing wording | Extends the ratified §5 checklist **without editing it** |
| C-1 … C-6 | A7 | §5: addendum §4 resolutions, C-2 in its Option T form | C-1, C-3, C-5 and C-6 concern clauses that are **not** adopted here (GR-31, GR-32, GR-37, S-1, P-1). Each such resolution takes effect only when the clause it concerns is ratified |
| GR-35 | A8 | §6: layered-taxonomy wording | **Governance design only.** The ACI code is not aligned (known gap K-5); alignment needs a separate implementation authorisation |
| GOV-GR35-K5 (Phase 6) | A9 | — | **Withdrawn.** The one-line addition of CONFLICTED and CENSORED_\* to the ACI `IGNORANCE` tuple is not to be made |
| T-1 | A15 | §7: self-attested time labelling | Documentation rule; no code label is changed |

**Not adopted by this record** (unchanged as drafts): GR-31, GR-32, GR-34, GR-37, S-1, P-0, P-1.

**Reading rule (conservative, pending P-0).** Where a clause adopted here and a ratified rule appear to conflict and no
adopted clause resolves the case, the ratified rule prevails until the owner decides.

## 1. Sources of each adopted text

| Clause | Source text | Commit |
|---|---|---|
| GR-36 | `research/gmi_review/PHASE4_GOVERNANCE_DECISION_PACKAGE.md` §B.1 lines 150–165 | `1d89bff` |
| GR-36.a / b / c | Phase 7 K-1.4 R36-a / b / c | `5d8d021` |
| GR-33 | Phase 7 K-2.4 (Option T text from Phase 4 §B.3, with the scope and reference sentences) | `5d8d021` (`1d89bff`) |
| S-2 | Phase 7 K-3 | `5d8d021` |
| C-1 … C-6 | `GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md` §4, with C-2 per Phase 7 K-4 | `619f951`, `5d8d021` |
| GR-35 | Phase 7 K-5.3 | `5d8d021` |
| T-1 | Phase 7 K-11.2 ("Records state 'time: self-attested'") | `5d8d021` |

## 2. GR-36 Incremental–full equivalence and ingestion integrity (adopted: A1–A4)

> **GR-36.** Every derived stream SHALL satisfy advance-incremental(D, I, V, T) ≡ recompute-full(D, I(T), V),
> byte-identically over content hashes. Here I(T) is the set of facts visible at T and V is the version vector.
>
> Facts SHALL keep source_event_time and source_available_time unmodified. received_at and effective_available_at
> SHALL be set once at ingestion:
> * effective = max(source availability, receipt);
> * if that value is at or behind the store-owned processing frontier, it SHALL be set to the frontier plus one tick
>   and marked LATE_AFTER_FRONTIER.
>
> Consumers SHALL commit the frontier before processing up to it. Every ingestion decision SHALL be recorded in a
> durable hash-chained log that reproduces the store on replay. Corrections SHALL cite an admitted vintage v − 1 of
> the same datum. Conflicting deliveries of one identity SHALL be withdrawn (CONFLICTED) until resolved by a
> correction, never resolved by arrival order.
>
> The INV-1 … INV-9, timestamp-integrity and Phase-1 test suites SHALL pass in CI before any engine consumes the
> stream. A failure blocks the stream.
>
> **GR-36.a** One tick is the store's time resolution (1 ns).
>
> **GR-36.b** Arrival-order independence is required within a batch between two frontier commits. Across commits,
> results depend on the delivery timing recorded in the log.
>
> **GR-36.c** The suites are those listed in the GR-36 test register (`research/mission/GR36_TEST_REGISTER.md`). A
> change to the register is a governed change.

## 3. GR-33 Multiplicity (adopted: A5, subject to GR-33.L)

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
>
> **GR-33.L Annual versus lifetime error.** The 0.05 bound applies to each calendar year separately. It is not a
> lifetime family-wise bound. Over Y calendar years, the probability of at least one false confirmatory claim is at
> most min(1, 0.05·Y) (union bound), and the expected number of false confirmatory claims is at most 0.05·Y. Every
> confirmatory claim SHALL state its α_s, its allocation (year and quarter), and the programme's cumulative counts of
> confirmatory studies and confirmatory claims since ratification. No document SHALL describe a confirmatory result as
> controlled at 0.05 over the programme's lifetime.

Not included (not adopted): a designated single-study allocation (Phase 7 K-9 option A3).

## 4. S-2 Checklist item 8 (adopted: A6)

> **S-2.** "The GMIS acceptance checklist (`AURUM_GOVERNANCE_REQUIREMENTS.md` §5) is extended, by this addendum and
> without editing that document, with item 8: 'The GR-36 test suites (INV-1 … INV-9, timestamp-integrity and Phase-1
> ingestion-integrity suites, as listed in the GR-36 test register) pass for every new or changed derived stream.'"

## 5. Resolutions C-1 … C-6 (adopted: A7)

| # | Conflict | Adopted resolution |
|---|---|---|
| C-1 | GR-31(ii) needs GR-32 anchoring, which is outward-facing | GR-32 requires a separate authorisation. Until then no record is FORWARD_INDEPENDENT; live records are LIVE_OBSERVATION |
| C-2 | GR-33 vs GR-19 layering; the rate limit vs multi-primary studies | Within-study family-wise control (Holm at the study's α_s) unchanged. Across studies, the GR-33 confirmatory budget. The rate limit counts confirmatory studies |
| C-3 | GR-37 adaptive parameters vs GR-28 | The adaptation rule is the frozen artefact. Parameter states are versioned derived records |
| C-4 | GR-36 would amend a ratified checklist | No edit. Supersession clause S-2 adds the item by addendum |
| C-5 | GR-31 vs the GR-03 label clause | Supersession clause S-1, explicit |
| C-6 | GMI-3 is prohibited, so GR-31 / 32 / 37 mostly lack an operational subject | P-1. Prediction records are referenced only "when separately authorised". Applied now to research and derived records |

C-1, C-3, C-5 and C-6 take effect only when GR-31 / GR-32, GR-37, S-1 and P-1 respectively are ratified (§0).

## 6. GR-35 Ignorance outputs (adopted as governance design: A8)

> **GR-35 Ignorance outputs.** The values of the missing-information, outcome-censoring and knowledge-limitation axes,
> and the processing state CONFLICTED, as defined in the GR-35 taxonomy register, are valid results. They SHALL be
> recorded on their own axis, counted in every denominator to which they belong, and reported. No component SHALL
> replace them with a default, an imputed value or a silent omission, or record one axis's value in place of another.
> A confidence value SHALL be emitted only from a calibration record; otherwise the field is UNCALIBRATED.

The taxonomy register is `research/mission/GR35_TAXONOMY_REGISTER.md`.

## 7. T-1 Time-evidence labelling (adopted: A15)

> **T-1.** Until a GR-32 anchoring mechanism is authorised and in use, every programme timestamp cited as evidence
> of when something existed or was recorded (git commit times, ingestion receipt times, ledger append times) SHALL be
> described as "time: self-attested". Self-attested time SHALL NOT support a FORWARD_INDEPENDENT label or a claim
> that a record existed before a given external instant. The internal hash chain is integrity and ordering evidence
> only.

No external timestamp infrastructure is deployed or authorised by T-1.
