# ADR-MBIL-001: Canonical Shared Market-State Ontology

| Field | Value |
|---|---|
| Status | **PROPOSED** (owner review). Not implemented |
| Date | 2026-11-19 |
| Scope | Research lab (`research/mbil/`). On acceptance and after SUI-1 passes, it is renumbered into `docs/adr/` through the normal promotion ADR |
| Supersedes | Nothing. `intelligence.RegimeEngine`, `analytics.regime` and `mr1/conditions.py` stay unchanged and running |
| Implements | MBIL-1 coherence review §3 (correction C1) and §6 (C4) |

## Context

Aurum has three regime notions with conflicting vocabulary. They are compared in the coherence review §3.1–§3.2:

| Notion | Character |
|---|---|
| `intelligence.RegimeEngine` | One composite label with hysteresis, plus Transition and Uncertain bookkeeping states |
| `analytics.regime` | Separate volatility, trend and momentum labels, plus a lossy priority composite |
| `mr1/conditions.py` | Session-scale, stateless |

Each contains a distinction worth keeping:
* **bookkeeping states** (RegimeEngine);
* **separate dimensions** (analytics);
* **multiple timescales and point-in-time percentiles** (mr1).

## Decision

### 1. Canonical dimensions

A **StateVector** is recorded per (instrument, timescale, evaluation). Each dimension has a **raw** value (a
stateless function of data available at the evaluation) and a **confirmed** value (after its own hysteresis).

| Dimension | Values | Meaning | In SUI-1? |
|---|---|---|---|
| `vol_level` | `low`, `normal`, `high`, `insufficient_data` | Volatility relative to the instrument's own trailing history | No (used only as a diagnostic stratum, §3) |
| `vol_change` | `contracting`, `neutral`, `expanding`, `insufficient_data` | Recent volatility relative to its time-of-day baseline. "Compression" = `contracting`; "expansion" = `expanding` | **Yes** |
| `directionality` | `directional_up`, `directional_down`, `intermediate`, `balanced`, `insufficient_data` | Path efficiency of recent price change | **Yes** |
| `liquidity` | `normal`, `stressed`, `unavailable` | Spread / depth condition | Recorded as `unavailable` (§4) |
| `stability` | `stable`, `transitioning`, `insufficient_data` (per dimension) | Whether a candidate transition is open on that dimension | **Yes** (derived from the transition layer) |

**Rules:**
* `insufficient_data` is a value, never a guess.
* No dimension is derived from another dimension's label.
* Composites are **projections** (§2), never stored as primary state.

### 2. Mapping of the three existing definitions (projections; versioned; lossy cases disclosed)

**Governed 10-regime label (RegimeEngine taxonomy v1):**

| Projection rule (confirmed values) | → Governed regime |
|---|---|
| `stability` = transitioning on any primary dimension | Transition |
| any primary dimension = `insufficient_data` | Uncertain |
| directional_up and `vol_change` ≠ expanding | Bull Trend |
| directional_down and `vol_change` ≠ expanding | Bear Trend |
| directional_up and `vol_change` = expanding | Bull Expansion |
| directional_down and `vol_change` = expanding | Bear Expansion |
| balanced and `vol_change` = contracting | Compression |
| balanced and `vol_change` ∈ {neutral, expanding} | Balanced Range |
| intermediate (any `vol_change`) | Uncertain |
| Tier B (Accumulation / Distribution) | Never emitted (unchanged) |

Lossy: the governed taxonomy has no "intermediate", and the projection does not know which dimension caused a
Transition. Both are disclosed in the projection record.

**analytics six-way (docs/61 priority tree):**

| Rule | → Label |
|---|---|
| `directionality` ∈ {directional_up, directional_down} | trending |
| `vol_level` = high | high_volatility |
| `vol_level` = low | low_volatility |
| `vol_change` = expanding | momentum_expansion |
| `vol_change` = contracting | momentum_contraction |
| otherwise | range_bound |

The priority order is the same as docs/61. Its "transition" alias (a run-to-run label change) is **not** reproduced;
it is not a transition in the MTI sense.

**mr1 labels:**

| mr1 label | Mapping |
|---|---|
| `long_trend` | The sign of `directionality` at the multi-session timescale (252-session window) |
| `vol_state` | `vol_level` at session timescale (1-year trailing percentile) |
| `governed_regime` | The governed projection at session timescale |

Not lossy.

### 3. The 30-minute representation (the SUI-1 timescale)

**Bars.**
* RTH only, 09:30–16:00 ET: **13 half-hour bars** per session, aligned at 09:30.
* Built from the session's 1-minute bars by the frozen TPI loader: first open, max high, min low, last close, summed
  volume.
* One evaluation per bar close (10:00, 10:30 … 16:00).

**Record fields:**

| Field | Content | Label |
|---|---|---|
| `instrument`, `contract`, `session`, `bar_index` (0–12) | Identity | OBSERVED |
| `event_time` | Bar close (UTC) | OBSERVED |
| `available_time` | = `event_time` (SUI-1 assumes no feed latency; declared) | OBSERVED |
| `recorded_time` | Wall clock of computation | METADATA |
| `bar_o`, `bar_h`, `bar_l`, `bar_c`, `bar_volume`, `imputed_minutes` | 30-min bar | OBSERVED |
| `rho` | `ln(H/L)` of the bar ÷ the median `ln(H/L)` of the **same slot** over the previous 20 included sessions | OBSERVED (statistic) |
| `S` | Mean of `rho` over the last 4 bars, which may span the previous session | OBSERVED (statistic) |
| `ER` | Efficiency ratio over the last 13 bars: \|Σ r\| / Σ \|r\|, with r = ln(C/O) **within each bar** (no overnight or roll gaps) | OBSERVED (statistic) |
| `vol_change_raw`, `directionality_raw` | §SUI-1 thresholds | OBSERVED (rule-based) |
| `vol_change_confirmed`, `directionality_confirmed` | After 2-evaluation persistence | OBSERVED (rule-based) |
| `stability_*` | From open TransitionEvents | OBSERVED (rule-based) |
| `liquidity` | `unavailable` + reason (§4) | — |
| `vol_stratum` | Session u30 ÷ trailing-250-session median u30: low < 0.80 ≤ normal ≤ 1.25 < high; `insufficient` without 250 prior sessions | OBSERVED (statistic; diagnostic only) |
| `quality_flags` | `LOW_QUALITY` (≥ 5 imputed minutes in the bar), `WARMUP`, `ROLL_SESSION` | METADATA |
| `versions` | ontology, state engine, threshold set, data manifest hashes | METADATA |

### 4. Missing liquidity observations

* `liquidity` = **`unavailable`**, with reason `NO_ORDER_FLOW_SOURCE` for every SUI-1 record. Inside held mbp-1
  windows the reason would be `EXPOSED_WINDOW_NOT_USED`; those windows are not used in SUI-1.
* A proxy (e.g. range per unit volume) may only ever be stored in a **separate** field `liquidity_proxy`, labelled
  PROXY. **It never sets the `liquidity` value.**
* Projections treat `unavailable` as unknown and never as `normal`. This is the fail-closed semantics of
  `intelligence.news`: "unavailable" ≠ "clear".

### 5. Point-in-time availability and anti-look-ahead guarantees

| ID | Guarantee |
|---|---|
| G1 | Every input to a raw value at evaluation *k* has `available_time ≤ event_time(k)`. Normalisers use **previous** sessions only (20-session slot medians; 250-session u30 median) |
| G2 | **No full-sample statistic** enters any state field. Thresholds are a-priori constants (SUI-1 §2) or trailing statistics. Full-sample quantiles are permitted only in report-level diagnostics and are labelled RETROSPECTIVE |
| G3 | **Confirmation is causal**: a confirmed value at *k* depends only on raw values at ≤ *k* |
| G4 | **Versioned events**: a TransitionEvent is a sequence of immutable versions (CANDIDATE at t₁; CONFIRMED / FAILED / CENSORED at their own times). `as_of(T)` returns the latest version with `available_time ≤ T`. No earlier version carries the final status |
| G5 | **Retrospective isolation**: onset estimates t₀ live in a separate store. Their `available_time` is the real computation time (always after the window), so a historical `as_of` cannot return them. State, transition and feature code cannot import that store (static allow-list test) |
| G6 | **Outcome isolation**: no outcome store exists in SUI-1. Future ones are evaluator-written, `available_time` = horizon end |
| G7 | **Independent times**: `event_time`, `available_time` and `recorded_time` are stored as separate fields; none is derived from another at read time |
| G8 | **Protected data**: refused at load (TPI `guard`, `mr1` `PITStore` 2022+ refusal). The 2022–2023 touched files are contaminated and never loaded |
| G9 | **Verification**: prefix-truncation equality for every record (0 mismatches), mutation tests for G5 / G6, replay determinism (content hash) |

## Consequences

* Existing consumers are unaffected. The new vector is additive.
* Disagreements between the projections and the existing engines are **measured** (SUI-1 diagnostics), not assumed
  away.
* Implementing `vol_level` and `liquidity` beyond SUI-1 needs separate authorisation (and data, for liquidity).
