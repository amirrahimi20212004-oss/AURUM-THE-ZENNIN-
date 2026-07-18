# ADR-0034 — Market Universe & Cross-Market Intelligence Foundation (Milestone 32)

| Field | Value |
|---|---|
| ADR ID | ADR-0034 |
| Status | **Approved** |
| Date | 2026-07-18 |
| Amends | `docs/03-system-architecture.md` §2/§3/§4 (`market_universe` added, implemented); `docs/41-self-improving-research-operating-system.md` §11 (M32 marked built) |
| Creates | `docs/50-market-universe-and-cross-market-intelligence.md`; `aurum_core.market_universe` (new schema `market_universe`, new role `aurum_market_universe`) |
| Concerns | Milestone 32, exactly the scope the instruction approved — no correlation calculations, no cointegration algorithms, no statistical models, no strategy generation, no trading logic, no AI |

## Context

**Why this module exists.** Every research module built so far (`relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance`) refers to "assets"/"instruments" as opaque, caller-supplied `str` identifiers — none of them owns a canonical registry of *what markets exist*, what asset class or exchange they belong to, or a durable catalog of *which cross-market relationships are known*. `market_universe` is that authoritative registry: a deterministic domain model and persistence layer for market metadata and a relationship catalog, explicitly excluding the statistical machinery that would discover or validate a relationship's truth (that remains `relationship_discovery`'s job, and — per the instruction's own Documentation section — a future Alpha Discovery system's).

**Why it owns market metadata — and why this is not a duplicate of `marketdata.instrument_registry`.** Milestone 23 already built `aurum_core.marketdata.instrument_registry` (`InstrumentMetadata`, versioned, insert-only). That registry answers a data-engineering question: "what vendor-agnostic facts does the historical dataset import/certification pipeline need about an instrument so it never hardcodes a per-instrument assumption?" (docs/36–40). `market_universe.Market` answers a different, research-domain question: "what markets exist for cross-market relationship modelling, hypothesis generation, and evidence attachment?" The two registries are deliberately not unified this milestone — `market_universe` has the same common-only import contract as every other Milestone 26–31 module, so it has no import path to `marketdata` and cannot read `instrument_registry`'s rows even if a future milestone wanted it to. A future integration milestone could reconcile the two (e.g., `market_universe.Market.symbol` resolving against `marketdata`'s canonical symbol table), but that is explicitly not this milestone's concern.

**Why relationships are separate entities from `relationship_discovery.Relationship`.** The two `Relationship` concepts are structurally similar by design (both use the identical six-state decay lifecycle this codebase has now established twice) but serve different layers. `relationship_discovery.Relationship` is a *statistical discovery and validation* entity: it is reached only through a real, computed `metric_value` (Pearson/Spearman/etc., `docs/45` §5.5) and a genuine RD-01/RD-02 validation gate that structurally refuses to persist a statistically insignificant candidate. `market_universe.Relationship` is a *catalog and lifecycle-tracking* entity anchored to two `Market` entities that already exist in this same bounded context — it records that a relationship of a given type between two named markets is being tracked, with confidence/stability/half-life scores and evidence references as opaque, caller-supplied facts, never computed or gated by this module. Concretely: `market_universe.discover_relationship` always registers a syntactically valid pair (no strength/sample-size gate), because deciding *whether* a relationship is statistically real requires exactly the calculation this milestone is forbidden from implementing. Neither module imports the other; a future integration (named in the instruction's own Documentation section: "Future ownership by Relationship Discovery and Alpha Discovery") may have `relationship_discovery` call through this module's repository once that wiring is explicitly scoped — not implemented here.

**Relationship Type is a genuinely open vocabulary this time — a disclosed divergence from `relationship_discovery`'s closed seven-value `Literal`.** The instruction's own wording — "Support an open vocabulary including: ..." — is the same "including" tell that triggered the open-field treatment for `hypothesis_engine.research_domain` (ADR-0030) and `behavioural_finance.observation_type`/`market_regime` (ADR-0033), applied here for the first time to a relationship-type field specifically (where `relationship_discovery` instead chose a closed `Literal`, ADR-0029). The nine named values (Correlation, Negative Correlation, Rolling Correlation, Cointegration, Lead/Lag, Relative Strength, Volatility Transmission, Risk-On, Risk-Off) are published only as `KNOWN_RELATIONSHIP_TYPES`, a documented reference set, never a validation gate.

**Market metadata fields (`asset_class`, `exchange`, `currency`, `country`) are likewise open, unvalidated strings.** The instruction's own example list (`XAUUSD`, `EURUSD`, ..., `DXY`, `SPX`, `NASDAQ`, `WTI`, `BRENT`, `BTCUSD`, `ETHUSD`, `US10Y`) spans forex, indices, commodities, crypto, and rates — no single closed enum could describe all of them without guessing at boundaries the instruction never draws. Mirrors `relationship_discovery.asset_a`/`asset_b`'s own "deliberately open, nothing branches on it" resolution (ADR-0029 §3.2), applied here to four fields instead of one.

**Market has no lifecycle state machine this milestone.** "Illegal transitions must be rejected" appears only under the Relationship Lifecycle heading in the instruction; no transition diagram is given for Market. `status` is therefore set once at registration (`register_market`, default `"active"`, closed four-value `Literal`) and event-sourced from a `MarketEventRow` for consistency with every other entity in this arc — but no operation to change it exists yet. A future milestone can add `deactivate_market`/`reactivate_market` without any schema change, since `status` is already resolved from the event log, not a mutable row column.

**Zero additive event kinds needed — a second consecutive milestone.** All nine of the instruction's own named events (`MarketRegistered`, `RelationshipDiscovered`, `RelationshipValidated`, `RelationshipActivated`, `RelationshipWeakened`, `RelationshipDecayed`, `RelationshipRetired`, `RelationshipEvidenceAttached`, `RelationshipReviewed`) map directly onto this module's event kinds with no invented bookkeeping kind required — the same situation ADR-0033 first hit for `behavioural_finance`.

**`RelationshipReviewed` is the repeatable check-in; `RelationshipValidated` is the one-time lifecycle transition.** The lifecycle diagram shows `Validated` exactly once (`Discovered → Validated`), but the Relationship Model's own `Last Validated` field implies a repeatable action. This ADR resolves the tension the same way ADR-0029 resolved `VALIDATED`/`REVALIDATED`: `VALIDATED` fires once (`discovered → validated`); `REVIEWED` is the repeatable, status-preserving check-in thereafter (legal from `validated`/`active`/`weakening`/`decayed`), and both kinds update `last_validated_at` — so "Last Validated" reflects either kind, exactly as the field name implies.

**Weakening and decay are caller-driven facts, not threshold-evaluated by this module.** `relationship_discovery.evaluate_stability` (ADR-0029) contains real `if latest_stability_score < threshold` decision logic — a judgment call about *when* a relationship has weakened. The instruction's explicit prohibition on "Statistical models" is read here as extending to that kind of embedded decision rule, not merely to correlation/cointegration formulas. `weaken_relationship`/`decay_relationship` therefore only validate the transition is legal and record whatever scores the caller supplies — the decision of *whether* to call them belongs to a future statistical layer (`relationship_discovery`, or Alpha Discovery), mirroring this module's identical "explicit input, never autonomously computed" stance on `discover_relationship`'s own missing gate.

**Duplicate registration protection covers both identity and the natural business key.** `register_market` rejects a repeated `market_id` (standard, mirrors every prior module's `Duplicate*Error`) **and** a repeated `symbol` (case-normalized to uppercase at registration) — Symbol is the natural identifier the instruction's own example list uses (`XAUUSD`, `EURUSD`, ...), so silently allowing two rows for the same symbol under different UUIDs would defeat the registry's purpose as an authoritative source.

**Market A / Market B are real references, validated at discovery time — unlike `relationship_discovery`'s opaque `asset_a`/`asset_b`.** Because `market_universe` owns the `Market` registry itself in the same bounded context, `discover_relationship` looks up both `market_a_id`/`market_b_id` against the `Market` repository and raises if either does not exist. This is safe, intra-context referential integrity, not a cross-module dereference — it does not violate the "store references only, never dereference" discipline that governs *evidence* references (§ below), which point at IDs owned by other modules this one cannot import.

**Evidence kinds are an open vocabulary, not a closed `Literal` — a disclosed divergence from `behavioural_finance`'s six-kind closed set (ADR-0033).** The instruction's own evidence-source list ends with "Future modules," an explicit signal (unlike ADR-0033's fixed six kinds) that the set is not meant to be exhaustively enumerated in code. `EvidenceKind` is therefore a plain `str`; `relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, and `behavioural_finance` are published only as `KNOWN_EVIDENCE_KINDS`, documentation only. References are stored, never dereferenced, per the instruction's own repeated "opaque references only" / "No dereferencing" language.

## Decision

### Module, schema, and import contract

Add `aurum_core.market_universe` — new schema `market_universe`, new least-privilege role `aurum_market_universe` (`SELECT, INSERT` only). **Imports `common` only, directly** — the same strictest-leaf contract `research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance` already have.

### Data model (insert-only/append-only throughout, docs/02 P-06)

- `markets` — one immutable row per market: `market_id`, `symbol` (unique, uppercase-normalized), `name`, `asset_class`, `exchange`, `currency`, `country`, `sector` (nullable), `industry` (nullable), `created_at`. Never updated. `status` is **not** a row column — resolved from `market_events` (see Context).
- `market_events` — append-only, `kind`-discriminated (currently the single kind `REGISTERED`).
- `relationships` — one immutable row per relationship: `relationship_id`, `market_a_id`, `market_b_id`, `relationship_type` (open), `discovered_at`, `notes` (nullable, immutable from discovery time, mirrors `relationship_discovery`'s identical precedent — no update-notes operation exists this milestone). Never updated.
- `relationship_events` — append-only, `kind`-discriminated. A relationship's `status`/`confidence_score`/`stability_score`/`half_life`/`evidence_references`/`last_validated_at` are always resolved fresh from this log — never mutable columns.

### Lifecycle

```
discovered -> {validated, retired}
validated  -> {active, retired}
active     -> {weakening, retired}
weakening  -> {decayed, retired}
decayed    -> {retired}
retired    -> {}                        # terminal
```

Deliberately one-directional — no `weakening`/`decayed` recovery path, mirrors `relationship_discovery.lifecycle` exactly (ADR-0029), which also avoids the shared-target-status ambiguity `research_scheduler.retry()` had to fix (ADR-0028): every non-terminal status has exactly one legal predecessor reached by exactly one operation, except `retired`, reachable from every non-terminal status via the *same* single `retire_relationship()`.

### Evidence (store references only, never evaluate)

```python
EvidenceKind = str  # open; KNOWN_EVIDENCE_KINDS published for documentation only
KNOWN_EVIDENCE_KINDS = frozenset({
    "relationship_discovery", "hypothesis_engine", "validation_evidence_engine",
    "monte_carlo_scenario_engine", "behavioural_finance",
})
```

`EvidenceReference(kind, reference_id, description)` attached to a `Relationship` only (no Market evidence — the instruction's Evidence section names only relationship-adjacent sources, and `RelationshipEvidenceAttached` is the only evidence event named). Legal any time before `retired`.

### Module split (mirrors every prior module in this arc)

`markets.py` reaches the only Market state that exists (`register_market`, always registers — no gate). `discovery.py` reaches the first Relationship status (`discover_relationship` → `discovered`, validates both markets exist, always registers otherwise — no strength/sample-size gate, see Context). `evidence.py` owns `attach_evidence`. `monitoring.py` owns every Relationship transition from `validated` onward (`validate_relationship`, `review_relationship`, `activate_relationship`, `weaken_relationship`, `decay_relationship`, `retire_relationship`, `summarize_monitoring`).

### Explicitly out of scope (restated from the instruction, binding)

Correlation calculations, cointegration algorithms, statistical models, strategy generation, trading logic, AI.

## Consequences

1. **No additive event kind was needed** — all nine of the instruction's own named events map directly, the second consecutive milestone after `behavioural_finance` (ADR-0033) with this property.
2. **`relationship_type` and `EvidenceKind` are both open, unvalidated `str`s** — a disclosed divergence from `relationship_discovery`'s closed seven-value `Literal` (ADR-0029) and `behavioural_finance`'s closed six-value `Literal` (ADR-0033) respectively, each justified independently by this instruction's own wording ("including", "Future modules").
3. **Neither `discover_relationship` nor `weaken_relationship`/`decay_relationship` contain any threshold or scoring logic** — every score (`confidence_score`, `stability_score`, `half_life`) is an opaque, caller-supplied `Decimal`, satisfying "must NOT implement... Statistical models" literally, at the cost of `market_universe.discover_relationship` never structurally refusing a candidate the way `relationship_discovery.discover_relationship` does.
4. **`market_a_id`/`market_b_id` are validated to exist against this module's own `Market` repository** — the one place this module performs referential-integrity validation across its own two entities, distinct from (and not a violation of) the "never dereference an evidence reference" discipline that governs cross-module pointers.
5. **Market has no lifecycle transition operation this milestone** — `status` is event-sourced (so a future transition can be added without a migration) but fixed at registration; no illegal-transition surface exists yet for Market, matching the instruction's own scope (illegal-transition rejection is specified for Relationship only).
6. **Zero changes to any existing module.** `market_universe` imports only `common`; no existing module imports it back — including `relationship_discovery`, despite the conceptual proximity disclosed above.
7. **`list_relationships_by_asset_class` degrades gracefully on a dangling market reference rather than raising** — found during test-suite verification: the shared, persistent test Postgres database already carries relationship rows inserted directly by raw-SQL schema-grant/migration test fixtures (`market_a_id='mkt-a'`, no corresponding `Market` row), which the public API (`discovery.discover_relationship`) can never itself produce, since it always validates both markets exist first. The query now skips a relationship whose market cannot be resolved instead of letting one out-of-band row fail the entire result, mirroring `knowledge_graph.sync_hypotheses`'s own precedent (ADR-0027 Consequences) for tolerating pre-existing, out-of-band data it does not own.

## Verification

Full suite (black, ruff, mypy strict, import-linter, tests) is run and reported in the Milestone 32 completion report. No commit is made until the user requests one.
