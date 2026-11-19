# GMI-1.5 Diagnostic Review: SUI-1 D2 Limitations

| Field | Value |
|---|---|
| Date | 2026-11-19 |
| Authority | Owner message "AURUM — GMI-1.5 DIAGNOSTIC REVIEW" |
| Nature | Diagnostic and architecture review only |
| Inputs | Existing reports, frozen code and D2 output artefacts only: `sui1/out_d2/d2_results.json`, the D2 record files in `/home/user/aurum_data/mbil/sui1_d2/` (SHA-256 verified against the D2 summary before reading), the D1 / v1.2 reports and diagnoses |
| Not done | No market-data file opened. No engine or runner re-executed. No threshold, definition or parameter changed. No MTI-01, GMI-3, prediction ledger, forecasting or trading |
| New artefacts | `gmi1_5/diagnose_gmi1_5.py` (descriptive tabulation of existing records) → `gmi1_5/diagnostics.json` (write-once); this report |
| Preserved | All D1 / v1.2 / D2 outputs, frozen v1.2 definitions, every freeze record and hash, and the **D2 verdict: INSUFFICIENT_EVIDENCE** (unchanged) |
| Cost | £0 |

**Population note.** The descriptive tabulation counts every session that has a baseline. That includes the 93 / 65
short sessions the D2 evaluation set excluded, so its counts differ from D2 by about 1–2% (e.g. 375 vs 369 opened C→E
candidates in A). **The D2 report remains the authoritative source of every metric.** The figures here are used only
to explain mechanisms.

---

## 1. Issue 1: C→E scarcity and the ≈ 87% no-prior-compression trigger rate

### Evidence (A 2010–16 / B 2017–21)

| Quantity | A | B |
|---|---|---|
| Bars with ρ ≥ 1.5 (the C→E trigger) | 19.0% (≈ 2.4 per session) | 22.3% (≈ 2.9 per session) |
| Evaluations in confirmed `contracting` (the source state) | 17.6% | 20.2% |
| Evaluations in confirmed `expanding` | 13.0% | 18.7% |
| Triggers: NO_SOURCE / OPENED / SUPPRESSED | 3,447 / 375 / 205 | 3,040 / 238 / 165 |
| NO_SOURCE reason: no confirmed contracting in the prior 13 positions / contracting then expanding | 3,357 / 90 | 2,917 / 123 |
| **Confirmed state at NO_SOURCE triggers: neutral / expanding / contracting / insufficient** | **1,857 / 1,532** / 10 / 48 | **1,071 / 1,897** / 5 / 67 |
| Funnel (D2): OPENED → CONFIRMED | 369 → 71 (19%) | 236 → 65 (28%) |

### Findings

1. **Compression is not rare; compression followed by a trigger is.**
   * Confirmed compression covers about a fifth of evaluations.
   * High-range bars (ρ ≥ 1.5) occur about 2–3 times per session.
   * Yet 86–88% of triggers arrive while the state is **already neutral (54% / 35%) or already expanding (44% /
     62%)**.
2. **This is the classic signature of volatility clustering.** Large-range bars follow large-range bars far more
   often than they follow quiet periods. B (2017–21) shows more triggers inside already-expanding states.
3. **The SUI-1 scope only recognises one route into expansion (from confirmed compression).** It has no transition
   type for neutral → expanding or for persistence within expansion. Most expansion activity is therefore, by
   construction, outside the observatory.
4. **Even when the source holds, only 19–28% of candidates confirm.**
   * Confirmation needs S (the median of 4 bars) ≥ 1.5 at two consecutive evaluations within 3 bars, i.e. at least
     two of four bars high, twice.
   * A single-bar or two-bar burst after compression usually does not meet this (§2).
5. **Insufficient evidence.** 71 / 65 confirmed C→E is below the preregistered 100. At the observed 4.5–5.7
   confirmations per 100 sessions, about 1,800–2,200 sessions **per segment** would be needed. That is more than
   either held segment contains.

### Classification

| Category | Assessment |
|---|---|
| Measurement / diagnostic defect | **No.** Counts and dispositions are internally consistent (all records preserved) |
| Specification ambiguity | **Minor.** The "since" clause of the source condition blocks only 2.6% / 4.0% of triggers |
| State-engine design limitation | **Yes (scope).** Only compression → expansion is defined. Neutral → expanding and in-expansion bursts, the majority of expansion events, are not observed. Confirmation (median-of-4 × 2 within 3 bars) is demanding for short bursts |
| Potential genuine market behaviour | **Plausible.** Volatility clustering. Expansions in NQ intraday data mostly do not originate from a compressed state at this 30-min, one-session scale. Labelled INTERPRETED (no causal test) |
| Insufficient evidence | **Yes**, by the preregistered rule: 71 / 65 < 100. Not reinterpreted |

## 2. Issue 2: returns to `neutral` and their effect on lifecycles

### Evidence

| Quantity | A | B |
|---|---|---|
| C→E FAILED_OTHER (D2) | 218 | 125 |
| Confirmed state at the decision evaluation (t₁+3) for C→E FAILED_OTHER | **neutral 220 (100%)** | **neutral 126 (100%)** |
| C→E FAILED_OTHER with 0 / 1 raw `expanding` evaluations in the window | 190 / 30 | 113 / 13 |
| C→E FAILED_REVERTED (back to contracting), D2 | 7 | 2 |
| B→D FAILED_OTHER: confirmed state at t₁+6 | intermediate 153, opposite direction 1, same-direction-unconfirmed 1 | intermediate 94, opposite 1 |
| Censored candidates, t₁ bars | B→D: all t₁ ≥ 7; C→E: all t₁ ≥ 10 | Same |
| Confirmed directionality share: intermediate / balanced / directional | 49% / 41% / 5.5% | 46% / 43% / 6.2% |

### Findings

1. **"FAILED_OTHER" is, in practice, a single outcome: normalisation.**
   * Every C→E FAILED_OTHER ends in `neutral`. Compression ended, but expansion was not sustained.
   * 99% of B→D FAILED_OTHER end in `intermediate`: balance ended, but direction was not confirmed.
   * The frozen taxonomy files these as failures. They are, descriptively, **a different, meaningful state change**
     (exit from the source state without reaching the target).
2. **For 86% (A) / 90% (B) of C→E FAILED_OTHER, raw `vol_change` never reached `expanding` even once.**
   * The trigger bar alone could not lift the 4-bar median to 1.5.
   * This is the even-window median behaviour already identified in D1 (SYN-3). It now appears as the dominant
     real-data failure mode.
3. **Censoring is structural, not behavioural.**
   * Every censored candidate opened within C bars of the session close: B→D t₁ ≥ 7, C→E t₁ ≥ 10.
   * Because candidates never cross sessions, about 42% of B→D candidates (t₁ at bars 7–12) can at best be
     confirmed early or be censored.
   * The 33–34% B→D censoring rate is mainly a consequence of the session-bounded window, not of market behaviour.
4. **Directionality is mostly `intermediate`.** Under a driftless random walk the frozen thresholds give about 4.6%
   directional and about 38% balanced. Observed values (5.5–6.2% directional, 41–43% balanced) are close to that
   benchmark. This is consistent with near-random-walk 30-min returns [INTERPRETED].

### Classification

| Category | Assessment |
|---|---|
| Measurement / diagnostic defect | **No** (the lifecycle executed as frozen) |
| Specification ambiguity | **Yes.** The failure taxonomy has no "normalised / exited-source" outcome. FAILED_OTHER conflates it with genuinely other outcomes (which are almost empty). Censoring near the session end is not separated from censoring by data loss |
| State-engine design limitation | **Yes.** (i) An even-length median window resists single-bar evidence. (ii) Session-bounded candidates structurally censor late triggers. (iii) The 3-bar C→E window is short relative to the 4-bar median plus 2-evaluation confirmation |
| Potential genuine market behaviour | **Plausible.** Many compressions resolve to normal volatility rather than expansion. Most balanced phases drift into intermediate rather than trend. Near-random-walk benchmark agreement supports this [INTERPRETED] |
| Insufficient evidence | Not the main issue for B→D (sufficient). For C→E, see §1 |

## 3. Issue 3: negative retrospective onset delays and F4

### Evidence (confirmed candidates with t₀ defined)

| Quantity | B→D A | B→D B | C→E A | C→E B |
|---|---|---|---|---|
| n | 133 | 98 | 65 | 59 |
| Share t₁−t₀ < 0 (t₀ after the real-time signal) | 0.59 | 0.58 | 0.29 | 0.19 |
| Share in [0, 2] | 0.35 | 0.31 | 0.65 | 0.76 |
| Share > 2 | 0.06 | 0.11 | 0.06 | 0.05 |
| Share \|t₁−t₀\| ≤ 2 | 0.68 | 0.61 | 0.72 | 0.78 |
| **Share negative when t₁ ≤ 5 / when t₁ ≥ 6** | **0.73 / 0.41** | **0.80 / 0.37** | **0.52 / 0.13** | **0.36 / 0.08** |
| Share with t₀ after confirmation t₂ | 0.21 | 0.29 | 0.18 | 0.15 |
| Valid bars in the t₀ window: 8–13 (NA if < 8) | 8–13 | 8–13 | 8–13 | 8–13 |

### Findings

1. **Negative delays are concentrated where the retrospective window is truncated by the session start.**
   * Under the frozen rule, the window is [t₁−6, t₁+6] ∩ the same session.
   * With t₁ ≤ 5, few pre-signal bars exist, and the ≥ 2-points-per-segment least-squares split tends to place the
     shift after t₁.
   * Negative shares fall from 73–80% to 37–41% (B→D) when the window is not truncated.
2. **The estimator is weak.**
   * It is a single mean shift fitted on 8–13 noisy bar values.
   * In 15–29% of confirmed candidates it places the "onset" after the **confirmation** time. That is not a credible
     onset.
   * t₀ is therefore a noisy, session-truncation-biased reference, not a ground truth.
3. **F4 as frozen is one-sided.** It requires "median t₁−t₀ ≤ 2 and share ≤ 2 ≥ 0.50", so arbitrarily negative delays
   count as passes.
   * The B→D F4 pass (median −1) is **valid as written** and stays in the verdict.
   * But it shows only that the real-time signal is rarely more than 2 bars *later* than this estimator's onset.
   * It does **not** show close agreement: two-sided |delay| ≤ 2 holds for 61–68% of B→D.
4. **Minimal genuine-market content.** Some negative delays could reflect real moves that build after an initial
   2-bar burst. The data cannot separate this from the estimator artefact.

### Classification

| Category | Assessment |
|---|---|
| Measurement / diagnostic defect | **Yes (primary).** The retrospective estimator is weak and session-truncated. It is not a reliable onset reference |
| Specification ambiguity | **Yes.** F4's "≤ 2" did not state one-sided vs two-sided intent. Negative delays were not anticipated in the criterion |
| State-engine design limitation | **No** (t₀ is outside the engine, by design: retrospective isolation) |
| Potential genuine market behaviour | **Minor / unresolvable** with this estimator |
| Insufficient evidence | **Partly.** t₀ is NA for 19–22% of confirmed B→D. Stratified n (t₁ ≥ 6) is 49–59 per cell |
| **Effect on the verdict** | **None.** F4 stands as computed. This review records that the B→D F4 pass is **uninformative about onset accuracy**, and must not be cited as evidence of accurate detection timing |

## 4. Issue 4: M8 failure (600 chain-local bars)

### Evidence

| Quantity | A | B |
|---|---|---|
| Chains (breaks after each excluded short session or contract change) | 94 | 66 |
| Bars per chain: 25th / median / 75th / 95th percentile | 13 / 169 / 322 / 650 | 107 / 195 / 293 / 637 |
| Median sessions per chain | 13 | 15 |
| Chains reaching 600 bars | 11.7% | 9.1% |
| Evaluations at chain position ≥ 599 (governed label computable) | 4.2% | 1.6% |
| D2 M8 computable / both-labelled | 69 / 36 | 23 / 13 |

### Findings

1. **The failure is entirely explained by the D2 execution-spec choice.** It required the governed EMA burn-in of 12 ×
   50 = 600 bars **on chain-local** history.
2. **Chains are short because SUI-1 breaks a chain after every excluded session** (93 / 65 short sessions, mostly
   holiday early closes, roughly every 13–15 sessions).
3. **Additional mismatch.** The governed condition table was designed for 1-hour XAU/USD candles. Applying it to
   30-min NQ bars is an unvalidated adaptation even where computable.
4. **Nothing about agreement can be concluded** (n = 36 / 13). M8 is **NOT a negative result**. It is a non-result.

### Classification

| Category | Assessment |
|---|---|
| Measurement / diagnostic defect | **Yes (primary).** The D2 execution-spec design (chain-local history + full governed burn-in) |
| Specification ambiguity | **Yes.** Prereg M8 did not specify the history source or the burn-in for an out-of-timescale application |
| State-engine design limitation | **Contributing.** Chain breaks at every short session are a frozen v1.1 rule. They also reset SUI-1's own windows (3.2–3.3% insufficient evaluations) |
| Potential genuine market behaviour | **No** |
| Insufficient evidence | **Yes** (n = 36 / 13), caused by the defect |

## 5. Consolidated issue classification table

**Legend:** ● primary · ◐ contributing · ○ not applicable / minor.

| # | Issue | Measurement / diagnostic defect | Specification ambiguity | State-engine design limitation | Potential genuine market behaviour | Insufficient evidence |
|---|---|---|---|---|---|---|
| 1 | C→E scarcity; 86–88% no-prior-compression triggers | ○ | ○ (minor: "since" clause) | ● (single entry route; demanding confirmation) | ◐ (volatility clustering; INTERPRETED) | ● (71 / 65 < 100) |
| 2 | Returns to neutral / intermediate; structural censoring | ○ | ● (no "normalised" outcome; censoring types merged) | ● (even-window median; session-bounded windows; short C) | ◐ (compressions resolving to normal; near-random-walk directionality) | ○ (B→D) / see 1 (C→E) |
| 3 | Negative t₁−t₀; F4 interpretation | ● (weak, session-truncated t₀ estimator) | ● (one-sided F4) | ○ | ○ (unresolvable) | ◐ (t₀ NA 19–22%) |
| 4 | M8 non-result | ● (600-bar chain-local burn-in in the D2 spec) | ● (prereg M8 underspecified) | ◐ (chain breaks at short sessions) | ○ | ● (n = 36 / 13) |

**Unchanged conclusion.**
* D2 = **INSUFFICIENT_EVIDENCE**.
* C→E: not characterised.
* B→D: sufficient, with integrity passed and an F4 pass that is uninformative about onset accuracy.
* M8: no result.

## 6. Recommended corrections

**Governing rule.** Under A3 G-6, every SUI-1 definition is **permanently frozen** after the first D2 load. Every
correction below is therefore **a proposal for a new study with a new ID (SUI-2)**, under its own preregistration and
synthetic-first gates. None alters SUI-1, its outputs or its verdict.

**Data caveat.** Any SUI-2 rule designed after seeing these D2 diagnostics is **hindsight-informed with respect to CME
NQ 2010–2021**. Re-evaluating it there would be exploratory only (labelled RETROSPECTIVE-DESIGN). Confirmation would
need data not used to design it (§7).

| # | Proposed correction (SUI-2) | Addresses | Type |
|---|---|---|---|
| R1 | **Outcome taxonomy:** split FAILED_OTHER into **NORMALISED** (exited the source to neutral / intermediate without the target), OPPOSITE (B→D wrong-direction) and OTHER. Split CENSORED into CENSORED_SESSION_END (structural) and CENSORED_DATA | 2 | Specification |
| R2 | **Additional transition types:** neutral → expanding (N→E) and expanding → normalising (E→N), so volatility-clustering dynamics are observed rather than excluded | 1 | Design scope |
| R3 | **Late-session handling:** either declare candidates with t₁ > 12 − C structurally ineligible (reported separately), or allow continuation into the next session's opening bars with explicit overnight-gap flags. To be chosen in design, with synthetic gates | 2 | Design |
| R4 | **S window:** evaluate an odd-length median (3 or 5) against the current 4 **on synthetic data only**, with expected results derived before any run. Retaining 4 is also acceptable if R1 makes NORMALISED explicit | 1, 2 | Design (synthetic-first) |
| R5 | **Chain continuity:** do not break chains at holiday short sessions. Mark them, exclude them from metrics, and keep window continuity. Baselines unchanged (included sessions only) | 4, 1 | Design |
| R6 | **Retrospective onset:** replace the single mean-shift on a session-truncated window with an estimator that (a) uses a fixed, untruncated window (prior-session context allowed for retrospective use only) and (b) reports an onset interval. Define detection-quality criteria **two-sided** (\|t₁−t₀\| ≤ k), reporting the signed distribution and the truncated-window share | 3 | Measurement + specification |
| R7 | **M8 redesign:** governed features computed on contiguous calendar history (cross-chain), with a burn-in appropriate to 30-min bars declared a priori. Alternatively compare at session scale against `mr1.conditions`. Diagnostic only; preregistered before data | 4 | Measurement |
| R8 | **Reporting addendum for SUI-1 (no definitional change):** whenever the SUI-1 B→D F4 result is cited, cite it as "one-sided criterion met; two-sided \|delay\| ≤ 2 = 0.61–0.68; uninformative about onset accuracy" | 3 | Reporting |

## 7. Proposed next-stage design: GMI-1.6 (design only)

| Step | Content | Data / cost | Gate |
|---|---|---|---|
| 1 | **SUI-2 specification**: R1–R7 as frozen definitions, plus new synthetic scenarios: compression→normalisation, neutral→expansion, clustered expansion, late-session onset, holiday short session within a chain, onset-estimator truncation | £0; synthetic | Owner approval of the specification |
| 2 | **Derived expectations** for every new gate, before any run (the v1.2 practice). The SYN-4 disclosure precedent applies: state what is already known | £0 | Freeze record |
| 3 | **Independent-evidence plan.** SUI-2 cannot be confirmed on CME NQ 2010–2021 (used by SUI-1 and inspected here). Options for the owner: (a) another CME instrument's 1-min 2010–2021 history (ES / RTY / YM; purchase needed, quote required, not held); (b) forward observation (needs a live feed); (c) accept NQ 2010–2021 re-runs as **exploratory only** | (a) small purchase; (b) feed cost; (c) £0 | Owner decision |
| 4 | **Evidence sufficiency planning.** Required sessions per cell at the observed confirmation rates (C→E needs about 1,800–2,200 sessions per segment at ≥ 100 confirmations) | £0 | — |

## 8. Recommendations

| Item | Recommendation |
|---|---|
| Preserve the D2 verdict INSUFFICIENT_EVIDENCE and all SUI-1 artefacts unchanged | **GO** (done) |
| Cite the SUI-1 B→D F4 pass only with the R8 qualification | **GO** |
| Use SUI-1 C→E results for any downstream purpose | **NO-GO** (insufficient evidence) |
| Draw any conclusion from M8 | **NO-GO** (non-result) |
| Use SUI-1 B→D state records as descriptive point-in-time context in other research | **HOLD** (integrity passed and evidence sufficient, but onset accuracy unvalidated and the data are explored; needs owner approval with labels) |
| GMI-1.6: SUI-2 design-only package (§7 steps 1, 2, 4) | **GO, recommended** (£0, synthetic, no data) |
| SUI-2 implementation, synthetic gates or any real-data run | **HOLD** (separate authorisation after the design) |
| Independent data acquisition (§7 step 3) | **HOLD** (owner decision; cost) |
| Any change to SUI-1 v1.2 definitions or a rerun of D2 | **NO-GO** (A3 G-6: permanently frozen) |
| MTI-01, GMI-3, prediction ledger, forecasting, trading | **NO-GO** (not authorised; the state layer is not yet validated for these uses) |

**Stopped. Awaiting authorisation.**
