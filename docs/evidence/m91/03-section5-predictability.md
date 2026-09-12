# M91 Section 5 — Predictability Assessment and Forecast Ceiling

Measured on the clean varying subset. Reproduce with
`scripts/research/m91/predictability.py` and `tail_lift.py`.

**Scope limit, stated first.** The pinning map (§ `05-sample-scope.md`) shows
the LSE XAU/USD spread field is hour-stamped on every day through 2026-07-17
and live from 2026-07-22. The varying subset is therefore
**2026-07-22 → 2026-08-07 — 16 calendar days, 2,456,557 ticks**, not the 81-day
span M90 worked with. Every number below carries that limit.

---

## 1. Rules compared

No model is fitted. Each rule has no free parameters:

| Rule | Definition |
|---|---|
| majority | always predict the most common state |
| persistence | predict `S_{t+k} = S_t` |
| Bayes given h | predict `argmax_j P(S_{t+k}=j ∣ S_t … S_{t-h+1})` — the exact ceiling for that conditioning set |

Majority baseline: **NORMAL, 0.7645**.

## 2. Tick horizons

| k | persistence | Bayes ∣ 1 | Bayes ∣ 3 | Bayes ∣ 5 | MI ∣ 1 (bits) | permutation null max | exceeds null |
|---|---|---|---|---|---|---|---|
| 1 | 0.8473 | 0.8473 | 0.8548 | 0.8570 | 0.3890 | 0.000002 | yes |
| 5 | 0.8103 | 0.8103 | 0.8259 | 0.8298 | 0.2876 | 0.000004 | yes |
| 30 | 0.7699 | 0.7896 | 0.7940 | 0.7977 | 0.1894 | 0.000005 | yes |
| 60 | 0.7489 | 0.7800 | 0.7838 | 0.7854 | 0.1464 | 0.000004 | yes |

Mutual information exceeds its permutation null by roughly **30,000× to
78,000×**. Statistical significance is not in question at any horizon.

Extending the conditioning history from 1 tick to 5 adds about 1 percentage
point of accuracy at every horizon — small, consistent, and in the direction
the long-memory result in Section 3 predicts.

## 3. Wall-clock horizons — where the accuracy gain dies

| horizon | persistence | Bayes ∣ 1 | MI (bits) | MI / H |
|---|---|---|---|---|
| 1 s | 0.8190 | 0.8190 | 0.3081 | 0.3044 |
| 10 s | 0.7721 | 0.7908 | 0.1925 | 0.1903 |
| 60 s | 0.7159 | **0.7633** | 0.0898 | 0.0883 |
| 300 s | 0.6831 | **0.7630** | 0.0466 | 0.0458 |

**By 60 seconds the Bayes accuracy has converged to the majority baseline**
(0.7633 and 0.7630 against 0.7645; the small shortfall is a base-rate
difference between subsamples, not a real loss). Knowing the current execution
state buys essentially **zero additional accuracy** in naming the modal state a
minute ahead.

Yet mutual information at 60 s is 0.0898 bits — still ~20,000× its null.
Both facts are true and they are not in tension: the *argmax* stops moving
because NORMAL is always the best single guess, while the *distribution* keeps
shifting. The information lives in the tail, not the mode.

## 4. What survives at long horizons — the tail

Mean spread by state: NORMAL **0.4962**, ELEVATED **0.6659**, STRESSED **0.7682**.

| horizon | base P(STR) | P(STR ∣ NORMAL) | P(STR ∣ ELEVATED) | P(STR ∣ STRESSED) | lift | E[spread ∣ NORMAL] | E[spread ∣ STRESSED] | Δ |
|---|---|---|---|---|---|---|---|---|
| 1 s | 0.0913 | 0.0155 | 0.1544 | 0.6240 | **6.83×** | 0.5127 | 0.7085 | 0.1958 |
| 5 s | 0.0908 | 0.0236 | 0.1556 | 0.5496 | 6.05× | 0.5168 | 0.6890 | 0.1722 |
| 10 s | 0.0909 | 0.0285 | 0.1555 | 0.5100 | 5.61× | 0.5192 | 0.6781 | 0.1589 |
| 30 s | 0.0907 | 0.0388 | 0.1477 | 0.4343 | 4.79× | 0.5243 | 0.6551 | 0.1308 |
| 60 s | 0.0909 | 0.0464 | 0.1396 | 0.3856 | 4.24× | 0.5281 | 0.6395 | 0.1115 |
| 120 s | 0.0904 | 0.0523 | 0.1299 | 0.3470 | 3.84× | 0.5310 | 0.6270 | 0.0960 |
| 300 s | 0.0891 | 0.0567 | 0.1233 | 0.3089 | 3.47× | 0.5334 | 0.6149 | 0.0815 |
| 600 s | 0.0874 | 0.0589 | 0.1174 | 0.2841 | **3.25×** | 0.5343 | 0.6084 | 0.0741 |

Ten minutes after observing STRESSED, the probability of still being in
STRESSED is **3.25× its base rate**, and every ratio in the lift column decays
monotonically without ever approaching 1.

The two rightmost columns are the cost-relevant form of the same fact.
Conditional on the state now, expected quoted spread 10 minutes ahead differs
by **0.074 units** between starting in NORMAL and starting in STRESSED — about
**12% of the 0.60 median spread**, and about **30% of the 0.25 round-trip
constant** that DOC-11 currently configures.

## 5. Forecast ceiling — the answer

| Question | Answer |
|---|---|
| Can the modal execution state be forecast? | Yes at short horizons — 0.857 vs a 0.765 baseline at k=1. The gain halves by k=30 and is **gone by 60 seconds**. |
| Can the probability of expensive execution be forecast? | **Yes, and much further out.** P(STRESSED) lift is 6.83× at 1 s and still 3.25× at 600 s. |
| Is it statistically real? | Yes. MI exceeds its permutation null by four to five orders of magnitude at every horizon. |
| Is it a large effect in accuracy terms? | **No.** The best possible accuracy gain over "always NORMAL" is ~9 points at one tick and ~0 at one minute. |
| Is it a usable effect in cost terms? | Measurable: 0.074 units of expected spread at 600 s, ~12% of the median spread. Whether that is material is M92's question. |

**The honest summary: execution state is highly significant and economically
small.** Anyone reading only the significance would overstate it; anyone
reading only the accuracy would miss that the tail is predictable when the mode
is not.

## 6. What this does not say

- No price, return, direction or profitability quantity was computed.
- The 0.074-unit figure is a difference in *quoted* spread, not a realised
  trading cost. Slippage and market impact remain deferred to B-03.
- 16 days, one instrument, one venue.
