# Source fidelity and robustness protocol 07

[Four-page study](../public/study.pdf) · [Validation explorer](../public/index.html#validation) · [Source conditions](RIGHTS.md) · [Table catalogue](../data/catalogue.json)

## Research questions

1. Does the early-to-late change in centre separation persist when different provider pairs, observation times and distance caps are used?
2. Can the Tokyo component be recovered in the original Japan Meteorological Agency (JMA) file at the same UTC? What happens when unmatched clocks are excluded?
3. How much of the contrast can be accounted for by the observed shares of storm stages and latitude bands?

The study follows exploration of the same sample in [Note 06](ATLAS.md). Its screens and comparisons were chosen during development. They are exploratory. There is no holdout, preregistration, independent location reference, or simultaneous inference over pairs. JMA is an upstream contributor. Its file provides a second publication channel for a shared input. Different parsers and SQL validation test implementation consistency. They do not constitute independent scientific replication by another group.

## Sample and estimand

Apply the [atlas rules](ATLAS.md) to the locked NOAA since1980 export. Retain archive seasons 1980–2024, main tropical records and original positions (O, V or I). Match by SID and exact UTC, retain the provider behind USA and compute spherical distances in km. No nearest-time substitution is permitted. Sum the distances and divide by the number of matched clocks per storm, basin and pair. Give the resulting storm means equal weight within an archive-season block. The sign convention throughout this study is 2010–2024 minus 1980–1994. A smaller centre gap represents closer agreement. It cannot identify accuracy.

The unit for screening is a basin and resolved reporting pair. Of 62 observed groups, 10 meet both 30 distinct storms and ten represented seasons in each of 1980–1994, 1995–2009 and 2010–2024. This stricter design differs from the atlas display rule of ten storms and five seasons. A group absent from the source is not a zero-distance observation.

| Basin | Observed groups | Passing groups |
|---|---:|---:|
| Western North Pacific | 21 | 6 |
| South Indian | 5 | 2 |
| South Pacific | 6 | 2 |
| North Indian | 16 | 0 |
| Eastern North Pacific | 14 | 0 |
| North Atlantic | 0 | 0 |
| South Atlantic | 0 | 0 |

### Dependence and sensitivity

The main pair estimate uses every eligible distance. The cap sets each distance above 100 km to 100 before averaging. The synoptic alternative keeps 00, 06, 12 and 18 UTC and recomputes storm means. A storm with no remaining time is omitted from that specification. The original support screen is held fixed. Delete each of the 30 endpoint seasons once and report the minimum and maximum contrasts. An unrepresented season changes nothing.

For each endpoint separately, form a 15-row array of season counts and sums of the rounded storm means. Unrepresented seasons have zero numerator and denominator. For a block of length L draw 15/L uniform start indices with replacement, wrap within the period and concatenate the runs. Pool the selected storm sums and divide by the selected storm counts. Use the late-minus-early difference. A zero denominator invalidates that draw for that pair. Draw 20,000 replicates with NumPy 2.3.5 default_rng(73100 + L), dimensions (20000, 2, 15/L, 1), early before late, and reuse the same indices across pairs. Use L = 1, 3 and 5. Plot the three-season specification. Report inverted empirical distribution quantiles at 0.025 and 0.975. All displayed groups have 20,000 usable replicates for each length.

These pointwise ranges assume approximately stationary dependence within each endpoint. Wrapping the boundary is a modelling choice. With only 15 seasons per endpoint, a five-season block yields only three sampled runs. No multiple-testing or trend claim follows. The cap, block and omission analyses all reuse observed storms. The earlier independent-season bootstrap in Note 06 uses Python Random and unrounded annual sums. Small differences in percentiles are expected. See [Politis and Romano on circular resampling](https://statistics.stanford.edu/technical-reports/circular-block-resampling-procedure-stationary-data).

## Source comparison

The [JMA lock](../data/jma.json) retains the original ZIP hash and a second hash for the fields actually analysed. The latter permits future ZIP repackaging and appending later seasons only when the historical normalized tuples are unchanged. The parser validates block lengths and the 80-character format, expands two-digit years with 51–99 in the 1900s and 00–50 in the 2000s, and selects **calendar** years 1980–2024. NOAA agency records use the same calendar cut for source reconciliation. Archive-season grouping remains in force for the analytical panel.

Serialize sorted rows of UTC (YYYY-MM-DD HH:MM:SS), latitude in integer tenths, longitude modulo 3600 in integer tenths, grade, central pressure in hPa and wind in knots. Use unquoted ASCII separated by commas and LF, with no header. A blank or zero wind is encoded as 0, never interpreted as measured calm. Check data size, SHA-256 and record count as specified by the source locks. A change in a used field stops replay. The version-locked NOAA CSV and earlier ALL file require exact source bytes.

For each UTC year compare multiset intersections at progressively more restrictive keys. At a key occurring m and n times in the two inputs, count min(m,n). No geographical tolerance or date adjustment is used. A separate comparison using timestamps at which each input contains a single record avoids using coordinates as a joining variable. Even a unique time does not guarantee common storm identity.

| NOAA scope | NOAA rows | Shared UTC slots | Same complete tuple | One row per side at UTC | Complete among singletons |
|---|---:|---:|---:|---:|---:|
| All Tokyo track roles | 42,141 | 42,132 | 41,998 | 19,521 | 19,448 |
| Main tracks | 42,118 | 42,109 | 41,975 | 19,513 | 19,440 |
| WP Tokyo–HKO comparison | 26,980 | 26,980 | 26,901 | 11,826 | 11,783 |

The JMA file has 42,150 records in the selected years. Each complete tuple is unique in each input. The all-role and main samples do not impose the tropical-nature or Hong Kong filters. The case adds those filters and WP. A source hit checks Tokyo fields only. In Study 07 there is no source-level reconciliation of other providers. [Study 08](AGENCIES.md) adds the Hong Kong check over 1985–2024. No reconstructed identity from Note 05 enters this study.

### Time offsets and prior-edition trace

For all 26,980 focal times, hold five non-time fields fixed and look for a JMA record at −12, −9, −6, −3, +3, +6, +9 or +12 hours. Direction is JMA time minus NOAA time. Of the 79 unmatched times, 60 have a single earlier six-hour hit, 15 a single later six-hour hit and four no hit. Among the 26,901 original hits, 44 also have a unique six-hour alternative. The latter is a descriptive reference, not a calibrated false-match probability. The search is across the calendar subset without imposing a native storm ID. Repeated reports can generate alternatives. Never substitute those records into the published ledger.

For each exception separately, check the same SID, UTC and main role in the [28 May 2024 v04r00 ALL file](../data/editions.json). All 79 values already occur there. This establishes continuity on the NOAA side. It does not date the difference between publications, establish a cause or identify a correction. Removing unmatched clocks from the study drops all eligible times for seven storms. Omitting entire flagged storms yields the same result and is not independent confirmation.

## Accounting for observed composition

Give every paired time in a storm with n matches weight 1/n. Use Tokyo grades 2–5 and, separately, their cross with Tokyo latitude below 20°N, 20°N to below 30°N, and 30°N or higher. Grade 7 at two times is excluded from both schemes. Within each scheme retain strata with at least ten storms and five seasons in each period. For the grade-only storm floor use the sum over seasons of the largest single-band count per season, a conservative lower bound that avoids double counting. All four focal grades and twelve grade–latitude cells pass. Normalize retained time weights once within each period. A storm losing a time under this screen can contribute less than its original unit mass.

For each stratum let u and v be early and late normalized shares, and x and y the respective weighted means in km. Sum the terms below across strata.

- Within-group contribution = (u + v)(y − x)/2.
- Changing-share contribution = (x + y)(v − u)/2.

Their sum is the supported late-minus-early contrast, by expansion. This is the symmetric accounting identity associated with [Kitagawa (1955)](https://doi.org/10.1080/01621459.1955.10501299). For the combined screen the two contributions are −10.113672 and +0.084597 km. The supported contrast is −10.029075 km. Finer geographical variation, intensity measurement error, storm selection, common data and processing remain uncontrolled. Neither term has a causal interpretation.

## Released records

All numerical distances and contrasts are in km. Empty cells indicate unavailable or inapplicable values. A negative sign has no bearing on agency skill. Machine-readable column order, row counts and hashes appear in the catalogue.

| Table | Unit and meanings |
|---|---|
| [storm_checks](../data/storm_checks.csv) | Basin, pair, season, SID. clocks and mean_km use all matches. capped_km clips individual distances. synoptic and exact fields give remaining counts and recomputed means. Exact applies only to the WP Tokyo–HKO case. Storm means use six decimals. |
| [pair_screen](../data/pair_screen.csv) | One row per observed basin and pair. n and years refer to unique storms and seasons. included is 1 when all block rules pass. |
| [pair_sensitivity](../data/pair_sensitivity.csv) | One passing group. early, middle and late are means. delta, capped and synoptic are contrasts. omit_min and omit_max are deletion extrema. valid, low and high suffixes give draw count and percentiles by block length. |
| [source_agreement](../data/source_agreement.csv) | Scope and calendar year. native and archive are input counts. utc, position, grade, pressure and full_match use successively more fields. single and single_full restrict to singleton clocks. Field-specific difference counts can overlap. |
| [source_exceptions](../data/source_exceptions.csv) | SID and UTC. alternate_hits counts offsets with matching remaining fields. single_offset_hours is signed and available only for exactly one hit. |
| [clock_reference](../data/clock_reference.csv) | Exact-match status. none, single, multiple describe alternative counts. unique_six is a subset of single. |
| [prior_trace](../data/prior_trace.csv) | SID and UTC from the exception list. prior_main_hits counts prior original Tokyo records on the key. prior_identical counts those matching the five remaining fields. |
| [case_coverage](../data/case_coverage.csv) | Block start and JMA grade. eligible counts WP Tokyo times. paired requires a Hong Kong centre. verified additionally requires the Tokyo source match. |
| [case_sensitivity](../data/case_sensitivity.csv) | One specification. n counts storms retained by period. exact_km excludes unmatched times, clean_storm_km removes all affected storms. |
| [case_strata](../data/case_strata.csv) | Season, grade, latitude-band lower bound. storms and clocks count contributors. mass sums time weights. distance_mass sums weighted distances. |
| [stratum_screen](../data/stratum_screen.csv) | Scheme, grade, band. Minimum support over all blocks and inclusion indicator. |
| [composition](../data/composition.csv) | One scheme. Retained stratum count, unnormalized storm mass in both endpoints, normalized means, contrast and two contributions. |

## Review and reuse

Run the [offline or source replay](../README.md#edition-070--source-validation). The second JMA parser uses space-separated tokens, with separate parsing of optional wind. DuckDB uses INTERSECT ALL at each key depth and an anti-join for unmatched records. A separate SQL query reconstructs storm summaries and offsets. All code here was prepared in the same project. Independent review by researchers outside the project is still necessary.

The historical study notes are preserved as earlier analyses. Their unfiltered estimates remain unchanged. This study supplies additional sensitivity checks for the centre comparison, without claiming to revalidate the pressure, wind or identity papers against all original agencies.
