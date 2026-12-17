# Changelog

Each edition adds one study and keeps the earlier ones unchanged. [docs/STUDIES.md](docs/STUDIES.md) holds the full account of every study.

## 0.12.1 · 16 December 2026 · publication

No table, figure or study result changed; the data edition stays 0.12.0.

- **Shared design.** The explorer uses the korayoner.dev family layer (`public/assets/family.css`): Inter and JetBrains Mono served locally, the shared palette, a 56-pixel top bar, the author credit and a footer linking the source code and other projects. The theme now follows the system setting until the reader chooses one.
- **Content-Security-Policy.** The page carries a policy that allows only its own scripts, styles, fonts and images. Views no longer write inline style attributes; computed sizes and colours go through the CSSOM. Checked in Chromium and Firefox, from a file and over HTTP, in every view.
- **Sharing and hosting.** Open Graph metadata and a sharing card drawn from `data/pairs.csv` (`scripts/social.py`). A Pages workflow publishes `public/` at stormledger.korayoner.dev after the checks pass.
- **Repository.** The README leads with the question, the findings and one table of the twelve studies; the edition-by-edition account moved to `docs/STUDIES.md`. CI actions are pinned to commit hashes. `scripts/verify.py` fails when a file is missing from `SHA256SUMS`, and `tests/test_site.py` checks the page policy, metadata and credit. Added this changelog, CONTRIBUTING.md and Zenodo metadata.

## 0.12.0 · 16 December 2026

Study 12, historical data reliability observatory: eleven diagnostics separating data presence, sample support, agreement with an agency publication and changes between archive editions.

## 0.11.0

Study 11, structural break observatory: rank-based break scans of the Study 10 annual series under five randomization settings, with Holm adjustment.

## 0.10.0

Study 10, historical measurement regime atlas: dated practice changes for eight agencies and eleven series compared with what the archive shows.

## 0.9.0

Study 09, La Réunion and historical wind conventions.

## 0.8.0

Study 08, agency source comparison: Hong Kong Observatory, Météo-France La Réunion and both NHC HURDAT2 series.

## 0.7.0

Study 07, source validation of Tokyo values against the JMA publication, and the cross-basin period comparison.

## 0.6.0

Study 06, historical cyclone atlas of position, pressure, wind and displacement disagreement.

## 0.5.0

Study 05, storm identity across IBTrACS releases.

## 0.4.0

Study 04, archive revisions across three IBTrACS releases.

## 0.3.0

Study 03, sensitivity of wind-gap trends to the first season and the matched sample.

## 0.2.0

Study 02, peak-wind rankings and wind-averaging conventions.

## 0.1.0

Study 01, simultaneous central pressure comparisons.
