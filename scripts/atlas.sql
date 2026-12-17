-- DuckDB, repository root. Equal-weight common cells in Note 06.
WITH matched AS (
    SELECT pair, area, west, south,
           max(mean_abs) FILTER (period='1980-1994') AS early,
           max(mean_abs) FILTER (period='1995-2009') AS middle_block,
           max(mean_abs) FILTER (period='2010-2024') AS late
    FROM 'data/atlas.parquet'
    WHERE metric='position' AND pair IN ('all','TOKYO~HKO')
      AND area IN ('5','10') AND period <> 'all'
    GROUP BY ALL
    HAVING count(mean_abs)=3
)
SELECT pair, area, count(*) AS common_cells, count(*) FILTER (late < early) AS smaller,
       round(avg(early),2) AS early_km, round(avg(middle_block),2) AS middle_km,
       round(avg(late),2) AS late_km
FROM matched GROUP BY ALL ORDER BY pair, area;
