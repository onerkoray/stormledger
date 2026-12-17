-- Both inputs are normalized, with one value per provider, metric and exact clock.
CREATE OR REPLACE TEMP TABLE diff AS
WITH aligned AS (
 SELECT coalesce(l.sid,r.sid) sid, coalesce(l.season,r.season) season,
 coalesce(l.basin,r.basin) basin, coalesce(l.utc,r.utc) utc,
 coalesce(l.provider,r.provider) provider, coalesce(l.metric,r.metric) metric,
 coalesce(r.name,l.name) storm, l.v AS raw_old,r.v AS raw_new,
 cast(round(l.v) as integer) AS a, cast(round(r.v) as integer) AS b
 FROM earlier l FULL OUTER JOIN later r USING(sid,season,basin,utc,provider,metric)
)
SELECT *, b-a AS delta,
 CASE WHEN a IS NULL OR b IS NULL THEN NULL
      WHEN metric='wind' THEN (b>=64)::int-(a>=64)::int
      ELSE (b<=950)::int-(a<=950)::int END AS crossing
FROM aligned;

CREATE OR REPLACE TEMP TABLE panel AS
WITH grouped AS (
 SELECT sid,season,basin,provider,metric,max(storm) AS name,
 count(*) FILTER (a IS NOT NULL AND b IS NULL) AS old_only,
 count(*) FILTER (a IS NULL AND b IS NOT NULL) AS new_only,
 count(delta) AS matched,
 count(*) FILTER (delta<>0) AS changed,
 count(*) FILTER (delta=0 AND raw_old<>raw_new) AS grid_equal,
 count(*) FILTER (abs(delta)>=5) AS large,
 count(*) FILTER (crossing=1) AS entered,
 count(*) FILTER (crossing=-1) AS exited,
 sum(delta) AS net, sum(abs(delta)) AS magnitude, max(abs(delta)) AS largest,
 CASE WHEN metric='wind' THEN
  max(b) FILTER (delta IS NOT NULL) - max(a) FILTER (delta IS NOT NULL)
 ELSE min(b) FILTER (delta IS NOT NULL) - min(a) FILTER (delta IS NOT NULL)
 END AS common_extreme,
 CASE WHEN metric='wind' THEN max(b)-max(a) ELSE min(b)-min(a) END AS total_extreme
 FROM diff GROUP BY sid,season,basin,provider,metric
)
SELECT *,total_extreme-common_extreme AS support FROM grouped;
