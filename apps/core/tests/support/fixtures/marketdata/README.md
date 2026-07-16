# marketdata test fixtures

Every file in this directory is **synthetic, test-only data** — never a
real market record. `FixtureFileAdapter`
(`aurum_core/marketdata/adapters/fixture.py`) reads these to give the
live/replay L0-L2 pipeline a deterministic, replaceable data source for
tests, per docs/04 §2.

## Milestone 23: non-market evidence, structurally

In the historical dataset import/certification framework
(`aurum_core/marketdata/dataset_contract.py`,
`dataset_certification.py`), these files' `SourceOrigin` classification
is `"synthetic"`, never `"real_market"`. This is not a labelling
convention that could be gotten wrong by an operator — importing any
of these files through `scripts/import_market_data.py` requires an
explicit `--source-origin` argument, and
`dataset_certification.assert_dataset_promotable_for_research` refuses
to treat *any* dataset promotable for research use unless its
`source_origin` is `"real_market"`, regardless of how clean the data
looks or what certification status it earns. A perfectly clean
`CERTIFIED` synthetic dataset is still, and will always be, rejected by
that guard.

Do not add real market data here. Real, provider-sourced historical data
belongs in a location the operator controls outside this repository, per
docs/38 (operator guide) — this directory exists to make Aurum's own
test suite deterministic and independent of any live vendor.
