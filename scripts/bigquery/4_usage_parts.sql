-- Google cluster trace 2019, cell a — export of the usage table in 8 parts (cheap: reads only ceem.usage_2019).
-- The console download stops at roughly 128,000 rows, so the ~600,000 usage rows are saved as 8 smaller files.
-- Run 8 times, changing the 0 in the WHERE line to 1, 2, ..., 7, and save each result as usage_2019_part<k>.csv.
-- total_rows lets the Python loader check that every part arrived complete.

SELECT
  collection_id,
  instance_index,
  start_time,
  end_time,
  cpu_rate,
  (SELECT COUNT(*) FROM ceem.usage_2019) AS total_rows
FROM ceem.usage_2019
WHERE MOD(collection_id, 8) = 0
ORDER BY collection_id, instance_index, start_time;
