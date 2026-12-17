# Source and reuse register

Review date 15 December 2026. This project is independent and has no institutional affiliation or endorsement. This inventory records the distribution choices for this edition. It offers no legal warranty.

## Primary observations

Gahtan, J., Knapp, K. R., Schreck, C. J. III, Diamond, H. J., Kossin, J. P., & Kruk, M. C. (2024). *International Best Track Archive for Climate Stewardship (IBTrACS) Project, Version 4r01*. NOAA National Centers for Environmental Information. Since1980 CSV, primary tropical records, seasons 1980–2024. [DOI 10.25921/82ty-9e16](https://doi.org/10.25921/82ty-9e16). Accessed 15 December 2026.

Knapp, K. R., Kruk, M. C., Levinson, D. H., Diamond, H. J., & Neumann, C. J. (2010). The International Best Track Archive for Climate Stewardship (IBTrACS). Unifying tropical cyclone best track data. *Bulletin of the American Meteorological Society*, 91, 363–376. [DOI 10.1175/2009BAMS2755.1](https://doi.org/10.1175/2009BAMS2755.1).

- [NOAA product and citation guidance](https://www.ncei.noaa.gov/products/international-best-track-archive)
- [NCEI record C01552 including access and use constraints](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc%3AC01552/html)
- [Column documentation](https://www.ncei.noaa.gov/sites/default/files/2025-09/IBTrACS_v04r01_column_documentation.pdf)
- [Source lock and download locations](../data/source.json)

The NCEI record requests the two citations above. NOAA and NCEI provide no assurance of accuracy, reliability, completeness or fitness. Users are responsible for judging suitability. The public CSV and dated archive were downloaded without registration. Their availability is subject to change.

A blanket license for all original contributor records was not established. No raw archive, per-agency pressure series, original track coordinates, report scans or agency artwork are redistributed here. The analytical tables include source keys, names, UTC, flags, provider labels, derived differences, distances, classification splits and aggregate statistics. These elements retain their provenance. No standalone CC0, MIT or other blanket license for database contents is asserted. Review source and applicable database rights before public redistribution, particularly for bulk extracts. Users can acquire the locked source directly from NOAA. No contact with individual reporting agencies is part of the workflow.

## Prior work and case verification

- Knapp et al. (2013). [A Pressure-Based Analysis of the Historical Western North Pacific Tropical Cyclone Intensity Record](https://rammb.cira.colostate.edu/resources/docs/knapp_etal_2013.pdf). *Monthly Weather Review* 141, 2611–2631. Rationale for examining pressure.
- Schreck, Knapp & Kossin (2014). [The Impact of Best Track Discrepancies on Global Tropical Cyclone Climatologies using IBTrACS](https://doi.org/10.1175/MWR-D-14-00021.1). *Monthly Weather Review* 142, 3881–3899. Context for selection effects.
- [JMA annual report for 2013](https://www.jma.go.jp/jma/jma-eng/jma-center/rsmc-hp-pub-eg/AnnualReport/2013/Text/Text2013.pdf) and [Hong Kong Observatory annual report](https://www.hko.gov.hk/en/publica/tc/files/TC2013.pdf). Context for Haiyan. The simultaneous numbers in the paper are taken from the exact NOAA record, not a comparison of peak report times.

The cutoff at 950 hPa, the stricter 100 km rule and the three-source analysis are project choices. The paper and graphs are newly prepared, AI-assisted working materials. Prior studies are not presented as StormLedger discoveries.

## Edition 0.2.0 wind supplement

Harper, B. A., Kepert, J. D., & Ginger, J. D. (2010). [Guidelines for Converting Between Various Wind Averaging Periods in Tropical Cyclone Conditions](https://www.systemsengineeringaustralia.com.au/download/WMO_TC_Wind_Averaging_27_Aug_2010.pdf). World Meteorological Organization. See the storm-wide maximum wind discussion and Appendix E. The two factors are used as sensitivity scenarios. A numerical distance screen is a project choice. No guidance text, graphics or source PDFs are bundled.

Wind fields come from the same NOAA edition as the pressure study. The distributed supplement contains identifiers, coverage counts, derived ranks, peak timing differences, tie bounds and group estimates. The raw file and private wind_inputs.csv are excluded. The source lock and third-party rights review above remain applicable. The AI-assisted second research note is an exploratory draft.

## Trend supplement

Note 03 reuses the locked NOAA subset. Only counts, aggregate wind means for at least three matched storms per season, diagnostics and fitted statistics are added. Both local wind intermediate files are excluded from distribution. The 1987 observing context and methods are cited in [TRENDS.md](TRENDS.md). Figures are original, generated from the derived tables. No papers, provider graphics or historical reports are copied. Source conditions and the limits above apply to the new tables and embedded data. The note is an AI-assisted research draft without external peer review.

## Archive revisions supplement

The following sources were accessed on 15 December 2026. See [editions.json](../data/editions.json) for exact filenames, SHA-256 fingerprints and column dictionaries.

- Knapp, K. R., Applequist, S., Diamond, H. J., Kossin, J. P., Kruk, M. & Schreck, C. (2010). NCDC International Best Track Archive for Climate Stewardship (IBTrACS) Project, Version 3. NOAA NCEI. [DOI 10.7289/V5NK3BZP](https://doi.org/10.7289/V5NK3BZP). Version 03r09 main-track source-specific netCDF fields through season 2015. [Metadata, use constraints and citation](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc%3AC00834/html).
- Knapp, K. R., Diamond, H. J., Kossin, J. P., Kruk, M. C. & Schreck, C. J. (2018). International Best Track Archive for Climate Stewardship (IBTrACS) Project, Version 4. NOAA NCEI. [DOI 10.25921/82ty-9e16](https://doi.org/10.25921/82ty-9e16). Version 04r00 ALL CSV created 28 May 2024. Main-track subset through 2022, restricted to 2015 for the legacy comparison.
- Gahtan et al. (2024), cited above. Version 04r01 ALL CSV created 13 December 2026, main-track subset through 2022. The Version 4 DOI is shared. Cite the edition, creation date and subset alongside the DOI to disambiguate these inputs.
- The [NOAA version history](https://www.ncei.noaa.gov/products/international-best-track-archive), [technical details](https://www.ncei.noaa.gov/sites/default/files/2025-04/IBTrACS_version4r01_Technical_Details.pdf) and [v04r01 change log](https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/doc/IBTrACS_v04r01_change_log.txt) provide context. The log is mutable. Its SHA-256 on access was `06b0924ca9ad8c4b8a1695118c4b2cbdaeb2cd1381cb83db481630b158504588`.

Cite the Knapp et al. (2010) archive paper above in addition to the datasets. Note 04 contains original figures and is an AI-assisted working draft. Distribution includes report identifiers, times, names where available, signed changes, classification changes, eligibility counts and summary statistics. Raw inputs, absolute values, normalized intermediates, source documents and agency logos are excluded. The same provenance, liability and downstream reuse limitations apply. No license for all contributor data has been inferred from anonymous access. SciPy and NumPy are optional build dependencies and are not bundled.


## Identity supplement

Review date 16 December 2026. Note 05 reuses both Version 4 ALL archives cited above and the same 1851–2022 main-track window. The exact source bytes were retrieved again on 16 December 2026 and checked against the original locks. The edition-specific serial number and name files within those archives were inspected as context for the Sagar and Mekunu example. They are not redistributed or required as inputs to the matching algorithm.

The supplement distributes identifiers including ATCF references, names, basin labels, track role summaries, derived overlap dates, distance quantiles, classification counts and analytical differences. No track coordinates, complete source rows or original intensity series are supplied. These elements retain their provenance. The software license does not grant blanket rights over third-party records. Source conditions, attribution and the limitations above still apply. No agency has certified these inferred links. The working paper is AI-assisted and has not undergone external peer review.

## Software and typography

The MIT license covers original program code only. The interface and the paper templates use the Inter and JetBrains Mono variable fonts (Latin and Latin Extended subsets) as distributed by Fontsource, shared with the other korayoner.dev projects. Their SIL Open Font License 1.1 texts accompany them: [Inter](../public/assets/fonts/OFL-Inter.txt) and [JetBrains Mono](../public/assets/fonts/OFL-JetBrainsMono.txt). The mark and charts are original SVG. TypeScript, Playwright, Chromium, DuckDB and the Rust toolchain are development dependencies and are not bundled. The research notes use the same Inter Latin file, byte for byte the one earlier editions shipped as `inter.woff2`, and Liberation Serif, which is not bundled and is covered by the [Liberation Fonts license](https://github.com/liberation-fonts/liberation-fonts/blob/main/LICENSE).

## Atlas supplement

Reviewed 16 December 2026. Note 06 uses the same NOAA since1980 file and retains the source conditions above. The atlas adds grid bounds, sample sizes, summary statistics, season aggregates and contrasts. The packaged distribution excludes the NOAA input and the intermediate containing individual positions. No original satellite image, storm track layer or third-party map tiles are included.

Made with [Natural Earth](https://www.naturalearthdata.com/). The unlabelled outlines come from the 1:110m physical land polygons, version 4.1.0. [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/) place the data in the public domain. See the [download and hash](../data/land.json). The build extracts polygon rings, rounds vertices to two decimal places, reverses latitude for SVG and clips the display. Country boundaries and place labels are absent. Outlines provide context only and are unsuitable for navigation, territorial delineation or distance calculations. The project's software license does not alter source terms. This source review is not a jurisdiction-specific publication clearance.

Historical observing milestones are sourced in [the methods](ATLAS.md). The cited reports are not bundled. The authors of those reports did not validate the atlas.

## Source validation supplement

Reviewed 16 December 2026. Study 07 reuses the NOAA since1980 v04r01 snapshot, the May 2024 v04r00 ALL file and the prior citations above. The statistical checks are original computations. This edition also uses the agency publication below.

Created by StormLedger based on [RSMC Best Track Data (Text), Japan Meteorological Agency](https://www.jma.go.jp/jma/jma-eng/jma-center/rsmc-hp-pub-eg/besttrack.html), retrieved 16 December 2026. The project parsed, normalized and compared selected observations, then computed aggregate agreement and derived exception indicators. These edits and analyses are the project's own work. They have not been prepared, reviewed or endorsed by the Government of Japan or JMA.

- [JMA website terms](https://www.jma.go.jp/jma/en/copyright.html) point to Public Data License Version 1.0, subject to specific notices, third-party rights and exclusions. Preserve the source URL and identify modifications when reusing these results. No artwork or government identifiers are supplied.
- [Record format](https://www.jma.go.jp/jma/jma-eng/jma-center/rsmc-hp-pub-eg/Besttracks/e_format_bst.html) and [input lock](../data/jma.json). The JMA ZIP, text reports and raw coordinates are excluded. Download is anonymous. No agency contact is part of the build.
- The data catalogue records the files used by each table. The project does not grant a blanket license over source observations. The MIT license applies only to original code. This record is a documented source review, not a legal guarantee.

## Agency source supplement · 0.8.0

Reviewed 16 December 2026. Study 08 reuses the NOAA NCEI and JMA citations and conditions above. The project also compares four additional publications. See the [file manifest](../data/agency_sources.json) and the [field protocol](AGENCIES.md). The release provides analytical counts, sums and contrasts. Neither raw agency files nor the local channel extract are distributed. Code licensing does not override source terms. No reporting agency has endorsed this study.

- **Hong Kong.** Derived by StormLedger from the [Tropical cyclone best track data (post analysis)](https://data.gov.hk/en-data/dataset/hk-hko-rss-tropical-cyclone-best-track-data), Hong Kong Observatory via DATA.GOV.HK, annual CSV files 1985–2024. The Government of the Hong Kong Special Administrative Region and relevant organisations retain their intellectual property rights in the data. Preserve acknowledgement of the Government, Hong Kong Observatory and DATA.GOV.HK. [Terms](https://data.gov.hk/en/terms-and-conditions) include attribution, ownership acknowledgement, an indemnity provision concerning infringement claims and warranty limitations. Review those terms before downloading or reusing the inputs. The project does not place them under MIT or CC0.
- **Southwest Indian Ocean.** Calculations by StormLedger using [Météo-France, RSMC La Réunion, southwest Indian Ocean cyclone history](https://www.data.gouv.fr/datasets/historique-des-cyclones-tropicaux-du-sud-ouest-de-locean-indien), CSV updated 31 August 2026, via data.gouv.fr. [Open Licence 2.0](https://www.etalab.gouv.fr/wp-content/uploads/2018/11/open-licence.pdf). Preserve attribution and the source update date. Coordinate rounding is a StormLedger sensitivity calculation.
- **Atlantic and Pacific.** Source data from [NOAA National Hurricane Center, HURDAT2](https://www.nhc.noaa.gov/data/), Atlantic edition dated 4 April 2025 and Northeast and North Central Pacific edition dated 17 March 2025. See the [NWS disclaimer](https://www.weather.gov/disclaimer). NWS material has a public-domain default subject to specific notices and other source rights. No ownership of the original NWS data is claimed. Normalisation and comparisons are project work and are not official NOAA products. No agency logos are used.
- **Australian publication.** The Bureau of Meteorology's separate direct database is excluded. Its [general copyright conditions](https://www.bom.gov.au/copyright) restrict uses outside personal or internal use unless a separate authorisation applies. No separate distribution permission was assumed. Existing historical studies using the IBTrACS BOM channel remain distinct from any direct-source validation.

All direct links and hashes identify the inputs used, not a guarantee of permanent availability. This register documents the source review and is not a legal opinion.

## La Réunion supplement · 0.9.0

Study 09 uses the same Météo-France RSMC La Réunion CSV (southwest Indian Ocean cyclone history, updated 31 August 2026, Open Licence 2.0) and NOAA NCEI IBTrACS v04r01 file credited above. The subset includes all original REUNION track roles in 1987–2024. Credit both data providers, retain the Météo-France update date and cite the NOAA data and archive paper. This release adds aggregate calculations, visualizations and a research note. Neither agency has approved the pairing bounds, rounding or experimental wind scaling. No third-party source archive, paper, logo or publisher figure is bundled with Study 09. The [protocol](REUNION.md) links to the cited publications. Code licensing does not replace provider conditions.

## Historical regime atlas · 0.10.0

Study 10 reuses the cited NOAA NCEI IBTrACS v04r01 archive, HKO post-analysis files and NHC HURDAT2 editions from Study 08. Derived by StormLedger from tropical cyclone best-track information supplied by the Hong Kong Observatory via DATA.GOV.HK. The Government of the Hong Kong Special Administrative Region and relevant organisations retain their intellectual property rights. Retain HKO, Government and NOAA credits, agency terms above and the linked [evidence register](../data/regime_events.json) when reusing the tables. Reuse of the separate Météo-France publication in Study 09 continues under that study's terms.

The register contains original summaries and links to published evidence. It does not reproduce external charts, documents, logos or an independent Australian database. The Australian, Japanese, La Réunion, Fijian, Chinese and Indian diagnostics in Study 10 use their IBTrACS channels. Direct comparisons in this study are limited to HKO and NHC. No endorsement is implied. These source notes are not a legal opinion.

## Structural break observatory · 0.11.0

Study 11 analyses StormLedger's derived Study 10 annual tables. The upstream archive, HKO and NHC credits and conditions above remain applicable. No additional third-party data, figures, papers or logos are included. Reuse the numerical results with the data edition, analysis settings and original source acknowledgements. The [protocol](BREAKS.md) links to methodological references. The statistical results are the project's exploratory calculations and do not represent findings issued by the source agencies.

## Historical data reliability · 0.12.0

Study 12 reuses the NOAA NCEI IBTrACS v04r00 and v04r01 inputs, the JMA best track, the Hong Kong Observatory annual files via DATA.GOV.HK, the Météo-France La Réunion archive updated 31 August 2026 via data.gouv.fr (Open Licence 2.0), and NOAA NHC HURDAT2. Retain the citations, ownership notices, dates and applicable terms above. See [Study 12](RELIABILITY.md) for the transformations and technical sources. No new direct Australian, Chinese, Indian or Fijian archive is distributed or claimed as validated. These channels come from IBTrACS.

The six new tables contain derived counts, sums and diagnostics. Direct files, raw ALL files and intermediate location records are excluded. The software license covers original code. It does not grant rights to source material. The downloadable package and its standard tests require no provider sign-in or correspondence. Rebuilding from providers depends on the continued availability of the exact releases and the applicable terms at access time.
