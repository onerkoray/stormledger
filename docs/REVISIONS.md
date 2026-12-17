# Historical cyclone record revisions

StormLedger 0.4.0 · 15 December 2026 · [Research note 04](../public/revisions.pdf) · [Reuse and citations](RIGHTS.md)

## Target and versions

We ask how often a reported wind or central pressure changes between two editions of the same archive, holding the storm identifier, clock, basin, season and reporting provider fixed. A second question asks whether changes in the eligible hours alter a storm's recorded extreme. Both are descriptive comparisons of published records. Neither identifies the most accurate estimate.

| Comparison | Earlier edition | Later edition | Seasons allowed |
|---|---|---|---|
| modern, primary | v04r00 ALL CSV created 28 May 2024 | v04r01 ALL CSV created 13 December 2026 | 1851–2022 |
| legacy, sensitivity | v03r09 netCDF released 30 September 2016 | v04r00 ALL CSV created 28 May 2024 | 1851–2015 |

The [NOAA product history](https://www.ncei.noaa.gov/products/international-best-track-archive) describes the v03r09 release. Dates for the ALL files are creation dates from the archive names. The date on a release is not the date of an individual edit. The middle file is shared. These are two dependent comparisons, with no information about reversions between snapshots. The primary analysis stops in 2022, the final eligible main-track season in the earlier file under this protocol. The normalizer reads through 2023 so this cutoff is inspectable. The 2016 release covers storms through 2015. Five main storm files carrying 2016 seasons fall outside its window.

The [edition lock](../data/editions.json) pins each archive, full CSV member, column dictionary where applicable and private normalized output. The earlier studies use a different [since1980 subset](../data/source.json). This study uses all main-track natures, including extra-tropical and other phases. A tropical-only field can change as classification evolves. There is no distance screen. Early coverage is uneven and underlying sources may share information. Estimates describe the available records, with no inference to the population of all storms.

## From sources to eligible reports

1. The Rust reader accepts 163 fields in v04r00 and 174 in v04r01. It checks units, names and the 14 or 15 positions of IFLAG. Retain O and V for original intensity. The first four slots are USA, Tokyo, CMA and HKO. KMA enters slot five in v04r01 only. New Delhi, La Réunion, BoM, Nadi and Wellington follow. Using a fixed index would misclassify later channels. Resolve USA using the file's actual provider. WMO composites and historical auxiliary columns are excluded. [Column definitions for v04r00](https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r00/doc/IBTrACS_v04_column_documentation.pdf) and [v04r01](https://www.ncei.noaa.gov/sites/default/files/2025-09/IBTrACS_v04r01_column_documentation.pdf).
2. Treat blanks, zero and Wellington wind −1 as unavailable. Exclude CMA's censored 17 kt wind code. Valid positive winds have a 300 kt upper check and valid pressures are 800–1100 mb, numerically hPa. Version 4 inputs fail on other out-of-range original values. An earlier Nadi field with no eligible original wind or pressure under this rule contributes no match. The [NOAA change log](https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/doc/IBTrACS_v04r01_change_log.txt) documents Nadi flag corrections and Atlantic reanalysis. Treat this as context. Individual differences may include ingestion, mapping and technical changes.
3. The legacy reader inspects 12,755 storm files, including 12,126 main tracks. It uses per-file source labels, isotime, basin, season, storm_id and the source-specific wind and pressure arrays. The source allowlist is explicit in [legacy.py](../scripts/legacy.py). Require positive values in the same numerical range and remove CMA winds mapping to the censored code. Version 3 lacks the same original-intensity flags. Retain four decimal places before harmonising to the whole-unit grid. The reader excludes 400 repeated eligible source columns in their entirety. Of the resulting 472,830 rows, 128 rows share 64 duplicate SID, UTC and provider keys. Quarantine every member of those groups. Duplicate keys in v4 are errors. No raw archive or private intermediate is distributed.
4. Match using a full outer join on SID, archive season, basin at report time, exact UTC, provider and metric. Preserve the reported season across calendar years. Resolve names only for display. Repeated names, renaming and changes in storm IDs make name-based joins unsafe. No proximity match or fuzzy rescue is applied. The v3 adapter leaves names blank. The panel uses the lexicographic maximum of available display labels, preferring the later name within matched rows. A blank label is shown as UNNAMED.
5. Each field counts independently. Wind and pressure at one time can contribute two observations. No conversion across agencies or averaging periods is imposed. In v3 use nearest whole knot or hPa with half units rounded upward. On the legacy wind comparison 16,997 raw differences disappear on this grid. The grid does not resolve changes in source conventions, which can also produce whole-unit differences.

## Accounting rules

Positive delta means later minus earlier. The rate is changed divided by matched, conditional on common eligibility. Large counts use an absolute delta of at least 5 kt or 5 hPa. For each matched report consider two illustrative indicators, wind ≥64 kt and pressure ≤950 hPa. Entered means false to true and exited means true to false. These decisions use the whole-unit grid. A provider's averaging convention matters. No official status, storm-wide reclassification or safety threshold is implied.

Let A and B be earlier and later eligible sets of times in a storm, season, basin, provider and metric group. Let C be their intersection. For each edition compute the maximum wind or minimum pressure over a given set.

- Full change equals the later extreme over B minus the earlier extreme over A.
- Common change equals the later extreme over C minus the earlier extreme over C.
- Coverage contribution equals full change minus common change. This residual combines differences in eligibility and observation opportunities. It is an accounting decomposition without a causal interpretation.

If one side is absent, full change is missing. With two nonempty but disjoint sets full change exists while common change and the coverage contribution are missing. Only a nonzero sign reversal counts as opposite direction. Four modern groups meet that criterion. For Kenanga (2018348S08093, SI, BoM, season 2019) the eligible hour counts are 49 and 12, with all 12 later hours matched. The change in maximum wind is +5 kt on shared times, the coverage contribution is −55 kt and the full change is −50 kt.

The coverage audit assigns each one-sided value to the first failed condition in the opposite eligible sample. Check for SID, then season within SID, basin within season, UTC within basin, provider at that instant and finally the field. This ordering is a diagnostic convention. Another ordering could assign a different reason. A missing ID does not establish that a storm was deleted or newly discovered. For the modern pair, 11,893 earlier-only and 49,406 later-only values are excluded from the rate.

## Results and limits

| Pair | Field | Matched | Changed | Absolute change ≥5 | Entered | Exited |
|---|---|---:|---:|---:|---:|---:|
| Modern | Wind | 363,623 | 871 | 867 | 35 | 61 |
| Modern | Pressure | 301,525 | 603 | 176 | 7 | 20 |
| Legacy | Wind | 193,114 | 12,222 | 1,594 | 57 | 130 |
| Legacy | Pressure | 132,134 | 166 | 46 | 4 | 1 |

Across both fields, 120 of 7,812 matched SIDs have at least one modern difference. Counting each SID once therefore answers a different question from the report-weighted 1,474 of 665,148. A long track, frequent reporting or many contributing agencies can increase representation. The two release pairs differ in duration, format, time coverage, source availability, precision and eligibility. Comparing their raw rates as evidence of quality improvement would be misleading. No significance test is attached to a census of eligible records. Independent external replication remains outstanding.

## Files and identifiers

| File | Content |
|---|---|
| `revision_panel.csv` and `.parquet` | 65,986 groups, including groups with zero matched reports. Key is transition, sid, season, basin, provider, metric. |
| `revision_events.csv` and `.parquet` | 13,862 changed values. Add utc to the panel key. Signed delta uses knots or hPa. Crossing is +1 for entered, −1 for exited and zero otherwise. |
| `revision_support.csv` | Counts by transition, side, metric, basin, provider and first failed match requirement. The two comparison windows overlap. |
| `editions.json` | Locked acquisition and adapter fingerprints. All accesses on 15 December 2026. |

Panel counters are old_only, new_only, matched, changed, grid_equal (unequal before rounding but equal afterwards), large, entered and exited. Net is the signed sum of matched differences, magnitude is the sum of absolute differences and largest is their maximum absolute value. Common_extreme, total_extreme and support implement the identity above. Empty numeric cells are missing. Never add quantities with mixed units. The viewer exports the panel selection before the record search and the selected group's changed UTCs separately. Bars show changed reports in time order with equal spacing. They do not encode elapsed time.

## Reproduction

Run the commands under **Archive revisions** in the [README](../README.md). The frozen panel and events are checked offline, including all changed values, crossing directions, counters, coverage accounting, missingness, the decomposition and the browser payload. DuckDB also compares every CSV and Parquet row. An independent Python calculation reads the two NOAA ALL files directly and repeats the joins, thresholds and extreme comparisons with dictionaries. For version 3 it uses the same checksum-locked normalized intermediate, so that cross-check cannot detect a shared error in the netCDF extraction. All examples are exploratory. See the [source register](RIGHTS.md) before reusing any data.

