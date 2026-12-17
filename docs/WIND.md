# Wind comparison protocol 02

StormLedger 0.2.0 · 15 December 2026 · [Research note 02](../public/wind.pdf) · [Attribution](RIGHTS.md)

## Question and population

How much does the ordering of historical storm peaks vary between archives? How much can a change of wind averaging convention affect a fixed numerical threshold? The unit for both questions is a storm in a given basin, source pair and distance sample. Each source uses its own maximum over **exactly the same eligible times**. There is no pressure requirement.

We read the same [pinned input](../data/source.json) as the [pressure study](METHODS.md). Seasons 1980 through 2024, TRACK_TYPE main and aggregate NATURE TS supply 227,916 storm times. The wind subset has 59,288 times with two or more usable wind reports across 2,504 storm identifiers. The all-distance subset has 211,501 unordered source-pair comparisons. A time with k reports contributes k(k−1)/2 dependent comparisons. Do not sum storm counts across pairs.

| Basin at report time | Matched pair times, all distances |
|---|---:|
| Western North Pacific | 174,421 |
| South Indian | 18,329 |
| South Pacific | 15,770 |
| North Indian | 2,649 |
| Eastern North Pacific | 332 |
| North Atlantic | 0 |
| South Atlantic | 0 |

The screen for a ranked group is at least 30 distinct SIDs. All-distance groups qualifying for ranks cover four basins. No eastern North Pacific pair reaches 30 storms. A missing pair shows lack of overlap under this selection. Neither a zero error nor an absence of storms can be inferred.

## Inputs and periods

IFLAG positions 1–10 map to the following fields. Use O or V, as both indicate original position and intensity. Ignore P, I and missing reports. Match on SID and ISO_TIME within a row. Preserve USA_AGENCY as the resolved first source. Exclude WMO_WIND to avoid pairing a composite with its contributors. Require a positive wind at most 300 kt. Ignore Wellington −1 and blank values. Treat CMA 17 kt as censored because the field documentation uses it to represent a range below 10 m/s. The parser rejects other negative values. See the [NOAA column dictionary](https://www.ncei.noaa.gov/sites/default/files/2025-09/IBTrACS_v04r01_column_documentation.pdf).

| Column prefix | Nominal mean | Comparison rule |
|---|---:|---|
| USA | 1 min | Rank only at all distances. Conversion scenarios only against a 10-minute series and only in screened subsets. |
| TOKYO | 10 min | Reported scale against another 10-minute series |
| CMA | 2 min | Rank only |
| HKO | 10 min | Reported scale against another 10-minute series |
| KMA | 10 min | Reported scale against another 10-minute series |
| NEWDELHI | 3 min | Rank only |
| REUNION, BOM, NADI, WELLINGTON | 10 min | Reported scale against another 10-minute series |

These are nominal field definitions, not evidence for unchanging historical practices. Do not infer that equal averaging periods guarantee equal estimation methods. Source agencies may use shared evidence. The archive's distance variable describes its centre estimate, rather than each agency's specific wind exposure. The three samples overlap.

- **all** retains every eligible time.
- **d100** requires DIST2LAND ≥ 100 km.
- **d200** requires DIST2LAND ≥ 200 km.

The thresholds are study choices, not official exposure categories. Short records, including one matched time, remain eligible. For each storm define A and B as the two maxima on the shared set of times in that sample. A and B need not be contemporaneous. The first time of each maximum defines the signed lag (second minus first). All times use UTC. An offshore subset may remove a lifetime peak. Cross-basin storms enter the basin of each observation.

## Rank statistics

Sort highest wind first. Give each tie the average of its occupied ranks. Spearman’s ρ is the ordinary correlation between these rank vectors. For Kendall’s τ-b, let C and D count concordant and discordant storm pairs, and let U and V count storm pairs untied in each source. Divide C − D by √(UV). A constant series would make this undefined. The generator stops if it encounters one in an eligible group. The median absolute rank gap uses rank positions, so compare it only with the group size in view.

For the top ten, assign 1 to storms above the boundary and 0 below it. If m tied storms share r remaining places, assign r/m to each. Fractional overlap is Σ min(weight A, weight B) / 10. It is neither a literal count of common names nor an expected value under random tie breaking.

We also compute the smallest and largest possible number of shared storms in two strict lists of ten. A weight of 0 forces exclusion, 1 forces inclusion and a fractional weight permits either. Process storms one by one. For each pair of list sizes keep the smallest and largest accumulated intersections. Increment both sizes according to the selections and add 1 to the intersection only if both select the storm. Discard sizes above ten. The cell (10,10) gives sharp bounds. Retaining extrema is sufficient because subsequent feasible selections depend only on the remaining slots. The test suite compares this algorithm to exhaustive enumeration of small tied lists.

## Wind gaps and uncertainty

For equal ten-minute periods use c = 1. In eligible one-minute versus ten-minute groups, multiply A by c = 0.93 (sea scenario) and c = 0.88 (historical sensitivity). B remains on its reported scale. These choices follow the discussion of storm-wide maxima in Harper, Kepert & Ginger (2010), Appendix E. A constant positive factor preserves order and ties, so the two scenarios share the same rank vectors. Different distance screens can change ranks.

D = cA − B is a signed discrepancy. The mean is descriptive and cannot separate agency bias from systematic differences in procedures, coverage and definitions. MAE is mean |D|. Compute the 64 kt screen using integer hundredths of a knot, including equality. This cutoff is illustrative. It is not an operational category assignment.

We sample whole storm differences with replacement 999 times within each cell, restarting a fixed random seed 20261215 after sorting by SID. Report ordered means 25 and 975 as percentile endpoints. The interval is conditional on observed storms, the chosen factor and exchangeability within the cell. It cannot capture dependence by season, shared methods, changing instruments, unobserved storms or uncertainty in the factor. Neither scenarios nor distance screens provide independent replications. We report no significance tests or claims of causal effects.

## Derived files

| File | Contents |
|---|---|
| [wind_scope.csv](../data/wind_scope.csv) | 156 nonempty sample, basin and source combinations, including those below 30 storms. left_min and right_min are periods in minutes. matches counts storm times. |
| [wind_ranks.csv](../data/wind_ranks.csv) and [Parquet](../data/wind_ranks.parquet) | 28,914 storm memberships across overlapping eligible groups. n counts shared times. rank_a and rank_b are descending midranks. lag_hours measures elapsed time from first left peak to first right peak. |
| [wind_estimates.csv](../data/wind_estimates.csv) | 76 group and scenario rows. top10_overlap is a fraction. min_shared10 and max_shared10 are integer bounds. The last six fields describe signed gap, interval, absolute gap and the two directional threshold counts. Empty cells indicate no common scale. |

The browser loads an encoded copy of these CSVs locally. Search does not rerank storms. Ranks CSV exports the complete selected group. No wind time series or table of native peak speeds is included in the distribution. Keep the local Rust output out of version control.

## Audit

- The Rust engine builds matched peak cells. The Python raw audit independently enumerates eligible reports, checks peak values and their earliest timestamps, uses SciPy for ranks and correlations, and compares threshold counts using rational arithmetic.
- Offline checks reconstruct the rank diagnostics from the distributed ranks. The independent DuckDB query verifies group sizes, Spearman coefficients and median rank gaps on Parquet. The Parquet and CSV multisets must agree in both directions.
- See the [README](../README.md) for commands. Digests in SHA256SUMS verify file integrity, not statistical validity or authorship. The paper is exploratory and has not been externally peer-reviewed.
