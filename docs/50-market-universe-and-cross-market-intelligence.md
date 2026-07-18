# /docs/50-market-universe-and-cross-market-intelligence.md

# Project Aurum — Market Universe & Cross-Market Intelligence Foundation (Milestone 32)

| Field | Value |
|---|---|
| Document ID | DOC-50 |
| Status | APPROVED-DRAFT (new, Milestone 32; ADR-0034) |
| Module home | `aurum_core.market_universe`; owns schema `market_universe`, role `aurum_market_universe` |
| Amends | `docs/03` §2/§3/§4 (`market_universe` added, implemented); `docs/41` §11 (M32 marked built) |

---

## 1. Purpose and Honesty Statement

The Market Universe & Cross-Market Intelligence foundation is the authoritative source of market metadata and cross-market relationships used by future research modules. It is infrastructure, not a trading system and not a statistical engine: it computes no correlation, runs no cointegration test, generates no trading signal, and uses no AI anywhere in its own code. Its sole responsibility is a deterministic domain model and persistence layer — a canonical registry of markets, and a durable catalog of the relationships tracked between them.

## 2. Scope and Non-Goals

**In scope**: a `Market` registry (symbol, name, asset class, exchange, currency, country, sector/industry, status); a `Relationship` catalog anchored to two markets, with a six-state lifecycle, evidence attachment, and caller-supplied confidence/stability/half-life scores; append-only domain events; a persistent, queryable repository.

**Explicitly out of scope**: correlation calculations, cointegration algorithms, statistical models of any kind, strategy generation, trading logic, AI. `discover_relationship` performs no strength/sample-size validation gate (unlike `relationship_discovery.discover_relationship`, `docs/45` §5.2) — deciding whether a relationship is statistically real is not this module's job.

## 3. Vocabulary

### 3.1 Relationship types (open, not a closed vocabulary)

`relationship_type` is a plain `str`. Nine known values are published for documentation only, never a validation gate:

`correlation`, `negative_correlation`, `rolling_correlation`, `cointegration`, `lead_lag`, `relative_strength`, `volatility_transmission`, `risk_on`, `risk_off`.

### 3.2 Market metadata fields (open, not closed vocabularies)

`asset_class`, `exchange`, `currency`, `country` are plain `str` fields — no closed enum, since the instruction's own example markets (`XAUUSD` … `US10Y`) span forex, indices, commodities, crypto, and rates with no single boundary drawn between them (ADR-0034 Context).

### 3.3 Market status (closed, no transition operation this milestone)

`active`, `inactive`, `suspended`, `delisted`. Set once at registration (default `active`); event-sourced from `market_events` for forward compatibility, but no operation exists this milestone to change it after registration (ADR-0034 Consequences item 5).

### 3.4 Relationship statuses (closed)

`discovered`, `validated`, `active`, `weakening`, `decayed`, `retired`.

### 3.5 Event kinds

**Market** — one kind: `REGISTERED`.

**Relationship** — eight kinds, all named by the instruction itself, zero additive kinds needed (ADR-0034 Context/Consequences item 1): `DISCOVERED`, `VALIDATED`, `ACTIVATED`, `WEAKENED`, `DECAYED`, `RETIRED`, `EVIDENCE_ATTACHED`, `REVIEWED`. `EVIDENCE_ATTACHED`/`REVIEWED` never change status.

### 3.6 Evidence kinds (open, not a closed vocabulary)

`kind` is a plain `str`. Five known values are published for documentation only, never a gate: `relationship_discovery`, `hypothesis_engine`, `validation_evidence_engine`, `monte_carlo_scenario_engine`, `behavioural_finance` — the instruction's own list ends with "Future modules," read as an explicit signal this set is not closed (ADR-0034 Context).

## 4. Data Model

### 4.1 `markets` (insert-only)

`market_id` (PK), `symbol` (unique, uppercase-normalized), `name`, `asset_class`, `exchange`, `currency`, `country`, `sector` (nullable), `industry` (nullable), `created_at`. Never updated. `status` is not a column here — see §4.3.

### 4.2 `market_events` (append-only, `kind`-discriminated)

`id`, `market_id`, `kind`, `payload` (JSONB), `recorded_at`.

### 4.3 The assembled `Market` read model

The immutable `markets` row plus `status`, resolved from `market_events` (currently always set once, by `REGISTERED`).

### 4.4 `relationships` (insert-only)

`relationship_id` (PK), `market_a_id`, `market_b_id`, `relationship_type`, `discovered_at`, `notes` (nullable, immutable from discovery time). Never updated.

### 4.5 `relationship_events` (append-only, `kind`-discriminated)

`id`, `relationship_id`, `kind`, `payload` (JSONB), `recorded_at`. A relationship's `status`/`confidence_score`/`stability_score`/`half_life`/`evidence_references`/`last_validated_at` are always resolved fresh from this log — never mutable columns (P-06).

### 4.6 The assembled `Relationship` read model

Mirrors `relationship_discovery.Relationship`'s "row + derived fields" assembly exactly (`docs/45` §4.3).

## 5. Lifecycle and Pipeline

### 5.1 States and legal transitions

```
discovered -> {validated, retired}
validated  -> {active, retired}
active     -> {weakening, retired}
weakening  -> {decayed, retired}
decayed    -> {retired}
retired    -> {}                        # terminal
```

Enforced by an explicit transition table and `LifecycleError`. Deliberately one-directional — no `weakening`/`decayed` recovery path, mirrors `relationship_discovery.lifecycle` exactly (ADR-0029/ADR-0034).

### 5.2 Registration and discovery

```
register_market(symbol, name, asset_class, exchange, currency, country, ...)
    -> validates non-empty fields, uppercase-normalizes symbol
    -> rejects duplicate market_id or duplicate symbol
    -> repository.insert_market + REGISTERED event      (status="active" unless overridden)

discover_relationship(market_a_id, market_b_id, relationship_type, ...)
    -> validates both markets exist (LookupError otherwise)
    -> repository.insert_relationship + DISCOVERED event  (status="discovered", always — no gate)
```

### 5.3 Monitoring-driven progression

| Operation | Legal from | Effect |
|---|---|---|
| `validate_relationship` | `discovered` | →`validated`; always succeeds (no statistical gate) |
| `review_relationship` | `validated`, `active`, `weakening`, `decayed` | repeatable, status-preserving check-in; updates `last_validated_at`, may revise scores |
| `activate_relationship` | `validated` | →`active`; requires a non-empty `activated_by` identity (mirrors `challenger.promote_challenger`/`relationship_discovery.activate_relationship`) |
| `weaken_relationship` | `active` | →`weakening`; caller-driven, no threshold logic in this module |
| `decay_relationship` | `weakening` | →`decayed`; caller-driven, no threshold logic in this module |
| `retire_relationship` | any non-terminal | →`retired` |
| `summarize_monitoring` | (read-only) | current status, scores, evidence count, last-validated timestamp |

## 6. Evidence (store references only, never evaluate)

`attach_evidence(relationship_id, references, at)` appends `EvidenceReference(kind, reference_id, description)` pointers to the event log. Legal any time before `retired`. Nothing in this module ever dereferences a `reference_id`.

## 7. Repository Operations

**Market**: `register_market`, `get_market_row`, `find_market_by_symbol`, `list_markets`, `list_markets_by_asset_class`, `list_markets_by_exchange`, `list_markets_by_currency`.

**Relationship**: `discover_relationship`, `get_relationship_row`, `assemble_relationship`, `list_relationships` (generic filter), `list_by_market`, `list_by_relationship_type`, `list_by_status`, `list_by_min_confidence`, `list_relationships_by_asset_class` (resolves each side's market), `list_nearing_decay` (= `list_by_status("weakening")`), `list_recently_validated(since)` (caller-supplied cutoff, no autonomous "recent" definition).

## 8. Future Integration (not implemented this milestone)

| Future system | Integration |
|---|---|
| Relationship Discovery Engine (M27) | Real statistical validation of a `market_universe.Relationship` candidate; could call through this module's repository to populate/promote catalog entries once wired — not implemented this milestone |
| Alpha Discovery (future) | Consumes `active` relationships and market metadata as research inputs |
| Hypothesis Engine (M28) | Reads `list_by_market`/`summarize_monitoring` to seed relationship-driven hypotheses |
| Validation & Evidence Engine (M29) | A natural evidence source (`validation_evidence_engine` kind already published in `KNOWN_EVIDENCE_KINDS`) |
| Monte Carlo & Scenario Engine (M30) | A natural evidence source for stress-test-informed relationship review |
| Behavioural Finance Engine (M31) | A natural evidence source for behaviourally-driven relationship observations |
| `marketdata.instrument_registry` (M23) | A possible future reconciliation of `Market.symbol` against the vendor-facing canonical symbol table — not implemented this milestone (ADR-0034 Context) |

None of this is implemented; the table exists so a future milestone knows exactly which seam to build against, per the instruction's own request.

## 9. Component Diagram

```mermaid
flowchart TD
    CALLER[Caller / future\nRelationship Discovery,\nAlpha Discovery] -->|symbol, name, asset_class, ...| MKTS[markets.py\nregister_market]
    MKTS --> REPO[repository.py]
    CALLER -->|market_a_id, market_b_id, type| DISC[discovery.py\ndiscover_relationship]
    DISC -->|validates both exist| REPO
    DISC --> REPO
    MON[monitoring.py\nvalidate / review / activate /\nweaken / decay / retire] --> REPO
    EVID[evidence.py\nattach_evidence] --> REPO
    REPO --> DB[(market_universe schema)]
    REPO --> EVENTS[events.py]
    EVENTS --> DB
    LIFECYCLE[lifecycle.py\nlegal transitions] -.enforced by.-> MON
```

## 10. Sequence Diagram — market registration + relationship discovery + one monitoring cycle

```mermaid
sequenceDiagram
    participant C as Caller
    participant K as markets.py
    participant D as discovery.py
    participant R as repository.py
    participant M as monitoring.py
    participant E as evidence.py

    C->>K: register_market(symbol, name, asset_class, ...)
    K->>R: insert_market + REGISTERED
    R-->>C: Market

    C->>D: discover_relationship(market_a_id, market_b_id, type, ...)
    D->>R: get_market_row(market_a_id) / get_market_row(market_b_id)
    alt both exist
        D->>R: insert_relationship + DISCOVERED (status="discovered")
        R-->>C: Relationship
    else missing market
        D-->>C: LookupError
    end

    Note over C,M: later, on fresh review
    C->>M: validate_relationship(relationship_id)
    M->>R: record VALIDATED (-> validated)
    C->>E: attach_evidence(relationship_id, references)
    E->>R: record EVIDENCE_ATTACHED (bookkeeping)
    C->>M: activate_relationship(relationship_id, activated_by)
    M->>R: record ACTIVATED (-> active)
```

## 11. Relationship Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> discovered: DISCOVERED
    discovered --> validated: VALIDATED
    validated --> active: ACTIVATED
    active --> weakening: WEAKENED
    weakening --> decayed: DECAYED
    discovered --> retired: RETIRED
    validated --> retired: RETIRED
    active --> retired: RETIRED
    weakening --> retired: RETIRED
    decayed --> retired: RETIRED
    retired --> [*]
```

## 12. Import Contract

`market_universe` may import (direct): `common` only — the same strictest-leaf contract `research_scheduler`/`relationship_discovery`/`hypothesis_engine`/`validation_evidence_engine`/`monte_carlo_scenario_engine`/`behavioural_finance` already have. No module imports `market_universe` back.

## 13. Testing and Verification

Unit tests cover: state-machine legality (every legal and illegal Relationship transition), Market registration and duplicate protection (both `market_id` and `symbol`), Relationship discovery and missing-market rejection, monitoring transitions (validate/review/activate/weaken/decay/retire, including every illegal-transition case), evidence attachment (including rejection once retired), repository queries (by market, asset class, relationship type, status, confidence, nearing-decay, recently-validated), schema/role grants, migration idempotency, event emission, and a structural no-circular-import proof.

## 14. Traceability

| Section | Amends/creates | Tests |
|---|---|---|
| §4 Data model | Migration `0034` | T-SCHEMA (grants), migration idempotency |
| §5.1 Lifecycle | New market_universe register (this doc) | Legality unit tests |
| §7 Repository | — | Query unit tests |

---
*End of DOC-50.*
