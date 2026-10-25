# 00 — Repository discovery for the video engine

Written 2026-10-25, before the engine existed, and corrected where building
it proved something wrong.

## Where Aurum's research actually is

| Place | What it holds |
|---|---|
| `main` | Platform, governance and contracts (`apps/core`, 57 migrations, 66 ADRs). Almost no experiment evidence: `docs/evidence/` holds only the OD-1/OD-2 memo and the M72b conformance report. |
| `claude/eager-tesla-90orqs` (PR #1, unmerged, 211 commits ahead) | Nearly all research: `docs/evidence/<milestone>/00-*.md` plus JSON results, and `apps/core/scripts/research/<milestone>/`. M93–P912, including P804 (the ORB reconstruction), P810–P834 (the ORB programme), P911 and P912. |
| `claude/determined-volta-rjn9xh` | Prop-firm capital-acquisition research, with a committed trade ledger (`strategy_trades.csv.gz`, 6,632 trades, no prices), the MNQ session protocol and the P912 MT5 quote recorder. |
| `claude/aurum-research-engine-yn3nnr` (PR #2) | AREE: inventory, exposure ledger, pilot S01, with an opportunity ledger (7,287 rows, outcomes and features, no prices). |

**Experiment lifecycle, as practised:** a pre-registration document, then
scripts under `scripts/research/<id>/`, then results JSON, then an evidence
write-up `00-*.md` with the verdict in its first paragraph, then a link to a
published report artifact. The DB-backed research registry in `apps/core`
(migrations 0011, 0035, 0056) exists but is not where these experiments
were recorded. Postgres is not provisioned in research sessions.

**Reporting infrastructure:** markdown evidence documents, one HTML report
(`p814/report.html`), externally published artifacts, and
`p602/state.py`, which generates `CURRENT_AURUM_STATE.md`. There was no
video or animation code anywhere.

**Integration point chosen:** a separate app that consumes committed
evidence at a pinned commit. It has no hook into `apps/core` and no shared
process, database or file. "When an experiment finishes" becomes "when its
evidence is committed and an adapter maps it": `scan` finds those and
queues them.

## Which experiments could be replayed on real prices

None. Across all four branches, no experiment directory commits candle
data. Three commit trade ledgers:

| Ledger | Rows | Prices | Timestamps |
|---|---|---|---|
| prop-firm `strategy_trades.csv.gz` | 6,632 | none (`r_points`, `gross_points` only) | date + entry/exit minute |
| AREE `pilot_s01_opportunity_ledger.csv.gz` | 7,287 | none | date only |
| P912 `03-demo-execution-ledger.csv` | **0**: header only | — | — |

The only candles in the repository are test fixtures:
`apps/core/tests/support/sample_datasets/*.csv`, whose README says they are
"deterministically generated… never a real quote from any vendor".
`dataset_certification` refuses to promote them to research. The video
engine uses its own labelled fixture for tests and watermarks it on screen.

## P812 — what the brief's reference numbers are

The brief offered: *58,459 trades; about 76.3% stop exits, 20.5% time
exits, 3.2% 10R target exits.* Read against `docs/evidence/p812/atlas.json`
at `616844d3`:

| | trades | stop | time exit | 10R target |
|---|---|---|---|---|
| **Full sample** (`/payout_channels/all`) | **58,459** | 43,626 (74.63%) | 13,331 (22.80%) | 1,502 (2.57%) |
| **Discovery split, 2008–2016** (`/payout_channels/discovery`) | **23,690** | 18,071 (76.28%) | 4,866 (20.54%) | 753 (3.18%) |

The reference shares belong to the **discovery split**, and the trade count
belongs to the **full sample**. Mixed, they describe no single population.
The video uses the full sample throughout and says so on screen
("share of all 58,459 trades · full sample"). `tests/test_p812.py` pins
both rows so the confusion cannot come back silently.

Two more things the brief's framing would have got wrong:

- **"10R target research" is mostly not about the 10R target.** P812's
  central finding is that the time exit pays +0.550 R per trade taken and
  the 10R target +0.257 R, and that all of P810's measured decay lives in
  the 10R channel.
- **The result is gross.** At P810's realistic 3 bp round trip, all trades
  sit at −0.143 R; the holdout breaks even at 0.51 bp. P812's verdict is
  "discovery only… no filter is recommended for deployment". The video
  ends there.

The engine also recomputes three break-even figures that P812 states only
in prose. All three reproduce from the JSON: 0.894 against "0.9", 1.870
against "1.87", and 0.505 against "0.51".

## What a P812 price replay needs

1. **The bars.** P804 fetched five-minute candles from
   `https://api.londonstrategicedge.com/vault/candles`. On 2026-10-25 every
   `/vault` path answered **HTTP 410**: "Look at the new documentation:
   https://londonstrategicedge.com/docs/api". The newest SDK on PyPI
   (`lse-data` 0.14.0) still targets `/vault`. The documentation host is
   outside this environment's network allowlist, so the replacement endpoint
   is unknown here. Alternatively, a copy of the original
   `p804/cache/*.json` from the machine that ran P804.
2. **The trades, rebuilt from the frozen rule.** Run
   `p804/rules.py::run_session` unchanged on those bars, as
   `p812/panel.py` does. Then check that the per-split exit counts
   reproduce P812's atlas exactly before showing a single trade. This is
   an export script on the research side, not a change to research logic.
3. **An adapter extension.** Supply `CandleSeries(origin=VENDOR, ref=…)`
   and a `TradeLedger`. `replay.validate` must return no problems, and the
   storyboard's replay scene, already written and currently dropped, then
   renders.

## Not available to this work

- **The example trading-animation video** the brief says to match. It is
  not in either repository and was not supplied, so the visual system was
  designed without it. Please add it (or a link) so the template can be
  compared against it.
