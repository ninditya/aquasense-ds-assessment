# Case Study 2: Inter-Annotator Agreement (Green Algae)

## Scope
Green Algae taxa = rows where taxonomic_group contains "green Algae" or "blue Green"
(Chlorophyta, Cyanophyta, Chryptophyta). Total: 120 genus-pond rows.
Non-zero rows (at least one method > 0): 43.

## ICC Results
| Subset | ICC(A,1) | n |
|--------|----------|---|
| All GA rows (incl. zeros) | 0.901 | 120 |
| Non-zero rows only | 0.889 | 43 |

**Interpretation**: ICC drops from 0.901 to 0.889 when zeros are excluded.
The high all-rows ICC was partly inflated by all three annotators agreeing on "absent"
(zero) rows. The non-zero ICC (0.889) better reflects agreement where counting actually occurs.
Both values indicate good-to-excellent agreement, but the non-zero figure is the more
conservative and honest estimate for model training purposes.

## Pairwise Metrics (non-zero subset per pair)
| Pair | n | Pearson r | Spearman r | CCC | BA Bias | BA LoA |
|------|---|-----------|-----------|-----|---------|--------|
| Method 1 vs Method 2 | 37 | 0.8703 | 0.6506 | 0.8614 | -49,730 | [-404,847, 305,388] |
| Method 1 vs Method 3 | 37 | 0.8104 | 0.441 | 0.8022 | -49,054 | [-467,143, 369,035] |
| Method 2 vs Method 3 | 36 | 0.9853 | 0.6295 | 0.984 | 694 | [-123,905, 125,294] |

**BA Bias** = mean difference (Method A – Method B). Negative = Method A undercounts.

## Bland-Altman Interpretation
- **M1 vs M2 bias = -49,730**: Method 1 undercounts by ~50k cells/mL on
  average. Wide limits of agreement (±355,117) indicate
  proportional rather than constant bias — disagreement grows with abundance.
- **M1 vs M3 bias = -49,054**: Similar pattern; M1 consistently lower.
- **M2 vs M3 bias = 694**: Near-zero bias. Methods 2 and 3 are
  interchangeable at the mean, with tighter limits of agreement.

## Spearman vs CCC Anomaly (Method 2 vs Method 3)
Spearman r = 0.629 despite CCC = 0.984.
Root cause: **zero-inflation**. In the non-zero-pair subset, 6 of 36 M2 values
and 11 of 36 M3 values are exactly 0, creating many tied ranks.
Spearman averages tied ranks, which suppresses the rank correlation even when
magnitude agreement (CCC) is excellent. **CCC is the appropriate metric here.**

## Agreement by Pond
pond  mean_abs_pct_diff
  A1             1.4846
  B7             1.4748
  A2             1.4453
  B2             1.3266
  B1             1.2793

## Agreement by Abundance Tier
abundance_tier  n_rows  mean_abs_pct_diff
          high      14             0.6413
           low      15             1.9111
           mid      14             1.6253
          zero      77             0.0000

**Mid-tier note**: Mid-tier genera (mean count 2,500–30,583 cells/mL) show
highest relative disagreement. These are intermediate-abundance observations where
counting difficulty is greatest — dense enough to miscount, sparse enough to lack
clear landmarks. High-tier disagreement is proportionally lower despite larger
absolute differences.

## Conclusions & Recommendations
1. **Overall agreement is good** (ICC = 0.889 on observed counts).
2. **Method 1 is the outlier**: consistently undercounts relative to Methods 2 & 3
   (biases of ~50k and ~49k cells/mL respectively).
3. **Methods 2 & 3 are interchangeable**: CCC = 0.984,
   near-zero bias. Either can serve as reference.
4. **Recommendation**: Before model training, either (a) recalibrate Method 1 against
   Method 2 or 3, or (b) exclude Method 1 GA counts and use the Method 2/3 mean.
5. **For future data collection**: specify that "0" means "observed but not detected",
   not "not observed", to distinguish true zeros from unmeasured rows.

## Visualizations

### Bland-Altman Plots
![Bland-Altman Panel](bland_altman_panel.png)

Each subplot shows:
- **Dots**: individual genus-pond observations (non-zero pairs only)
- **Solid black line**: mean bias (Method A minus Method B)
- **Dashed lines**: 95% Limits of Agreement (bias ± 1.96 SD)
- **Dotted red line**: zero difference (perfect agreement)

All three pairs show wide limits of agreement, confirming that disagreement
grows proportionally with abundance (proportional bias, not constant offset).

### Agreement Metrics by Pair
![Agreement Metrics](agreement_metrics_chart.png)

Left panel: CCC (most robust), Pearson r, and Spearman r side-by-side.
Right panel: ICC drops from 0.901 (all rows) to 0.889 (non-zero rows only),
confirming mild inflation from zero-agreement.

### Agreement by Pond and Abundance Tier
![Agreement Breakdown](agreement_breakdown.png)

Key finding: **low-abundance tier has highest disagreement (191%)**, not mid.
Rare organisms are hardest to count consistently — disagreement at low abundance
is a systematic challenge, not random noise.
