# AREE Deliverable 1 — Environment, Governance and PEI-Q1 Isolation Audit

**Date:** 2026-10-22. **Workstream:** P-AREE (Aurum Research & Edge
Evolution Engine). **Branch:** `claude/aurum-research-engine-yn3nnr`,
based on `main` at `a4cb5b1`.

Every statement below was checked against the repository or the
environment in this session. Remembered statistics were not used.

## 1. Where Aurum's research actually lives

**The most important structural fact: `main` does not contain the
research record.**
- `main` (50 commits, to M72b and the OD-1/OD-2 memo) holds the
  platform:
  - `apps/core/src/aurum_core`, 60+ engines;
  - docs 00–83 and ADR-0001…0066.
- The research history is on two **unmerged** branches.

| ref | head | holds |
|---|---|---|
| `origin/claude/eager-tesla-90orqs` | `db00d8c` | M83–M109, P350–P912, phase2/3: **106 evidence directories**, scripts under `apps/core/scripts/research/<milestone>/`, `data_quality/known_failures.yaml`, `docs/memory/CURRENT_AURUM_STATE.md` |
| `origin/claude/determined-volta-rjn9xh` | `ad46579` | P912 MT5 quote recorder; prop-firm payout feasibility (7 firms) and capital-acquisition engine (PCAE) with adversarial audit; US100 proxy screens (E-LSE-1/1b/2); MNQ session-edge protocol |
| `main` | `a4cb5b1` | specs DOC-14 (Trend Pullback), DOC-24 (Failed Breakout), DOC-25 (Opening Drive); M72b conformance evidence |

**Consequences for AREE:**
- Evidence is cited as `ref:path` at pinned commits. `inventory.py
  verify` checks every citation.
- AREE work sits on `main`'s lineage and copies no research branch.

## 2. Research assets found

| asset | location | state |
|---|---|---|
| Preregistration discipline | P903/P904, P911, P912, volta protocols | sha256-pinned prereg files; holdout locks (`p911/holdout_lock.json`) |
| Statistics library | `eager:apps/core/scripts/research/p911/stats.py` | clustered SE, block bootstrap, Holm, mechanical status rule |
| Execution model | `p911/sim.py`; `p912/costs.py`; P831–P833 measured spreads | stop-first, gap-through, one spread per round trip |
| Strategy registry (DB) | `main:apps/core/src/aurum_core/research/*`, migrations 0011/0012/0035 | built, Postgres-backed; **not provisioned** in ephemeral containers, never populated by the P-series |
| Experiment ledger | per-milestone JSON beside each evidence doc | no central ledger; P601/P602 measured the cost of rediscovery |
| Holdout governance | `main:docs/15` §5.4, ADR-0016 | one unlock per family, ever, by a **named human, never an AI** |
| Known data failures | `eager:data_quality/known_failures.yaml` | exists |
| Event-driven backtester | — | **does not exist** (`make backtest` is a stub; P911 §6) |

## 3. Data and access in this session

| source | status here | evidence |
|---|---|---|
| **LSE Vault** (`api.londonstrategicedge.com`) | **REACHABLE.** The egress proxy authenticates it, so no key is seen or stored by this session. SPY/QQQ 1-minute RTH bars with real volume exist from **2005**. | probe 2026-10-22; P911 had no access ("401, no key") |
| HistData.com M1 (P911/P912 primary feed) | **BLOCKED** (proxy CONNECT 403) | `__agentproxy/status` |
| Dukascopy | not tried (P911: throttled) | — |
| CME MNQ contract data | none | volta `mnq-edge-research/DATA_AUDIT.md` |
| Postgres research DB | not provisioned | CURRENT_AURUM_STATE.md |

**Secret handling.**
- No key was read, printed or written.
- `lse.py` reads `LSE_API_KEY` from the environment only if present.
- Volta's `NEXT_DECISION.md` records that an LSE key was once pasted into
  a chat. **Rotation is still recommended.** AREE cannot verify whether
  it happened.

## 4. The PEI-Q1 boundary

**What exists.**
- PEI-Q1 (the London-fix adversarial audit) has **no committed artefact
  in any ref of either repository**. `git grep` for PEI-Q1, "london fix"
  and LBMA hits only `docs/07` and `docs/16` (descriptive gold-market
  context).
- One other session on this account was RUNNING at audit time: "Project
  Aurum data unlock authentication" (`session_018wt…`).
  - It runs in its own container.
  - Its declared output branch is `claude/aurum-data-unlock-auth-cboibk`,
    not yet on the remote.
  - **AREE did not read its transcript.** Only its metadata was read, to
    learn what to avoid.
  - It is the most likely home of PEI-Q1. This is inferred, not
    verified.

**Isolation controls adopted:**

| risk | control |
|---|---|
| Shared working tree | Separate container. Research branches are inspected through **detached worktrees in AREE's scratchpad**; no branch is checked out or modified |
| Shared caches | AREE's own cache dir (`aree-cache` in the session scratchpad). P911's fetcher hard-codes another session's scratchpad path, so AREE did **not** run it |
| Branch writes | Pushes go only to `claude/aurum-research-engine-yn3nnr`. Never `main`, `eager-tesla`, `determined-volta` or `aurum-data-unlock-auth-cboibk` |
| Evidence contamination | No London-fix, XAU fix-window or PEI-Q1 data was fetched or analysed. AUR-S27 in the inventory is a placeholder marked PROTECTED |
| Holdout consumption | AREE consumed no holdout. `lse.guard` refuses consumed (2023-01 → 2026-09), reserved (pre-2008) and forward (≥ 2026-10) windows **before any request** (tested) |
| **Shared vendor quota** (the one real coupling) | The LSE key's 200 calls/min are shared with any concurrent PEI-Q1 fetches. AREE throttles to ≤ 30/min and backs off on errors |
| Processes | No process was killed. No `pkill`. No global config or dependency change |
| Production core | `apps/core/src/aurum_core` untouched. AREE code lives in `apps/core/scripts/research/aree/` (scripts, outside the deterministic core and the import contracts) |

**Residual risk.** If PEI-Q1 runs a quota-heavy LSE pull at the same
time, both programmes slow down. Neither can corrupt the other's data.

## 5. Governance constraints AREE operates under

1. **docs/15 §5.4.** A family whose holdout has been read cannot re-test
   on it. Fresh evidence means new live history.
   - **OPEN_DRIFT** (P911 holdout read 2026-10-09) and **MONTH_END_REBAL**
     (P904 holdout read diagnostically) are both in this state.
2. **ADR-0016.** Unlocking a holdout needs a named human reviewer. AREE
   proposes and never unlocks.
3. **P911 lessons.** These are binding as engineering rules:
   - signal and entry bars are never shared;
   - leakage tests are structural (poison the future);
   - placebo nulls run through the same pipeline;
   - recency is reported separately;
   - costs are never double counted.
4. **No trading, no paid challenge, no live orders.** P912 stands at NO
   PURCHASE.
5. **The other repository.** `BARAR-ZENIN` was mounted with the same
   branch name. Its own `CLAUDE.md` blocks new features while its B-01
   is open, and it is a different project. **AREE made no changes
   there.**

## 6. Verdict

- **Isolation is achievable and was maintained.**
- **Governance permits discovery-only work.** That covers the
  historical inventory, conditional diagnostics on already-seen
  partitions, and preregistration of confirmations.
- **It does not permit:**
  - any read of the P911 holdout calendar as new evidence;
  - any read of the never-touched 2005–2007 SPY/QQQ period without a
    human unlock.
