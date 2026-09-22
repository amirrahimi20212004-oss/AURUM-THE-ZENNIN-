# P604 — Token Expenditure Intelligence

**Date:** 2026-09-22
**Reproduce:** `apps/core/scripts/research/p604/expenditure.py` (needs `tiktoken`)
**Raw output:** [`expenditure.json`](expenditure.json)
**Report:** [The Token-Turn](https://claude.ai/artifact/KwP4rjS5cKup9rqa63tShu)
**Predecessors:** [P601](../p601/00-memory-intelligence.md), [P602](../p602/00-state-compression-validation.md), [P603](../p603/00-task-continuity-intelligence.md)

> ## Where the tokens go, and why a 50% cut is impossible
>
> **The unit has to be the token-turn, not the token.** `MEASURED`
> Context is re-sent on every turn, so a token added to context is paid
> again at every subsequent turn until the next reset:
>
> ```
> cost(addition at turn t) = size × turns remaining in the segment
> ```
>
> A 5,000-token output added at the start of a 700-turn segment costs 3.5
> million token-turns. The same output three turns before a compaction
> costs 15,000. **Same bytes, 233× the price.** Ranking consumers by volume
> alone gets the answer wrong.
>
> **The model reconstructs 89% of the 2.50 billion measured token-turns**,
> which is enough to rank consumers and not enough to treat any single
> share as exact.
>
> ## The answer
>
> | Rank | Category | Share | Aurum's to cut? |
> |---|---|---|---|
> | 1 | **File reading** | **27.8%** | yes |
> | 2 | **Harness overhead** | **24.2%** | **no** |
> | 3 | **Session baseline** | **17.0%** | **no** |
> | 4 | Verification | 8.4% | yes |
> | 5 | File discovery | 6.5% | yes |
> | 6 | Testing | 3.4% | yes |
> | 7 | Refactoring | 3.1% | yes |
> | 8 | Planning | 2.6% | yes |
> | 9 | User instructions | 2.3% | **no** |
> | 10 | Code inspection | 1.7% | yes |
>
> **43.4% of all token spend is not Aurum's to reduce.** The platform sets
> the baseline, the harness injects its own context, and the briefs are the
> user's own words.
>
> ## Root question: if Aurum cut tokens 50% tomorrow, where from?
>
> **It cannot.** `MEASURED`
>
> With 43.4% fixed, the addressable 56.6% would have to fall by **88%** to
> halve the total. That is not a saving — it is not doing the work.
>
> **The realistic ceiling: file reading is 27.8%, the largest addressable
> consumer. Halving it saves 13.9% of total spend.** Everything else is
> smaller.
>
> ## And the waste is not where anyone would look
>
> **Repeated work is 4.5% of command cost.** Of 2,675 distinct commands,
> only 80 ran more than once. There is no meaningful repetition to
> eliminate — the same conclusion P601 reached about documents and P603
> reached about files, now confirmed a third way on a different measurement.

---

## A. Token expenditure breakdown

Measured across 6,236 turns and 9 segments. `token-turns` is the
residency-weighted cost; `raw tokens` is the volume ignoring residency.

| Category | Token-turns | Share | Raw tokens | Calls | Reducibility |
|---|---|---|---|---|---|
| File reading | 618,054,521 | 27.8% | 1,802,117 | 880 | MEDIUM |
| Harness overhead | 536,023,308 | 24.2% | 1,109,334 | — | **NONE** |
| Session baseline | 376,646,869 | 17.0% | 545,398 | — | **NONE** |
| Verification | 187,205,502 | 8.4% | 610,010 | 577 | HIGH |
| File discovery | 144,747,637 | 6.5% | 435,606 | 466 | MEDIUM |
| Testing | 75,680,044 | 3.4% | 206,260 | 237 | HIGH |
| Refactoring | 68,244,096 | 3.1% | 283,155 | 307 | LOW |
| Planning | 56,688,896 | 2.6% | 176,644 | 73 | LOW |
| User instructions | 50,432,192 | 2.3% | 133,023 | — | **NONE** |
| Code inspection | 38,021,196 | 1.7% | 85,516 | 201 | MEDIUM |
| Repository navigation | 34,121,030 | 1.5% | 95,217 | 160 | HIGH |
| Publishing | 13,090,765 | 0.6% | 39,298 | 59 | LOW |
| External research | 9,268,874 | 0.4% | 24,392 | 49 | MEDIUM |
| Unclassified | 7,000,247 | 0.3% | 15,427 | 32 | UNKNOWN |
| **Reasoning** | **3,089,493** | **0.1%** | **3,089,493** | — | LOW |

### Two rows need explaining

**Reasoning looks negligible and is not.** The transcript stores a
cryptographic signature for each thinking block and **not its text**, so
reasoning cannot be counted from content. The API's own accounting carries
it — 3,089,493 thinking tokens across 4,665 turns — and that figure is
used here. It is charged at **residency 1**, because extended thinking is
not guaranteed to persist across later turns. **That deliberately
understates it**, by up to the segment length. If thinking did persist
fully it would be the single largest consumer. The direction of the error
is stated rather than hidden; its size is `UNKNOWN`.

**Harness overhead is the surprise.** 1,109,334 raw tokens that Aurum
never authored:

| Injection | Occurrences | Chars |
|---|---|---|
| `prompt_snapshot` | 18 | 2,034,355 |
| `skill_listing` | 75 | 990,959 |
| `total_tokens_reminder` | 2,953 | 277,582 |
| `task_reminder` | 416 | 258,619 |
| `deferred_tools_delta` | 84 | 220,552 |
| `environment` | 353 | 159,743 |

Eighteen prompt snapshots cost more than every `git` command in the
session. Nothing in the repository can change this.

## B. Waste analysis

**The largest waste is not a category — it is residency.** The same output
costs up to 233× more depending on when in a segment it lands. Nothing in
the measured behaviour manages this, and nothing can: you cannot know at
turn 40 that a compaction is 660 turns away.

| Waste candidate | Measured | Verdict |
|---|---|---|
| Repeated commands | 4.5% of command cost | **not material** |
| Unclassified commands | 0.3% | not material |
| Re-reading documents (P601) | 1,108 reads / 6,049 turns | **not material** |
| Task-local re-discovery (P603) | 3.5% addressable | **not material** |
| Early-segment large outputs | up to 233× multiplier | **the real waste, unmanageable** |

## C. Repeat analysis

| Quantity | Value |
|---|---|
| Distinct commands | 2,675 |
| Commands run more than once | **80** |
| Token-turns on first runs | 330,743,592 |
| Token-turns on repeat runs | **15,503,294** |
| **Repeat share of command cost** | **4.5%** |

The most-repeated commands are scratchpad-path assignments and the push
retry loop — session plumbing, not rediscovery. **Eliminating every repeat
in the session would save 4.5% of command cost, which is 0.6% of total
spend.**

## D. Pareto ranking

| Cumulative | After |
|---|---|
| 27.8% | file reading |
| **52.0%** | **harness overhead** |
| 69.0% | session baseline |
| 77.4% | verification |
| 84.0% | file discovery |

**Two categories reach half of all spend, and one of them is not
Aurum's.** Five reach 84%.

## E. Top 10 reduction opportunities

Ranked by estimated saving, with the basis for each.

| # | Opportunity | Basis | Est. saving |
|---|---|---|---|
| 1 | **Read narrower ranges** — `sed -n 'A,Bp'` over `cat`, targeted over whole-file | file reading is 27.8%; ranges routinely cut a read by half | **~7–14% of total** |
| 2 | **Suppress passing gate output** — `ruff --quiet`, `pytest -q --no-summary` | verification 8.4% + testing 3.4%; passing runs carry no information | **~4–6%** |
| 3 | **Narrower discovery** — precise globs, `-m` caps on grep | file discovery 6.5% | **~2–3%** |
| 4 | **Head-limit directory listings** | repository navigation 1.5% | **~1%** |
| 5 | **Batch independent reads into one call** | fewer tool-result envelopes, same content | **~0.5–1%** |
| 6 | **Write files to disk rather than echoing them back** | refactoring 3.1%, much of it heredoc bodies re-shown | **~0.5–1%** |
| 7 | **Avoid re-running commands** | repeat share 4.5% of command cost | **~0.6%** |
| 8 | **Trim `--tb` and traceback volume on failures** | part of testing's 3.4% | **~0.3%** |
| 9 | **Fewer, narrower web queries** | external research 0.4% | **~0.2%** |
| 10 | **Classify the unclassified 0.3%** | may reveal a further target | **UNKNOWN** |

**Sum of everything above: roughly 16–27% of total spend**, and the top
two are most of it. **There is no combination of these that reaches 50%.**

## F. Estimated savings per opportunity

The estimates in E are **derived, not measured**. Each is the category's
measured share multiplied by a judgement about how much of it is
avoidable — and that judgement has no measurement behind it. They are
stated as ranges for that reason.

**What is measured** is each category's share and the residency model that
produced it. **What is assumed** is that narrower reads would have
retrieved sufficient information. That assumption is not testable from a
transcript, because it requires knowing what a differently-worded command
would have returned and whether the work would still have succeeded.

---

## Trying to destroy these conclusions

**"An 11% reconstruction gap means the ranking could be wrong."** The gap
would have to be concentrated in one unmeasured category to change the top
three, and the residual is spread across context the transcript does not
expose as records. The ranking of file reading, harness overhead and
session baseline is robust to any plausible allocation of 11%. A claim
that one category is *exactly* 27.8% is not.

**"Reasoning is charged at residency 1 and might be the real answer."**
The strongest objection, and it is why the direction of the error is
stated in the table rather than buried. 3,089,493 thinking tokens at full
residency would exceed every other category. The transcript cannot settle
it, so it is `UNKNOWN` — but note this cuts *against* the brief's premise
rather than for it: if reasoning dominates, then token spend is the work
itself and not overhead at all.

**"Harness overhead is 24% — get the harness to inject less."** Outside
Aurum's control by definition, and this is a report about Aurum. It is
listed because an audit that omitted it would have overstated Aurum's own
share by 43%.

**"You measured one session."** n = 1, and every figure carries it. This
session was milestone research — heavy on reading and verification, light
on sustained refactoring. A session spent editing one module would shift
the mix toward refactoring and away from discovery.

**A limitation of this milestone's own method.** The command classifier is
mechanical and its order resolves overlaps by fiat: `grep` over a source
path is code inspection, `grep` elsewhere is discovery. Reasonable people
would draw that line elsewhere, moving roughly 200 calls and about 2% of
total spend between two categories that are adjacent in the ranking
anyway.

---

## Verdict

**The largest remaining token consumer, after memory causes are
eliminated, is file reading at 27.8% — and it is the only addressable
category above 10%.**

The second and third largest are the harness and the platform baseline,
which together are 41.2% and belong to neither Aurum nor this repository.

**A 50% reduction is arithmetically impossible.** With 43.4% of spend
fixed, halving the total requires cutting the addressable remainder by
88%. The realistic envelope, summing every opportunity identified, is
**16–27%**, and the top two opportunities — narrower reads and quieter
gates — are most of it.

**The token-optimisation line should close here, as the memory line did.**
Four milestones have now searched for a large, addressable, wasteful
consumer of tokens and found the same shape of answer each time: the spend
is the work, the waste is small, and the fixed costs are someone else's.

**Reproducibility.** Every figure re-derives from the transcript.
`expenditure.py` does not re-run byte-identically, because the transcript
grows while it runs — the totals rise slightly with each run and the shares
do not move.
