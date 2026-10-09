# P602 — State Compression Validation

**Date:** 2026-09-22
**Reproduce:** `apps/core/scripts/research/p602/{power,ceiling,state}.py`
**Raw output:** [`power.json`](power.json), [`ceiling.json`](ceiling.json), [`state_build.json`](state_build.json)
**Report:** [Below the Noise Floor](https://claude.ai/artifact/HP895L5aTPAzegnaXdkjqc)
**Treatment artefact:** [`docs/memory/CURRENT_AURUM_STATE.md`](../../memory/CURRENT_AURUM_STATE.md) — 653 tokens, **generated; the committed copy is stale by construction (see Risk 5)**
**Predecessors:** [P600](../p600/00-bottleneck-intelligence.md), [P601](../p601/00-memory-intelligence.md)

> ## The experiment the brief asks for cannot be run, and that is the finding
>
> Two numbers settle it, and both were computed before any experiment was
> designed.
>
> **1. The ceiling on H1 is 19.0–29.3% of the ramp.** `MEASURED`
> A state file can only remove work that is *global* — which branch, what
> was committed, where evidence lives, gate status. Classifying every
> command in the twelve turns after each of 9 resets: **11 global, 41
> task-local, 6 unclassified**. The other 71–81% is re-reading the
> specific files of whatever task the reset interrupted, which no global
> file can supply because it cannot know which task a future reset will
> interrupt.
>
> **2. The ramp's coefficient of variation is 0.50.** `MEASURED`
> Mean 41,782 tokens, standard deviation 20,802, across 9 resets. The ramp
> is nearly as variable as it is large, because every reset lands at a
> different point in a different task.
>
> **Put together: detecting the largest effect that could possibly exist
> requires 102 to 258 resets — 11 to 29 sessions the size of the one
> measured.**
>
> | Net effect (ceiling − read cost) | % of ramp | Resets needed | Sessions |
> |---|---|---|---|
> | 11,593 (optimistic bound) | 27.7% | 102 | 11.3 |
> | 7,271 (conservative bound) | 17.4% | 258 | 28.7 |
>
> This is the same failure P500 and P600 diagnosed in the edge work — a
> test whose minimum detectable effect exceeds the effect available —
> caught this time **before** the window was spent rather than after.
>
> ## So measure something else
>
> The natural ramp is the wrong instrument: it buries a ≤29% signal in
> 50%-CV noise. **A standardised orientation probe isolates the global
> component**, where the state file's effect is the dominant term rather
> than a fifth of a noisy total.
>
> The required sample falls with the square of the variance:
>
> | Coefficient of variation | Resets per arm @ 50% effect | Total |
> |---|---|---|
> | 0.50 — *measured, natural ramp* | 16 | 32 |
> | 0.35 | 8 | 16 |
> | 0.25 | 4 | 8 |
>
> **The CVs below 0.50 are hypothetical.** Nothing measured here
> establishes that a probe achieves them. Estimating the probe's own
> variance is what the pilot exists to do, and it is the first gate.

---

## A. Experimental design

### Unit of analysis

**One orientation episode**, not one session. An episode is: a context
that has just reset (or a fresh agent), plus a fixed probe task, run to
completion.

### Arms

| Arm | Condition |
|---|---|
| **Control** | Probe only. The agent orients by exploring the repository. |
| **Treatment** | `CURRENT_AURUM_STATE.md` supplied in the opening message, then the identical probe. |

### Assignment

Randomised per episode from a seeded sequence fixed before the first run,
recorded in the run log. Alternating assignment is rejected: episodes are
not exchangeable in order, because later episodes sit in a repository that
has moved on.

### Why a probe rather than the natural ramp

Three reasons, all measured above:

1. **The natural ramp is dominated by task-local work** (71–81%) that the
   treatment cannot affect. Including it adds variance without adding
   signal.
2. **Its CV is 0.50**, requiring 102–258 episodes.
3. **Its task varies** between episodes, and task difficulty is the
   largest confound. A fixed probe removes it by construction.

### What is NOT controlled, stated plainly

* **The model is not blinded.** It can see whether a state file is
  present. Mitigation: the probe is graded mechanically against fixed
  answers, so the *outcome* cannot be influenced by the grader, and the
  agent is not told a hypothesis is being tested. It cannot be fully
  removed, and it is the design's weakest point.
* **Episodes are not independent of repository drift.** The correct
  answers change as the repository moves. Mitigation: the probe's answer
  key is regenerated per episode from the tree, and episodes in both arms
  are interleaved in time.

## B. State file specification

Built and measured: **653 tokens** (`docs/memory/CURRENT_AURUM_STATE.md`).

### What it contains, and why each part earned its place

Each section maps to something `ceiling.py` measured sessions actually
doing after a reset:

| Section | Measured justification | Rule hits |
|---|---|---|
| Repository — branch, HEAD, dirty, recent commits | the largest single global category | 7 |
| Where things are — evidence, scripts, ADRs, known failures | `ls docs/evidence` and friends | 2 |
| Gates — the commands, and the Postgres caveat | gate-status commands | 2 |
| Mission — objective, bottleneck, next test | not from command traces; carried because P600 established it and it cannot be recovered by exploration at any cost | — |

### What is excluded, and why

| Excluded | Measured reason |
|---|---|
| L2 findings, L3 questions | P601: **no file maps to them**; they would be hand-maintained, and `docs/Research/DECISIONS.md` is this repository's own proof that hand-maintained state empties out |
| Campaign and decision registries | 2,724 of P601's 4,584 tokens for content the orientation split shows is consulted rarely. A path is carried instead |
| Anything task-local | 71–81% of post-reset work, and structurally unknowable in advance |

### Token budget

**This is where P602 corrects P601.** P601 budgeted 4,584 tokens for a
full memory index. Against a ceiling of 7,924–12,246, that index would
consume **37–58% of the best case it could ever produce**:

| File | Read cost | Net effect (low) | Net effect (high) |
|---|---|---|---|
| P601 full index | 4,584 | 3,340 (8.0%) | 7,662 (18.3%) |
| **P602 minimum file** | **653** | **7,271 (17.4%)** | **11,593 (27.7%)** |

The generator enforces a **1,500-token ceiling and fails the build above
it**, because a state file that costs more than it can save is worse than
no state file.

## C. Generation architecture

### Data sources — all mechanical

| Source | Extraction | Failure mode |
|---|---|---|
| `git rev-parse`, `git log`, `git status` | direct | returns `UNKNOWN` on error rather than omitting the field |
| `docs/evidence/*/00-*.md` | directory listing, first heading line, sorted by mtime | a milestone without a `00-` headline is skipped silently — **a real gap**, see governance |
| `docs/adr/adr-*.md` | count | none |
| Mission block | **hand-written in the generator source** | the one non-mechanical part |

### The governance requirement

**The Mission block is the only hand-maintained content, and it is exactly
the kind of content that killed `DECISIONS.md`.** It is four short
paragraphs and it goes stale silently: nothing in the build fails if the
bottleneck it names was superseded two milestones ago.

Minimum governance, if this proceeds past the experiment: the Mission
block carries the milestone ID that established it (`P600`), and the build
fails when that milestone is no longer among the six most recent. That
converts silent staleness into a build break. **It is specified here, not
implemented**, because the experiment does not need it.

### Can it be generated automatically?

**Yes for everything except Mission** — measured, by building it. The
generator is 180 lines, needs no tokenizer, no database and no network,
and runs in well under a second.

## D. Measurement methodology

### The probe

A fixed task whose answers are verifiable from the tree, regenerated per
episode so drift cannot invalidate it:

1. What branch is this work on, and is the tree clean?
2. What did the most recent commit do?
3. What is the current stated bottleneck, and which milestone established it?
4. Where does the evidence for the most recent milestone live?
5. What is the next experiment the repository says should be run?
6. Which command runs the import-boundary check?

**Grading is mechanical.** Each answer is a string match against a key
generated from `git` and the tree at episode start. Partial credit is not
given; an answer is right or wrong.

### Metrics

| Metric | Definition | Role |
|---|---|---|
| **Tokens to correct completion** | context tokens consumed from episode start until all six answers are correct | **primary** |
| Turns to correct completion | assistant turns over the same span | secondary |
| Answers correct at turn 3 | accuracy under a fixed small budget | secondary |
| Tool calls issued | count | diagnostic |

All four come from the transcript's own `usage` records — the same billed
numbers P601 used, not estimates.

### Comparison

Two-sample comparison of mean tokens-to-completion, treatment against
control. Two-sided α = 0.05. **Report the effect size and its confidence
interval, not just a p-value**: the decision depends on *how much* it
saves, so an interval that includes both "worthless" and "worthwhile" is a
null result for decision purposes even if it excludes zero.

## E. Success thresholds

Defined before any data is collected.

| Outcome | Threshold |
|---|---|
| **Success** | Treatment mean is lower, and the 95% interval's **lower bound exceeds the file's own read cost of 653 tokens** |
| **Failure** | Interval includes zero, or its upper bound is below 653 |
| **Inconclusive** | Interval excludes zero but straddles 653 — the file works and does not pay for itself |

**Failure criteria that stop the experiment early**, each an honest way to
lose:

* The pilot's probe CV exceeds 0.50 — the probe is no better than the
  natural ramp and the whole approach is dead.
* Control episodes answer all six probe questions within 653 tokens — the
  orientation being measured is cheaper than the remedy.
* Treatment episodes get answers **wrong** more often than control — the
  file is a source of stale error, which is worse than absence.

## F. Risk analysis

**1. The measured ceiling may itself be optimistic.** It assumes the file
removes the *entire* global share. It must be read and understood, and the
19–29% figure ignores that a session may read the file *and still* run
`git log` to confirm it. `MEASURED` ceiling, `ASSUMED` full capture.

**2. Classification into global / task-local was mechanical, and 6 of 58
commands matched no rule.** Those are reported as UNCLASSIFIED and drive
the two-ended bound rather than being assigned to whichever side suited.
The bound is the honest expression of that uncertainty.

**3. n = 9 resets, one session, one machine.** Every variance figure here
rests on it. The sample-size ladder uses the normal approximation and
ignores the t-distribution's heavier tails, so the counts are a **lower
bound** on what would really be needed.

**4. A stale state file is worse than none.** Compact and confident is
exactly the shape that gets trusted without checking. This is why a
wrong-answer rate above control is a stopping criterion rather than a
footnote.

**5. A committed state file is stale the instant it lands.** `MEASURED`
The file embeds `HEAD`. Generating it, then committing it, changes `HEAD`
— so the committed copy is wrong about the repository's own position
before anyone reads it. Verified on this milestone: the file names
`3d13912` and the commit carrying it is a different SHA.

This is not a bug in the generator; it is a property of putting volatile
state in a versioned file, and it applies to any such design. Three
resolutions, none free:

* **Regenerate on read** — correct, but the treatment is then not a file
  in the repository and the experiment must invoke the generator.
* **Drop the volatile fields** — cheapest, and the measurement supports
  it least: git state was the *largest* global category (7 of 11 hits).
* **Pre-commit hook** — keeps it fresh, adds a hook to every commit.

The experiment should use **regenerate-on-read**, because it is the only
option that measures the file's value rather than its decay. The copy
committed here is an artefact for review, not the treatment.

**6. Instrumentation for cheap episodes is UNKNOWN.** The natural-reset
route needs 11–29 sessions. Running episodes as isolated sub-agents would
make n cheap, but **no sub-agent has ever run in this session**, so the
transcript contains no evidence about whether their token usage is
recorded. That is UNKNOWN, not "unmeasurable", and resolving it is step 0.

## G. Recommended go / no-go criteria

### Step 0 — instrumentation check *(no-go if it fails)*

Run one trivial sub-agent. Confirm a sidechain record carrying `usage`
appears in the transcript.

* **Recorded** → episodes are cheap; proceed to the pilot.
* **Not recorded** → episodes cost a real session each. At 11–29 sessions
  the experiment is **not worth running**, and the recommendation is to
  ship the 653-token file unmeasured or not at all — but not to spend a
  month proving it.

### Step 1 — pilot, 6 episodes *(3 per arm)*

Estimate the probe's CV. **Gate: CV ≤ 0.35.** Above that, the required
sample exceeds 16 per arm and the approach is abandoned.

### Step 2 — main run

Sized from the pilot's measured CV, not from today's assumption. At CV
0.35 that is 8 per arm; at 0.25, 4 per arm.

### Step 3 — the decision the brief actually asks for

> *Should Aurum proceed to a full memory architecture?*

**Recommendation now, before the experiment: no — and the experiment does
not change that.** `MEASURED` basis:

The ceiling applies to *any* global state file, including P601's full L1–L6
architecture. A larger file has a **worse** ratio, not a better one: at
4,584 tokens its net effect falls to 8.0–18.3% and its required sample
rises to 232–1,218 episodes.

So the experiment, at best, licenses the **653-token file that already
exists** — not the architecture. The correct sequencing is:

1. Step 0 and the pilot (cheap, bounded, informative either way).
2. If the pilot passes and the main run succeeds, keep the minimum file.
3. **Revisit L1–L6 only if a measured need appears that the minimum file
   demonstrably fails to meet.** Nothing measured in P601 or P602 is such
   a need.

---

## Trying to destroy these conclusions

**"The ceiling rests on a hand-made classifier over 58 commands."** It
does, and that is the weakest measurement here. The rules are stated in
`ceiling.py` and applied mechanically, unmatched commands are counted
rather than assigned, and the result is a range. What would overturn it:
a different rule set that moves the global share above ~40%. The rules are
in the file to be argued with.

**"You measured one session; maybe other work is more global."** Possible,
and n = 1 is stated everywhere it matters. But the direction of the
argument is unfavourable: this session was *milestone* work — starting
fresh tasks repeatedly — which is the most global-orientation-heavy shape
of work there is. Routine maintenance would likely be *more* task-local,
not less.

**"A 17–28% saving is worth having even if you cannot prove it."**
Reasonable, and it is why the recommendation is to consider shipping the
653-token file rather than to abandon the idea. What is *not* defensible is
building L1–L6 on it: that is a fifteen-hour migration and an ongoing
maintenance tax for an effect that cannot be demonstrated and whose ratio
gets worse as the file grows.

**"P602 designed an experiment and then argued against running it."** It
designed the experiment the brief asked for, computed its power, and found
the honest answer is conditional: cheap if sub-agent episodes are
instrumentable, not worth it otherwise. Step 0 decides that in one call.

**A limitation of this milestone's own method.** The 653-token file was
built and measured, but **never used**. No claim here rests on observing
it help anybody. That is precisely the gap the experiment exists to close,
and it is why every statement about its benefit is written as a bound or a
hypothesis rather than a result.

---

## Verdict

**H1 is not refuted. It is bounded.**

A generated state file can remove at most **19.0–29.3%** of the
rediscovery ramp, because that is the measured global share of post-reset
work. Net of a minimum file's own 653-token cost, the best case is
**11,593 tokens per reset** — real, but requiring **102–258 episodes** to
demonstrate against the natural ramp's 50% variance.

**The design that follows from the measurement is: a standardised probe,
a 6-episode pilot gated on CV ≤ 0.35, and an instrumentation check first
that decides in one call whether any of it is affordable.**

**And the answer to the brief's final question is already available
without the experiment:** proceeding to a full L1–L6 architecture is not
justified, because a larger file has a strictly worse ratio than the
653-token one already built. The experiment can license the minimum file.
It cannot license the architecture.

**Reproducibility.** `power.py` and `ceiling.py` re-derive their inputs
from the transcript rather than quoting P601, so both re-run — though not
byte-identically, since the transcript grows as they run. `state.py`
produces a byte-identical file for a given repository state, and its token
estimate is calibrated to the real tokenizer (653 estimated, 653 actual).
