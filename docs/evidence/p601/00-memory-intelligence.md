# P601 — Aurum Memory Intelligence

**Date:** 2026-09-22
**Reproduce:** `apps/core/scripts/research/p601/{inventory,context,layers}.py` — requires `tiktoken`, which is **not** declared in `pyproject.toml`; install with `uv pip install --python apps/core/.venv/bin/python tiktoken`
**Raw output:** [`inventory.json`](inventory.json), [`context.json`](context.json), [`layers.json`](layers.json)
**Report:** [The Rediscovery Tax](https://claude.ai/artifact/AEwwxgkeWs5kpnoBAZER1r)
**Predecessors:** [P600](../p600/00-bottleneck-intelligence.md)

> ## The brief's premise is measurably wrong, and the target is arithmetically impossible
>
> Both statements are uncomfortable and both are measured.
>
> **1. Context bloat does not come from documents.** `MEASURED`
> The corpus is 437 markdown files and 1,207,152 tokens. Across a
> 6,049-turn session the model performed **1,108 file reads over 741
> distinct files**, and the most repeatedly read files were *ephemeral
> scratch outputs*, not knowledge documents. The top repository document
> was read **nine times**. Documents are not being re-ingested.
>
> **2. Literal duplication is 3.8%.** `MEASURED`
> Of 650,188 distinct 9-word shingles in the corpus, 24,929 appear in more
> than one document. Exactly **one** document pair exceeds a Jaccard
> overlap of 0.30. There is no meaningful duplication to compress.
>
> **3. The <5,000 token target cannot be met, because the floor is
> 54,820.** `MEASURED`
> The smallest context any turn in the transcript ever carried is
> **54,820 tokens** — measured at session start, before a single byte of
> Aurum was loaded. That is the system prompt plus tool schemas plus
> environment. **No memory layer can reach beneath it**, because a memory
> layer does not control any of those things. The target is 11× below a
> floor Aurum does not own.
>
> ## What the measurement says the real problem is
>
> **Session context is 386,418 tokens at the median and 782,984 at the
> maximum** — but that is accumulated *conversation*, not loaded
> documents. Context resets to ~61,765 at each compaction and climbs back.
>
> The measurable, addressable cost is the **rediscovery ramp**:
>
> | Turns after a reset | Median context |
> |---|---|
> | +0 | 61,765 |
> | +5 | 63,418 |
> | +10 | 67,603 |
> | +20 | 75,863 |
> | +40 | **101,074** |
>
> **+39,309 tokens** are spent in the first 40 turns after every reset,
> across the **9 reset points** in this session, re-establishing what the
> previous 40 turns already knew.
>
> **So the memory layer is worth building — for the opposite reason to the
> one in the brief.** Not to shrink a 1.2M-token corpus nobody loads, but
> to spend ~4,600 tokens once per reset to avoid ~39,000 tokens of
> rediscovery — **8.6× its own cost**, if it works. It is an *addition* to
> context, not a reduction.

---

## A. Current repository state

All figures measured at HEAD on 2026-09-22.

| Quantity | Value |
|---|---|
| Tracked files | 2,237 |
| Tracked markdown | **437 files, 4,918,363 bytes** |
| Markdown tokens (cl100k, estimate) | **1,207,152** |
| Measured chars per token | 4.07 |
| Tracked Python | 1,733 files, 12,094,188 bytes |
| `CLAUDE.md` | **does not exist** |
| `.claude/` directory | **does not exist** |

**Nothing is auto-injected into sessions from this repository.** There is
no `CLAUDE.md` and no `.claude/` directory, so the harness loads no Aurum
knowledge at session start. The current Aurum-specific startup context is
**zero tokens**. This is the single most important input to the design
below, and it inverts the brief's framing: there is no injected context to
reduce.

## B. Knowledge inventory

| Directory | Tokens | Files | Share |
|---|---|---|---|
| `docs/evidence` | 401,473 | 186 | 33.3% |
| `docs/adr` | 203,972 | 67 | 16.9% |
| `apps/core` | 117,778 | 84 | 9.8% |
| root (`README`, `ROADMAP`, `VISION`, `ARCHITECTURE`) | 67,805 | 4 | 5.6% |
| `docs/03-system-architecture.md` | 31,927 | 1 | 2.6% |
| `docs/41-self-improving-research-operating-system.md` | 24,846 | 1 | 2.1% |

Largest single documents: `README.md` at **47,758 tokens** (2,159 lines,
zero inbound links), `docs/03-system-architecture.md` at 31,927,
`docs/adr/README.md` at 24,802.

**Staleness**, by days since last commit:

| Age | Files | Tokens |
|---|---|---|
| 0–7 d | 30 | 121,708 |
| 8–30 d | 162 | 273,712 |
| 31–60 d | 83 | 357,840 |
| 60+ d | 162 | **453,892** |

**245 files (56%) carrying 811,732 tokens (67.2%) have not been touched in
31 days or more.**

## C. Redundancy analysis

| Measure | Value |
|---|---|
| Documents large enough to compare | 424 of 437 |
| Pairs above Jaccard 0.30 | **1** |
| Distinct 9-word shingles | 650,188 |
| Shingles in more than one document | 24,929 (**3.8%**) |
| Orphan candidates (no inbound or outbound links) | 271 files, 686,430 tokens (56.9%) |

The only substantially overlapping pair is
`strategies/failed_breakout/README.md` against
`strategies/trend_pullback/README.md` at 0.364 — two sibling strategy
READMEs sharing boilerplate.

**Stated limitation.** Shingle overlap measures *copied text*, not
restated meaning. Two documents describing the same finding in different
words score as distinct, so 3.8% is a **lower bound** on semantic
redundancy. What it rules out is the cheap win: there is no
copy-paste bloat to deduplicate.

**Orphan status is a candidate list, not a verdict.** A document with no
markdown links is not proven unused — a human may open it directly, and
nothing here measures that.

## D. Memory architecture

### The budget, computed from measured item counts

| Layer | Items | Tokens/row | Total |
|---|---|---|---|
| L1 mission state | 1 | 70 | 70 |
| L2 validated findings | 25 *(design cap)* | 46 | 1,150 |
| L3 active questions | 10 *(design cap)* | 29 | 290 |
| L4 campaign registry | **49** *(measured)* | 30 | 1,470 |
| L5 decision registry | **66** *(measured)* | 19 | 1,254 |
| L6 archive | 0 — pointers only | 0 | 0 |
| Headings and provenance | | | 350 |
| **TOTAL** | | | **4,584** |

**Within the 5,000 target, with 416 tokens of headroom.**

Campaign and decision counts are measured from the tree. Finding and
question caps are **design parameters, not measurements** — they are
choices about how much to carry, and are labelled as such.

### Why L5 rows are terse

| L5 row format | Tokens/row | Total | Verdict |
|---|---|---|---|
| verbose — id, date, title, rationale, evidence, status | 33 | 5,508 | **OVER** |
| terse — id, date, title, status | 19 | **4,584** | WITHIN |

Row format is the only lever available: ADR status cannot trim L5 because
**64 of 66 ADRs are `Approved`** (1 Superseded, 1 Candidate). Rationale and
evidence pointers stay in the decision file and are fetched only when a
decision is revisited, which is rare. Carrying them in every session costs
508 tokens for no routine gain.

### Folder structure

```
docs/memory/
  STATE.md                 generated; the only file a session reads
  l1-mission.yaml          hand-edited, ~10 lines
  l2-findings.yaml         one record per validated finding
  l3-questions.yaml        one record per open question
  l4-campaigns.yaml        one record per campaign; generated from docs/evidence/
  l5-decisions.yaml        one record per decision; generated from docs/adr/
  build_context.py         STATE.md generator
```

L6 is not a directory. **The archive is the existing repository** —
`docs/`, `docs/evidence/`, `docs/adr/` stay exactly where they are. Nothing
is moved, so nothing breaks.

### File schemas

```yaml
# l2-findings.yaml
- id: F-014                      # stable, never reused
  description: TSMOM not supported on 13 instruments
  confidence: MEASURED           # MEASURED|VERIFIED|PARTIAL|ASSUMED|SPECULATIVE
  evidence: docs/evidence/p500/tsmom.json
  sample: 2567 non-overlapping blocks
  validated: 2026-09-21          # ISO date
  status: ACTIVE                 # ACTIVE|SUPERSEDED|RETIRED
  superseded_by: null            # finding id, when status is SUPERSEDED

# l3-questions.yaml
- id: Q-003
  question: Can the pipeline detect a planted 2%/yr effect?
  priority: P1                   # P1|P2|P3
  status: OPEN                   # OPEN|IN_PROGRESS|ANSWERED
  next_action: run the planted-effect harness
  answered_by: null              # finding id, when ANSWERED

# l4-campaigns.yaml
- id: C-P500
  purpose: pre-registered TSMOM test
  outcome: NOT SUPPORTED
  evidence: docs/evidence/p500/
  decision: do not re-run on the expanded universe

# l5-decisions.yaml
- id: D-0042
  date: 2026-09-21
  title: adopt the OANDA practice endpoint
  rationale: wire-verified 401 with a stable error envelope
  evidence: docs/evidence/p404/contact.json
  status: ACTIVE                 # ACTIVE|SUPERSEDED|REVERSED
```

### Database schema

**Recommendation: do not use one.** `MEASURED` basis:

The repository already runs Postgres with 60 import contracts and a
migration chain. Adding five tables would add a migration, a repository
module, a schema grant test and a live database dependency to a file that
must be readable when the database is down — which is exactly when an AI
session needs orientation most.

The corpus is **150 records across five layers**. YAML in git gives
version history, diff review, offline reads, and no new dependency. A
database becomes justified when a layer exceeds roughly 1,000 records or
needs concurrent writers; neither is close. If one is ever needed the
schema is the YAML above, one table per layer, `id` as primary key.

### The build_context pipeline

```
build_context.py
  1. read l1-mission.yaml                      -> verbatim
  2. read l2-findings.yaml,  status == ACTIVE  -> sort by confidence, cap 25
  3. read l3-questions.yaml, status != ANSWERED-> sort by priority, cap 10
  4. read l4-campaigns.yaml                    -> all 49, one line each
  5. read l5-decisions.yaml, status == ACTIVE  -> one line each
  6. emit STATE.md, then ASSERT its token count
     -> tokens > 5000: exit non-zero, name the layer that overflowed
  7. append provenance: git SHA, build date, per-layer counts
```

**Step 6 is the load-bearing one.** A context file with no enforced ceiling
becomes the thing it was built to replace. The build fails rather than
emitting an oversized file, and CI runs the build.

## E. Migration roadmap

| Step | Work | Mechanical? | Cost |
|---|---|---|---|
| 1 | `l5-decisions.yaml` from the 67 ADR header tables | **yes** — they already carry ID, Status, Date | ~1 h |
| 2 | `l4-campaigns.yaml` from the 49 `docs/evidence/` directories | **partly** — id and evidence path are mechanical; purpose, outcome and decision need the headline read | ~3 h |
| 3 | `l1-mission.yaml` written by hand from P600's verdict | no | ~15 min |
| 4 | `l3-questions.yaml` from P600's value-of-information table | no | ~30 min |
| 5 | **`l2-findings.yaml` — extract findings from campaign write-ups** | **no** | **~8 h** |
| 6 | `build_context.py` plus the ceiling assertion and a CI check | yes | ~2 h |

**Step 5 is the whole cost and it cannot be automated.** No file in the
repository classifies as L2:

> Findings are not documents. They are claims *inside* campaign write-ups.

The classifier assigned 142 files to L4, 67 to L5, 220 to L6, 2 to L1 — and
**zero to L2**. Every other layer maps from structure that already exists.
L2 requires a human or a model to read 49 campaign documents and decide
what each one established. That is the honest price of the architecture.

## F. Risks

**1. The decision log has already been tried here and it failed.**
`MEASURED`. `docs/Research/DECISIONS.md` exists, contains a template with
the fields `Date / Decision / Reason / Evidence / Approved By`, and **has
zero entries**. It is 24 tokens of unused scaffolding. A memory layer that
depends on discipline will meet the same end; this is the strongest
evidence in the repository against the whole proposal, and it is why
steps 1, 2 and 6 are specified as *generated* rather than hand-maintained.

**2. Silent staleness is worse than no memory.** A findings file that
says `ACTIVE` about something P600 invalidated will be trusted precisely
because it is compact. Mitigation: `validated` is a required field, and
`build_context.py` flags any ACTIVE finding older than 90 days.

**3. Compression destroys the falsifiability the repository is built on.**
Aurum's evidence documents carry grades, sample sizes and caveats. A
46-token row cannot. Mitigation: every row carries an `evidence` path, and
the rule is that a row is a *pointer with a summary*, never a replacement.

**4. The token estimate is from the wrong tokenizer.** `cl100k_base` is
OpenAI's, not Claude's. Every token figure here carries roughly ±10–20%
error. The 4,584 budget could really be ~5,500. **The 54,820 floor and the
39,309 ramp do not have this problem** — those are billed numbers from the
API, not estimates.

**5. The context measurement is one session on one machine.** `n = 1`.
The ramp, the floor and the median all describe this session's history. They
do not generalise, and the script says so.

## G. Estimated token reduction

**Against the brief's stated target: the target is not achievable and
should be restated.**

| Quantity | Measured |
|---|---|
| Platform floor (system prompt + tools) | **54,820** — not reducible by Aurum |
| Current Aurum startup context | **0** — no `CLAUDE.md` exists |
| Proposed `STATE.md` | 4,584 (estimate, ±10–20%) |
| **Net change to startup context** | **+4,584 — an increase** |

The gain is not in startup size. It is in what startup size buys:

| Quantity | Measured |
|---|---|
| Rediscovery ramp, first 40 turns after a reset | **+39,309** |
| Reset points in the measured session | **9** |
| Ramp cost across the session | **~354,000** |
| Cost of `STATE.md` at 9 resets | ~41,000 |
| **Net saving, if the ramp is fully eliminated** | **312,525 — 7.6× its cost** |

**The "if" is doing real work and is not measured.** Nothing here
establishes that `STATE.md` eliminates the ramp rather than reducing it.
A conservative reading: if it removes half the ramp, the net saving is
135,634 tokens per session — still 3.3× its cost.
**Whether it removes any of it is the one thing this audit could not
measure, and it is marked UNKNOWN.**

## H. Estimated maintenance cost

| Layer | Update trigger | Automated? | Per-milestone cost |
|---|---|---|---|
| L1 | bottleneck or priority changes | no | ~5 min |
| L2 | a campaign establishes a finding | no | ~10 min |
| L3 | a question opens or closes | no | ~5 min |
| L4 | a campaign completes | generated | 0 |
| L5 | an ADR is added | generated | 0 |
| L6 | never | n/a | 0 |

**~20 minutes of human judgement per milestone**, against a measured
milestone cadence from P600 of roughly one per 10 elapsed hours.

**The honest risk is that 20 minutes is exactly the cost that
`DECISIONS.md` failed to pay.** The mitigation is that L4 and L5 — 2,724 of
the 4,584 tokens, 59% — are generated from structure that already exists,
so the layer degrades gracefully rather than emptying out.

---

## Trying to destroy these conclusions

**"You measured one session and generalised."** The context figures are
n = 1 and are labelled so. What survives that limitation: the 54,820 floor
is a property of the platform, not the session, and the 3.8% duplication
and 1,207,152-token corpus are properties of the repository, measured
independently of any transcript.

**"The 3.8% duplication figure understates redundancy."** Agreed and
stated. Shingle overlap cannot see restated meaning. The claim it supports
is narrow: there is no copy-paste bloat. Whether 49 campaign documents say
the same thing in different words is not measured here and is **UNKNOWN**.

**"Orphan candidates at 56.9% sounds like a finding but isn't."** Correct.
Absence of a markdown link does not prove disuse. It is reported as a
candidate list precisely because the stronger claim is unsupported.

**"The whole proposal rests on an unmeasured assumption."** Yes — that
`STATE.md` actually shortens rediscovery. Section G marks it UNKNOWN rather
than modelling it. The cheapest way to find out is to build L1, L4 and L5
(the generated layers, ~3 hours, zero ongoing cost) and measure the ramp
across the next few resets against the 39,309 baseline recorded here.

**What would falsify the design.** If the next session's ramp, with
`STATE.md` present, is not materially below 39,309 tokens, the layer does
not pay for itself and should be deleted rather than maintained.

---

## Verdict

**The repository does not have a duplication problem, a document-bloat
problem, or an injected-context problem. It has a rediscovery problem.**

Measured: 3.8% literal duplication, zero auto-injected tokens, 1,108 file
reads across 6,049 turns — and +39,309 tokens burned re-orienting after
each of 9 context resets.

The `<5,000` target cannot be met against total context, because the
platform floor is 54,820 tokens that Aurum does not own. It **can** be met
against Aurum-specific state, at a computed 4,584 tokens, and the honest
framing is that this is an **addition** which pays for itself only if it
shortens rediscovery — which this audit could not measure and marks
UNKNOWN.

**Nothing was implemented.** The brief said audit first, measure first,
design second. The three scripts measure; this document designs; the
migration roadmap is costed but not started.

**Reproducibility.** `inventory.py` and `layers.py` re-run byte-identically.
`context.py` does not, because the object it measures is this live session's
transcript, which grows while the script runs — a property recorded here
rather than hidden.
