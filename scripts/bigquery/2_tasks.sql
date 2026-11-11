-- Google cluster trace 2019, cell a — step 2 of 3 (cheap: reads only the step-1 table).
-- Eligible tasks, in a seeded pseudo-random order per window (FARM_FINGERPRINT with seed 42 replaces the 2011 numpy
-- permutation); keeps the first 1,650 per window = 1,500 (pool_tasks_per_window) + 10 % reserve for tasks without usage.
-- The last statement prints the selection funnel (save it as funnel_2019.csv).

CREATE OR REPLACE TABLE ceem.tasks_2019 AS
SELECT * EXCEPT (n_sched, n_fin, n_bad, stage)
FROM (
  SELECT *,
    ROW_NUMBER() OVER (PARTITION BY win ORDER BY FARM_FINGERPRINT(FORMAT('42-%d-%d', collection_id, instance_index))) - 1 AS perm
  FROM ceem.window_instances_2019
  WHERE stage = 5
)
WHERE perm < 1650;

SELECT
  COUNT(*) AS scheduled_in_windows,
  COUNTIF(stage >= 1) AS single_schedule_no_evict_fail_kill_lost,
  COUNTIF(stage >= 2) AS finished_inside_trace,
  COUNTIF(stage >= 3) AS duration_filter,
  COUNTIF(stage >= 4) AS requests_present,
  COUNTIF(stage >= 5) AS fits_vm_catalog,
  (SELECT COUNT(*) FROM ceem.tasks_2019) AS pool_candidates,
  (SELECT MIN(n) FROM (SELECT COUNT(*) AS n FROM ceem.tasks_2019 GROUP BY win)) AS min_pool_per_window,
  (SELECT COUNT(DISTINCT win) FROM ceem.tasks_2019) AS windows
FROM ceem.window_instances_2019;
