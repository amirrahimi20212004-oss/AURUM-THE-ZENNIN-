# Outstanding Owner Decisions (2026-11-20)

**Nothing here is decided. No option is pre-selected.** Detailed sources:
* `research/mbil/sui2_audit/SUI2_B1_B4_DECISION_BRIEF.md`
* `research/mission/GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md`
* `research/aci/TIMESTAMP_SPEC.md`
* `research/gmi_review/AR8_SOURCE_ACCESS_SHEETS.md`

## A. SUI-2 v1.0 decisions B1–B4

| ID | Exact open item (audit `655cd15`) | Alternatives |
|---|---|---|
| **B1** | "E3: imputation at the start of a bar can inflate ρ and r. The P §2 premise is false." P §2 line 40: "Flat-filled minutes can only shrink a bar's range and its return magnitude." | **a** premise erratum only (rules unchanged)<br>**b** leading-in-bar imputation makes all raw values insufficient and blocks triggers<br>**c** such bars are invalid<br>**d** a SUI-2 bar builder with O from the first observed minute<br>**e** every imputation-touched window insufficient for every value |
| **B2** | "Invalid bars in the confirmation sequence and in the evaluation count." P §2 line 29 ("no … confirmation step") vs §3 lines 75–77 | **a** invalid bar = raw insufficient_data, counted in t₁ + C<br>**b** skip: no raw; persistence across the gap; not counted<br>**c** hybrid: no raw; confirmed carried; counted<br>Each needs a rule for a decision evaluation that falls on an invalid bar |
| **B3** | "N→E post-confirmation return to neutral: one record, two categories." P §4.3 lines 160–175 | **a** REVERTED only<br>**b** NORMALISED only<br>**c** both, with a documented exception to "never combined" and a single count in metrics<br>**d** a new distinct N→E event |
| **B4** | "n_gate for per-session null rates (sessions vs replicates)." SS §1 / SYN2-9 | **a** sessions (8,000 / 40,000; stricter)<br>**b** replicates (200 / 1,000; looser)<br>**c** empirical replicate-level SE (a rule change; v1.1) |

**Any change → SUI-2 v1.1** with its own freeze record. ACI, OIMSI and EID use session-level states meanwhile.

## B. GR-31 … GR-37: final proposed wording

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
> studies per quarter applies in addition, with k fixed at ratification.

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

> **GR-36 Incremental–full equivalence (revised per `TIMESTAMP_SPEC.md` v1.1).** Every derived stream SHALL satisfy
> advance-incremental(D, I, V, T) ≡ recompute-full(D, I(T), V), byte-identically over content hashes. Here I(T) is
> every fact with effective_available_at ≤ T, and V is the version vector.
>
> Each fact keeps source_event_time and source_available_time unmodified. received_at and effective_available_at are
> set once at ingestion:
> * effective_available_at = max(source_available_time, received_at);
> * if that value is at or behind the processed frontier, it is set to the frontier plus one tick and marked
>   LATE_AFTER_FRONTIER.
>
> No fact is ever back-dated. Reprocessing uses the stored times.
>
> The test families INV-1 … INV-9 and the timestamp-integrity tests SHALL pass in CI before any other engine consumes
> the stream. A failure blocks the stream.

> **GR-37 No self-tuning on scored outcomes.** No rule, threshold, feature, detector or model parameter SHALL be
> changed using outcomes on which that version is, or will be, evaluated.
>
> Parameter updates are permitted only inside an adaptation rule frozen with the version: prequential, so each update
> uses only data with effective availability earlier than the next issue time. The adaptation rule is the frozen
> artefact. The parameter states it produces are versioned derived records, not edits of a frozen artefact.
>
> Any other change creates a new version (draft → preregistration → synthetic gates → single evaluation on data not
> used to develop it → owner approval → release with the old version preserved → monitoring). Its evaluation uses
> only data after its freeze.

**Change from the v1 draft (`619f951`):**
* GR-36's live-availability sentence is replaced: the old version let a fact keep source availability when received
  within the lateness window, which allowed use before receipt.
* "available_time" is read as "effective availability" in GR-36 and GR-37.

The precedence clauses P-0 / P-1 are unchanged: **existing rules prevail where no supersession clause is approved;
ratification authorises no implementation and does not lift GMI-3.**

## C. Resolutions C-1 … C-6 (proposed)

| # | Conflict | Proposed resolution | Choice needed |
|---|---|---|---|
| C-1 | GR-31(ii) needs outward-facing anchoring | Separate authorisation. Until then no FORWARD_INDEPENDENT records exist | Whether, when, where |
| C-2 | GR-33 vs GR-19; rate limit vs multi-primary studies | Family-wise within a study; online procedure across studies; the rate limit counts studies | Procedure, level, k |
| C-3 | GR-37 vs GR-28 (frozen artefacts) | The adaptation rule is frozen; parameter states are derived records | Accept or reject |
| C-4 | GR-36 vs the ratified acceptance checklist | No edit; added by clause S-2 | S-2 |
| C-5 | GR-31 vs the GR-03 label clause | Explicit clause S-1 | S-1 |
| C-6 | GMI-3 prohibited | P-1; prediction records only "when separately authorised" | Confirmation |

## D. Supersession clauses (each approved individually)

> **S-1.** "In GR-03, the mandatory label 'REPLAY vs FORWARD' is replaced by the GR-31 evidence mode. All other GR-03
> requirements are unchanged."

> **S-2.** "The GMIS acceptance checklist (`AURUM_GOVERNANCE_REQUIREMENTS.md` §5) is extended, by this addendum and
> without editing that document, with item 8: 'GR-36 test families INV-1 … INV-9 and the timestamp-integrity tests
> pass for every new or changed derived stream.'"

## E. AR-8 source-by-source access requests

**None accessed.** [UNVERIFIED] items must be confirmed on the provider's own pages after approval.

| # | Provider | Exact data | Access / host | Terms | Credentials | Cost / limits | Needed by |
|---|---|---|---|---|---|---|---|
| S1 | US Treasury Fiscal Data | Treasury Securities Auctions Data, auction dates 2009-01 … 2021-12; fields per `EID6_E1_CLARIFICATION.md` §2 | REST, `api.fiscaldata.treasury.gov` | US open data [UNVERIFIED wording] | None [UNVERIFIED] | Free | **EID6-E1** |
| S2 | Federal Reserve Bank of New York | SOFR (+ 1st / 99th pct), EFFR, OBFR, TGCR, BGCR, 2016-03 … 2021-12 | Markets Data API, `markets.newyorkfed.org` | NY Fed Terms of Use with rate disclaimers | Unknown | Free | EID H3 |
| S3 | St. Louis Fed FRED / ALFRED | DCPF3M, DTB3 + vintage dates; CPIAUCSL, PAYEMS, UNRATE vintages, 2010–2021 | REST, `api.stlouisfed.org` | FRED API Terms of Use | **Free key** | Free; rate-limited (≈ 120 / min reported, [UNVERIFIED]) | EID H5; ACI-5 |
| S4 | Federal Reserve Board | H.4.1 liquidity-swap amounts; FOMC calendar 2010–2021 | HTTPS, `www.federalreserve.gov` | Public US government information [UNVERIFIED] | None | Free | EID H5; ACI-5 |
| S5 | GDELT Project | GDELT 2.0 Events (15-min), filtered at ingest, ≤ 2021-12-31 | HTTPS files, `data.gdeltproject.org` (not BigQuery) | Unrestricted use; attribution and link required | None | Free; large volume | ACI-9 |
| S6 | IMF PortWatch | Daily chokepoint transits and volume estimates, ≈ 2019 … 2021-12 | ArcGIS REST, `portwatch.imf.org` / `services9.arcgis.com` | IMF-specific terms [UNVERIFIED] | None known | Free; 1,000 records per call; multi-day lag | EID H10 |
| S7 | GPSJam (from ADS-B Exchange data) | Daily interference maps | `gpsjam.org` | No licence found; the ADS-B Exchange policy restricts commercial use and redistribution | None | Unknown | EID H8. **History is 2022+ (protected) → forward-only** |
| S8 | ENTSO-E Transparency Platform | Imbalance prices and volumes, 2015–2021 | REST, `web-api.tp.entsoe.eu` | ENTSO-E terms [UNVERIFIED] | **Free token** | Free | EID H7 |

## F. Other items awaiting authorisation (listed, not requested by default)

* **OIMSI-E1** (`research/oimsi/e1/OIMSI_E1_DESIGN_PROPOSAL.md`): preregistration, then a definitions purchase
  ($79.33 quoted for NQ + ES), then snapshot-quote quotes. Each step separately.
* **EID6-E1**: freeze conditions 1–3 (`EID6_E1_CLARIFICATION.md` §6); proposed amendments A-1 / A-2.
* **GMI-3**: remains prohibited. No request is made here.
