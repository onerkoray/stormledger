# La Réunion and the wind record · Study 09

[Explorer](../public/index.html#reunion) · [Research note](../public/reunion.pdf) · [Baseline protocol](AGENCIES.md) · [Source conditions](RIGHTS.md)

## Question and status

Why can so few published records from the southwest Indian Ocean be recovered at original precision in the corresponding IBTrACS channel? We describe two observable features, position precision and the direction of wind differences. This is an exploratory follow-up to Study 08. The agency was selected because it showed striking disagreement. We examined early pairs before choosing the historical sensitivity. No split was preregistered, no year was held out for confirmation and no correction is applied.

### Source contract

- [Météo-France, RSMC La Réunion](https://www.data.gouv.fr/datasets/historique-des-cyclones-tropicaux-du-sud-ouest-de-locean-indien). CSV updated 31 August 2026, retrieved 16 December 2026. Use the REU entry only in [agency_sources.json](../data/agency_sources.json). The units and fields follow [Study 08](AGENCIES.md#normalisation). Use maximum ten-minute wind, never gust.
- [Gahtan et al. (2024), NOAA NCEI IBTrACS v04r01](https://doi.org/10.25921/82ty-9e16), since1980 CSV snapshot dated 13 December 2026, accessed 15 December. Use the file and checksum in [source.json](../data/source.json). The pressure study's main-track and tropical-nature filters in that manifest do **not** apply here. Use ISO_TIME and REUNION_LAT, REUNION_LON, REUNION_PRES and REUNION_WIND. Retain O and V at one-based position seven of IFLAG, all track roles and all storm types. [Knapp et al. (2010)](https://doi.org/10.1175/2009BAMS2755.1) describe the integrated archive.
- Use UTC calendar years 1987–2024 inclusive. Both sources contribute to the same record lineage. This is a check of two publications and their transformations. Neither is ground truth. Neither source establishes the exact edition used at ingestion. The direct file contains later dates that are outside this analysis.

## 1. Exact-time comparison

At time t, let a and b be record counts. Pair exactly min(a,b) records without replacement. Distinct storms can occur simultaneously. No name, distance, interpolation, date offset or nearest-neighbour rule is used. Across 15,966 native and 15,652 archive records, this yields 15,552 slots. The 414 excess native and 100 excess archive rows are outside the comparison. Counts use the same UTC population before and after rounding.

Coordinates are exact signed hundredths with east longitude modulo 36,000. Compare both coordinates jointly. In the main sensitivity round to tenths, ties away from zero, with longitude wrapped again. Repeat using nearest even on both sides. Intensity is stored at reported integer resolution in hPa and knots. A common missing code can match. One missing and one reported value cannot.

For a subset S of fields, group each side by the tuple of selected values. Write aᵢ and bᵢ for counts of tuple i at this time. The maximum possible agreements are U(S) = Σᵢ min(aᵢ,bᵢ). The minimum is L(S) = max(0, maxᵢ(aᵢ + bᵢ) − max(a,b)). Sum each bound over times. To see the lower bound, pad the smaller side with dummy records that never agree. In a matching that avoids agreement, any set of two or more distinct tuple types can use the whole opposite side. Only a single type can have too few unlike partners. Its deficit forces that many equal pairs, and no two types can both have positive deficits. The tests enumerate all injections for bags of up to four items drawn from three types.

These sharp bounds allow implausible physical pairings. They quantify ambiguity under the time-only rule. At original precision 1,920 slots can agree. On the common grid the bounds are 6,159 to 9,599. The upper bound gains 7,679. Because optimal assignments may change, that gain does not identify particular corrected records. Under ties to even the upper bound is 8,782.

## 2. Allocating the remaining loss

Use the upper counts on the rounded grid for all eight subsets. Start with no fields, then add position C, pressure P and wind W in each of the six orders. Each field receives U(before) − U(after) slot equivalents when added to the sequence. Average the six marginal losses per field. This is a Shapley allocation of the loss function, following the order-averaging principle in [Shorrocks (2013)](https://doi.org/10.1007/s10888-011-9214-z). The optimization is repeated at each step. There is no single assignment assumed to attain all subset maxima.

| Field | Sum over orders | Mean slot equivalents | Residual share |
|---|---:|---:|---:|
| Position | 6,461 | 1,076.83 | 18.1% |
| Pressure | 6,695 | 1,115.83 | 18.7% |
| Wind | 22,562 | 3,760.33 | 63.2% |

The integer sums total 35,718, exactly 6 × 5,953. The percentages use the unrounded fractions and are undefined when the residual is zero. The split is descriptive. It includes availability differences in the intensity fields and cannot assign responsibility to an agency.

For the 9,782 unique times with one observation per side, we also tabulate disjoint combinations of differences. On the rounded grid 6,159 pairs agree, including 5,887 of the 9,277 complete pairs. A mismatch in availability affects 151 pairs. Wind alone differs numerically at 1,541 times, allowing missing pressure on both sides. One row per side removes competition for a partner but leaves storm identity uncertain.

## 3. Historical contrast

The [Velden et al. (2006) supplement](https://doi.org/10.1175/BAMS-87-9-Velden), regional discussion of RSMC La Réunion, describes a change in wind factors from 0.80 to 0.88 starting in the 1999–2000 cyclone season. We use their ratio as a candidate mechanism. We separate both transition calendar years because seasons straddle January. The earlier and later windows are 1987–1998 and 2001–2024. These are calendar windows, not exact dates of an archive procedure.

For each single-record time with both winds reported, compare the native wind A with factors f = 1.00 and 1.10 applied to the archive wind B. Compute G(f) = Σ |A − fB| / n in knots. Keep exact integer tenths internally. Do not round predicted winds. Report G(1.10) − G(1.00), where negative means closer. Pool records, never annual means. The screened series additionally requires matching rounded position and equal, nonmissing pressure. Its use of other fields selects a different population. Also show all paired winds. Recalculate both series omitting one calendar year at a time within each window. These ranges describe single-year influence. They are not confidence intervals. Repeated times within storms are dependent.

In the early screened sample, 1,252 of 1,282 pairs fall within one knot under scaling, compared with 11 without it. The later screened sample gives 40 of 5,778 under scaling and 5,722 without it. This descriptive tolerance is a secondary diagnostic. Average absolute differences use no tolerance. The transition window includes only two years and the screened effect changes sign with the omitted year. Later years are not a basis for automatic harmonization. Version histories, intermediate source files and consistent event identifiers would be needed to test a processing explanation more directly.

## 4. Machine-readable outputs

All five CSVs are UTF-8. Counts are integers unless specified. The year key is UTC. Annual records are ordered from 1987 to 2024. The catalogue supplies column names, file hashes and input manifests.

| File | Grain and meaning |
|---|---|
| [reunion_subsets.csv](../data/reunion_subsets.csv) | Year × mask, 304 rows. Bits 1, 2 and 4 **include** position, pressure and wind respectively. Zero selects only UTC. Lower and upper are attainable match counts. |
| [reunion_patterns.csv](../data/reunion_patterns.csv) | Year × mask, 608 rows including zeros. Bits 1, 2 and 4 are **differences** in rounded position, pressure and wind. Numeric intensity comparisons require both values. Bit 8 indicates differing availability of either intensity. Zero is agreement. Slots are singleton counts. |
| [reunion_sensitivity.csv](../data/reunion_sensitivity.csv) | Annual sufficient statistics for tie and wind comparisons, 38 rows. |
| [reunion_results.csv](../data/reunion_results.csv) | 38 annual rows plus the pooled All row. Exclude All when aggregating. Includes the sensitivity fields. |
| [reunion_windows.csv](../data/reunion_windows.csv) | Three time windows × two samples. Inclusive start and end, screen or any, n, gaps at both factors, signed change, minimum and maximum changes when deleting one year. Values in knots to six decimals. |

- `shared` counts available slots. `exact` and `rounded` are the original and rounded maxima. `recovered` is their difference. `residual` is shared minus rounded. `lower` is the minimum rounded agreement. Divide `*_sixths` by six to obtain mean contributions.
- `single` counts one-to-one times. `single_raw` and `single_grid` count agreements at each precision. `single_complete` counts those with all fields and `complete_grid` those complete and agreeing on the grid. `ties` counts singleton times with at least one half step. `even_grid` uses **all** slots with ties to even.
- `wind_lower`, `wind_same` and `wind_higher` compare native with archive wind among screened pairs. Their sum is the screened denominator. `abs_100` and `abs_110` sum absolute gaps in tenths of a knot. `closer_110` and `equal_110` count reduced and unchanged gaps compared with the baseline. `within_100` and `within_110` count gaps of at most one knot. `wind_pairs` and `all_abs_*` use all singletons with two reported winds.

## 5. Reproduction

From the project root with Python 3.12, run `python tests/test_reunion.py` and `python scripts/reunion.py` offline. This replays the derived tables, verifies Study 08 identities, tests the bounds and checks the packaged browser payload. It cannot authenticate original inputs.

For a full replay install Rust 1.85+ and `python -m pip install -r requirements-research.txt`. Then run `python scripts/reunion.py --sources local/validation`. The command checks or fetches the two locked inputs, calls Rust, recomputes the tables and compares the published bytes. A separate DuckDB path reads both source CSVs directly to check each annual subset bound, pattern count, tie sensitivity and wind statistic. A changed or unavailable upstream object may require an existing private cache containing the pinned versions. No other provider files are required. Keep the raw files and per-record extracts private.

To render the note, install Playwright 1.62.0 and Chromium, then run `python scripts/reunion_paper.py`. Visual rendering may differ by platform. Edited narrative and citations require review if data change. Browser tests use `python tests/browser.py`. The packaged interface itself runs without these tools.
