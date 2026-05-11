# Cleaning Decisions & Assumptions

1. **Sheet parsing**: Source Excel parsed directly from XLSX XML (no openpyxl dependency).
2. **Header fix**: `AS A1 Method 3` normalised to `A1 Method 3`.
3. **Text normalisation**: Collapsed whitespace; standardised capitalisation for
   `taxonomic_group` and `genus`.
4. **Toxicity mapping**: `+` → `toxic`, `-` → `non_toxic`, blank/other → `unknown`.
5. **Missing sampling date**: No date present in source; `sampling_date` is null
   and `sampling_date_source` = `missing_in_source`. **Action required**: retrieve
   from original data owner before time-series analysis.
6. **Null vs zero for Method 1**: Method 1 uses NaN (null) where the genus was not
   counted; Methods 2 & 3 use 0. This difference is preserved in the clean CSV and
   made explicit via `method_1_measured` (True = Method 1 applied to this row).
   **Confirmed by domain expert (2026-05-11)**: NaN = genus was NOT measured by
   Method 1 in that pond at all. Do NOT impute as zero — treat as missing data.
   For analyses requiring all three methods, filter to `method_1_measured = True`
   (64 rows).
7. **Numeric coercion**: Non-numeric values in count columns coerced to null.
   Zero values preserved as numeric 0.
8. **Outliers**: High-end outliers per method flagged using IQR (Q3 + 1.5×IQR)
   in `method_X_count_outlier` columns; not removed.
9. **All-zero flag**: `all_zero_flag = True` marks rows where all three methods
   report 0 or null (genus absent in that pond). 187/285 rows (65.6%) are flagged.
   Filter these out before abundance-weighted analysis.
