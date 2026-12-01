# Google 2019 per-task data via BigQuery (instead of downloading ~300 GB)

The pipeline only needs 50 one-hour arrival windows × ~1,650 tasks and their 5-minute CPU usage, so the selection is done
inside BigQuery and only that slice (tens of MB) is downloaded. Same rules as the 2011 trace (A-03 … A-05, A-41, A-42),
mapped onto the 2019 timeline as in A-64. Runs in the free BigQuery sandbox (1 TB of query processing per month).

BigQuery bills the full size of every **column referenced**, whatever the `WHERE` clause says, so check the estimate
before each large query (console, top right: "This query will process … when run"; the check itself is free).

## Steps (console.cloud.google.com/bigquery)

0. **Dataset.** In your project create a dataset `ceem`, location **US** (multi-region, same as the public trace).

1. **Check column names and types** (≈ 10 MB billed):

   ```sql
   SELECT table_name, column_name, data_type
   FROM `google.com:google-cluster-data`.clusterdata_2019_a.INFORMATION_SCHEMA.COLUMNS
   WHERE table_name IN ('instance_events', 'instance_usage');
   ```

   Expected: `instance_events` has `time`, `type`, `collection_id`, `instance_index`, `collection_type`,
   `alloc_collection_id`, `priority`, `scheduling_class` (all INT64) and `resource_request` (STRUCT with `cpus`,
   `memory`); `instance_usage` has `start_time`, `end_time`, `collection_id`, `instance_index` (INT64) and
   `average_usage` (STRUCT with `cpus`). If `type` is a STRING or a name differs, stop and send the output.

2. **`1_window_instances.sql`**: paste, read the estimate (scans 10 columns of `instance_events`), run.

3. **`2_tasks.sql`**: run (cheap). The last result is one row: *Save results → CSV* → `funnel_2019.csv`.
   `min_pool_per_window` should be ≥ 1,650; if it is lower, send the row.

4. **Export the tasks** (cheap), *Save results → CSV (Google Drive)* → `tasks_2019.csv`:

   ```sql
   SELECT win, collection_id, instance_index, sched_time, fin_time, cpu_req, mem_req, priority, sched_class, perm
   FROM ceem.tasks_2019
   ORDER BY win, perm;
   ```

5. **`3_usage.sql`**: read the estimate (5 columns of `instance_usage`, the largest scan; must fit in what is left of
   the month's 1 TB), run, then *Save results → BigQuery table* → dataset `ceem`, table `usage_2019`. Do not download
   it directly: the console stops at about 128,000 rows. (Re-running the unchanged query within 24 h is served from
   the cache: *Job information* shows 0 B billed.)

6. **`4_usage_parts.sql`**: run 8 times with `MOD(collection_id, 8) = 0`, `1`, …, `7`; save each result
   (*Save results → CSV (local file)*) as `usage_2019_part0.csv` … `usage_2019_part7.csv`. Each part is ~75,000 rows and
   reads only the small `ceem.usage_2019` table.

7. Put `funnel_2019.csv`, `tasks_2019.csv` and the 8 `usage_2019_part*.csv` files in `data/raw/google2019/`, then run
   `.\scripts\run_google2019.ps1`. The loader stops with an error if any part is missing, cut off or saved twice.

If the sandbox refuses `CREATE OR REPLACE TABLE`, run the `SELECT` part of that statement alone and use
*Save results → BigQuery table* with the same table name.

## Extra test windows (20-window study, A-83)

Ten more test windows halfway between the existing ones (axis hours 564, 576, …, 672) so that the deadline-miss and
per-VM results rest on 20 windows instead of 10. Only the new windows are exported; the existing files stay as they are,
and since tasks are sampled per window (`FARM_FINGERPRINT` here, `default_rng([42, window])` in the loader) the old
10 windows come out unchanged (checked by `paper/followup.py --study windows20`). Same costs as the first export:
step 1 and step 5 are the large scans, so run them in a month with enough of the 1 TB left.

1. `1_window_instances.sql` with its last line replaced by
   `IN UNNEST(GENERATE_ARRAY(564, 672, 12));` — run.
2. `2_tasks.sql` — run unchanged; `min_pool_per_window` should be ≥ 1,650 (the funnel row need not be saved).
3. Step 4's task export, saved as **`tasks_2019_extra.csv`**.
4. `3_usage.sql` — run unchanged, *Save results → BigQuery table* `ceem.usage_2019` (replaces the old table; the
   downloaded files are the record).
5. `4_usage_parts.sql` with `MOD(collection_id, 2) = 0` and then `= 1` (about 60,000 rows each), saved as
   **`usage_2019_part8.csv`** and **`usage_2019_part9.csv`**.
6. Put the three files in `data/raw/google2019_extra/` and run `python paper/followup.py --study windows20`, then
   `python paper/followup.py --study report`.

## Choices made in the SQL (to be registered with the loader)

* Time: trace µs = 600 s before 2019-05-01 07:00 UTC (Google's documented convention); axis hour h starts at
  72,600,000,000 + h · 3,600,000,000.
* Only tasks of jobs (`collection_type = 0`) not running inside an alloc set, so every task has its own request.
* Requests, priority and scheduling class: last non-null value per task, as for 2011.
* Per-window order: `FARM_FINGERPRINT('42-<collection_id>-<instance_index>')` instead of the 2011 numpy permutation.
* VM catalog limit applied in SQL (CPU ≤ 0.5, memory ≤ 0.25, i.e. 8 vCPU / 16 GB at the A-04 scale), before
  sampling, as in 2011.
