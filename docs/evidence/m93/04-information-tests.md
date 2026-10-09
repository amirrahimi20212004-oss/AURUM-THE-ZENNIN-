# M93 Part 4 — Information Content Tests

**The question:** does an order-book feature carry information **beyond what
price already carries**?

Not "does it predict". Not "is it tradeable". The design measures incremental
information and stops there.

---

## 0. The lesson that shapes every threshold here

**[FACT]** M92 measured mutual information between execution state now and later
at **30,000–78,000× its permutation null** — and the Bayes accuracy gain over a
naive majority rule was **zero by 60 seconds**. Both were true. The distribution
shifted while the modal prediction did not.

**Consequence: significance is not the test.** At n in the tens of millions,
every real effect is significant and most are worthless. **Every test below
carries a pre-registered effect-size floor as well as a significance
threshold, and a feature must clear both.**

## 1. Controls and treatments — the split that makes this a real test

**[FACT]** From Part 3's dependency table, five features are computable from
data Aurum already holds. They are the **baseline**, not the finding.

| Set | Features | Role |
|---|---|---|
| **Z — price baseline** | F1, F9, F11, F12, F16 + lagged mid returns, realised vol | what price already tells us |
| **X — order-level treatment** | **F2, F3, F4, F6, F7, F13, F14** | what only order-level data tells us |
| **W — trade-tape** | F5, F10, F15 | intermediate; available without order IDs |

**Every headline test conditions on Z.** A book feature that beats a raw null
but adds nothing over Z has demonstrated only that the book correlates with
price, which is not in question.

## 2. Targets — none of them directional strategy

| Target | Definition | Why |
|---|---|---|
| **Y1** | mid-price change over h | information content about price. **Measuring predictability is not proposing a trade**, and no position, sizing or rule is derived from it anywhere in M93. |
| **Y2** | spread state (F12) at t+h | execution cost — F-10's territory, extended |
| **Y3** | realised volatility over (t, t+h] | the channel where Aurum's only large effect lives |
| **Y4** | trade intensity over (t, t+h] | liquidity demand |

Horizons **h ∈ {1s, 5s, 30s, 60s}**, fixed now.

## 3. Tests

### T1 · Conditional mutual information — the primary test

**H₀:** `I(X ; Y | Z) = 0` — the book feature adds nothing beyond price.
**H₁:** `I(X ; Y | Z) > 0`.

**Estimator** Equal-frequency binning, 8 bins per variable, `Z` reduced to its
first 3 principal components to keep the conditioning cell count tractable.
Bin count and component count are **frozen now** (Part 5).

**Null** Block permutation of `X` with block = h, preserving autocorrelation;
400 draws. p = (#{null ≥ observed} + 1) / 401.

**Thresholds, both required:**
- significance: **BH-FDR q = 0.05** across the whole family (§4)
- effect size: **`I(X;Y|Z) ≥ 0.01 bits`** — declared now, before measurement

**[INFERENCE]** 0.01 bits is ~1% of the entropy of a 3-state target. Below that,
M92's experience says the modal prediction will not move.

### T2 · Conditional entropy reduction

**H₀:** `H(Y | Z, X) = H(Y | Z)`.
**Statistic:** `ΔH = H(Y|Z) − H(Y|Z,X)`, reported in bits **and** as a fraction
of `H(Y)`.
**Threshold:** `ΔH / H(Y) ≥ 0.01`.
**Purpose** T1 and T2 are algebraically related; T2 is reported because *fraction
of entropy explained* is interpretable in a way that raw bits is not, and M92
showed that is where over-claiming happens.

### T3 · Partial correlation

**H₀:** `ρ(X, Y · Z) = 0` — Spearman partial correlation.
**Null:** block permutation, same blocks as T1.
**Threshold:** significance by FDR **and** `|ρ| ≥ 0.02`.
**Purpose** Linear/monotone cross-check on T1. A feature significant under T1 and
null under T3 has a non-monotone relationship, which must be reported as such —
**[FACT]** M83's archived finding was exactly this shape: a hump read as a
gradient.

### T4 · Permutation feature importance, out-of-sample

**H₀:** permuting `X` does not degrade out-of-sample predictive loss.
**Protocol:** a single frozen model class (gradient-boosted trees, depth 4, 200
trees, no tuning — all hyperparameters frozen now), trained on `Z` alone versus
`Z ∪ X`, evaluated on a **forward-in-time holdout** never touched during
development.
**Statistic:** loss reduction, and per-feature permutation importance.
**Threshold:** `Z ∪ X` must beat `Z` on the holdout by ≥ **1% relative loss**.

**Guard:** T4 is the only test involving a fitted model and is therefore the
most fishable. It runs **once, on the locked holdout, after T1–T3 are reported**.
If T1–T3 all return null, **T4 does not run at all** — fitting a model to data
already shown to be uninformative is how a programme talks itself into an edge.

### T5 · Negative controls — run for every feature, always

| Control | Construction | Expected |
|---|---|---|
| Label shuffle | permute `Y` | statistic → 0 |
| Feature shuffle | permute `X` | statistic → 0 |
| Time permutation | block-permute, block = h | → the block ceiling |
| **Synthetic book** | reconstruct from a **randomised event log** preserving event-type and size marginals | → 0 |

**KR-6 applies:** any control reaching **≥50%** of the real statistic
invalidates that campaign. **[FACT]** In M92 this fired twice — the block
permutation reached 166% of the real statistic at h=12 and 405% at h=720 — and
both campaigns were reported as invalidated rather than reinterpreted.

The **synthetic book** control is new for M93 and is the one that catches a
reconstruction artifact masquerading as structure.

## 4. Multiple testing

**Family size, fixed in advance:**

```
7 treatment features (X)  ×  4 targets  ×  4 horizons  =  112 primary tests
3 trade-tape features (W) ×  4 targets  ×  4 horizons  =   48 secondary
                                                   total 160
```

**Correction:** Benjamini–Hochberg FDR at **q = 0.05**, applied **once, to all
160 p-values together**. Not per-feature, not per-target, not per-horizon —
those partitions are themselves a researcher degree of freedom.

Reported for every test: raw p, BH-adjusted p, effect size, effect-size floor
pass/fail, and all four control values. **The full 160-row table is published
whatever it shows**, so that nothing can be selected after the fact.

**Expected false positives under the null:** 160 × 0.05 = **8 features would
clear significance by chance alone.** This is precisely why the effect-size
floor is mandatory, and why 8 is stated here before any test is run.

## 5. What a positive result means, and does not

A feature clearing FDR **and** its effect-size floor **and** all four controls
demonstrates: *this order-book quantity carries information about this target
beyond what price carries, at this horizon, on BTC-USD, over this window.*

It does **not** demonstrate that the information is exploitable, survives
execution costs, transfers to another asset class, or persists. Those are
separate questions and M93 answers none of them. **[FACT]** M92 established the
distance between the two: an effect significant at 30,000× its null was
economically worth 0.074 price units at a 10-minute horizon.
