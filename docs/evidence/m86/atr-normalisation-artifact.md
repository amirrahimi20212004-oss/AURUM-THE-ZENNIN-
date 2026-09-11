# M86 — MEASUREMENT AUDIT: THE ATR-NORMALISATION ARTIFACT

**This is the most consequential finding of M86 Tier 0, and it is about
Aurum's own measurement, not about the market.**

## What prompted the test

V-3 measured volume percentile against `|forward_return_atr|` and found a
*negative* correlation: −0.017 at h=3, −0.052 at h=12. ATR percentile was more
strongly negative still: −0.097 and −0.142. Read naively, that says **high
participation precedes smaller moves** — which contradicts one of the
best-established facts in finance.

The suspicion, stated before the test: `forward_return_atr` divides the forward
return by **ATR at the state**. Any feature correlated with ATR inherits a
spurious negative correlation with the normalised magnitude through the
*denominator* alone. This is M80's artifact class E ("Volatility clustering:
ATR-normalisation couples label scale to a feature — MODERATE"), which M80
catalogued but never tested.

## The test

Recompute the identical correlations against the **raw** forward return, which
contains no ATR. If the relationship is real it survives; if it is the
denominator, it inverts.

| feature | h | n | IC vs **\|raw return\|** | IC vs **\|ATR-normalised\|** | |
|---|---|---|---|---|---|
| volume percentile | 3 | 243,476 | **+0.31833** | −0.01742 | **SIGN FLIPS** |
| ATR percentile | 3 | 243,476 | **+0.33252** | −0.09739 | **SIGN FLIPS** |
| volume percentile | 12 | 243,476 | **+0.28660** | −0.05167 | **SIGN FLIPS** |
| ATR percentile | 12 | 243,476 | **+0.28898** | −0.14207 | **SIGN FLIPS** |

**Four of four cells invert.** The artifact is confirmed.

## What this means

### 1. The strongest relationship in the programme's history was being suppressed

An IC of **+0.32** between participation/volatility and the magnitude of the
next move is roughly **25× larger** than any directional effect nine milestones
of searching produced (best: −0.0136). It is volatility clustering — Engle
(1982), among the most replicated facts in empirical finance — and Aurum's
label convention was inverting it into a weak negative.

That Aurum recovers it cleanly is a **positive control**: the pipeline measures
real relationships correctly when the label does not fight them.

### 2. It does not overturn the directional findings

The ATR denominator is strictly positive, so dividing by it **cannot flip the
sign of a signed return**. Every directional IC in M76–M85 — the entire
`distance_from_prev_low` line of work, M83's Grade F, M84's break-even
arithmetic — is unaffected. Those measurements stand.

What is affected is every **magnitude** statement.

### 3. M84's timescale finding needs a footnote, not a retraction

M84 reported `atr` as the highest-mutual-information feature at every reliable
timeframe and interpreted it as *"information about the magnitude of the next
move, not its direction — volatility clustering, which cannot be traded
directionally."*

**The interpretation was right; the measurement understated it.** Those MI
figures (0.005–0.068 bits) were computed against the normalised label and
therefore measured a mixture of real volatility clustering and denominator
coupling. Measured against raw returns the relationship is far stronger. M84's
conclusion — that the most information-dense channel is non-directional and
untradeable by a directional position — is strengthened, not weakened.

### 4. It is a live constraint on M86

Every pillar that measures a *magnitude* — spread expansion, liquidity
withdrawal, volatility supply and demand, absorption — must decide its label
normalisation deliberately. Using an ATR-normalised label to study a
volatility-correlated feature builds the inversion in from the first line.

**Rule for M86:** magnitude studies use raw returns; directional studies may use
ATR normalisation, which is safe for sign but not for size. Any study reporting
both must report which label produced which number.

## Status

| | |
|---|---|
| Artifact class | **E** — confirmed, previously catalogued but untested |
| Directional findings affected | **None** |
| Magnitude findings affected | **All** |
| Edge-source class of the recovered relationship | **G — Structural Market Behaviour** (volatility clustering) |
| Tradeable directionally? | **No.** IC vs *signed* return is +0.004 and −0.0002. |
