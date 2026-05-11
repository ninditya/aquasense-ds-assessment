# AquaSense Data Science Assessment

Three case studies covering plankton data standardisation, inter-annotator agreement analysis, and computer-vision model evaluation for waste detection.

### External Assets (HuggingFace Hub)

> The model weights and test images are hosted externally. Download them before running Case Study 3.

| Asset | Link |
|-------|------|
| YOLOv8 model weights (`best.pt`) | [huggingface.co/ninditya/aquasense-waste-detection-model](https://huggingface.co/ninditya/aquasense-waste-detection-model) |
| Test images + labels | [huggingface.co/datasets/ninditya/aquasense-waste-detection-dataset](https://huggingface.co/datasets/ninditya/aquasense-waste-detection-dataset) |

```python
# Download model before running run_pipeline.py
from huggingface_hub import hf_hub_download
import shutil

model_path = hf_hub_download(
    repo_id="ninditya/aquasense-waste-detection-model",
    filename="best.pt"
)
shutil.copy(model_path, "case_study_3/best.pt")
```

---

## Repository Structure

```
plankton/
├── README.md
│
├── case_study_1_2.py              # Raw data pipeline: CS1 + CS2 processing
│
├── case_study_1/                  # Plankton Data Standardisation
│   ├── clean_plankton_dataset.csv # Tidy output (285 rows × 16 cols)
│   ├── summary_tables.csv         # Aggregated summary statistics
│   ├── cleaning_notes.md          # All transformation decisions & assumptions
│   ├── report.md                  # Analysis report with findings
│   ├── top5_genera.svg            # Bar chart — top 5 most abundant genera
│   ├── toxicity_distribution.svg  # Pie chart — all toxicity classes
│   ├── toxicity_distribution_known.svg  # Pie chart — toxic vs non-toxic only
│   └── method_totals.svg          # Bar chart — total counts per method
│
├── case_study_2/                  # Inter-Annotator Agreement
│   ├── agreement_metrics.csv      # Pairwise: Pearson, Spearman, CCC, Bland-Altman
│   ├── agreement_by_pond.csv      # Mean absolute % diff per pond
│   ├── agreement_by_abundance.csv # Mean absolute % diff per abundance tier
│   ├── icc_summary.json           # ICC(A,1) — all rows and non-zero rows
│   ├── bland_altman_panel.png     # 3-panel Bland-Altman plots
│   ├── agreement_metrics_chart.png# CCC / Pearson / Spearman + ICC bar charts
│   ├── agreement_breakdown.png    # MAPD by pond and abundance tier
│   └── report.md                  # Full IAA analysis report
│
└── case_study_3/                  # CV Model Inference & Evaluation
    ├── best.pt                    # YOLOv8 model weights
    ├── run_pipeline.py            # Inference + evaluation pipeline
    ├── build_presentation.py      # PowerPoint builder
    ├── images/images/             # 378 test images (.jpg)
    ├── labels/labels/             # 378 YOLO ground-truth label files (.txt)
    └── outputs/
        ├── case_study_3_presentation.pptx  # 10-slide client presentation
        ├── metrics.json           # Precision, Recall, F1, AP@50
        ├── dataset_summary.json   # GT box statistics
        ├── per_class_counts.json  # Predictions per model class
        ├── pr_curve.json          # Full precision-recall curve data
        ├── threshold_sweep.json   # Best-F1 threshold analysis
        └── extra.json             # Non-plastic prediction counts
```

---

## Case Study 1 — Plankton Data Standardisation

### Objective
Transform a raw Excel plankton count table (mixed formats, embedded annotations, multiple counting methods) into a tidy, relational-database-ready dataset.

### Source Data
`Dataset 1.xlsx` — one sheet containing:
- 5 ponds (A1, A2, B1, B2, B7) × 57 genera = 285 genus-pond combinations
- 3 counting methods (Method 1, 2, 3) with heterogeneous null conventions
- Toxicity annotations (`+` / `-` / blank)
- No sampling date in source

### Output Schema — `clean_plankton_dataset.csv`

| Column | Type | Description |
|--------|------|-------------|
| `sampling_date` | date / null | Always null — not present in source (**action required: retrieve from data owner**) |
| `pond` | string | Pond ID: A1, A2, B1, B2, B7 |
| `genus` | string | Plankton genus (normalised capitalisation) |
| `taxonomic_group` | string | Taxonomic group (e.g. Chlorophyta, Cyanophyta) |
| `toxicity_class` | string | `toxic` / `non_toxic` / `unknown` |
| `method_1_count` | float / null | Count by Method 1. **Null = genus NOT measured by this method** (confirmed by domain expert 2026-05-11). Do NOT impute as 0. |
| `method_2_count` | float | Count by Method 2. `0` = measured, not detected |
| `method_3_count` | float | Count by Method 3. `0` = measured, not detected |
| `sampling_date_source` | string | Provenance flag (`missing_in_source`) |
| `method_1_measured` | bool | `True` = Method 1 was applied to this row (64/285 rows) |
| `method_1_count_outlier` | bool | IQR outlier flag for Method 1 |
| `method_2_count_outlier` | bool | IQR outlier flag for Method 2 |
| `method_3_count_outlier` | bool | IQR outlier flag for Method 3 |
| `outlier_any` | bool | True if any method is flagged (11 rows) |
| `all_zero_flag` | bool | True if all methods = 0 or null (187/285 rows — genus absent in that pond) |

> **Critical distinction**: Method 1 uses `null` for rows it did not cover; Methods 2 & 3 use `0` for absent genera. These are semantically different. Filter to `method_1_measured = True` before any cross-method comparison.

### Key Findings

**Top 5 Most Abundant Genera** (sum of all three methods, all ponds)

| Rank | Genus | Total Count (cells/mL) |
|------|-------|------------------------|
| 1 | *Chlorella* | 13,627,500 |
| 2 | *Oscillatoria* | 4,692,500 |
| 3 | *Prymnesium* | 607,500 |
| 4 | *Chlamydomonas* | 442,500 |
| 5 | *Pyramimonas* | 275,000 |

**Toxicity Distribution**

| Class | Row-based | Count-weighted |
|-------|-----------|----------------|
| Toxic | 21.1% | **71.3%** |
| Non-toxic | 42.1% | 28.3% |
| Unknown | 36.8% | 0.4% |

> Count-weighted is the ecologically relevant figure: toxic genera (*Chlorella*, *Oscillatoria*) dominate actual cell abundance despite being a minority of species.

**Method Comparison** (total counts across all measured rows)

| Method | Total Count | Coverage |
|--------|-------------|----------|
| Method 1 | 5,472,500 | 64 / 285 rows (22.5%) |
| Method 2 | 7,510,000 | 285 / 285 rows (100%) |
| Method 3 | 7,432,500 | 285 / 285 rows (100%) |

> Method 1 has far lower coverage. Direct method totals are not comparable — use only the 64 rows where `method_1_measured = True` for cross-method analysis.

**Dataset quality**
- 187 / 285 rows (65.6%) have `all_zero_flag = True` — genus genuinely absent in that pond. Filter these before abundance-weighted modelling.
- 11 outlier rows flagged (IQR method); retained with flag.
- `sampling_date` is 100% null. Time-series analysis is blocked until dates are retrieved from source.

### Cleaning Decisions
See [`case_study_1/cleaning_notes.md`](case_study_1/cleaning_notes.md) for all transformation decisions, including the confirmed meaning of Method 1 nulls.

---

## Case Study 2 — Inter-Annotator Agreement (Green Algae)

### Objective
Treat the three counting methods as three human annotators and quantify their agreement on Green Algae (GA) counts. Assess reliability for downstream model training.

### Scope
Green Algae rows = taxonomic groups containing "green Algae" or "blue Green" (Chlorophyta, Cyanophyta, Chryptophyta).

| Subset | Rows |
|--------|------|
| All GA rows | 120 |
| Non-zero rows (≥1 method > 0) | 43 |

### Metrics Used & Rationale

| Metric | Why chosen |
|--------|-----------|
| **ICC(A,1)** | Absolute agreement, single rater — appropriate for continuous counts where scale matters |
| **CCC** (Lin's) | Captures both correlation and agreement in magnitude — more stringent than Pearson |
| **Pearson r** | Linear association; sensitive to outliers |
| **Spearman r** | Rank-based; robust to outliers but suppressed by zero-inflation (see anomaly below) |
| **Bland-Altman** | Reveals whether bias is constant or proportional; gives clinically interpretable limits of agreement |

### ICC Results

| Subset | ICC(A,1) | Interpretation |
|--------|----------|----------------|
| All GA rows (n=120) | **0.901** | Excellent — but partially inflated by agreement on zero-rows |
| Non-zero rows only (n=43) | **0.889** | Good — more conservative and honest estimate |

> The drop from 0.901 to 0.889 confirms mild zero-inflation in the all-rows ICC. Both values indicate good agreement, but use 0.889 when reporting for model training suitability.

### Pairwise Metrics (non-zero pairs)

| Pair | n | CCC | Pearson r | Spearman r | BA Bias (cells/mL) | 95% LoA |
|------|---|-----|-----------|------------|--------------------|---------|
| Method 1 vs Method 2 | 37 | 0.861 | 0.870 | 0.651 | −49,730 | [−404,847 ; +305,388] |
| Method 1 vs Method 3 | 37 | 0.802 | 0.810 | 0.441 | −49,054 | [−467,143 ; +369,035] |
| Method 2 vs Method 3 | 36 | **0.984** | **0.985** | 0.630 | +694 | [−123,905 ; +125,294] |

### Bland-Altman Interpretation
![Bland-Altman Panel](case_study_2/bland_altman_panel.png)

- **M1 vs M2 / M1 vs M3**: Both show large negative bias (~−49k cells/mL). The very wide limits of agreement indicate **proportional bias** — Method 1 undercounts more as abundance rises. This is not a fixed offset that can be corrected by a simple constant.
- **M2 vs M3**: Near-zero bias (+694). Wide absolute LoA are expected at high-count genera (proportional spread), but M2 and M3 are effectively interchangeable.

### Spearman Anomaly — M2 vs M3
CCC = 0.984 yet Spearman = 0.630. Root cause: **zero-inflation**. Many observations in the non-zero-pair subset still have one method reporting exactly 0, creating large tie-groups in ranks. Spearman averages tied ranks, collapsing the rank signal. CCC is the appropriate metric here.

### Agreement by Pond and Abundance Tier
![Agreement Breakdown](case_study_2/agreement_breakdown.png)

| Pond | MAPD |
|------|------|
| A1 | 148% |
| B7 | 147% |
| A2 | 145% |
| B2 | 133% |
| B1 | 128% |

| Abundance Tier | n rows | MAPD |
|----------------|--------|------|
| Low | 15 | **191%** |
| Mid | 14 | 163% |
| High | 14 | 64% |
| Zero (excluded) | 77 | — |

> **Key finding**: Low-abundance genera have the highest disagreement (191%), not mid-tier as initially reported. Rare organisms are harder to count consistently — this is the primary calibration target.

### Conclusions & Recommendations

1. **Overall agreement is good** (ICC = 0.889 on observed counts).
2. **Method 1 is the systematic outlier** — undercounts by ~50k cells/mL relative to both other methods, with proportional (not constant) bias. It cannot be corrected by a simple scalar.
3. **Methods 2 & 3 are interchangeable** — CCC = 0.984, near-zero bias.
4. **For model training**: use Method 2 or Method 3 as the reference standard. Either exclude Method 1 GA counts or recalibrate it against Method 2/3 first.
5. **Priority calibration target**: low-abundance genera (< 7,500 cells/mL mean) — disagreement is highest and most damaging for rare-species detection.

---

## Case Study 3 — Computer Vision Model Inference & Evaluation

### Objective
Evaluate a pretrained YOLOv8 waste-detection model against a client test set where the labelling scheme differs from the model's training classes.

### Model & Dataset

| Item | Detail |
|------|--------|
| Model | YOLOv8 (`best.pt`) |
| Test images | 378 `.jpg` files |
| GT label format | YOLO normalised coordinates — mix of bounding box (5 fields, 589 annotations) and polygon/segmentation (>5 fields, 26 annotations) |
| GT class | Class 0 = "plastic bottle" (client's merged class) |
| Inference conf | 0.25 (YOLO default) |
| Matching IoU | 0.50 |

**Model classes (5):**

| Class ID | Name | Plastic? |
|----------|------|----------|
| 0 | aluminum_soda_cans | No |
| 1 | glass_beverage_bottles | No |
| 2 | paper_cups | No |
| 3 | plastic_soda_bottles | **Yes** |
| 4 | plastic_water_bottles | **Yes** |

### Label Alignment
The client labels combine classes 3 and 4 into a single "plastic bottle" class. Model predictions for classes 3 and 4 are merged before evaluation. Non-plastic predictions (classes 0–2) are not evaluated — they would register as false positives in the client's scheme if counted.

### Evaluation Results

| Metric | Value |
|--------|-------|
| **Precision** | **67.4%** |
| **Recall** | **52.0%** |
| **F1-Score** | **58.7%** |
| **AP @ IoU 0.50** | **0.410** |
| Mean IoU (true positives) | 0.832 |
| True Positives | 321 |
| False Positives | 155 |
| False Negatives | 296 |

**Prediction volume breakdown:**

| Category | Count |
|----------|-------|
| Plastic water bottle (class 4) | 414 |
| Plastic soda bottle (class 3) | 62 |
| **Total plastic predictions** | **476** |
| Glass bottles (class 1, not evaluated) | 51 |
| Paper cups (class 2, not evaluated) | 23 |
| Aluminum cans (class 0, not evaluated) | 14 |

### Strengths
- **Excellent localisation**: mean IoU on true positives = 0.832 — when the model fires, the box is well-placed.
- **Precision aligns with client priority**: 67.4% precision means most detections are correct. This matters because the client identified false positives as the more costly error.
- **Clean class separation**: only 88 non-plastic detections across 378 images.

### Failure Modes
- **Low recall (52%)**: 296 of 617 ground-truth bottles were missed — roughly 1 in 2.
- **AP@50 = 0.41**: no threshold achieves both precision >70% and recall >70% simultaneously. Best achievable F1 on the PR curve is 0.594.
- **Sub-type imbalance**: the model predicts 6.7× more water bottles than soda bottles. This bias is hidden by label merging but could affect real-world performance.
- **Proportional errors**: agreement between predictions and GT degrades at higher object density (images with up to 13 boxes).

### Recommendation

> **Verdict: Not ready for deployment at current settings. Raise confidence threshold before any pilot.**

Since false positives are more costly to the client:

| Step | Action |
|------|--------|
| **Immediate** | Raise `conf` from 0.25 → 0.40–0.50. Re-measure precision/recall. |
| **Short-term** | Fine-tune on hard-negative images to improve recall without sacrificing precision. |
| **Before go-live** | Obtain sub-type annotations to diagnose soda vs water detection gap. |
| **Pilot** | Run in low-stakes stream before full deployment. |

### Deliverable
[`case_study_3/outputs/case_study_3_presentation.pptx`](case_study_3/outputs/case_study_3_presentation.pptx) — 10-slide client presentation covering approach, label alignment, all metrics, strengths/failure modes, and a clear recommendation.

---

## How to Use

### 1. Working with the Clean Plankton Dataset (CS1)

The main output is [`case_study_1/clean_plankton_dataset.csv`](case_study_1/clean_plankton_dataset.csv). Load it with pandas:

```python
import pandas as pd

df = pd.read_csv('case_study_1/clean_plankton_dataset.csv')
```

**Common filters and their purpose:**

```python
# Only rows where all three methods were measured (cross-method comparison)
df_m1 = df[df['method_1_measured'] == True]          # 64 rows

# Only rows where at least one organism was actually detected
df_present = df[df['all_zero_flag'] == False]         # 98 rows

# Combine: measured by all methods AND at least one detection
df_full = df[df['method_1_measured'] & ~df['all_zero_flag']]

# Exclude outliers before modelling
df_clean = df[df['outlier_any'] == False]

# Filter by toxicity
df_toxic = df[df['toxicity_class'] == 'toxic']
df_known = df[df['toxicity_class'].isin(['toxic', 'non_toxic'])]

# Filter by pond
df_a1 = df[df['pond'] == 'A1']

# Filter to a specific taxonomic group
df_green = df[df['taxonomic_group'].str.contains('green Algae', case=False, na=False)]
```

**Aggregation examples:**

```python
# Total abundance per genus across all ponds and methods
df['total'] = df[['method_1_count', 'method_2_count', 'method_3_count']].sum(axis=1)
top_genera = df.groupby('genus')['total'].sum().sort_values(ascending=False)

# Count-weighted toxicity distribution
tox_abundance = df.groupby('toxicity_class')['total'].sum()
tox_pct = tox_abundance / tox_abundance.sum() * 100

# Per-pond, per-method totals (Method 2 and 3 only — full coverage)
pivot = df.pivot_table(values=['method_2_count', 'method_3_count'],
                       index='pond', aggfunc='sum')

# Genera present in a specific pond
df[df['pond'] == 'B2'][df['all_zero_flag'] == False]['genus'].tolist()
```

> **Do not use `method_1_count` NaN as 0.** NaN means the genus was not measured by Method 1 at all (confirmed domain expert 2026-05-11). Use `fillna(0)` only after filtering to `method_1_measured = True`.

---

### 2. Working with IAA Results (CS2)

All agreement outputs are in [`case_study_2/`](case_study_2/).

```python
import pandas as pd, json

# Pairwise metrics (CCC, Pearson, Spearman, Bland-Altman bias & LoA)
ag = pd.read_csv('case_study_2/agreement_metrics.csv')
print(ag[['pair', 'ccc', 'ba_bias', 'ba_loa_lower', 'ba_loa_upper']])

# ICC summary (all rows vs non-zero rows)
with open('case_study_2/icc_summary.json') as f:
    icc = json.load(f)
print(f"ICC (non-zero): {icc['icc_nonzero_rows']}")   # use this for reporting

# Agreement by pond
pond = pd.read_csv('case_study_2/agreement_by_pond.csv')

# Agreement by abundance tier (zero rows excluded)
tier = pd.read_csv('case_study_2/agreement_by_abundance.csv')
tier_nonzero = tier[tier['abundance_tier'] != 'zero']
```

**Key rules for using these results:**

| Situation | Use |
|-----------|-----|
| Reporting overall agreement | `icc_nonzero_rows` (0.889) — not the inflated all-rows value |
| Choosing a reference method | Method 2 or Method 3 (CCC = 0.984, near-zero bias) |
| Using Method 1 GA counts | Recalibrate against Method 2/3 first — bias is proportional, not constant |
| Comparing Spearman vs CCC | Prefer CCC; Spearman is suppressed by zero-inflation in this dataset |

**Visualisations** (open directly or embed in reports):

```
case_study_2/bland_altman_panel.png      # bias & limits of agreement per pair
case_study_2/agreement_metrics_chart.png # CCC / Pearson / Spearman + ICC bars
case_study_2/agreement_breakdown.png     # MAPD by pond and abundance tier
```

---

### 3. Running the CV Inference Pipeline (CS3)

#### First-time setup

```bash
python3 -m pip install ultralytics torch
```

#### Run inference + evaluation

```bash
python3 case_study_3/run_pipeline.py
```

What this does:
1. Loads ground-truth labels from `case_study_3/labels/labels/` (handles both bounding-box and polygon formats automatically)
2. Runs YOLOv8 inference on all images in `case_study_3/images/images/`
3. Merges plastic soda (class 3) + water (class 4) predictions → single plastic class
4. Matches predictions to GT boxes with IoU ≥ 0.50 (greedy, confidence-ranked)
5. Saves all outputs to `case_study_3/outputs/`

#### Changing the confidence threshold

Open [`case_study_3/run_pipeline.py`](case_study_3/run_pipeline.py) and edit line 19:

```python
CONF_THRESH = 0.25   # default — lower = more detections, lower precision
                     # recommended: try 0.40–0.50 to reduce false positives
```

Re-run the script after changing. All output files will be overwritten.

#### Reading evaluation results

```python
import json

with open('case_study_3/outputs/metrics.json') as f:
    m = json.load(f)

print(f"Precision : {m['precision']:.1%}")   # 67.4%
print(f"Recall    : {m['recall']:.1%}")      # 52.0%
print(f"F1        : {m['f1']:.1%}")          # 58.7%
print(f"AP@50     : {m['ap50']:.3f}")        # 0.410
print(f"Mean IoU  : {m['mean_iou_tp']:.3f}") # 0.832 (on true positives only)

# Per-class prediction counts
with open('case_study_3/outputs/per_class_counts.json') as f:
    counts = json.load(f)   # keys are model class IDs as strings

# PR curve data (for custom threshold analysis)
with open('case_study_3/outputs/pr_curve.json') as f:
    pr = json.load(f)
# pr['recall'] and pr['precision'] are parallel lists, one entry per prediction
```

#### Rebuilding the PowerPoint presentation

```bash
python3 case_study_3/build_presentation.py
```

Regenerates `case_study_3/outputs/case_study_3_presentation.pptx`. Run this after any metrics change (e.g. after adjusting the confidence threshold) — the script reads `outputs/*.json` at build time so the slides will reflect the latest numbers automatically.

---

## How to Reproduce from Scratch

### Prerequisites

```bash
python3 -m pip install pandas numpy scipy matplotlib python-pptx ultralytics torch
```

### Case Study 1 & 2

```bash
# Requires Dataset 1.xlsx at the path specified in the script
python3 case_study_1_2.py
```

Outputs written to `case_study_1/` and `case_study_2/`.

### Case Study 3 — Inference & Evaluation

```bash
python3 case_study_3/run_pipeline.py
```

Outputs written to `case_study_3/outputs/`. Requires `best.pt`, test images in `case_study_3/images/images/`, and labels in `case_study_3/labels/labels/`.

**Key implementation notes:**
- `res.path` in Ultralytics returns sequential names (`image0.jpg`) when a list of paths is passed — the pipeline uses `zip(image_files, results)` to correctly map predictions back to filenames.
- Ground-truth labels are auto-detected as bounding box (5 fields) or polygon (>5 fields). Polygons are converted to axis-aligned bounding boxes for evaluation.

### Case Study 3 — Rebuild Presentation

```bash
python3 case_study_3/build_presentation.py
```

Regenerates `case_study_3/outputs/case_study_3_presentation.pptx`.

---

## Open Items

| Item | Owner | Status |
|------|-------|--------|
| Retrieve `sampling_date` from source data | Data owner | Blocked — not in Excel |
| Confirm if other Method 1 nulls outside GA follow the same "not measured" rule | Domain expert | CS1 GA confirmed ✓; others assumed same |
| Determine optimal confidence threshold for CS3 deployment | Client + DS team | Pending threshold tuning experiment |
| Fine-tune model to improve recall (currently 52%) | DS team | Planned post-threshold decision |
| Obtain per-sub-type (soda vs water) GT labels for CS3 | Client | Not yet requested |
