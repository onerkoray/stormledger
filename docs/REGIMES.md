# Historical measurement regime atlas · Study 10

[Interactive atlas](../public/index.html#regimes) · [Research note](../public/regimes.pdf) · [Evidence register](../data/regime_events.json) · [Credits and use](RIGHTS.md)

## Scope

This exploratory study asks whether the current archive contains fields for storms earlier than a documented practice change. A historical record has an observation time, an analysis history and a publication date. The current file alone rarely identifies all three. Dates in the register anchor a diagnostic. No date is estimated by fitting a break to the observations.

The selection covers eight institutions and eleven series. Selection was purposive, guided by accessible dated evidence, available fields and Study 09. It is neither exhaustive nor preregistered. The display groups providers by their operating region. No geographic clipping or basin reassignment is applied. The two NHC series domains are selected by provider key. Other providers can report beyond their usual regions. The South Atlantic has no dedicated entry.

### Provenance of dates and diagnostic meaning

Every [register entry](../data/regime_events.json) contains an identifier, agency, domain, evidence class, inclusive transition years, diagnostic, unit, qualification, source locator and URL. Links were reviewed on 16 December 2026. The references date different kinds of changes. An institution's designation is weaker evidence about a measurement than an explicit conversion change.

| Key | Anchor and evidence | Quantity examined |
|---|---|---|
| hko | [HKO](https://www.hko.gov.hk/en/education/tropical-cyclone/classification-naming-characteristics/00145-tropical-cyclone-classification.html), 2009 | Percentage ST or SuperT among reported HKO_CAT. STS is excluded from the numerator. |
| cma | [Typhoon Committee Newsletter 18, p. 7](https://www.typhooncommittee.org/docs/NewsletterPDF/No_18_TC%20Newsletter%202006.pdf#page=7), 15 June 2006 | Percentage CMA_CAT 5 or 6 among nonblank labels. |
| imd | [IMD Annual Report 2015, Table 4 discussion](https://metnet.imd.gov.in/docs/imdnews/ar2015.pdf#page=83) | Percentage ESCS among reported NEWDELHI_GRADE. Retain the literal code, even though the NOAA field guide does not list it. |
| tokyo | [JMSJ 2023, introduction](https://doi.org/10.2151/jmsj.2023-025), 1987 | Mean TOKYO_PRES at exactly 50 kt. This proxy does not identify any particular conversion table. |
| reu | [Velden et al. 2006, regional supplement](https://doi.org/10.1175/BAMS-87-9-Velden), 1999–2000 | Mean REUNION_WIND at REUNION_CI equal to 4.0. Both transition years are excluded. No rescaling. |
| bom | [Australian Bureau of Meteorology, discussion of central pressure](https://www.bom.gov.au/cyclone/history/database/OTCR-JIP_FinalReport_V1.3_public.pdf#page=90), 2007 | Percentage with BOM_PRES_METHOD 6 among valid pressure reports. Any equation can generate this code. Missing methods stay in the denominator. |
| nadi | [Fiji Meteorological and Hydrological Services](https://adila.met.gov.fj/tropical-cyclone/), 1995 | Institutional designation only. Percentage NADI_CAT 1–5 at wind of at least 34 kt. Missing and nonpositive codes stay in the denominator. |
| atl34, pac34 | [Atlantic](https://www.nhc.noaa.gov/data/hurdat/hurdat2-format-atl-1851-2021.pdf) and [Pacific](https://www.nhc.noaa.gov/data/hurdat/hurdat2-format-nencpac-1949-2021.pdf) HURDAT2 format, 2004 | Percentage with at least one positive USA_R34 quadrant at wind of at least 34 kt. |
| atlrmw, pacrmw | Same guides, 2021 | Percentage with positive USA_RMW at wind of at least 34 kt. NOAA documents exceptions near historical US landfalls. |

## Population and measures

Use the exact [NOAA NCEI IBTrACS v04r01 since1980 CSV](../data/source.json) dated 13 December 2026. Take **UTC calendar years 1980–2024** from ISO_TIME rather than SEASON, TRACK_TYPE main and aggregate NATURE TS. Use original O or V reports in one-based IFLAG positions 1, 2, 3, 4, 6, 7, 8 and 9 for USA, Tokyo, CMA, HKO, New Delhi, La Réunion, BOM and Nadi. USA_AGENCY must be hurdat_atl or hurdat_epa as appropriate. No WMO composite is used. Valid pressures are 850–1050 hPa, winds 1–300 kt before diagnostic-specific restrictions. Units and code meanings follow the [NOAA dictionary](https://www.ncei.noaa.gov/sites/default/files/2025-09/IBTrACS_v04r01_column_documentation.pdf), especially columns 17–18, 27–30, 41, 57, 62, 78 and 128. Missing and zero radii are both nonpositive. Neither implies zero storm size.

Class frequencies reflect storm mix, duration, coverage, revisions and classification. Missing intensity codes affect the denominator. Fixed CI and wind values can select different storms as estimation and rounding change. Several agencies may analyse the same storm. Never sum denominators across series to count distinct storms. This is a frozen-edition audit and does not establish what appeared in an original advisory.

### Annual cells and contrasts

For each series, UTC year and storm identifier (SID), sum the diagnostic values and count eligible reports. For percentages the value is a 0/1 indicator. For physical units it is a measured quantity. Store the sum of within-SID means at twelve decimal places per year alongside the total sum, count of reporting storm-years and report count. Annual estimates follow the same formula as window estimates.

- **Equal storm-years.** Divide the sum of within-SID-year means by the number of contributing SID-year cells. A storm crossing New Year can contribute twice.
- **Equal reports.** Divide the sum of diagnostic values by report count. This weights long or frequently sampled storms more.
- Multiply proportions by 100. Compute the later estimate minus the earlier estimate before display rounding. Rate changes use percentage points. No contrast is drawn between providers' scales.
- For a transition from year a through b, omit every year in [a,b]. For width w use [a−w,a−1] and [b+1,b+w]. Widths are 3, 5 and 10. Default to five, except three for the two 2021 boundaries. Do not shorten a window at a file edge. Require three observed years and ten storm-years per side. These descriptive floors were chosen for this study. They do not guarantee precision. Missing annual data are excluded, without imputation. An out-of-range window takes precedence over a sparse one.
- For each supported comparison, delete one observed year from either side at a time and recompute the difference over all remaining observations. Apply the eligibility rule to the full window only. Report the minimum and maximum. This diagnoses dependence on individual years. There is no sampling interval, causal interpretation or significance test.

Of 66 possible specifications, 48 meet the display rule. Some alternatives are strongly dependent. For La Réunion, at CI 4.0, the storm-year means in 1994–1998 and 2001–2005 are 52.42 and 57.33 kt. The positive direction holds under all six specifications. The [Study 09](REUNION.md) comparison concerns agreement across publications. The two analyses share an archive and cannot serve as independent replications.

## Checks against native publications

Use the 40 HKO annual CSVs and the two NHC HURDAT2 files locked in [agency_sources.json](../data/agency_sources.json). Read only the feeds HKO, ATL and PAC. The HKO counts cover all agency rows by UTC year in 1985–2024. Validate yearly totals against [Study 08](AGENCIES.md). HKO counts do not imply one-to-one matching with the main-track sample. In the current annual publications 1,965 of 16,526 pre-2009 rows carry ST or SuperT. This shows the labels also exist outside the combined archive.

For each NHC channel require 34–300 kt separately on both sides. Join exactly by source channel, eight-character ATCF storm identifier and UTC including minutes. Reject duplicate keys on either side. Keep only paired rows. The direct files need no independent storm-type filter. For R34 take any positive value across the four quadrant fields, for RMW take a positive final field. Record two binary availability indicators, without asking whether magnitudes agree. The IBTrACS side still requires main TS and O/V. Check calculations on the [annual pairing table](../data/regime_radii.csv). In the paired audit, before 2021, 5,493 Atlantic and 5,616 Pacific RMW reports are positive only in IBTrACS. The 96 Atlantic pairs with positive entries on both sides cannot all be attributed to any one process from these data. Beginning in 2021 all 1,307 Atlantic and 1,064 Pacific pairs have positive entries in both publications. This comparison includes the start year. The before/after estimates exclude it.

### An unusually early label

The isolated early ESCS result deserves manual scrutiny. For SID 1982309N12066 at 12 UTC on 8 November 1982 the sixth flag is O. Four later rows with the same grade that day have P at that position and are ineligible. This query on the locked file illustrates why the flag matters. The evidence does not resolve the origin of the earlier grade.

```sql
SELECT ISO_TIME, IFLAG[6] AS imd_flag, NEWDELHI_GRADE,
       IFLAG[6] IN ('O','V') AS eligible
FROM read_csv('local/validation/ibtracs.csv', header=true, all_varchar=true)
WHERE SID = '1982309N12066' AND NATURE = 'TS'
  AND TRACK_TYPE = 'main' AND NEWDELHI_GRADE = 'ESCS'
ORDER BY ISO_TIME;
```

## Files and reproduction

| Table | Meaning |
|---|---|
| [regime_annual.csv](../data/regime_annual.csv) | 495 series-years. storm_years and reports count support. total and sum_means are the unscaled numerators. Zero reports means no estimate. |
| [regime_history.csv](../data/regime_history.csv) | Earliest eligible year and earliest positive occurrence for binary measures. Prior counts exclude the transition. check_type distinguishes native HKO from paired NHC counts. Blank means inapplicable. |
| [regime_hko.csv](../data/regime_hko.csv) | All annual reports and those marked ST or SuperT. |
| [regime_radii.csv](../data/regime_radii.csv) | 180 series-years. paired = both + archive_only + native_only + neither. Archive denotes IBTrACS. |
| [regime_windows.csv](../data/regime_windows.csv) | Series × width × weight. Observed years and storm-year counts, status (ok, sparse or outside), estimates, signed difference and omission range. Blank estimates are withheld. |

From the release root with Python 3.12, run `python tests/test_regimes.py` and `python scripts/regimes.py` offline. They verify definitions and invariants, rebuild the history, contrasts and explorer bundle from the three base tables and compare bytes. To check the full file manifest and catalogue use the procedures in the README.

For an independent input check install Rust 1.85+ and `python -m pip install -r requirements-research.txt`. After reviewing [source conditions](RIGHTS.md), run `python scripts/regimes.py --sources local/validation`. Missing source files are fetched anonymously. Exact checksums are required, so later upstream replacements can require an existing local copy. Rust aggregates private source rows. DuckDB reads the archive separately, compares every one of 7,428 series–year–SID cells in both directions and joins NHC source records. Native checks are additional publication comparisons. They are not independent observations of the weather. No raw source file or per-storm intermediate is distributed with this study.

The explorer runs offline. To regenerate its TypeScript bundle run `npm ci` then `npm run build`. For the PDF and browser checks install Playwright 1.62.0 with Chromium and run `python scripts/regime_paper.py` and `python tests/browser.py`. Tables and the figure are rendered from release data. Review narrative text and sources before using a different snapshot.
