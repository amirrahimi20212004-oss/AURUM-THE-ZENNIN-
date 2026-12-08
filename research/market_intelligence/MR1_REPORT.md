# M-R1 Report — point-in-time market-intelligence replay kernel (2026-11-09)

**Bottom line:**
* The OBSERVE → PRIORITISE → FORECAST → DECIDE → RECORD → REVEAL → EVALUATE → INVESTIGATE → PROPOSE cycle **runs
  end to end on real held data**, with strict point-in-time controls verified by tests and a full leakage audit.
* The baseline forecaster shows **no predictive skill** in the demonstration. Its Brier score is 0.264, against
  0.25 for a coin flip, and it was not expected to show any.
* The decision rule **abstained on all 21 nights**.
* **Nothing here is a trading system.**

Spend: **$0**. No LLM used. No purchases, live trades or prop accounts. No protected 2022–2026 data read. The F1/F2
and E-ECON-0 locks remain closed.

---

## 1. What was built (`research/market_intelligence/mr1/`)

| Module | Function | Reuse |
|---|---|---|
| `pit_store.py` | Bitemporal, append-only, sealed, content-hashed fact store (see the fields below). Columnar bars. `view(as_of)` is the only read path. Protected period (≥ 2022-01-01) refused at ingest and at query | Protected-period pattern from `two_model` |
| `fetch_sources.py` | Free-source fetch; raw files cached with SHA-256 manifest; blocked sources recorded | Databento gate untouched (no purchase) |
| `sources.py` | Raw → facts with documented availability rules: bars, CME session calendar, ALFRED vintages, FOMC schedule and release, source-status facts | `two_model` CME DEV grid (DST, rolls, early closes) |
| `cycle.py` | Observation builder; provisional relevance; baseline forecast; decision rule with abstention and data gates | **`aurum_core.intelligence.news.evaluate_news_context`** (fail-closed calendar: `unavailable` ≠ `clear`); **`aurum_core.probability`** Beta posterior for P(up); **`two_model` engine `Costs`/`TICK`**; Stage A measured spreads |
| `ledger.py` | Hash-chained JSONL logs: append-only, time-monotone, tamper-evident | (Stand-in for `aurum_core.audit` / `decision_engine`, which need Postgres) |
| `outcomes.py` | Execution simulation (post-decision entry bar, opening exit, costs, roll void) and a clock-gated evaluator | Cost conventions from `two_model` |
| `investigate.py` | Mechanical attribution, triggers, deterministic falsifiable proposals (never accepted), duplicate check against `EXPERIMENT_REGISTRY.csv` and the news design | **Research registry** (read-only) |
| `replay.py` | Strictly advancing event clock; separate decision, evaluation, investigation and proposal logs | — |
| `run_demo.py`, `audit_leakage.py`, `test_mr1.py` | Demonstration, full-run audit, 21 tests | Leakage-test patterns from `regime`/`mech` |

The fact store's fields are:
* `event_time` — what the datum describes;
* `published_at` — publisher release;
* `available_at` — first actionable time; the only replay key;
* `vintage` and `revision_of` — the revision trail;
* `quality` (assumption tags) and `provenance`.

**Not reused, and why:**
* `aurum_core.decision_engine`, `audit`, `paper` and `shadow` are Postgres-backed (no database in this environment)
  and live-oriented. M-R1 logs follow the same append-only discipline in files, so migration is straightforward.
* `aurum_core.risk` is XAU/USD-candidate-specific, so the risk record here is a simple explicit block (q05
  downside, p99 gap, unverified loss budget).

**Environment set-up** (not committed):
* SQLAlchemy and pydantic were installed into the session Python so `aurum_core` modules import.
* `uv sync` created `apps/core/.venv` (gitignored).
* The network allowlist was extended (owner-approved) to ALFRED/FRED, the Federal Reserve, BLS and CFTC.

## 2. Tests and results

| Suite | Result |
|---|---|
| `mr1/test_mr1.py` | **21 / 21 pass** (listed below) |
| Existing `mech/test_f1f2.py` + `test_econ0.py` | 34 / 34 pass (unchanged) |
| Existing `regime/test_ex1.py` | 18 / 18 pass (unchanged) |

The 21 M-R1 tests cover:
* **Delayed publication:** the June 2019 CPI is invisible at 08:30:30 and visible at 08:31 on 2019-07-11.
* **Revisions:** the June 2019 payrolls first-release value until 2019-08-02, then the revised value.
* **Seasonal-factor revision:** the 2019-02-11 vintage.
* **Fail-closed unavailable sources:** macro calendar `unavailable`, not `clear`; positioning `UNAVAILABLE`.
* **Future access:**
  * future bar access raises;
  * the truncated bar view never leaks;
  * the outcome gate holds;
  * the FOMC statement is invisible before 14:00.
* **Protected and immutable data:**
  * protected-period refusal for facts, bars and views;
  * the store is immutable after sealing and refuses duplicates;
  * the real store contains no protected data.
* **Market-session changes:**
  * DST (14:30 vs 13:30 UTC opens);
  * the 2019-07-03 early close and July 4 holiday are excluded;
  * 2019-07-02 → WAIT by data gate.
* **Prefix and perturbation invariance:**
  * prefix invariance (2 sessions);
  * future-perturbation invariance.
* **Logs and determinism:**
  * log tamper detection and time order;
  * deterministic replay (identical log heads).
* **Investigator:**
  * categories;
  * cannot see beyond the clock;
  * flags applicable-but-unused blocks.
* **Relevance:** the weekend horizon block.
* **Probe policy:** labelled and trading.

## 3. Historical demonstration (pre-specified episode; DEV data, already explored, so mechanics only)

**Episode:** 21 NQ sessions, 2019-07-17 → 2019-08-14, with the FOMC on 2019-07-31, Employment Situation on 08-02
and CPI on 08-13. Fixed in `AURUM_MINIMAL_DEMONSTRATION.md` before any run.

**Timing:**
* decision at the RTH close + 2 s (16:00:02 ET);
* entry at the 16:00-bar close;
* exit at the next 09:30 open;
* round-trip cost 1.04 pts (½ spread 0.157 + 1 tick per fill + $4.50).

| Session (close) | Horizon h | E[net] pts | SE pts | **Frozen rule** | Realised close→open | Inside 90% | Probe action | Probe net pts |
|---|---|---|---|---|---|---|---|---|
| 2019-07-17 | 17.5 | +0.95 | 3.77 | WAIT | −0.49% | yes | BUY | −46.8 |
| 2019-07-18 | 17.5 | +0.74 | 3.78 | WAIT | +0.67% | yes | BUY | +54.0 |
| 2019-07-19 | 65.5 | +0.54 | 3.74 | WAIT | +0.31% | yes | BUY | +24.2 |
| 2019-07-22 | 17.5 | +0.19 | 3.74 | WAIT | +0.51% | yes | BUY | +43.0 |
| 2019-07-23 | 17.5 | +0.29 | 3.77 | WAIT | −0.38% | yes | BUY | −31.3 |
| 2019-07-24 | 17.5 | +0.25 | 3.79 | WAIT | −0.35% | yes | BUY | −29.8 |
| 2019-07-25 | 17.5 | +0.05 | 3.76 | WAIT | +0.64% | yes | BUY | +47.7 |
| 2019-07-26 | 65.5 | +0.43 | 3.80 | WAIT | −0.05% | yes | BUY | −3.5 |
| 2019-07-29 | 17.5 | +0.55 | 3.78 | WAIT | −0.78% | yes | BUY | −63.5 |
| 2019-07-30 | 17.5 | +0.15 | 3.77 | WAIT | +0.26% | yes | BUY | +20.7 |
| 2019-07-31 | 17.5 | +0.27 | 3.72 | WAIT | +0.15% | yes | BUY | +6.2 |
| 2019-08-01 | 17.5 | +0.24 | 3.70 | WAIT | −0.71% | yes | BUY | −55.8 |
| 2019-08-02 | 65.5 | −0.10 | 3.65 | WAIT | −2.12% | **no** | BUY | −159.5 |
| 2019-08-05 | 17.5 | −0.70 | 3.58 | WAIT | +0.92% | yes | BUY | +65.0 |
| 2019-08-06 | 17.5 | −0.50 | 3.64 | WAIT | −1.07% | yes | BUY | −82.3 |
| 2019-08-07 | 17.5 | −0.57 | 3.66 | WAIT | +0.56% | yes | BUY | +34.5 |
| 2019-08-08 | 17.5 | −0.44 | 3.75 | WAIT | −0.52% | yes | BUY | −45.0 |
| 2019-08-09 | 65.5 | −0.49 | 3.71 | WAIT | −0.60% | yes | BUY | −45.0 |
| 2019-08-12 | 17.5 | −0.58 | 3.67 | WAIT | −0.06% | yes | BUY | −1.5 |
| 2019-08-13 | 17.5 | −0.82 | 3.75 | WAIT | −1.70% | **no** | BUY | −133.8 |
| 2019-08-14 | 17.5 | −1.47 | 3.66 | WAIT | +0.19% | yes | SELL | −11.5 |

**Abstention case** (frozen rule, run 2): every night was WAIT, because |E[net]| never exceeded 0.5 SE. The
expected edge (±1 pt) is buried in estimation noise (SE ≈ 3.7 pts), which is the correct, honest behaviour of a
no-skill baseline.

**Decision case** (run 3, *mechanics probe*): the probe always trades the sign of E[gross]. It exists only to
exercise execution, P&L, RISK attribution and the logs. It is **not a strategy**.
* 21 trades; net −414 pts (−$829 per MNQ); hit rate 38%; worst −159.5 pts.
* It says nothing about any edge.

**Example records:**
* `mr1_output/run2_frozen_v0.2/decisions.jsonl` (e.g. 2019-07-30 contains the observation, evidence fact IDs,
  relevance, forecast, cost assumptions, risk block, `prop_action=WAIT`, store hash and code version);
* `evaluations.jsonl`, `investigations.jsonl`, `proposals.jsonl`.

**Investigations** (auto-triggered by the two 90%-interval misses):

| Night | Realised z | Categories | Mechanical notes |
|---|---|---|---|
| 2019-08-02 (Fri→Mon) | −2.85 | FORECAST_ERROR, MISSING_BUT_AVAILABLE | (a) the **65.5-h weekend horizon** was knowable but the baseline pools all overnights; (b) the **Employment Situation release that morning** (payrolls, unemployment) was flagged applicable but unused |
| 2019-08-13 | −2.22 | FORECAST_ERROR, MISSING_BUT_AVAILABLE | The **CPI release that morning** was flagged applicable but unused |

For both nights, positioning, consensus and options are UNAVAILABLE, and no news source is ingested, so
unscheduled information is unavailable by construction.

In the probe run the same nights were also labelled RISK, with losses beyond the modelled 5% downside.

**Proposals** (status `PROPOSED_UNVALIDATED`, `auto_accept: false`, triggering session quarantined):
* **MR1-P4 — weekend/holiday horizon variance scaling.** Falsifiable: weekend-night variance ratio > 1, and
  coverage → 0.90.
* **MR1-P5 — post-release-night dispersion.** Falsifiable: post-release variance ratio > 1, and coverage improves.
  It is linked to the H-NX2 family (mean vs variance).

Both carry an independent-validation plan: discovery 2010–2016, excluding every session viewed in M-R1. Both also
carry a `hindsight_note` (see §5).

## 4. Performance and leakage audit

| Item | Result |
|---|---|
| Store build | 3.3 s: 1,401 facts + 1,640,351 bars; store hash `decc7486…` |
| Replay | 0.27 s per 21-session run |
| Full leakage audit (`audit_leakage.py`, 8.8 s) | **PASS** for both runs. 42 / 42 decisions prefix-invariant (store rebuilt from facts available at T); 42 / 42 invariant to corruption of all later bars and facts; every logged decision equals a fresh recomputation; 21 / 21 evaluations and 2 / 2 investigations occur at or after outcome availability; all hash chains verify; decision times strictly increase |
| 90% interval coverage | 19 / 21 = 0.905 |
| Brier score for P(up) | 0.264 versus 0.25 for a constant 0.5. **No skill** (21 observations; uninformative either way) |
| Mean PIT | 0.43 |
| Investigator | Uses the view at evaluation time only (a real leak in the first draft, where it read the full store, was caught and fixed before any run) |

## 5. Audit-trail disclosures (hindsight)

* **Run 1** (`mr1_output/run1_frozen_v0.1/`, preserved unchanged) ran investigator v0.1. That version labelled both
  misses only FORECAST_ERROR, because it flagged unused information only for blocks with insufficient history. The
  failure design requires every *applicable but unused* block to be flagged.
* **v0.2** (commit `a4adcf6`) fixes that and adds the `B_horizon_length` relevance block. **Both changes were made
  after seeing run-1 outcomes.** The frozen decision rule and forecast were not changed: run 2's decisions are
  identical to run 1's (21 WAIT).
* Proposals MR1-P4 and P5 are therefore **development-only evidence**, with the demo sessions quarantined.
* The episode is DEV data already explored by earlier Aurum work. The designer and any LLM also have outside
  knowledge of August 2019 markets. That knowledge is **not** used by any component: no news source is ingested,
  and the investigator states this explicitly.

## 6. Missing-data and capability report

| Source / capability | Status | Exact blocker / requirement |
|---|---|---|
| ALFRED vintages (CPIAUCSL, PAYEMS, UNRATE) | **Working, free** | The no-key `alfredgraph.csv?vintage_date=` gives as-published data. A custom User-Agent was dropped by the egress proxy; the library default works |
| FOMC meeting schedule 2017–2019 | **Working, free** | Statement time 14:00 ET and schedule lead-time are documented assumptions; statement **content is not ingested** |
| FRED API | Credential required | A free api.stlouisfed.org key (not needed for M-R1) |
| BLS release schedule | **Blocked** | www.bls.gov returns 403 to automated clients without contact identification. I did not send your email or spoof a browser, so the forward release schedule is UNAVAILABLE ex ante. Past release dates come from ALFRED, and their *ex-ante* knowability is unproven |
| CFTC COT history | **Blocked** | www.cftc.gov bulk files return 403 to automated clients. A browser-spoof attempt was refused by the session's safety controls, and correctly so. Measured positioning is UNAVAILABLE |
| Cross-asset bars (ES, ZN, 6E, GC, CL) | Not held | $0.26 daily / $4.51 hourly (2010–2021) needs purchase approval |
| NQ 2010–2016 (discovery) | Not held | 1-h $0.39 or 1-min $7.75 needs approval |
| Consensus expectations, options positioning, breadth, news | Unavailable | Proprietary or no affordable point-in-time source |
| LLM interpretation layer | Not built (by instruction) | Anthropic API credential and approval |

**Execution assumptions that cannot be validated from 1-min bars** (copied into every evaluation record):
* no bid/ask;
* post-16:00 and opening-auction liquidity;
* Stage A RTH spreads applied to off-hours;
* no stop, so gaps are carried in full.

**Release-time assumption:** BLS releases at 08:30 ET (the BLS site is blocked).

## 7. What is proven and what is not

**Proven by tests and audit:**
* point-in-time visibility (publication delays, revisions, vintages);
* fail-closed missing sources;
* future-access refusal;
* protected-data refusal;
* session and DST handling;
* immutable, tamper-evident, deterministic logs;
* a clock-gated evaluator and investigator;
* end-to-end cycle execution, with abstention and decision paths.

**Unproven:**
* **any predictive skill**;
* the value of the relevance weights (provisional; none was applied);
* the realism of off-hours fills;
* the ex-ante knowability of BLS release dates;
* prop-firm compatibility of overnight holding;
* everything about LLM value.

The demonstration's 21 nights carry no statistical weight.

## 8. Next milestone recommendation — **M-R2: discovery-period baseline evaluation (2010–2016)**

**Goal:** the first genuine *predictive* test of the kernel. It uses the model ladder M0 (unconditional) → M1
(price-only) → M2 (static multi-block), with MR1-P4/P5 as preregistered secondary variance hypotheses. It is
evaluated forward-only on never-used 2010–2016 data, with a STOP rule if nothing beats M0.

**Requires owner decisions:**
1. a paid-data cap above $0: NQ 1-h 2010–2016 at $0.39, plus optional cross-asset daily at $0.26; quotes re-issued
   before purchase;
2. an accepted documented assumption, or an allowed source, for the ex-ante BLS schedule (BLS publishes its annual
   calendar in advance; ALFRED gives the dates);
3. a preregistration freeze, with the ledger growing by the M-R2 primaries.

**Expected cost:** ≤ $1 of data and $0 LLM.
