# M84 PHASE 3 — COUNTERFACTUAL AUDIT

For each counterfactual: **would any M83 failure likely survive** if Aurum had
possessed it? Scored None / Low / Moderate / High.

M83's failures, to be precise about what has to survive:
- **F1** sign reversal in XAU/USD's `london_ny_overlap` (+0.00282, n=38,084)
- **F2** sign reversal by market type (OTC −0.015 vs exchange +0.006, both horizons)
- **F3** non-monotone decile profile (4 of 9 descending steps against 4.5 by chance)
- **F4** economics: 4.2×–11.9× short of measured friction at h=12

---

## 1. Full bid/ask history — **LOW**

**What it would have changed.** M83's mechanism finding is currently an
inference from lag-1 return autocorrelation: bounce present on OTC, absent on
NAS100, effect reverses exactly where bounce is absent. Quotes would make that
a direct measurement instead of a proxy, and would replace the **assumed** 0.15
spread with a measured one.

**Why the failures still survive.** Bid/ask would *explain* F1–F3 better, not
reverse them. The Roll probe already predicted the categorical result correctly
without quotes and it held. A measured spread bears only on F4 — and the gap
there is 4.2× at h=12. Friction is 0.15 spread + 0.10 measured slippage; even a
spread of **zero** leaves 0.10 of friction and a 1.7× shortfall at h=12.

**Where it is not Low.** At h=72 the measured shortfall is 2.1×. A spread of
0.05 rather than 0.15 would put friction at 0.15 and the shortfall at ~1.3×.
That is the one place a spread measurement could move a verdict, and it is the
reason this is Low rather than None.

## 2. Level-2 depth — **NONE**

**What it would have changed.** Depth makes "liquidity sweep" definable. M78
listed it as a concept; M80 recorded it as *undefinable, not merely unmeasured*.

**Why nothing survives.** F1 and F2 are sign reversals across a session and
across a market type. F3 is the shape of a conditional mean. None of the three
is a question about depth, and depth does not enter the friction arithmetic that
produces F4. Depth would start a different programme; it would not rescue this
one. Scoring it above None would be wishful.

## 3. Tick data — **LOW**

**What it would have changed.** Tick data resolves the intra-bar path. That is
directly relevant to the one M77 finding that never failed: ~46% of stops
overshoot by ≥0.15R, consuming 41–96% of net loss. Aurum currently *infers*
overshoot from fills; ticks would let it be measured and modelled.

**Why the failures still survive.** Every M83 failure is a property of a 5m
feature against a forward return. Refining what happened *inside* a bar does not
change the correlation between bars. Tick data improves the execution model —
which is where Aurum's only trustworthy findings already live — and leaves the
signal audit untouched.

## 4. Volume profile — **MODERATE**

The strongest counterfactual available, and the only one above Low.

**What it would have changed.** M83's central mechanism is a liquidity ordering:
the effect is largest in `none` (IC −0.0586, thinnest quote traffic) and absent
in `london_ny_overlap` (−0.0011, deepest hours). That ordering is currently
measured **only through session as a proxy**. Volume measures it directly and
continuously rather than in five buckets.

It bears on **F3** specifically. A hump-shaped conditional mean is consistent
with two opposite-signed sub-populations superposed. Volume is the most natural
variable to separate them, and M83 explicitly could not decompose the hump
because doing so would have been discovery.

**Why it is Moderate and not High.** It cannot touch **F4** — the required-IC
gap is a property of friction and outcome variance, and no conditioning variable
changes either. A conditioning variable that rescued F3 would still have to
clear 4.2×. And the prior is bad: 0 of ~1,020 EDC-02 cells and 0 of 130 M81
cells beat their pre-registered bar. Nothing Aurum has conditioned on has ever
helped.

**The sharp point.** Aurum did not need to acquire this. Volume is already in
the database, populated on all 247,737 XAU/USD 5m candles, and was used in
**none** of M76–M83. The counterfactual is not "if Aurum had bought volume" —
it is "if Aurum had looked at what it already had."

## 5. Economic calendar — **LOW**

**What it would have changed.** Scheduled events are the one partition never
tested. DOC-12 specifies news blackout rules; no calendar module exists anywhere
in the source tree, so the rules are unimplementable as written.

**Why the failures still survive.** M83 Phase 5 found the effect *regime-
independent* — it does not care about market state. A calendar adds another
state partition to a programme in which no partition has ever strengthened
anything. It would let event windows be excluded from the economics, which
trims noise rather than adding edge.

---

## Summary

| Counterfactual | Score | Would any M83 failure survive? |
|---|---|---|
| Full bid/ask history | **Low** | Yes — all four. Explains F1–F3 better; only touches F4 at h=72. |
| Level-2 depth | **None** | Yes — all four, untouched. |
| Tick data | **Low** | Yes — all four. Improves the execution model, not the signal. |
| Volume profile | **Moderate** | F1, F2, F4 survive. **F3 might not** — and it was available all along. |
| Economic calendar | **Low** | Yes — all four. Conditioning has never helped in this corpus. |

**No counterfactual scores High.** The information Aurum lacked is not what
caused M83 to fail. The closest call — volume — was never missing.
