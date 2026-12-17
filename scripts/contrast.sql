-- DuckDB, from the repository root. Check equal-SID weighting independently.
WITH common AS (
 SELECT sid, utc,
 max(abs(delta_hpa)) FILTER (WHERE "left"='TOKYO' AND "right"='HKO') AS th,
 max(abs(delta_hpa)) FILTER (WHERE "left"='TOKYO' AND "right"='CMA') AS tc,
 max(abs(delta_hpa)) FILTER (WHERE "left"='CMA' AND "right"='HKO') AS ch
 FROM 'data/pairs.parquet' WHERE basin='WP'
 GROUP BY sid,utc
), per_storm AS (
 SELECT sid, count(*) AS n, avg(th-tc) AS contrast FROM common
 WHERE th IS NOT NULL AND tc IS NOT NULL AND ch IS NOT NULL GROUP BY sid
)
SELECT count(*) AS storms, sum(n) AS matched_times, avg(contrast) AS difference_hpa
FROM per_storm;
