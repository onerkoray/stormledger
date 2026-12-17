# Structural break observatory · Study 11

[Offline explorer](../public/index.html#breaks) · [Research note](../public/breaks.pdf) · [Study 10 protocol](REGIMES.md) · [Source conditions](RIGHTS.md)

## Research question

Where is the strongest rank separation in each of eleven annual series, and how sensitive is that location to sampling, chronology and publication? The scan reads the annual values without using historical dates. Only after scoring and randomization does the program open the [historical evidence register](../data/regime_events.json). We previously examined the series and their documented dates in Study 10. This is a retrospective exploratory analysis. Programmatic separation of the dates does not constitute a blind experiment, preregistration or external validation.

### Annual values

Input is [regime_annual.csv](../data/regime_annual.csv), calculated from the December 2026 NOAA NCEI IBTrACS v04r01 snapshot under the [Study 10 selection](REGIMES.md). Window boundaries are UTC years. The variables include reporting availability, grades, pressure at a fixed wind and wind at a fixed intensity code. They are not homogeneous measures of cyclone activity.

- Primary value per year = sum_means / storm_years. Each reporting storm receives equal weight within the year. An alternative uses total / reports. Multiply proportions by 100. Report percentages in percentage points when differenced. Tokyo pressure uses hPa and La Réunion wind uses knots.
- Use six decimal places in final annual units. Compare integer millionths with nearest-even rounding to avoid treating numerical residue as a rank distinction. For both weights the year is the unit of the scan. Longer-lived storms have greater influence under report weighting within years. Storms can cross calendar boundaries.
- Never fill gaps. Choose the longest consecutive sequence with at least one qualifying storm per year. Ties go to the earlier run. Require at least 18 years for inclusion in the eleven-series family. The release fails closed if the family becomes incomplete. IMD has 37 observed years but uses 1996–2024 after a six-year gap. La Réunion starts in 1981 and Nadi in 1994. The remaining series start in 1980.

## A restricted Pettitt scan

Adapt [Pettitt (1979)](https://doi.org/10.2307/2346729) to one retrospective split with a minimum of six observed years per side. For ordered annual values x₁ … xₙ, candidate k leaves k observations before and n − k after. The split is labelled by **year k + 1**, the first year of the later period.

$$
U_k = \sum_{i=1}^k \sum_{j=k+1}^n \operatorname{sgn}(x_i-x_j)
= 2\sum_{i=1}^k R_i - k(n+1), \qquad K=\max_{6\le k\le n-6}|U_k|.
$$

Ranks R are one-based and averaged within ties. The Rust implementation sums pairwise signs. SciPy supplies midranks to a separate Python implementation. A negative U indicates that later values more often exceed earlier values. Changes in means use later minus earlier. Their sign need not agree with a rank contrast. Output retains every maximizing year. The earliest is the display default. A zero maximum has no selected year. The user may inspect any eligible split. The p-value always refers to the maximum over the full search.

The estimated mean gap is descriptive and selected on these same observations. It is vulnerable to selection bias. A gradual increase can produce exactly the same maximum as a sharp jump. For example, 20 successive increasing integers and ten zeros followed by ten ones both give K = 100. A single split can conceal multiple transitions. See [Lund et al. (2023)](https://doi.org/10.1175/JCLI-D-22-0954.1) on sensitivity to trend and serial dependence.

## Randomization and adjustment

The working null is invariance of the annual sequence to permutations of its complete blocks, conditional on any fixed remainder. Keep the order inside each block. This preserves short stretches of observations but does not preserve dependence across all adjacent years. Unequal observation counts, smooth trends, changes in variance, long memory and time-varying observing practice can invalidate exchangeability. There is no general claim of exact calibration for weather records.

1. For the primary model divide the sequence into three-year blocks, keeping the leading n mod 3 years fixed. The most recent complete block ends in 2024. The block length is a sensitivity choice, not an estimate of a physical correlation scale.
2. Recompute K over every eligible split in every reordered sequence. Count maxima greater than or equal to the observed K. For up to eight full blocks enumerate every permutation of labelled blocks, including the identity. The exact p-value is the fraction meeting this criterion. Repeated values retain their multiplicities.
3. With nine or more blocks draw 49,999 independent random orders with replacement. Use (exceed + 1) / 50,000, following the randomization principle in [Hemerik and Goeman (2018)](https://doi.org/10.1007/s11749-017-0571-1). The resolution is 0.00002 and zero exceedances do not mean zero probability. Use NumPy 2.3.5, PCG64 seeded by 20261216 plus the number of complete blocks, and Generator.permuted on rows of zero-based int16 block labels. Reuse the order matrix for equal block counts. Reported simulation results have Monte Carlo error.
4. Apply [Holm (1979)](https://www.jstor.org/stable/4615733) within the eleven primary tests. Sort raw p-values ascending. For rank i starting at one, multiply by 12 − i, take the running maximum and cap at one. Report adjusted values at or below 0.05. Under valid marginal tests the method allows dependent series. It cannot repair a mis-specified permutation null.
5. Repeat adjustment separately for each alternative. The alternatives use individual years, five-year blocks, three-year blocks with the remainder fixed at the end, and three-year blocks with report weights and leading remainder. The two remainder placements coincide when n is divisible by three. There is no joint error control for selecting a preferred model across all 55 outputs. The alternatives are sensitivity checks.

## Other sensitivity checks

- Omit each year in turn from the primary run and rescan the remaining ordered values, retaining the six-observation floor. This deliberate deletion may create a one-year hole. Use the next observed calendar year for the right side. Summarise earliest maxima by their range. It is not a confidence interval.
- Fit an ordinary least-squares line with intercept over the complete primary run. Apply the same rank scan to its residuals rounded to integer millionths. This diagnostic can also remove part of a true level change. No residual p-values are claimed.
- Reduce the minimum per side to four years for a separate location check. A 2021 split is then eligible at the very edge, while the main scan ends at 2019. The Fiji designation in 1995 is too early for the main Nadi scan. Outside-range anchors receive no offset. For a multi-year transition use zero within the interval and signed calendar distance to the closest boundary outside it.
- Rebuild the longest run with annual floors of 1, 3, 5 or 10 storms. This may change both sample and historical period. Reapply the minimum of 18 years. A short sequence gets a blank split. No inference is attached to these alternatives.
- Repeat the descriptive scan on [paired NHC records](../data/regime_radii.csv). Both publications use the same yearly denominator of pairs for each field. For IBTrACS take both plus archive_only. For HURDAT2 take both plus native_only. Divide each numerator by paired and multiply by 100. The [HKO check](../data/regime_hko.csv) uses 100 × marked / reports in 1985–2024, a different population from the main track sample. These are publication comparisons using shared material. They are not independent tests.

## Findings and qualifications

Six series meet the primary threshold. The four wind-radius availability series also meet it with five-year blocks. The India grade and La Réunion wind series no longer do. The fact that a series meets a threshold does not validate its institutional date. In both NHC domains the paired 34 kt diagnostic has its first maximum in 2002 in IBTrACS, with two tied maxima, versus a unique 2004 maximum in HURDAT2. Neither timing nor the existence of a field identifies its data lineage.

For La Réunion, the selected 2000 split separates means of 51.870906 and 57.685991 kt at CI 4.0, a 5.815086 kt difference calculated before rounding. Study 10 reported 4.908864 kt using two five-year periods and equal storm-years pooled within each period. The estimands and windows differ. Study 11 gives equal weight to calendar years. At three storms per year, the longest run becomes 1999–2024 and its earliest maximum is 2016. At five, it is too short. A straight-line detrending moves the primary maximum to 2012. The history of measurement practice remains a hypothesis to examine, not a causal conclusion.

## Released tables

| File | Rows | Content |
|---|---:|---|
| [break_annual.csv](../data/break_annual.csv) | 495 | Annual values by weighting, storm-year and report counts, inclusion in the main run. An empty value is distinct from a measured zero. |
| [break_profile.csv](../data/break_profile.csv) | 686 | Series × weighting × eligible first year of the later interval. Left and right support, signed U, maximum indicator, means and difference. |
| [break_tests.csv](../data/break_tests.csv) | 55 | Block length, weight, fixed end, complete groups, remainder, exact or Monte Carlo method, orders, exceedances, raw and adjusted p-values and threshold indicator. |
| [break_summary.csv](../data/break_summary.csv) | 11 | Main run boundaries, search range, first maximum, number of maxima, K, mean gap, omission range and count, alternative locations, documentary interval and offset. |
| [break_native.csv](../data/break_native.csv) | 9 | Paired archive and agency checks, report counts, primary and four-year first maxima and K. |
| [break_support.csv](../data/break_support.csv) | 44 | Annual storm floor, eligible years, longest run, status, first maximum and tie count. |

## Reproduction

From the project root install the pinned [research dependencies](../requirements-research.txt) in Python 3.12. No new raw archive is needed. Rust 1.85+ is required for the audit command. The bundled explorer does not need any of these tools.

```sh
python tests/test_breaks.py
python scripts/breaks.py
python scripts/breaks.py --audit
```

The first command covers ties, monotone transformations, synthetic steps and trends, short records, fixed remainders, support and published examples. The second rebuilds six CSVs and the offline payload and compares bytes. The audit runs the direct Rust comparison on Study 10 annual cells, checks the results and selected means against SQL, reconstructs every permutation count using pairwise signs and reverse suffix sums, and checks adjusted p-values with SQL window functions. It reuses the random order stream by design.

To start from original files, first run `python scripts/regimes.py --sources local/validation` as documented in [Study 10](REGIMES.md). Source restrictions, file hashes and retrieval limits are unchanged. The optional figure and PDF build uses Playwright 1.62.0 with Chromium and `python scripts/break_paper.py`. The browser suite is `python tests/browser.py`. Interpretive text is edition-specific and requires review before reusing the pipeline with new inputs.
