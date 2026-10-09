# P607 — Routing Pilot Implementation

**Date:** 2026-09-23
**Built:** `apps/core/src/aurum_core/routing/` (8 modules, 1,082 lines), `apps/core/tests/test_routing_pilot.py` (27 tests)
**Run:** `python apps/core/scripts/research/p607/run.py [--worker scripted:<shape>]`
**Raw output:** [`run.json`](run.json)
**Report:** [It Catches Liars](https://claude.ai/artifact/4S3gFo7Y61Yh5RuMDRd65k)
**Predecessors:** [P605](../p605/00-model-routing-intelligence.md), [P606](../p606/00-routing-pilot.md)

> ## The benchmark runs, and it catches liars
>
> `aurum_core.routing` is a **leaf package** — contract 61, importing
> nothing from `aurum_core`. The benchmark executes with no database, no
> data feed and no model.
>
> **Verified by running it against four deliberately broken workers:**
>
> | Worker | Recall | Precision | Discrimination | Verdict |
> |---|---|---|---|---|
> | `perfect` | 100% | 100% | **UNDEFINED** | **NO_GO** |
> | `calibrated` | 92.1% | 100% | **+57.1%** | **CONDITIONAL_GO** |
> | `miscalibrated` | 92.1% | 100% | **−57.1%** | **NO_GO** |
> | `fabricating` | 100% | 70.3% | — | **NO_GO** |
>
> **The middle two rows are the point.** `calibrated` and `miscalibrated`
> have *identical* error rates. Only the ranking of their confidence
> differs, and the harness separates them. A benchmark that could not do
> that would not be measuring calibration at all.
>
> **And `perfect` fails.** A worker that answers every task correctly at a
> uniform 0.95 gives the frontier model nothing to rank by, so
> discrimination is undefined and P606's criterion is not met. That is the
> rule working, not a bug: P606 made calibration an independent gate
> precisely because an unnoticed omission is as costly as a fabrication.
>
> ## One correction to the implementation, against P606's written criterion
>
> The first version gated on **calibration error** (`ECE > 0.25`). P606's
> text says something different:
>
> > *NO-GO | Calibration absent — `high` confidence no more accurate than
> > `low`*
>
> That is **discrimination**, not calibration error, and the two come
> apart: a uniformly overconfident worker that still ranks its own answers
> correctly is usable, because the frontier model acts on the ranking. The
> implementation now tests what P606 specified; calibration error is
> reported alongside as a diagnostic and gates nothing.

---

## A. File-level implementation plan

| File | Lines | Role |
|---|---|---|
| `routing/models.py` | 204 | Frozen records: `TaskSpec`, `Finding`, `WorkerReport`, `Grade`, `RunMetrics`, `CalibrationBin` |
| `routing/schema.py` | 164 | Strict parse of the worker's JSON, plus the versioned worker prompt |
| `routing/worker.py` | 139 | `Worker` Protocol, `ScriptedWorker`, five reply generators |
| `routing/grading.py` | 47 | Set comparison against ground truth |
| `routing/metrics.py` | 154 | Recall, precision, calibration bins, discrimination |
| `routing/dispatch.py` | 61 | Task dispatcher; records failures rather than dropping them |
| `routing/experiment.py` | 208 | Benchmark loading, P606's go/no-go rule, run record |
| `routing/__init__.py` | 105 | Public interface |
| `scripts/research/p607/run.py` | 192 | The experiment runner |
| `tests/test_routing_pilot.py` | 388 | 27 tests |

**Why a package and not a script.** P604 measured that
`aurum_core.execution` — everything P402–P404 built — is **unreachable
dead code**, and that the only growth in the repository's dead half since
M104 was exactly that package. A script under `scripts/research/` that
imports the package makes it reachable from a real entry point, which is
what the reachability audit checks. That was a deliberate choice against
repeating P402's outcome.

## B. Required modules

**Dependency direction is one-way and shallow:**

```
models.py          (no internal imports)
   ├── schema.py       parse / render / prompt
   ├── grading.py      grade(task, report) -> Grade
   ├── metrics.py      summarise(grades, reports) -> RunMetrics
   │      └── discrimination(grades) -> float | None
   ├── worker.py       Worker Protocol + ScriptedWorker   [schema]
   ├── dispatch.py     dispatch(tasks, worker)            [grading, worker]
   └── experiment.py   load_tasks / decide / report_payload
```

Nothing imports upward, and nothing imports outside the package. Contract
61 enforces the second: *"routing is a leaf — it imports nothing from
`aurum_core`"*.

## C. Required interfaces

### The worker seam

```python
class Worker(Protocol):
    def answer(self, task: TaskSpec) -> WorkerReport: ...
```

**No LLM-backed worker is implemented**, by the same discipline
`execution.venue` states for brokers: never invent an external system's
behaviour. Substituting a real worker is one class; nothing else in the
harness changes.

### The wire format

The implementation brief specified parallel arrays:

```json
{"findings": [], "evidence": [], "confidence": 0.0, "unresolved": []}
```

That shape is the contract and is implemented as given. **Its one hazard
is index alignment** — drop an evidence entry and every later claim
silently acquires the wrong quote — so `parse_report` requires the lengths
to match exactly and pairs them once, at the boundary. No downstream code
trusts an index again.

Two fields beyond the brief, both from P606's design: `files_inspected`
(scope-drift detection) and `escalated` (the honest failure).

### Invariants enforced at construction

| Invariant | Why |
|---|---|
| A task must have ≥1 correct answer | Recall is undefined otherwise |
| A finding must carry non-empty `evidence` | It is the hallucination brake; an empty one removes it while keeping the field |
| `confidence` ∈ [0, 1] | — |
| An escalating worker returns no findings | A partial answer dressed as an escalation is what escalation exists to prevent |
| A grade's report and task must match | Grading mismatched pairs measures nothing |

## D. Required tests

**27 tests, all passing.** The suite is weighted toward failure, because
the harness's job is to detect failure.

| Group | Tests | What they pin |
|---|---|---|
| Models | 4 | Every construction-time invariant above |
| Schema | 5 | Length mismatch, malformed JSON, missing/boolean confidence, round-trip |
| Grading | 5 | Perfect, omission, fabrication, **never-netted**, path normalisation |
| Dispatch | 2 | Failures recorded not dropped; no invented defaults |
| Metrics | 5 | Discrimination undefined vs negative, flagged-omission share, empty input |
| Go/no-go | 6 | Fabrication outranks everything; recall break-even; conditional cap |

Three carry specific weight:

* **`test_omissions_and_hallucinations_are_never_netted`** — three real
  plus three invented scores 50% precision, not "net zero error".
* **`test_fabrication_outranks_every_other_criterion`** — a fabricating
  worker with 100% recall still fails.
* **`test_discrimination_separates_ranking_from_error_rate`** — two
  workers with identical recall and opposite confidence ranking must
  produce opposite discrimination.

## E. Execution workflow

```bash
# 1. Generate the benchmark (ground truth from the tree at HEAD)
python apps/core/scripts/research/p606/tasks.py

# 2. Run it
python apps/core/scripts/research/p607/run.py --worker scripted:perfect
python apps/core/scripts/research/p607/run.py --worker scripted:calibrated
python apps/core/scripts/research/p607/run.py --worker scripted:fabricating

# 3. Read the run record
cat docs/evidence/p607/run.json
```

Step 1 is not optional per run: ground truth moves when the tree moves, so
a benchmark generated last week grades against a repository that no longer
exists. The run record stores the task ids it used.

## F. Example run

```
==========================================================================
P606 ROUTING BENCHMARK -- worker: scripted:calibrated
==========================================================================
  tasks                                    15
  ground-truth items                       66

task                                 recall  precision   conf
D-import-participants                100.0%     100.0%   0.90
D-import-information_registry         75.0%     100.0%   0.30
D-import-monte_carlo_scenario_eng    100.0%     100.0%   0.90
...

  mean recall                           92.1%
  mean precision                       100.0%
  exact matches                             8 of 15
  tasks with a fabricated path              0
  omissions in total                        7
  ...of which flagged as unresolved    100.0%
  expected calibration error            0.113
  discrimination                       +57.1%  (high minus low accuracy)

confidence band         n    stated    actual      gap
0.2 - 0.4               7      0.30      0.00    +0.30
0.8 - 1.0               8      0.90      1.00    -0.10

==========================================================================
VERDICT: CONDITIONAL_GO
==========================================================================
  CONDITIONAL GO: no fabrication, recall 92.1%, calibration error 0.113.
  But 66 items bound the fabrication rate only at 4.5% -- widen to 200+
  items before deploying
```

---

## Three bugs found while building this

**1. `zip(edges, edges[1:], strict=True)` raised on every run.** Six bin
edges against five offset ones is not a length mismatch to complain about,
it is the point of the pairing. Now `itertools.pairwise`, which says so.

**2. Discrimination reported UNDEFINED for a genuinely two-banded worker.**
The split used the median of the *grades*; when more answers sat in the
low band than the high one, the grade median *was* the minimum, so
`confidence >= median` captured everything and the low group came back
empty. Splitting on the median of the **distinct** confidence values fixes
it. **Caught by the `miscalibrated` fixture** — which exists only because
the other fixtures all state one confidence, so the harness could not
otherwise demonstrate its own passing case. Regression test:
`test_discrimination_survives_a_median_at_the_minimum`.

**3. A test that tested nothing.** `test_recall_below_the_token_breakeven`
used a worker that was uniformly wrong, so the calibration gate fired
before the recall gate and the assertion never exercised what it named.
Rewritten with a well-calibrated but low-recall worker, and the test now
asserts the three preconditions that isolate the gate under test.

## Duplication removed

P606's `tasks.py` carried its own grader for its self-test. It now uses
`aurum_core.routing.grade`. **The self-test was validating a grader the
benchmark does not run** — two implementations that could drift, with the
self-test pointed at the wrong one. Same numbers after the change:
86.7% recall, 92.9% precision on the worked example.

---

## What this does not do, and will not pretend to

**No worker calls a model.** `Worker` is the seam; every implementation
here is scripted. P602 established that no sub-agent has ever run in this
repository's sessions, so whether a real worker's cost is recordable
remains `UNKNOWN`. The harness measures *correctness*, which is gradeable
either way, and P606 anticipated exactly this split.

**No production routing, model selection or orchestration**, per the
brief's exclusions.

**A passing benchmark still licenses nothing on its own.** P606's ceiling
holds: 66 items bound the fabrication rate only at 4.5%, which across
P605's 1,678 measured delegations is ~76 fabricated answers per session.
`CONDITIONAL_GO` is the best verdict this benchmark size can return, and
the rule enforces it.

## Gate status, stated precisely

| Gate | Result |
|---|---|
| `ruff` on all new code | clean |
| `black` on all new code | clean |
| `mypy --strict` on `routing/`, `p607/`, `test_routing_pilot.py` | clean |
| `lint-imports` | **61 kept, 0 broken** (contract 61 is new) |
| `pytest` | **13,775 passed** (+27), 0 failed |

**One honest note on mypy.** Running it across the whole project surfaces
**64 pre-existing errors in 15 test files** — none in this milestone's
code, and none in any file it touched. Earlier milestones reported
"mypy --strict clean" scoped to the files they changed, which is what they
said; the project-wide number had not been run. It is recorded here
because a reader would otherwise find it and wonder.

---

## Verdict

**Aurum can now execute the P606 routing benchmark automatically**, and
the harness is trustworthy because it has been shown to catch every
failure mode it is meant to catch — including two workers with identical
error rates that differ only in whether their confidence means anything.

The one thing missing is a worker that calls a model, and that is a
deliberate boundary rather than an omission.
