-- AMEV-1 Q3: landed REVERTED transactions (failed attempts that paid gas), aggregated per destination contract and day.
-- Joined offline to the arbitrage-contract set from Q2 (reverts emit no logs, so they are invisible to Q2).
SELECT DATE(t.block_timestamp) AS day, t.to_address, COUNT(*) AS n_reverted,
       SUM(t.receipt_gas_used) AS gas_used, SUM(CAST(t.receipt_gas_used AS BIGNUMERIC) * t.receipt_effective_gas_price) AS gas_cost_wei,
       SUM(CAST(t.receipt_gas_used AS BIGNUMERIC) * (t.receipt_effective_gas_price - b.base_fee_per_gas)) AS priority_paid_wei
FROM `bigquery-public-data.crypto_ethereum.transactions` t
JOIN `bigquery-public-data.crypto_ethereum.blocks` b
  ON b.number = t.block_number
 AND b.timestamp >= TIMESTAMP('{d0}') AND b.timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
WHERE t.block_timestamp >= TIMESTAMP('{d0}') AND t.block_timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
  AND t.receipt_status = 0 AND t.to_address IS NOT NULL
GROUP BY 1, 2
