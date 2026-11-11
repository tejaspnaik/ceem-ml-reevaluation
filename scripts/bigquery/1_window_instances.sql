-- Google cluster trace 2019, cell a — step 1 of 3 (the only large scan of instance_events).
-- One row per job task whose first SCHEDULE falls inside one of the replication's 50 one-hour arrival windows
-- (40 RLS/LSTM training windows at axis hours 6 + 12k, 10 test windows at 558 + 12k; A-41, A-42).
--
-- Time axis (A-64): axis hour 0 = 2019-05-02 03:00 UTC. Trace time t is in microseconds since 600 s before the trace
-- start (2019-05-01 00:00 US/Pacific = 07:00 UTC), so axis hour h starts at t = 600e6 + (20 + h) * 3600e6
-- = 72,600,000,000 + h * 3,600,000,000.
-- Event types (2019 schema): 3 SCHEDULE, 4 EVICT, 5 FAIL, 6 FINISH, 7 KILL, 8 LOST. Sentinel 2^63 - 1 = after trace end.
-- `stage` = how many of the 2011 selection filters (A-03, A-04, A-28) the task passes, in the 2011 order; 5 = eligible.

CREATE OR REPLACE TABLE ceem.window_instances_2019 AS
SELECT
  DIV(sched_time - 72600000000, 3600000000) AS win,
  *,
  CASE
    WHEN NOT (n_sched = 1 AND n_bad = 0) THEN 0                              -- one SCHEDULE, never EVICT/FAIL/KILL/LOST
    WHEN NOT (n_fin = 1 AND fin_time < 9223372036854775807) THEN 1           -- one FINISH, inside the trace
    WHEN fin_time - sched_time NOT BETWEEN 300000000 AND 21600000000 THEN 2  -- duration 300 s .. 6 h
    WHEN cpu_req IS NULL OR mem_req IS NULL THEN 3                           -- CPU and memory request present
    WHEN cpu_req > 0.5 OR mem_req > 0.25 THEN 4                              -- fits 8 vCPU / 16 GB at 16 cores / 64 GB = 1.0
    ELSE 5
  END AS stage
FROM (
  SELECT
    collection_id,
    instance_index,
    COUNTIF(type = 3) AS n_sched,
    COUNTIF(type = 6) AS n_fin,
    COUNTIF(type IN (4, 5, 7, 8)) AS n_bad,
    MIN(IF(type = 3, time, NULL)) AS sched_time,
    MAX(IF(type = 6, time, NULL)) AS fin_time,
    -- last non-null value, as the 2011 pipeline does
    ARRAY_AGG(resource_request.cpus IGNORE NULLS ORDER BY time DESC LIMIT 1)[SAFE_OFFSET(0)] AS cpu_req,
    ARRAY_AGG(resource_request.memory IGNORE NULLS ORDER BY time DESC LIMIT 1)[SAFE_OFFSET(0)] AS mem_req,
    ARRAY_AGG(priority IGNORE NULLS ORDER BY time DESC LIMIT 1)[SAFE_OFFSET(0)] AS priority,
    ARRAY_AGG(scheduling_class IGNORE NULLS ORDER BY time DESC LIMIT 1)[SAFE_OFFSET(0)] AS sched_class
  FROM `google.com:google-cluster-data`.clusterdata_2019_a.instance_events
  WHERE collection_type = 0                                  -- tasks of jobs, not alloc-set instances
    AND IFNULL(alloc_collection_id, 0) = 0                   -- not running inside an alloc set (own request = own VM)
  GROUP BY collection_id, instance_index
)
WHERE sched_time >= 72600000000
  AND DIV(sched_time - 72600000000, 3600000000)
      IN UNNEST(ARRAY_CONCAT(GENERATE_ARRAY(6, 474, 12), GENERATE_ARRAY(558, 666, 12)));
