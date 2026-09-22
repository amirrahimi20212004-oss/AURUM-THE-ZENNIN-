# Current Aurum State

Generated 2026-09-22 by `apps/core/scripts/research/p602/state.py`. Do not edit by hand.

## Mission

Objective: a first funded-account payout.

Bottleneck (P600, MEASURED): Aurum cannot distinguish "no edge exists in this data" from "the test is too weak to see one." Implied power of its own TSMOM test against the effect it sought is **0.155**.

Next test (P600): plant a synthetic 2.0%/yr effect in the real series and measure how often the existing harness recovers it. Designed, not built.

Standing constraint: market data comes from LSE. The key lives in `apps/core/.env` as `AURUM_MARKETDATA_LSE_API_KEY` and is never committed.

## Repository

- branch: `claude/eager-tesla-90orqs`
- HEAD: 3d13912 2026-09-22 P601: link the published report into the evidence document
- working tree: DIRTY
- ADRs: 66

Recent commits:

```
3d13912 2026-09-22 P601: link the published report into the evidence document
71bbf2e 2026-09-22 P601: the bloat is rediscovery, not documents, and <5k is below the floor
600c1b1 2026-09-22 P600: link the published report into the evidence document
8f02f4e 2026-09-22 P600: the bottleneck is that Aurum cannot tell absence from blindness
572fdce 2026-09-21 P500: link the published report into the evidence document
```

## Where things are

- evidence: `docs/evidence/<milestone>/00-*.md`, raw output beside it
- research scripts: `apps/core/scripts/research/<milestone>/`
- decisions: `docs/adr/` (header table carries ID, Status, Date)
- known data failures: `data_quality/known_failures.yaml`

Recent milestones:

- `p602` — P602 — State Compression Validation
- `p601` — P601 — Aurum Memory Intelligence
- `p600` — P600 — Bottleneck Intelligence
- `p500` — P500 — Edge or Die
- `p404` — P404 — First Contact
- `p403` — P403 — Reality Contact & Broker Intelligence

## Gates

Run from `apps/core`: `ruff check .`, `black --check .`, `mypy --strict src`, `.venv/bin/lint-imports`, `pytest -q`.

Postgres is not provisioned in ephemeral containers; DB-backed tests skip or fail collection. That is environmental, not a regression.

## What this file is not

It carries global orientation only. P602 measured that 71-81% of post-reset work is task-local re-reading, which no global file can supply. Read the milestone evidence document for anything specific.

