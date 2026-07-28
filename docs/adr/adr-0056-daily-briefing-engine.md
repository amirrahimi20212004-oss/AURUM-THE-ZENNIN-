# ADR-0056 — Daily Briefing Engine (Milestone 54)

| Field | Value |
|---|---|
| ADR ID | ADR-0056 |
| Status | **Approved** |
| Date | 2026-07-28 |
| Amends | `docs/03-system-architecture.md` §2/§3 (operator pipeline note); `docs/41-self-improving-research-operating-system.md` §11 (M54 marked built) |
| Creates | `docs/72-daily-briefing-engine.md`; `aurum_core.operator.daily_briefing` (new subpackage under the existing `aurum_core.operator` top-level package, ADR-0054/ADR-0055). **No schema, no role, no migration.** |
| Concerns | Milestone 54, exactly the scope the instruction approved — a pure presentation layer over the completed Daily Planning Engine, no research, no ranking, no scoring, no business logic |

## Context

**The Daily Briefing Engine transforms an already-complete planning artefact into operator-facing outputs, and does nothing else.** The instruction is unusually explicit about the negative space: "The briefing layer must perform no research, ranking, scoring, feature generation, portfolio mutation, market calculations, or business logic. It simply transforms an already-complete planning artefact into operator-facing outputs." Every decision below follows from taking that literally rather than approximately.

**Why planning and briefing are separate contexts at all** — the question this ADR is required to document. The Daily Planning Engine (Milestone 53) *decides*: it classifies priority into tiers, assigns readiness levels, judges scenario likelihood, and composes explanations, and it records those decisions immutably against a `DailyPlanVersion`. The Daily Briefing Engine *presents*: it chooses headings, ordering, encodings, and phrasing for an operator about to start a session. These change for entirely different reasons and on entirely different cadences. A new output format (a terminal view, a mobile digest, an email) must never require touching the code that decides which opportunity matters today; conversely, a change to the prioritisation rules must never silently alter a rendering contract that downstream interfaces depend on. Fusing them would mean every presentation change re-enters the audit surface of a decision system — the specific failure this platform's `docs/02` P-06/P-10 immutability rules exist to prevent. Keeping them apart means the briefing layer can be rewritten freely, because it can be proven to have no opinions.

**No persistence: no schema, no role, no migration — deliberately unlike Milestone 53, deliberately like Milestone 52.** The instruction does not ask for one, and a briefing does not warrant one. A briefing is a *projection* of a plan version: given the plan id and the instant, it is fully reproducible. Persisting it would create a second copy of already-durable facts that can drift from the first, and would add a table whose rows can never disagree with their source without indicating a bug. The two sibling subpackages now bracket both options — `operator_intelligence` schema-less (ADR-0054), `daily_planning` genuinely persisted (ADR-0055) — and this milestone takes the lighter one on the merits, not by default. The consequence is recorded honestly under Consequences below: a briefing is not itself an auditable record, only a reproducible view of one.

**No new import-linter contract, as the instruction requires.** Milestone 52's `"operator may not directly import anything beyond common/research/portfolio"` contract already declares `source_modules = ["aurum_core.operator"]`, which governs any subpackage of that root, including this one. Verified empirically: `lint-imports` reports the same 39 contracts kept, 0 broken, before and after this milestone.

**The contract cannot express this milestone's own rule, so a structural test does.** The instruction's boundary — "must never import `research.*`, `portfolio.*`, feature engineering, ranking, validation, or any lower-level domain module" — is strictly *narrower* than the contract, which must keep permitting `research`/`portfolio` because `operator_intelligence` genuinely needs them. `test_operator_daily_briefing_no_circular_import.py` therefore enforces the remainder structurally, exhaustively against the real contract's own forbidden-modules list plus the two the instruction names, and adds a complete positive statement: within `aurum_core`, this subpackage reaches only `common`, its own package, and the two operator siblings it may consume. It further forbids importing `daily_planning.models`/`events`/`lifecycle_ops`/`generation` at all, and permits only the frozen `WatchlistEntry` read model from `daily_planning.repository` — a presentation layer that could record an event or open a session would not be read-only.

**One renderer-neutral document IR, three renderers — the mechanism that makes renderer equivalence structural rather than aspirational.** The instruction requires four targets (Python domain model, Markdown, plain text, JSON) that "must produce equivalent information with deterministic ordering". Three renderers each walking the `DailyBriefing` would satisfy that only by discipline, and would drift the first time a field was added to one and forgotten in the others. Instead `document.build_briefing_document` flattens the briefing exactly once into an ordered tree of labelled scalars, labelled lists, and labelled items, and all three serialised renderers walk *that*, never the model. A field added to the IR appears in all three at once; a field omitted from the IR appears in none. The equivalence tests then parse each rendered artefact **back** into a canonical form and compare all three to one another *and to the IR* — so a value silently dropped by all three renderers still fails.

**Four render targets, three string formats.** `KNOWN_BRIEFING_FORMATS` holds only `markdown`/`text`/`json`, because the Python domain model is not a string encoding — it is the `DailyBriefing` that `build_daily_briefing` already returns and that every serialised renderer is derived from. `BRIEFING_RENDER_TARGETS` names all four. Giving the domain model a `render(...) -> str` entry would mean inventing a fourth string encoding nothing consumes, and `render(briefing, fmt="domain")` therefore raises rather than guessing.

**`briefing_id` is deterministic, not random — the one deliberate departure from this platform's `common.identifiers.new_id` (UUID4) convention.** The instruction names *reproducible* as an explicit architectural principle, and this layer persists nothing, so no primary key must be unique by construction. A SHA-256 over the canonical audit tuple (plan version id, snapshot id, generation instant, renderer version, parameters version) means the same plan rendered at the same instant by the same renderer yields a byte-identical briefing including its own identifier. `new_id()` would break exactly that property, differing only in a field carrying no information. An explicit override exists for the same narrow reason `generate_daily_plan`'s own `daily_plan_version_id` override does.

**`operator_snapshot_id` is derived, not read.** `OperatorSnapshot` is schema-less by ADR-0054's own decision and carries no persisted identity. The only honest, reproducible reference available is its `as_of` instant, which fully determines it (`build_operator_snapshot` is a pure function of `as_of` plus caller evidence). Naming it as a derived reference — `operator-snapshot:<isoformat>` — rather than inventing a fake persisted id keeps the audit trail truthful about what it can and cannot prove.

**The snapshot is optional, and is never rebuilt to populate a field.** Three fields of the Market Overview (`market_readiness_level`, `latest_regime_context`, `market_data_freshness_minutes`) come from `OperatorSnapshot`, which the instruction explicitly permits consuming. `build_daily_plan` builds a snapshot internally but does not return it, so populating those fields unconditionally would mean building a *second* snapshot — wasted work, and worse, one that could differ from the first if data changed between the two calls. They are therefore `None` unless the caller passes the snapshot it already holds, and `generate_daily_briefing` exposes a passthrough for exactly that. A regression test proves the snapshot affects only the Market Overview and no other section.

**Priority Opportunities filters the persisted watchlist, not the recomputed executive summary.** Both answer "which opportunities are highest priority", and they can disagree: `build_daily_plan` reads real persisted `WatchlistEntry` rows but recomputes the `ExecutiveSummary` fresh from live facts (`daily_planning.snapshot` docstring). A briefing must report what the plan *decided*, not what the same inputs would decide again now, so the persisted row wins. A regression test constructs a deliberately drifted plan and pins this behaviour.

**`_HIGHEST_PRIORITY_LEVELS` is mirrored, not imported.** `daily_planning.summary` holds the same constant privately. Reaching across a module boundary for a private name to avoid four tokens of duplication is the worse trade; a regression test asserts the two stay equal, which is the property that actually matters.

**"No business logic" is enforced by AST, not by assertion.** A prose claim that a layer performs no calculations is unfalsifiable. `test_operator_daily_briefing_regression.py` walks the AST of every module that touches a domain value and fails on *any* arithmetic operator, *any* ordering comparison, *any* `sorted`/`.sort`, *any* clock read, *any* `random`/`uuid`/`secrets` import or `new_id()` call, and *any* `float()`. The three renderer files are exempted from the arithmetic rule alone, and only because they legitimately do *string* arithmetic (`"-" * len(heading)`). Counting in this subpackage is `len()` and nothing else.

**Every value is normalised to a single line before rendering.** `document._format_value` collapses whitespace, renders `Decimal` via `str` (never `float`, docs/02 P-03), `datetime`/`date` via `isoformat`, and `bool` before `int` (since `bool` is an `int` subclass). This is what keeps the text-shaped renderers unambiguously parseable, which is in turn what makes the parse-back equivalence tests possible. The single acknowledged ambiguity is a genuine one-element list whose only value is literally `"(none)"`, which reads back as an empty list — no plan-derived value can produce it, and an escape syntax would make the operator-facing output worse for no real gain.

**JSON's empty array is the only place the three renderers differ.** Markdown and plain text emit `(none)` for an empty list; JSON emits `[]`. That is an *encoding* difference, never an information difference, and the equivalence tests normalise both back to the same empty tuple. `json.dumps` is called with `sort_keys=False` deliberately — key order is already fixed by the IR's hand-written tuple order, and sorting would destroy that ordering rather than stabilise it.

**All ten sections are always emitted, even when empty.** An operator comparing two briefings side by side must find the same headings in the same places; a section that vanishes when it has nothing to say makes two days' briefings structurally incomparable. Tested against a fully degenerate plan (no watchlist, no evidence, no ranking, no validation).

**`docs/72` and ADR-0056** are the next sequential numbers; unlike Milestones 53 and 52 no renumbering disclosure is needed, since the instruction named neither a doc nor a migration number.

## Decision

Create `aurum_core.operator.daily_briefing` as a **pure presentation layer** with no persistence:

1. **`model.py`** — the briefing domain model: ten frozen, slotted, keyword-only section dataclasses plus `DailyBriefing`, and the canonical `BRIEFING_SECTION_KEYS`/`BRIEFING_SECTION_TITLES` ordering.
2. **`sections.py`** — the ten section builders. Copy, filter on an already-assigned label, or `len()`. Nothing else.
3. **`briefing.py`** — `build_daily_briefing(inputs, *, generated_at, renderer_version, …)`, the pure assembly entry point. No DB. Rejects a naive `generated_at` via `require_utc`, mirroring the planning layer's own contract.
4. **`audit.py`** — `BriefingAudit`, `SourceArtefact`, the deterministic `derive_briefing_id`, and the derived `derive_operator_snapshot_id`.
5. **`document.py`** — the renderer-neutral IR (`BriefingField`/`BriefingList`/`BriefingItem`/`BriefingDocumentSection`/`BriefingDocument`) and the single flattening function every renderer consumes.
6. **`render_markdown.py` / `render_text.py` / `render_json.py`** — the three serialised renderers, each walking only the IR.
7. **`renderers.py`** — the format registry, `RENDERER_VERSION`, `render`/`render_all`, and `UnknownBriefingFormatError`.
8. **`generation.py`** — the only file that reads anything: `gather_briefing_inputs`, `generate_daily_briefing`, `generate_current_daily_briefing`, `render_daily_briefing`. It adds no logic of its own.

The pipeline this completes:

```
Research → Operator Snapshot → Daily Planning → Daily Briefing → Presentation Interfaces
```

## Consequences

1. **A briefing is not an auditable record — only a reproducible view of one.** Nothing is persisted, so "what did the operator read on Tuesday?" is answered by re-rendering Tuesday's plan version at Tuesday's instant, not by looking up a stored artefact. This is sound as long as the renderer version is unchanged; `RENDERER_VERSION` exists precisely so a stored briefing (if a future milestone ever stores one) can be matched to the renderer that produced it. Accepted deliberately, and recorded here rather than discovered later.
2. **Renderer equivalence is structural, so adding an output format is cheap.** A fourth format needs a new file walking the IR and one registry entry; the equivalence suite covers it automatically once parsed back.
3. **Adding a field to the briefing requires touching exactly two places** — the model/section builder and the IR — and it then appears in all three renderers simultaneously.
4. **The layer is testable with no database at all.** Every planning artefact it consumes is a frozen dataclass, so the overwhelming majority of this milestone's tests are pure; only the thin `generation.py` wiring needs Postgres.
5. **Two constants are duplicated by design** (`_HIGHEST_PRIORITY_LEVELS`, and the empty/placeholder markers), each pinned by a regression test rather than an import across a private boundary.
6. **The Market Overview degrades gracefully without a snapshot.** Callers who do not pass one get three `None` fields rather than a second snapshot build; this is a documented, tested behaviour rather than a silent gap.
7. **The briefing will faithfully report a plan whose own executive summary has drifted.** That is the intended behaviour (persisted row wins) but it means a briefing can show a "highest-priority" set that differs from the executive summary's list in the same document. Both are labelled, both trace to their source, and the drift itself is a signal worth seeing.
8. **No migration slot was consumed**, so the next milestone needing persistence takes `0055`.

## Verification

- Black, Ruff — clean across the new subpackage, its test suite, and the shared fixtures.
- MyPy `--strict` — clean.
- `lint-imports` — 39 contracts kept, 0 broken (unchanged, confirming no new contract was needed).
- Full `make check` — see `docs/72` §21 for the recorded result.
