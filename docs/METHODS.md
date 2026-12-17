# Measurement protocol 01

This release addresses one estimand at a time. We compare retrospective reports for the same storm at the same time. These differences combine analysis practice, position estimates, shared inputs and observation coverage. No agency is treated as truth.

## Selection

The lock in [source.json](../data/source.json) identifies the 13 December 2026 snapshot. It was retrieved on 15 December 2026. The column dictionary and its checksum are specified separately. All results use one version, with no inter-version comparison.

1. Read the 174-field since1980 CSV, skipping the units row. The Rust reader accepts the audited unquoted ASCII profile, verifies required columns and selected units and fails on unsupported quoting. The raw file is checksum-gated by the Python acquisition and audit commands. The Rust binary alone does not enforce the digest.
2. Select inclusive SEASON 1980–2024, TRACK_TYPE main and NATURE TS. TS means tropical in the aggregate nature field. There is no wind-speed floor. Seasons use IBTrACS conventions and can cross calendar years. A basin is the basin at the instant in question.
3. Use SID and ISO_TIME (UTC) as the key. Reject duplicates in the eligible sample. Match within a row only, with no nearest-time substitution. Rust checks the time layout and the reference verifies calendar parsing.
4. Use the first ten IFLAG positions in documented order. Keep O (original) and V (original position and intensity, other variables may be filled). Exclude I, P and missing reports. Require a nonblank pressure. Require valid numeric coordinates when a pressure is present. The approved input has no missing positions among those reports. Unexpected values outside 850–1,050 hPa, ±90° latitude or −180° to 360° longitude stop the run. These are audit bounds.
5. Do not pair the WMO composite with its own contributors. Historical reconstruction channels are out of scope. USA is a selection channel. Its populated source code is preserved and separated in the estimates and UI.
6. For k usable reports, generate k(k−1)/2 rows. A report can enter several pairs. These rows are dependent. Each storm time enters coverage only once. Across the input, 118,021 eligible times have no selected report and 61,353 have one.

## Fields

[Pairs](../data/pairs.csv) and [Parquet](../data/pairs.parquet) have the same row multiset. CSV is canonical. The Parquet UTC field is a timezone-naive timestamp interpreted as UTC.

| Field | Definition |
|---|---|
| sid, season, basin, name, utc | Source identifiers and matching time. Names are display labels. |
| left, right | Channels in IFLAG order, not alphabetical order |
| delta_hpa | First minus second pressure. A millibar equals a hectopascal. |
| km | Centre distance rounded to 0.001 km. The rounding is computational precision only. |
| flags | Source IFLAG character for left then right |
| usa_source | Provider selected by USA, otherwise blank |
| split_950 | One when exactly one report is ≤950 hPa, zero otherwise. Illustrative threshold only. |

The Rust calculation uses the haversine formula with mean radius 6,371.0088 km. The independent implementation converts both positions to Cartesian unit vectors and uses twice the arcsine of half their chord length. Tests cover the international date line, antipodal points, high latitude and coincident points. Great-circle separation includes no coastline or political boundaries.

[Coverage](../data/coverage.csv) groups by season and basin. A row appears only with a positive denominator. The last ten fields count eligible reports before pair construction in channel order. storms and paired_storms are distinct identifiers within a group. Never sum basin-level distinct counts as a global count. The archive contains 2,096 matched storm–basin memberships for 2,041 matched storms.

[Estimates](../data/estimates.csv) groups by mode, basin, resolved first source and second channel. n_pairs is the number of shared times in that group. signed_mean_hpa and mae_hpa are pooled signed and absolute means. storm_mae_hpa averages the within-storm absolute means equally. median_km uses stored distances. n_split_950 counts threshold disagreements. The strict mode requires O/O and stored distance ≤100 km. Omit groups without matches. Missing bootstrap cells denote fewer than 30 storms. This illustrative cutoff is not a precision guarantee.

## Simultaneous comparisons

The [overlap study](../data/overlap.csv) uses all three Tokyo, CMA and HKO pairs at one WP storm time. Check the signed triangle identity Δ(T,H) = Δ(T,C) + Δ(C,H) before use. The strict version applies both filters jointly to all three edges. Average absolute gaps within a storm, then across distinct storms. The final contrast is the paired difference of absolute gaps and can be negative. Compute it before display rounding. The independent SQL implementation is [contrast.sql](../scripts/contrast.sql).

For each interval sort storm means by SID and draw the same number with replacement, 999 times using Python Random. Restart seed 20261215 for each comparison. The 25th and 975th ordered estimates are the reported percentile endpoints. Paired contrasts are resampled at storm level. The bootstrap addresses sampling variation conditional on observed storms under exchangeability. It does not capture instrument uncertainty, season clusters, shared agency inputs, censoring or systematic bias. There is no adjustment for multiple exploratory comparisons.

## Scope and audit

- Western North Pacific has 31,566 paired times of 71,552 eligible. South Indian has 8,841 of 51,351, South Pacific 5,894 of 23,797, North Indian 1,991 of 11,204 and Eastern North Pacific 250 of 39,032. North Atlantic has zero of 30,959 and South Atlantic zero of 21. Results reflect joint coverage and basin crossings.
- Extreme discrepancies are retained with review warnings. For example, Tokyo and HKO differ by 65 hPa for 1992318N06182 at 1992-11-21 12:00 UTC. Tokyo and CMA differ by 775.616 km for 1983334N09142 at 1983-12-05 00:00 UTC. No correction or attribution of error is warranted from these differences alone.
- The independent raw-data audit checks every identity, sign, flag, source, distance, threshold and coverage cell against the pinned input. Distances must agree within 0.000500001 km. The release check uses exact equality of tabulated rounded estimates. The DuckDB check compares multisets in both directions.
- The pressure study makes no wind conversions and uses no composite index, route interpolation, hazard model or climate trend estimate. The wind protocol separately addresses averaging windows and reporting differences.

Wind comparisons use a separate sample and are documented in [protocol 02](WIND.md).
