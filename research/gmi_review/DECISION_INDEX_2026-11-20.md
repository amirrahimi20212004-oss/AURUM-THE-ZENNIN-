# Decision Index (companion to `OUTSTANDING_DECISIONS_2026-11-20.md`)

**Nothing here is decided.** Each "Recommendation" is **Aurum's recommendation only, not an approved decision**.
Exact wording is in the source documents cited.

## SUI-2 (source: `research/mbil/sui2_audit/SUI2_B1_B4_DECISION_BRIEF.md`)

### B1 — "E3: imputation at the start of a bar can inflate ρ and r. The P §2 premise is false."

| Alternative | Consequence |
|---|---|
| a. Premise erratum only | No rule change; E3 evidence accepted |
| b. Leading-in-bar imputation → all raw values insufficient and no triggers | Removes E3; small evidence loss; new SYN2-12 expectations |
| c. Such bars invalid | More CENSORED_DATA |
| d. SUI-2 bar builder | The most invasive; a new loader version |
| e. Full symmetry | The largest evidence loss |

* **Dependencies:** SUI-2 v1.1; SYN2-12. Not ACI / OIMSI / EID.
* **Recommendation: b.**

### B2 — "Invalid bars in the confirmation sequence and in the evaluation count."

| Alternative | Consequence |
|---|---|
| a. raw = insufficient_data, counted in clock time | Matches SUI-1 and DV. No change to stochastic derivations |
| b. Skip | Windows stretch; diverges from SUI-1 |
| c. Hybrid | A new semantics to test |

Each needs a decision-on-invalid-bar rule.

* **Dependencies:** SUI-2 v1.1; SYN2-12.
* **Recommendation: a**, with "decide from cv_{t₁+C} as computed; insufficient → CENSORED_DATA".

### B3 — "N→E post-confirmation return to neutral: one record, two categories."

| Alternative | Consequence |
|---|---|
| a. REVERTED only | Consistent with the terminal table (N→E → neutral = FAILED_REVERTED) |
| b. NORMALISED only | — |
| c. Both, with an exception | Weakens "never combined" |
| d. A new event | Adds vocabulary |

* **Dependencies:** a DV update; SYN2-14.
* **Recommendation: a.**

### B4 — "n_gate for per-session null rates (sessions vs replicates)."

| Alternative | Consequence |
|---|---|
| a. Sessions | Strict; ignores within-replicate dependence |
| b. Replicates | Loose (about 2× tolerance) |
| c. Empirical replicate-level SE | Statistically correct; a rule change (v1.1) |

* **Dependencies:** the SUI-2 gate run only.
* **Recommendation: c.**

## Governance (source: `GMI_GOVERNANCE_ADDENDUM_v1_DRAFT.md`; final wording in `OUTSTANDING_DECISIONS_2026-11-20.md` §B)

| ID | Decision | Alternatives | Consequences | Dependencies | Recommendation |
|---|---|---|---|---|---|
| G-0 | Ratify the addendum (P-0, P-1, GR-31 … GR-37 as revised) | Ratify / ratify in part / defer | Ratify: rules bind future work. Existing rules prevail where not superseded. No implementation authorised | ACI defects D-1 … D-4 affect GR-36 compliance | **Ratify GR-31, 32, 34, 35, 37 now. Ratify GR-36 together with authorisation to fix D-1 … D-4.** GR-33 once its parameters are chosen |
| S-1 | GR-03 label clause replaced by GR-31 modes | Approve / reject | Reject: GR-03 keeps two labels and GR-31 applies alongside | G-0 | **Approve** |
| S-2 | Checklist item 8 (GR-36 tests) added by addendum | Approve / reject | Reject: GR-36 has no checklist enforcement | G-0; D-1 … D-4 | **Approve, after D-1 … D-4 fixes** |
| C-1 | Anchoring (outward-facing) | Authorise now / defer | Defer: no FORWARD_INDEPENDENT records | Forward operation (not authorised) | **Defer until forward operation is authorised** |
| C-2 / GR-33 parameters | Online procedure, level, k | LORD-type FDR; alpha-investing; online alpha-spending (FWER) | FDR is more permissive; FWER is consistent with current Bonferroni-K / Holm practice | G-0 | **Online alpha-spending at total α = 0.05 per year; k = 3 studies per quarter** |
| C-3 | Adaptive parameter states are derived records | Accept / reject | Reject: adaptive models effectively prohibited | GMI-3 (moot until then) | **Accept** |
| C-4 | No edit to the ratified checklist; use S-2 | Accept / edit the document | Editing would violate GR-28 | — | **Accept** |
| C-5 | Explicit S-1 | As S-1 | — | — | **Approve** |
| C-6 | GMI-3 remains prohibited (P-1) | Confirm | — | — | **Confirm** |

## Data-source access (source: `AR8_SOURCE_ACCESS_SHEETS.md`)

| ID | Source | Consequence of approval | Dependencies | Recommendation |
|---|---|---|---|---|
| S1 | Fiscal Data Treasury auctions | Field verification (U-1 … U-5); EID6-E1 can move toward freeze | EID6-E1 | **Approve, metadata / dictionary first** |
| S2 | NY Fed reference rates | EID H3 data audit | — | Defer until EID H3 is prioritised |
| S3 | FRED / ALFRED (free key) | EID H5; ACI-5 macro vintages | Credential via the secure form | Defer; approve together with ACI-5 |
| S4 | Federal Reserve Board (H.4.1, FOMC calendar) | QE-window dates (EID6 A-2); calendars for OIMSI-E1 / EID | — | **Approve together with S1** (needed for A-2) |
| S5 | GDELT | ACI-9 | Hosting for forward | Defer |
| S6 | IMF PortWatch | EID H10 (mostly forward) | — | Defer |
| S7 | GPSJam | EID H8; licence unclear; data 2022+ only | — | **Do not approve** |
| S8 | ENTSO-E (token) | EID H7 (low priority) | — | Defer |

## Study progression

| ID | Decision | Alternatives | Consequences | Dependencies | Recommendation |
|---|---|---|---|---|---|
| E-1 | OIMSI-E1 v0.2 (adopt the review resolutions) and authorise preregistration drafting | Adopt / modify / defer | Adopt: a full prereg can be drafted with no data | `OIMSI_E1_DESIGN_REVIEW.md` | **Adopt; draft the prereg; no purchase yet** |
| E-2 | OIMSI-E1 data: definitions purchase ($79.33 quoted) and snapshot quotes | Authorise / defer | Enables the near-money subset quote | E-1, GR-15 | **Defer until the prereg is frozen** |
| F-1 | EID6-E1 amendments A-1 (announcement-day channel) and A-2 (QE exclusion; per-day assertion) | Adopt / reject | Adopt: separates the information and flow channels; controls the M_d bias | S1, S4 | **Adopt** |
| F-2 | EID6-E1 freeze conditions: S1 verification; confirm held NQ 2010–2016 and 2017–2021; execution authorisation | Each separately | — | F-1 | **Confirm the datasets once S1 verification is complete** |
| A-1 | Authorise fixing ACI defects D-1 … D-4 (`research/aci/TIMESTAMP_AUDIT.md`) | Authorise / document-only (C1–C3 as preconditions) / defer | Fix: GR-36 claims become true for live use. Document-only: limits stay as preconditions | G-0 (GR-36) | **Authorise the fixes (£0, code and tests only)** |
| X-1 | GMI-3 | Remains prohibited | — | — | No change requested |
