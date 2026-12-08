# ADR-MBIL-001 v1.1: Canonical Shared Market-State Ontology (FINAL)

| Field | Value |
|---|---|
| Status | **FINAL v1.1.** Accepted for the GMI-1 synthetic scope (owner message "AURUM GMI — MISSION RATIFICATION AND GMI-1 PRE-IMPLEMENTATION"). Any real-data use needs separate approval |
| Date | 2026-11-19 |
| Supersedes | v1.0 (`ADR-MBIL-001-CANONICAL-STATE.md`, preserved byte-identical; SHA-256 `65b066a9…6a4e7f` in `FREEZE_RECORD_SUI1_PREREG.json`) |
| Does not supersede | `intelligence.RegimeEngine`, `analytics.regime`, `mr1/conditions.py` (unchanged and running) |
| Scope | Research lab (`research/mbil/`); umbrella: GMI Market State Engine (MSE) |

## Changes from v1.0 (reconciliation with the SUI-1 preregistration)

| # | v1.0 text | v1.1 | Reason |
|---|---|---|---|
| R-1 | §3: `S` = **mean** of ρ over the last 4 bars | **Median** of ρ at the last 4 evaluation positions; all 4 must be valid | The preregistration already used the median (a mean confirms single-bar spikes); the ADR was stale |
| R-2 | §3: directionality from an efficiency ratio `ER` over 13 bars | Directionality from **D** (6-bar normalised net move) and the fast signal **F** (2-bar), as in the preregistration §2.2. `ER` is removed | Same: the ADR was stale. Two definitions of one dimension are forbidden (C1) |
| R-3 | §3: "may span the previous session" (informal) | Windows run over **evaluation positions in a chain** (prereg v1.1 §2.0): consecutive included sessions on one contract | Exact deterministic semantics |
| R-4 | — | Session **inclusion** (≥ 380 RTH bars; no intra-session contract change) is **post-hoc metadata**. It never alters that session's own real-time records. It does decide baselines and chains for **later** sessions, and the metric evaluation set (G10) | Inclusion is unknowable until the session ends |
| R-5 | §3 record fields | Adds `D`, `F`, `chain_id`, `valid`, signal events, post-confirmation reversion events, and transition **versions** | Preservation of every lifecycle event |

## Decision

### 1. Canonical dimensions (unchanged from v1.0)

| Dimension | Values | In SUI-1 |
|---|---|---|
| `vol_level` | low, normal, high, insufficient_data | No (diagnostic stratum only) |
| `vol_change` | contracting, neutral, expanding, insufficient_data | **Yes** |
| `directionality` | directional_up, directional_down, intermediate, balanced, insufficient_data | **Yes** |
| `liquidity` | normal, stressed, unavailable | Recorded as `unavailable` |
| `stability` (per dimension) | stable, transitioning, insufficient_data | **Yes** (from the transition layer) |

**Rules:**
* `insufficient_data` is a value, never a guess.
* No dimension is derived from another's label.
* Composites are projections, never primary state.

### 2. Projections (unchanged from v1.0 §2)

The governed 10-regime projection, the analytics six-way projection and the mr1 mapping are exactly as v1.0 §2,
including their disclosed lossy cases. Projection agreement is a D2 diagnostic (prereg M8). It is never used to tune
definitions.

### 3. The 30-minute representation (SUI-1 timescale)

**Bars:**
* RTH 09:30–16:00 ET: 13 half-hour bars per session, aligned at 09:30.
* Built from the session's 1-minute RTH arrays as produced by the frozen TPI `build_sessions` (`308cbddf…`): first
  minute open, max high, min low, last close, summed volume.
* Internal missing minutes are flat-filled by that function and flagged `imputed`. Leading missing minutes stay empty.
* Evaluation *b* ∈ 0..12 occurs at the bar's close (10:00 … 16:00 ET).

**Record fields:**

| Field | Content | Label |
|---|---|---|
| `instrument`, `segment`, `contract`, `session`, `bar_index`, `chain_id`, `chain_pos` | Identity | OBSERVED / METADATA |
| `event_time` | Bar close, UTC ns | OBSERVED |
| `available_time` | = `event_time` (no feed latency assumed; declared) | OBSERVED |
| `recorded_time` | Wall clock of computation; **never hashed** | METADATA |
| `bar_o/h/l/c/v`, `imputed_minutes`, `leading_gap`, `valid` | 30-min bar | OBSERVED |
| `rho`, `S`, `r`, `D`, `F` | Prereg v1.1 §2.1–§2.2 | OBSERVED (statistic) |
| `vol_change_raw`, `directionality_raw` | Thresholds (prereg v1.1) | OBSERVED (rule) |
| `vol_change_confirmed`, `directionality_confirmed` | 2-evaluation persistence (prereg v1.1 §2.3) | OBSERVED (rule) |
| `stability_vol_change`, `stability_directionality` | From open candidates as of the evaluation | OBSERVED (rule) |
| `liquidity` | `unavailable`, reason `NO_ORDER_FLOW_SOURCE` | — |
| `quality_flags` | `LOW_QUALITY` (≥ 5 imputed minutes in the bar), `NO_BASELINE`, `INVALID_BAR` | METADATA |
| `versions` | ADR, prereg, engine code and data-manifest hashes | METADATA |

### 4. Missing liquidity (unchanged from v1.0 §4)

`unavailable` + reason. Proxies only in a separate `liquidity_proxy` field labelled PROXY. Never treated as `normal`.

### 5. Point-in-time guarantees

**G1–G9 are as v1.0 §5, unchanged.** v1.1 adds:

| ID | Guarantee |
|---|---|
| **G10** | **Inclusion is post-hoc.** A session's own records are computed from data available at each evaluation, regardless of whether the session is later excluded. Exclusion affects later sessions' baselines and chains, and the metric evaluation set. Records of later-excluded sessions are retained and flagged in reports |
| **G11** | **Every lifecycle event is preserved** as an immutable record: signal events (including suppressed ones), CANDIDATE, CONFIRMED, FAILED_REVERTED, FAILED_OTHER, CENSORED, and post-confirmation reversion events. No record is ever updated or deleted |
| **G12** | **Data isolation in synthetic mode (GMI-1).** The synthetic run must not open any file under `/home/user/aurum_data`; enforced by an audit hook that fails the run on any such open |

## Consequences

* Existing engines are unaffected.
* The StateVector is additive.
* `vol_level` and `liquidity` beyond SUI-1 need separate authorisation.
* WTA (historical context only; `research/mission/GMI_RATIFICATION_RECORD.md`) does not alter this ADR.
