# StormLedger

**How much do estimates of the same cyclone differ at the same time?**

StormLedger pairs tropical cyclone reports that different agencies published for the same storm at the same UTC time, and measures how far apart their central pressures, winds and centre positions are. It compares three NOAA NCEI IBTrACS releases and checks the archive against direct publications from the Japan Meteorological Agency, the Hong Kong Observatory, Météo-France La Réunion and the NOAA National Hurricane Center. Twelve studies, each with a research note, a protocol and an interactive view.

It offers no forecast, operational guidance, trend attribution or ranking of agency accuracy.

**[Open the explorer](https://stormledger.korayoner.dev/)** · [Studies in detail](docs/STUDIES.md) · [Sources and reuse](docs/RIGHTS.md) · [Changelog](CHANGELOG.md)

![Haiyan 2013: the Tokyo and Hong Kong central pressure estimates differ by up to 30 hPa at the same time](public/social.png)

## What the data show

- **The same storm at the same moment.** For Haiyan on 7 November 2013 at 18:00 UTC, Tokyo and Hong Kong put the centre in the same place and differ by 5 hPa in central pressure. Twelve hours later they differ by 30 hPa. Across 1980–2024 the release pairs 2,041 storms in 167,928 same-time comparisons.
- **Ranks agree, thresholds do not.** For 1,093 western North Pacific storms, JTWC and Tokyo peak winds correlate at Spearman 0.960, yet at most four storms can sit in both top-ten lists. Changing the wind-averaging factor from 0.88 to 0.93 moves 35 JTWC peaks across 64 kt.
- **A trend can change sign with its first year.** The fitted change in the JTWC–Tokyo peak wind gap is +0.53 kt per decade from 1980 and −1.52 from 1990. The 1980–2024 interval includes zero.
- **Archives revise themselves.** Between the May 2024 and December 2026 IBTrACS releases, 1,474 of 665,148 matched wind and pressure values change. A further 61,299 values appear in one release only.
- **Agreement and coverage are different things.** India's ESCS indicator agrees on all 2,953 keys the two releases share, but those keys are only 51.45% of the eligible ones.

Each result depends on the matched sample, the pairing rules and the conventions named in its protocol. Common inputs or methods can make sources agree without either being right.

## Studies

| No. | Question | Research note | Protocol | View |
|---|---|---|---|---|
| 01 | How far apart are simultaneous central pressures? | [PDF](public/note.pdf) | [METHODS](docs/METHODS.md) | [Pressure](public/index.html#explore) |
| 02 | Do peak-wind rankings survive unit conventions? | [PDF](public/wind.pdf) | [WIND](docs/WIND.md) | [Wind](public/index.html#wind) |
| 03 | How does the first season shape a trend in disagreement? | [PDF](public/trend.pdf) | [TRENDS](docs/TRENDS.md) | [Trends](public/index.html#trends) |
| 04 | What changes between archive releases? | [PDF](public/revisions.pdf) | [REVISIONS](docs/REVISIONS.md) | [Revisions](public/index.html#revisions) |
| 05 | When does one track carry two identifiers? | [PDF](public/identity.pdf) | [IDENTITY](docs/IDENTITY.md) | [Identity](public/index.html#identity) |
| 06 | Where on the map do reports disagree? | [PDF](public/atlas.pdf) | [ATLAS](docs/ATLAS.md) | [Atlas](public/index.html#atlas) |
| 07 | Do archive values match a separate agency publication? | [PDF](public/study.pdf) | [VALIDATION](docs/VALIDATION.md) | [Validation](public/index.html#validation) |
| 08 | How do four more agency publications compare? | [PDF](public/sources.pdf) | [AGENCIES](docs/AGENCIES.md) | [Agencies](public/index.html#sources) |
| 09 | Does a historical wind convention explain La Réunion gaps? | [PDF](public/reunion.pdf) | [REUNION](docs/REUNION.md) | [La Réunion](public/index.html#reunion) |
| 10 | When did measurement practice change? | [PDF](public/regimes.pdf) | [REGIMES](docs/REGIMES.md) | [Regimes](public/index.html#regimes) |
| 11 | Do the annual series show structural breaks? | [PDF](public/breaks.pdf) | [BREAKS](docs/BREAKS.md) | [Breaks](public/index.html#breaks) |
| 12 | Which historical series are reliable, and in what sense? | [PDF](public/reliability.pdf) | [RELIABILITY](docs/RELIABILITY.md) | [Reliability](public/index.html#reliability) |

[docs/STUDIES.md](docs/STUDIES.md) has the full account of each study and the commands that rebuild it.

## Use it offline

Download a release and extract it completely. Open `public/index.html` in a current Chrome, Edge, Safari or Firefox. No account, installation, server or network connection is needed; the page makes no external requests. The CSV, Parquet and PDF files can be used on their own.

To serve it locally instead, run `python -m http.server 4173 --bind 127.0.0.1 --directory public` and open http://127.0.0.1:4173/. A copied link restores the storm, pair, time and metric. A link to a local file works only at the same path.

## Check the release

Python 3.12 is the reference environment. The first command uses only the standard library: it verifies every file hash, rebuilds the summary tables and checks the paired analysis.

```sh
python scripts/verify.py
cargo test --locked --offline
python -m pip install -r requirements-research.txt
python scripts/verify.py --tables-only --duckdb
python scripts/replicate.py
```

[The CI workflow](.github/workflows/ci.yml) runs every study's tests and audits, the TypeScript build, the page checks and the browser acceptance test in five widths. Rebuilding from the original NOAA and agency files is optional; it downloads hash-locked inputs and stops if a file has changed. See [docs/STUDIES.md](docs/STUDIES.md).

## Data, rights and privacy

The MIT license covers the project's code only. The analytical tables are derived from NOAA NCEI IBTrACS and the agency publications listed in [docs/RIGHTS.md](docs/RIGHTS.md), which records each source's citation, terms and what is and is not redistributed. No raw archive, original track coordinates, per-agency series or agency logos are included. Cite the datasets as described there.

The explorer stores only the colour theme choice in the browser and sends nothing anywhere. The hosted copy carries a Content-Security-Policy that allows only its own files.

## Status

Version 0.12.1, data edition 0.12.0. The research notes are exploratory, AI-assisted working papers. They have had no external peer review, and no agency has reviewed or endorsed them. The [review record](docs/REVIEW.md) separates tested claims from open questions. The project is independent and has no institutional affiliation.

## Cite

Öner, Koray (2026). *StormLedger: matched tropical cyclone wind, pressure and centre comparisons across archive releases* (0.12.1) [Software]. Zenodo. [doi:10.5281/zenodo.25315259](https://doi.org/10.5281/zenodo.25315259)

[Download the archived ZIP](https://zenodo.org/records/25315259/files/StormLedger-0.12.1.zip?download=1) · Software 0.12.1 · Data edition 0.12.0

Source code · Software Heritage [`swh:1:rev:526968d70d95bc6316ec8b49841e7baae05fce1e`](https://archive.softwareheritage.org/swh:1:rev:526968d70d95bc6316ec8b49841e7baae05fce1e/)

Cite the software with [CITATION.cff](CITATION.cff), together with the NOAA datasets and archive paper named in [docs/RIGHTS.md](docs/RIGHTS.md).

Built by [Koray Öner](https://korayoner.dev/).
