# Aurum Academic Research Engine — Architecture (2026-11-11)

**Status: DESIGN ONLY.** Nothing has been downloaded beyond verification metadata (§8 of the roadmap lists exactly
what was touched). No paid data, no paid model calls, no protected data.

**Purpose.** Build an expanding, evidence-graded knowledge base of market mechanisms from academic research. A paper
is a *hypothesis source*, never evidence of an edge. The measure of success is the number of **reproducible,
independently validated, economically useful** findings, not the number of papers processed.

Companion documents:
* `AURUM_RESEARCH_SOURCE_ACCESS.md` — what each source permits and what this environment can reach.
* `AURUM_STRATEGY_EXTRACTION_SPEC.md` — the extraction schema and classification rules.
* `AURUM_REPRODUCTION_VALIDATION_PROTOCOL.md` — implementation, testing, independence and multiplicity.
* `AURUM_ACADEMIC_RESEARCH_ROADMAP.md` — the pilot, costs, dependencies and acceptance criteria.

---

## 1. Audit — what already exists and is reused

| Need | Existing component | State | Use in this engine |
|---|---|---|---|
| External research documents | `aurum_core.research_intelligence` (M58): `ExternalResearchDocument`, `ResearchProvider` Protocol, concept normalisation, opportunity ranking | Interfaces only. "Never scrapes"; no concrete provider | **Implement `ResearchProvider` adapters** (Crossref, arXiv, RePEc, NBER, Fed) that emit `ExternalResearchDocument`s. Concept ranking is reused unchanged |
| Hypothesis records | `aurum_core.hypothesis_engine` (M28) | Lifecycle and records; Postgres | Each extracted testable claim becomes a hypothesis |
| Experiment ledger | `aurum_core.research_registry` (M33): lifecycle, `EvidenceReference`; `research/two_model/EXPERIMENT_REGISTRY.csv` (63 rows) | Governed vocabulary; the CSV is the **multiplicity ledger** | Every reproduction test gets a ledger row and counts toward multiplicity |
| Evidence grading | `aurum_core.validation_evidence_engine` (M29) | Grades from objective statistics | Final evidence grade of a reproduced strategy |
| Candidate lifecycle | `alpha_discovery` (M35), `strategy_evolution` (M34), `challenger` (M14) | Deterministic lifecycles; no backtesting | Status of strategies that survive validation |
| Language-model access | `aurum_core.ai_gateway` | The **only** permitted LLM egress; text and enums only; numbers never from an LLM | Extraction drafts only (§4), under a cost cap and owner approval |
| Point-in-time store and replay | `research/market_intelligence/mr1` (bitemporal facts, replay clock, hash-chained logs, leakage audit) | Working; 48 tests | Point-in-time reconstruction of every input a reproduced strategy uses |
| Research knowledge base | `research/market_intelligence/knowledge_base` (KB-ONZ-2026-11): findings visible only from when learned, scoped by instrument and conditions, advisory only | Working | **The strategy registry extends this format** (§5) |
| Market conditions | `mr1/conditions.py` | Descriptive; governed thresholds unvalidated at session scale | Regime coverage of each test's evidence |
| Futures engines | `two_model/src` (sessions, rolls, causal bracket simulator, costs); `onz/onz_data.py` (full Globex grid, segments, rolls); `mr2/mr2.py` (hourly, point-in-time front contract, walk-forward, block bootstrap, Holm) | Tested; synthetic leakage suites | Reproduction backtests are built on these, never on a new engine |
| Free data clients | Databento metadata quotes (`e1/dbquote.py`, free endpoints only); ALFRED and Fed calendar fetchers | Working | Cost quotes; macro and announcement calendars |
| Held market data | CME NQ 1-min full session 2017-04 → 2021-12 (DEV, **explored**); LSE NAS100 1-min 2017-04 → 2026-11 (2022+ **protected**); order-book samples 2017–2021 | Held, $0 | Only NQ, only 2017–2021 is usable without purchase or unlock |

**Missing and built by this engine:**
1. a paper registry with version history;
2. source adapters;
3. structured extraction with provenance;
4. reproducibility classification;
5. a strategy registry with evidence states;
6. program-level multiplicity accounting across related papers;
7. research-failure investigation for published strategies.

## 2. Governing principles (binding)

1. **A paper's reported performance is never independent validation.** It is a prior and a target to reproduce.
2. **Never invent rules.** Every extracted rule cites a verbatim span (page and section). Anything the paper does not
   state is either `MISSING` or a labelled implementation assumption.
3. **Numbers come from deterministic code**, never from a language model (the existing two-plane rule).
4. **Legal access only.** Authorised APIs, open-access versions and permitted downloads. No bypassing of paywalls,
   rate limits or bot protection. SSRN is accessed only through registered metadata (see the access document).
5. **Every test is registered before it runs** and counts in the program-wide multiplicity ledger, including tests of
   related papers and variants.
6. **Explored data is development evidence only.** Aurum's 2017–2021 NQ data has been used by more than 40 tested
   hypotheses. Independent validation needs data that neither the paper nor Aurum has used (protocol §5).
7. **No optimisation after failure.** A failure produces a diagnosis and, at most, a registered falsifiable hypothesis
   for *new* data.
8. **Negative results are permanent records**, scoped like ONZ: what was tested, where, and what it does not cover.

## 3. Pipeline

```
 SOURCES (metadata APIs, open-access full text, author code)
   │  ResearchProvider adapters → ExternalResearchDocument (research_intelligence)
   ▼
 S1 DISCOVERY ── query plans by mechanism family; rate-limited; cached raw responses with SHA-256
   ▼
 S2 PAPER REGISTRY ── canonical work_id; versions linked (SSRN ↔ NBER ↔ journal); dedup by DOI, then
   │                  normalised title + first-author surname + year window; full revision history
   ▼
 S3 TRIAGE (metadata only, $0) ── relevance to tradable, liquid instruments; horizon; data availability;
   │                               duplicates of tested hypotheses (ledger, knowledge base)
   ▼
 S4 EXTRACTION ── open-access text only; schema in the extraction spec; two independent drafts
   │              + deterministic reconciliation; every field cites a span or is MISSING
   ▼
 S5 CLASSIFICATION ── directly reproducible | reproducible with documented assumptions | needs unavailable data |
   │                  insufficient detail | theoretical / not a strategy | duplicate or previously tested
   ▼
 S6 PREREGISTRATION ── frozen rules, deviations, data plan, cost quote, ledger row (before any outcome)
   ▼
 S7 REPRODUCTION ── on the existing engines; spec tests (rule ↔ text), leakage tests, synthetic no-edge test
   ▼
 S8 VALIDATION ── original-period replication (if data) → post-publication test → independent period
   │              (protocol §5), with costs, rolls, capacity, regimes, prop-firm rules
   ▼
 S9 STRATEGY REGISTRY + KNOWLEDGE BASE ── evidence state, scope, conditions where it works or fails;
   │                                       visible to the Dynamic Relevance Engine only from learned_at
   ▼
 S10 FAILURE INVESTIGATION ── cost sensitivity, look-ahead, decay, market specificity, regime, implementation,
                               statistical fragility, missing information → registered hypotheses, never fixes
```

**Staged filtering keeps cost low.**
* S1–S3 are metadata only: about 0.01 s of compute per paper.
* S4 reads only papers that pass triage.
* S6–S8 run only for papers classified reproducible *and* given an owner-approved data plan.

## 4. Components

### 4.1 Source adapters (S1)
* One `ResearchProvider` implementation per source.
* Each adapter declares its terms, its rate limit, whether full text is permitted, and any required credential.
* Each raw response is cached under `academic_data/raw/<source>/` with SHA-256 and the retrieval time, then replayed
  offline. A failure is recorded as `BLOCKED` with the exact reason, never substituted.

### 4.2 Paper registry (S2)
* Append-only JSONL with one record per *version*, and a `work` record that links versions.
* **Identity:** DOI first. Otherwise normalised title (casefolded, punctuation-stripped, stop-words kept) plus
  first-author surname, matched within ±6 years.
* **Version links:** SSRN `10.2139/ssrn.*` and NBER `10.3386/w*` DOIs are linked to journal DOIs by title and author
  match, then confirmed. The verification already shows this is needed: in the first lookup pass, 25 of the 32 top Crossref
  matches were working-paper versions (SSRN or NBER) rather than the journal article.
* **Fields:**
  * source(s); dates (first posted, each revision, journal publication); authors;
  * venue; licence; open-access location;
  * mechanism tags; extraction status; classification;
  * links to hypotheses and ledger rows.

### 4.3 Extraction (S4)
* Defined in the extraction spec.
* A language model may draft fields **only through `ai_gateway`**, under a per-batch cost cap the owner approves.
* Two independent drafts are reconciled deterministically: agreement on each field plus a verbatim-span check against
  the stored text.
* Disagreements and unverifiable spans go to manual review.
* Without model approval, extraction is done manually in session at no API cost. That is slower but sufficient for the
  pilot.

### 4.4 Strategy registry (S9)
It extends the M-R1 knowledge-base format (`knowledge.py`), so it inherits:
* point-in-time visibility (`learned_at`);
* scope by instrument and regime coverage;
* `permanent_rule: false`;
* advisory-only effect;
* refusal of findings without stated limits.

It adds:
* evidence state, one of: `PUBLISHED_CLAIM` → `REPRODUCED_ORIGINAL` → `DEVELOPMENT_EVIDENCE` → `POST_PUBLICATION_EVIDENCE`
  → `INDEPENDENTLY_VALIDATED`, or `FAILED_AT_<stage>`;
* markets and horizons;
* conditions where the evidence suggests it works or fails;
* expected costs and capacity;
* model, dataset and code versions;
* ledger rows.

### 4.5 Dynamic Relevance integration
* The relevance engine consults the registry through `KnowledgeBase.advise(as_of, context)`, so it sees only findings
  learned by then and only in scope.
* An advisory never changes a forecast. Using a registry strategy *as a model input or selector* is itself a
  hypothesis: it is preregistered and tested against the no-trade alternative and against the unconditional
  strategy mix (protocol §9).

### 4.6 Failure investigation (S10)
* Reuses the failure-learning design.
* Adds published-strategy causes: cost sensitivity, look-ahead in the original, post-publication decay, market
  specificity, regime change, implementation error, statistical fragility, missing information.
* Each cause has a mechanical test (protocol §10).

## 5. Data model (summary)

| Record | Key | Immutable? | Links |
|---|---|---|---|
| `work` | work_id | Append-only (new versions are added) | versions, hypotheses |
| `version` | DOI or source id | Yes | work, raw cache file and hash |
| `extraction` | (version, field) | Yes; corrections are new records | text spans |
| `hypothesis` | hyp_id | Lifecycle per `hypothesis_engine` | work, extraction fields |
| `preregistration` | prereg commit | Yes | hypothesis, ledger row |
| `test result` | ledger row | Yes | preregistration, outputs, hashes |
| `strategy registry entry` | finding_id | Yes, with a review date | test results, knowledge base |

## 6. What this engine will not do
* Bulk-download papers from sources whose terms forbid it (SSRN), or redistribute full texts.
* Treat a strategy as validated because several papers report it.
* Search parameters on explored data.
* Combine individually tested strategies into a selector without its own preregistered, independent test.
