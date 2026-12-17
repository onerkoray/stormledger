# Historical cyclone disagreement atlas

StormLedger 0.6.0 · 16 December 2026 · [Note 06](../public/atlas.pdf) · [Source register](RIGHTS.md) · [Local atlas](../public/index.html#atlas)

## Question and limits

Where do agencies disagree about the same storm at the same time? Do differences between earlier and later archive seasons remain when the reporting pair or available grid cells are held fixed? The target is disagreement within a single historical archive edition. There is no independent reference trajectory. Observational uncertainty, forecast errors, agreement between archive editions and disagreement among agencies are distinct quantities.

This exploratory analysis follows inspection of the source. The periods, comparison pair, thresholds and visual breaks were selected during development. They are not preregistered tests. No cell is a statement of local risk.

## Observation rules

Use the [locked NOAA NCEI input](../data/source.json), IBTrACS v04r01 since1980, archive seasons 1980–2024, main track, aggregate NATURE TS. This archive code marks tropical nature. There is no additional minimum sustained wind requirement. Use the supplied basin at each time. Preserve the source behind USA_AGENCY. The ten channels and first ten positions of IFLAG follow the [NCEI column guide, field 17](https://www.ncei.noaa.gov/sites/default/files/2025-09/IBTrACS_v04r01_column_documentation.pdf). See the [pressure](METHODS.md) and [wind](WIND.md) protocols.

Each input row has a unique SID and UTC. Form unordered pairs in archive channel order, without nearest-time matching, resampling, smoothing or a distance-to-land screen. Use O or V for original intensity. I permits position only. Exclude P and missing flags. Original refers to the archive flag and does not rule out estimation by the reporting agency. Rejection of unexpected units, duplicate clocks, split storm blocks and invalid positions is intentional. The extractor expects the locked file layout.

| Layer | Pair measurement | Storms | Times | Pair-times | Mean | Pooled |
|---|---|---:|---:|---:|---:|---:|
| position | Great-circle centre separation, km | 2,531 | 61,804 | 230,429 | 44.16 | 32.17 |
| pressure | Absolute central pressure difference, hPa | 2,041 | 48,542 | 167,928 | 4.16 | 4.63 |
| wind | Absolute ten-minute sustained wind difference, kt | 1,382 | 27,956 | 37,788 | 4.57 | 4.77 |
| motion | Absolute difference in 24-hour displacement lengths, km | 2,474 | 50,635 | 189,507 | 38.42 | 27.30 |

Positions use a spherical Earth of radius 6371.0088 km. Central pressures must lie in 850–1050 hPa. Reported ten-minute wind sources are Tokyo, HKO, KMA, Réunion, BoM, Nadi and Wellington. No wind conversion is used. Nonpositive codes are handled as in Note 02. Averaging metadata do not establish identical observing practice. For motion use the same storm, basin and resolved pair at t and t minus exactly 86,400 seconds. Take the difference of the two endpoint distances. Intervening reports need not exist. This metric ignores path length and direction. Neither a divergence angle nor a velocity vector can be recovered from it.

## Estimators and spatial support

For each metric, pair selection, period and spatial unit, take the mean absolute gap across valid pairs at each SID and UTC. Average these time means within that storm, then average the storm means with equal weights. This gives one vote to each represented storm, regardless of reporting frequency or duration. The pooled statistic gives one vote to each pair-time. A clock with five reports can therefore supply ten votes in the pooled estimate. SD is the sample standard deviation of the storm means, not their standard error. For a single ordered pair only, retain the signed mean of left minus right for scalar intensities and displacement lengths.

Use the shared IBTrACS LAT and LON for cell assignment. For motion use the endpoint. Longitude is reduced modulo 360. Cells are left-closed and right-open in both dimensions, with +90° assigned to the last latitude band. For example −0.1° latitude and −0.1° longitude fall in the 10° cell with south −10 and west 350. Identical spatial assignment for all pairs at a time avoids choosing one provider's position but can still be sensitive to boundaries. The location itself is a combined estimate. The equirectangular map displays 60°S to 60°N and wraps at Greenwich. All occupied cells in this edition fit that display. The 5° and 10° grids are aligned, unequal in area and aggregated separately from individual events. Land outlines do not participate in analysis.

The seven basin codes are in scope. In the matched sample WP, SI, SP, NI and EP are represented. NA and SA have no eligible pair. Blank areas indicate no eligible comparison under the selected filters, not an absence of cyclones. Missingness is selective. A storm crossing a cell or basin boundary can count in multiple summaries. World rows are computed directly. No spatial or temporal sample counts should be summed without accounting for overlap.

For each spatial unit, publish estimates only at ten or more distinct storms over at least five archive seasons. These pragmatic floors are not guarantees of precision. Counts remain visible for smaller samples. The interface can raise the storm floor to 20 or 30. With all pairs and all seasons at the default support, 103 of 151 occupied 10° cells and 265 of 487 occupied 5° cells have publishable position summaries. Colour boundaries are fixed per metric across periods. Stripes mean low support. A complete absence of observations has no tile.

## Historical comparisons

The three windows are equal blocks of archive seasons. The change map subtracts 1980–1994 from 2010–2024 using only cells also supported in 1995–2009. The middle block is a coverage condition. It does not require monotone change. The same rule applies to basin contrasts using basin-level support separately. Storms are not matched across periods.

| Position comparison | Grid | Common cells | Smaller late gap | Early mean | Middle mean | Late mean |
|---|---:|---:|---:|---:|---:|---:|
| All pairs | 10° | 56 | 56 | 66.51 | 41.48 | 30.19 |
| All pairs | 5° | 131 | 129 | 57.16 | 36.51 | 27.76 |
| Tokyo and HKO | 10° | 22 | 20 | 36.03 | 31.34 | 26.70 |
| Tokyo and HKO | 5° | 58 | 50 | 33.62 | 27.52 | 25.50 |

Here each retained cell has equal weight, including cells with different areas, track density and sample size. Means are in km. The all-pair composition can change substantially over time. These counts share storms and data sources. They are not independent binomial trials.

For a separate fixed-basin check, condition on Tokyo and HKO in WP. Mean separation changes from 36.8999 km (419 storms) to 30.3637 (354) and 26.8706 (364). The contrast of −10.0293 km compares all eligible storms in those blocks, with no cell restriction. Equal season weighting gives −9.9824 km. Omit one of the 30 endpoint seasons at a time for a range of −10.5916 to −8.8382 km. For an exploratory resampling check, draw 15 whole seasons with replacement in each endpoint block, independently. Recompute each block's sum of storm means divided by its storm count, including repeated clusters. Use Python Random(6045), late then early, 20,000 replicates, sorted ranks 500 and 19,500 (one-based). The resulting central range is −13.5981 to −6.7117 km. This assumes exchangeable seasons within each block. It cannot accommodate serial dependence or correct for changing instruments, agency methods or correlated errors.

Western North Pacific aircraft reconnaissance ended in 1987 in the historical record discussed in [section 4.2.2 of the archive review](https://www.cmpnd.org/docs/reports/85_3.pdf#page=22). [JMA records the start of operational Himawari-8 observations on 7 July 2015](https://www.data.jma.go.jp/mscweb/en/oper/report/2015/Jul_2015.pdf). Both changes lie inside comparison windows. No instrument exposure is assigned to individual records. See also [the earlier discussion](TRENDS.md). No causal inference is supported.

## Machine-readable outputs

- [CSV](../data/atlas.csv) and [Parquet](../data/atlas.parquet) contain the same 34,841 groups. The key is metric, period, pair, area, west and south. Period all means 1980–2024. Pair all averages over eligible pairs at each time. Other pairs use left~right in archive order. Area is world, a basin code, 5 or 10. Cell coordinates are the southwest grid corner in degrees and are null for regional rows. Read area as text and preserve NA as a code when reading other project tables.
- storms, seasons, times and comparisons count unique SIDs, archive seasons, SID–UTC clocks and pair-times. mean_abs, sd_storm, mean_signed and mean_pooled use the layer's unit and four decimal places. A null statistic is unavailable or withheld. A recorded zero is a value. Groups with no eligible comparisons are absent. The local browser snapshot losslessly embeds the CSV and separate land geometry.
- Browser exports include the base table, active minimum, selected view and displayed statistic. For change the base row covers all seasons. The three period-specific means and counts are appended. Read displayed for the filtered result. A higher UI threshold masks the display while preserving published base estimates. Differences in the interface use the released four-decimal values.
- [Annual sufficient statistics](../data/atlas_seasons.csv) hold the WP Tokyo–HKO sample counts and sum of within-storm time means by season. [Sensitivity estimates](../data/atlas_contrast.csv) give km for this comparison only. Use [the SQL example](../scripts/atlas.sql) for the common-cell table above.

## Replication and independent checks

See the [release instructions](../README.md#edition-060--historical-cyclone-atlas). Only reproducing derived data requires raw inputs. The Rust stage emits a local intermediate with reference positions. Keep it private to the build. The independent Python reader reopens the verified NOAA CSV, uses a cross product and dot product for spherical distances and a calendar library for 24-hour matching. It checks the time keys, locations, differences and all pressure pairs from Note 01. DuckDB then reconstructs every group from those verified comparisons with SQL. Numerical agreement is tested to the released precision. This validates implementation, not the source measurements. There has been no external peer review.
