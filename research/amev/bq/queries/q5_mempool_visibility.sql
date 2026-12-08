-- AMEV-1 Q5 (PENDING): public-mempool first-seen time for back-run "victim" transactions (prev_swap_tx from Q2).
-- Requires subscribing to the Flashbots Mempool Dumpster Analytics Hub listing, which creates a linked dataset in the
-- owner's own project ({MEMPOOL_DATASET}). Not dry-runnable until that owner-approved step. Column names to be taken
-- from the listing's schema; `hash` and `timestamp` are expected but unverified.
SELECT m.hash, MIN(m.timestamp) AS first_seen
FROM `{MEMPOOL_DATASET}` m
WHERE m.timestamp >= TIMESTAMP_SUB(TIMESTAMP('{d0}'), INTERVAL 1 DAY) AND m.timestamp < TIMESTAMP_ADD(TIMESTAMP('{d1}'), INTERVAL 1 DAY)
  AND m.hash IN UNNEST(@victim_hashes)
GROUP BY 1
