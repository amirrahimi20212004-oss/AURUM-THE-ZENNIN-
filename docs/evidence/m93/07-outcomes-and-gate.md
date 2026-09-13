# M93 Parts 7 & 8 — Success Conditions and Decision Gate

All four outcomes are defined **before** recording begins, with their triggering
evidence, interpretation, next milestone and programme impact. **[FACT]** M92's
precedent: a pre-registered decision rule that did not fire was reported as
not having fired rather than quietly adjusted.

---

## Part 7 — The four outcomes

### Outcome A · Order-book state carries measurable information beyond price

**Trigger, all required:**
1. Part 2 gate passed — `L20_agreement ≥ 99.9%`, all four tiers
2. **≥1 treatment feature (F2, F3, F4, F6, F7, F13, F14)** clears BH-FDR
   q = 0.05 **and** its effect-size floor (`I ≥ 0.01 bits`, or `ΔH/H ≥ 0.01`)
3. All four negative controls below 50% of the real statistic (KR-6)
4. The result holds on **≥80% of days** in the window, reported per-day

**Interpretation** Order-level data contains information that aggregated price
data does not, on BTC-USD, at these horizons, over this window. **Nothing about
exploitability, cost survival, or transfer to another asset class.**

**Next milestone** M94 — *Horizon and Decay Characterisation*: over what horizon
does it persist, and does it survive **measured** execution costs? **[FACT]**
M92 retracted the 0.25 friction constant and measured 0.60; M94 uses the measured
figure and no other.

**Programme impact** The order-book thesis is **supported**. The LSE MBO
purchase becomes a narrow question with a measured prior instead of an
assumption, and Part 8 Decision 2 activates.

### Outcome B · Information exists but is too short-lived for Aurum

**Trigger:** Outcome A's conditions met **only at h = 1 s**, with nothing
clearing at 5 s, 30 s or 60 s.

**Interpretation** The information is real and lives inside a latency band
Aurum cannot reach. **[FACT]** Aurum runs in a cloud container with no
colocation, no direct feed and no exchange membership.

**This is the single most likely positive outcome.** [INFERENCE] Book-derived
information is concentrated at sub-second horizons, which is precisely why
firms spend on colocation.

**Next milestone** M94′ — *Execution-Cost Application*: an effect unusable as a
signal may still be usable as a **cost-model input**, improving placement for
trades taken for other reasons. That is what F-10 already is.

**Programme impact** The thesis is **supported but not actionable as alpha**.
**MBO is not purchased for alpha.** Aurum's realistic position is measurement
and cost modelling, not prediction — and that should be stated plainly rather
than described as a partial success.

### Outcome C · No measurable information survives controls

**Trigger:** Part 2 gate passed, and **no** treatment feature clears both
significance and its effect-size floor with clean controls, at any horizon.

**Interpretation, and it must not be softened:**

> Aurum has now tested the price path exhaustively (Phase 1, M76–M92) and the
> order book on **perfect, free, order-level data** (M93), and found neither
> carries information it can detect. **Phase 3's founding premise — that
> remaining edge must come from execution behaviour — is falsified.**

**[INFERENCE]** This is a weaker negative than a positive would be a positive:
finding nothing in crypto does not prove nothing exists in FX. But it is the
most microstructurally chaotic, least efficient, least policed market available,
and it was tested with perfect data. The prior that institutional FX with worse
data would yield more is low enough to act on.

**Next milestone** None in this direction. Redirect to execution measurement
(the Phase 2 M94/M95 cost-surface work) or, if the business permits, to
liquidity provision at small scale — the only route to the six measurements
Part 5 of Phase 3 identified as permanently blocked.

**Programme impact** **The order-book thesis closes. MBO is refused.** Aurum is
not in the prediction business.

### Outcome D · Reconstruction is unreliable

**Trigger:** Part 2 gate fails at any tier — `L20_agreement < 99.9%`, replay
not byte-identical, an independent rebuild disagrees, or any of the ten
adversarial faults is absorbed silently.

**Interpretation** The blocker is Aurum's pipeline, not the market. **No
statement whatsoever is made about information content**, because on an
unvalidated book such a statement is unfalsifiable — which is exactly the M86
Phase 1 failure, where a test ran on data that made it incapable of failing.

**Next milestone** M93-R — *Reconstruction Remediation*. Fix, re-validate,
re-run. The recorded data is retained; only the engine changes.

**Programme impact** Neutral on the thesis, **strongly negative on the MBO
purchase**: an organisation that cannot reconstruct a free book correctly should
not buy an expensive one. **[FACT]** This is the dominant risk the Phase 3
analysis identified — Aurum has never processed order-level data.

---

## Part 8 — Decision gate

**Exactly one recommendation is produced at milestone completion.** The mapping
is fixed now.

| Outcome | Recommendation | Condition |
|---|---|---|
| **A** | **2 · Acquire institutional-grade MBO data** | Effect clears at **h ≥ 5 s** — i.e. outside pure latency — **and** survives measured friction in the M94 follow-up |
| **A** (h ≥ 5 s but fails cost) | **1 · Expand into execution microstructure research** | Information is real and durable but not directly tradeable; pursue it as cost modelling and TCA |
| **B** | **1 · Expand into execution microstructure research** | Sub-second only. **Do not buy MBO.** Apply as a cost-model input |
| **C** | **3 · Abandon the order-book thesis** | No feature clears with clean controls |
| **D** | **Neither — remediate first** | Gate failed; no thesis conclusion is drawn |

### Evidence that triggers each decision, stated in advance

**Decision 1 — expand into execution microstructure**
> ≥1 treatment feature clears FDR **and** its effect-size floor, on ≥80% of
> days, with all controls under 50%; **and** the effect either lives at h < 5 s
> (unreachable as alpha) or fails the measured-cost bar. Value is real and is a
> cost-model input.

**Decision 2 — acquire MBO**
> The above, **plus** the effect clears at **h ≥ 5 s**, **plus** it survives
> measured friction of 0.60 price units at the relevant horizon. **[FACT]** That
> number is M91-corrected; the 0.25 configured constant was retracted in M92 and
> may not be used. Only then does the purchase rest on a measurement.

**Decision 3 — abandon the thesis**
> Part 2 gate passed and **zero** treatment features clear on any target at any
> horizon with clean controls. Reported as falsification of Phase 3's premise,
> in those words.

**Decision 4 — return to alternative domains**
> Reached **only via Decision 3**, and only after recording that the order-book
> thesis was closed by measurement. The candidate domains are already ranked —
> Phase 2 put Volatility at 7/10 and Participant at 4/10 on information gain.

### What cannot trigger a decision

- A feature clearing significance but **not** its effect-size floor. **[FACT]**
  M92 measured MI at 30,000× its null with **zero** accuracy gain; significance
  alone is not evidence at these sample sizes.
- A result on **fewer than 80%** of days. Per-day results are published whatever
  they show.
- Any result from the **sealed holdout** if T1–T3 were null — the seal is not
  broken in that case, and its absence is recorded.
- A result computed on any interval containing a **sequence gap**.
