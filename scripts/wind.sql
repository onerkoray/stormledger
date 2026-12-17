-- From release root. Average ranks in each tie block are already assigned.
SELECT sample, basin, "left", "right", count(*) AS storms,
       sum(n) AS matches, corr(rank_a,rank_b) AS rho,
       median(abs(rank_a-rank_b)) AS median_rank_gap
FROM 'data/wind_ranks.parquet'
GROUP BY sample, basin, "left", "right"
ORDER BY 1,2,3,4;
