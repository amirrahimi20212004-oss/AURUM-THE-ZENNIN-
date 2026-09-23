# P605 — Model Routing Intelligence

**Date:** 2026-09-23
**Reproduce:** `apps/core/scripts/research/p605/routing.py`
**Raw output:** [`routing.json`](routing.json)
**Report:** [Residency, Not Price](https://claude.ai/artifact/GKKipqYUGjGHcDtw4bv89b)
**Predecessors:** [P601](../p601/00-memory-intelligence.md), [P602](../p602/00-state-compression-validation.md), [P603](../p603/00-task-continuity-intelligence.md), [P604](../p604/00-token-expenditure-intelligence.md)

> ## Yes — and it is the first proposal in this series that works
>
> **Routing saves 14.4–28.1% of total spend across the entire sensitivity
> range.** `MEASURED` inputs, modelled conclusion.
>
> Put on the same footing as everything P601–P604 tested — token-turns,
> not tokens — the comparison is not close:
>
> | Proposal | Tokens/reset | Token-turns | % of total |
> |---|---|---|---|
> | P603 task state file | 1,479 | 9,223,192 | **0.4%** |
> | P602 global state file (worst) | 7,271 | 45,342,683 | **2.0%** |
> | P602 global state file (best) | 11,593 | 72,295,107 | **3.2%** |
> | **P605 routing** | — | — | **14.4–28.1%** |
>
> **Routing's worst case is 4.4× the best memory architecture and 35× the
> task-state file.**
>
> ## Why it works when nothing else did
>
> Every earlier proposal tried to reduce token **volume**. Routing attacks
> the quantity P604 identified as the real waste and called unmanageable:
> **residency**.
>
> The mean delegatable call returns 1,281 tokens with **346 turns
> remaining** in its segment. On the main thread that costs 443,000
> token-turns. Inside a worker that runs a handful of turns and then
> disappears, the same read costs a fraction of that, and only a summary
> crosses back.
>
> **Residency, not price, is where the saving comes from.** A worker model
> at a fifth of the price contributes; the 346× multiplier dominates.
>
> ## What this session actually cost
>
> | If every turn had run on | Cost |
> |---|---|
> | the frontier model | **~$1,888** |
> | a mid-tier model | ~$755 |
> | a small model | ~$378 |
>
> At 2.50 billion token-turns, 96.4% of them cache reads. The first row is
> the real order of magnitude; the others are what the *same* traffic would
> have cost, which is not what routing achieves — routing moves only part
> of it.

---

## Classification

The brief's three buckets, assigned from measurement rather than intuition.

| Activity | Share of spend | Classification | Basis |
|---|---|---|---|
| **File reading** | 27.8% | **76.6% worker-delegatable**, 23.4% frontier-required | **MEASURED**: of 521 path-level reads, 122 were followed within 20 turns by a write to the same path. Those need literal bytes; a summary cannot serve them |
| **Verification** | 8.4% | **Deterministic-tool-only** | A gate passes or fails. The exit code and the failing lines are the whole signal; no model is required to produce them |
| **File discovery** | 6.5% | **Worker-delegatable** | Returns paths, not content. A worker can answer "where does X live" in one line |
| **Testing** | 3.4% | **Deterministic-tool-only** | Same as verification |
| **Code inspection** | 1.7% | **Worker-delegatable** | Answers a question about code rather than supplying it |
| **Repository navigation** | 1.5% | **Deterministic-tool-only** | A listing is a script's output, not a judgement |
| Architecture analysis | <1% | **Frontier-required** | Cross-cutting judgement over many parts |
| Planning | 2.6% | **Frontier-required** | It is the work |
| Research | 0.4% | **Worker-delegatable** | Fan-out over sources, returning findings |

### The finding the brief did not ask for

**13.4% of spend — verification, testing and navigation — requires no
model at all.** Those categories do not need a *cheaper* model; they need
**output filtering**. A passing `ruff` run carries no information and
should return one line. This is strictly better than routing for that
slice: cheaper, zero latency cost, and no correctness risk, because the
exit code is the answer.

## Routing architecture

```
                      ┌─────────────────────────────┐
   task ─────────────►│  FRONTIER (main thread)     │
                      │  plans, decides, edits,     │
                      │  writes, judges             │
                      └───┬──────────────┬──────────┘
                          │              │
         delegatable      │              │   deterministic
         question         │              │   command
                          ▼              ▼
              ┌───────────────────┐  ┌──────────────────────┐
              │ WORKER            │  │ FILTER (no model)    │
              │ own context       │  │ exit code + failures │
              │ cheaper model     │  │ head-limited output  │
              │ dies after answer │  │                      │
              └─────────┬─────────┘  └──────────┬───────────┘
                        │                       │
                 summary (≤10%)           one line on pass
                        └───────────┬───────────┘
                                    ▼
                          main context stays small
```

**Context isolation is the mechanism.** A worker's reads never enter the
main context, so they are never re-sent on the main thread's remaining
346 turns. The isolation is what pays; the cheaper model is a discount on
top.

## Delegation rules

Derived from the breakeven, not asserted. `routing.py` sweeps worker
baseline from 5,000 to 55,000 tokens — the value is `UNKNOWN`, because
P602 established that no sub-agent has ever run in this repository's
sessions — and delegation pays at every value tested, because the main
thread's 346-turn residency dwarfs the worker's.

**Delegate when all of these hold:**

1. The answer is a **conclusion**, not content — "does X exist", "which
   files match", "what does this module do", "summarise these results".
2. The content is **not written to afterwards.** This is the measured
   23.4% carve-out and the single most important rule: a read that
   precedes an edit must stay on the main thread, or it is paid twice.
3. The expected result exceeds **~1,300 tokens** — the measured mean. Below
   that, the summary floor and the worker's own turns eat the gain.
4. The task is **self-contained** — statable in a few sentences, with no
   need for the main thread's accumulated context.

**Never delegate:**

* Anything whose literal bytes are needed downstream.
* Anything requiring the conversation's history to interpret.
* Any judgement that determines what gets committed.

## Escalation rules

A worker escalates — returns control rather than guessing — when:

* Its task requires information it was not given.
* It finds the expected answer absent or contradictory.
* Its conclusion would authorise an irreversible action (a commit, a push,
  a delete).
* It has produced no answer within its turn budget.

Escalation returns **the worker's findings plus the reason**, never a
speculative answer. A worker that guesses to avoid escalating is worse
than no worker, because the frontier model cannot tell the difference.

## A vs B

| | A — current | B — routed |
|---|---|---|
| Where reads land | main context, resident ~346 turns | worker context, resident ~3–15 turns |
| Delegatable spend | 49.5% at frontier rates | summaries only, ≈10% of volume |
| Verification output | full, every run | one line on pass |
| Expected total spend | baseline | **−14.4% to −28.1%** |
| Latency | one round trip per call | **worse** — a delegation is a round trip plus the worker's own turns |
| Correctness risk | none added | **real** — a summary may omit what mattered |
| Complexity | none | orchestration, escalation handling, a second model's failure modes |
| Maintenance | none | the delegation rules need tuning as the work changes |

## Estimates

| Quantity | Value | Grade |
|---|---|---|
| Addressable token reduction | **14.4–28.1% of total spend** | modelled from measured inputs |
| Context reduction (main thread) | delegatable volume falls ~10× | design parameter |
| Deterministic filtering alone | **~13.4% of spend**, no model needed | `MEASURED` share, judgement on filterability |
| Expected complexity | moderate — orchestration plus escalation | `ASSUMED` |
| Maintenance burden | ongoing rule tuning | `ASSUMED` |

## The one measurement that argues against this

**Delegatable work does not batch in the observed workflow.**

| Run length | Runs |
|---|---|
| 1 call | 1,103 |
| 2 calls | 411 |
| 3 calls | 98 |
| 4–9 calls | 61 |
| **10+ calls** | **0** |

Mean 1.5 calls per uninterrupted run, median 1, longest 9. **Runs of ≥10
delegatable calls: none.** Only 11.4% of total spend sits in runs of three
or more.

This matters because a worker amortises its own baseline over the calls it
handles. At a run length of 1, each delegation is a fresh worker for a
single 1,281-token read.

**It still pays** — the sweep shows that, because 346 turns of residency is
an enormous multiplier — but it means routing is **not a drop-in
substitution**. It requires decomposing work differently: asking "read
these six files and tell me X" where the current workflow asks six
separate questions. That is a change to how tasks are posed, not just to
where they run.

---

## Trying to destroy this conclusion

**"The 10:1 compression is invented."** It is, and it is the single
load-bearing assumption. That is why it is swept: at **50% compression** —
a summary half the size of what it summarises, which is barely a summary —
routing still saves 14.4–16.9%. The conclusion survives the assumption
being wrong by a factor of five.

**"The worker baseline is UNKNOWN and you built on it anyway."** It is
swept from 5,000 to 55,000 tokens and the answer does not flip. P602
established the unknown and specified the one-call check that resolves it;
that check remains the right first step here too.

**"A summary that omits the crucial detail costs a re-read, and you
haven't priced that."** Correct, and it is the real risk rather than a
token risk. The measured 23.4% literal-content carve-out removes the
clearest cases; it does not remove the judgement calls. A worker that
summarises away the one line that mattered costs the delegation, the
re-read, **and** the frontier model's confusion in between. No figure here
prices that, and it is the reason to pilot rather than adopt.

**"You measured one session, again."** n = 1, as in every milestone of
this series. And this session was milestone research — read-heavy, which
flatters routing. A session spent editing one module would have a higher
literal-content share and a smaller delegatable fraction.

**"Latency is a real cost and tokens are not the only currency."** Agreed,
and it is in the A-vs-B table rather than buried. A delegation is strictly
slower than an inline read. For work where wall-clock matters more than
spend, routing is the wrong trade regardless of the arithmetic.

**A limitation of this milestone's own method.** The batching measurement
counts a turn as delegatable only when *every* command in it is
delegatable-shaped, which undercounts mixed turns. A looser rule would
lengthen runs and improve routing's case — so the figure reported is the
conservative one.

---

## Verdict

**Routing offers a materially larger expected benefit than any memory
architecture tested in this series — 4.4× the best of them at routing's
worst case.**

It works for a reason none of the others could exploit: it is the only
proposal that attacks **residency** rather than volume, and residency is
where P604 measured the waste to be.

**But the honest recommendation is narrower than the headline.** Two
things should happen in order, and the second is much more interesting
than the first:

1. **Filter deterministic output first.** ~13.4% of spend — verification,
   testing, navigation — needs no model, no orchestration and no
   correctness risk. It is the cheapest saving available and it competes
   with nothing.
2. **Pilot routing on the clearest case only**: file discovery and
   code inspection, where the answer is a conclusion and the 23.4%
   literal-content rule does not bite. Measure whether summaries actually
   survive contact with the work before widening.

**What is not justified is adopting routing wholesale on this analysis.**
The arithmetic is robust; the correctness risk is unpriced, and it is the
kind of risk that shows up as wrong work rather than as a bigger bill.

**Reproducibility.** Every figure re-derives from P604's output and the
transcript. Pricing is the model table current at 2026-06-24 and the
argument rests on the ratios, not the absolute prices.
