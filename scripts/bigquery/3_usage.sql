-- Google cluster trace 2019, cell a — step 3 of 3 (the only large scan of instance_usage; reads 5 columns).
-- 5-minute mean CPU usage of the step-2 tasks over their lifetime; the Python loader aggregates it to the simulator's
-- 300 s grid exactly as for 2011 (A-05). Save the result as BigQuery table ceem.usage_2019 (README step 5), not as CSV.
-- Never add cpu_usage_distribution / tail_cpu_usage_distribution or `*`: those array columns dominate the table size.

SELECT
  t.collection_id,
  t.instance_index,
  u.start_time,
  u.end_time,
  u.average_usage.cpus AS cpu_rate
FROM `google.com:google-cluster-data`.clusterdata_2019_a.instance_usage AS u
JOIN ceem.tasks_2019 AS t
  ON u.collection_id = t.collection_id AND u.instance_index = t.instance_index
WHERE u.start_time < t.fin_time
  AND u.end_time > t.sched_time
ORDER BY t.collection_id, t.instance_index, u.start_time;
