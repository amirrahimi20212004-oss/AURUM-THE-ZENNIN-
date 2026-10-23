# AREE — DOC-24 Specification Reconciliation (proposal R1), C3 Recommendation, Intraday Allocation

**Date:** 2026-10-23.
- **No historical outcome computed.**
- The canonical implementation is **unchanged**.
- R1 below is a **proposal**, not built: owner Decision 5 says not to
  spend resources rescuing C3 unless the reconciliation establishes a
  worthwhile next experiment, and §4 concludes it does not, yet.

## 1. Sources recovered (full `main` history, unshallowed)

| date | commit | what it established |
|---|---|---|
| 2026-07-10 | `a9bc0ee` | DOC-17 (market regime engine): **15m primary clock**, a 14-input catalogue over daily/4h/1h/15m, **"no sub-15m regime cadence"** |
| 2026-07-11 | `486b1d5` (Milestone 6) | DOC-24 *and* `strategies/failed_breakout` in one commit. DOC-24: "Regime (15m, per DOC-10)"; manifest "Current regime record \| 15m \| R-01". DOC-10 itself is listed in DOC-24 §0 as **"Not written"**. The engine at that time always returned `uncertain` |
| 2026-07-13 | `c2879ff` (Milestone 9) | DOC-10 written; the regime engine activated with a **reduced** input set; classification timeframe = "primary (whatever `FeatureEngine` was constructed with — **5m in the live pipeline**)". No ADR. DOC-24 and DOC-17 not updated |
| 2026-08-07 | `bcc937b` (Milestone 68) | threshold validation attempted; real classifications were all `uncertain` for lack of 1h warm-up. Thresholds remain research defaults (B-06) |
| 2026-08-08 | `5d913f4` (Milestone 72a) | **DOC-14 only** corrected: "This section previously said `15m`; that was never implemented". Presented as "no rule … behaviour changed". DOC-24 was not retrofitted |

## 2. Answers to Decision 2

### 2.1 Is the intended regime timeframe unambiguously 15 minutes?

**Yes, as written.**
- DOC-24 says 15m twice (§3 table header and §4 manifest).
- DOC-17, the engine spec it relies on, fixes a 15m cadence and forbids
  sub-15m.

One qualification: "per DOC-10" pointed at a document that did not yet
exist. When DOC-10 was written, it did not mention DOC-24.

### 2.2 Was the 5m implementation authorised or accidental?

**An unratified divergence, documented after the fact, never
authorised.**
- No ADR changes DOC-17's cadence or DOC-24's manifest.
- Milestone 9 documented 5m as an *activation-scope* property of the
  engine. Milestone 72a acknowledged it for Trend Pullback as a
  documentation correction.
- Nobody decided it for Failed Breakout. The code took 5m because the
  pipeline runs one candle stream per run, not by a choice about DOC-24.

### 2.3 Feature definitions and horizons under both versions

Both versions use the same engine code and thresholds:
- **expansion:** true range / ATR ≥ 2.0 (RP-07);
- **trend:** |close − EMA50(1h)| / ATR ≥ 1.0 (RP-08);
- **compression:** 20-bar range / ATR ≤ 3.0 (RP-12);
- **balanced_range:** otherwise;
- data availability ≥ 0.9 (RP-22), minimum dwell 2 evaluations (RP-19),
  transition grace 1 evaluation (RP-21).

| input | 5m (implemented) | 15m (DOC-24 / DOC-17) |
|---|---|---|
| ATR(14) | 70 min | 3.5 h |
| rolling range (20 bars) | 100 min | 5 h |
| true range (current bar) | 5 min | 15 min |
| EMA(50) on 1h, 600-candle warm-up | identical | identical |
| dwell (2 evaluations) | 10 min | 30 min |
| transition grace | 5 min | 15 min |
| data-availability window | 105 min | 5.25 h (crosses the 17:00 ET break more often) |

**Consequence: the same thresholds describe different market states.**
- On 5m, "trend" means price ≥ 1 *five-minute* ATR from the hourly EMA,
  a very low bar. So trend labels dominate (about 77% of bars) and the
  compatible gate is open on about 6.5% of bars.
- On 15m, the gate is open on about 10–11%.
- The admitted setups overlap with **Jaccard 0.42–0.43** (`18` §4).
- The two are **different hypotheses**: a short-horizon local range
  versus a session-scale range.

### 2.4 The intended regime-change invalidation rule (I-02)

- DOC-24 §8: "Regime record changes away from `balanced_range` /
  `compression` → INVALIDATED (`INVALIDATED_REGIME_CHANGED`)".
- **Its scope is unspecified.** The §6 state diagram omits I-02
  entirely.
- **The code does not implement it.** It is stateless and checks the
  regime only at the trigger bar (R-01).
- So the code emits setups whose regime left the compatible set mid-
  formation and returned. The spec would invalidate them.

**Two readings:**

| id | span checked | basis |
|---|---|---|
| **I-02a** (proposed) | every regime record in force from the **rejection candle** through the trigger | mirrors I-01's explicit span ("between the rejection candle and the trigger") |
| I-02b | from the **first sweep candle** through the trigger | the broader reading of "the cycle" |

**Owner ruling needed.** AREE proposes I-02a because DOC-24 itself
defines the analogous I-01 span. It does not propose it because of
trade counts; neither reading has been counted.

### 2.5 How a 15m regime reaches a 5m decision without look-ahead

- At each 5m decision close `t`, use the regime record from the **most
  recent 15m candle that closed at or before `t`**. The record may be
  up to 10 minutes stale.
- Never use the 15m candle still forming.
- The 15m engine keeps its **own** previous-record chain for
  hysteresis, never mixed with 5m records.

`c3_funnel.py` already computes exactly this (signals only, vendor 15m
candles). The production pipeline cannot do it today:
`get_latest_regime_record` has no timeframe key, so a 15m stream and a
5m stream would interleave. That is a production design gap, out of
AREE's scope and not touched.

### 2.6 Can the strategy be made specification-faithful without changing its trading hypothesis?

**Mostly yes, without modifying the canonical strategy code.** Every
change sits in a new research harness around it:

| component | R1 change | faithful? |
|---|---|---|
| regime source | 15m stream, latest closed record (§2.5) | yes |
| I-02 | stateful harness check over the I-02a (or I-02b) span; an invalidated leg is never re-emitted | yes, once the scope is ruled |
| **ATT-01** (max 2 cycles per level), **DUP-01** (one candidate per `(kind, level_value, direction)`) | **also unimplemented** in the code (`FP-1214` is declared and never read). R1 keys these on the level returned by canonical `rules.evaluate_sweep_cycle` | yes |
| regime engine content | **not fixable.** DOC-17's 14-input engine does not exist; only DOC-10's reduced engine, with unvalidated research-default thresholds (B-06) | **no**, disclosed residue |

**This restores the specified hypothesis rather than changing it.** The
current implementation is the deviation.

**Proposed identity:** `failed_breakout 0.1.0-research` unchanged,
evaluated through harness `aree-c3-fbr1`.
- A fresh preregistration (v2).
- Acceptance tests, including **exact reproduction of the v1 candidate
  list** when 15m, I-02 and ATT-01/DUP-01 are switched off.

The frozen v1 preregistration stays as the record of the 5m version. It
is never run.

## 3. Decision 3: is a futility test still meaningful after reconciliation?

**Upper bound on power.** The R1 candidate count is not computed. An
upper bound comes from the 15m-admitted setups before I-02, ATT-01 and
the mask can only remove any: 269 (DISCOVERY) and 208 (VALIDATION).
After the about 13% mask loss, that is ≤ about 406 pooled. So:
- SE ≥ about 0.063 R (SD 1.25);
- MDE ≥ about 0.18 R.

**Gross versus net must be separated:**

| question | threshold | P(excluded \| true gross 0) |
|---|---|---|
| gross edge ≥ 0.15 R? (net ≈ +0.05 R after **conservative** costs of 0.10 R) | 0.15 R | ≤ 0.77 |
| gross edge ≥ 0.20 R? | 0.20 R | ≤ 0.94 |
| gross edge ≥ 0.27 R? (net ≈ +0.05 R after **stress** costs of 0.22 R) | 0.27 R | ≤ 0.996 |

The economically meaningful threshold depends on unmeasured XAU
spreads outside NY hours (RE-32). The relevant gross threshold sits
anywhere between 0.08 R and 0.27 R, depending on costs nobody has
measured.

**Verdict on the futility test:**
- **Not meaningful yet.** Its decision threshold cannot be fixed until
  session-specific XAU costs are measured.
- **A "kill" would be confounded** by the unvalidated regime thresholds
  (B-06): it would kill "DOC-24 with research-default regime
  thresholds", not DOC-24.
- **Any pooled analysis is EXPLORATORY.** It uses SEEN data and cannot
  restore validation independence. A gross edge is never called
  economically meaningful when plausible costs could remove it.

## 4. C3 recommendation: ARCHIVE

**Archive canonical DOC-24 on XAU/USD as untestable at present.**
Preserve:
- the v1 freeze;
- the funnel and candidate manifest;
- this reconciliation (R1).

No outcome consumed.

**Revival conditions (all required):**
1. The owner rules on Q1 (15m) and I-02 (a or b).
2. Measured XAU spreads by session, so the economic threshold can be
   fixed (RE-32).
3. The B-06 regime thresholds validated, or explicitly accepted as an
   untested component.
4. R1 built, with v1-reproduction parity.
5. Then a single preregistered exploratory futility test, or a forward
   test, which is the only route to independent confirmation.

## 5. Updated intraday research allocation

**Principle (owner Decision 5):** independent evidence, realistic
execution, information gain.

**Fact from the registry (ADR-0067):** essentially every intraday
instrument-period AREE can reach for US indices, gold, silver, Treasuries
and FX 2016–2022 is **SEEN**. Independent evidence can therefore come
only from:
- (a) **forward data** (≥ 2026-10-01); or
- (b) **instrument-periods with no cell**:
  - FX majors 2008–2015 outside the fix window (UNREAD in the committed
    record only, X00);
  - EU and JP indices before 2016.

| priority | item | why | next step | who |
|---|---|---|---|---|
| 1 | **Execution-cost measurement** (FTMO US500/US100/XAUUSD by session; P912 §C protocol extended to Asia and London) | every net claim is blocked on it (RE-32, S03 FTMO 1 bp assumed, C3 0.03–0.22 R band). It consumes no hypothesis | AREE drafts the measurement protocol and analysis script; the owner collects | owner + AREE |
| 2 | **S03, one run** | approved, audited; a large-effect screen | owner resolves the blocker (`19`: R1 runner v1.1 recommended), then one run | owner, then AREE |
| 3 | **Unread-data audit** | find instrument-periods with vendor intraday coverage and no registry cell (FX 2008–2015 non-fix, EU/JP indices pre-2016). Only these allow discovery and validation **both** unseen | signals-free data-availability audit (coverage only); output a list of UNREAD cells | AREE |
| 4 | **Forward-confirmation protocol** | the only independent confirmation for anything 2008–2022-based | preregister forward accrual (≥ 2026-10-01) for any exploratory signal that survives (S03 if it screens positive; OPEN_DRIFT C5) | AREE, owner approval |
| — | **C4 market intraday momentum** | **deprioritised.** P904 A1 already regressed the 15:30–16:00 return on the day's return (neighbouring form): absent in ES and NQ (slope t +0.71 and +0.97), read through its holdout. A 2016–2022 re-test is a seen null | forward-only, if ever | — |
| — | C3 | archived (§4) | revival conditions | — |
| — | C1 FX fix | coordination-blocked (PEI-Q1; registry C10) | PEI-Q1 exposure publication | — |
| — | S02 | out of scope; its GLD leg conflicts with guard2 | — | — |

**Evidence status, plainly:**
- Nothing in AREE is independently confirmed.
- S01 was exploratory and null.
- S03, if run, is exploratory.
- Independent confirmation requires forward data or an unread
  instrument-period.
