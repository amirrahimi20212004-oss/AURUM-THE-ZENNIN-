# P603 — Task Continuity Intelligence

**Date:** 2026-09-22
**Reproduce:** `apps/core/scripts/research/p603/continuity.py`
**Raw output:** [`continuity.json`](continuity.json)
**Report:** [The Work Moves On](https://claude.ai/artifact/HiLH9dXptxkMwrKBSBYbEs)
**Predecessors:** [P601](../p601/00-memory-intelligence.md), [P602](../p602/00-state-compression-validation.md)

> ## Answer: no. Terminating the line, with evidence.
>
> **Can task-state capture materially reduce the 71–81% task-local
> rediscovery burden? No.** Three measurements, each independently
> sufficient.
>
> ### 1. Task-state capture is already deployed
>
> `MEASURED`. Every compaction writes a narrative summary of the
> interrupted work into the next context. The harness records its exact
> size in `compactMetadata.postTokens`:
>
> | | Tokens |
> |---|---|
> | Compactions recorded | 8 |
> | Summary size, minimum | 6,296 |
> | **Summary size, mean** | **8,025** |
> | Summary size, maximum | 11,942 |
>
> **The 41,782-token ramp P601 and P602 measured is what remains *after*
> an 8,025-token task-state summary has already been supplied.** The brief
> proposes building a treatment that is in production.
>
> ### 2. Its measured effect is indistinguishable from zero
>
> `MEASURED`, and underpowered. Exactly one reset in this session had no
> summary — the session's own start:
>
> | Condition | n | Mean ramp |
> |---|---|---|
> | No summary (session start) | 1 | 45,779 |
> | With summary (compaction) | 8 | 41,282 |
>
> A difference of 4,497 tokens against a standard deviation of 22,180 —
> **0.20 standard deviations.** This cannot separate a summary that helps
> a little from one that does nothing. It is the only direct evidence that
> exists and it settles nothing, which is itself the point: *even the
> existing capture has never been shown to work.*
>
> ### 3. What remains is not capturable
>
> `MEASURED`. Classifying every command in the twelve turns after each of
> 9 resets:
>
> | Category | Share | Can a task-state file remove it? |
> |---|---|---|
> | **READ** — pulling known content back in | **48.3%** | **No.** The content is what is needed |
> | **LOCATE** — finding where something lives | **36.2%** | Only if the file was seen before |
> | **VERIFY** — re-running to see state | **13.8%** | No. Cheaper to redo than to cache, and staler if cached |
> | Unclassified | 1.7% | Unknown |
>
> LOCATE is the only addressable category. **But post-reset work barely
> revisits pre-reset files:**
>
> | | Overlap |
> |---|---|
> | Mean | **11.3%** |
> | Median | **0.0%** |
> | Resets with *zero* overlap | **4 of 7** |
>
> **The work moves on.** A manifest of previously-touched files can only
> supply files the next context touches again, and in four of seven resets
> that was none of them.
>
> ### The arithmetic
>
> 36.2% LOCATE × 11.3% revisited = **4.1% of the ramp = 1,711 tokens.**
> Net of a 232-token specimen file: **1,479 tokens, 3.5% of the ramp.**
>
> **Demonstrating an effect that size against the ramp's measured variance
> requires 3,106 resets per arm — 690 sessions.**

---

## 1. What work is performed immediately after resets

Measured across 9 resets, first 12 turns, 58 commands:

| Rule hit | Count |
|---|---|
| read a file (`cat`, `head`, `sed -n`) | 22 |
| list a directory (`ls`) | 17 |
| read matching lines (`grep`) | 6 |
| repository state (`git status/diff/log`) | 4 |
| search the tree (`find`) | 2 |
| run a script | 2 |
| gate or test | 2 |
| which files match (`grep -l`) | 1 |
| how big is it (`wc -l`) | 1 |
| unclassified | 1 |

## 2. Which actions are task-specific

P602 measured this split and P603 inherits it rather than re-deriving it:
**11 global, 41 task-local, 6 unclassified** — 71–81% task-local.

## 3. What information is being rediscovered

The categories the brief names, against what the measurement can see:

| Category the brief names | Observable? | Measured |
|---|---|---|
| Locating files | **yes** — `ls`, `find`, `grep -l`, `wc -l` | **36.2%** |
| Understanding current objective | partly — reading evidence headlines | folded into READ |
| Reconstructing reasoning | **no** | `UNKNOWN` — leaves no command trace |
| Reconstructing hypotheses | partly — reading pre-registration blocks | folded into READ |
| Reconstructing blockers | **yes** — re-running gates and tests | 13.8% (VERIFY) |
| Reconstructing next actions | **no** | `UNKNOWN` — leaves no command trace |

**Two of the six categories are not observable from a command trace at
all.** Reasoning and next-action reconstruction happen inside the model's
output, not in tool calls. Nothing here measures them, and no claim is
made about their size. They are the strongest remaining argument for the
brief's position and they are marked `UNKNOWN` rather than assumed to be
zero — see the objection section below.

## 4. The task state model

Delivered as the brief asks, then priced.

### Specimen `CURRENT_TASK_STATE.md` — **232 tokens**, real tokenizer

```markdown
# Current Task State
Generated <ISO timestamp> · milestone <id>

**Objective.** <one sentence>

**Current files.**
- `path` — why it matters
- `path` — why it matters

**Hypothesis.** <one or two sentences>
**Blocker.** <one sentence, or None>
**Last completed action.** <one sentence, with its result>
**Next planned action.** <one sentence>

**Open questions.**
- <question>
```

### Budgets

| Quantity | Value | Basis |
|---|---|---|
| Token budget | **232** | measured on the specimen |
| Generation cost | **cannot be automated** | see below |
| Maintenance cost | ~2 min per task transition | estimate, not measured |

### Generation cannot be automated, and that is the killing detail

Objective, hypothesis, blocker and next action are **statements of
intent**. They exist in the model's reasoning, not in the repository, and
nothing in git, the tree or the tool log can derive them. Only the
*current files* line is mechanical.

This is the same wall P601 hit with L2 findings, and this repository has
already run the experiment: `docs/Research/DECISIONS.md` is a
hand-maintained state template with **zero entries**.

## 5. Recoverable tokens

| Quantity | Value |
|---|---|
| Mean ramp | 41,782 |
| LOCATE share | 36.2% (upper bound 37.9%) |
| ...of which revisits known files | 11.3% |
| **Maximum recoverable share** | **4.1%** (upper bound 4.3%) |
| **Maximum recoverable tokens** | **1,711** (upper bound 1,792) |
| Less the file's own read cost | −232 |
| **Expected recoverable, net** | **1,479 — 3.5% of the ramp** |
| Resets needed per arm to demonstrate | **3,106** |
| ...equivalent sessions | **690** |

**Percentage of rediscovery potentially removed: 3.5%.** Against the
71–81% task-local burden the brief set out to address, that is between
4.3% and 4.9% of the target.

---

## Trying to destroy this conclusion

**"Two of the six categories are unmeasurable, and they might be the big
ones."** The strongest objection, and it is why reasoning and next-action
reconstruction are marked `UNKNOWN` above rather than scored zero. The
counter is indirect but real: **the compaction summary already carries
exactly those two things.** An 8,025-token narrative of the interrupted
work is overwhelmingly objective, reasoning and next steps — it is not a
file manifest. So the unmeasurable categories are the ones already best
served, and a 232-token file would be a worse summary of them, not a
better one.

**"11.3% overlap is n = 7 and the median is 0 because the samples are
small."** True. Four resets had exactly zero overlap out of 2–3 files
touched, which is a small denominator. But the direction is not marginal:
for a manifest to pay, overlap would need to be roughly **8× higher**, and
nothing in the data suggests that.

**"You measured milestone work, which moves on by design."** Correct, and
it is the fairest objection. Milestone work starts new tasks constantly,
which is the worst case for file-overlap. Sustained work on one module
would revisit files far more. **This finding should not be generalised to
maintenance work**, and that limit is stated rather than buried. What it
does establish is that for the work Aurum actually does, capture does not
pay.

**"1,479 tokens per reset is still free money."** It is not free: it costs
a hand-written file at every task transition, and the repository's own
`DECISIONS.md` shows what happens to those. A 3.5% effect that cannot be
demonstrated inside 690 sessions is indistinguishable from a placebo that
someone must maintain forever.

**A limitation of this milestone's own method.** The command classifier is
mechanical and the categories are mine. `grep` is counted as READ when it
pulls lines and LOCATE only with `-l`, which is a judgement that moves
roughly 6 commands. Shifting all of them to LOCATE raises the addressable
share from 4.1% to about 4.8% and changes nothing.

---

## Verdict

**Terminate the task-state capture line.**

The treatment already exists, costs 8,025 tokens per reset, is produced
automatically, and has never been shown to work — its measured effect is
0.20 standard deviations on n = 1 against n = 8.

What survives it is 48.3% reading content that must be read, 13.8%
re-running checks that are cheaper to redo than to cache, and 36.2%
locating files of which only 11.3% had ever been seen before. **The
addressable remainder is 1,479 tokens — 3.5% of the ramp — and
demonstrating it would take 690 sessions.**

**The memory line is now closed across three milestones**, each
terminating for a different measured reason: P601 found there was nothing
to deduplicate and no injected context to reduce; P602 found the global
ceiling too small to detect; P603 finds the task-local remainder is not
capturable and its capture already exists.

**Nothing was built.** The specimen above was written to be measured and
is not committed as a live artefact, because the recommendation is not to
adopt it.

**Reproducibility.** `continuity.py` re-derives every figure from the
transcript, including the compaction sizes from the harness's own
`compactMetadata`. It does not re-run byte-identically, because the
transcript grows while it runs.
