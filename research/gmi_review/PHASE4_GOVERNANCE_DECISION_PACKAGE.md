# Phase 4: Consolidated Decision Package (SUI-2 B1–B4, GR-31–37, S-1 / S-2, C-1–C-6, sources S1–S8)

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Status | **For owner decision. Nothing is decided or ratified here.** "Recommendation" means Aurum's recommendation only |
| Self-contained | Yes. Earlier sources, for reference only:<br>• `research/mbil/sui2_audit/SUI2_SPEC_INTEGRITY_AUDIT.md` (`655cd15`)<br>• `SUI2_B1_B4_DECISION_BRIEF.md` (`619f951`)<br>• `research/mission/GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md` (`619f951`)<br>• `research/aci/TIMESTAMP_SPEC_v1_2.md` (Phase 1)<br>• `research/gmi_review/AR8_SOURCE_ACCESS_SHEETS.md` (`8f6c306`) |
| Change from earlier recommendations | **GR-33 recommendation revised** (§B.3): the explicit arithmetic shows the previously recommended strict annual alpha-spending would raise OIMSI-E1's MDE from about 7.7 to about 9.8 pp. A tiered design is now recommended. **GR-36 wording updated** to the Phase 1 implementation |

---

## A. SUI-2 v1.0 decisions

**Common rules for all four decisions:**
* Any definition change creates **SUI-2 v1.1** with its own freeze record. v1.0 stays preserved.
* Under the A3 governance precedent, definitions become **permanently frozen at the first real-data load**. Changing
  them later is impossible without a new study. **That is the irreversible step.**

### B1 — exact wording

> "E3: imputation at the start of a bar can inflate ρ and r. The P §2 premise is false."
> (P §2 line 40: "Flat-filled minutes can only shrink a bar's range and its return magnitude.")

| Alternative | Technical consequence | Research consequence |
|---|---|---|
| a. Premise erratum only | No rule change; derivations unchanged | E3-affected bars can show spurious expansion or direction; size unknown on real data |
| b. A bar with leading in-bar imputation → all raw values insufficient_data, and no trigger | A new rule; SYN2-12 deterministic expectations rewritten; stochastic derivations unaffected (DV has no imputation) | Removes E3. Loses evidence only on affected bars (expected rare) |
| c. Such bars invalid | Validity counts change; more CENSORED_DATA | As b, with more censoring downstream |
| d. SUI-2-specific bar builder (O from the first observed minute) | A new loader version; diverges from the frozen shared loader | Fixes E3 at the source. A larger audit surface |
| e. Every imputation-touched window insufficient | Simple; the largest change | The largest evidence loss |

* **Dependencies:** SUI-2 v1.1; SYN2-12. None for ACI / OIMSI / EID.
* **Irreversible:** none until the first real-data load.
* **Recommendation: b.**

### B2 — exact wording

> "Invalid bars in the confirmation sequence and in the evaluation count." (P §2 line 29: an invalid bar contributes
> "no … confirmation step" vs §3 lines 75–77: confirmed_b defined for every b ≥ 1.)

| Alternative | Technical consequence | Research consequence |
|---|---|---|
| a. raw = insufficient_data; counted in clock time | Matches SUI-1 and DV; no derivation change | Invalid bars can lead to CENSORED_DATA at t₁ + C |
| b. Skip: no raw; persistence across the gap; not counted | Windows stretch; new SYN2-12 cases | Fewer censored outcomes; diverges from SUI-1 |
| c. Hybrid: no raw; confirmed carried; counted | A new semantics | Intermediate |

* **Each option also needs a rule for a decision evaluation that falls on an invalid bar.** Recommended with a:
  decide from cv_{t₁+C} as computed; insufficient → CENSORED_DATA.
* **Dependencies:** SUI-2 v1.1.
* **Recommendation: a.**

### B3 — exact wording

> "N→E post-confirmation return to neutral: one record, two categories." (P §4.3 lines 160–175;
> REVERTED_AFTER_CONFIRMATION and NORMALISED_AFTER_CONFIRMATION both fire.)

| Alternative | Technical consequence | Research consequence |
|---|---|---|
| a. REVERTED only | DV update; SYN2-14 re-check | Consistent with the terminal table (N→E → neutral = FAILED_REVERTED) |
| b. NORMALISED only | DV update | Treats a return to the source state as normalisation, which is inconsistent with the terminal semantics |
| c. Both, with an exception to "never combined" | Metrics need a precedence rule | Weakens the disjoint-category guarantee |
| d. A new event | New vocabulary | Clear, but adds complexity |

* **Recommendation: a.**

### B4 — exact wording

> "n_gate for per-session null rates (sessions vs replicates)." (SS §1; SYN2-9.)

| Alternative | Technical consequence | Research consequence |
|---|---|---|
| a. Sessions (8,000 / 40,000) | Thresholds: C→E 0.0029, N→E 0.0308, E→N 0.0328, B→D 0.0135, D→B 0.0124 | Strict. Ignores within-replicate dependence, so a correct engine has a real false-fail risk |
| b. Replicates (200 / 1,000) | About 2× looser thresholds | Weak detection of a wrong engine |
| c. Empirical replicate-level SE (SD of per-replicate rates ÷ √n), with the 3-SE rule kept | A rule change (v1.1); derivation outputs re-summarised (no new simulation needed if per-replicate rates are recomputed from the same seeds) | Statistically appropriate |

* **Dependencies:** the SUI-2 gate run only.
* **Recommendation: c.**

---

## B. Governance GR-31 … GR-37

**Precedence clauses (proposed, part of the addendum):**
* **P-0:** existing ratified rules prevail wherever no individually approved supersession clause covers a case.
* **P-1:** ratification authorises no implementation, no outward-facing action, and does not lift GMI-3.

### B.1 Wording, scope and recommendation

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
> FORWARD_INDEPENDENT evidence only. No statistic SHALL pool records of different modes. Historical research findings
> are REPLAY and keep their existing EXPLORATORY / DEV labels.

| Authorises | Prohibits | Dependencies | Interactions | Recommendation |
|---|---|---|---|---|
| Labelling only | Skill / value claims from non-forward evidence; pooled-mode statistics | GR-32 for the FORWARD_INDEPENDENT label | Refines GR-03 (via S-1); applies GR-12 / GR-14 | **Ratify** (implemented in ACI schemas) |

> **GR-32 External anchoring.** For every ledger intended to support FORWARD_INDEPENDENT records, the hash of the
> chain head SHALL be published to a third-party-timestamped location:
> * at a declared cadence; and
> * before the earliest target interval it covers begins.
>
> The anchor SHALL contain hashes only: no record content and no personal identifiers. Anchoring is an
> outward-facing action. It requires a separate owner authorisation naming the location, cadence and mechanism.
> Until such an authorisation exists, no record can be FORWARD_INDEPENDENT.

| Authorises | Prohibits | Dependencies | Interactions | Recommendation |
|---|---|---|---|---|
| Nothing by itself (it needs its own authorisation) | Forward-independent labels without anchoring; content or identifiers in anchors | Forward operation (not authorised) | GR-25, GR-27 | **Ratify the rule; defer the anchoring authorisation** |

> **GR-33 (revised wording; see §B.3).** See below.

> **GR-34 Claim promotion path.** Content labelled INTERPRETED SHALL NOT be stored as, cited as, or converted into:
> * an OBSERVED, PROXY or INFERRED field;
> * a FindingRecord;
> * a model input.
>
> The only route from an INTERPRETED statement to an established finding is:
> HDE draft citing the InterpretationRecord → EME preregistration → test on data not used to generate the statement →
> FindingRecord citing the ledger row. FindingRecords SHALL cite ledger or repository rows, never InterpretationRecords.

| Authorises | Prohibits | Dependencies | Interactions | Recommendation |
|---|---|---|---|---|
| The promotion path | AI text becoming fact | None (enforced in ACI schemas) | Extends GR-01, GR-23, GR-24 | **Ratify** |

> **GR-35 Ignorance outputs.** The values UNAVAILABLE, UNCALIBRATED, NO_COMPARABLE_HISTORY, NOT_ASSESSABLE,
> INSUFFICIENT_EVIDENCE, CENSORED_*, CONFLICTED and insufficient_data are valid results. They SHALL be:
> * recorded;
> * counted in every denominator to which they belong;
> * reported.
>
> No component SHALL replace them with a default, an imputed value or a silent omission. A confidence value SHALL be
> emitted only from a calibration record; otherwise the field is UNCALIBRATED.

| Authorises | Prohibits | Dependencies | Interactions | Recommendation |
|---|---|---|---|---|
| — | Silent defaults; manufactured confidence | None | Extends GR-09, GR-30 | **Ratify** (CONFLICTED added after Phase 1) |

> **GR-36 Incremental–full equivalence and ingestion integrity (wording updated to `TIMESTAMP_SPEC_v1_2.md`).** Every
> derived stream SHALL satisfy advance-incremental(D, I, V, T) ≡ recompute-full(D, I(T), V), byte-identically over
> content hashes. Here I(T) is the set of facts visible at T and V is the version vector.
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

| Authorises | Prohibits | Dependencies | Interactions | Recommendation |
|---|---|---|---|---|
| — | Back-dating; silent history rewrites; arrival-order resolution | The Phase 1 implementation (done; 57 tests) | Extends GR-04, GR-29; S-2 | **Ratify** (the D-1 … D-4 precondition from the earlier package is now met) |

> **GR-37 No self-tuning on scored outcomes.** No rule, threshold, feature, detector or model parameter SHALL be
> changed using outcomes on which that version is, or will be, evaluated.
>
> Parameter updates are permitted only inside an adaptation rule frozen with the version: prequential, so each update
> uses only data with effective availability earlier than the next issue time. The adaptation rule is the frozen
> artefact. The parameter states it produces are versioned derived records.
>
> Any other change creates a new version (draft → preregistration → synthetic gates → single evaluation on data not
> used to develop it → owner approval → release with the old version preserved → monitoring). Its evaluation uses
> only data after its freeze.

| Authorises | Prohibits | Dependencies | Interactions | Recommendation |
|---|---|---|---|---|
| Frozen adaptive rules (when models exist under GMI-3) | Outcome-driven tuning | GMI-3 (prohibited), so moot for now | GR-12, GR-18, GR-28 (C-3) | **Ratify** |

### B.2 GR-33 as previously drafted (for reference)

The previously drafted GR-33 was a single online error-control procedure across all loop studies, with a quarterly
limit of k studies. The earlier recommendation was "online alpha-spending, total α = 0.05 per year, k = 3".

### B.3 GR-33: explicit mathematical and operational definition (revised)

**Option T: tiered (recommended).**

| Element | Definition |
|---|---|
| Tiers | **Confirmatory:** a FORWARD_INDEPENDENT evaluation, or a never-viewed dataset under GR-14. **Exploratory:** everything else (including all historical runs on explored data) |
| Annual budget | **A_y = 0.05** family-wise per calendar year y, **confirmatory studies only** |
| Quarterly allocation | Base pool q = A_y / 4 = 0.0125 at the start of each quarter |
| Unused alpha | Rolls forward to the next quarter **within the same year only**: pool_k = q + unused_{k−1}. Unused alpha expires at year end. Hence Σ_k spent_k ≤ A_y |
| Study allocation | At most k_max = 3 confirmatory studies per quarter. Each receives α_s = pool_k / 3, **fixed at registration (before data)**. A study never takes another study's α_s |
| Within a study | Holm across the study's m primaries at level α_s |
| Error bound | Union bound across studies: P(any false confirmatory claim in year y) ≤ Σ α_s ≤ 0.05 |
| Families | The budget is programme-level. Family labels (MECH-OPT, FLOW-SETTLE …) remain for reporting and the K count, but **own no alpha**. **No cross-family borrowing**, because allocation is per study |
| Cancellation | Before any outcome data are read: α_s returns to the pool. After outcome data are accessed: α_s counts as **spent** (prevents peek-and-cancel) |
| Amendments and repeats | Amended before data access: same study, same α_s. Amended after data access: a **new study** with a new α_s, and the original result stays on record. A re-test of a rejected mechanism needs a new rationale and fresh data (GR-21) and a new α_s |
| Exploratory tier | Registered in the ledger (family, K count). Reports estimates, CIs and **unadjusted p-values labelled "exploratory, unadjusted"**. **No significance or edge claim.** Not rate-limited by k_max, but still subject to GR-21 repackaging checks |
| Legacy | Applies prospectively from ratification. Existing registry verdicts and Bonferroni-K practice are untouched |

**Option S: strict, as earlier recommended.**
* The same budget arithmetic, but applied to **all** studies, exploratory included.
* Consequence: OIMSI-E1 (2 co-primaries) would test at α_s = 0.0125 / 3 ≈ 0.0042, so its first Holm step is at
  ≈ 0.0021 (z = 3.07).
* Its MDE rises from ≈ 7.7 pp to ≈ (3.07 + 0.84) / (2.24 + 0.84) × 7.7 ≈ **9.8 pp**, at n_eff = 940.
* Exploratory runs on explored data cannot confirm anything anyway, so this costs power without adding protection
  against false confirmations.

**Option F: online FDR (LORD++ at 0.10).**
* More powerful.
* Controls the false discovery rate, not the family-wise error rate. That is a weaker guarantee than current practice.

**Proposed GR-33 text (Option T):**

> "Confirmatory studies draw from an annual family-wise budget of 0.05, allocated quarterly (0.0125 per quarter, with
> unused alpha rolling forward within the year only). Each of at most three confirmatory studies per quarter receives
> one third of the quarter's pool, fixed at registration. Holm applies within a study. Alpha is spent once outcome
> data are accessed. Exploratory studies are registered with family and K count, and report unadjusted results
> without significance claims."

**Recommendation: ratify Option T** (a revision of the earlier GR-33 draft).

---

## C. Supersession clauses

| Clause | Exact text | Supersedes | Remains in force | Cannot override | Versioning | Conflict with frozen records? |
|---|---|---|---|---|---|---|
| **S-1** | "In GR-03, the mandatory label 'REPLAY vs FORWARD' is replaced by the GR-31 evidence mode. All other GR-03 requirements are unchanged." | **Only** the label clause of GR-03 in `research/mission/AURUM_GOVERNANCE_REQUIREMENTS.md` (ratified; not edited) | GR-03's hash-chaining, pre-interval append and immutability requirements | Frozen research records and their existing labels (S-1 is prospective; no retro-labelling); R5 / GMI-3; GR-28 | Any later change is a new addendum version (v2 …) with its own clauses. Ratified documents are never edited | **None.** Past records keep their labels; S-1 applies to records created after ratification |
| **S-2** | "The GMIS acceptance checklist (§5) is extended, by this addendum and without editing that document, with item 8: 'GR-36 test suites pass for every new or changed derived stream.'" | Nothing. It **extends** the §5 checklist | Checklist items 1–7 | Freeze records; existing milestone acceptances (prospective only) | As S-1 | **None** |

**Recommendation: approve both.**

---

## D. C-1 … C-6

| # | Exact resolution language | Consequence | Dependency | Recommendation |
|---|---|---|---|---|
| C-1 | "Anchoring requires a separate authorisation; until then no record is FORWARD_INDEPENDENT." | No forward-independent evidence can exist yet | Forward operation, hosting, feed | **Accept; defer the authorisation** |
| C-2 | "Family-wise control within a study; the GR-33 budget across studies; the rate limit counts studies." Option T makes this explicit | Defines the multiplicity layering | GR-33 choice | **Accept (with Option T)** |
| C-3 | "The adaptation rule is the frozen artefact; parameter states are versioned derived records." | Allows frozen adaptive models later | GMI-3 | **Accept** |
| C-4 | "The ratified checklist is not edited; S-2 adds item 8." | Preserves GR-28 | S-2 | **Accept** |
| C-5 | "S-1 replaces only the GR-03 label clause, explicitly." | No silent override | S-1 | **Accept** |
| C-6 | "Ratification authorises no implementation and does not lift GMI-3 (P-1)." | GMI-3 remains prohibited | — | **Confirm** |

---

## E. Source access S1 … S8 (no access is authorised by this review)

| # | Source | Intended information | Purpose | Historical coverage [status] | Licensing | Limitations | Cost | Protected-period risk | Recommended status |
|---|---|---|---|---|---|---|---|---|---|
| S1 | US Treasury Fiscal Data: Treasury Securities Auctions Data | Announcement, auction, issue and maturity dates; offering, accepted and SOMA amounts | EID6-E1 dose; field verification | Reported from 1979 [unverified] | US open data [unverified wording] | Field names unverified; FIMA not separable; time of day absent | Free | The dataset spans 2022+. **Requests must filter server-side to ≤ 2021-12-31, and the guard must refuse later records** | **Approve: data dictionary first, then a filtered extract** |
| S2 | FRBNY reference rates | SOFR, EFFR, OBFR, TGCR, BGCR (+ percentiles) | EID H3 | SOFR from 2018-04 [unverified]; EFFR (current method) from 2016-03 | NY Fed Terms of Use | Few stress events before 2022 | Free | Filter ≤ 2021 | Defer (H3 not prioritised) |
| S3 | FRED / ALFRED (free key) | DCPF3M, DTB3; vintages of CPI, payrolls, unemployment | EID H5; ACI-5 | Series-dependent | FRED API Terms | Rate-limited | Free (key) | **ALFRED vintages after 2021 contain revised values of old data, which is information from the protected period.** Requests must set realtime_end ≤ 2021-12-31 | Defer; approve together with ACI-5, with the vintage restriction |
| S4 | Federal Reserve Board | H.4.1 swap lines; FOMC calendar; QE announcement dates | EID6 V2-5 QE windows; OIMSI-E1 event flags; ACI-5 | Decades [unverified] | Public US government | Web pages, not an API | Free | Filter ≤ 2021 | **Approve together with S1** |
| S5 | GDELT Project | Events (15-min) | ACI-9 news | GDELT 2.0 from about 2015 [unverified] | Unrestricted; attribution required | Huge volume; noisy | Free (not BigQuery) | Filter ≤ 2021 | Defer |
| S6 | IMF PortWatch | Chokepoint transits | EID H10 | About 2019 onward [unverified] | IMF terms [unverified] | Few pre-2022 events; multi-day lag | Free | **Most events are in 2022+, which is forward-only** | Defer |
| S7 | GPSJam (ADS-B Exchange-derived) | GNSS interference maps | EID H8 | From about 2022-02 [unverified] | Unclear; upstream restrictive | Daily aggregates | Unknown | **Entirely in the protected period** | **Do not approve** |
| S8 | ENTSO-E Transparency (free token) | Imbalance prices and volumes | EID H7 | About 2015 onward [unverified] | ENTSO-E terms [unverified] | Weak mechanism for targets | Free (token) | Filter ≤ 2021 | Defer |

**Irreversibility note.** Viewing data is irreversible for exposure purposes. Each access must be recorded in the
exposure ledger (GR-14). Accidental retrieval of 2022+ records would contaminate the protected period, which is why
filters and guards are mandatory conditions of any approval.

---

## F. Other open decisions

| ID | Decision | Recommendation |
|---|---|---|
| E-1 | Adopt OIMSI-E1 v0.3 (`research/oimsi/e1/OIMSI_E1_DESIGN_SPEC_v0_3.md`) and authorise preregistration drafting (no data) | Adopt; draft the prereg |
| E-2 | OIMSI-E1 data: definitions purchase ($79.33 quoted), then snapshot-quote quotes | Defer until the prereg is frozen |
| F-1 | Adopt the EID6-E1 clarification v2 amendments V2-1 … V2-8 | Adopt |
| F-2 | EID6-E1 freeze conditions: S1 / S4 verification; dataset confirmation; execution authorisation | Decide after S1 / S4 |
| X-1 | GMI-3 | Remains prohibited. No request |
