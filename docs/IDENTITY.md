# Historical cyclone identity resolution

StormLedger 0.5.0 · 16 December 2026 · [Note 05](../public/identity.pdf) · [Source register](RIGHTS.md)

## Estimand

How sensitive is the measured fraction of changed wind and pressure values to requiring an identical IBTrACS storm identifier (SID)? This is a linkage sensitivity analysis of the **modern** comparison in [Note 04](REVISIONS.md). It uses the two checksum-locked NOAA ALL CSVs created on 28 May 2024 and 13 December 2026. The v03r09 bridge has a different source model and is excluded. The original panel, denominators and events remain frozen.

Of 61,299 one-sided values, the first failed match requirement was the SID for 33,613. These belong to 145 earlier and 263 later IDs. A one-sided ID here is absent from the other eligible intensity sample. It can still appear in that file as a main track without eligible fields or as a secondary track. The other 27,686 values failed at a different stage. No inference about the existence or disappearance of a physical cyclone follows from this accounting.

## Geometry before labels

Use all main tracks in archive seasons 1851 through 2022, with no restrictions on basin or storm type. Index the archive's aggregate LAT and LON at exact 00, 06, 12 and 18 UTC. Remove no position on the basis of the intensity flags. These positions can include archive interpolation. The replay below uses only original intensity reports. Do not resample or align nearby hours. A storm with no common synoptic time has no edge.

For every earlier and later track sharing a slot, compute great-circle separation at every common time using the haversine formula on a sphere of radius 6,371.0088 km. Longitudes above 180° wrap by 360°. Compute the median and the nearest-rank 90th percentile (rank ceil(0.9 n)). Round distances to four decimal places in km before screening. Use all common slots, including distant points. Coverage equals the number of common slots divided by the smaller of the two synoptic track lengths. This denominator permits one long record to overlap several shorter segments.

| Rule | Minimum common times | Minimum coverage | Median ceiling | P90 ceiling | Same SID passing | Different SID passing |
|---|---:|---:|---:|---:|---:|---:|
| Strict | 6 | 75% | 25 km | 75 km | 12,063 | 108 |
| Central | 4 | 60% | 50 km | 125 km | 12,413 | 117 |
| Wide | 3 | 40% | 100 km | 200 km | 12,474 | 122 |

The universe consists of 12,595 same-ID and 48,285 different-ID pairs with a common time. The thresholds are exploratory design choices. A surviving SID provides a useful internal control, but does not guarantee a stable storm definition. Different IDs include genuine candidates, so this second group is not a negative gold standard. The table reports sensitivity counts. It cannot supply a false-positive rate or external validation. Position sources, naming and agency codes may share underlying evidence.

## Link decisions

Construct a bipartite graph between earlier and later main tracks. Use every central edge, including retained SIDs, when computing incident counts. Review branches before interpreting one-to-one matches. An earlier node linked to multiple later nodes suggests a record split. A later node with multiple earlier links suggests a record merge. Such patterns can also arise from duplicate tracks, interactions or coincident motion. No branched edge enters the replay. Displayed bars span first to last common UTC and may contain gaps.

For a different-ID one-to-one candidate, require each endpoint to have no other main track under that same identifier in the opposite inventory. A rival under the wide screen blocks inclusion. Both endpoints need eligible intensity data. Read USA_ATCF_ID from all main-track times for each SID and collect distinct two-letter, six-digit codes. A shared singleton is corroboration. Missing codes leave a geometry-only candidate. Partial sets and conflicting codes require review. Names never decide a match. The NOAA serial-number and name files associate names and sources within each edition. They provide context for Sagar and Mekunu but do not certify our cross-edition links.

| Case status | IDs | One-sided values | Interpretation |
|---|---:|---:|---|
| corroborated | 188 | 19,472 | 94 one-to-one pairs with a matching single code |
| geometry | 22 | 1,660 | 11 pairs with incomplete code evidence |
| split | 1 | 134 | Later ID in a possible split |
| merge | 6 | 192 | Earlier IDs in possible merges |
| eligibility | 10 | 110 | Same main ID, different intensity eligibility |
| role_only | 23 | 1,548 | No qualifying link, opposite ID appears in a secondary role |
| wide_only | 9 | 405 | Only the wide screen passes |
| reserved | 1 | 24 | A retained identifier blocks reassignment |
| no_reports | 1 | 3 | Opposite candidate lacks eligible intensity |
| unresolved | 147 | 10,065 | No qualifying counterpart found |

A track with evidence of a different role can also have a geometric link. The role is retained as a separate column. Some graph nodes have no eligible intensity at all. The candidate table contains context edges for these nodes, while case totals use only the one-sided eligible IDs. A pair appears twice in the case index when both endpoints are one-sided. Use the replay key for pair counts.

## Counterfactual comparison

For accepted scenarios replace only the SID equality condition. Still require exactly the same season, basin at report time, UTC, resolved provider and field and the eligibility rules of Note 04. Use all eligible report times here, including times outside the synoptic grid. No cross-provider conversion is performed. Each additional comparison consumes two formerly unmatched values. Central pressure is measured in hPa and wind in knots. Do not aggregate signed magnitudes across fields.

| Scenario | Pairs | Added comparisons | Added changes | Overall changed share |
|---|---:|---:|---:|---:|
| Exact ID | 0 | 0 | 0 | 0.222% |
| Strict geometry, matching single code and no alternate role | 77 | 6,742 | 823 | 0.342% |
| Central geometry with matching single code | 94 | 8,494 | 831 | 0.342% |
| All eligible one-to-one candidates | 105 | 9,015 | 889 | 0.351% |

Compute each share as (1,474 + added changes) / (665,148 + added comparisons). The scenarios are nested. Under the broadest replay 18,030 of 33,613 one-sided values can be paired. Those 9,015 comparisons comprise 4,644 wind and 4,371 pressure comparisons. The 889 differences comprise 458 winds and 431 pressures. These are conditional results for a selected subset. They do not identify a true archive error rate.

## Classification

NATURE is a combined archive code. For each shared synoptic time we tabulate the earlier and later labels, separately for identical SIDs and the 105 candidate pairs. Codes are DS disturbance, TS tropical, ET extratropical, SS subtropical, NR unreported and MX mixed. The analysis includes all main-track natures. A different combined label can reflect changes in source coverage or classification rules. Of 332,503 same-ID positions, 44,162 have different codes. Of these, 25,878 move from NR to TS. Candidate pairs have 739 differing codes over 3,002 common positions. Use the column dictionaries linked in [Note 04](REVISIONS.md) and the [NOAA technical documentation](https://www.ncei.noaa.gov/sites/default/files/2025-04/IBTrACS_version4r01_Technical_Details.pdf).

## Tables and checks

All seven tables use the `identity_` prefix. Blank codes mean unavailable evidence. Zero is a measured count.

| CSV suffix | Grain and fields |
|---|---|
| tracks | Side and SID. Archive season, unique basin and name labels, synoptic length, distinct ATCF codes and role of that ID in the opposite archive. Multiple entries use a vertical bar. |
| geometry | All 60,880 time-overlapping SID pairs. Number of shared slots, median and P90 km, first and last shared UTC, number of differing type codes and ATCF relation. |
| checks | Geometry counts by same or different SID and screen. |
| edges | 122 different-ID links passing at least one screen plus eight retained-ID context edges. Grade is the strictest screen passed. Outside indicates a retained context edge failing even the wide screen. Degrees use the central graph. |
| cases | One row per eligible one-sided SID. Wind and pressure counts are distinct fields. Candidates counts different-ID edges at the wide screen. |
| replay | Eligible pair and field. Earlier and later counts, matched and changed values, net later minus earlier and total absolute change. |
| nature | Cohort and old/new label, with a count of shared times. Unlisted cells are zero. |

Run the [README workflow](../README.md). The offline checker rebuilds decisions from distance summaries, balances the cases to the Phase 4 audit, checks the classification totals and validates the embedded data. The source audit computes distances independently with an atan2 formula and directly decodes intensity fields from the original CSVs. These are internal implementation checks. There is no third-party adjudication or peer review.

