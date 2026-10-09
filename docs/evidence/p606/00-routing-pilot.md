# P606 — Routing Pilot

**Date:** 2026-09-23
**Reproduce:** `apps/core/scripts/research/p606/{tasks,thresholds}.py`
**Raw output:** [`tasks.json`](tasks.json), [`thresholds.json`](thresholds.json)
**Report:** [Fabrication, Not Accuracy](https://claude.ai/artifact/TmdNsmXKRGVd7nFhwC9BkG)
**Predecessors:** [P604](../p604/00-token-expenditure-intelligence.md), [P605](../p605/00-model-routing-intelligence.md)

> ## The pilot is buildable, and two numbers reshape what it should test
>
> **1. Grading needs no human.** `MEASURED`
> The pilot's scope — discovery and code inspection — has a property the
> other categories lack: **the correct answer is computable from the
> repository.** "Which files import X", "where is Y defined", "what raises
> Z" all have answers a parser derives. The task set is built and its
> ground truth cross-checked against an independent method.
>
> **15 tasks, 66 gradeable items, grader self-test passing.**
>
> **2. Omissions are far cheaper than anyone would guess.** `MEASURED`
> An omission makes the frontier model re-read the file, so the delegation
> becomes waste on top of a read that happens anyway. Break-even against
> P605's economics:
>
> | Scenario | Saving per delegation | Waste per delegation | Tolerable omission rate |
> |---|---|---|---|
> | 5% compression, 2.5 turns/call | 372,769 | 129,896 | **74.2%** |
> | 25% compression, 6 turns/call | 306,048 | 196,617 | 60.9% |
> | 50% compression, 6 turns/call | 191,659 | 311,006 | **38.1%** |
>
> **A worker may miss things on 38% of delegations — in the most
> pessimistic scenario — and routing still breaks even on tokens.** The
> saving on a delegation that works is several times the waste on one that
> does not.
>
> ## So the pilot should not be testing what the brief assumes
>
> The brief asks whether workers "produce sufficiently accurate
> summaries." The economics say raw accuracy is not the binding
> constraint. **Two things are:**
>
> **Hallucination, which cannot be priced at all.** A fabricated path is
> not detected. The frontier model acts on a false premise and the cost is
> wrong work, not tokens. There is no break-even rate because there is no
> denominator.
>
> **Calibration, which decides whether an omission is cheap or fatal.** The
> break-even above assumes *every* omission is noticed. An omission the
> frontier model does not notice is not a re-read — it is a silent error,
> and it belongs in the hallucination column. **What converts one into the
> other is whether the worker's stated confidence tracks its actual
> accuracy.** That is measurable, and it is the pilot's most valuable
> output.
>
> ## And the pilot can only bound the thing that matters to 4.5%
>
> Rule of three: zero failures in 66 items supports an upper 95% bound of
> **3/66 = 4.5%** on the true hallucination rate. A flawless run does not
> show the rate is zero.
>
> | Items graded | Upper 95% bound on a clean run |
> |---|---|
> | **66 — this pilot** | **4.5%** |
> | 200 | 1.5% |
> | 600 | 0.5% |
>
> That is enough to justify a wider trial. It is **not** enough to deploy
> routing anywhere a single fabricated path would be acted on unchecked.

---

## A. Pilot design

### Unit and scale

**15 tasks, 66 gradeable ground-truth items**, generated at seed 20260923
and fixed before any run. Built and validated: `tasks.json`.

| Kind | Tasks | Example |
|---|---|---|
| Discovery — importers | 5 | *List every file importing `aurum_core.persistence`* (10 answers) |
| Discovery — definition site | 5 | *Which file defines `CandleLike`?* (1 answer) |
| Code inspection — raise sites | 5 | *Which files raise `DiffusionError`?* (5 answers) |

Answer sizes span 1 to 15, deliberately: a one-answer task and a
fifteen-answer task fail in different ways.

### Arms

| Arm | What runs | Purpose |
|---|---|---|
| **A — direct** | Frontier model answers with full tool access | **The ceiling, not a control.** If the frontier model itself scores 85% on a task, a worker at 80% is not a routing failure |
| **B — routed** | Worker answers in its own context; frontier model receives only the structured report | The measurement |

Both arms are graded against the *same* computed ground truth, so arm A's
score is itself a check on whether a task is answerable at all.

### Why ground truth is trustworthy

`D-import-participants` was cross-checked by an independent method —
`grep` for the import statement — against the AST-derived answer. They
agree exactly, on all four files. The grader was separately self-tested
against a perfect answer, an empty answer, an invented answer and a
partial answer; all four score as they should, and the script exits
non-zero if they do not.

## B. Routing rules

Inherited from P605 where measured, tightened here where the pilot exposes
a gap.

**Delegate when all hold:**

1. The answer is a **conclusion or a set of locations**, not content.
2. The content is **not written to afterwards** — P605's measured 23.4%
   carve-out.
3. Expected result exceeds **~1,300 tokens** (P605's measured mean).
4. The task is **self-contained** and statable without conversation
   history.

**Worker is permitted to:** read, search, inspect, identify candidate
locations, produce structured findings.

**Worker is forbidden to:** modify anything, decide architecture, approve
a conclusion, or answer beyond its stated scope.

### Output format

```yaml
files_inspected:            # every path actually opened, not every path considered
  - apps/core/src/aurum_core/persistence/store.py
findings:
  - claim: "store.py imports aurum_core.registry"
    evidence: "line 14: from aurum_core.registry import Record"
confidence: high | medium | low
unresolved:
  - "did not search apps/core/tests; scope hint did not include it"
```

**`evidence` is load-bearing and is not in the brief's list.** A claim
with a quoted line and number is checkable; a claim without one is an
assertion. Requiring evidence per claim is the cheapest available
hallucination brake, because fabricating a specific line is harder than
fabricating a filename.

**`unresolved` is the calibration channel.** It is what turns a silent
omission into a noticed one, which is the difference between a 38%
tolerance and a zero tolerance.

## C. Failure modes

| Mode | Detectable downstream? | Cost | Pilot measures it as |
|---|---|---|---|
| **Omission, flagged** in `unresolved` | yes | one re-read | recall, with the flag |
| **Omission, unflagged** | **no** | **silent error** | recall, without the flag |
| **Hallucinated path** | no — the path looks plausible | **wrong work** | precision |
| **Hallucinated evidence** | yes, if checked | wrong work if unchecked | evidence-quote verification |
| **Overconfidence** | no | converts cheap omissions into expensive ones | confidence vs accuracy |
| **Scope drift** — worker answers a bigger question | sometimes | wasted worker turns | `files_inspected` vs scope hint |
| **Worker refuses / escalates** | yes | one re-read | escalation rate |

**The two rows in bold are the whole risk.** Everything else is a token
cost with a known price.

## D. Measurement plan

### Primary — the asymmetric pair

| Metric | Definition | Why |
|---|---|---|
| **Precision** | correct ÷ reported | Hallucination rate is `1 − precision`. **The primary metric** |
| **Recall** | correct ÷ ground truth | Omission rate is `1 − recall` |

Omissions and hallucinations are counted separately and **never netted
against each other**. A worker that reports three real files and invents
three more has 50% precision, not "net zero error".

### Secondary — what makes omissions survivable

| Metric | Definition |
|---|---|
| **Calibration** | accuracy on `confidence: high` answers vs on `low` |
| **Flagged-omission share** | omissions that appeared in `unresolved` ÷ all omissions |
| **Evidence verifiability** | quoted lines that exist at the quoted location ÷ all quotes |
| **Re-read frequency** | arm-B tasks where the frontier model opened a file anyway |
| **Correction rate** | arm-B answers the frontier model overturned |

**Calibration is the metric to watch.** If `high` confidence answers are
no more accurate than `low` ones, the structured output is decoration and
every omission is silent.

### Procedure

1. Regenerate the task set — ground truth moves with the tree.
2. Run arm A. Record scores. **Any task the frontier model cannot answer
   is dropped from both arms**, before arm B runs.
3. Run arm B on the surviving tasks.
4. Grade mechanically. No human judgement enters the scoring.
5. Report precision and recall separately, plus the secondary table.

## E. Go / no-go criteria

Set before any data is collected, and deliberately asymmetric.

### Step 0 — instrumentation, unchanged from P602

**UNKNOWN**: no sub-agent has ever run in this repository's sessions, so
whether a worker's token cost is even recordable is unestablished. One
trivial delegation, checking for a usage record, resolves it.

* **Not recordable** → the pilot can still measure *correctness* (the
  answers are gradeable either way) but not cost. Proceed on correctness
  only, and treat P605's savings as unverified.

### The decision

| Outcome | Criterion | Action |
|---|---|---|
| **NO-GO** | **Any hallucinated path in 66 items** | Stop. A fabricated location is undetectable and 66 items cannot bound a rate this matters at |
| **NO-GO** | Calibration absent — `high` confidence no more accurate than `low` | Stop. Every omission is then silent, and the 38% tolerance collapses to zero |
| **CONDITIONAL GO** | Zero hallucinations, recall ≥ 60%, calibration present | Widen to **200+ items** to pull the hallucination bound to 1.5%. Do not deploy yet |
| **GO** | The above, sustained over 200+ items | Deploy to discovery and code inspection only, with evidence quotes required |

**Recall below 38% is a no-go on token grounds alone** — that is the
conservative break-even, and below it routing costs more than it saves
even when every omission is caught.

**Note what is not a criterion.** There is no threshold on summary
"quality", because the pilot does not measure it and could not agree on
it. Everything above is a set comparison against an answer computed from
the tree.

---

## Trying to destroy this design

**"Computable-ground-truth tasks are easier than real ones."** The
sharpest objection. Real discovery questions are vaguer — *"where does the
capital model handle expiry?"* has no parser-derivable answer. The pilot
therefore measures routing on the **easy end** of its own scope, and a
pass does not generalise to vague questions. What a pass does establish is
a necessary condition: a worker that hallucinates on checkable questions
will certainly hallucinate on vague ones.

**"Arm A is not a control."** Correct, and it is labelled as a ceiling
rather than a control. The frontier model has the same tools and the same
repository; the comparison is not randomised and cannot be. What arm A
buys is the ability to distinguish "the worker failed" from "the task was
unanswerable".

**"Zero tolerance for hallucination is unreasonably strict."** It is
strict, and the reason is the asymmetry rather than perfectionism: the
token cost of an omission is bounded and computed above, while the cost of
an undetected fabrication is not bounded at all. At 66 items, a single
hallucination puts the plausible rate near 1.5% — which across P605's
1,678 measured delegations is roughly **25 fabricated answers per
session**. Even the *clean-run* bound of 4.5% permits **76 per session**.
That is the real argument for strictness: the pilot is too small for any
tolerance to be safe.

**"The evidence-quote requirement is asserted, not measured."** True. That
a worker finds fabricating a line number harder than fabricating a
filename is a plausible mechanism, not a measured one, and the pilot's
evidence-verifiability metric is what would test it.

**A limitation of this milestone's own method.** The omission break-even
assumes an omission triggers exactly one re-read and no further
confusion. A frontier model that receives an incomplete list may make a
wrong intermediate decision before noticing, and that cost is not in the
model. The 38–74% tolerance is therefore an **upper** bound on how much
omission is survivable.

---

## Verdict

**The pilot is buildable, cheap, and mechanically gradeable — and the
brief's framing of what it should measure needs one correction.**

Raw summary accuracy is not the binding constraint: the economics tolerate
a 38–74% omission rate. **What the pilot must establish is that the worker
does not fabricate, and that when it is unsure it says so.** Those two
properties — precision and calibration — are what decide whether omissions
cost a re-read or cost wrong work.

**Built this milestone:** the task set, the ground truth, the grader and
its self-test. **Not run:** the pilot needs a worker, and whether a
worker's cost is measurable here remains `UNKNOWN` from P602.

**Reproducibility.** `tasks.py` regenerates the task set and its answers
from the tree at seed 20260923 and exits non-zero if the grader
self-test fails. `thresholds.py` derives every threshold from P605's
committed output rather than from assertion.
