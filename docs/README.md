# Project Aurum — Documentation Index

Status snapshot: 2026-07-10

| File | Title | Status |
|---|---|---|
| `01-vision-and-scope.md` | Vision and Scope (goals G-xx, provisional decisions PD-xx, non-goals NG-xx, blocker register B-01…B-14) | APPROVED-DRAFT |
| `02-engineering-principles.md` | Engineering Principles (P-01…P-14, test taxonomy T-xx) | APPROVED-DRAFT |
| `03-system-architecture.md` | System Architecture (modules, import matrix, events, MarketView, AI plane, Risk Engine veto) | APPROVED-DRAFT |
| `04-data-and-reproducibility.md` | Data and Reproducibility (L0–L3 layers, lineage, snapshot manifests, fingerprint) | APPROVED-DRAFT |
| `05-development-roadmap.md` | Development Roadmap (Phases 0–9, Documentation Completion Checklist) | APPROVED-DRAFT — **renumbering amendment pending, see below** |
| `14-strategy-trend-pullback.md` | Trend Pullback Strategy Spec | **PROPOSED — UNAPPROVED** (B-07 open; §16 approval checklist unsigned) |
| `15-research-framework.md` | Research Framework (hypothesis lifecycle, anti-overfitting, promotion governance) | APPROVED-DRAFT (thresholds pending B-11) |
| `16-gold-market-behaviour.md` | Gold Market Behaviour knowledge base (epistemic tiers, claim register GM-xx) | RESEARCH KNOWLEDGE BASE (staleness review 2027-01) |
| `17-market-regime-engine.md` | Market Regime Engine Spec (10-regime taxonomy, RP-01…21) | IMPLEMENTATION-READY STRUCTURE (thresholds unset; taxonomy ADR pending) |
| `18-feature-engine.md` | Feature Engine Spec (registry, vector, FP register) | IMPLEMENTATION-READY STRUCTURE (parameters unset; 3 ADRs pending) |

Companion file: `00-architecture-foundation.md` — the original 20-section architectural foundation from which docs 01–05 were derived.

## Pending renumbering amendment (ADR required)

DOC-05 §8 originally reserved 14–18 as: 14 trend-pullback, 15 failed-breakout, 16 opening-drive, 17 range-reversion, 18 validation-and-promotion-gates. Slots 15–18 have since been assigned to the research framework, market-behaviour knowledge base, regime engine, and feature engine. Displaced documents renumber to:

- `docs/24-strategy-failed-breakout.md`
- `docs/25-strategy-opening-drive.md`
- `docs/26-strategy-range-reversion.md`
- `docs/27-validation-and-promotion-gates.md` (owns B-11; all references to "DOC-18 (B-11)" in docs 14–15 resolve here)

## Reading order for a new engineer

01 → 02 → 03 → 04 → 05, then 16 (market knowledge), 17 → 18 (intelligence engines), 15 (research governance), 14 (first strategy proposal).

## Open blockers

See `01-vision-and-scope.md` §7 (B-01…B-14) — none are resolved yet. No strategy implementation may begin (DOC-05 §8 gate).
