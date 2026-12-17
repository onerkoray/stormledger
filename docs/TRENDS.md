# Wind trend protocol 03

StormLedger 0.3.0 · 15 December 2026 · [Research note](../public/trend.pdf) · [Source and reuse](RIGHTS.md)

## Question and scope

Does the fitted trend in matched peak winds depend on the archive and observation window? The primary example is JTWC WP minus RSMC Tokyo, western North Pacific, 100 km minimum distance, 0.93 conversion, two reporting archives, 1980–2024. It extends Note 02 on the same 1,093 storms. This is an exploratory design selected in a previously examined archive. There was no preregistration or independent holdout.

The target is the slope of a seasonal sample mean conditional on concurrent reporting. It cannot establish a global trend in storm strength, trends in lifetime maxima, landfall risk or anthropogenic attribution. Missing storms, changing coverage of weaker systems, storm duration, observing frequency and common inputs can all matter. No source is designated as ground truth.

## Sample construction

1. Use the [source lock](../data/source.json) and the full [wind selection rules](WIND.md). Start with the 227,916 eligible main tropical storm times, in archive seasons 1980–2024. Use SID, basin and ISO_TIME to align original O or V reports. Keep the provider behind the USA channel. No matching to nearby hours and no pressure requirement. A southern season can span two calendar years.
2. Filter reports using DIST2LAND ≥100 km or ≥200 km before selecting peaks. These screens are imperfect proxies for marine exposure. The source value is shared across agencies. No analytical land mask is applied in the trend study.
3. For the pair analysis, retain times with valid wind values from both providers. For the western North Pacific triple analysis, require JTWC WP, Tokyo and HKO simultaneously, then form all three pairs. In particular, restricting pairs to the same storm identifiers after computing maxima would be insufficient. Each archive contributes its own maximum over the filtered time set. The two maxima may occur at different times.
4. Keep groups with at least 30 matched storms over the full period. Use reported ten-minute winds for two ten-minute sources. For one-minute A against ten-minute B use 0.93 or 0.88 times the A peak. The historical factor is a sensitivity case. Both represent assumptions about maxima, never guaranteed corrections. Two- and three-minute periods remain in the rank study. See [wind scope](../data/wind_scope.csv) for small and incompatible pairs.
5. Each storm within a basin and comparison has unit weight in its archive season. Publish counts for all 45 seasons and means for seasons with at least three storms. The number of storm-times measures opportunities to observe peaks. It does not weight the storm means. Storms traversing basins can contribute in multiple basins. Never sum counts across pairs, screens, scenarios or windows.
6. Fit windows beginning in 1980, 1990 and 2000, all ending in 2024. Require at least 80% usable seasons, including at least one in each three-year end block. These are pragmatic coverage rules. They do not ensure stable composition. The primary grid has 56 series × 3 starts. Of 168 rows, 104 qualify, 60 fail the fraction rule and four more fail the end-block rule. Western North Pacific, South Indian and South Pacific yield 60, 24 and 20 fits respectively. Other basins lack eligible pairs after the source, period and count screens.
7. As a follow-up after inspecting the three windows, scan every intermediate start for JTWC WP and Tokyo. Eighteen more starts × two distances × two scales × two reporting sets add 144 fits. Combining them with the 24 corresponding main fits yields 21 starts × eight specifications. These are highly dependent estimates. No count of significant findings is used.

## Estimation

For storm i in season t, let A and B be the two matched maxima. With factor c the three annual outcomes are mean(cA), mean(B) and mean(cA − B). Each is rounded once to eight decimals in knots before fitting so the public panel suffices for replication. Rounding can affect the last decimal in additive identities.

Each retained year receives equal weight. Let x be (season − mean season) / 10, S = Σx² and y the outcome. The intercept is the sample mean and the slope is Σx(y − mean y) / S in knots per decade. Use actual season labels across gaps. The difference of the two slopes equals the slope of the paired gap up to rounding. Estimate the uncertainty directly from the paired residuals to preserve dependence within season. A positive constant changes the magnitude of a single archive's slope while preserving its sign. A difference of slopes can change sign.

For residual e and score u = xe the Bartlett covariance estimate for the slope is

```text
V = n/(n−2) × [Σ u_t² + 2 Σ_h (1 − h/(L+1)) Σ_t u_t u_(t−h)] / S²
```

Here h runs from 1 to L. Only pairs exactly h calendar years apart contribute. A missing year supplies no outcome or score pair. The default bandwidth is two years. Gap estimates also report zero and four. Intervals are slope ± 1.96√V, an asymptotic approximation with a finite-sample variance multiplier. There is no correction for model selection or multiple windows. Intervals omit upstream measurement uncertainty, non-random selection and uncertainty in c. Short series or persistent residuals can give poor coverage.

The Theil–Sen slope is the median of all two-season slopes per decade. The leave-one-out range holds the original sample fixed and refits OLS after removing one retained season at a time. This measures leverage. It is not a confidence interval.

For the gap alone, fit a continuous linear spline by adding max(0, season − k) / 10 to the original regression. Search observed k with at least eight retained seasons up to and including k and eight strictly after. Residualize the hinge on the original regressors, then select the largest fractional reduction in residual sum of squares. Improvements tied within 1e−12 prefer the earlier knot. Leave the knot blank for essentially zero baseline error or zero gain. No test of a break, inference for the selected year or causal link to any observing change is claimed.

## Reading the result

- The primary JTWC WP minus Tokyo slope is +0.530 kt per decade for 1980–2024 and −1.524 for 1990–2024. The two estimates use different storms and overlapping years. The corresponding three-archive slopes are +0.509 and −1.542. Requiring HKO does little to change this particular contrast.
- Across eight specifications the point estimates move from +0.005 to +0.086 for the 1983 start to −0.175 to −0.044 for the 1984 start. The main intervals for both starts span zero. This is an endpoint diagnostic. It does not date a change in how cyclones were observed.
- For 2000–2024 the main gap interval ends at −0.023 kt per decade. At 0.88 its upper end is +0.066. At 200 km with 0.93 it reaches +0.497. A dichotomous conclusion about zero would be fragile.
- Southern basin pairs illustrate a different limitation. For 1980–2024 at 100 km and 0.93, JTWC SH minus BOM in the South Indian basin has slope +3.65 across 285 retained storms. JTWC SH minus La Réunion has slope −1.56 across 394. The reporting footprints and sampled storms differ. Subtracting those estimates would conflate several mechanisms.
- Western North Pacific reconnaissance and satellite practices changed over the study period. The observing history supplies context only. No data-driven homogenisation or correction for a specific instrument is applied. An independent homogeneous intensity record and explicit detection model would be required to extend these results to climate attribution.

## Data dictionary and validation

Each table is available as CSV and Parquet. A blank numeric field is missing. The embedded browser snapshot joins the two fit tables, including omitted rows. It contains no storm-level winds.

| File or columns | Meaning |
|---|---|
| `trend_annual` | 2,520 rows keyed by series and season. Includes suppressed and empty cells. |
| `trend_fits` | 168 main windows, including all coverage decisions. |
| `trend_starts` | 144 supplementary JTWC WP / Tokyo starts, excluding the three main years. |
| `clock, sample, basin, left, right, scale` | Series key. Pair or triple reporting times, d100 or d200, source area and order, sea93, legacy88 or native10. |
| `season, storms, times` | Archive season and counts before the three-storm floor. |
| `a_kt, b_kt, gap_kt` | Annual mean scaled left, reported right and paired difference in knots. |
| `start, end, seasons, storms, status` | Inclusive window, retained years and storms, then ok, sparse or edge in gate order. |
| `a_*, b_*, gap_*` | Slope, lower and upper approximate 95% bounds (lo, hi), median slope (sen) and extremes after omitting one year (omit_min, omit_max). All in kt per decade. |
| `knot, before, after, gain` | Season, slopes on either side in kt per decade and fraction of in-sample linear squared error removed. |
| `lag0_lo, lag0_hi, lag4_lo, lag4_hi` | Alternative paired interval limits in kt per decade. |

Run the [repository checks](../README.md) from the root. `scripts/verify.py` reconstructs every fit from the published annual cells. DuckDB checks CSV and Parquet in both directions. `scripts/trend_audit.py` uses NumPy matrix algebra, explicit calendar covariance matrices, SciPy median slopes and direct segmented least squares for every candidate. With the locked NOAA CSV it also rebuilds the seasonal panel independently of Rust. This is an implementation cross-check within one project. No external replication has occurred.

## References

- Gahtan et al. (2024), [IBTrACS v04r01](https://doi.org/10.25921/82ty-9e16), and [Knapp et al. (2010)](https://doi.org/10.1175/2009BAMS2755.1). See the [reuse register](RIGHTS.md) for access, terms and citation.
- Harper, Kepert and Ginger (2010). [Guidelines for converting between various wind averaging periods in tropical cyclone conditions](https://www.systemsengineeringaustralia.com.au/download/WMO_TC_Wind_Averaging_27_Aug_2010.pdf), Appendix E.
- [Usability of Best Track Data in Climate Statistics in the Western North Pacific](https://doi.org/10.1175/MWR-D-11-00175.1). Monthly Weather Review (2012). See also the [AMS satellite analysis history](https://ams.confex.com/ams/pdfpapers/75150.pdf).
- Newey and West. [A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix](https://www.nber.org/papers/t0055). See also [SciPy's Theil–Sen estimator](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.theilslopes.html).

