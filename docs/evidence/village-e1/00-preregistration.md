# E1 — Does Game-Based Configuration Beat Config Files?

**Pre-registration. Written before any participant is recruited and before any
instrument is built. Committed as the start signal; the commit SHA is the
timestamp.**

**Hypothesis under test:**
> Humans configure AI systems more effectively through game mechanics than
> through configuration files.

**Domain:** coding agents. **Design:** within-subject crossover, N = 36.
**Budget:** £4,240 against a £5,000 cap. **Duration:** 30 days.

---

## 0. Three things that must be said before the design

### 0.1 The budget does not cover building the instrument

[FACT] £4,240 covers **running** the experiment: participants, recruitment fees,
eval compute. It does **not** cover engineering both interfaces and the eval
harness. At any contractor rate, that build alone exceeds the entire £5,000 cap.

**The £5,000 is viable only if the founder builds both arms themselves.** If
that is not true, the experiment is not affordable as specified and the honest
response is to say so rather than to shrink the science until it fits.

### 0.2 What this design can and cannot resolve

| | |
|---|---|
| Detectable paired effect at N = 36, α = .05, power = .80 | **dz = 0.467** |
| Can detect | a **medium-to-large** interface effect |
| Can prove absent (TOST) | any effect **inside ±0.467 dz** |
| **Cannot distinguish** | **a small real effect from no effect** |

[INFERENCE] If the true effect is dz ≈ 0.2, this experiment returns
"inconclusive" and **that must be reported as underpowered, never as a null.**
Detecting dz = 0.2 between subjects needs N ≈ 800 and is not a 30-day study.

### 0.3 Retention cannot be measured in 30 days

One of the four requested metrics is not obtainable at this duration. What the
design measures is a **14-day voluntary-return signal** — a leading indicator.
It is reported as such and **no retention claim may be made from it.**

---

## 1. Stage 0 — Validate the instrument before recruiting anyone

**Days 1–5. £269. No participants.**

Aurum's most expensive repeated lesson is that measurement failure outranks
hypothesis failure. Before asking whether an interface helps someone choose a
configuration, establish that **configuration choice affects anything at all on
this task suite.**

| Check | Method | Threshold |
|---|---|---|
| **S0-1 · Config sensitivity** | 16 deliberately spread configs × 12 tasks × 40 trials | **between-config SD of pass rate ≥ 2 × eval SE** |
| **S0-2 · Eval reliability** | Split-half correlation of task-suite score | **r ≥ 0.80** |
| **S0-3 · Task-set equivalence** | Sets A and B (used in the two crossover blocks) | mean pass rates within **3 pp**, overlapping 90% CIs |
| **S0-4 · Option-space parity** | Enumerate configs reachable from each arm; assert set equality against the shared IR | **exact match, mechanically verified** |

### S0-1 is a hard kill gate

> **If between-config SD < 2 × eval SE, STOP. Do not recruit.**
>
> It would mean configuration choice does not move outcomes on this suite. No
> interface can help a user make a choice that does not matter, and the
> experiment would measure nothing at any N. Fix the task suite or change the
> domain.

### S0-4 is the control the whole experiment rests on

If the game exposes a smaller option space than the config file, a game win is
**restriction beating freedom**, not **game mechanics beating config files**.
That is a different — and much weaker — claim.

Both arms compile to the **same intermediate representation**. Parity is
asserted by enumerating the reachable IR set from each arm and requiring exact
equality. [OPINION] Any experiment of this shape that skips this check is
uninterpretable regardless of its result.

### Eval trial count — and what noise costs

[FACT] Measurement noise does not merely add error; it spends sample.

| Trials per config | Eval SE | Share of sample spent cancelling noise | Cost / 160 configs |
|---|---|---|---|
| 1 | 0.1443 | **67.6%** | £67 |
| 5 | 0.0645 | 29.4% | £336 |
| **8 (chosen)** | **0.0510** | **20.7%** | **£538** |
| 20 | 0.0323 | 9.4% | £1,344 |

**k = 8** is the pre-registered value: it holds wasted power near 20% while
leaving budget for participants, who are the scarcer resource. Configs are
content-addressed, so identical configs across participants are evaluated once.

---

## 2. Design

### Arms

| | |
|---|---|
| **Arm G** | Game interface — visual state, unlock structure, progress feedback |
| **Arm C** | Config file — schema-validated YAML with inline documentation and autocomplete |

**Both compile to the identical IR** (S0-4). Arm C is built to be *good*, not a
straw man: schema validation, completion, and docs. [OPINION] Beating a
deliberately bad control proves nothing and everyone reading the result will
know it.

### Crossover, counterbalanced

Each participant does both arms on matched task families, order assigned by
Latin square. Within-subject removes between-person variance, which is what
makes N = 36 viable at all — the same power between subjects would need N ≈ 150.

```
Block 1 (30 min)   Block 2 (30 min)   Transfer (20 min)
Arm G on tasks A   Arm C on tasks B   neutral interface, new workload
Arm C on tasks A   Arm G on tasks B   neutral interface, new workload
```

### The transfer test — the sharpest falsifier in the design

After both blocks, participants configure an agent for a **new workload** in a
**neutral interface** — a plain form that is neither game nor YAML.

This separates two hypotheses that the primary outcome cannot:

| | |
|---|---|
| The game **teaches** | game-arm participants transfer better → they learned something portable |
| The game is a **crutch** | game arm produces better configs but transfers no better → the interface carries the user, and the claim *"humans configure more effectively"* is **false** even if performance is higher |

[OPINION] This costs 20 minutes per participant and is the only part of the
design that can distinguish a teaching tool from a slot machine.

---

## 3. Outcomes

### Primary — one test, pre-registered

> **Held-out pass rate of each participant's final configuration**, paired
> within participant (Arm G − Arm C), on a task set never shown during the
> session.

Held-out because a suite the participant iterated against measures overfitting.

### Secondary — BH-FDR at q = 0.05 across all six

| # | Measure | Direction |
|---|---|---|
| S1 | **Transfer-test score** | higher = game teaches |
| S2 | Cost per solved task (£) | lower = better |
| S3 | Median latency per task | lower = better |
| S4 | Configurations tried per block | process measure, no direction |
| S5 | Self-reported understanding (post-block, validated 5-item scale) | higher = better |
| S6 | **Voluntary return sessions over 14 days** | leading indicator only |

**S1 is the most consequential secondary.** A positive primary with a null S1
triggers gate G-B below, which is a materially different business.

### Effect-size thresholds, fixed now

| Quantity | Value | Basis |
|---|---|---|
| **SESOI** (smallest effect worth building on) | **dz = 0.40**, ≈ **+5 pp** pass rate | [OPINION] below this, an interface rewrite is not worth a company |
| Significance | α = .05 two-sided, primary | |
| Power | 0.80 | |
| Equivalence bounds (TOST) | **±0.467 dz** | the most N = 36 can establish |

[FACT] **Honest mismatch:** SESOI (0.40) sits just inside the provable
equivalence bound (0.467). The design is therefore **marginally underpowered for
the equivalence claim** as well as for small effects. Stated now rather than
discovered at analysis.

---

## 4. Controls

| Threat | Control |
|---|---|
| **Option-space confound** | S0-4 mechanical IR parity check |
| **Order / learning effects** | Latin-square counterbalancing; order tested as a factor |
| **Carryover** | Matched-but-distinct task families A/B, validated equivalent in S0-3 |
| **Scorer bias** | Outcome is automated test execution. No human scores anything. |
| **Demand characteristics** | Both interfaces presented as **candidate designs under evaluation**. The sponsor's preference is never disclosed. Facilitator reads from a script. |
| **Prior YAML fluency** | Measured at intake; pre-registered covariate |
| **Novelty effect** | Acknowledged and **not controllable** at this duration — a known limitation, flagged in every result |
| **Selection** | Recruit practising software engineers, ≥1 year professional experience; exclude anyone who has seen the game |
| **Experimenter degrees of freedom** | Every parameter in this document is frozen; analysis script written and committed before data collection |

---

## 5. Analysis

Written and committed **before** Stage 2 begins.

1. Paired *t*-test (or Wilcoxon if normality fails a pre-registered
   Shapiro–Wilk at p < .01) on the primary.
2. **TOST equivalence** against ±0.467 dz, run **always** — not only when the
   primary is non-significant. A non-significant *t*-test does not establish the
   null; only the equivalence test does.
3. Order tested as a factor. A significant order effect invalidates the
   crossover and the analysis falls back to first-block-only, between-subjects
   — which has **N = 18 per arm and detects only dz ≈ 0.94.** That fallback is
   reported as near-uninformative.
4. Secondaries under BH-FDR at q = .05, all six reported whatever they show.
5. Effect sizes with 95% CIs everywhere. **No result is reported as a bare
   p-value.**

---

## 6. Decision gates

Exactly one gate fires. Mapping fixed now.

| Gate | Evidence | Interpretation | Action |
|---|---|---|---|
| **G-A** | Primary dz > 0.467, p < .05, **and** S1 positive | Game produces better configs **and** teaches | **Build it.** The thesis holds. |
| **G-B** | Primary positive, **S1 null** | Game is a **crutch, not a teacher** | Product may still be real, but **the stated hypothesis is false.** Rewrite the pitch: this is an assistive interface, not a learning system. |
| **G-C** | TOST significant, both bounds inside ±SESOI | **Hypothesis falsified** within resolvable range | **Stop.** Interface choice does not matter at any effect size worth building on. Redirect to the eval layer, which is valuable regardless. |
| **G-D** | Neither *t*-test nor TOST significant | **Underpowered — not a null** | Either commit to N ≈ 150 (≈ £18k) or abandon. **Do not claim a null.** |
| **G-E** | Primary negative, p < .05 | Config files win | **Hypothesis falsified in the opposite direction.** Strongest possible result and the cheapest one to act on. |

### Failure conditions — the experiment is invalid, not the hypothesis

| # | Condition | Response |
|---|---|---|
| F1 | S0-1 kill gate fails | **Stop before recruiting.** No interface can help. |
| F2 | Attrition > 15% (> 5 of 36) | Report attrition; treat results as exploratory |
| F3 | S0-4 IR parity fails | **Halt.** Result would be uninterpretable. |
| F4 | Split-half reliability r < 0.80 | Rebuild the suite before Stage 2 |
| F5 | Significant order effect | Fall back to between-subjects; report near-uninformative |
| F6 | A provider model version changes mid-window | Freeze versions at Stage 0; if forced, split and report separately |

---

## 7. Schedule and budget

| Days | Stage | Cost |
|---|---|---|
| 1–5 | **Stage 0** — instrument validation, kill gate | £269 |
| 6–8 | **Stage 1** — pilot, n = 4 | £262 |
| 9–23 | **Stage 2** — main experiment, N = 36 | £2,716 |
| 10–24 | 14-day voluntary-use tail (overlaps) | — |
| 24–30 | **Stage 3** — analysis, write-up, gate | £538 eval compute |
| | Contingency 12% | £454 |
| | **Total** | **£4,240** |

---

## 8. What would make this experiment wrong

Recorded now so it cannot be rationalised later.

1. **Novelty.** A new interface is more engaging than a familiar one for
   reasons that expire. Not controllable in 30 days. **Every positive result
   carries this caveat permanently.**
2. **Population.** Practising engineers are the population most fluent in
   config files and therefore **least likely** to benefit. A null here does not
   generalise to non-engineers — arguably the real target user.
3. **Session length.** 30 minutes per arm measures first contact, not mastery.
   Config files may lose at 30 minutes and win at 30 hours.
4. **Single domain.** Coding agents have unusually clean, fast feedback. That
   is why they were chosen, and it limits what the result says about domains
   without an objective metric.
5. **N = 36.** A small real effect is invisible here. **Inconclusive means
   inconclusive.**

## 9. The prior

[OPINION] Stated before measurement so it cannot be adjusted afterwards:

| Outcome | P |
|---|---|
| G-A — game wins and teaches | **0.15** |
| G-B — game wins as a crutch | **0.25** |
| G-C — equivalent, hypothesis falsified | **0.20** |
| G-D — inconclusive / underpowered | **0.35** |
| G-E — config files win | **0.05** |

**The most likely single outcome is "inconclusive", at 0.35.** That is a
property of N = 36 rather than of the idea, and it is the strongest argument for
running **Stage 0 first**: it costs £269 and 5 days, and its kill gate can end
the programme before the other £4,000 is spent.
