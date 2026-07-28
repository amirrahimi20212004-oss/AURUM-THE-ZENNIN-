# 72 — Daily Briefing Engine

**Milestone 54.** Decision record: [ADR-0056](adr/adr-0056-daily-briefing-engine.md).
Module: `aurum_core.operator.daily_briefing`.

## 1. Purpose

The Daily Briefing Engine turns one already-complete daily plan into the artefacts an operator actually reads before a trading session. It is a **pure presentation layer**: it decides nothing, computes nothing, stores nothing.

It answers a single question — *"give me today's plan in the form I need it"* — in four forms: the Python domain model, Markdown, plain text, and JSON.

## 2. The pipeline

```
Research
    ↓
Operator Snapshot      (Milestone 52, aurum_core.operator.operator_intelligence)
    ↓
Daily Planning         (Milestone 53, aurum_core.operator.daily_planning)
    ↓
Daily Briefing         (Milestone 54, aurum_core.operator.daily_briefing)
    ↓
Presentation Interfaces
```

Each arrow is one-directional. The briefing layer consumes the two boxes above it and is consumed by whatever sits below; nothing below it exists yet, which is why `render_all` returns strings rather than driving a transport.

## 3. What this module may and may not do

| May | May not |
|---|---|
| Consume `DailyPlan`, `DailyPlanComparison`, `DailyPlanningExplanation` | Import `research.*` or `portfolio.*` |
| Consume `OperatorSnapshot` | Import feature engineering, ranking, or validation modules |
| Copy, filter on an already-assigned label, and `len()` | Rank, score, classify, average, or threshold anything |
| Format values for display | Perform market calculations |
| Read through `daily_planning`'s public functions | Open a database session or touch `daily_planning.repository` functions |
| — | Persist anything; own a schema, role, table, or migration |

Enforced structurally by `test_operator_daily_briefing_no_circular_import.py` and `test_operator_daily_briefing_regression.py` — see §22.

## 4. The briefing model

`DailyBriefing` is a frozen aggregate of audit metadata, three plan-identity fields, and ten sections:

| Field | Type |
|---|---|
| `audit` | `BriefingAudit` |
| `plan_date` / `plan_status` / `plan_version` | `date` / `str` / `int` |
| `executive_summary` … `changes` | the ten sections below |

`BRIEFING_SECTION_KEYS` fixes their order; `BRIEFING_SECTION_TITLES` fixes their headings. Both are the single source of ordering for every renderer.

`build_daily_briefing(inputs, *, generated_at, renderer_version, briefing_id=None, parameters_version=…)` is the pure assembly entry point. It touches no database. It raises `ValueError` for a naive `generated_at`.

`BriefingInputs` bundles what a briefing is built from: `plan`, `comparison`, `explanation`, and an optional `operator_snapshot`.

## 5. Audit metadata

Every briefing carries a complete `BriefingAudit`:

| Field | Source |
|---|---|
| `briefing_id` | **Derived** — SHA-256 over the canonical audit tuple, prefixed `brf-` |
| `daily_plan_version_id` | The plan version briefed |
| `operator_snapshot_id` | **Derived** — `operator-snapshot:<isoformat>`; the snapshot is schema-less (ADR-0054) |
| `generated_at` | The instant the briefing was built (always the instant the plan was read at) |
| `renderer_version` | `RENDERER_VERSION`, bumped when any output *encoding* changes |
| `parameters_version` | `BRIEFING_PARAMETERS_VERSION`, bumped when any section's *content* changes |
| `source_artefacts` | Every upstream artefact read, in fixed order |

Source artefacts appear in this order: the plan version, the snapshot, the comparison, the explanation, then one per watchlist entry and one per evidence reference — each in the order the planning layer returned it. Kinds are drawn from `KNOWN_SOURCE_ARTEFACT_KINDS`.

The briefing id is **reproducible**: identical inputs at an identical instant always yield the identical id. This is a deliberate departure from the platform's UUID4 convention — see ADR-0056 Context.

## 6. Executive Summary

Copied from `DailyPlan.executive_summary`: `market_outlook`, `overall_readiness`, `todays_focus`, `expected_volatility`, `portfolio_readiness`, `research_confidence`, `validation_confidence`, `highest_priority_opportunities`, `primary_risks`.

`headline` is produced by the planning layer's own `build_daily_planning_summary` — reused, never re-worded here.

## 7. Market Overview

`market_outlook` and `expected_volatility` from the plan's executive summary; `high_importance_macro_event_count` from the macro agenda; all five `ScenarioAssessment`s copied verbatim, in the planning layer's own fixed order.

Three fields — `market_readiness_level`, `latest_regime_context`, `market_data_freshness_minutes` — come from `OperatorSnapshot` and are `None` unless a snapshot is supplied. The snapshot is never rebuilt to populate them (ADR-0056 Context).

## 8. Priority Opportunities

The watchlist entries whose **persisted** `priority_level` is `critical` or `high`, in existing `priority_rank` order, plus a `count`.

This deliberately reads the persisted row rather than the recomputed executive summary: a briefing reports what the plan *decided*, not what the same inputs would decide again now.

## 9. Watchlist

Every persisted watchlist entry, with all fourteen operator-facing fields, plus the six counts copied from `Watchlist` (never recounted). The persistence-only fields (`watchlist_entry_id`, `daily_plan_version_id`, `created_at`) are deliberately absent from the entry and appear in the audit instead.

## 10. Macro Agenda

Every caller-supplied `MacroEvent`, in the planning layer's own chronological order, with `total_count`, `high_importance_count`, `volatility_window_count`, `market_holiday_count`.

## 11. Risk Outlook

A field-for-field copy of `daily_planning.read_models.RiskOutlook`.

## 12. Portfolio Summary

A field-for-field copy of `daily_planning.read_models.PortfolioSummary`.

## 13. Operator Checklist

A field-for-field copy of `daily_planning.read_models.OperatorChecklist` — seven lists and no scalars.

## 14. Explanation Summary

The six answers `daily_planning.explanation.explain_daily_plan` already produced — *why*, *why not*, *what changed from yesterday*, *what evidence changed*, *what to monitor first*, *what would invalidate* — plus the evidence trail and its count. No seventh answer is composed here, and none of the six is rewritten.

## 15. Day-over-day Changes

A field-for-field copy of `daily_planning.comparison.DailyPlanComparison`, including its own already-composed `narrative`: added/removed opportunities, per-opportunity priority deltas, and the five change flags.

## 16. The document IR and the renderer registry

`build_briefing_document(briefing)` flattens the briefing exactly once into `BriefingDocument`:

- `BriefingField(label, value)` — a labelled scalar, always a single-line string
- `BriefingList(label, values)` — a labelled sequence
- `BriefingItem(key, title, fields, lists)` — a repeating sub-block
- `BriefingDocumentSection(key, title, fields, lists, items)`

Every serialised renderer walks **only** this structure. That is what makes renderer equivalence a structural property rather than a coding convention (ADR-0056 Context).

`render(briefing, *, fmt)` dispatches over `KNOWN_BRIEFING_FORMATS = ("markdown", "text", "json")` and raises `UnknownBriefingFormatError` otherwise. `render_all(briefing)` returns all three. `BRIEFING_RENDER_TARGETS` additionally names `"domain"` — the Python model itself, which is not a string format.

Value formatting (`_format_value`): `None`/empty → `-`; `bool` → `yes`/`no` (checked before `int`); `Decimal` → `str` (never `float`); `datetime`/`date` → `isoformat`; everything else → whitespace-collapsed `str`.

## 17. Markdown renderer

`# title`, `## section`, `### item`; fields as `- **Label**: value`; lists as a bold label followed by `- value` bullets. Empty lists render `- (none)`. Output always ends with exactly one newline and carries no trailing whitespace on any line.

## 18. Plain-text renderer

Upper-cased headings underlined with `=` (title) and `-` (sections); fields as `Label: value`; list headers as `Label:` followed by indented `- value`; items as `  [title]` with 4-space-indented fields. The grammar is deliberately unambiguous — no label contains `": "`, and every field always carries a value — so the output can be parsed back.

## 19. JSON renderer

`{title, audit: {fields, source_artefacts}, sections: [{key, title, fields, lists, items}]}`, indented by 2, `sort_keys=False` (ordering already comes from the IR), `ensure_ascii=False`. `render_json_object` returns the same structure as plain Python. An empty list is a genuine `[]` — the one encoding difference from the text-shaped renderers, never an information difference.

## 20. Generation entry points

| Function | Behaviour |
|---|---|
| `gather_briefing_inputs(plan_id, *, at, evidence=None, operator_snapshot=None)` | Reads plan, comparison, and explanation |
| `generate_daily_briefing(plan_id, *, at, …)` | The above plus `build_daily_briefing`; `at` is both the read instant and `generated_at` |
| `generate_current_daily_briefing(*, at, …)` | `None` when no plan has ever been generated |
| `render_daily_briefing(plan_id, *, at, fmt, …)` | Generate and render in one call |

`generation.py` is the only file in the subpackage that reads anything, and it adds no logic of its own.

## 21. Verification

- Black, Ruff, MyPy `--strict` — clean.
- `lint-imports` — 39 contracts kept, 0 broken (unchanged; no new contract was needed).
- Full `make check` — **9396 passed, 1 skipped**, 3h02m39s (up from 8298: exactly 8298 + 1098, confirming zero regressions elsewhere). MyPy `--strict` clean across 1117 source files, up from 1095.

## 22. Test suite

| File | Tests | Covers |
|---|---|---|
| `test_operator_daily_briefing_sections.py` | 257 | Field-for-field copy of all ten sections |
| `test_operator_daily_briefing_document.py` | 211 | The IR, value formatting, ordering |
| `test_operator_daily_briefing_regression.py` | 204 | AST guards on "no business logic", immutability, public interface |
| `test_operator_daily_briefing_renderers.py` | 118 | Registry, per-renderer output shape, audit visibility |
| `test_operator_daily_briefing_equivalence.py` | 93 | Parse-back renderer equivalence over eight plan shapes |
| `test_operator_daily_briefing_assembly.py` | 89 | Section wiring, plan identity, snapshot optionality |
| `test_operator_daily_briefing_audit.py` | 66 | Deterministic ids, derived references, source artefacts |
| `test_operator_daily_briefing_no_circular_import.py` | 48 | Structural import boundaries, no persistence |
| `test_operator_daily_briefing_generation.py` | 12 | DB-dependent end-to-end wiring |
| **Total** | **1098** (1086 pure + 12 DB-dependent) | |

Well above the required minimum of 300. The ratio is deliberate: every planning artefact this layer consumes is a frozen dataclass, so almost everything is provable without Postgres, and the twelve DB-dependent tests exist only to prove the thin `generation.py` wiring.

Shared fixtures live in `tests/support/daily_briefing_fixtures.py`; the three parse-back helpers used by the equivalence suite live in `tests/support/daily_briefing_parsers.py`.
