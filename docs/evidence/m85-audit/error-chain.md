# M85 PHASE 2 — ERROR CHAIN

Every mistake discovered across M76–M84, in the order it entered the record.
"Impact magnitude" is measured against the claim it touched, not against the
programme.

| # | Error | Introduced | Discovered | How discovered | Impact magnitude | Conclusions changed? |
|---|---|---|---|---|---|---|
| 1 | **Shared-price contamination.** Every label anchored on C_t while six of thirteen features are rearrangements of C_t | EDC-01 design (M79 sampler) | M80 | Formula audit: the artifact was **predicted from source code before any result was consulted**, then confirmed 10/10 | **78%** of the headline IC | **YES — the largest change in the programme** |
| 2 | **Leg-selection bias in the trade corpus.** The 2022-H1 validation window was drawn from a leg-selection-biased population (`coordinator.py:365` returns candidates unscoped by instrument/run/dataset) | pre-M76 production defect | M77 | Noticed while assembling the validation sample; disclosed in the sample label itself | Contaminated the denominator of every trade-level hypothesis | Partially — H-M76-3/6 were explicitly shown immune (stop overshoot cannot be changed by which legs were selected); the signal hypotheses were already failing |
| 3 | **Unnormalised impulse.** M76 measured impulse in raw price units; the pre-registration specified ATR normalisation | M76 | M77 | Executing the pre-registered test as written | Destroyed the largest claimed effect in M76 (+0.204R vs −0.559R → ρ=−0.012, p=0.90) | YES — falsified H-M76-1 on its own data |
| 4 | **The N/h effective-sample claim.** Asserted n_eff ≈ N/h, implying a ceiling of 0.0192 | M77 hostile review, first draft | M77, same milestone | Author re-derived it and ran empirical block permutation instead; ceilings came out flat at ~0.006 across 1/5/20-day blocks | Would have killed a then-live finding | **NO — but only because it was caught.** It was a false negative, the error class least likely to be self-caught |
| 5 | **Three of seven review inputs did not exist.** `edc02_findings.md` and `effect_size_audit.md` were never written; conclusions were stated in conversation only | EDC-02 | M77 governance audit | Auditing the review's own input list | No number affected | NO — but a conclusion existing only in chat is unauditable, which is itself the failure |
| 6 | **Year-sign-consistency treated as evidence.** EDC-01's Phase 6 scoreboard rewarded features whose IC sign held across years | EDC-01 | EDC-01 Controls C/D | Randomised timestamps produced 3–6 sign-consistent features against 4 in the real screen | Invalidated one scoring term | YES — the criterion was reported as falsified rather than removed |
| 7 | **Killed the wrong process.** Terminated PID 14770 (shell wrapper) instead of 14772 (python child), then verified the wrong PID | M75 replay | ~4.6 hours later | Output kept appearing after the "kill" | 2022 replay contaminated for 4.6 hours | NO — work was redone |
| 8 | **Serializer crash destroyed a completed month.** `TradeResult.entry_time` is `datetime \| None`; the reporting path assumed not-None | M75 | On the crash | Exception | One completed month of replay lost | NO — rerun, and writes were wrapped so a reporting bug can never again destroy replay work |
| 9 | **Formula misstatement in the hostile review.** Stated `candle_return = (C_t−C_{t−1})/C_{t−1}`; the source is `close − open` of the same candle | M77 | M77, self-corrected | Re-reading `intelligence/features.py` | Mechanism held; the stated formula was wrong | NO |
| 10 | **CI directionality bug.** Tested only `ci.lower > 0` when the interval lay entirely *below* zero | M76 | M76 | Reviewing a "not significant" result that looked significant | Would have missed a significantly negative result | NO — caught before publication |
| 11 | **"The L1 contract already models bid/ask."** | M80 §5 | M84 | Source audit across `packages/contracts` and `marketdata` | Misstated the cost of closing B-03 | NO on the programme; the remediation estimate was wrong |
| 12 | **Sole-survivor promotion on a scale-dependent instrument.** M82 promoted `distance_from_prev_low` over `_high` on a NAS100 sign flip | M82 | M83 Phase 3/4 | ATR-normalising the same rows flipped NAS100's own sign (−0.00349 → +0.00621) | The entire M82 survivor selection | YES — falsified M82's central selection; the three features are one relationship |
| 13 | **Mixed estimator in the crossover table.** M81's horizon-independent size-matched null (0.00585) placed in one column with M84's block-permutation ceilings, which grow with horizon (0.00766 at h=72) | M84 | M84, before it was relied on | Author checked whether the two columns were the same estimator | On a consistent basis the 6-hour cell reads 1.37×, not 1.05× — the decay was overstated | NO — direction and conclusion unchanged; magnitude corrected and disclosed in commit `b227879` |
| 14 | **Wrong median ATR carried forward.** M82's economics used 0.969; the clean-corpus median is 1.0629 | M82 | M83 Phase 7 | Measuring it directly rather than reusing it | Every M82 friction/edge ratio, by ~10% | NO — and the correction made the economics look *better*, which is the direction that would have been convenient to leave uncorrected |
| 15 | **41 evidence documents and ~130 analysis scripts left in an ephemeral scratchpad** | M76 onward | M83 (flagged), M85 (quantified) | Listing `git ls-files` against the scratchpad | Everything before M83 is unreproducible by an outsider | **Not yet — but this is the live threat to the programme's conclusions** (see Phase 4) |

## Which error changed conclusions the most?

**Error 1, shared-price contamination — by a margin no other error approaches.**

It is the only error that changed the programme's conclusion rather than an
individual finding. Before M80, Aurum's headline result was short-horizon mean
reversion in gold at IC −0.032, clearing a permutation null by 6–8×, stable
across 14 quarters with zero sign flips, and surviving a block-permutation
attack. It looked like a discovery and had passed every statistical test aimed
at it.

It was arithmetic. A label carries −C_t; a feature carrying +C_t as a difference
must correlate negatively whatever the market does. **78%** of the effect was
subtraction, and the four features EDC-01 had "retained" were exactly the four
that shared C_t with the label.

Three things make this the decisive error rather than merely the largest:

1. **It was invisible to every statistical defence in place.** Permutation
   nulls, block permutation, leave-one-year-out, negative controls A–D,
   Bonferroni correction — the finding passed all of them, because none of them
   tests whether the feature and the label share a price.
2. **It propagated into everything built on top.** Regime conditioning, session
   conditioning, the EDC-02 cell search and the M76 trade forensics all inherited
   it, because regimes are classified from the same six C_t-derived features.
3. **Catching it is what makes the rest of the programme worth anything.** Every
   number after M81 is trustworthy *because* this error was found. The residual
   that survived relabelling — 0.007 to 0.011 — is small, and it is real in a way
   nothing before M81 was.

**The runner-up is error 12** (M82's survivor promotion), which changed a
milestone's central conclusion but not the programme's. **The most dangerous
was error 4** — the retracted N/h claim — because it would have produced a
*false negative*, and a researcher who wants a negative result has no incentive
to re-examine one.
