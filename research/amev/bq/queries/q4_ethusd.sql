-- AMEV-1 Q4: historical ETH/USD from the Uniswap V3 USDC/WETH 0.05% pool: last Swap log per 5-minute bucket
-- (sqrtPriceX96 decoded offline from `data`). Used to convert ETH results to USD at the time of each opportunity.
SELECT TIMESTAMP_SECONDS(300 * DIV(UNIX_SECONDS(block_timestamp), 300)) AS bucket, block_number, log_index, data
FROM `bigquery-public-data.crypto_ethereum.logs`
WHERE block_timestamp >= TIMESTAMP('{d0}') AND block_timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
  AND address = '{USDC_WETH_V3_005}' AND topics[SAFE_OFFSET(0)] = '{V3_SWAP}'
QUALIFY ROW_NUMBER() OVER (PARTITION BY TIMESTAMP_SECONDS(300 * DIV(UNIX_SECONDS(block_timestamp), 300)) ORDER BY block_number DESC, log_index DESC) = 1
