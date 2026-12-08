# OIMSI-E1 Phase 2: Statistical Design Review Report

| Field | Value |
|---|---|
| Date | 2026-11-20 |
| Output | `OIMSI_E1_DESIGN_SPEC_v0_3.md` (revised specification) |
| Status | **Design only.** Not frozen. Not executed. No data accessed. Cost £0 |

## 1. What changed from v0.2, and why

| Issue | v0.1 / v0.2 | v0.3 | Reason |
|---|---|---|---|
| Primary estimand | P(rev \| resolved within H) | **D(H) = CIF_rev − CIF_cont = E[Y] over all eligible contacts** (Y = +1 / −1 / 0) | Conditioning on resolution is a selection on a post-contact outcome. Resolution rates differ between wall types, because walls differ in distance and timing, so a conditional difference could be manufactured by different resolution rates. D(H) is zero under the symmetric null whatever the resolution rate |
| Horizon heterogeneity | Contacts until 15:29, with H truncated at 15:59 | Contacts until **14:59**, so every primary event has a full 60 minutes | Removes variable administrative censoring from the primary |
| Unresolved and ambiguous handling | Excluded, with bounds | Y = 0 in the primary; bounds reported for the conditional figure | Every eligible event is used, and censoring is visible |
| Primary contrast | IV vs P1 | **Co-primaries IV vs P1 and IV vs P3** (Holm) | P1 alone confounds option information with distance. P3 isolates level specificity, which is the creator's claim |
| Power | 6.7–7.7 pp, based on the conditional proportion | δ_MDE ≈ 7.7 pp (unpaired), ≈ 5.5 pp if c = 0.5 (paired) | Recomputed for the unconditional estimand. Assumptions made explicit |

## 2. Statistical review findings

1. **Selection bias.**
   * The primary estimand uses every eligible contact.
   * Remaining selection: whether a contact occurs at all differs by wall type. E1 asks what happens **given first
     contact**, which is the creator's operational claim.
   * It cannot say what happens on days without contact. That is a defined scope, not a bias in the contrast. P3
     matches the contact process most closely.
2. **Dependence.** Same-date events are strongly dependent, and day-to-day dependence comes from volatility
   clustering. Date clusters and week blocks address both. The realised ICC must be reported, because n_eff depends
   on it.
3. **Discreteness.**
   * One-minute bars hide the order of events inside a bar.
   * AMBIGUOUS_OUTCOME is symmetric under the null, so Y = 0 is unbiased for the contrast. Bounds show the worst case.
   * The rate should be low at R = 0.25 EM. If it exceeds 5% of contacts, the result is flagged.
4. **Martingale benchmark.** D = 0 holds exactly only for continuous martingales with symmetric barriers. Drift,
   jumps and microstructure mean-reversion can move D for **both** walls. That is why the inference is a contrast with
   placebos, never a test against 0.
5. **Power is assumption-driven.** Contact rate, resolution rate and ICC are not observed for NQ / ES options walls.
   The run condition (n_eff ≥ 600 projected from contact counts before outcomes are read) protects against an
   underpowered run that is mistaken for a negative.
6. **Multiplicity.** There are two co-primaries in family MECH-OPT. Secondary horizons and barriers are reported
   without promotion.

## 3. Readiness

| Item | Status |
|---|---|
| Specification completeness for preregistration | **Ready to draft a preregistration** (parameters, estimands, inference, controls and run conditions defined) |
| Blocking dependencies | • Data purchase approval: definitions first ($79.33 quoted), then snapshot-quote quotes.<br>• ES 1-min CME bars (purchase).<br>• Calendar sources for FOMC / CPI flags (S4).<br>• Owner approval of v0.3 |
| Not authorised | Preregistration freeze, any data access, execution |
| Remaining risks | The intraday variance-share s on non-expiry days is an approximation; walls on those days are less "options-implied" than on expiry days (hence the expiry stratum). QQQ / NDX option gamma is not included (that is a separate H2 question) |
