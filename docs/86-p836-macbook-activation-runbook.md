# /docs/86-p836-macbook-activation-runbook.md

# Project Aurum — P836 Real-Data Activation Runbook (MacBook)

| Field | Value |
|---|---|
| Document ID | DOC-86 |
| Status | READY TO RUN — every command below was checked against the code on branch `claude/aurum-research-system-owsxox` (commit `af25803` or later) |
| Written | 2026-10-27 |
| Purpose | Move the P836 laboratory (DOC-84, DOC-85) from engineering runs to its first real-market campaign, on the gold history already in the MacBook's Postgres |

Each step says what you should see. **Stop at the first step whose output
differs** and send that output back (§"What to send back"). Nothing here
deletes data, places an order, calls a vendor, or opens a holdout.

Facts this runbook relies on (read from the code, not assumed):

- Database: `infra/compose/docker-compose.dev.yml` runs Postgres on
  `localhost:5432`, superuser `postgres`/`postgres`, database `aurum`,
  data in the Docker volume `compose_aurum_db_data`. The application
  connects with per-module roles (`aurum_marketdata` etc.) created by the
  migrations; `apps/core/.env` (if you made one) or `AURUM_*` environment
  variables override the defaults in `common/config.py`.
- The export reads only through `MarketView`, which serves a candle only if
  the latest **L2 data-quality state** covering it is `verified`.
- `scripts/data_quality_report.py` is **not** read-only: it runs the
  integrity checks, which write a new data-quality state whenever the
  verdict changes, and one missing interval marks a whole window `bad`.
  **Do not run it over years of data** — it can make verified history
  un-exportable. Step 5 checks verification with a read-only query instead.
- The lab charges `spread` as the full bid-ask spread (half on each side),
  and `slippage_per_side` / `commission_per_side` per side, all in price
  units (USD per ounce for XAU/USD). There are no defaults.

---

## 0. Preferred route — Aurum fetches directly from LSE Data 3.0

LSE retired the `/vault` API (410). The current one is
`https://download.londonstrategicedge.com/v3` with the key in an
`X-API-Key` header (ADR-0069). When this works, it replaces steps 3–6
(no Postgres, no manual export). Do steps 1–2 first, then:

```bash
cd "$AURUM/apps/core"
read -rs AURUM_MARKETDATA_LSE_API_KEY && export AURUM_MARKETDATA_LSE_API_KEY   # paste the key; it is not echoed or saved
.venv/bin/python scripts/lse_v3_sync.py diagnose --out ~/Aurum-Research/evidence/lse_diagnose.json
```

Expect `"verdict": "CONNECTED: ..."`, a `usage` block (your plan, markets,
history depth, weekly allowance) and `instrument_candidates` listing gold
(e.g. `{"market": "commodities", "symbol": "XAU_USD", ...}`; the real code
comes from this output, never from this page) and any NQ/ES contracts.
If the verdict is `BLOCKED at <code>`, the line names the fix
(`key-unknown` → create a new key on the LSE Data page; `plan-ended` →
renew; `plan-required` → that market is a paid feed — an owner decision).

Then download, build and audit the datasets (gold, 5m and 1m, from 2022):

```bash
.venv/bin/python scripts/lse_v3_sync.py sync --market <MARKET from diagnose> --symbol <SYMBOL from diagnose> \
  --instrument "XAU/USD" --timeframe 5m --timeframe 1m --start 2022-01-01 \
  --licence "LSE Data terms (owner account)" --data-dir ~/Aurum-Research/data \
  --summary-out ~/Aurum-Research/evidence/lse_sync_summary.json
```

Expect per timeframe: an estimate line (rows, MiB), one line per year with
its SHA-256, then a JSON summary (`bars`, `first`, `last`, `quality`,
`warnings`, `normalisation`). Files: `~/Aurum-Research/data/xauusd_5m_lse_<first>_<last>.csv`
(+ `.manifest.json`) and raw vendor files under `data/lse_raw/`. Then
continue at step 7 (audit — `sync` already ran it; step 7 prints the
details), and in step 10 point `"file"` at the new `xauusd_5m_lse_…csv`.
The free plan allows 12.5 GiB a week; `--max-gib` (default 4) stops a
larger download before it starts.

## 1. Find the repository and get the P836 code

```bash
find ~ -maxdepth 4 -type d -name 'AURUM-THE-ZENNIN-' 2>/dev/null
cd ~/PATH/PRINTED/ABOVE                       # use the path that was printed
git remote -v                                 # expect github.com/amirrahimi20212004-oss/AURUM-THE-ZENNIN-
git status --short                            # expect nothing; if not, commit or `git stash` first
git fetch origin claude/aurum-research-system-owsxox
git checkout claude/aurum-research-system-owsxox
git pull --ff-only origin claude/aurum-research-system-owsxox
git log --oneline -1                          # expect af25803 (or later)
export AURUM=$(pwd)                           # used by every later step
mkdir -p ~/Aurum-Research/{data,backups,evidence}
```

The P836 code is on this branch only; it has not been merged to `main`.
If `checkout` refuses because of local changes, do **not** force it:
commit them (or `git stash`) and retry.

## 2. Verify the Python environment

```bash
command -v uv || brew install uv
cd "$AURUM" && make setup
"$AURUM/apps/core/.venv/bin/python" --version
"$AURUM/apps/core/.venv/bin/python" -c "import aurum_core.strategy_lab, numpy, sklearn, mlflow; print('lab ok')"
ls "$AURUM/apps/core/.env" 2>/dev/null && grep -o '^AURUM_[A-Z_]*' "$AURUM/apps/core/.env"   # names only, never values
```

Expect `Python 3.12.x` (3.13 also works: `requires-python >= 3.12`) and
`lab ok`. If you have an `.env`, the last line lists which settings you
override; if `AURUM_MARKETDATA_DATABASE_URL` is among them, the scripts
below use your value automatically (run them from `apps/core`).

## 3. Start the database without touching its data, and back it up

```bash
docker info >/dev/null 2>&1 && echo "docker ok" || open -a Docker   # wait until Docker is running
docker volume ls | grep aurum_db_data          # expect compose_aurum_db_data — your 4 years live here
cd "$AURUM" && docker compose -f infra/compose/docker-compose.dev.yml up -d --wait db
docker compose -f infra/compose/docker-compose.dev.yml exec -T db \
  pg_dump -U postgres -d aurum -Fc > ~/Aurum-Research/backups/aurum-$(date +%Y%m%d).dump
ls -lh ~/Aurum-Research/backups/              # expect a file of tens or hundreds of MB, not 0 bytes
cd "$AURUM/apps/core"
AURUM_MIGRATOR_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/aurum \
  .venv/bin/alembic -c migrations/alembic.ini current
AURUM_MIGRATOR_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/aurum \
  .venv/bin/alembic -c migrations/alembic.ini heads
```

If `current` equals `heads`, do nothing. If it is behind, run
`cd "$AURUM" && make migrate` (migrations are additive, and you have the
backup). If `pg_dump` fails with an authentication error, your Postgres
password is not the compose default: stop and say so.

## 4. Inventory what the database holds

```bash
cd "$AURUM/apps/core"
.venv/bin/python scripts/strategy_lab_inventory.py --json ~/Aurum-Research/evidence/inventory.json
```

Expect two sections. `candles:` should list the real series, e.g.

```
  XAU/USD              5m   rows=   ~280000 2022-..-.. -> 2026-08-..  synthetic=False with_volume=...
  XAU/USD              1h   rows=    ~24000 ...
```

and `normalised_bars:` the same with vendor `london_strategic_edge`. Test
fixtures are hidden. **Write down the exact instrument string, every
timeframe, and the first/last dates.** "No non-fixture market data" means
this is not the database that holds the history: stop.

## 5. Check which candles are verified (read-only)

```bash
cd "$AURUM" && docker compose -f infra/compose/docker-compose.dev.yml exec -T db psql -U postgres -d aurum -c "
SELECT instrument, timeframe_or_resolution AS tf, new_state, COUNT(*) AS regions,
       MIN(region_start) AS first, MAX(region_end) AS last
FROM marketdata.data_quality_states WHERE layer = 'L2'
GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;"
```

Expect `verified` rows for your instrument and timeframes spanning roughly
the inventory's dates. `bad` or `suspect` regions, or no rows at all, mean
the export (step 6) will skip those candles — it never exports unverified
data. Do not try to fix states by hand; send this output back.

## 6. Export the candles (one command per timeframe)

Use the instrument string from step 4 exactly. `--start` is exclusive
(a candle closing exactly at `--start` is left out), so start one day
before the first date; end one day after the last.

```bash
cd "$AURUM/apps/core"
.venv/bin/python scripts/strategy_lab_export.py \
  --instrument "XAU/USD" --timeframe 5m \
  --start 2022-01-01T00:00:00Z --end 2026-08-10T00:00:00Z \
  --provider london_strategic_edge --source-origin real_market \
  --contract-type spot --licence "LSE subscription terms (owner account)" \
  --out ~/Aurum-Research/data/xauusd_5m.csv
```

Repeat with `--timeframe 1m --out ~/Aurum-Research/data/xauusd_1m.csv` only if
step 4 listed 1m. Do not bother with 1h: the only plans that use 1h bars are
FTSE-MON (FTSE only) and QUANT-02 (needs a second leg), so nothing runs on
it. Replace the dates with step 4's. Expect, after
a few minutes (one verification lookup per candle):

```
exported 281234 verified candles to /Users/.../xauusd_5m.csv; fingerprint 3f2a...; quality WARN
  warning: volume_semantics: no volume: volume filters unavailable
  ...
```

and a sibling `xauusd_5m.csv.manifest.json`. **Compare the exported count
with step 4's `rows=`.** Close to equal: good. Much lower: the missing ones
are unverified (step 5) — stop and send both numbers. `no verified candles in
range; nothing exported` means none are verified.

## 7. Audit each export (gaps, duplicates, timezone, OHLC)

```bash
cd "$AURUM/apps/core"
for tf in 5m; do                      # add 1m here if you exported it
  .venv/bin/python -m aurum_core.strategy_lab audit-data ~/Aurum-Research/data/xauusd_$tf.csv \
    --out ~/Aurum-Research/evidence/audit_xauusd_$tf.json > /dev/null; echo "$tf exit=$?"
  .venv/bin/python - ~/Aurum-Research/evidence/audit_xauusd_$tf.json <<'EOF'
import json, sys
a = json.load(open(sys.argv[1])); c = a["coverage"]; q = a["quality"]
print("status:", q["status"])
for ch in q["checks"]:
    if ch["severity"] != "PASS": print(f"  {ch['severity']:4} {ch['name']}: {ch['detail']} (count {ch['count']})")
print("coverage:", c["first_open_utc"], "->", c["last_open_utc"], f"{c['span_years']}y", c["n_bars"], "bars")
print("missing vs 24x5 calendar:", c["missing_share"], "| bars outside calendar:", c["bars_outside_calendar"])
print("missing by year:", {y: v["missing_share"] for y, v in c["missing_by_year"].items()})
print("worst NY hours:", sorted(c["missing_share_by_ny_hour"].items(), key=lambda kv: -kv[1])[:4])
print("longest holes:", [(g["from_utc"], g["bars"]) for g in c["longest_missing_runs"][:5]])
EOF
done
```

How to read it:

| Check | Must be | If not |
|---|---|---|
| `exit=` | `0` | `1` means status FAIL: research is refused on this file. Send the output |
| `duplicate_timestamps`, `monotonic_timestamps`, `finite_prices`, `positive_prices`, `ohlc_consistency` | not listed (PASS) | any count > 0 is a FAIL — data defect, send it |
| `bars outside calendar` | a small number (holiday/break prints) | thousands, or about 1/24 of all bars → bars sit in the 17:00–18:00 New York break → likely a **timezone shift**: stop |
| `worst NY hours` | no hour far worse than the others | one hour ~100% missing every day (other than the break) → timezone shift: stop |
| `missing by year` | similar across years, a few % | one year much worse → partial ingestion of that year: note it |
| `long_gaps`, `extreme_returns` | WARN is fine; read the dates | a hole of weeks inside the range → note it |
| `volume_semantics`, `weekend_bars` | WARN expected | — |

## 8. Confirm instruments and timeframes actually available

```bash
for f in ~/Aurum-Research/data/*.manifest.json; do
  python3 -c "import json,sys; m=json.load(open(sys.argv[1])); print(m['instrument'], m['timeframe_seconds'],'s', m['n_bars'],'bars', m['first_open_utc'],'->', m['last_open_utc'], 'volume:',m['volume_type'], m['data_level'], m['source_origin'])" "$f"
done
```

Expect one line per exported timeframe, `volume: none L1 real_market`.

## 9. Measure execution costs from evidence

The store has no bid/ask (B-03), so costs come from your broker:

1. **Spread.** In the platform you would trade XAU/USD on (e.g. MetaTrader 5:
   View → Symbols → Ticks → XAUUSD → a few weeks, including London, New York
   and Asia hours → Export), save the tick file to
   `~/Aurum-Research/evidence/`, then:

   ```bash
   head -3 ~/Aurum-Research/evidence/YOUR_TICKS_FILE      # must show BID and ASK columns
   python3 - ~/Aurum-Research/evidence/YOUR_TICKS_FILE <<'EOF'
   import csv, sys
   from collections import defaultdict
   import statistics as st
   with open(sys.argv[1], newline="", encoding="utf-8-sig") as fh:
       sample = fh.read(4096); fh.seek(0)
       rd = csv.reader(fh, csv.Sniffer().sniff(sample, delimiters="\t,;"))
       hdr = [h.strip("<> ").upper() for h in next(rd)]
       bi, ai = hdr.index("BID"), hdr.index("ASK"); ti = hdr.index("TIME") if "TIME" in hdr else None
       bid = ask = None; s = []; by = defaultdict(list)
       for row in rd:
           if len(row) <= max(bi, ai): continue
           if row[bi].strip(): bid = float(row[bi])
           if row[ai].strip(): ask = float(row[ai])
           if bid is None or ask is None: continue
           s.append(ask - bid)
           if ti is not None and row[ti][:2].isdigit(): by[int(row[ti][:2])].append(ask - bid)
   q = st.quantiles(s, n=100)
   print(f"ticks: {len(s)}  negative: {sum(x < 0 for x in s)}")
   print(f"spread p10={q[9]:.4f} p50={st.median(s):.4f} p75={q[74]:.4f} p90={q[89]:.4f}")
   for h in sorted(by): print(f"  platform hour {h:02d}: median {st.median(by[h]):.4f}  n={len(by[h])}")
   EOF
   ```

   Use the **p75** spread (conservative; tick-weighted medians understate
   the spread at the quiet hours several strategies trade) as `spread`.
   Note the platform's clock timezone beside the hourly table.
2. **Commission.** From the account's contract specification or a trade
   statement: commission per lot per side ÷ ounces per lot = USD per ounce
   per side (e.g. $3.50 per 100-oz lot per side → 0.035). Zero on a
   spread-only account — then write 0 *and* say so in `assumption_source`.
3. **Slippage.** From your own fills (requested vs filled price) if you have
   any. If you have none, do **not** guess: write `0` and
   `"slippage UNMEASURED"` in `assumption_source`; the lab then reports every
   result at 0.5×–3× costs and its break-even cost multiple, and nothing can
   pass development unless it stays positive at 1.5× costs.

## 10. Write the lab configuration

```bash
cat > ~/Aurum-Research/lab_config.json <<'EOF'
{
  "state_dir": "lab_state",
  "datasets": [
    {"file": "data/xauusd_5m.csv", "instrument_key": "XAUUSD|spot|london_strategic_edge", "aliases": ["XAUUSD"],
     "cost": {"spread": "REPLACE_WITH_P75_SPREAD", "slippage_per_side": "REPLACE", "commission_per_side": "REPLACE",
              "assumption_source": "REPLACE: e.g. 'spread p75 of MT5 ticks 2026-09-01..10-15 (broker X, UTC+2 clock); commission from statement; slippage UNMEASURED'"}}
  ],
  "budget": {"max_workers": 4, "max_experiments": 1500, "max_wall_seconds": 21600,
             "min_available_memory_gb": 2.0, "max_memory_fraction": 0.75, "min_free_disk_gb": 5.0,
             "experiment_timeout_seconds": 1800},
  "strategies": "all",
  "n_controls": 39,
  "mlflow": true,
  "max_cycles": 4,
  "conditional_research": true
}
EOF
open -e ~/Aurum-Research/lab_config.json     # replace every REPLACE… with step 9's numbers (plain numbers, no quotes)
```

The placeholders are strings on purpose: the loader refuses them
(`could not convert string to float`), so the campaign cannot start until
real numbers are in. If you exported 1m, add a second entry identical to the first with `"file": "data/xauusd_1m.csv"` (put a comma between the two entries). Use
`max_workers` ≤ your performance cores minus one.

## 11. Establish which strategies can legitimately run (dry run, nothing executes)

```bash
cd "$AURUM/apps/core"
.venv/bin/python - ~/Aurum-Research/lab_config.json <<'EOF'
import sys, tempfile
from dataclasses import replace
from pathlib import Path
from aurum_core.strategy_lab.orchestration.config import load_config
from aurum_core.strategy_lab.orchestration.loop import ResearchLoop
cfg = load_config(Path(sys.argv[1]))
cfg = replace(cfg, state_dir=Path(tempfile.mkdtemp(prefix="aurum-eligibility-")))  # throwaway: nothing queued
loop = ResearchLoop(cfg, log=lambda s: None); loop.observe()
ok, blocked = {}, {}
for _, plan, key, bd in loop.candidates():
    if isinstance(bd, dict) and bd.get("blocked"): blocked.setdefault(plan.strategy_id, str(bd["blocked"]))
    else: ok.setdefault(plan.strategy_id, set()).add(key.split("@")[1] + "s")
print(f"ELIGIBLE ({len(ok)}):"); [print("  ", k, sorted(v)) for k, v in sorted(ok.items())]
print(f"BLOCKED ({len(blocked)}):"); [print("  ", k, "-", v[:110]) for k, v in sorted(blocked.items())]
EOF
```

Expect about **32 ELIGIBLE** families on 5m (and on 1m, if added) and
**BLOCKED: FLOW-A, FLOW-B, LAB-VOLUME-BREAKOUT** ("needs real exchange
volume, dataset has none") plus **QUANT-02 and QUANT-10** (no second series
configured: silver / the dollar).
NQ-only branches (P836-ORB, RECON-NQ-ORB, QUANT-11) do not appear at all:
they never run on gold.

## 12. Launch the P836 campaign

```bash
cd "$AURUM/apps/core"
caffeinate -i .venv/bin/python -m aurum_core.strategy_lab p836 \
  --config ~/Aurum-Research/lab_config.json 2>&1 | tee ~/Aurum-Research/p836_run1.log
```

`caffeinate` keeps the Mac awake. Expect one line per experiment
(`exp-… QUANT-03 development trades=… avgR=… status=…`), then a JSON block
with `stop_reason` and the report paths. In a second terminal, any time:

```bash
cd "$AURUM/apps/core"
.venv/bin/python -m aurum_core.strategy_lab status --state ~/Aurum-Research/lab_state   # counts by state
.venv/bin/python -m aurum_core.strategy_lab cancel --state ~/Aurum-Research/lab_state   # safe stop
```

To resume after a stop, crash or reboot: delete `~/Aurum-Research/lab_state/CANCEL`
if present and rerun step 12 — finished experiments are never rerun.

## 13. Check the run before reading any result (P-03)

```bash
cd "$AURUM/apps/core"
S=~/Aurum-Research/lab_state
.venv/bin/python -m aurum_core.strategy_lab verify-ledger --state $S
sqlite3 $S/lab.sqlite3 "SELECT partition, state, COUNT(*) FROM experiments GROUP BY 1,2;"
sqlite3 $S/lab.sqlite3 "SELECT strategy_id, substr(error,1,150) FROM experiments WHERE state='FAILED' AND error NOT LIKE 'BLOCKED%';"
.venv/bin/python - $S <<'EOF'
import sys; from pathlib import Path
from aurum_core.strategy_lab.data.splits import HoldoutLedger
print(HoldoutLedger(Path(sys.argv[1]) / "holdout_ledger.jsonl").summary())
EOF
open $S/reports/p836_report.md $S/reports/dashboard.html
.venv/bin/mlflow ui --backend-store-uri "sqlite:///$S/mlflow.db" --port 5000    # then open http://127.0.0.1:5000
```

Expect: both ledgers verify; partitions only `development` and `validation`;
**no rows from the error query** (rows starting `BLOCKED` are pre-registered
refusals, listed in the report); holdout summary
`{'split_plans': 1, 'holdout_unlocks': 0, 'holdouts_consumed': 0}`.

## Errors and what to do

| Symptom | Meaning | Action |
|---|---|---|
| `checkout` refuses: local changes | uncommitted work | commit or `git stash`; never `--force` |
| `uv: command not found` | uv missing | `brew install uv` |
| `connection refused` on 5432 | database not running | step 3 `up -d --wait db` |
| `password authentication failed` | non-default credentials | stop; tell me which `AURUM_*` names your `.env` sets (names only) |
| inventory shows no real series | wrong database / volume | stop; send `docker volume ls` |
| export: `no verified candles in range` | no verified L2 states | stop; send step 5 output |
| export count ≪ inventory rows | partial verification | stop; send both numbers and step 5 |
| `audit-data` exit 1 | a FAIL check | stop; send the audit output |
| `could not convert string to float` | a REPLACE placeholder left | fill it with the measured number |
| `no cost assumptions declared` | a dataset entry lacks `cost` | add it |
| `fingerprint ... != spec` | an exported CSV changed after the run began | re-export to a new filename; never edit a CSV |
| `mlflow not installed` | extras missing | `cd "$AURUM" && make setup` |
| run stops with `resource` | memory/disk guard | close apps or lower `max_workers`; rerun step 12 |
| any Python traceback | a defect | send the last 40 lines of `p836_run1.log` |

## What to send back

Send (text, not the data):

1. Step 4 output (or `~/Aurum-Research/evidence/inventory.json`).
2. Step 5 table.
3. Step 6 summary lines (exported counts, fingerprints, warnings).
4. Step 7 output for each timeframe (and the two audit JSON files).
5. Step 9: spread quantiles + hourly table, platform clock timezone, the
   commission source, and whether slippage was measured.
6. Step 11 output.
7. Step 13 output (ledger, partition counts, error rows, holdout summary).
8. `~/Aurum-Research/lab_state/reports/p836_report.md` and
   `p836_report.json`.

Do **not** send: the CSV exports or the database dump (LSE licence terms),
your `.env`, any API key or password.

## Holdout statement

The split (60% development / 20% validation / 20% holdout, by calendar
time) is fixed once per instrument and recorded in
`lab_state/holdout_ledger.jsonl`. The research loop reads only development
and, for a family that clears development, exactly one validation look.
Reading the holdout raises `HoldoutViolationError` unless a named human runs
`unlock-holdout`, which nothing in this runbook does. Step 13 prints the
proof: `holdout_unlocks: 0, holdouts_consumed: 0`.
