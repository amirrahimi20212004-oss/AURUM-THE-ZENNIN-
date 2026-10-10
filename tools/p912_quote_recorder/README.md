# P912 read-only MT5 quote recorder

An MQL5 Expert Advisor that records bid/ask/spread observations for exactly
**`US500.cash`** and **`US100.cash`** from a running MetaTrader 5 terminal
into a CSV, plus a separate audit log. It is for P912 execution-cost research.

It is **read-only**. It makes no trade, order, position, network, DLL or
account-modification calls, and it doesn't change Market Watch. It runs with
Algo Trading **off**. `tests/` enforces this with a static scan
(`p912_quotes.py scan`).

```
tools/p912_quote_recorder/
  mql5/AurumP912QuoteRecorder.mq5   the EA (single file, no #include)
  p912_quotes.py                    stdlib loader/validator + reference model + safety scan
  tests/test_p912_quotes.py         offline tests (python3 -m pytest tools/p912_quote_recorder/tests)
  mac/find_mt5.sh                   read-only discovery of the Wine/MT5 install (prints paths only)
  mac/install_to_mt5.sh             copies the EA into MQL5/Experts/Aurum/, optional CLI compile
```

## Verification status

| Item | Status |
|---|---|
| Python tests (52, Python 3.13 and 3.9) | pass |
| Static scan for trade/network/DLL calls | clean |
| Compiled with MetaEditor | **not yet**: must happen on the Mac |
| Attached to MT5 and output inspected | **not yet**: must happen on the Mac |

The tests check the Python companion and run text-level checks on the
MQL5 source. They don't prove the EA compiles or behaves correctly inside
MT5. Only a real compile plus a live run can show that.

## Output

The files are written inside the MT5 sandbox:

```
<MT5 data folder>/MQL5/Files/Aurum/P912/
  p912_quotes_<session_id>_<YYYYMMDD>.csv   one file per run per UTC day
  p912_audit_<session_id>.csv               startup, shutdown, connection, errors, heartbeats
```

The STARTUP line of the audit log, and the MT5 *Experts* tab, print
`data_path=...`, the exact data folder. In Wine, `C:\` is
`<wine prefix>/drive_c/`. For the official MetaTrader 5 Mac app, the prefix
is normally `~/Library/Application Support/net.metaquotes.wine.metatrader5`.
Confirm the real location with `mac/find_mt5.sh`.

`session_id` looks like `20261012T133000Z-AB12` (UTC start time plus a random
hex suffix). The recorder never opens an existing file. If a name is
already taken, it appends `_1`, `_2`, and so on.

### CSV columns

| column | meaning |
|---|---|
| `timestamp_utc` | When the recorder wrote the row, from the Mac clock (`TimeGMT()`), e.g. `2026-10-12T13:30:00Z`. **Second resolution only.** |
| `timestamp_local` | The same instant in Mac local time with its offset, e.g. `2026-10-12T15:30:00+02:00` |
| `symbol` | `US500.cash` or `US100.cash` |
| `bid`, `ask` | Broker quote, formatted to the symbol's `digits` |
| `spread_points` | `ask - bid` in **quoted price units** (index points). Not MT5 "points", pips or bps |
| `digits`, `point_size` | Symbol spec from the terminal (`SYMBOL_DIGITS`, `SYMBOL_POINT`) |
| `quote_time_utc` | Broker tick time (`time_msc`, ms) converted from server time to UTC |
| `quote_age_ms` | `timestamp_utc - quote_time_utc` (see limitations) |
| `connection_status` | Always `CONNECTED`. Nothing is written while disconnected |
| `session_id` | Recorder run id |
| `quote_time_server` | The raw broker server time, with the estimated offset |
| `server_utc_offset_s` | Estimated server-UTC offset used for the conversion |
| `timestamp_utc_resolution_ms` | `1000`, which states the timestamp resolution explicitly |
| `session_state` | `OPEN` / `CLOSED` / `UNKNOWN` from the symbol's quote-session schedule |

To convert spreads yourself: MT5 points = `spread_points / point_size`, and
bps of mid = `spread_points / ((bid+ask)/2) * 10000`.

### Recording rules

The EA polls `SymbolInfoTick` for both symbols every 250 ms. It also polls
on every chart tick. A row is written only when all of these hold:

1. The terminal is connected, and the trade server name starts with `FTMO-Demo`.
2. The tick is new: `time_msc` advanced, or the price changed at the same ms.
   Each distinct tick is evaluated once.
3. bid and ask are finite, both > 0, and ask >= bid.
4. The quote is at most `InpStaleSeconds` old (30 s by default). This stops the
   last pre-weekend or pre-disconnect quote from being re-recorded as if it
   were fresh.

The recorder never fills gaps or carries values forward. Rejections are
counted and logged in the audit log (`QUOTE_REJECTED`,
`QUOTE_NOT_RECORDED_STALE`). The audit log also records `FEED_STALE` /
`FEED_RESUMED`, `SESSION_STATE`, `DISCONNECTED` / `RECONNECTED`,
`SERVER_UTC_OFFSET(_CHANGED)`, and a `HEARTBEAT` every 60 s with per-symbol
counts. The CSV is flushed at least once a second, and the audit log after
every event.

Only one instance can run per terminal. A second copy refuses to start and
logs `DUPLICATE_INSTANCE_REFUSED`. The lock is a temporary terminal global
variable, so it disappears when MT5 closes.

### Measurement limitations

- MQL5 gives wall-clock time only to the second, so `timestamp_utc` is
  truncated to the second. The true quote age lies in
  `[quote_age_ms, quote_age_ms + 999]`, assuming the clocks agree. Small
  negative ages can occur.
- `quote_age_ms` compares the Mac clock with broker server timestamps. It is
  a cross-clock estimate, not a network latency measurement. Keep macOS
  automatic time sync on.
- The server-UTC offset is estimated as `TimeTradeServer() - TimeGMT()`,
  rounded to 15 minutes. It is logged at startup and whenever it changes.
- Polling at 250 ms records snapshots. Ticks that arrive and are replaced
  within one poll interval are not seen. That is fine for spread
  distributions, but it is not a full tick tape.
- `session_state` comes from the broker's session schedule. Holidays don't
  appear in it; those show up as `FEED_STALE` instead.
- Recording stops while the Mac sleeps or MT5 is closed.

## Install on the Mac (official MetaTrader 5 app / Wine)

These steps never require enabling Algo Trading or changing account settings.

1. **Find the installation.** In Terminal, from the Aurum repo:
   `bash tools/p912_quote_recorder/mac/find_mt5.sh`
   Note the `MQL5` folder it lists.
2. **Copy the EA in.** Run
   `bash tools/p912_quote_recorder/mac/install_to_mt5.sh "<MQL5 folder>"`
   This creates `MQL5/Experts/Aurum/AurumP912QuoteRecorder.mq5`.
   Alternative: in MT5 use *File → Open Data Folder*, open `MQL5\Experts`,
   create a folder `Aurum`, and copy the `.mq5` file into it.
3. **Compile.** In MT5 choose *Tools → MetaQuotes Language Editor* (F4). In
   the editor's Navigator, open *Experts → Aurum → AurumP912QuoteRecorder.mq5*
   and press **Compile** (F7). The *Errors* tab should say `0 errors`. That
   produces `AurumP912QuoteRecorder.ex5` next to the source. Command-line
   alternative: add `--compile` to step 2's command. That path is untested.
4. **Refresh.** In MT5's *Navigator* (Ctrl+N), right-click *Expert Advisors*
   and choose **Refresh**.
5. **Attach to one chart.** One instance records both symbols. Open a chart:
   *File → New Chart → US500.cash*, any timeframe. Drag
   *Expert Advisors → Aurum → AurumP912QuoteRecorder* onto the chart. In the
   dialog:
   - *Common* tab: leave **Allow Algo Trading unchecked**, and leave DLL
     imports unchecked.
   - *Inputs* tab: keep the defaults.
   - Click **OK**.

   The EA doesn't need trading permission. If MT5 shows any prompt asking you
   to enable trading or change permissions, cancel it and report it.
6. **Confirm it started.** Open *View → Toolbox* (Ctrl+T), then the
   **Experts** tab. You should see `P912 STARTUP ... data_path=...`,
   `P912 SYMBOL_OK US500.cash ...`, `P912 SYMBOL_OK US100.cash ...`, and
   (once quotes flow) `P912 CSV_OPENED ...`. If you see no `HEARTBEAT` after
   about 60 s, stop and report it.
7. **Check the output.** Look in `<data_path>/MQL5/Files/Aurum/P912/`, then run:
   `python3 tools/p912_quote_recorder/p912_quotes.py validate "<that folder>"/p912_quotes_*.csv`
8. **Stop safely.** Right-click the chart, choose *Expert Advisors → Remove*,
   or close the chart or MT5. The audit log gets a `SHUTDOWN` line with the
   reason and row counts, and the files are flushed and closed. Changing the
   chart's symbol or timeframe restarts the EA with a new `session_id` and
   new files. No data is overwritten.

When the market is closed, for example at weekends, the EA stays running,
writes no rows, logs `FEED_STALE`, and resumes on its own when real quotes
return.
