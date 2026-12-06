# OMNIS v3 — Independent Review Response

| Field | Value |
|---|---|
| Date | 2026-12-06 |
| Subject | `review/omnis/v3/` on branch `claude/omnis-v3-document-handover` (commit `c24f691`) |
| Status | **Review only.** Approves nothing, edits nothing, decides nothing. Scratchpad only; not published. |
| Boundary kept | No repository file modified; no commit, push, merge or branch. No market-data rows or forecast-file contents read. No code, test, model or study run. No external access. Read: governance documents, source code, git metadata, directory listings. |
| **Independence limitation** | This review was written by the same agent that drafted v3. It is an adversarial self-review, **not** an independent review in authorship. Its findings should be checked by a separate reviewer. |

**Labels.**

| Label | Meaning |
|---|---|
| **VF** | Verified fact: checked in the repository on 2026-12-06 (path and line given) |
| **PR** | Previously reported in a repository document; the underlying claim was not re-derived |
| **RSN** | Reasoning by this review, not repository evidence |
| **REC** | Recommendation |
| **UNVERIFIED** | Cannot be established within this boundary |

Paths are relative to `research/` unless they start with `review/` or name the repository root.

---

## 1. Executive verdict

**1. The first tranche is safe in boundary terms. v3 is not scientifically coherent on the forward path.**

None of 1.1, 1.3, 1.4, 1.7 or 1.8, as worded, can produce data access, implementation, research execution or a commit. However, v3 Part 4 treats the frozen MMF T2/T3 models as the forward candidate. It also recommends option (a), shifting the target window, at `review/omnis/v3/AURUM_OMNIS_GOVERNANCE_DECISION_PACKAGE.md` l.342. **This review finds that recommendation unsupported.**

**2. No option in v3 §4.6 lets the existing MMF T2/T3 models produce valid FORWARD evidence for their original prediction task.** Two independent obstacles exist; v3 identified only the first.
- **(i) Timing.** For every MMF target, the forecast origin equals the target-interval start (`forecasting/mmf_spec.py` l.10–15; VF). GR-03 requires `issued_time` ≤ interval start (`mission/AURUM_GOVERNANCE_REQUIREMENTS.md` l.25; VF). A real forecast cannot be issued at its origin instant.
- **(ii) No frozen fitted model exists (new finding).**
  - MMF is a walk-forward *procedure*: parameters are refit every month on all earlier completed rows (`forecasting/mmf_models.py` l.9–11; `MIN_TRAIN` 378 at l.29; VF).
  - No fitted parameters are stored. The output directory holds only `forecasts_T1..T4.csv`, `mmf_results.json` and `panel.csv`, and `run_mmf.py` writes only the panel and forecasts (l.50–52) (VF: listing and code search).
  - Any forward use therefore needs a re-estimation on historical data. Either 2010–2016 (model execution on historical data) or recent data (2022+ access) is barred by R5 (`mission/GMI_RATIFICATION_RECORD.md` l.17).

**3. Excluding MMF from the forward programme, option (c), is the more defensible choice (REC).** A future forward candidate would need two properties: an origin strictly earlier than its target start by a preregistered margin, and parameters persisted and hashed at freeze. That makes it a new forecasting model or specification, which R5 bars without separate authorisation.

**4. Forward recording itself needs an R5 amendment** (hidden dependency, not stated in v3). Any 2027 recording is "2022+ access" under R5 l.17. Feature warm-up also needs prior-session history: 20 sessions for `rv20` and `relvol30` (`forecasting/mmf_spec.py` l.20–24) and 252 rows for the long-memory series (`WIN_HIST`, `mmf_models.py` l.29) (VF).

**5. Stale statements and an authority-location problem.**
- Five statements in the committed v3 documents became false or misleading once they were committed (§4).
- More significant: **the ratified GMIS documents are not on `main`**. They exist only on `claude/wonderful-gauss-o1nb5r` and the review branch (VF, §4.1). "Canonical mission repository" is therefore undefined at present.

**6. Evidence grades.** The two E4 definitions cannot share one label (§5). The E3 classification is not changed by this review.

---

## 2. Forward-validation scientific assessment

### 2.1 Verified facts

| # | Fact | Evidence | Label |
|---|---|---|---|
| F1 | T2: origin B = 10:00 on day d; interval 10:00 → 16:00 | `forecasting/mmf_spec.py` l.11, l.13 | VF |
| F2 | T3: origin B = 10:00; interval 10:00 → 16:00 (log range of bars 10:00–15:59) | same, l.11, l.14 | VF |
| F3 | T1: origin A = 16:00 on d−1; interval starts 16:00 on d−1. T4: origin 10:00, interval starts 10:00 | same, l.10, l.12, l.15 | VF |
| F4 | The historical test asserts origin ≤ interval start, so equality is accepted in simulation | `joint/tests/test_joint.py` l.148 (`assert o <= a`) | VF |
| F5 | Origin-B features include `or_width` and `relvol30`, known at 10:00 from the 09:30–09:59 window | `forecasting/mmf_spec.py` l.23–24 | VF |
| F6 | Monthly refit on all rows whose target ended before the refit; parameters fixed until the next refit | `forecasting/mmf_models.py` l.9–11 | VF |
| F7 | `MIN_TRAIN, WIN_HIST, WIN_MIN = 378, 252, 126` | same, l.29 | VF |
| F8 | No fitted-parameter artefact is stored | `forecasting/out_2010_2016/` holds 6 files; `run_mmf.py` l.50–52 writes panel and forecasts; no parameter-saving code found in `run_mmf.py` or `mmf_models.py` | VF (absence by search) |
| F9 | MMF's gain is "opening information plus a regression map"; gains concentrated in large-surprise sessions | `forecasting/audit/MMF_AUDIT.md` l.31–32 | PR |
| F10 | GR-03: hashed and appended before the target interval starts; `issued_time` ≤ interval start | `mission/AURUM_GOVERNANCE_REQUIREMENTS.md` l.25 | VF |

**Consequence of F1–F4 + F10 (RSN).** Every MMF target was designed with zero lag between information cutoff and target start. That is valid in a simulation where computation is instantaneous. It is unattainable in real time, where data arrival, computation, append and anchoring all take positive time.

### 2.2 Assessment of each option

| Criterion | (a) Shift target to 10:00+Δ → 16:00 | (b) Shift input cutoff to 10:00−Δ | (c) Exclude MMF | (d) *Omitted from v3:* keep inputs and target; issue just after 10:00; deterministic re-computation check |
|---|---|---|---|---|
| 1. GR-03 compliance | Yes, if anchoring finishes before 10:00+Δ | Yes, if anchoring finishes before 10:00 | N/A | **No.** Needs a change to ratified GR-03, possible only through a new owner ratification |
| 2. Inputs unchanged | Yes | **No.** `or_width` and `relvol30` are 30-minute-window features (F5); a shorter window is a different feature | N/A | Yes |
| 3. Target unchanged | **No.** Different interval: a different RV sum (T2) and a non-additive range (T3) | Yes | N/A | Yes |
| 4. Frozen model applicable | **No evidence that it is.** Trained to predict 10:00–16:00, not 10:00+Δ–16:00. A rescaling factor would be a new parameter, estimable only from historical data (barred). And there are no stored parameters to apply (F8). | **No.** Coefficients were fitted on 30-minute features; new inputs mean a new model (R5 bars new forecasting models) | — | Specification yes; fitted parameters do not exist (F8) |
| 5. Meaningful forward evidence for the original MMF task | **No.** It would test a derived, mis-specified forecast (RSN, §2.3) | **No.** It would test a different model | No MMF evidence; avoids a misleading claim | Potentially, but only after a GR-03 change and with parameters re-estimated (barred) |
| 6. New ID, specification or authorisation | New study ID, new target definition, new preregistration; parameter re-estimation needs its own R5 authorisation | New model and study ID; R5 authorisation | A future candidate needs a new specification and authorisation | GR-03 ratification change, plus parameter re-estimation authorisation, plus new study ID |

### 2.3 Why option (a) is not equivalent to the original target (RSN)

1. **T2 is a sum of 72 five-minute squared returns from 10:00 to 16:00** (`forecasting/audit/MMF_AUDIT.md` l.25, PR). Dropping the first Δ minutes removes a non-constant, session-varying share of the total. The size and variability of that share cannot be measured without historical intraday data, so it is **UNVERIFIED**.
2. **T3 is a range.** The range is not additive. Whenever the session extreme falls in the first Δ minutes, the shifted range is strictly smaller, by an amount unrelated to the rest of the session.
3. **MMF's gain comes from opening information** (F9). It is plausible, though **UNVERIFIED**, that this information is most predictive of volatility immediately after 10:00. That is exactly the part option (a) removes. The validated gain may therefore not carry over at all.
4. **The loss function is scale-sensitive.** QLIKE = y/f − ln(y/f) − 1 (`MMF_AUDIT.md` l.28, PR). If the target shrinks by a session-varying factor while forecasts stay the same, the loss differentials between models change non-monotonically. **Model rankings, including M4 vs M3, could reverse** without any change in model quality.
5. **Any correction** (rescaling, recalibration) is a new parameter estimated from data, i.e. a new model under R5.

**Conclusion (RSN).** Under (a), forward results would measure a mis-specified variant of MMF on a different target. A success could not be attributed to the validated MMF claim. A failure could not be distinguished from the mis-specification. **v3's REC (a) should not be relied on.**

### 2.4 Whether option (d) rescues MMF (RSN)

Option (d) is identified for completeness, **not recommended**.

| For | Against |
|---|---|
| If the forecast is a deterministic function of logged pre-10:00 inputs and frozen parameters, a verifier can recompute it. That shows no post-10:00 information was used. | It still requires a ratified change to GR-03 |
| The fixed schedule with MISSED records makes selective omission detectable | The input snapshot must itself be trustworthy |
| | The parameter problem (F8) remains |

### 2.5 Is exclusion more defensible? (REC)

Yes. With (c):
- MMF stays what the evidence supports: E3, retrospective, frozen, with an independent-period replication (registry `two_model/EXPERIMENT_REGISTRY.csv` l.85, PR).
- No forward result is attached to it.

A future forward candidate would need, at design stage:
1. an origin strictly earlier than target start by a preregistered margin covering data latency, computation, append and anchoring;
2. parameters fitted once, persisted and hashed at freeze, or a refit rule whose training data the owner has authorised;
3. its own study ID, specification and R5 authorisation.

Such a candidate is a new forecasting model; R5 currently bars it. The F1 protocol (record fields, anchoring, failure handling, qualification) can be kept **model-agnostic**, so the protocol work is not wasted.

### 2.6 Additional forward dependencies missing from v3 (VF/RSN)

- **R5 "any 2022+ access"** (l.17) covers all forward data. F5 recording, and any warm-up history, needs an explicit R5 amendment. v3 lists R5 as a rule in force for OD-3 but never states that F5 requires an amendment.
- **Warm-up history:** at least 20 prior sessions for `rv20` and `relvol30` (`forecasting/mmf_spec.py` l.20–24); 252 for the long-memory series (`mmf_models.py` l.29). Any source approval (F3) must cover historical bars, which is a separate R5 question.
- **Parameter source:** none exists (F8). It is a prerequisite for any MMF forward use, and v3 does not mention it.

---

## 3. First-tranche permission assessment

### 3.1 Summary

| ID | Genuinely enables | Does not enable | Hidden dependencies | Ambiguities | REC |
|---|---|---|---|---|---|
| **1.1** | A written record of the owner's OD-1 ruling | Ratification, adoption, any R5 change | Owner must first answer Q-1 | "Record … in the scratchpad" (`…DECISION_PACKAGE.md` l.423): the scratchpad can be cleared, so a decision record there is not durable. The record's status text must use the three-state wording in §4.2. | **Approve if the owner chooses A**, after naming a durable location for the record (a separate decision; a repository write needs its own permission) |
| **1.3** | An approved design standard for forward records | Source access, code, recording; settling Q-4 | Model-agnostic parts are sound. §4.6 REC (a) and the MMF framing (`…DECISION_PACKAGE.md` l.281, l.342) are **not** (§2). Also depends on R5 2022+ (§2.6). | "Approve as the standard" could be read as endorsing MMF as candidate and option (a). "Preregistered margin" and "party without write access" are undefined. | **Narrow:** approve §4.2–4.5 (record fields, anchoring sequence, failure handling, qualification criteria) as a model-agnostic standard. Explicitly exclude §4.6's REC and any MMF designation. **Or defer.** |
| **1.4** | Source sheets compiled from repository content and owner input | Any network access or source contact | Without a forward candidate model (§2.5), the sheet requirements (instrument, bars, history depth) are undefined. The repository holds no £0 intraday candidate: LSE barred (`gmi_review/WS_B_OIMSI_DESIGN.md` l.315); the MMF source was purchased (registry l.85). | A no-network sheet cannot verify terms or costs, so its output would be largely "UNVERIFIED" | **Defer** until Q-4 / the forward candidate is decided. Alternative: narrow to an inventory of sources already named in the repository with their recorded status, and no recommendation. |
| **1.7** | A prose specification and preregistration for a later T2/T3 replay | Extraction, hashing, reading the CSVs, ledger code, any R5 amendment | Needs 1.8's output; 4.1 still needs Q-2. R5 bars "prediction-ledger development" (l.17). Whether a design specification counts as "development" is **not settled**. | "Acceptance tests" could be read as test code; they must be prose criteria only. | **Approve narrowed**: prose only, no code or test files. The owner states that a design spec is not "ledger development" under R5. **Or defer** if the owner reads R5 otherwise. |
| **1.8** | A column-role dictionary for T2/T3 with per-column evidence | Data rows, metrics, hashing, modification | Q-3 | See §3.2 | **Approve narrowed to code and documentation only**; answer Q-3 "no" for now (§3.2) |

### 3.2 Permission 1.8 and Q-3 in detail

**Can header-only inspection expand into reading data rows (RSN)?**

- At the operating-system level, any read of the first line loads a disk block into memory, and that block usually contains data rows. "Header-only" therefore means **displayed or used**, not physically untouched. This is an inherent limit of any tool.
- Some tools parse more than one line. A pandas read with a row limit may infer types from data. A spreadsheet viewer shows rows. An editor opens the whole file.
- A safe procedure needs a single specified command whose output is the first line only. The command and its output byte count are recorded, and **no other tool** is used on the file.
- Even so, a careless operator could expand the read. Approval therefore cannot rely on wording alone.

**Is header reading needed at all? Code inspection appears sufficient (VF, partial).** The forecast-file columns are assigned explicitly in `forecasting/mmf_models.py` `_block` (from l.188):

| Column(s) | Where assigned | Note |
|---|---|---|
| `refit_day`, `n_train` | l.191 | |
| model columns | assigned in a loop at l.212 | Their names must be resolved from the loop's source dictionary in the same file |
| `M3_d0401` | l.213 | |
| `y` | l.214 | |
| `y_1m` | l.216 | Comment: "descriptive: 1-minute RV target"; apparently T2 only |
| `d_hat` | l.217 | The fitted long-memory parameter `d` |
| index `day` | written by `df.to_csv()` (`run_mmf.py` l.52) | |

On this evidence:
- `y` and `y_1m` are **outcomes**;
- `d_hat`, `refit_day` and `n_train` are **metadata or fitted parameters**, not forecasts. This corrects v2's description of `d_hat` as forecast-side, which v3 left open (`…DECISION_PACKAGE.md` l.257).

That is RSN until 1.8 is done properly.

**REC for Q-3:**
- Answer "no header reading" for now. 1.8 proceeds from code and documentation.
- Any column not established from code is marked UNVERIFIED, and a header read would need a separate, explicit owner request naming the exact command.
- **Disclosure carried from v3:** the T2 header line was already read once during v2 (`…DECISION_PACKAGE.md` l.133).

**1.8 cannot lead to metrics (VF/RSN).** Its outputs are a document only. Metric computation would need reading `y` and the forecasts, which the boundary bars (`…DECISION_PACKAGE.md` §3.5). This boundary is adequate if Q-3 is answered "no".

---

## 4. Governance wording corrections

### 4.1 Three distinct states, and where OMNIS stands (VF)

| State | Meaning | Current position |
|---|---|---|
| **S1 Committed as review documentation** | Files exist in git on a non-canonical branch for review | **True** for the three v3 documents only: `review/omnis/v3/` on `claude/omnis-v3-document-handover`, commit `c24f691`. **Not true** for the OMNIS roadmap Rev 3 or the audit report, which remain uncommitted session files. |
| **S2 Adopted into the canonical mission repository** | Placed beside the GMIS documents as canonical vision documents (permission 1.2) | **Not done.** The handover commit is *not* 1.2. **The "canonical" location is itself undefined:** `main` (`a4cb5b1`) lacks `research/mission/GMI_RATIFICATION_RECORD.md`, `research/mission/AURUM_GOVERNANCE_REQUIREMENTS.md` and `research/forecasting/mmf_spec.py`. Of 8 remote branches, only `claude/wonderful-gauss-o1nb5r` and `claude/omnis-v3-document-handover` contain the ratification record (VF: `git cat-file` per branch). |
| **S3 Ratified as an authority** | An owner ratification record adopts OMNIS content | **Not done.** v3's own entry path requires a GMIS change proposal and a new ratification record (`…DECISION_PACKAGE.md` Part 2). |

### 4.2 Stale or misleading statements in the committed v3 documents, with proposed replacements (REC; no edit made)

| # | Location | Current text (abridged) | Problem | Proposed replacement |
|---|---|---|---|---|
| W-1 | `review/omnis/v3/AURUM_OMNIS_GOVERNANCE_DECISION_PACKAGE.md` l.6 | "Repository unchanged (HEAD `749f37c`; `git status` clean)." | True only at drafting | "At drafting, the repository was unchanged (HEAD `749f37c`, clean). This document was later committed, unmodified, as review documentation in `review/omnis/v3/` on branch `claude/omnis-v3-document-handover` (commit `c24f691`)." |
| W-2 | same, l.72 | "**Not ratified.** Scratchpad files only, never committed" | False for the three v3 documents | "**Not ratified (S3) and not adopted into the canonical mission documents (S2).** The three v3 documents are committed only as review documentation (S1) on a non-canonical branch. The OMNIS roadmap and audit report are not committed." |
| W-3 | same, l.408 | "Never committed or ratified (§1.1)" | Same | "Not ratified and not adopted; committed only as review documentation (§1.1)" |
| W-4 | same, l.415 | "`git status` clean at HEAD `749f37c` (VI)" | Present tense now stale | "No such file was modified in producing v3 (verified at drafting, HEAD `749f37c`). The later review commit `c24f691` added only the three v3 files." |
| W-5 | same, l.423; matrix l.61, l.98 | 1.1 output "in the scratchpad"; "Scratchpad only" | Non-durable location for a decision record | "Output location: as specified by the owner at approval. A repository write requires a separate permission." |
| W-6 | `…AUTHORIZATION_MATRIX.md` l.9 | "Repository state when written: HEAD `749f37c`, working tree clean, **not modified**" | Stale | "Repository state at drafting: HEAD `749f37c`, clean. Later committed as review documentation (commit `c24f691`)." |
| W-7 | `…AUTHORIZATION_MATRIX.md` l.103 (row 1.2) | "Commit OMNIS documents to `research/mission/` as non-ratified vision documents" | Could be read as already partly satisfied by the review commit; "canonical" location undefined | "Adopt OMNIS documents into the canonical mission document location, **once the owner has designated that location** (see §4.1 S2). The review-branch commit `c24f691` is not this permission." |
| W-8 | `…C9_EVIDENCE_GRADE_CORRECTION_PROPOSAL.md` l.18, plus its references to the audit report and roadmap | Cites `AURUM_OMNIS_MASTER_ROADMAP.md` l.418 and `AURUM_OMNIS_AUDIT_2026-12-06.md` l.89 | **Reviewers on GitHub cannot see these files**; the citations cannot be verified from the repository | Add: "The cited roadmap and audit report are uncommitted session documents; their line references are not verifiable from the repository." |
| W-9 | Package Part 4 l.281 and §4.6 REC (l.342) | Frozen MMF models presented as the forward candidate; REC (a) | Scientifically unsupported (§2) | "MMF is not a valid forward candidate under any option in §4.6 without a GR-03 change, a parameter-estimation authorisation and a new study ID. REC (a) is withdrawn pending owner review." |

### 4.3 Hierarchy reconfirmed (VF/RSN)

- **R5 and the GMIS baseline.** No statement in the three v3 documents amends R5 or any ratified document.
  - Package Part 2 sets precedence: ratification records > ratified documents > OMNIS.
  - Part 8 lists R5 as in force.
  - The C-9 file proposes text changes only to non-ratified documents.
- **Authority does not depend on branch location.**
  - GMIS authority derives from the owner's ratification record (`mission/GMI_RATIFICATION_RECORD.md` l.5–6, l.13–17), not from which branch a file sits on (RSN).
  - The absence of that record from `main` is a **provenance and discoverability gap**, not a change of authority.
  - It should be resolved by the owner (critical question CQ-1).
- **No OMNIS proposal overrides GMIS or R5 (VF).** All of v3's REC items are framed as proposals requiring owner action.

---

## 5. Evidence-grade recommendation

### 5.1 The two scales (VF)

| Tier | MBIL-1 (`mbil/MBIL1_ARCHITECTURE_PROPOSAL.md` l.494–501; DESIGN ONLY, l.10) | OMNIS roadmap §9.1 (uncommitted; non-ratified proposal) |
|---|---|---|
| E3 | Validated out of sample, programme-α corrected | Code, data, methodology verified; counted in K |
| E4 | **Mechanism-specific evidence** | **Independently reproduced** (second implementation from the registry alone) |
| E5 | Independent confirmation plus economic value after costs | Robust OOS and independent validation |
| E6 | — | Predictive and economic value |

The six ratified mission documents define no numeric scale. The DIE contract refers to an "evidence tier" gate without one (`mission/AURUM_MISSION_ARCHITECTURE.md` l.86, l.130) (VF).

### 5.2 Can they coexist?

**As separate dimensions, yes. As the same labels, no (RSN).**
- The MBIL scale measures strength and kind of evidence (out of sample → mechanism → independent confirmation with economics).
- The OMNIS E4 criterion measures **implementation independence and reproducibility**. That is orthogonal: a finding can be mechanism-specific without a second implementation, and the reverse.
- Using "E4" for both guarantees misreading. E3 coincides by accident: MMF is E3 under both. E4 and above diverge.

**REC:**
1. **One ordinal evidence scale for gates, owned by GMIS.** Adoption needs a GMIS change proposal and owner ratification. The MBIL scale is the natural starting point because MBIL designs remain GMIS's underlying designs (`mission/GMI_RATIFICATION_RECORD.md` l.14). Whether the MBIL tier table is itself binding is **UNVERIFIED**: it sits in a DESIGN ONLY proposal, and R2 makes binding only corrections C1–C4.
2. **Reproducibility as a separate attribute with a distinct prefix** (for illustration only: "R0 none; R1 same-programme re-derivation of the evaluation layer; R2 independent re-implementation of the models"). Never written as "E4".
3. **OMNIS roadmap terminology:** retire OMNIS's E-numbers, or map them explicitly to the GMIS scale plus the reproducibility attribute.

### 5.3 Consequences

| Area | Consequence |
|---|---|
| MMF classification | Unchanged: **E3**, both scales (registry l.85; Holm across the programme, PR). Under the separate attribute it would read roughly "R1: evaluation layer re-derived by import-independent code within the same programme; models not re-implemented" (`forecasting/audit/MMF_AUDIT.md` l.5, l.7–8, PR). The C-9 proposal's conclusion ("not E4") holds under both definitions. Its text should name which scale it uses. |
| Future research reports | Must name the scale and the attribute separately; must never use an unqualified "E4". |
| GMIS gates | DIE's evidence-tier gate (Mission Architecture l.86, l.130) has **no ratified numeric threshold**. Until GMIS ratifies a scale, no gate can be evaluated, and no decision use may cite a tier. That is consistent with the absence of any decision path today. |
| OMNIS roadmap | Its E-scale cannot be used for gating; at most it is descriptive. |

**Limitations:**
- This review cannot ratify a scale. Whether the MBIL tiers are binding is unverified.
- The proposed "R" attribute is illustrative, not a specification.
- Re-grading under a new scale would need re-reading every finding.
- No correction is approved here, and the E3 classification is not changed.

---

## 6. Critical unresolved questions

| # | Question | Why critical |
|---|---|---|
| CQ-1 | **Where is the canonical GMIS baseline?** `main` lacks the ratified documents (§4.1). | "Adopt into canonical repository" (1.2) and every future authority citation depend on it |
| CQ-2 | Is MMF removed from the forward programme (Q-4 → option (c))? | v3's forward plan rests on it; §2 finds no valid MMF option |
| CQ-3 | What parameters would any forward model use, given that MMF parameters were never stored? | Prerequisite for any forward use; involves R5 |
| CQ-4 | Does the owner accept that F5 recording, and any warm-up history, is "2022+ access" needing an explicit R5 amendment? | Hidden dependency in v3 |
| CQ-5 | Does R5's "prediction-ledger development" cover design specifications (1.7) and protocol design (1.3)? | Determines whether two tranche items are permitted at all |
| CQ-6 | Where should decision records (1.1) be kept durably? | The scratchpad is not durable |
| CQ-7 | Q-3: header-line reading, yes or no? (REC: no for now) | 1.8 boundary |
| CQ-8 | Q-8: one GMIS evidence scale plus a separate reproducibility attribute? | Gate integrity; terminology |
| CQ-9 | Should a reviewer independent of the drafting agent re-check §2 and §4? | This review is not independent in authorship |

---

## 7. Recommended owner decisions (recommendations only; the owner decides)

| Item | REC |
|---|---|
| CQ-1 | Designate the canonical location of the GMIS baseline before any adoption (1.2) is considered |
| Q-4 / CQ-2 | Choose **(c)**: exclude MMF from the forward programme. Record MMF as E3 retrospective with no forward claim. |
| 1.1 | Approve, if alternative A is chosen. Specify a durable record location; the record's status text uses the three-state wording (§4.1). |
| 1.3 | **Narrow**: approve only package §4.2–4.5 as a model-agnostic standard. Exclude §4.6's REC and any MMF designation. Define "preregistered margin" and "independent verifier" later, at F4. Alternatively defer. |
| 1.4 | **Defer** until a forward candidate exists; or narrow to an inventory without recommendation |
| 1.7 | Approve narrowed (prose only, no code or tests), **only if** the owner rules (CQ-5) that a design spec is not "ledger development"; otherwise defer |
| 1.8 | Approve narrowed: code and documentation only; Q-3 answered "no" for now |
| Wording | Before anyone relies on v3, issue corrections W-1 … W-9 through an owner-approved revision. This review edits nothing. |
| Q-8 | Commission a GMIS change proposal for one gating scale plus a separate reproducibility attribute |
| CQ-9 | Have a separate reviewer check §2 (timing and parameter findings) and §4.1 (branch finding) |

---

## 8. Explicitly unauthorised next steps

This review authorises nothing. In particular, none of the following is permitted by this document, by v3, or by the handover commit:

- editing the v3 documents or committing these wording corrections;
- adopting OMNIS into any canonical location, or any ratification;
- reading forecast-file headers or rows, hashing forecast files, or any replay extraction;
- re-fitting, re-running or re-implementing MMF or any model, including estimating parameters to "freeze" for forward use;
- any forward recording, source access, network access, purchase or anchoring setup;
- any R5 amendment, including for 2022+ or forward data;
- writing ledger, recorder or simulator code, or test code;
- synthetic studies, provider research or rule-page access;
- changing the E3 classification, or editing the audit report or roadmap;
- publishing this review to GitHub (awaits the owner's explicit request);
- paper or live trading.
