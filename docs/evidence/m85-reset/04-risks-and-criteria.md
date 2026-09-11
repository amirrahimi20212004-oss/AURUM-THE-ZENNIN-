# M85 RESET — PART 4: SUCCESS CRITERIA AND FAILURE MODES

## Success criteria, fixed in advance

The brief's criterion is qualitative: *Aurum succeeds when it can answer "which
participant created this move?" before "where does price go next?"* That is the
right north star and it is not falsifiable on its own. Three quantitative
criteria are added so the programme can tell whether it is working before
another nine milestones have passed.

| # | criterion | threshold | why this number |
|---|---|---|---|
| **S-1** | A participant-derived signal reaches the break-even IC on a measured-friction instrument | **IC ≥ 0.047 at 60 min**, or the equivalent at its own horizon | Part 0's arithmetic. ~4× the best OHLC result. |
| **S-2** | The signal's conditional-mean profile is **monotone** across deciles | ≥ 7 of 9 monotone steps | M83's survivor failed here at 4 of 9 — chance is 4.5. An IC without monotonicity is untradeable regardless of size. |
| **S-3** | A finding is classified A–G, **not H or I**, by its own discriminating test | one milestone maximum in class I | Pillar 7. Seven of fifteen M76–M84 failures were measurement artifacts. |

**A finding that clears S-1 but fails S-2 is not an edge.** M83's entire Grade F
verdict turned on this, and it is the lesson most likely to be forgotten when a
new data surface produces its first exciting correlation.

## Stopping rules, also fixed in advance

The programme's most expensive failure was not being wrong — it was taking nine
milestones to find out. Each pillar carries a pre-registered abandonment
condition:

| pillar | abandon if |
|---|---|
| Volume | V-1 returns a flat profile across volume deciles **and** V-3's IC is below 0.02 |
| Regime transitions | Pre-transition features drawn from outside the classifier's input set separate no better than matched controls |
| COT | The block-permutation ceiling at available n exceeds any plausible IC — **check this before acquiring**, not after |
| Cross-market | No series leads gold at a lag stable across years and robust to coarsening |
| Microstructure | Q-1 shows the effect persists on mid-quotes **and** Q-2 measures friction above the break-even threshold — the effect is real and still unaffordable |
| Order flow | O-1's absorption effect fails the aggregation or replication audit |

**Each of these is checkable before the next pillar is funded.**

## Failure modes specific to this direction

### 1. Participant inference laundered into observation

The highest-probability repeat of the M80 error. "Dealers are short gamma" is an
estimate under assumptions about who holds what; "aggressive buy volume" is an
inference from a tick rule. Stored without its confidence and assumption set,
either becomes a fact within one milestone and a contaminated feature within two.

**Mitigation:** L-C values carry inference confidence and assumption set as
required fields, and L-C may never be joined to a label without its L-B
provenance.

### 2. Mechanism as post-hoc narrative

Pillar 7's taxonomy can become a labelling exercise where whatever is found gets
called "dealer behaviour" because dealers exist. This is what M76 did with
impulse exhaustion — a plausible mechanism, a real-looking gradient, and M77
showed the gradient was volatility and the mechanism was decoration.

**Mitigation:** the discriminating tests in Part 2 are pre-registered per class.
A classification with no passed discriminating test is class **I**, and class I
expires after one milestone.

### 3. Breadth as a multiplicity engine

Pillar 9 at 200 instruments is 200 chances to find noise. EDC-01 already
produced the small version — a sample-size illusion read as a finding.

**Mitigation:** size-matched nulls that scale with instrument count; sign
consistency rather than mean |IC|; a pre-registered instrument list; and
cross-instrument *return* correlation, since 200 instruments sharing one macro
driver is one bet.

### 4. Friction growing faster than edge

Futures and options carry spreads, margin, roll and assignment costs Aurum has
never modelled. A signal that clears break-even on gold spot may not on COMEX.

**Mitigation:** audit 9 requires friction **measured on the traded instrument**.
M83 already made this error's cousin, and the artifact looked like the best
result in the programme.

### 5. The record evaporating again

M85's reproducibility audit found 41 evidence documents and ~130 analysis
scripts existing only in an ephemeral directory; five claims — including the
most-replicated finding in the programme — cannot be re-run by anyone.

**Mitigation:** a milestone is not complete until its evidence and the scripts
that produced it are committed. M83 and M84 met this; nothing before them did.

## What would make this direction succeed where the last one failed

The honest case for the reset, stated without inflation:

**The previous surface was exhausted in a specific, measurable way.** Break-even
needs 18×–357× more explained variance than OHLC features produce; more data
widens the gap; the affordable horizons need 20–244 years of history. That is
not a claim that no edge exists — it is a claim that *this* surface cannot
produce one, and it is quantified.

**The new surface is not obviously exhausted**, because it has never been
examined. Aurum has never seen a quote, a trade direction, an open interest
figure or a positioning report. The most informative single measurement
available — recomputing the surviving relationship on mid-quotes — has never
been possible.

**But the bar is unchanged and it is high.** A participant signal must be ~4×
stronger than anything nine milestones produced, and it must be monotone. The
reset is justified because the question is genuinely open, not because the
answer is likely to be favourable.

**And one result from the old surface transfers directly:** the formula audit.
Predicting a feature-label correlation's sign from algebra before touching data
cost nothing and caught the largest error in the programme's history. It should
run on every feature in every pillar, before acquisition rather than after.
