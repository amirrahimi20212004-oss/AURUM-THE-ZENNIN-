# Next decision: US100 CFD proxy screen

**Verdict: not yet determined.** No US100 tick has been analysed, because the raw data is only on the local Mac. No result exists to be rejected, inconclusive or a candidate. `trade_log.csv`, `daily_pnl.csv` and `performance_report.md` do not exist yet, and will be created only by the local run.

## What is ready

- **`PROXY_RESEARCH_PROTOCOL.md` v1.0**, frozen before any data was seen, sha256 `aeb216a9…6f09`. It fixes:
  - the audit stops;
  - the CFD mapping;
  - six configurations and four cost levels;
  - the breakdowns;
  - the mechanical §7 conclusion rules.
- **`backtest_us100_proxy.py`**, one command that:
  - refuses to run if the protocol has changed;
  - runs the audit, and stops unless it passes;
  - streams the ticks one NY session at a time and simulates on recorded bid/ask ticks;
  - writes every report.
- **`build_us100_1m_bars.py`**: ingestion, audit and 1-minute bid/ask bars. It can also be run alone with `inspect`, `audit` or `bars`.
- **`test_us100_proxy.py`**: 51 tests on hand-built toy ticks, passing on Python 3.9 and 3.13. They check code behaviour only:
  - fill sides;
  - stop and target sequencing;
  - same-millisecond ambiguity;
  - cost levels;
  - the trade limits;
  - week-local `V`;
  - the audit stops;
  - the verdict rules.

On a synthetic stream of 0.9 million rows, the full pipeline took about 8 seconds. Expect roughly 1.5–3 minutes on the real 10.2 million rows.

## The single local step

On the Mac, from the folder that holds these files, run one command. Replace the path with the folder that holds run `20261010T132047Z-002007`'s chunk files and manifest:

```bash
python3 backtest_us100_proxy.py --raw-dir "/path/to/20261010T132047Z-002007"
```

- If the folder location is not known, `find ~ -maxdepth 8 -type d -name '20261010T132047Z-002007' 2>/dev/null` prints it.
- If the columns cannot be auto-detected, the command stops and names the flag to add: `--time-col`, `--bid-col` or `--ask-col`. `python3 build_us100_1m_bars.py inspect --raw-dir …` prints only file and column names.
- Parquet chunks need `pip3 install --user pyarrow`; CSV and CSV.gz need nothing.
- The raw folder must be outside the repository. The command refuses a path inside it, and it copies no ticks.

The run overwrites `DATA_AUDIT.md`, and writes:
- `data_audit.json`;
- `trade_log.csv`;
- `daily_pnl.csv`;
- `performance_report.md`;
- `proxy_results.json`.

Its last line prints the §7 verdict.

## What follows each outcome

- **`REJECTED AS A CFD PROXY — DO NOT BUY CME DATA FOR THIS HYPOTHESIS YET`**: stop here. Do not buy CME data for this hypothesis.
- **`INCONCLUSIVE`**: also no data purchase. The report shows which §7 criterion failed. Any re-test with changed rules is a new, dated experiment in protocol §9.
- **`CANDIDATE ONLY — REQUIRES CME MNQ CONTRACT-LEVEL VALIDATION`**: the next step is the Phase 2 continuous-NQ screening plan, and after that, contract-level MNQ data under the frozen MNQ protocol. A CANDIDATE is not evidence about MNQ futures, and it is not a reason to choose any prop account.
