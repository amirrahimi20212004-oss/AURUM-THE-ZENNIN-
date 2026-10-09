# P910 Phase 6 — Reproducibility Manifest

## Environment

- Python 3.11.17 (`/usr/local/bin/python3`) for the research scripts:
  standard library only, no numpy.
- Python 3.12 venv (`apps/core/.venv`, built with `uv pip install -e
  ".[dev]"`) for pytest, ruff, black and mypy.
- 4 CPUs (the scripts use a `multiprocessing.Pool(4)`).
- Platform: Linux, cloud container.

## Order of work (git)

| step | commit | content |
|---|---|---|
| base | 58c51c3 | P909 |
| preregistration | c5bcd8f | `01-preregistration.md` and the FTMO symbol snapshot, committed **before** any cost metric was computed |
| analysis | this milestone's final commit | scripts, tests, ledger, docs 00 and 02–08 |

## Run commands (from the repository root)

```
# Phase 0 — full P909 reproduction (80 s) and its hash check.
# Overwrites docs/evidence/p909/*.json with byte-identical files.
python3 apps/core/scripts/research/p909/study.py
python3 apps/core/scripts/research/p909/derive.py
sha256sum docs/evidence/p909/study.json docs/evidence/p909/derived.json
python3 apps/core/scripts/research/p910/audit.py      # -> audit.json

# Phase 2 — raw inputs, then the ledger (deterministic from raw/)
python3 apps/core/scripts/research/p910/snapshot.py   # re-fetches Yahoo = NEW observation; skip to reproduce
python3 apps/core/scripts/research/p910/costs.py      # -> 02-instrument-cost-ledger.csv, cost_analysis.json

# Phase 4 — risk grid (30 s)
python3 apps/core/scripts/research/p910/risk.py       # -> risk_audit.json

# Phase 5 — gate
python3 apps/core/scripts/research/p910/gate.py       # -> gate.json

# Tests and checks
cd apps/core
.venv/bin/pytest tests/test_p910_capital_gate.py -v
.venv/bin/black --check tests
.venv/bin/ruff check src tests scripts/research/p910
.venv/bin/mypy tests/test_p910_capital_gate.py
```

## Determinism checks performed

| output | how it was checked | result |
|---|---|---|
| `p909/study.json`, `p909/derived.json` | full re-run compared with the committed sha256 | identical |
| `02-instrument-cost-ledger.csv`, `cost_analysis.json` | `costs.py` run twice | identical |
| `risk_audit.json`, `audit.json`, `gate.json` | each script run twice | identical |

## Provenance of raw inputs

| file | source | fetched (UTC) | sha256 |
|---|---|---|---|
| `raw/ftmo_symbols_20261009T013702Z.json` | `https://ftmo.com/wp-json/ftmo/symbols` (FTMO's own data feed behind `ftmo.com/en/symbols/`) | 2026-10-09T01:37:02Z | `ab29745e429dce15fac502aa9370812d58d74c852857f8d7dc2cbeb96fc11f6b` |
| `raw/yahoo_*.json` (25 files) | `query1.finance.yahoo.com/v8/finance/chart/<ticker>?range=1y&interval=1d` | 2026-10-09T01:41:14Z to 01:41:20Z | one per file in `raw/manifest.json` (test `test_raw_snapshot_hash_pinned` checks every one) |

**Rule pages read on 2026-10-09** (quoted in `00-p909-audit.md`,
section 4):
- `ftmo.com/en/trading-objectives/`
- `ftmo.com/en/1-step-challenge/`
- `ftmo.com/en/faq/how-do-i-withdraw-my-profits/`
- `ftmo.com/en/faq/do-i-have-to-close-my-positions-overnight-or-before-the-weekend/`
- `ftmo.com/en/forbidden-trading-practices/` (dateModified 2026-02-02)
- `ftmo.com/en/blog/how-much-should-you-risk-on-one-trade/` (dateModified
  2025-12-05)
- Search extracts (PRIMARY-SNIP) for the 1-Step fee refund, price and
  free-trial pages.

**Not accessed:** the FTMO free trial or any trading terminal. No
spread, fill, slippage or charged swap was observed.

## Output hashes (sha256)

| file | sha256 |
|---|---|
| `00-p909-audit.md` | `45570c9616fa943c3e412d6cbbe17374251be14c56e47d6b0e3f4e24ce7afb5d` |
| `03-measurement-methodology.md` | `ae011eb79c2fe3fa0a3cc006b88b5215a21deacb80fe5e687282bdb997f24e35` |
| `04-cost-analysis.md` | `91dafc0d3341c180b16e6704eb7374e27ea58d0026e62b0ed1eac9a12ecb21f8` |
| `05-net-strategy-replay.md` | `7cf65cbbefbe09e233632e3ac48a997b1fd032f44e6e2d3ef8d765e7bcb1fdc5` |
| `06-account-rule-and-risk-audit.md` | `dcf059b0da622759213c9c009504444dbdcaa76dd34f65e506138fe6e5cc8705` |
| `07-capital-acquisition-gate.md` | `225ae99816a1b29b3f037b63210bf9998505551d3ba5a3e54641e5b832d10747` |
| `01-preregistration.md` | `cb2d2194b9532cca920f58832cee4e8a7f394db68ab0ada6d7470eb48d192987` (unchanged since c5bcd8f) |
| `02-instrument-cost-ledger.csv` | `8a0f1f63d3860179cca3d6912511f3ac2599e766607fbea7120d8fa22640043c` |
| `cost_analysis.json` | `c87afebdfbff602d6812cc59f08d89bd343edd903edb195e2e4fa49d77b9322f` |
| `risk_audit.json` | `7f3878401ccfcf501c8c56b6f402b6f0766fb10234feac1983ef5b7460aafb54` |
| `audit.json` | `9209f16758c210646fd127db1fc975c9f1b30a6044fd8038f1148d6484a93644` |
| `gate.json` | `e5def230dc1e3fa148ac3b11d9b420ddf0510898fd42bf5293866836dd30ec6c` |
| `raw/manifest.json` | `6f5249b712cf0a91e909ee071fde669454d495f82801e9f180672cdf86af3062` |

Scripts and tests: `apps/core/scripts/research/p910/{snapshot,costs,risk,audit,gate}.py`
and `apps/core/tests/test_p910_capital_gate.py`. Their hashes are those
of the final commit (`git ls-tree -r HEAD`).

## Tests (19)

**Reproduction:**
- P909 evidence hashes are unchanged.
- The decisive FTMO 1-Step row re-runs exactly.

**Engine against closed forms and FTMO rules:**
- Gambler's ruin (P(pass) = ½ for a fair ±10 R walk).
- The end-of-day trailing max loss never falls below 90% of initial and
  never decreases.
- The 3% daily loss limit is hard.
- The Best Day rule delays a pass without breaching.
- The max loss resets to 90% after a reward.

**Costs:**
- Points and percentage swap conversion.
- The benchmark-free markup identity (5 cases).
- Break-even spread and P908 decision boundaries.
- Commission is round turn (checked against BTC spot).
- The ledger never fills an observation field.
- Raw snapshot hashes are pinned.

**Gate:**
- All seven conditions must be met.
- The committed gate says NO PURCHASE.

## Known limits of reproducibility

- Yahoo and FTMO data change. `snapshot.py` re-fetches Yahoo, which is a
  new observation; `costs.py` reproduces exactly only from the committed
  `raw/` files.
- Simulation outputs depend on CPython's `random` (Mersenne Twister) and
  `random.gauss`. These are stable across 3.11 and 3.12 for the calls
  used, but that is not guaranteed by the language.
