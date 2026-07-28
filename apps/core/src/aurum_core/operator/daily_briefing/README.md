# `aurum_core.operator.daily_briefing`

**Milestone 54 — Daily Briefing Engine.** Specification: `docs/72`.
Decision record: `docs/adr/adr-0056-daily-briefing-engine.md`.

## What this module is

The presentation layer at the end of the operator pipeline:

```
Research → Operator Snapshot → Daily Planning → Daily Briefing → Presentation Interfaces
```

It takes one already-complete `DailyPlan` (plus the comparison and
explanation the planning layer already produced for it) and renders it
into four targets: the Python domain model, Markdown, plain text, and
JSON.

## What this module is not

It performs **no** research, ranking, scoring, feature generation,
portfolio mutation, market calculation, or business logic of any kind.
Every value it emits was decided one layer down. Where a field looks
computed it is a `len()` over a tuple this module was handed, or a
filter on a label the planning layer already assigned — never a
re-classification.

## Persistence

**None.** No schema, no table, no migration, no role. A briefing is a
projection of a plan, not a record in its own right: it is reproducible
from its plan version at any time, so persisting it would create a
second copy of already-durable facts that could drift from the first.
This is the same schema-less stance `operator_intelligence` (Milestone
52, ADR-0054) takes, and the opposite of `daily_planning` (Milestone 53,
ADR-0055), which genuinely owns the `operator` schema — the two
subpackages beside this one bracket both options, and this module takes
the lighter of them for reasons ADR-0056 sets out in full.

## Import boundaries

Consumes `daily_planning` and `operator_intelligence` only. It imports
no `research.*`, no `portfolio.*`, no feature engineering, no ranking,
no validation, and no other lower-level domain module — a stricter rule
than the existing import-linter contract for `aurum_core.operator`
enforces, so `test_operator_daily_briefing_no_circular_import.py`
enforces the remainder structurally. **No new contract was required.**

## Layout

| File | Role |
| --- | --- |
| `model.py` | The briefing domain model — ten frozen sections plus `DailyBriefing` |
| `sections.py` | The ten section builders (pure copies/filters over `DailyPlan`) |
| `briefing.py` | `build_daily_briefing` — pure assembly, no DB |
| `audit.py` | `BriefingAudit`, deterministic `briefing_id`, source artefacts |
| `document.py` | The renderer-neutral document IR every renderer walks |
| `render_markdown.py` / `render_text.py` / `render_json.py` | The three serialised renderers |
| `renderers.py` | Format registry, `RENDERER_VERSION`, `render`/`render_all` |
| `generation.py` | The only DB-touching file — reads the plan, calls through |
