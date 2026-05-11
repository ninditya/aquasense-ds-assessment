# Case Study 1: Plankton Monitoring Data Standardization & Analysis

## Deliverables
- Clean CSV: /Users/ninditya/plankton/case_study_1/clean_plankton_dataset.csv
- Summary tables: /Users/ninditya/plankton/case_study_1/summary_tables.csv

## Top 5 Most Abundant Genera (sum across all methods & ponds)
| Genus | Total Count |
|-------|------------|
| Chlorella | 13,627,500 |
| Oscillatoria | 4,692,500 |
| Prymnesium | 607,500 |
| Chlamydomonas | 442,500 |
| Pyramimonas | 275,000 |

Note: "Total Count" is the sum of Method 1 + Method 2 + Method 3 across all ponds.
Method 1 NaN values are treated as 0 in this sum (absent / not measured).

## Toxicity Distribution
**Row-based** (each genus-pond row counted equally):
- Toxic: 21.1%
- Non-toxic: 42.1%
- Unknown: 36.8%

**Count-weighted** (weighted by total plankton abundance):
- Toxic: 71.3%
- Non-toxic: 28.3%
- Unknown: 0.4%

Interpretation: Most genus-pond rows (42%) are non-toxic, but toxic genera dominate
the actual abundance (71.3%). This is driven by Chlorella (classified toxic) and
Oscillatoria dominating cell counts.

![Toxicity Distribution](/Users/ninditya/plankton/case_study_1/toxicity_distribution.svg)

## Toxic vs Non-toxic (known only, count-weighted)
- Toxic: 71.6%
- Non-toxic: 28.4%

![Toxicity Known Only](/Users/ninditya/plankton/case_study_1/toxicity_distribution_known.svg)

## Method Comparison (Totals across all genus-pond pairs)
| Method | Total Count |
|--------|------------|
| Method 1 | 5,472,500 |
| Method 2 | 7,510,000 |
| Method 3 | 7,432,500 |

Note: Method 1 total is lower because 221/285 rows have no Method 1 measurement
(method_1_measured = False). Direct per-method comparison should only use the
64 rows where Method 1 was applied.

![Method Totals](/Users/ninditya/plankton/case_study_1/method_totals.svg)

## Dataset Quality Notes
- **Sparsity**: 187/285 rows (65.6%) have all methods = 0 or null (genus absent in
  that pond). These rows are valid ecologically but should be filtered before
  abundance modeling. Use `all_zero_flag = True` to identify them.
- **Method 1 coverage**: Method 1 was only applied to 64/285 genus-pond pairs
  (22.5% coverage). NaN in method_1_count means the genus was not counted by
  Method 1 in that pond, NOT that the count is zero.
- **Sampling date**: Not present in source data. All rows have sampling_date = null.
  This must be retrieved from the original data source before time-series analysis.

## Additional Observations
- Chlorella dominates all ponds and all three methods — accounts for the majority
  of toxic abundance.
- Counts vary substantially across methods. Method 2 and Method 3 totals are ~37%
  higher than Method 1 when compared only on rows where all three were applied.
- 11 rows flagged as high-end outliers (IQR method); retained and marked for review.
