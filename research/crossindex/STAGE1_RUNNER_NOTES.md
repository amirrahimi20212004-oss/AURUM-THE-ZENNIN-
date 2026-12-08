# H-XI-1 Stage 1 Runner: Static Audit and Implementation Notes (committed before the run, 2026-11-16)

**Frozen and unchanged.** `XI_STAGE1_SPEC.md` v1.0 and all Stage 0 files. Hashes were re-verified, with 0 mismatches,
including the 3 data files.

**New.** `run_xi_stage1.py`, which implements the frozen spec. It is frozen in `FREEZE_RECORD_XI_STAGE1.json`.

## Static audit (owner condition 1)

| Check | Finding |
|---|---|
| ES roll contamination | All hours of every expiry-week trading day (prior Friday evening → expiry Friday) and of the 48 NQ step days are marked **invalid** for both instruments, so they cannot enter a signal, an outcome or a beta window. Every signal, decision and outcome hour lies in **one trading day** (`prev_ok`), so a session-open roll jump cannot enter any comparison or return. Residual: an ES roll that is intraday *and* outside expiry weeks (unverifiable without CME ES; disclosed in Stage 0) |
| Contract continuity | LSE series are unadjusted. All logic compares prices of the same instrument within one trading day, and no comparison or return crosses the 18:00 ET boundary |
| Beta look-ahead | The β for decision hour t + 1 uses RTH hours with index < t + 1, i.e. hours closing at or before the close of hour t. Excluded and invalid hours have NaN returns and drop out. **No look-ahead.** Disclosed: the frozen window also contains the current session's earlier hours (trailing 20 sessions + current); still strictly point-in-time; unchanged |
| Missing bars | Hourly OHLC comes only from existing minutes; validity requires ≥ 50/60 bars in both instruments. An hour's close is the last existing minute's close |
| Forward filling | **None on prices.** The only `fillna` calls copy the trading-day *label* between instruments or set missing bar counts to 0, which makes those hours invalid |
| Consecutive hours | Row shifts are always combined with `prev_ok` (Δt = 1 h and same trading day), so t, t + 1 and t + 2 are true consecutive clock hours |
| Dry run | A synthetic end-to-end dry run completed (scratchpad, synthetic data). No real data was used and nothing was written to the repository |

**Conclusion: no unresolved defect capable of contaminating the primary result.**

## Implementation choices where the spec is silent (fixed before the run)

1. **Event-set reproduction.** The runner rebuilds the Stage 0 exclusions identically and **stops** if the primary
   set ≠ 239 events, before computing any outcome.
2. **Bootstrap p.**
   * p_boot = share of day-bootstrap means with (mean* − mean) ≥ mean (centred, one-sided; B = 20,000, seed
     20261116).
   * The day-clustered t uses G − 1 df.
   * **p = max(p_boot, p_cluster-t).**
   * CI = percentile 95% of the day bootstrap; the one-sided 95% upper bound is the 95th percentile.
3. **Effective sample size** = n / (SE_cluster / SE_iid)².
4. **Misaligned check.** Outcomes are computed with both the PSP-strong and the SMT-strong index. The criterion fails
   if **either** mean exceeds the primary mean (conservative).
5. **S1 / S2.** Signal at RTH hour t ∈ {09..14}; outcome hour t + 1 (valid, consecutive); β at decision hour t
   (hours < t).
6. **S3.** R_rel summed over hours t + 2 … t + 5, stopping early at the last RTH hour (15:00 start), an invalid hour,
   a non-consecutive hour or a trading-day change; β fixed at decision hour t + 1.
7. **S4.**
   * Low-side-only SMT at t + 1 predicts the strong index up; high-side-only predicts it down.
   * Outcome = signed r_S(t + 2).
   * Two-sided SMT events are excluded from S4 (direction undefined).
8. **S5.**
   * Pool: RTH hours t ∈ {09..13} with t, t + 1, t + 2 valid and consecutive, a β at t + 1, and **no PSP at t**.
   * Magnitude = |r_N(t) − β_NE · r_E(t)|, in deciles over the pool. The "strong" index is the one with the positive
     hedged hour-t relative return.
   * Outcome = R_rel at t + 2.
   * Control mean = weighted to the primary events' decile mix.
   * Inference: day-bootstrap difference (2,000 paired draws); p is centred.
9. **Descriptive controls:**
   * random-hour sets of 239 from the S5 pool (5,000 draws);
   * time-shifted ES placebo (ES candles from the same clock hour of the previous trading day; real returns for
     outcomes);
   * role reversal = −primary mean;
   * **NQ-only previous-hour sweep**: NQ breaks exactly one previous-hour extreme at t ∈ {10..14}. The low break makes
     ES "strong", the high break makes NQ "strong". Outcome R_rel at t + 1, β at t.
10. **Costs** for interpretation only: base 3 bp, stress 5 bp per round trip (both legs).
