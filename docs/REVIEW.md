# Research review record · 0.7.0

Study 08 adds a [separate source comparison](AGENCIES.md) for Hong Kong, La Réunion and two HURDAT2 series. The original Study 07 estimates below are preserved. This record is an internal reproducibility assessment. It is not a journal evaluation. The project is an exploratory research software release. Read [Study 07](../public/study.pdf) together with [the protocol](VALIDATION.md).

| Claim | Check available in the distribution | Limit |
|---|---|---|
| Centre separation changed for ten qualifying groups | [Full denominator](../data/pair_screen.csv), [contrasts](../data/pair_sensitivity.csv), shared-season resampling and deletion analysis | Groups overlap. No Atlantic pair satisfies the underlying selection. No worldwide effect is estimated. |
| 79 Tokyo records lack a complete tuple match in the focal sample | Two JMA readers, nested key intersections and [exceptions](../data/source_exceptions.csv) | This checks the Tokyo side only. A tuple is not an independent storm ID. |
| A single six-hour candidate exists for 75 exceptions | [Alternative clock counts](../data/clock_reference.csv), including exact matches as a reference | Diagnostic after observing the discrepancies. There is no validated clock correction. |
| The prior NOAA records carried the same values | [Earlier edition trace](../data/prior_trace.csv) | The history of JMA publication changes and the cause of the discrepancies remain open. |
| Grade and latitude composition account for a small share of the observed contrast | [Accounting table](../data/composition.csv), released seasonal inputs and conservation tests | Descriptive adjustment. Other changes in the matched sample remain uncontrolled. |

## Reproducibility boundary

- Source files are excluded. Public server availability, later source edits and future operating systems are outside the checks. Retain exact raw inputs privately for historical replication. The offline release still provides analysis tables and sufficient statistics.
- The [catalogue](../data/catalogue.json) enumerates CSV columns, row counts, file digests, any Parquet counterparts and study protocols. Hashes detect changes relative to the supplied manifest. No signature or timestamp authority is claimed.
- The reported block ranges, thresholds and examples are exploratory. A confirmatory design would require a locked protocol before new data inspection. No prospective validation, ground-truth experiment or multiple-comparison-adjusted discovery is claimed.
- Study 07 does not resolve earlier caveats about archive identity, pressure or converting wind averaging periods. Historical estimates retain their original definitions. The six earlier notes remain versioned within the distribution.

## Before submission

An outside researcher should independently inspect the seven flagged storms and reproduce the source audit. The author should review the interpretation, affiliations, authorship, AI disclosure, funding, conflicts and journal-specific requirements. Those declarations cannot be inferred from code or prior drafts. The package contains no placeholder DOI, fake endorsement, fabricated review or asserted public deposit.

No email or application is necessary to inspect the bundled study, install dependencies or run the public source replay. External evaluation and archival publication are separate from those capabilities.
