# Sample historical datasets (Milestone 23)

These CSV files exist to prove the historical dataset import/
certification pipeline end to end (`aurum_core.marketdata.dataset_import`,
`dataset_certification`) using genuine external-file mechanics — real CSV
parsing, real OHLC/timestamp/duplicate/anomaly detection, real
fingerprinting — over data that is honestly labelled as **not** real
market history.

`xauusd_5m_sample.csv`, `eurusd_5m_sample.csv`, `nas100_5m_sample.csv`
each hold one full UTC day (2024-01-02, a Tuesday) of deterministically
generated 5-minute bars — a small, reproducible price oscillation, never
a real quote from any vendor. Each is meant to be imported with
`--source-origin sample` (`dataset_contract.SourceOrigin`), never
`real_market` — `dataset_certification.
assert_dataset_promotable_for_research` structurally refuses to treat
any dataset built from these files as research evidence, regardless of
how cleanly it certifies (see deliverable 11's guard and
`tests/support/fixtures/marketdata/README.md`'s sibling note about the
synthetic fixture set this milestone reclassified).

288 5-minute bars = exactly one full day, chosen so the same file can
demonstrate cascading resampling all the way to 15-minute, 1-hour, and
(this milestone's disclosed, provisional UTC-midnight convention) daily
bars from a single source file, without needing separate per-timeframe
sample files.

Column format matches `dataset_import.import_dataset_file`'s expected
CSV schema exactly: `event_timestamp,timestamp_timezone,provider_symbol,
open,high,low,close,bid_open,bid_high,bid_low,bid_close,ask_open,
ask_high,ask_low,ask_close,volume_type,volume`. `provider_symbol` values
(`XAUUSD`, `EURUSD`, `NAS100`) match the `"sample"` provider entries in
`aurum_core.marketdata.instrument_templates`'s registered instrument
metadata.
