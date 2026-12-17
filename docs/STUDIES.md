# Studies, one edition at a time

The README gives the overview. This page keeps the full account of each study as it was released, with the commands that reproduce it. Paths are relative to this folder. Run every command from the repository root.

## Edition 0.12.0 · Historical data reliability observatory

**[Open Study 12](../public/index.html#reliability)** · [Research note](../public/reliability.pdf) · [Protocol and data dictionary](RELIABILITY.md) · [Annual evidence](../data/reliability_annual.csv) · [Period comparisons](../data/reliability_periods.csv)

Choose **Atlas → Data reliability** and inspect a year. For each of eleven diagnostics, the observatory separates years with data, sample support, agreement with an agency publication and changes between two archive editions. The practice register and full-series break tests provide historical context.

- India's ESCS indicator agrees on all 2,953 shared keys. The two editions share only 51.45% of eligible keys.
- For La Réunion at CI 4.0, 358 of 433 pairs agree with the Météo-France publication. These pairs cover 43.08% of eligible archive reports during the direct check.
- Four series lack a direct check. Fiji has no shared edition keys. Missing comparisons have no score.

Run `python scripts/reliability.py` offline to reproduce the summaries and the data used by the interface. With the research dependencies installed, `python tests/test_reliability.py` also validates period calculations independently in DuckDB. See the [source audit](RELIABILITY.md#reproduction) for the optional rebuild from the original files.

## Edition 0.11.0 · Structural break observatory

**[Open Study 11](../public/index.html#breaks)** · [Research note](../public/breaks.pdf) · [Protocol and data dictionary](BREAKS.md) · [Annual series](../data/break_annual.csv) · [Test results](../data/break_tests.csv)

Choose **Atlas → Historical regimes → Break observatory**. The annual scan locates the strongest rank separation before comparing it to the documentary register. Move the split year, inspect ties, switch among five randomization settings and check how minimum storm counts change the usable time span. The study is exploratory. The dates were already known from Study 10.

Six of eleven series meet the Holm-adjusted 5% threshold under the primary three-year block model. Four meet it under the five-year alternative, all measuring wind-radius availability. The La Réunion peak in 2000 falls inside the historical transition. It is sensitive to block length, trend removal and annual support. With a minimum of five qualifying storms every year the longest run is too short to test. These results do not identify a causal change in climate or practice.

For an offline rebuild use Python 3.12 and the pinned scientific dependencies. The audit also needs Rust 1.85+ and Cargo. It compares every candidate score against a direct pairwise implementation, replays all 55 randomizations and checks the multiple-test adjustments with DuckDB.

```sh
python -m pip install -r requirements-research.txt
python tests/test_breaks.py
python scripts/breaks.py --audit
```

No source downloads are required for Study 11 once dependencies are available. To rebuild the inputs from provider files, run the Study 10 source replay first. See [source conditions](RIGHTS.md).

## Edition 0.10.0 · Historical measurement regime atlas

**[Open Study 10](../public/index.html#regimes)** · [Research note](../public/regimes.pdf) · [Protocol](REGIMES.md) · [Dated sources](../data/regime_events.json) · [Reuse conditions](RIGHTS.md)

Open **Atlas → Historical regimes**. Pick a series, select a year and compare windows of three, five or ten years per side. Switch between equal reporting times and equal storm-years. The chart displays 1980–2024 in UTC years. The study covers eight agencies and eleven series, with 48 of 66 contrasts supported. A documented practice date and the earliest positive observation in a current file can differ substantially.

For example, among 10,460 paired Atlantic reports before 2021, 5,493 have positive maximum wind radius only in IBTrACS. Another 96 have positive entries in both publications. In 2021–2024 all 1,307 paired reports have positive values on both sides. These are presence checks. They do not establish equality of magnitudes or identify the source of individual historical values.

Run the first two commands offline with Python 3.12. The third requires the [research dependencies](../requirements-research.txt), Rust 1.85+ and access to the locked inputs. It checks the NOAA CSV, 40 HKO files and two NHC publications.

```sh
python tests/test_regimes.py
python scripts/regimes.py
python scripts/regimes.py --sources local/validation
```

## Edition 0.9.0 · La Réunion and historical wind conventions

**[Open Study 09](../public/index.html#reunion)** · [Research note](../public/reunion.pdf) · [Methods and data dictionary](REUNION.md) · [Period estimates](../data/reunion_windows.csv) · [Sources and rights](RIGHTS.md)

Choose **Validation → Agency comparison → La Réunion · Study 09**. Inspect any of 38 UTC years, change the order of the field comparisons and compare two wind samples. The analysis uses the two locked publications from Study 08. All previous studies are included.

Of 15,552 shared reporting slots, at most 1,920 agree at original precision. Rounding positions to tenths raises the maximum to 9,599. Multiple storms can share a time, so this maximum is not a count of verified storm identities. Wind accounts for 63.2% of the remaining loss when averaged over the six field orders.

In 1987–1998, a historical 1.10× wind scenario reduces the mean absolute difference from 3.421 to 0.343 knots for 1,282 complete pairs with matching pressure and rounded position. With all 2,574 paired winds the gap falls from 6.023 to 4.418 knots. In 2001–2024 the scenario worsens agreement under both definitions. The direction survives dropping any one year in each of these windows. The exploratory result does not establish an ingestion history or support a blanket conversion.

Run the first two commands offline with Python 3.12. The final command checks both original files with Rust and an independent DuckDB calculation. It requires the [research dependencies](../requirements-research.txt) and a private cache or network access.

```sh
python tests/test_reunion.py
python scripts/reunion.py
python scripts/reunion.py --sources local/validation
```

## Edition 0.8.0 · Agency source comparison

**[Open the comparison](../public/index.html#sources)** · [Study 08 PDF](../public/sources.pdf) · [Protocol and data dictionary](AGENCIES.md) · [Input locks](../data/agency_sources.json) · [Source conditions](RIGHTS.md)

In the interface choose **Validation → Agency comparison**. Select Hong Kong Observatory, Météo-France La Réunion or either NOAA NHC HURDAT2 series. Inspect any year, compare position precision, restrict to complete observations or export the underlying tables. The Atlantic view checks two publications of the same information. It does not supply another observing agency for the atlas.

The four added series provide 87,039 agency rows from 43 files. A joint Tokyo and Hong Kong source screen retains 23,643 of 23,863 simultaneous times in 1985–2024. The change from the first to last period remains negative after screening. Coverage, time resolution and storm keys differ among publications. These exercises cannot rank agency accuracy.

### Reproduce Study 08

To check offline aggregates, the annual data contracts and the embedded browser layer, run these commands from the release directory with Python 3.12.

```sh
python tests/test_agencies.py
python scripts/agencies.py
```

For the full source audit, install the Python dependencies and Rust 1.85 or later. See [source terms](RIGHTS.md) before retrieving the inputs. Use the following commands to populate or reuse a private cache and verify the released numbers.

```sh
python -m pip install -r requirements-research.txt
python scripts/agencies.py --sources local/validation
```

This uses the same ibtracs.csv and jma.zip as Study 07. The 43 new files are downloaded by their pinned URLs if absent. No account is required. Allow about 1 GB of temporary storage. The release check used cached copies fetched from the original providers. A changed digest stops the run. Keep the private cache for future replay. The public interface runs entirely offline without this step.

[Annual counts](../data/agency_annual.csv) · [Totals](../data/agency_totals.csv) · [Joint screen by year](../data/dual_annual.csv) · [Joint screen by period](../data/dual_windows.csv)


## Edition 0.7.0 · Source validation

**[Read the study](../public/study.pdf)** · [Interactive validation](../public/index.html#validation) · [Protocol and dictionary](VALIDATION.md) · [Machine-readable catalogue](../data/catalogue.json)

Across three ocean basins, ten of 62 observed basin–pair groups have at least 30 storms in ten or more seasons in each of three periods. All ten show closer agreement on average in 2010–2024 than in 1980–1994. The groups share storms and inputs. This result does not establish a global trend in accuracy.

For Tokyo and Hong Kong in the western North Pacific, 26,901 of 26,980 Tokyo entries agree with a separate JMA publication on six normalized fields. Excluding the other 79 reduces the estimated decline from 10.03 to 9.49 km. The earlier NOAA file contains the same values for all 79. The origin of the discrepancy is unresolved. No time was changed. Open **Validation** to examine the seven affected storms, download the exceptions, adjust block lengths and review excluded comparisons.

### Reproduce Study 07

Python 3.12 is the reference environment. From a clean virtual environment install the analytical dependencies and replay the tables without downloading source archives.

```sh
python -m pip install -r requirements-research.txt
python scripts/replicate.py
python tests/test_validation.py
```

The offline replay checks the entire table catalogue and rebuilds sensitivity estimates, screen decisions, decompositions and browser data from distributed summaries. To repeat the comparison against the original agency files, use Rust 1.85+ with Cargo and the following command.

```sh
python scripts/replicate.py --sources local/validation
```

The source replay downloads locked files on first use and reuses them afterwards. Allow at least 1 GB for working files. It runs Rust, independently checks the NOAA pairs and atlas, parses the JMA fixed-width file in two ways, checks the prior NOAA edition, and reproduces all twelve study tables and the browser payload. The tested release used verified local copies of all three inputs. The public JMA file changes over time. A changed analytical subset stops the run. For a private cache, retain ibtracs.csv, jma.zip and r00.csv in the specified directory. The release does not bundle those inputs.

### Research status

The six earlier notes, Study 07 and the user interface are in English. Study 07 is an exploratory, AI-assisted working paper. No independent external peer review, institutional endorsement, public deposition or DOI assignment is claimed. The [review record](REVIEW.md) separates tested claims from open scientific and publication questions. For citation include the software version, NOAA datasets and the JMA publication where used. The project code, data and fonts have distinct reuse conditions.


## Edition 0.6.0 · Historical cyclone atlas

Open **Atlas** in the [offline application](../public/index.html#atlas). Compare simultaneous reports of cyclone position, pressure, ten-minute wind or 24-hour displacement. Switch between 5° and 10° cells, choose a reporting pair and inspect an individual cell. Choose **Change** to hold spatial support fixed across three 15-season blocks. Copy a link or export the current grid or basin summaries. The map uses packaged Natural Earth land outlines and makes no tile requests.

The atlas covers 2,531 storms with matched positions in five basins. Giving every storm equal weight yields 44.16 km mean separation. Giving every pair-time equal weight yields 32.17 km. The North and South Atlantic have no eligible pairs under this protocol. Smaller gaps can result from common information or methods.

- [Research note 06](../public/atlas.pdf) · [Methods and data dictionary](ATLAS.md) · [Rights and citations](RIGHTS.md)
- [Atlas CSV](../data/atlas.csv) · [Parquet](../data/atlas.parquet) · [Seasonal statistics](../data/atlas_seasons.csv) · [Period contrast](../data/atlas_contrast.csv) · [SQL example](../scripts/atlas.sql)

### Rebuild the atlas

For an offline check of the bundled results use Python 3.12 with DuckDB 1.4.3 and run `python tests/test_atlas.py`. The optional source replay below needs Rust 1.85 or later and downloads checksum-locked inputs if absent. Run from the repository root. Supply a new output filename to the Rust extractor on each run. Raw files are not part of the release. If remote files change, the download stage stops rather than accepting a different edition.

```sh
python -m pip install duckdb==1.4.3
python scripts/source.py local/ibtracs.csv
cargo run --release --locked --offline -- atlas local/ibtracs.csv local/atlas_inputs.csv
python scripts/atlas.py local/atlas_inputs.csv local/land.zip local/atlas
python scripts/atlas_contrast.py local/atlas_inputs.csv local/atlas
python scripts/atlas_audit.py local/ibtracs.csv local/atlas_inputs.csv
python tests/test_atlas.py
```

The build writes to local/atlas without changing the release. Compare its CSV files with data/ and its browser bundle with public/assets/atlas.js. Compression can vary by runtime. The audit separately checks the Rust results against NOAA and reconstructs the published Parquet groups using SQL. The paper generator uses the released tables and local browser layer.


## Edition 0.5.0 · Storm identity

Open **Identity** to review the 408 identifiers present in only one eligible sample from Note 04. The main study uses the two full NOAA ALL files dated May 2024 and December 2026. It covers archive seasons 1851–2022. The 2016 bridge retains its separate protocol.

1. **Sagar and Mekunu** show why a retained identifier can hide a change in track coverage. **Lucas** shows three earlier tracks aligned with one later track.
2. **Iris** offers a one-to-one candidate with a matching ATCF code. **Muifa** remains unresolved. Search by storm name or ID, inspect overlap evidence and export the filtered cases.
3. Compare matching rules. Treating all 105 one-to-one candidates as links would add 9,015 comparisons and 889 differences. The exact-ID revision tables remain unchanged. Use the storm type matrix to inspect changes in the combined classification separately.

**[One track, two identifiers](../public/identity.pdf)** · [Protocol and data dictionary](IDENTITY.md) · [Case index](../data/identity_cases.csv) · [Graph](../data/identity_edges.csv) · [Replay](../data/identity_replay.csv) · [Classification](../data/identity_nature.csv)

### Rebuild the identity study

The viewer and the CSV tables work offline. The commands below run from the repository root using Python 3.12 and Rust 1.85 or newer. The first two need no NOAA files. The last two use roughly 2 GB of working space and anonymous access to the locked v4 archives on first use. The netCDF archive is unnecessary for Note 05.

```sh
python tests/test_identity.py
python scripts/check_identity.py
python scripts/identity.py
python scripts/identity_audit.py local/editions
```

Keep private inputs in local/editions. If an upstream archive rotates, the exact matching r00.csv and r01.csv files from a previous build can be reused. The build accepts only the SHA-256 values in data/editions.json. It verifies all seven analytical CSVs against this release. See docs/RIGHTS.md for citations and limitations.

## Edition 0.4.0 · Archive revisions

Open **Revisions** to inspect three NOAA releases. For the main comparison, 1,474 of 665,148 matched wind and pressure values change across 120 storm identifiers. A further 61,299 values qualify on one side only. All seven basins contribute, with very uneven coverage. The 2016 legacy release has different source precision and eligibility and is analysed separately.

1. Start with **Kenanga**, 2019 season. The BoM maximum wind rises 5 kt on common hours but falls 50 kt when each edition uses all its eligible reports.
2. Select **Ginger**, 1971, for a case with 60 changed wind reports. Select **Fiona**, 2003, to inspect minimum pressure in the South Indian basin. Choose any bar for its exact UTC and signed change.
3. Choose the earlier release pair in **Archive comparison**. Use the basin, reporting source and decade filters. **Selection** exports the current panel before the storm search. **Changes** exports only the selected record's changed values. **Copy link** saves the archive filters and selected group.

**[When a peak changes direction](../public/revisions.pdf)** · [Protocol and dictionary](REVISIONS.md) · [Panel](../data/revision_panel.parquet) · [Changed reports](../data/revision_events.parquet) · [One-sided audit](../data/revision_support.csv) · [Edition lock](../data/editions.json)

### Rebuild archive revisions

The viewer and `python scripts/verify.py` work offline using the supplied analytical data. For optional reconstruction allow about 2 GB of working space plus toolchains, Python 3.12, Rust 1.85+ and a network connection for the three pinned NOAA downloads. No API key is used. Run from the project root.

```sh
python -m pip install duckdb==1.4.3 numpy==2.3.5 scipy==1.17.0
python tests/test_revisions.py
python scripts/editions.py
python scripts/revision_audit.py local/editions
```

The first data command checks and normalizes the netCDF and ALL files in `local/editions`. It runs the Rust CSV adapters and DuckDB joins, recreates the two main tables and revision.js under `derived/` and checks the CSV bytes. The audit independently computes the comparisons and writes `local/editions/revision_support.csv`. The edition lock rejects changed downloads. If a dated NOAA archive has rotated, place the exact matching v3.tgz, r00.csv and r01.csv files in local/editions. Preserve acquired originals privately. The bundled differences cannot reconstruct individual source series.


## Edition 0.3.0 · Wind trends

Open **Trends** and switch the first season from 1980 to 1990. For JTWC WP minus Tokyo, the fitted change in the peak wind gap goes from **+0.53 to −1.52 kt per decade**. The 1980–2024 interval includes zero. Select **Three archives** to require simultaneous HKO coverage before calculating every storm maximum. The corresponding slopes are +0.51 and −1.54. The evidence concerns disagreement on a changing matched sample. Global cyclone intensity remains outside the scope of this comparison.

| Comparison | Coverage |
|---|---|
| Seasonal panel | 2,520 cells including missing years and suppressed means |
| Primary grid | 104 estimates and 64 coverage exclusions across 168 combinations |
| Additional starting years | 144 fits for JTWC WP and Tokyo across eight overlapping settings |
| Basins with estimates | Western North Pacific, South Indian, South Pacific |

Use **Seasons** for all 21 starting years in the JTWC WP / Tokyo example. Switch the chart from the gap to both archives, inspect a year with the slider, and export the annual sample. **All fits** includes omitted windows and the supplementary start years. The link preserves the sample, window and chart choice.

**[How the starting year shapes a trend](../public/trend.pdf)** · [Methods and dictionary](TRENDS.md) · [Annual means](../data/trend_annual.csv) · [Main fits](../data/trend_fits.csv) · [Supplementary fits](../data/trend_starts.csv)

## Edition 0.2.0 · Wind rankings

Open **Wind** for the ranking study. The wind and pressure modules have different inclusion rules. Never add their counts as if they represented disjoint storms.

| Wind study | Count |
|---|---:|
| Storms with matched winds | 2,504 |
| Distinct matched times within storms | 59,288 |
| Pair comparisons before distance screens | 211,501 |
| All-distance reporting pairs with at least 30 storms, counted within basin | 20 |
| Ranked basins / screened basins | 4 / 7 |

1. Start with JTWC WP and Tokyo, at least 100 km from land. The scatterplot compares peak ranks on each storm's shared clock. Choose a storm by name, SID or point. Tied storms can share coordinates.
2. For these 1,093 storms, Spearman’s correlation is 0.960, but only one to four storms can belong to both strict top-ten lists. On switching from 0.88 to 0.93, 35 JTWC peaks change sides of 64 kt. Ranks stay fixed under positive constant scaling.
3. Select South Pacific, at least 100 km, JTWC SH and Nadi. For the same 176 storms the signed mean gap reverses from −1.84 kt to +2.03 kt. This is sensitivity to a convention. It does not identify the more accurate source.

**[Stable ranks, shifting thresholds](../public/wind.pdf)** · [Rank table](../data/wind_ranks.parquet) · [Group estimates](../data/wind_estimates.csv) · [Scope](../data/wind_scope.csv)

The sample design, exact tie bounds, units, exposure caveats and checks are in [WIND.md](WIND.md). A copied wind study link stores basin, pair, distance screen and selected SID. A local file link works only at the same path. The offline viewer needs all files in public/.

## Pressure study · unchanged from 0.1.0

| Scope | Count |
|---|---:|
| NOAA source records | 312,595 |
| Main tropical times, seasons 1980–2024 | 227,916 |
| Unique eligible storms | 4,596 |
| Unique storms with a match | 2,041 |
| Times with at least two usable channels | 48,542 |
| Source pair comparisons | 167,928 |
| Basins with matches / screened | 5 / 7 |

A lack of matched records in the North and South Atlantic prevents a two-source comparison there. Western North Pacific records make up 146,866 of the pair rows. We report results by basin and source, without inferring global averages.

## Pressure result

In the western North Pacific, 1,134 storms had simultaneous Tokyo, CMA and HKO pressure reports at 26,653 distinct storm times. On that common sample the storm-weighted mean absolute Tokyo–HKO gap exceeded Tokyo–CMA by **0.289 hPa**. The paired storm bootstrap interval was 0.163 to 0.415 hPa. The result is exploratory and depends on the observed subset. See the [paper](../public/note.pdf) and [output table](../data/overlap.csv).

## Check the download

Run from the repository root. Python 3.12 is the reference environment. The baseline check uses only its standard library. The Rust engine uses the standard library exclusively.

```sh
python scripts/verify.py
cargo test --locked --offline
python tests/test_wind.py
python tests/test_trend.py
```

The first command verifies the file manifest, decodes the browser snapshot, rebuilds summary tables and checks the paired analysis. After editing source code use `python scripts/verify.py --tables-only` to skip the immutable release hashes. To compare every Parquet row and run the independent SQL contrast, install the optional dependency and run the extended check.

```sh
python -m pip install duckdb==1.4.3
python scripts/verify.py --duckdb
```

## Rebuild pressure, wind and trend studies from NOAA

Use Rust 1.85+ with Cargo, Python 3.12 and an internet connection for the initial fetch. The download is anonymous. Allow about 300 MB of temporary storage in addition to installed tools. The raw data stay in local/. Use a new output path for each Rust run.

```sh
python scripts/source.py
cargo run --release --locked --offline -- local/ibtracs.csv local/run01
python scripts/audit.py local/ibtracs.csv local/run01
python scripts/build.py local/run01 local/derived --parquet
python scripts/overlap.py local/run01/pairs.csv
python scripts/wind.py local/run01/wind_inputs.csv local/derived --parquet
python scripts/trend.py local/run01 local/derived --parquet
```

The matching engine writes two private peak files, wind_inputs.csv and triple_inputs.csv, under local/run01. Keep both local. For a separate wind audit install SciPy in the development environment. The released tables and offline checks do not require SciPy.

~~~sh
python -m pip install numpy==2.3.5 scipy==1.17.0
python scripts/wind_audit.py local/ibtracs.csv local/run01/wind_inputs.csv local/derived
python scripts/trend_audit.py local/ibtracs.csv
~~~

Run `python scripts/trend_audit.py` without an argument for an independent statistical check of the bundled tables without a download. Run `python scripts/trend.py local/run01 local/derived` to recreate the trend CSVs and trend.js. The release stores the CSVs in data/ and the browser script in public/assets/.

Omit `--parquet` to build summaries and the browser bundle without DuckDB. The archive and live CSV are both changeable upstream. The source lock refuses to substitute different bytes. If the pinned archive has rotated, use an already saved, hash-matching CSV at local/ibtracs.csv. The release's analytical files and offline tests remain usable without NOAA. New snapshots require new identifiers, updated checks and regenerated notes.

## Development

| Path | Purpose |
|---|---|
| src/lib.rs, src/main.rs, src/wind.rs, src/revisions.rs, src/identity.rs, src/atlas.rs, src/channels.rs | Schema checks, pair engine, great-circle geometry and coverage |
| src/app.ts, src/wind.ts, src/trends.ts, src/revisions.ts, src/identity.ts, src/atlas.ts, src/validation.ts, src/agencies.ts, public/ | Strict TypeScript, native SVG and a local compressed snapshot |
| data/ | Derived comparisons, exposure counts, estimates and source lock |
| scripts/ | Fetcher, independent reference, tables, SQL, figure and PDF generation |
| tests/ | Synthetic contract fixtures and browser acceptance |
| docs/ | Study protocol, attribution and editable paper templates |

Recompile the client using `npm ci` and `npm run build` with Node 22 or 24. No runtime JavaScript dependencies are downloaded by the page. Run the following optional development checks with Chromium. Set CHROMIUM to an installed executable path to use it instead of the Playwright download. Printing uses Liberation Serif and the bundled Inter font. Generated PDF timestamps may differ.

```sh
python -m pip install playwright==1.62.0
python -m playwright install chromium
python tests/browser.py
python scripts/paper.py
python scripts/wind_paper.py
python scripts/trend_paper.py
python scripts/revision_paper.py
python scripts/identity_paper.py
python scripts/atlas_paper.py
python scripts/study_paper.py
python scripts/agency_paper.py
```
