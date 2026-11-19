-- v2: identical to q2_candidates.sql except a block-number pruning superset on `blocks` (unpartitioned by time).
-- AMEV-1 Q2: multi-pool swap transactions (candidate atomic arbitrages / back-runs) with gas, builder payment,
-- token flows and the nearest earlier same-block swap tx sharing a pool (back-run context).
-- Window {d0} .. {d1} inclusive (UTC). Output: one row per candidate tx. Classification happens offline.
WITH
blk AS (
  SELECT number AS block_number, timestamp AS block_ts, miner AS fee_recipient, base_fee_per_gas
  FROM `bigquery-public-data.crypto_ethereum.blocks`
  WHERE timestamp >= TIMESTAMP('{d0}') AND timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
    AND number BETWEEN {bn0} AND {bn1}   -- pruning superset only; the timestamp filter defines the window exactly
),
swaps AS (
  SELECT transaction_hash, block_number, transaction_index, log_index, address, topics[SAFE_OFFSET(0)] AS topic0,
         IF(topics[SAFE_OFFSET(0)] IN ('{V4_SWAP}', '{BAL_SWAP}'), CONCAT(address, ':', topics[SAFE_OFFSET(1)]), address) AS pool_key
  FROM `bigquery-public-data.crypto_ethereum.logs`
  WHERE block_timestamp >= TIMESTAMP('{d0}') AND block_timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
    AND topics[SAFE_OFFSET(0)] IN ('{V2_SWAP}', '{V3_SWAP}', '{V4_SWAP}', '{CRV_EX}', '{CRV_EXU}', '{CRV2_EX}', '{CRV3_EX}', '{BAL_SWAP}')
),
per_tx AS (
  SELECT transaction_hash, ANY_VALUE(block_number) AS block_number, ANY_VALUE(transaction_index) AS transaction_index,
         COUNT(*) AS n_swaps, COUNT(DISTINCT pool_key) AS n_pools, ARRAY_AGG(DISTINCT pool_key) AS pools,
         ARRAY_AGG(STRUCT(log_index, address, topic0) ORDER BY log_index) AS swap_logs
  FROM swaps GROUP BY transaction_hash
),
cand AS (SELECT * FROM per_tx WHERE n_pools >= 2),
prev AS (
  SELECT c.transaction_hash,
         ARRAY_AGG(STRUCT(p.transaction_hash AS prev_tx, p.transaction_index AS prev_index) ORDER BY p.transaction_index DESC LIMIT 1)[SAFE_OFFSET(0)] AS prev_swap
  FROM cand c JOIN per_tx p ON p.block_number = c.block_number AND p.transaction_index < c.transaction_index
  WHERE EXISTS (SELECT 1 FROM UNNEST(c.pools) cp JOIN UNNEST(p.pools) pp ON cp = pp)
  GROUP BY c.transaction_hash
),
tx AS (
  SELECT `hash` AS transaction_hash, from_address, to_address, receipt_status, receipt_gas_used, receipt_effective_gas_price,
         max_priority_fee_per_gas, transaction_type, value
  FROM `bigquery-public-data.crypto_ethereum.transactions`
  WHERE block_timestamp >= TIMESTAMP('{d0}') AND block_timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
),
cb AS (
  SELECT t.transaction_hash, SUM(t.value) AS coinbase_wei
  FROM `bigquery-public-data.crypto_ethereum.traces` t
  JOIN blk b ON b.block_number = t.block_number AND t.to_address = b.fee_recipient
  WHERE t.block_timestamp >= TIMESTAMP('{d0}') AND t.block_timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
    AND t.trace_type = 'call' AND t.status = 1 AND t.value > 0
    AND t.transaction_hash IN (SELECT transaction_hash FROM cand)
  GROUP BY 1
),
xfer AS (
  SELECT transaction_hash,
         ARRAY_AGG(STRUCT(log_index, address AS token, topics[SAFE_OFFSET(0)] AS topic0, topics[SAFE_OFFSET(1)] AS t1,
                          topics[SAFE_OFFSET(2)] AS t2, data AS amount_hex) ORDER BY log_index) AS transfers
  FROM `bigquery-public-data.crypto_ethereum.logs`
  WHERE block_timestamp >= TIMESTAMP('{d0}') AND block_timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
    AND topics[SAFE_OFFSET(0)] IN ('{TRANSFER}', '{WETH_DEP}', '{WETH_WD}')
    AND transaction_hash IN (SELECT transaction_hash FROM cand)
  GROUP BY 1
)
SELECT c.transaction_hash, c.block_number, b.block_ts, c.transaction_index, t.from_address, t.to_address, t.receipt_status,
       t.receipt_gas_used, t.receipt_effective_gas_price, b.base_fee_per_gas, b.fee_recipient, t.max_priority_fee_per_gas,
       t.transaction_type, t.value, c.n_swaps, c.n_pools, c.pools, c.swap_logs, x.transfers,
       IFNULL(cb.coinbase_wei, 0) AS coinbase_wei,
       p.prev_swap.prev_tx AS prev_swap_tx, p.prev_swap.prev_index AS prev_swap_index, tp.from_address AS prev_swap_from
FROM cand c
JOIN blk b ON b.block_number = c.block_number
LEFT JOIN tx t ON t.transaction_hash = c.transaction_hash
LEFT JOIN cb ON cb.transaction_hash = c.transaction_hash
LEFT JOIN xfer x ON x.transaction_hash = c.transaction_hash
LEFT JOIN prev p ON p.transaction_hash = c.transaction_hash
LEFT JOIN tx tp ON tp.transaction_hash = p.prev_swap.prev_tx
