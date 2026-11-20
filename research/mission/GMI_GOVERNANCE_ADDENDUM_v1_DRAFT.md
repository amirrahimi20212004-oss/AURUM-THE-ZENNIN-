# GMI Governance Addendum v1: GR-31 … GR-37 (DRAFT for ratification)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Authority | Owner decision AR-2: "APPROVED FOR ADDENDUM DRAFTING ONLY … Before ratification, provide the exact final wording and a conflict-by-conflict comparison against existing governance. Resolve C-1 through C-6 explicitly. Do not silently override existing ratified rules." |
| Status | **DRAFT. NOT RATIFIED. No force until the owner ratifies it**, clause by clause where indicated |
| Unchanged | `AURUM_GOVERNANCE_REQUIREMENTS.md` (GR-01 … GR-30 and the §5 acceptance checklist), the other ratified mission documents and `GMI_RATIFICATION_RECORD.md`. **None is edited by this addendum** |

## 0. Precedence (part of the addendum text)

> **P-0.** This addendum adds GR-31 … GR-37. Every existing ratified rule (GR-01 … GR-30, the §5 acceptance
> checklist, the ratification decisions R1 … R5 and the standing programme constraints) remains in force **unchanged**,
> except for the supersession clauses listed in §3. Each supersession clause takes effect only if the owner approves
> that clause individually. Where this addendum and an existing rule appear to conflict and no approved supersession
> clause covers the case, **the existing rule prevails**.
>
> **P-1.** Ratifying this addendum authorises no implementation. In particular it does not lift the GMI-3
> prohibition (R5; owner AR-4), and it authorises no outward-facing action, purchase, network access or hosting.

## 1. Final wording

> **GR-31 Evidence modes.** Every DerivedRecord, FindingRecord, report and (when separately authorised under GMI-3)
> PredictionRecord, EvaluationRecord or DecisionRecord SHALL carry exactly one evidence mode from {REPLAY,
> LIVE_OBSERVATION, FORWARD_INDEPENDENT}.
> * REPLAY: produced with a simulated clock over held history.
> * LIVE_OBSERVATION: produced with a real clock from data received in operation.
> * FORWARD_INDEPENDENT: only if all of the following hold:
>   (i) the issuing model or rule version was frozen and hashed before the evaluation window began;
>   (ii) the record was appended, and its chain head externally anchored under GR-32, before its target interval
>   started;
>   (iii) no parameter changed during the window except under a frozen adaptation rule (GR-37);
>   (iv) the window, metrics and decision rule were preregistered.
>
> A record failing any condition is LIVE_OBSERVATION. Claims of predictive skill or economic value SHALL cite
> FORWARD_INDEPENDENT evidence only. No statistic SHALL pool records of different modes. Historical research
> findings are REPLAY and keep their existing EXPLORATORY / DEV labels.

> **GR-32 External anchoring.** For every ledger intended to support FORWARD_INDEPENDENT records, the hash of the
> chain head SHALL be published to a third-party-timestamped location:
> * at a declared cadence; and
> * before the earliest target interval it covers begins.
>
> The anchor SHALL contain hashes only: no record content and no personal identifiers. Anchoring is an
> outward-facing action. It requires a separate owner authorisation naming the location, cadence and mechanism.
> Until such an authorisation exists, no record can be FORWARD_INDEPENDENT.

> **GR-33 Continuous-discovery multiplicity.** Every primary hypothesis registered from the continuous loop SHALL be
> entered in the experiment ledger with:
> * its family;
> * the programme count K;
> * an alpha allocation under one online error-control procedure, whose type (alpha-investing or LORD-type) and
>   target level the owner fixes at ratification.
>
> The loop's sources are HDE drafts originating from ACI monitoring, investigations, OIMSI or EID-01. Within one
> preregistered study, the existing family-wise procedures (Holm within the family; Bonferroni-K where already used,
> GR-19) remain in force; the online procedure governs the sequence of studies. A rate limit of at most k new primary
> **studies** per quarter applies in addition, with k fixed at ratification (the failure-learning design proposes
> k = 3).

> **GR-34 Claim promotion path.** Content labelled INTERPRETED SHALL NOT be stored as, cited as, or converted into:
> * an OBSERVED, PROXY or INFERRED field;
> * a FindingRecord;
> * a model input.
>
> The only route from an INTERPRETED statement to an established finding is:
> HDE draft citing the InterpretationRecord → EME preregistration → test on data not used to generate the statement →
> FindingRecord citing the ledger row. FindingRecords SHALL cite ledger or repository rows, never InterpretationRecords.

> **GR-35 Ignorance outputs.** The values UNAVAILABLE, UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE,
> INSUFFICIENT_EVIDENCE, CENSORED_* and insufficient_data are valid results. They SHALL be:
> * recorded;
> * counted in every denominator to which they belong;
> * reported.
>
> No component SHALL replace them with a default, an imputed value or a silent omission. A confidence value SHALL be
> emitted only from a calibration record; otherwise the field is UNCALIBRATED.

> **GR-36 Incremental–full equivalence.** Every derived stream SHALL satisfy
> advance-incremental(D, I, V, T) ≡ recompute-full(D, I(T), V), byte-identically over content hashes. Here I(T) is
> every fact with available_time ≤ T as recorded in the store, and V is the version vector.
>
> In live operation, a fact keeps its source-defined availability only if it is received before the processed
> frontier (now − allowed lateness). Otherwise its availability is set to the frontier plus one tick and marked
> RESTAMPED_LATE. A fact is never back-dated.
>
> The test families INV-1 … INV-9 SHALL pass in CI before any other engine consumes the stream. A failure blocks the
> stream. The families are: determinism; availability; state persistence; duplicates; recovery; reprocessing;
> versioning; revisions; causal ordering (`research/aci/README.md`).

> **GR-37 No self-tuning on scored outcomes.** No rule, threshold, feature, detector or model parameter SHALL be
> changed using outcomes on which that version is, or will be, evaluated.
>
> Parameter updates are permitted only inside an adaptation rule frozen with the version: prequential, so each update
> uses only data with available_time earlier than the next issue time. The adaptation rule is the frozen artefact.
> The parameter states it produces are derived records (versioned, hashed, append-only), not edits of a frozen
> artefact.
>
> Any other change creates a new version (draft → preregistration → synthetic gates → single evaluation on data not
> used to develop it → owner approval → release with the old version preserved → monitoring). Its evaluation uses
> only data after its freeze.

## 2. Conflict-by-conflict comparison with existing governance

**Relation types:**

| Type | Meaning |
|---|---|
| CONSISTENT | No interaction beyond agreement |
| EXTENDS | Adds requirements and removes none |
| REFINES | Makes an existing rule more specific without contradicting it |
| SUPERSEDES-CLAUSE | Replaces a specific clause. **Needs individual approval** (§3) |
| CONFLICT→RESOLVED | A potential conflict, resolved by the stated text |

| New rule | Existing rule | Existing text (abridged) | Relation | Note |
|---|---|---|---|---|
| GR-31 | GR-03 | "REPLAY vs FORWARD label mandatory" | **SUPERSEDES-CLAUSE (S-1)** | Two labels become three. The REPLAY meaning is unchanged; "FORWARD" splits into LIVE_OBSERVATION / FORWARD_INDEPENDENT. Hash-chain and pre-interval requirements of GR-03 are retained |
| GR-31 | GR-12, GR-14 | Chronology; independent-data budget | EXTENDS | FORWARD_INDEPENDENT is the operational form of "never-used data" |
| GR-31 | GR-22 | A positive result is never permission to trade | CONSISTENT | — |
| GR-31 | R5 / AR-4 (GMI-3 prohibited) | No prediction ledger or forecasting | CONFLICT→RESOLVED (C-6) | GR-31 names prediction records only "when separately authorised under GMI-3"; P-1 |
| GR-32 | GR-25 | No broker, orders, transactions without authorisation | CONSISTENT | Anchoring is not a transaction, but it is outward-facing, hence its own authorisation |
| GR-32 | GR-27 | No identifiers in committed files; secrets never logged | CONSISTENT | Anchors are hashes only |
| GR-32 | Standing constraint "outward-facing actions need confirmation" | — | CONFLICT→RESOLVED (C-1) | Separate authorisation required; until then there is no FORWARD_INDEPENDENT |
| GR-33 | GR-19 | Every primary recorded with family and K; separate family-wise corrections never presented as programme-level control | **REFINES**; CONFLICT→RESOLVED (C-2) | Layering is explicit: Holm / Bonferroni-K within a study, the online procedure across studies |
| GR-33 | GR-21 | No re-test of rejected mechanisms without a new rationale and fresh data | CONSISTENT | The repackaging check is implemented (`research/aci/memory/index.py`) |
| GR-33 | Failure-learning design §4 rate limit (design, not ratified) | k primaries per quarter | REFINES | Counts studies (C-2) |
| GR-34 | GR-01 | AI writes text and enumerations only | EXTENDS | Adds the promotion path and the citation ban |
| GR-34 | GR-23, GR-24 | Labels; LLM contamination | CONSISTENT | — |
| GR-35 | GR-09 | WAIT / NO TRADE valid | EXTENDS | Generalises to all ignorance values |
| GR-35 | GR-30 | Unknowns recorded as unknown | EXTENDS | Adds denominators and reporting |
| GR-36 | GR-04 | `as_of(T)` only read path; truncation 0 mismatches | EXTENDS | Adds INV-3 … INV-9 |
| GR-36 | GR-29 | Reproducibility fingerprints | EXTENDS | — |
| GR-36 | §5 acceptance checklist (ratified doc) | Seven checks | CONFLICT→RESOLVED (C-4) | The checklist is **not edited**. GR-36 adds item 8 by this addendum (**S-2**, individual approval) |
| GR-37 | GR-28 | Frozen artefacts never edited; revisions are new versioned files | CONFLICT→RESOLVED (C-3) | Adaptive states are derived records, not artefacts. No frozen file is ever modified |
| GR-37 | GR-18 | Preregistration before data; one run | EXTENDS | — |
| GR-37 | GR-10 | Model monitoring; flags never auto-modify a model | CONSISTENT | — |
| GR-37 | A3 synthetic-revision governance (SUI-1 / SUI-2) | Revisions by new frozen version with owner approval | CONSISTENT | Same pattern |
| All | GR-01 … GR-30 not listed above | — | CONSISTENT | No change |

## 3. Supersession clauses (each needs individual approval)

> **S-1 (GR-03 label clause).** "In GR-03, the mandatory label 'REPLAY vs FORWARD' is replaced by the GR-31 evidence
> mode. All other GR-03 requirements are unchanged."

> **S-2 (acceptance checklist).** "The GMIS acceptance checklist (`AURUM_GOVERNANCE_REQUIREMENTS.md` §5) is extended,
> by this addendum and without editing that document, with item 8: 'GR-36 test families INV-1 … INV-9 pass for every
> new or changed derived stream.'"

If S-1 is not approved, GR-03 keeps its two labels, and GR-31 applies only where GR-03 does not.
If S-2 is not approved, GR-36 remains a rule, but not a checklist item.

## 4. Resolutions of C-1 … C-6

| # | Conflict | Resolution in this draft | Owner choice still needed |
|---|---|---|---|
| **C-1** | GR-31(ii) needs GR-32 anchoring, which is outward-facing | GR-32 requires a separate authorisation. Until then no record is FORWARD_INDEPENDENT; live records are LIVE_OBSERVATION | Whether and when to authorise anchoring, and its location and mechanism |
| **C-2** | GR-33 vs GR-19 layering; the rate limit vs multi-primary studies | Within-study family-wise control unchanged. The online procedure across studies. The rate limit counts studies | The online procedure type and level; k |
| **C-3** | GR-37 adaptive parameters vs GR-28 | The adaptation rule is the frozen artefact. Parameter states are versioned derived records | Accept or reject the distinction |
| **C-4** | GR-36 would amend a ratified checklist | No edit. Supersession clause S-2 adds the item by addendum | Approve or reject S-2 |
| **C-5** | GR-31 vs the GR-03 label clause | Supersession clause S-1, explicit | Approve or reject S-1 |
| **C-6** | GMI-3 is prohibited, so GR-31 / 32 / 37 mostly lack an operational subject | P-1. Prediction records are referenced only "when separately authorised". Applied now to research and derived records | None beyond confirmation |

## 5. Ratification checklist (for the owner)

| Item | Decision |
|---|---|
| Addendum as a whole (P-0, P-1, GR-31 … GR-37) | [ ] |
| S-1 | [ ] |
| S-2 | [ ] |
| GR-33 parameters: procedure, level, k | [ ] |
| C-3 distinction accepted | [ ] |
| GR-32 anchoring | Separate authorisation, not part of ratification |
