# M108 — Information Diffusion Engine

**Date:** 2026-09-16
**Reproduce:** `apps/core/scripts/research/m108/diffuse.py`
**Raw output:** [`diffusion_result.json`](diffusion_result.json),
[`calendar_offset_regimes.json`](calendar_offset_regimes.json),
[`options_flow_probe.json`](options_flow_probe.json)

> ## The answer to the question this milestone asks
>
> **Where does information appear first, and how long does it take to reach
> every other market?**
>
> _(filled from the run)_

---

## 0. What this milestone actually produced

The brief asked for machinery to measure information diffusion. The
machinery exists and is tested. But the milestone's real output is
narrower and more useful than a diffusion map: **three ways this platform
was about to measure diffusion that is not there, each caught by a probe
or by the study's own output, each now impossible to repeat.**

That is not a consolation prize. M104 promoted six artifacts because a
combination function was wrong by a factor of three. M105 measured market
drift and called it economic value. M107 ranked its highest-value dataset
last because of a 404 on a guessed URL. The pattern across four milestones
is that the measurement apparatus, not the market, produces the findings —
and the only defence that has ever worked is building the falsification
into the run.

## 1. Gap analysis against the repo

| Capability | Existed? | Disposition |
|---|---|---|
| Rotation nulls, empirical p | `feature`, `causal_discovery` | **Pattern reused** |
| Normal CDF, Stouffer, Bonferroni, BH | `causal_discovery` | **Reused**, not reimplemented |
| Feature registry, lineage, gates | `feature` (M107) | **Reused**; extended with `lifespan` |
| Paired scoring-rule comparison | `forecast.skill` | **Reused** |
| **Event records with public-time identity** | absent | built |
| **Event-study response curves** | absent | built |
| **Decay / absorption / half-life** | absent | built |
| **Cross-market lead/lag with overlap enforcement** | absent | built |
| **Time-of-day-matched null** | absent | built (and it replaced a wrong one) |
| **Feature birth / death / decay** | absent | built |

## 2. Reuse analysis

`diffusion` is a leaf (contract added; **56 kept, 0 broken**) and imports
nothing from `aurum_core`. `governance` takes `family_alpha` as a parameter
rather than computing it, exactly as `feature.governance` does, because
only the caller knows how many tests the scan ran — M105 was caught
deriving a family size from the subset that had already looked promising.

## 3. Architecture

```
  calendar rows ──► release_time_utc ──► InformationEvent
       │              (per-regime UTC        content-addressed;
       │               offset; refuses       same minute = same event
       │               the ambiguous span)
       ▼
  candles ──► relabelled to (time the close occurred, close)
       │
       ├─► reaction ──► ReactionCurve ──► decay ──► DecayProfile
       │      │           7 horizons,               half-life,
       │      │           one event sample          absorption,
       │      │                                     signed persistence
       │      └── null: SAME CLOCK TIME ON OTHER DAYS
       │              (event-free days only)
       │
       ├─► leadlag ──► SynchronisedWindow ──► LeadLagResult
       │      │          genuine overlap        wall-clock lags,
       │      │          or refusal             rotation null
       │      └── requires lagged > contemporaneous
       │
       └─► governance ──► LEADING / COINCIDENT / LAGGING / UNDETERMINED
```

## 4. The three defects this milestone found in its own method

### 4.1 The vendor changed its timezone convention mid-archive

_(see KF-015; numbers filled from the run)_

### 4.2 An all-hours null makes every scheduled release significant

_(see commit 76efc76; numbers filled from the run)_

### 4.3 Candle `ts` is the bar's open

_(see KF-016)_

## 5. Results

_(filled from the run)_

## Standing of the claims

_(filled from the run)_

## Recommended M109

_(filled from the run)_
