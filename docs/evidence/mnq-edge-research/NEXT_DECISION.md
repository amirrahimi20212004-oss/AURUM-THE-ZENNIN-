# Next decision: MNQ session edge research

**Is there a credible edge yet?** **Insufficient data.** The repository and this environment hold no CME MNQ/NQ futures data. The only Nasdaq-related data available is synthetic, a cash index snapshot, or CFD quotes, and all three are excluded. No backtest was run and no performance number exists. Nothing here supports or refutes the video's claims.

**What has been done.** The hypothesis, signal definitions, costs, periods, the 15-configuration variant set and the pass/fail threshold were **frozen before any data was seen**, in `RESEARCH_PROTOCOL.md` v1.0, sha256 `325dfd42…b3b`. When data arrives, results cannot be fitted to the rules: any change becomes a separate, dated experiment.

**What would invalidate it (once tested):** any one of the following, for the frozen baseline on the 2024-07 → 2026 holdout:
- a net loss after base MNQ costs;
- a net loss at modestly worse fills (S1);
- fewer than 100 trades;
- a bootstrap probability of at least 10% that the mean daily P&L is not positive;
- losses in most of the six runs where `k`, `s` or `r` is moved 10–25% in the less favourable direction.

**Code status.** `backtest_mnq_session_strategy.py` implements the frozen protocol. It was tested only on hand-built toy bars (`test_backtest_mnq_session_strategy.py`, 56 tests), which check code behaviour, never strategy performance. It rejects synthetic, CFD, cash-index, duplicate, out-of-order, non-UTC and clock-shifted data, and will not produce a result until a genuine CME manifest is supplied. The exact input files are in `DATA_NEEDED.md` §10.

**Single next experiment with the highest value.** Obtain CME `MNQ` and `NQ` contract-level 1-minute OHLCV with real volume for 2019-06 → present, and run the protocol unchanged. Databento `GLBX.MDP3` `ohlcv-1m` plus `definition` is the closest fit; see `DATA_NEEDED.md` §7.
- If budget allows, add `trades`, or `ohlcv-1s` for the same period. That removes bar-order ambiguity and lets tight-stop variants be judged fairly.
- Top-of-book (`tbbo`) for a recent 3–6 months would let slippage be measured rather than assumed.

**If it passes, which account type fits?** Not yet assessable, and `PROP_FIRM_FIT.md` has not been written. A fit can be judged only from the strategy's real holdout daily and intraday P&L profile, fed single-account into the existing prop-firm model, with firm rules re-checked on primary sources at that time.
- The prop-firm research ranks plans only conditionally.
- Plans with unresolved rules (Lucid prices, TakeProfitTrader minimum payout, Purdia payout stage) stay `UNVERIFIED`.
- Copying a strategy across accounts would need a separate correlated joint simulation, never multiplied single-account results.
