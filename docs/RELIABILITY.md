# Historical data reliability observatory · Study 12

[Explorer](../public/index.html#reliability) · [Research note](../public/reliability.pdf) · [Credits and reuse](RIGHTS.md) · [Machine-readable catalogue](../data/catalogue.json)

## Research question

If a diagnostic appears stable across archive editions, how much of the eligible sample is shared, and how closely does the archive reproduce a separately published agency file? This descriptive study uses eight institutions and eleven diagnostic series selected in [Study 10](REGIMES.md). It has no reference truth, independent instrument or complete global sampling frame. It supplies no quality ranking. Data preparation and the choice of examples were exploratory.

## Three comparison populations

1. **Continuity and support.** The [since1980 snapshot](../data/source.json) supplies 1980–2024 UTC observations. Select main-track rows with aggregate NATURE TS and O/V in the provider slot of IFLAG. Use the [diagnostic register](../data/regime_events.json) and the exact filters below. A storm-year identifies one SID contributing to a given calendar year. Years with one or more reports count as observed. Years with at least five reporting storms count as supported. Runs stop at gaps. Zero eligible storms can reflect weather, eligibility, coverage or a combination. The five-storm floor is a descriptive choice. See the [support sensitivity table](../data/break_support.csv) for alternatives.
2. **Edition eligibility.** Compare [NOAA ALL files](../data/editions.json) created 28 May 2024 (v04r00) and 13 December 2026 (v04r01), restricting both to 1980–2022 to retain the earlier revision study horizon. Apply the diagnostic to each file separately. Outer join by series, SID and exact UTC, rejecting duplicate eligible keys. The UTC-year restriction differs from the season-based revision panel. No fuzzy identity repair is attempted. Identifier edits, track roles, changed conditioning variables and interpolation flags can all create one-sided keys. Cross-check current ALL against since1980 in the same window. A single eligible BOM report occurs only in ALL in 1980. Keep the two populations separate.
3. **Publication reproduction.** Compare the current since1980 file with direct publications for seven diagnostics under the matching rules below. These publications share upstream observations with IBTrACS. A disagreement may involve release timing, processing, selection or record linkage. No time of first publication is inferred. Even exact agreement among pairs says nothing about unpaired records.

### Edition flag alignment

Consult the NOAA dictionaries for [v04r00](https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r00/doc/IBTrACS_v04_column_documentation.pdf) and [v04r01](https://www.ncei.noaa.gov/sites/default/files/2025-09/IBTrACS_v04r01_column_documentation.pdf), IFLAG entries. One-based positions follow the source order. In the newer file KMA occupies slot 5. Interpreting both strings with one map would shift four channels below. O identifies an original report. V preserves original position and intensity but allows filling other variables. Neither the filter nor any class flag establishes the complete lineage of subsidiary fields.

| Series | Old → new slot | Eligible rows and value |
|---|---|---|
| atl34, pac34 | 1 → 1 | USA_AGENCY hurdat_atl or hurdat_epa, 34–300 kt. Any positive 34 kt quadrant. |
| atlrmw, pacrmw | 1 → 1 | Same eligibility. Positive radius of maximum wind. |
| tokyo | 2 → 2 | At exactly 50 kt, pressure in 850–1050 hPa. |
| cma | 3 → 3 | Nonblank grade. Code 5 or 6. |
| hko | 4 → 4 | Nonblank category. ST or SuperT. STS is excluded from the numerator. |
| imd | 5 → 6 | Nonblank grade. ESCS. |
| reu | 6 → 7 | At CI 4.0, wind in 1–300 kt. |
| bom | 7 → 8 | Pressure in 850–1050 hPa. Pressure method code 6. |
| nadi | 8 → 9 | Wind in 34–300 kt. Category in 1–5. |

Only Tokyo and La Réunion measure magnitudes here. Other diagnostics compare Boolean outcomes. Empty and zero radius fields both fail the positive test. Multiple diagnostics can reuse the same report. Never interpret totals across rows as distinct storms.

### Agency matching and selection sensitivity

- Hong Kong Observatory from 1985, JMA from 1980 and Météo-France La Réunion from 1987 through 2024. Require exactly one provider O/V record across all archive track roles at a UTC and exactly one record in the direct file at that UTC, before applying diagnostic restrictions. Apply the same class, pressure or wind rule on both sides and main TS on the archive side. The [French technical guide](https://static.data.gouv.fr/resources/historique-des-cyclones-tropicaux-du-sud-ouest-de-locean-indien/20261007-141057/donnees-expertisees-descriptif-technique-archive-cyclones-202061007.pdf) encodes CI in tenths, so use 40 for 4.0.
- Retain pairs where agency latitude and east longitude agree after rounding each to tenths of a degree, half away from zero, wrapping longitude to [0,360). Exact equality of the diagnostic is a separate test. Shared grid cells can hide offsets. Near-identical centres can straddle cell boundaries. The UTC-only sensitivity removes the position test and retains uniqueness. At La Réunion, 358 of 433 agree on the grid and 372 of 484 agree by time alone. The 51 additional cases include 14 agreements. Differences between these fractions reflect conditioning.
- The four NHC comparisons inherit [Study 10](REGIMES.md) from 1980. Require exact source channel, ATCF ID and UTC and 34–300 kt independently on both sides. Compare the presence of positive entries. Count both nonpositive as agreement. Also provide intersection over union of positive entries, which excludes joint absence.
- No direct checks are made here for CMA, IMD, BOM or Nadi. In particular, the absence of earlier O/V flags at Nadi precludes an edition change rate even where candidate winds are present. No administrative cause can be inferred from the flag distribution.

## Data dictionary

The first three files are sparse within 1980–2022. An absent key contributes zero eligible rows to that table within the window. No edition exposure is assumed after 2022. Empty fields in dense files indicate comparisons outside scope or rates with no denominator. Counts represent reports unless specified.

| Table | Unit and fields |
|---|---|
| [Editions](../data/reliability_editions.csv) | Series × UTC year. shared, changed among shared, old_only, new_only. old_sum and new_sum include all eligible reports on their respective sides. signed and absolute sum newer minus earlier differences and their magnitudes on shared keys only. |
| [Flags](../data/reliability_flags.csv) | Series × year × edition after non-flag eligibility. original = O or V, intensity_filled = I, position_filled = P, missing_flag = underscore. Their sum equals total candidates. |
| [Scope](../data/reliability_scope.csv) | Current ALL versus current since1980. shared and changed have the same definitions. all_only and subset_only are one-sided counts. |
| [Direct](../data/reliability_native.csv) | Three non-NHC comparisons. unique_utc and same_utc count pairs and agreements without position matching. paired and same apply the grid match. absolute and signed are sums over grid pairs, archive minus direct. NHC uses [regime_radii](../data/regime_radii.csv). |
| [Annual](../data/reliability_annual.csv) | 495 series-years. reports and storm_years from [regime_annual](../data/regime_annual.csv). observed, supported, direct_window and edition_window are binary. old_candidates and new_candidates are pre-flag counts. scope_changed refers to the scope test. both and positive_union apply to NHC. |
| [Periods](../data/reliability_periods.csv) | 55 rows. Full span, three disjoint 15-year eras and the edition horizon. Annual counts sum within each inclusive window, including counts of in-scope years. longest_observed and longest_supported count consecutive years. direct_reports restricts reports to years in direct scope. |

For each period, union = shared + old_only + new_only. Rates ending in _pct are percentages of pooled counts, stored to four decimals. overlap = shared / union, changed = changed / shared, paired = paired / direct_reports, same = same / paired, utc = same_utc / unique_utc and positive = both / positive_union. A literal zero change rate requires shared keys. Frequent reports receive more weight. The overlapping periods and observations within storms are dependent. These are finite-file summaries. No independent-trial confidence intervals are reported.

anchor_start and anchor_end bound the documentary event. anchor_inside indicates any overlap with the window. full_split is the earliest maximum in the [Study 11](BREAKS.md) storm-weighted scan. full_maxima counts tied maxima. full_holm_3 and full_holm_5 are adjusted p-values for the original scan with three- or five-year blocks, remainder fixed at the start. They repeat across periods. No scan is re-estimated here. The dates do not identify causes.

## Reproduction

From the repository root with Python 3.12, the first command needs only the standard library. Install the pinned research dependencies for the SQL cross-checks.

```sh
python scripts/reliability.py
python -m pip install -r requirements-research.txt
python tests/test_reliability.py
python scripts/replicate.py
python scripts/breaks.py --audit
```

For the optional source rebuild, use a private folder outside the repository. Review [source terms](RIGHTS.md) first. Rust with Cargo and the research dependencies are needed. The first step verifies the upstream annual and NHC tables. The second checks all six new files and the browser data byte for byte. Both commands stage missing inputs. Study 12 uses no v03 release.

```sh
cargo test --locked --offline
python scripts/regimes.py --sources ../stormledger-inputs
python scripts/reliability.py --sources ../stormledger-inputs
```

Locks cover the [current file](../data/source.json), [ALL files](../data/editions.json), [agency files](../data/agency_sources.json) and [JMA analysis fields](../data/jma.json). A repacked JMA ZIP is accepted only with the same field digest and count. A changing upstream file can prevent a new source audit. Use the exact locked copy if available. No raw source files or storm-level location extracts are needed for offline replay.

Rust computes edition joins. DuckDB re-extracts diagnostics and checks the full outer join in both directions. SQL and Python implement separate direct matching passes using common parsed inputs, so they cannot rule out a shared parsing error. The period test independently pools the annual numerators and denominators. The paper renderer uses Playwright with Chromium. Run `python scripts/reliability_paper.py` to render [the HTML template](reliability.html) with the published tables. Cite StormLedger 0.12.0, the providers, versions and scope used. This is an AI-assisted research draft without external peer review.
