# Agency source reconciliation · Study 08

[Research note](../public/sources.pdf) · [Offline explorer](../public/index.html#sources) · [Use and attribution](RIGHTS.md) · [Input manifest](../data/agency_sources.json)

## Scope and version choices

How many published agency records can be recovered in the corresponding IBTrACS channel, with the same fields at the same time? This is a transmission and coverage check. Agency data underpin IBTrACS, so the two sides are dependent. Exact agreement cannot establish that an estimate is accurate. An unmatched row cannot establish that an agency made a mistake.

We use the [13 December 2026 IBTrACS v04r01 since1980 snapshot](../data/source.json). The 43 additional files comprise 40 HKO annual CSVs, one Météo-France CSV and two HURDAT2 files. The earlier JMA input is reused separately for the two-source check. Downloads were retrieved on 16 December 2026. These are archived editions, with different dates. We deliberately use the HURDAT2 series ending in 2024, the study's last year. We do not infer the exact version imported by NOAA.

| ID | Agency publication | IBTrACS channel | UTC years | Key |
|---|---|---|---|---|
| HKO | [Hong Kong Observatory post-analysis files](https://data.gov.hk/en-data/dataset/hk-hko-rss-tropical-cyclone-best-track-data) | HKO, flag 4 | 1985–2024 | UTC |
| REU | [Météo-France, RSMC La Réunion](https://www.data.gouv.fr/datasets/historique-des-cyclones-tropicaux-du-sud-ouest-de-locean-indien) | REUNION, flag 7 | 1987–2024 | UTC |
| ATL | [NOAA NHC Atlantic HURDAT2](https://www.nhc.noaa.gov/data/hurdat/hurdat2-1851-2024-040425.txt) | USA, flag 1, hurdat_atl | 1980–2024 | ATCF code and UTC |
| PAC | [NOAA NHC Northeast and North Central Pacific HURDAT2](https://www.nhc.noaa.gov/data/hurdat/hurdat2-nepac-1949-2024-031725.txt) | USA, flag 1, hurdat_epa | 1980–2024 | ATCF code and UTC |

All channels are selected directly by provider. There is no geographic bounding box, restriction on storm type, minimum wind, main-track filter or requirement for a second agency in this first comparison. These filters differ from the atlas. Include only O and V original reports. Exclude I even for the position sensitivity because the same population is required across fields. Missing measurements within an original report can remain. The separate cphc and jtwc channels are outside the HURDAT2 comparison. Northern and southern seasons may cross calendar years. Read timestamps from records rather than filenames. The La Réunion file begins in January 1987 and extends into 2026. We stop at the end of 2024.

## Normalisation

- Use exact UTC, retaining hours and minutes away from the standard six-hour reporting cycle. Keep all duplicates. Time shifts, distance thresholds and fuzzy name matches are not used.
- Positions use signed integer hundredths of a degree latitude and east longitude modulo 36,000. The grid sensitivity rounds to the nearest tenth with half steps away from zero at the normalized coordinate. Longitude wraps again after rounding. This diagnostic is not an adjustment to any underlying track.
- The HKO export has three title lines followed by twelve fields. Read year, month, day, UTC hour, coordinates in hundredths, minimum pressure in hPa and estimated maximum surface wind in knots. Names, storm numbers and local classifications are not keys. The code retains the English field meanings while preserving original source bytes outside the release.
- The La Réunion semicolon export uses dat, lat, lon, pression and ventmax. The latter is the ten-minute wind in knots, distinct from the gust. Empty intensity fields become missing. The producer's [field guide](https://static.data.gouv.fr/resources/historique-des-cyclones-tropicaux-du-sud-ouest-de-locean-indien/20260422-075530/donnees-expertisees-cyclones-description-champs-20260422.csv) specifies UTC, degrees, hPa and knots.
- HURDAT2 uses a storm header and counted fixes. Check storm block size, preserve hemisphere and minute, and parse the sustained wind and pressure fields. Map wind −99 and pressure −999 to missing. The Pacific file also contains one zero central pressure, CP012024 on 19 August 2024 at 06 UTC. The analysis explicitly maps this invalid pressure to missing at that key only. See [NHC format](https://www.nhc.noaa.gov/data/hurdat/hurdat2-format-atlantic.pdf). No intensity conversion is applied to any stream.
- The missing marker is −1 in the private canonical table. Exact means equality of the normalized fields, including missing codes. A matching missing code carries no evidence about a physical value. Complete-only results require both pressure and wind on both sides. No classification, name, radii or gust comparison is implied by an exact match.

## Counting and denominators

For each feed and UTC year let A and B denote the native and IBTrACS multisets. For each key k count min(A[k], B[k]) shared slots and sum across keys. Apply the same operation to the key extended by position and both intensity fields to count exact matches. Then:

- native = shared + native_only
- archive = shared + archive_only
- shared = exact + different

The percentage in the explorer is exact divided by shared, not by the entire native archive. Complete mode instead divides complete_exact by comparable. A slot is one unit of multiplicity. For HKO and REU, a shared time may contain different storms. Even when one record occurs on each side, identity is not assured. For example, two source records and one archived record at a single UTC yield one shared slot, not two candidate pairs. The field-only intersections can recover different records at the same time. Do not add their counts or treat them as joint matches.

| Feed | Native | Archive | Native only | Archive only | Shared | Exact | Exact at 0.1° | Complete exact / comparable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| HKO | 26,189 | 27,522 | 45 | 1,378 | 26,144 | 25,985 | 25,999 | 25,985 / 26,144 |
| REU | 15,966 | 15,652 | 414 | 100 | 15,552 | 1,920 | 9,599 | 1,631 / 14,531 |
| ATL | 20,960 | 20,960 | 0 | 0 | 20,960 | 20,960 | 20,960 | 20,099 / 20,099 |
| PAC | 23,924 | 23,794 | 130 | 0 | 23,794 | 23,758 | 23,758 | 18,434 / 18,470 |

A second check keeps only keys with one record on each side before comparing values. Of 9,782 such keys for REU, 7,111 differ in position. This count is sensitive to coordinate precision. At least one additional process is needed to explain the 5,953 shared slots without a full match after rounding. The data do not reveal whether publication history, missing observations, coding or another factor accounts for each difference. The denominator and key schemes differ among feeds. Do not rank agencies by these percentages.

## Two-source sensitivity in the western North Pacific

We use the [Study 07](VALIDATION.md) case design with the new common start. Require both calendar year and archive season within 1985–2024. Select main tracks, aggregate tropical nature, WP, original Tokyo and HKO positions and identical SID and UTC in IBTrACS. The locked HKO channel has only O among its eligible original positions. JMA matching uses the six normalized fields from Study 07, including grade. HKO requires one copy of the normalized UTC, position, pressure and wind tuple on each side. No intensity averaging conversion or change of time is permitted. All distances remain the original IBTrACS great-circle separations on a 6,371.0088 km sphere. For each sample take the mean over retained times in each storm and then over storms with at least one such time.

Of 23,863 clocks across 1,009 storms, 23,793 match Tokyo and 23,713 match HKO. Both match at 23,643. Seventy match HKO alone and 150 Tokyo alone. No time fails both checks. The joint screen retains 997 storms. The earlier 1980–2024 denominator is not carried forward. In particular, the 1984 Study 07 exceptions precede this HKO series.

| Windows | Archived late − early | Both matched late − early |
|---|---:|---:|
| 1985–94, 1995–2009, 2010–24 | −9.86 km | −8.47 km |
| 1986–98, 1999–2011, 2012–24 | −9.71 km | −7.93 km |

The first design retains the previous boundaries but shortens the first period. The second discards 1985 for equal durations. Windows overlap between designs. These exploratory contrasts are conditional on reported storms. They do not test a causal effect of archive choice and are not externally replicated measurements of forecast skill.

## Data dictionary

- [agency_annual.csv](../data/agency_annual.csv) has 168 feed-year rows. native, archive, shared, native_only, archive_only, exact, different and tenth_exact are as defined above. same_position, same_pressure and same_wind are separate intersections on the key and the named observed field. comparable and complete_exact use the complete subset. single counts keys with one record per side. single_exact counts exact matches on those keys. The three single field differences use position or jointly present values. single_missing_diff indicates asymmetric missingness for either intensity field. These diagnostics can overlap.
- [agency_totals.csv](../data/agency_totals.csv) sums the annual counts for each feed. start and end are inclusive UTC years.
- [dual_annual.csv](../data/dual_annual.csv) contains one row per archive season. clocks, tokyo, hko, both and neither count matched times and their source checks. storms and kept_storms count contributors before and after the joint screen. storm_sum and kept_sum sum within-storm mean separations in km, with ten decimal places for replay.
- [dual_windows.csv](../data/dual_windows.csv) sums those counters over the six windows. raw_km and kept_km divide each sum by its corresponding storm count. Display precision does not represent measurement precision.

## Verification and limitations

The Rust channels command uses the fixed NOAA schema. Python parses the agency inputs and computes multiset intersections. A separate parser reads agency columns independently and uses DuckDB INTERSECT ALL against an independent SQL selection of NOAA records. The audit also checks singleton differences, both source memberships and annual distance sums using Cartesian chords. The two implementations share the research design. They cannot detect every shared design error. Neither the pipeline nor the paper has been reviewed by the reporting agencies.

The [replay instructions](../README.md#edition-080--agency-source-comparison) distinguish offline checks from a full raw-data rebuild. Hash mismatch is a stop condition for the 43 new files. Servers can update, move or withdraw a release. Preserve private caches. For citation and use see [the register](RIGHTS.md).
