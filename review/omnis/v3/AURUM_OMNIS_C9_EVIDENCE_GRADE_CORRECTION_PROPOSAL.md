# AURUM OMNIS — C-9 Proposed Correction: MMF Evidence Grade

| Field | Value |
|---|---|
| Date | 2026-12-06 |
| Status | **Proposed correction only.** The audit report (`AURUM_OMNIS_AUDIT_2026-12-06.md`) and roadmap (`AURUM_OMNIS_MASTER_ROADMAP.md` Rev 3) are **not edited**. Neither is ratified. |
| Origin | Package v2 C-9; investigated under package v3 D-8 |
| Boundary | Read: `forecasting/audit/MMF_AUDIT.md`; the code of `forecasting/audit/mmf_audit.py` (imports, function names, input paths); section names of `forecasting/audit/mmf_audit.json`; git metadata. **Not done:** running the audit code, reading market data, reading forecast rows, comparing numeric results. |

Labels as in package v3: VI/VR verified; PR previously reported; UNVERIFIED; REC recommendation; OWNER owner decision.

---

## 1. What E4 means: two conflicting definitions

| Source | Status | E4 definition |
|---|---|---|
| `AURUM_OMNIS_MASTER_ROADMAP.md` §9.1, l.418 (scratchpad) | **Non-ratified** proposed definition ("PD", l.412) | "Independently reproduced: **Second implementation** from the registry alone reproduces within tolerance. Same-programme replication on a new period is noted as 'replicated', **not** E4." |
| `mbil/MBIL1_ARCHITECTURE_PROPOSAL.md` l.500 | DESIGN ONLY (l.10). MBIL designs "remain [GMI's] underlying designs" (`mission/GMI_RATIFICATION_RECORD.md` l.14). | "E4 — Mechanism-specific evidence (E-stage)"; "INTERPRETED needs ≥ E4" (l.503) |
| Six ratified mission documents | — | **No numeric tier definition found.** "Evidence tier" is used without a scale (`mission/AURUM_MISSION_ARCHITECTURE.md` l.86, l.130). Search of `mission/*.md`, 2026-12-06. A definition elsewhere is UNVERIFIED. |

**Finding (VR).** "E4" means different things in the two places it is defined. The audit and roadmap used the OMNIS meaning without noting the MBIL one. Owner question Q-8 (package v3 Part 10).

## 2. What the MMF audit did

| Question | Answer | Label and evidence |
|---|---|---|
| Was the audit code independently implemented? | **At import level, yes.** `mmf_audit.py` imports only `json`, `math`, `re`, `sys`, `pathlib`, `numpy`, `pandas`, `scipy.stats` (l.10–20) and `databento` (l.40). It imports none of `mmf_*`, `jdata`, `engine` or `features`, as the report claims (`MMF_AUDIT.md` l.7–8). It defines its own expiry calendar (l.32), minute grid (l.49), rebuild (l.82), scores (l.205), HAC/DM (l.212, l.219), stationary bootstrap (l.224) and Holm (l.233). | VI (code inspection) |
| By an independent party? | **No.** The freeze (`c9786c6`), results (`bfbee27`) and audit (`576cb26`) commits have the same author, on 2026-11-12, with the audit committed 25 minutes after the results. The report refers to "my own earlier description" (l.17) and "my own bug" (l.40). | VI (git metadata, report text) |
| From the registry alone? | **No.** It reads the frozen `panel.csv` (l.367), `mmf_results.json` (l.366) and forecast files (l.141) as comparators. | VI |
| Same inputs? | **Yes.** It uses the same raw Databento NQ minute file (path l.25; registry `two_model/EXPERIMENT_REGISTRY.csv` l.85 names the same source) and the stored forecasts. | VI |
| Same definitions? | **Yes, by design.** Targets and features re-derived to the frozen definitions (`MMF_AUDIT.md` l.25) | PR |
| Were models re-fitted or re-implemented? | **No.** "No model was fitted" (`MMF_AUDIT.md` l.5; docstring l.7). No fitting routine found in the code (search for fit/lstsq/minimize, 2026-12-06). The forecasting models in `mmf_models.py` were not re-implemented. | VI (absence in code), PR (report) |

## 3. What was independently reproduced (per the report)

| Reproduced by independent code | Report evidence | Label |
|---|---|---|
| Session grid and front contracts (1,591 sessions) | l.38 | PR |
| Targets T1–T4 (≤ 1e-12 relative) | l.25 | PR |
| Features at decision time (≤ 5e-9 relative) | l.24 | PR |
| Window and refit counts (875 rows; `n_train` 875/875) | l.26, l.33 | PR |
| Mean losses (≤ 4e-11 of saved values) | l.28 | PR |
| DM t-statistics ("reproduced exactly"), plus HAC and bootstrap robustness | l.29 | PR |
| Holm-adjusted p-values (identical) | l.30 | PR |
| M-R2 STOP robustness | l.34 | PR |

**Not reproduced:** the forecasts themselves (the audit scored the stored forecasts and did not regenerate them).

**Partial artefact check (VI):** `mmf_audit.json` exists, committed in `576cb26`, with sections `scope`, `reconstruction`, `forecast_files`, `window_and_refits`, `inference`, `influence`, `mr2_stop_robustness`. `scope` reads "read-only audit; no model fitted; original outputs unchanged". Numeric values were **not** compared with the report.

**UNVERIFIED:**
- that the committed `mmf_audit.json` / `mmf_audit.log` were produced by the committed version of `mmf_audit.py`;
- every numeric result in `MMF_AUDIT.md`. Re-running the audit is outside this boundary.

## 4. Assessment

| Scale | Met? | Reason |
|---|---|---|
| OMNIS E4 (independently reproduced) | **No** | The forecasting models were not re-implemented or re-fitted. The re-derivation was same-programme, not "from the registry alone". |
| MBIL E4 (mechanism-specific evidence) | **No (assessment)** | The audit itself describes the gain as "opening information plus a regression map, not modelling alone" (`MMF_AUDIT.md` l.31) and states what it does not show (l.57). That is not mechanism-specific evidence. |

**Conclusion.** **The grade "E3, not E4" stands.** The stated reason in both documents, "no independent implementation", is **inaccurate**. It understates the evidence: an import-independent, same-programme re-implementation of the evaluation layer exists.

## 5. Proposed correction text (REC; for a later, separately approved edit)

**Audit F-04** (`AURUM_OMNIS_AUDIT_2026-12-06.md` l.89), replace "It is not E4: no independent implementation." with:

> It is not E4. A same-programme, import-independent re-implementation of target and feature construction, scoring and inference reproduced the reported results (`forecasting/audit/MMF_AUDIT.md`; no model fitted), but the forecasting models were not re-implemented or re-fitted, and the check was not made from the registry alone.

**Roadmap Rev 3** (`AURUM_OMNIS_MASTER_ROADMAP.md` l.75), replace "**Not E4**: no independent implementation." with:

> **Not E4**: evaluation layer independently re-coded within the same programme (MMF_AUDIT); forecasting models not re-implemented.

**Both documents:** add a note that "E4" in OMNIS differs from MBIL-1's E4 (`mbil/MBIL1_ARCHITECTURE_PROPOSAL.md` l.500), pending owner question Q-8.

**What would reach E4 under the OMNIS definition (information only; not proposed or authorised):** an implementation of the MMF models written from the registry and frozen spec alone, by a party or process separate from the original, reproducing the stored forecasts within a preregistered tolerance. This would be a new research activity under R5 and would need its own authorisation.

## 6. Not affected

E5 and E6 remain unmet: no untouched VAL/holdout or forward data (roadmap l.75; R5 `mission/GMI_RATIFICATION_RECORD.md` l.17). No permission in matrix v3 depends on this grade.
