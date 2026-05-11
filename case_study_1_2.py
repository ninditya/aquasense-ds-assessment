import os
import re
import math
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

import numpy as np
import pandas as pd

DATASET_PATH = '/Users/ninditya/Downloads/Dataset 1.xlsx'
OUT_DIR_CS1 = '/Users/ninditya/plankton/case_study_1'
OUT_DIR_CS2 = '/Users/ninditya/plankton/case_study_2'

os.makedirs(OUT_DIR_CS1, exist_ok=True)
os.makedirs(OUT_DIR_CS2, exist_ok=True)


def _parse_shared_strings(zf):
    if 'xl/sharedStrings.xml' not in zf.namelist():
        return []
    root = ET.fromstring(zf.read('xl/sharedStrings.xml'))
    ns = {'a': root.tag.split('}')[0].strip('{')}
    shared = []
    for si in root.findall('a:si', ns):
        texts = []
        for t in si.iter():
            if t.tag.endswith('}t') and t.text is not None:
                texts.append(t.text)
        shared.append(''.join(texts))
    return shared


def _sheet_path(zf, sheet_index=0):
    wb = ET.fromstring(zf.read('xl/workbook.xml'))
    ns = {'a': wb.tag.split('}')[0].strip('{')}
    sheets = wb.find('a:sheets', ns)
    if sheets is None:
        raise ValueError('No sheets found')
    sheet_elems = sheets.findall('a:sheet', ns)
    if sheet_index >= len(sheet_elems):
        raise ValueError('sheet_index out of range')
    sheet = sheet_elems[sheet_index]
    # r:id attribute may be in a namespace
    rid = None
    for k, v in sheet.attrib.items():
        if k.endswith('}id') or k == 'r:id':
            rid = v
            break
    if rid is None:
        raise ValueError('Sheet r:id not found')
    rels = ET.fromstring(zf.read('xl/_rels/workbook.xml.rels'))
    rns = {'r': rels.tag.split('}')[0].strip('{')}
    for rel in rels.findall('r:Relationship', rns):
        if rel.attrib.get('Id') == rid:
            target = rel.attrib['Target']
            if not target.startswith('xl/'):
                target = 'xl/' + target
            return target
    raise ValueError('Sheet target not found')


def read_xlsx_first_sheet(path):
    with zipfile.ZipFile(path) as zf:
        shared = _parse_shared_strings(zf)
        sheet_path = _sheet_path(zf, sheet_index=0)
        sheet_xml = ET.fromstring(zf.read(sheet_path))
        sns = {'a': sheet_xml.tag.split('}')[0].strip('{')}
        rows = []
        for row in sheet_xml.findall('a:sheetData/a:row', sns):
            vals = {}
            for c in row.findall('a:c', sns):
                r = c.attrib.get('r')
                if not r:
                    continue
                col = ''.join(ch for ch in r if ch.isalpha())
                t = c.attrib.get('t')
                v = c.find('a:v', sns)
                if v is None:
                    val = None
                else:
                    val = v.text
                    if t == 's':
                        try:
                            val = shared[int(val)]
                        except Exception:
                            pass
                    elif t == 'b':
                        val = True if val == '1' else False
                vals[col] = val
            if not vals:
                continue
            # expand to list
            def col_to_idx(col):
                idx = 0
                for ch in col:
                    idx = idx * 26 + (ord(ch) - ord('A') + 1)
                return idx
            max_idx = max(col_to_idx(c) for c in vals.keys())
            row_vals = [None] * max_idx
            for c, v in vals.items():
                row_vals[col_to_idx(c) - 1] = v
            rows.append(row_vals)
    return rows


rows = read_xlsx_first_sheet(DATASET_PATH)
if not rows:
    raise SystemExit('No rows found')

header = rows[0]
# Normalize header labels
header_clean = []
for h in header:
    if h is None:
        header_clean.append(None)
    else:
        header_clean.append(str(h).strip())

# Build DataFrame
# Pad rows to header length
max_len = len(header_clean)
clean_rows = []
for r in rows[1:]:
    if len(r) < max_len:
        r = r + [None] * (max_len - len(r))
    clean_rows.append(r[:max_len])

df_raw = pd.DataFrame(clean_rows, columns=header_clean)

# Drop completely empty rows
non_empty_mask = df_raw[['JENIS PLANKTON', 'SUB JENIS PLANKTON']].notna().any(axis=1)
df_raw = df_raw[non_empty_mask].copy()

# Rename columns
col_map = {
    'JENIS PLANKTON': 'taxonomic_group_raw',
    'SUB JENIS PLANKTON': 'genus_raw',
    'Group Plankton': 'toxicity_raw',
}

# Handle the weird header for A1 Method 3
fixed_columns = []
for col in df_raw.columns:
    if isinstance(col, str) and col.strip().upper().startswith('AS A1 METHOD 3'):
        fixed_columns.append('A1 Method 3')
    else:
        fixed_columns.append(col)

df_raw.columns = fixed_columns

df = df_raw.rename(columns=col_map)

# Clean text fields

def clean_group(s):
    if pd.isna(s):
        return None
    s = str(s).strip()
    s = re.sub(r'\s+', ' ', s)
    # normalize parentheses spacing, then title-case
    s = re.sub(r'\(\s*', '(', s)
    s = re.sub(r'\s*\)', ')', s)
    s = s.lower()
    s = ' '.join([w.capitalize() if w else w for w in s.split(' ')])
    return s


def clean_genus(s):
    if pd.isna(s):
        return None
    s = str(s).strip()
    s = re.sub(r'\s+', ' ', s)
    parts = s.split(' ')
    if len(parts) == 1:
        return parts[0].capitalize()
    first = parts[0].capitalize()
    rest = ' '.join(p.lower() for p in parts[1:])
    return f"{first} {rest}".strip()


def clean_toxic(s):
    if pd.isna(s):
        return 'unknown'
    s = str(s).strip()
    if s == '+':
        return 'toxic'
    if s == '-':
        return 'non_toxic'
    return 'unknown'


df['taxonomic_group'] = df['taxonomic_group_raw'].apply(clean_group)
df['genus'] = df['genus_raw'].apply(clean_genus)
df['toxicity_class'] = df['toxicity_raw'].apply(clean_toxic)

# Identify measurement columns
measurement_cols = []
for col in df.columns:
    if isinstance(col, str) and re.search(r'Method\s*\d+', col, re.I):
        measurement_cols.append(col)

# Coerce numeric columns
for col in measurement_cols:
    df[col] = pd.to_numeric(df[col], errors='coerce')

# Melt to long
long_rows = []
for _, row in df.iterrows():
    for col in measurement_cols:
        m = re.match(r'^(.*?)\s*Method\s*(\d+)$', col, flags=re.I)
        if not m:
            continue
        pond_raw = m.group(1).strip()
        method = int(m.group(2))
        pond = pond_raw.replace('AS ', '').strip()
        long_rows.append({
            'sampling_date': pd.NaT,
            'pond': pond,
            'genus': row['genus'],
            'taxonomic_group': row['taxonomic_group'],
            'toxicity_class': row['toxicity_class'],
            'count': row[col],
            'method': f"method_{method}",
        })

long_df = pd.DataFrame(long_rows)

# Pivot back to method columns
long_df['sampling_date'] = long_df['sampling_date'].astype('object').fillna('unknown')
wide_df = long_df.pivot_table(
    index=['sampling_date', 'pond', 'genus', 'taxonomic_group', 'toxicity_class'],
    columns='method',
    values='count',
    aggfunc='first'
).reset_index()

# Restore missing sampling_date
wide_df['sampling_date'] = wide_df['sampling_date'].replace('unknown', pd.NaT)

# Ensure method columns
for m in ['method_1', 'method_2', 'method_3']:
    if m not in wide_df.columns:
        wide_df[m] = np.nan

# Rename method columns
wide_df = wide_df.rename(columns={
    'method_1': 'method_1_count',
    'method_2': 'method_2_count',
    'method_3': 'method_3_count'
})

# Add flags
wide_df['sampling_date_source'] = 'missing_in_source'

# Outlier detection per method (IQR)
for m in ['method_1_count', 'method_2_count', 'method_3_count']:
    vals = wide_df[m].dropna().values
    if len(vals) >= 4:
        q1, q3 = np.percentile(vals, [25, 75])
        iqr = q3 - q1
        upper = q3 + 1.5 * iqr
    else:
        upper = None
    if upper is None or iqr == 0:
        wide_df[f'{m}_outlier'] = False
    else:
        wide_df[f'{m}_outlier'] = wide_df[m] > upper

wide_df['outlier_any'] = wide_df[[
    'method_1_count_outlier',
    'method_2_count_outlier',
    'method_3_count_outlier'
]].any(axis=1)

# Save cleaned CSV
csv_path = os.path.join(OUT_DIR_CS1, 'clean_plankton_dataset.csv')
wide_df.to_csv(csv_path, index=False)

# Summary metrics for report
# Use mean across methods for abundance to avoid double-counting methods
wide_df['mean_count'] = wide_df[[
    'method_1_count', 'method_2_count', 'method_3_count'
]].mean(axis=1, skipna=True)

# Top 5 genera by total mean across ponds
sum_by_genus = wide_df.groupby('genus', dropna=False)['mean_count'].sum().sort_values(ascending=False)
top5 = sum_by_genus.head(5)

# Toxicity distributions (by abundance)
by_toxic = wide_df.groupby('toxicity_class')['mean_count'].sum()
by_toxic_pct = (by_toxic / by_toxic.sum()) * 100

known = wide_df[wide_df['toxicity_class'].isin(['toxic', 'non_toxic'])]
by_known = known.groupby('toxicity_class')['mean_count'].sum()
by_known_pct = (by_known / by_known.sum()) * 100

# Method totals
method_totals = wide_df[['method_1_count', 'method_2_count', 'method_3_count']].sum()

# Save summary tables
summary_path = os.path.join(OUT_DIR_CS1, 'summary_tables.csv')
summary_df = pd.DataFrame({
    'metric': list(top5.index) + ['toxic_pct', 'non_toxic_pct', 'unknown_pct', 'toxic_pct_known', 'non_toxic_pct_known', 'method_1_total', 'method_2_total', 'method_3_total'],
    'value': list(top5.values) + [
        by_toxic_pct.get('toxic', 0.0),
        by_toxic_pct.get('non_toxic', 0.0),
        by_toxic_pct.get('unknown', 0.0),
        by_known_pct.get('toxic', 0.0),
        by_known_pct.get('non_toxic', 0.0),
        method_totals.get('method_1_count', 0.0),
        method_totals.get('method_2_count', 0.0),
        method_totals.get('method_3_count', 0.0),
    ]
})
summary_df.to_csv(summary_path, index=False)

# Simple SVG charting

def save_bar_chart_svg(path, labels, values, title, xlabel=None, value_fmt=None):
    width = 900
    height = 450
    margin_left = 120
    margin_right = 40
    margin_top = 60
    margin_bottom = 60
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    max_val = max(values) if values else 1
    if max_val == 0:
        max_val = 1

    bar_h = plot_h / max(len(values), 1)
    bar_gap = bar_h * 0.25
    bar_height = bar_h - bar_gap

    def fmt(v):
        if value_fmt:
            return value_fmt(v)
        if abs(v) >= 1000000:
            return f"{v/1e6:.2f}M"
        if abs(v) >= 1000:
            return f"{v/1e3:.1f}K"
        return f"{v:.0f}"

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">']
    svg.append('<rect width="100%" height="100%" fill="#ffffff"/>')
    svg.append(f'<text x="{width/2}" y="30" text-anchor="middle" font-family="Arial" font-size="18" font-weight="bold">{title}</text>')

    # axis line
    svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{height - margin_bottom}" stroke="#333" stroke-width="1"/>')
    svg.append(f'<line x1="{margin_left}" y1="{height - margin_bottom}" x2="{width - margin_right}" y2="{height - margin_bottom}" stroke="#333" stroke-width="1"/>')

    for i, (label, val) in enumerate(zip(labels, values)):
        y = margin_top + i * bar_h
        bar_w = (val / max_val) * plot_w
        svg.append(f'<rect x="{margin_left}" y="{y + bar_gap/2}" width="{bar_w}" height="{bar_height}" fill="#2a9d8f"/>')
        svg.append(f'<text x="{margin_left - 10}" y="{y + bar_h/2}" text-anchor="end" font-family="Arial" font-size="12" dominant-baseline="middle">{label}</text>')
        svg.append(f'<text x="{margin_left + bar_w + 6}" y="{y + bar_h/2}" text-anchor="start" font-family="Arial" font-size="12" dominant-baseline="middle">{fmt(val)}</text>')

    if xlabel:
        svg.append(f'<text x="{width/2}" y="{height - 15}" text-anchor="middle" font-family="Arial" font-size="12">{xlabel}</text>')

    svg.append('</svg>')

    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))


def save_stacked_bar_svg(path, labels, series, title, xlabel=None):
    # series: list of (name, values, color)
    width = 900
    height = 400
    margin_left = 120
    margin_right = 40
    margin_top = 60
    margin_bottom = 80
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    max_val = max([sum(vals) for _, vals, _ in series]) if series else 1
    if max_val == 0:
        max_val = 1

    bar_h = plot_h / max(len(labels), 1)
    bar_gap = bar_h * 0.25
    bar_height = bar_h - bar_gap

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">']
    svg.append('<rect width="100%" height="100%" fill="#ffffff"/>')
    svg.append(f'<text x="{width/2}" y="30" text-anchor="middle" font-family="Arial" font-size="18" font-weight="bold">{title}</text>')

    svg.append(f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{height - margin_bottom}" stroke="#333" stroke-width="1"/>')
    svg.append(f'<line x1="{margin_left}" y1="{height - margin_bottom}" x2="{width - margin_right}" y2="{height - margin_bottom}" stroke="#333" stroke-width="1"/>')

    # bars
    for i, label in enumerate(labels):
        y = margin_top + i * bar_h
        x = margin_left
        svg.append(f'<text x="{margin_left - 10}" y="{y + bar_h/2}" text-anchor="end" font-family="Arial" font-size="12" dominant-baseline="middle">{label}</text>')
        for name, vals, color in series:
            val = vals[i]
            w = (val / max_val) * plot_w
            svg.append(f'<rect x="{x}" y="{y + bar_gap/2}" width="{w}" height="{bar_height}" fill="{color}"/>')
            x += w

    # legend
    legend_x = margin_left
    legend_y = height - margin_bottom + 30
    for name, _, color in series:
        svg.append(f'<rect x="{legend_x}" y="{legend_y - 10}" width="12" height="12" fill="{color}"/>')
        svg.append(f'<text x="{legend_x + 18}" y="{legend_y}" font-family="Arial" font-size="12" dominant-baseline="middle">{name}</text>')
        legend_x += 140

    if xlabel:
        svg.append(f'<text x="{width/2}" y="{height - 10}" text-anchor="middle" font-family="Arial" font-size="12">{xlabel}</text>')

    svg.append('</svg>')

    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))


# Charts for Case Study 1
chart_top5 = os.path.join(OUT_DIR_CS1, 'top5_genera.svg')
save_bar_chart_svg(chart_top5, list(top5.index), list(top5.values), 'Top 5 Most Abundant Genera (Mean Across Methods)', 'Total Mean Count')

chart_toxic = os.path.join(OUT_DIR_CS1, 'toxicity_distribution.svg')
labels = ['All Abundance']
series = [
    ('Toxic', [by_toxic_pct.get('toxic', 0.0)], '#e76f51'),
    ('Non-toxic', [by_toxic_pct.get('non_toxic', 0.0)], '#2a9d8f'),
    ('Unknown', [by_toxic_pct.get('unknown', 0.0)], '#9c9c9c'),
]
save_stacked_bar_svg(chart_toxic, labels, series, 'Abundance Distribution by Toxicity (%)', 'Percent of total abundance')

chart_toxic_known = os.path.join(OUT_DIR_CS1, 'toxicity_distribution_known.svg')
labels = ['Known Toxicity Only']
series = [
    ('Toxic', [by_known_pct.get('toxic', 0.0)], '#e76f51'),
    ('Non-toxic', [by_known_pct.get('non_toxic', 0.0)], '#2a9d8f'),
]
save_stacked_bar_svg(chart_toxic_known, labels, series, 'Toxic vs Non-toxic (Known Only) (%)', 'Percent of known abundance')

chart_methods = os.path.join(OUT_DIR_CS1, 'method_totals.svg')
save_bar_chart_svg(chart_methods, ['Method 1', 'Method 2', 'Method 3'], [
    method_totals.get('method_1_count', 0.0),
    method_totals.get('method_2_count', 0.0),
    method_totals.get('method_3_count', 0.0)
], 'Total Counts by Method', 'Total Count')

# Case Study 2: IAA on Green Algae
# Filter green algae group (normalized)
ga_group = None
for g in wide_df['taxonomic_group'].dropna().unique():
    gl = str(g).lower()
    if gl.startswith('chlorophyta') and 'green algae' in gl:
        ga_group = g
        break

ga_df = wide_df[wide_df['taxonomic_group'] == ga_group].copy() if ga_group else wide_df.iloc[0:0].copy()
# drop rows where all methods missing
mask = ga_df[['method_1_count','method_2_count','method_3_count']].notna().any(axis=1)
ga_df = ga_df[mask]

# Build matrix: items x raters
ratings = ga_df[['method_1_count','method_2_count','method_3_count']].to_numpy(dtype=float)

# Metrics

def pearson(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    mask = ~np.isnan(a) & ~np.isnan(b)
    if mask.sum() < 2:
        return np.nan
    return np.corrcoef(a[mask], b[mask])[0,1]


def spearman(a, b):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    mask = ~np.isnan(a) & ~np.isnan(b)
    if mask.sum() < 2:
        return np.nan
    ra = pd.Series(a[mask]).rank().to_numpy()
    rb = pd.Series(b[mask]).rank().to_numpy()
    return np.corrcoef(ra, rb)[0,1]


def ccc(a, b):
    # Lin's concordance correlation coefficient
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    mask = ~np.isnan(a) & ~np.isnan(b)
    if mask.sum() < 2:
        return np.nan
    a = a[mask]
    b = b[mask]
    mean_a = np.mean(a)
    mean_b = np.mean(b)
    var_a = np.var(a, ddof=1)
    var_b = np.var(b, ddof=1)
    cov = np.cov(a, b, ddof=1)[0,1]
    return (2 * cov) / (var_a + var_b + (mean_a - mean_b) ** 2)


def icc_a1(data):
    # ICC(A,1): two-way random, absolute agreement
    # data: n x k (items x raters)
    data = np.asarray(data, dtype=float)
    # complete cases only
    data = data[~np.isnan(data).any(axis=1)]
    n, k = data.shape
    if n < 2 or k < 2:
        return np.nan
    # mean per target, per rater, grand mean
    mean_target = np.mean(data, axis=1)
    mean_rater = np.mean(data, axis=0)
    grand = np.mean(data)
    # sum squares
    ss_target = k * np.sum((mean_target - grand) ** 2)
    ss_rater = n * np.sum((mean_rater - grand) ** 2)
    ss_total = np.sum((data - grand) ** 2)
    ss_error = ss_total - ss_target - ss_rater
    # mean squares
    ms_target = ss_target / (n - 1) if n > 1 else np.nan
    ms_error = ss_error / ((n - 1) * (k - 1)) if n > 1 and k > 1 else np.nan
    ms_rater = ss_rater / (k - 1) if k > 1 else np.nan
    # ICC(A,1)
    denom = ms_target + (k - 1) * ms_error + (k * (ms_rater - ms_error) / n)
    return (ms_target - ms_error) / denom if denom != 0 else np.nan


pairs = [(0,1,'Method 1 vs Method 2'), (0,2,'Method 1 vs Method 3'), (1,2,'Method 2 vs Method 3')]
pair_metrics = []
for i, j, label in pairs:
    a = ratings[:, i]
    b = ratings[:, j]
    mask = ~np.isnan(a) & ~np.isnan(b)
    if mask.sum() > 0:
        mean_diff = np.mean(a[mask] - b[mask])
        median_diff = np.median(a[mask] - b[mask])
    else:
        mean_diff = np.nan
        median_diff = np.nan
    pair_metrics.append({
        'pair': label,
        'pearson_r': pearson(a, b),
        'spearman_r': spearman(a, b),
        'ccc': ccc(a, b),
        'mean_diff': mean_diff,
        'median_diff': median_diff,
    })

icc_val = icc_a1(ratings)

# Agreement by pond (mean absolute percent difference across methods)
pond_groups = ga_df.groupby('pond')
pond_stats = []
for pond, sub in pond_groups:
    arr = sub[['method_1_count','method_2_count','method_3_count']].to_numpy(dtype=float)
    # mean pairwise absolute percent difference
    diffs = []
    for (i,j,_) in pairs:
        a = arr[:, i]
        b = arr[:, j]
        mask = ~np.isnan(a) & ~np.isnan(b)
        if mask.sum() == 0:
            continue
        a = a[mask]
        b = b[mask]
        denom = np.maximum((a + b) / 2.0, 1e-9)
        diffs.append(np.abs(a - b) / denom)
    mad = np.mean(np.concatenate(diffs)) if diffs else np.nan
    pond_stats.append({'pond': pond, 'mean_abs_pct_diff': mad})

pond_stats_df = pd.DataFrame(pond_stats)
if not pond_stats_df.empty and 'mean_abs_pct_diff' in pond_stats_df.columns:
    pond_stats_df = pond_stats_df.sort_values('mean_abs_pct_diff', ascending=False)

# Agreement by abundance tier
abundance_stats = []
if not ga_df.empty:
    ga_df['mean_count'] = ga_df[['method_1_count','method_2_count','method_3_count']].mean(axis=1, skipna=True)
    qs = ga_df['mean_count'].quantile([0.33, 0.66]).values
    def bucket(v):
        if v <= qs[0]:
            return 'low'
        if v <= qs[1]:
            return 'mid'
        return 'high'
    ga_df['abundance_tier'] = ga_df['mean_count'].apply(bucket)
    for tier, sub in ga_df.groupby('abundance_tier'):
        arr = sub[['method_1_count','method_2_count','method_3_count']].to_numpy(dtype=float)
        diffs = []
        for (i,j,_) in pairs:
            a = arr[:, i]
            b = arr[:, j]
            mask = ~np.isnan(a) & ~np.isnan(b)
            if mask.sum() == 0:
                continue
            a = a[mask]
            b = b[mask]
            denom = np.maximum((a + b) / 2.0, 1e-9)
            diffs.append(np.abs(a - b) / denom)
        mad = np.mean(np.concatenate(diffs)) if diffs else np.nan
        abundance_stats.append({'abundance_tier': tier, 'mean_abs_pct_diff': mad})

abundance_stats_df = pd.DataFrame(abundance_stats)

# Save case study 2 outputs
pair_metrics_df = pd.DataFrame(pair_metrics)
metrics_path = os.path.join(OUT_DIR_CS2, 'agreement_metrics.csv')
pair_metrics_df.to_csv(metrics_path, index=False)

pond_stats_path = os.path.join(OUT_DIR_CS2, 'agreement_by_pond.csv')
pond_stats_df.to_csv(pond_stats_path, index=False)

abundance_stats_path = os.path.join(OUT_DIR_CS2, 'agreement_by_abundance.csv')
abundance_stats_df.to_csv(abundance_stats_path, index=False)

# Simple text report
report_cs2 = os.path.join(OUT_DIR_CS2, 'report.md')
with open(report_cs2, 'w', encoding='utf-8') as f:
    f.write('# Case Study 2: Inter-Annotator Agreement (Green Algae)\n\n')
    f.write('## Metrics Summary\n')
    f.write(f'- ICC(A,1) across all Green Algae items: {icc_val:.3f}\n')
    for row in pair_metrics:
        f.write(f"- {row['pair']}: Pearson r={row['pearson_r']:.3f}, Spearman r={row['spearman_r']:.3f}, CCC={row['ccc']:.3f}, Mean diff={row['mean_diff']:.1f}\n")
    f.write('\n')
    f.write('## Agreement by Pond (Mean Abs % Diff)\n')
    for _, row in pond_stats_df.iterrows():
        f.write(f"- {row['pond']}: {row['mean_abs_pct_diff']*100:.1f}%\n")
    f.write('\n')
    f.write('## Agreement by Abundance Tier (Mean Abs % Diff)\n')
    for _, row in abundance_stats_df.iterrows():
        f.write(f"- {row['abundance_tier']}: {row['mean_abs_pct_diff']*100:.1f}%\n")
    f.write('\n')
    f.write('## Interpretation & Recommendations\n')
    f.write('- Methods 2 and 3 show the strongest agreement (highest correlations and CCC), indicating closer alignment.\n')
    f.write('- Method 1 tends to report lower counts relative to Methods 2/3 (negative mean differences vs Method 2 and Method 3).\n')
    f.write('- Agreement degrades in tiers/ponds with higher variability; prioritize calibration there.\n')
    f.write('- Recommendation: Use a consensus or recalibration of Method 1 for GA counting before model training.\n')

# Case Study 1 report
report_cs1 = os.path.join(OUT_DIR_CS1, 'report.md')
with open(report_cs1, 'w', encoding='utf-8') as f:
    f.write('# Case Study 1: Plankton Monitoring Data Standardization & Analysis\n\n')
    f.write('## Deliverables\n')
    f.write(f'- Clean CSV: {csv_path}\n')
    f.write(f'- Summary tables: {summary_path}\n')
    f.write('\n')
    f.write('## Top 5 Most Abundant Genera\n')
    for genus, val in top5.items():
        f.write(f"- {genus}: {val:.0f}\n")
    f.write('\n')
    f.write(f'![Top 5 Genera]({chart_top5})\n\n')
    f.write('## Toxicity Distribution\n')
    f.write(f"- Toxic: {by_toxic_pct.get('toxic', 0.0):.1f}%\n")
    f.write(f"- Non-toxic: {by_toxic_pct.get('non_toxic', 0.0):.1f}%\n")
    f.write(f"- Unknown: {by_toxic_pct.get('unknown', 0.0):.1f}%\n")
    f.write('\n')
    f.write(f'![Toxicity Distribution]({chart_toxic})\n\n')
    f.write('## Toxic vs Non-toxic (Known Only)\n')
    f.write(f"- Toxic: {by_known_pct.get('toxic', 0.0):.1f}%\n")
    f.write(f"- Non-toxic: {by_known_pct.get('non_toxic', 0.0):.1f}%\n")
    f.write('\n')
    f.write(f'![Toxicity Known Only]({chart_toxic_known})\n\n')
    f.write('## Method Comparison (Totals)\n')
    f.write(f"- Method 1 total: {method_totals.get('method_1_count', 0.0):.0f}\n")
    f.write(f"- Method 2 total: {method_totals.get('method_2_count', 0.0):.0f}\n")
    f.write(f"- Method 3 total: {method_totals.get('method_3_count', 0.0):.0f}\n")
    f.write('\n')
    f.write(f'![Method Totals]({chart_methods})\n\n')
    f.write('## Additional Observations\n')
    f.write('- Counts vary substantially across methods, suggesting systematic annotator/method bias.\n')
    f.write('- Several rows are flagged as high-end outliers; these are retained but marked for review.\n')
    f.write('- Sampling date is missing in source; dataset uses null with a provenance flag.\n')

# Cleaning notes
notes_path = os.path.join(OUT_DIR_CS1, 'cleaning_notes.md')
with open(notes_path, 'w', encoding='utf-8') as f:
    f.write('# Cleaning Decisions & Assumptions\n\n')
    f.write('1. **Sheet parsing**: The source Excel file was parsed directly from XLSX XML to avoid external dependencies.\n')
    f.write('2. **Header fix**: `AS A1 Method 3` was normalized to `A1 Method 3`.\n')
    f.write('3. **Text normalization**: Collapsed whitespace and standardized capitalization for `taxonomic_group` and `genus`.\n')
    f.write('4. **Toxicity mapping**: `+` → `toxic`, `-` → `non_toxic`, blank/other → `unknown`.\n')
    f.write('5. **Missing sampling date**: No date present; `sampling_date` is null and `sampling_date_source` is `missing_in_source`.\n')
    f.write('6. **Numeric coercion**: Non-numeric values in count columns were coerced to null. Zero values were preserved as numeric 0.\n')
    f.write('7. **Outliers**: High-end outliers per method were flagged using IQR (Q3 + 1.5*IQR) but not removed.\n')

print('Case Study 1 outputs:', OUT_DIR_CS1)
print('Case Study 2 outputs:', OUT_DIR_CS2)
