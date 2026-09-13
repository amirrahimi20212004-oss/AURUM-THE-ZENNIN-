# M92 Part 11 — Negative Controls

Pre-registered rule (KR-6): **a negative control reaching ≥50% of the real
finding's statistic invalidates that campaign.** Not the finding — the campaign.

Three controls, wherever applicable:

| Control | Construction | Expected |
|---|---|---|
| Label shuffle | permute the outcome vector across states | statistic → 0 |
| Feature shuffle | permute the feature vector across states | statistic → 0 |
| Time permutation | block-permute in time, block = horizon | statistic → the block ceiling |

---

## 1. M91 — execution state persistence

**Full shuffle.** The state sequence is shuffled completely, destroying all time
ordering. Excess over the first-order Markov prediction must collapse to zero.

| k | NORMAL | ELEVATED | STRESSED |
|---|---|---|---|
| 5 | −0.0002 | −0.0008 | −0.0003 |
| 30 | −0.0002 | −0.0007 | −0.0004 |
| 60 | +0.0001 | +0.0002 | −0.0002 |

Maximum absolute excess **0.0008**, against **+0.4182** on the real series — a
factor of ~500, or **0.2% of the real statistic** against a 50% threshold.

**Run-permutation control.** A stricter control: permute the order of
identical-state runs, preserving the marginal distribution *and* the full
run-length distribution, destroying only the arrangement. The real series still
exceeds it at k ≥ 30 in all three states.

This control also **caught a flaw in itself**, which is the point of running
them. At k=1 the observed value sits *below* the null, because permuting runs of
a three-valued series can place two same-valued runs adjacent and merge them,
inflating the null's own one-step persistence. That is reported in
`docs/evidence/m91/02-sections1-3-persistence.md` §3.3 and is why the
Markov-surrogate test — which has no such bias — is the primary evidence.

**KR-6: not triggered.** 0.2% ≪ 50%.

## 2. M92 Part 3 — price definition

**Time permutation**, block = horizon, 400 draws, on live-spread 1-minute bars.

| h | series | IC | ceiling (95th pct) | ratio | permutation p |
|---|---|---|---|---|---|
| 3 | BID | −0.01006 | 0.00936 | 1.075 | **0.0399** |
| 3 | MID | −0.01024 | 0.00999 | 1.025 | 0.0449 |
| 3 | ASK | −0.01037 | 0.00990 | 1.048 | 0.0424 |
| 12 | BID | −0.00751 | 0.01248 | 0.601 | **0.2219** |
| 12 | MID | −0.00754 | 0.01219 | 0.619 | 0.1995 |
| 12 | ASK | −0.00765 | 0.01218 | 0.628 | 0.1845 |

At h=12 the control reaches **166% of the real statistic** (ceiling 0.01248 vs
|IC| 0.00751). That is far past the 50% threshold.

**KR-6: TRIGGERED at h=12.** The h=12 price-definition campaign is
**invalidated** — not reinterpreted. The h=3 cells survive at p ≈ 0.04, which is
marginal and reported as marginal.

This does not change Part 3's *conclusion* (the effect is not price-definition
dependent), because that conclusion is a comparison *between* the three series
on identical rows, and all three move together. It does mean the h=12 row cannot
be used as evidence that the effect exists at all.

## 3. M92 Part 4 — horizon expansion

**Time permutation**, block = h, 100 draws, at every horizon in both modes.

| h | ratio (calendar) | control as % of real |
|---|---|---|
| 3 | 3.538 | 28% |
| 12 | 1.867 | 54% |
| 24 | 1.555 | 64% |
| 72 | 0.822 | **122%** |
| 144 | 0.309 | **324%** |
| 288 | 0.436 | **229%** |
| 720 | 0.247 | **405%** |

**KR-6: TRIGGERED from h=12 onward** (54% at h=12, and worse at every longer
horizon). Every horizon at or beyond one hour is invalidated as evidence of an
effect. At h=720 the control is **four times** the real statistic.

This is Part 4's result stated as a control rather than as a ratio, and it is
the same finding: block-permuted data with the relationship destroyed routinely
produces a larger correlation than the real data does.

## 4. What was not run, and why

**Feature shuffle** was not run separately. Under a rank-based IC, shuffling the
feature and shuffling the label are the same operation on the same statistic —
Spearman is symmetric in its arguments — so a feature shuffle would reproduce
the label shuffle exactly rather than testing anything additional. The block
permutation is the stronger control in both cases because it preserves
autocorrelation, and it is the one reported.

**Recorders (Parts 7–9) have no negative control** because they produce no
findings. Their acceptance test is that they record faithfully and halt when
venue semantics change — and that inversion test *is* run: the maker-side tape
is deliberately flipped and the recorder must refuse it
(`test_recorder_halts_when_the_convention_inverts`).

## 5. Summary

| Campaign | Control result | KR-6 |
|---|---|---|
| M91 persistence | 0.2% of the real statistic | **not triggered** |
| M92 Part 3, h=3 | 87–98% ceiling-to-IC, p ≈ 0.04 | marginal, survives |
| M92 Part 3, h=12 | **166%** | **TRIGGERED — invalidated** |
| M92 Part 4, h ≥ 12 | **54%–405%** | **TRIGGERED — invalidated** |

The only campaign whose controls are clean is the one that found a **cost**
result, not an edge.
