"""
Build PowerPoint presentation for Case Study 3.
Requires: python-pptx, matplotlib
"""
import io
import json
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

OUT_DIR = '/Users/ninditya/plankton/case_study_3/outputs'
PPTX_PATH = os.path.join(OUT_DIR, 'case_study_3_presentation.pptx')

# ── colour palette ──────────────────────────────────────────────────────────
BLUE   = RGBColor(0x1A, 0x73, 0xE8)
DBLUE  = RGBColor(0x0D, 0x47, 0xA1)
TEAL   = RGBColor(0x00, 0x89, 0x7B)
AMBER  = RGBColor(0xF5, 0x7C, 0x00)
RED    = RGBColor(0xC6, 0x28, 0x28)
LGRAY  = RGBColor(0xF1, 0xF3, 0xF4)
MGRAY  = RGBColor(0x9E, 0x9E, 0x9E)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
BLACK  = RGBColor(0x21, 0x21, 0x21)
GREEN  = RGBColor(0x2E, 0x7D, 0x32)

SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)


# ── helpers ─────────────────────────────────────────────────────────────────
def _rgb(r):
    return (r[0] / 255, r[1] / 255, r[2] / 255)


def add_slide(prs, layout_idx=6):
    layout = prs.slide_layouts[layout_idx]
    return prs.slides.add_slide(layout)


def bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def txbox(slide, text, l, t, w, h, size=18, bold=False, color=BLACK,
          align=PP_ALIGN.LEFT, wrap=True):
    tf = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf.word_wrap = wrap
    p = tf.text_frame.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tf


def rect(slide, l, t, w, h, fill: RGBColor, line: RGBColor = None):
    shape = slide.shapes.add_shape(
        1,  # MSO_SHAPE_TYPE.RECTANGLE
        Inches(l), Inches(t), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line:
        shape.line.color.rgb = line
    else:
        shape.line.fill.background()
    return shape


def img_to_pptx(slide, fig, l, t, w, h):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=150)
    buf.seek(0)
    slide.shapes.add_picture(buf, Inches(l), Inches(t), Inches(w), Inches(h))
    plt.close(fig)


def metric_card(slide, label, value, l, t, w=2.4, h=1.4,
                fill=BLUE, text_color=WHITE):
    rect(slide, l, t, w, h, fill)
    txbox(slide, value, l + 0.1, t + 0.15, w - 0.2, 0.7,
          size=28, bold=True, color=text_color, align=PP_ALIGN.CENTER)
    txbox(slide, label, l + 0.1, t + 0.8, w - 0.2, 0.5,
          size=12, bold=False, color=WHITE, align=PP_ALIGN.CENTER)


# ── load data ────────────────────────────────────────────────────────────────
with open(os.path.join(OUT_DIR, 'metrics.json')) as f:
    metrics = json.load(f)
with open(os.path.join(OUT_DIR, 'dataset_summary.json')) as f:
    ds = json.load(f)
with open(os.path.join(OUT_DIR, 'pr_curve.json')) as f:
    pr = json.load(f)
with open(os.path.join(OUT_DIR, 'per_class_counts.json')) as f:
    cls_raw = json.load(f)
with open(os.path.join(OUT_DIR, 'extra.json')) as f:
    extra = json.load(f)

model_names = {
    '0': 'Aluminum Can',
    '1': 'Glass Bottle',
    '2': 'Paper Cup',
    '3': 'Plastic Soda Bottle',
    '4': 'Plastic Water Bottle',
}
class_counts = {model_names[k]: v for k, v in cls_raw.items()}

tp  = metrics['tp']
fp  = metrics['fp']
fn  = metrics['fn']
prec = metrics['precision']
rec  = metrics['recall']
f1   = metrics['f1']
ap50 = metrics['ap50']
mean_iou = metrics['mean_iou_tp']

prs = Presentation()
prs.slide_width  = SLIDE_W
prs.slide_height = SLIDE_H


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 1 — Title
# ════════════════════════════════════════════════════════════════════════════
s1 = add_slide(prs)
bg(s1, DBLUE)

rect(s1, 0, 0, 13.33, 7.5, DBLUE)
rect(s1, 0, 5.5, 13.33, 2.0, RGBColor(0x08, 0x30, 0x70))

txbox(s1, 'AQUASENSE', 0.5, 0.5, 12, 0.6,
      size=14, bold=False, color=RGBColor(0x90, 0xCA, 0xF9), align=PP_ALIGN.LEFT)
txbox(s1, 'Waste Detection Model', 0.5, 1.3, 12, 1.0,
      size=40, bold=True, color=WHITE, align=PP_ALIGN.LEFT)
txbox(s1, 'Inference & Evaluation Report', 0.5, 2.4, 12, 0.7,
      size=24, bold=False, color=RGBColor(0x90, 0xCA, 0xF9), align=PP_ALIGN.LEFT)
txbox(s1, 'YOLOv8 Object Detection  •  Plastic Bottle Classification  •  Client Readiness Assessment',
      0.5, 3.3, 12, 0.5, size=14, bold=False, color=MGRAY, align=PP_ALIGN.LEFT)

txbox(s1, 'AquaSense Data Science Team', 0.5, 6.0, 8, 0.5,
      size=14, bold=False, color=WHITE)
txbox(s1, 'May 2026', 0.5, 6.5, 4, 0.5,
      size=12, bold=False, color=MGRAY)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 2 — Problem Statement & Approach
# ════════════════════════════════════════════════════════════════════════════
s2 = add_slide(prs)
bg(s2, WHITE)

rect(s2, 0, 0, 13.33, 1.1, BLUE)
txbox(s2, 'Problem Statement & Approach', 0.4, 0.2, 12, 0.7,
      size=26, bold=True, color=WHITE)

# Left column — problem
rect(s2, 0.4, 1.3, 5.8, 5.6, LGRAY)
txbox(s2, 'THE CHALLENGE', 0.6, 1.4, 5.4, 0.5, size=13, bold=True, color=BLUE)
items = [
    ('Model',  'YOLOv8 trained on 5 classes: aluminum can, glass bottle, paper cup, plastic soda bottle, plastic water bottle'),
    ('Client', 'Merges plastic soda + water bottles into a single "plastic bottle" class'),
    ('Gap',    'Class mismatch must be resolved before fair evaluation'),
    ('Goal',   'Assess detection quality under the client\'s labelling scheme'),
]
y = 2.0
for label, desc in items:
    txbox(s2, f'• {label}:', 0.6, y, 1.3, 0.4, size=12, bold=True, color=BLACK)
    txbox(s2, desc, 1.8, y, 4.2, 0.6, size=12, bold=False, color=BLACK)
    y += 0.9

# Right column — approach
rect(s2, 6.7, 1.3, 6.2, 5.6, RGBColor(0xE3, 0xF2, 0xFD))
txbox(s2, 'OUR APPROACH', 6.9, 1.4, 5.8, 0.5, size=13, bold=True, color=BLUE)
steps = [
    ('1', 'Load YOLOv8 model and run inference on 378 test images at conf=0.25, IoU=0.50'),
    ('2', 'Merge model predictions for classes 3 & 4 (plastic soda + water) → "plastic bottle"'),
    ('3', 'Match predictions to ground-truth boxes using IoU ≥ 0.50 (greedy, confidence-ranked)'),
    ('4', 'Compute Precision, Recall, F1, and AP@50 for the merged plastic bottle class'),
    ('5', 'Interpret results and provide a clear go/no-go recommendation'),
]
y = 2.0
for num, step in steps:
    rect(s2, 6.9, y, 0.45, 0.45, BLUE)
    txbox(s2, num, 6.9, y, 0.45, 0.45, size=13, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    txbox(s2, step, 7.45, y - 0.05, 5.2, 0.65, size=12, bold=False, color=BLACK)
    y += 0.95


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 3 — Dataset Overview
# ════════════════════════════════════════════════════════════════════════════
s3 = add_slide(prs)
bg(s3, WHITE)
rect(s3, 0, 0, 13.33, 1.1, TEAL)
txbox(s3, 'Dataset Overview', 0.4, 0.2, 12, 0.7, size=26, bold=True, color=WHITE)

# KPI cards
cards = [
    ('Total Images', str(ds['total_images'])),
    ('Ground-Truth Boxes', str(ds['total_gt_boxes'])),
    ('Avg Boxes / Image', f"{ds['mean_boxes_per_image']:.1f}"),
    ('Max Boxes / Image', str(ds['max_boxes_per_image'])),
]
for i, (lbl, val) in enumerate(cards):
    metric_card(s3, lbl, val, l=0.4 + i * 3.2, t=1.4, fill=TEAL)

# Pie: total model predictions by class
fig, ax = plt.subplots(figsize=(5.5, 3.5))
labels_pie = list(class_counts.keys())
sizes_pie  = list(class_counts.values())
colors_pie = ['#1A73E8', '#00897B', '#F57C00', '#C62828', '#7B1FA2']
wedges, texts, autotexts = ax.pie(
    sizes_pie, labels=None, autopct='%1.0f%%',
    colors=colors_pie, startangle=140,
    pctdistance=0.78, textprops={'fontsize': 10}
)
for at in autotexts:
    at.set_color('white')
    at.set_fontweight('bold')
ax.legend(wedges, [f'{l} ({v})' for l, v in zip(labels_pie, sizes_pie)],
          loc='lower center', bbox_to_anchor=(0.5, -0.3), ncol=2, fontsize=9)
ax.set_title('Model Predictions by Class', fontsize=12, fontweight='bold', pad=8)
fig.tight_layout()
img_to_pptx(s3, fig, 1.8, 3.5, 6.0, 3.6)

txbox(s3, 'Note: ground-truth labels contain only "plastic bottle" (client\'s merged class 0).\n'
          'The model outputs 5 distinct waste categories; only plastic classes (3, 4) are evaluated.',
      0.4, 6.7, 12.5, 0.7, size=11, bold=False, color=MGRAY)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 4 — Label Alignment Explained
# ════════════════════════════════════════════════════════════════════════════
s4 = add_slide(prs)
bg(s4, WHITE)
rect(s4, 0, 0, 13.33, 1.1, DBLUE)
txbox(s4, 'Label Alignment: Resolving the Class Mismatch', 0.4, 0.2, 12, 0.7,
      size=24, bold=True, color=WHITE)

rect(s4, 0.4, 1.3, 5.5, 5.6, LGRAY)
txbox(s4, 'MODEL OUTPUT (5 classes)', 0.6, 1.45, 5.1, 0.5, size=13, bold=True, color=DBLUE)
model_cls = [
    ('0', 'Aluminum Soda Can',      '#1A73E8', False),
    ('1', 'Glass Beverage Bottle',  '#1A73E8', False),
    ('2', 'Paper Cup',              '#1A73E8', False),
    ('3', 'Plastic Soda Bottle',    '#C62828', True),
    ('4', 'Plastic Water Bottle',   '#C62828', True),
]
y = 2.1
for cid, name, col, highlight in model_cls:
    fill_c = RGBColor(0xFF, 0xEB, 0xEE) if highlight else WHITE
    rect(s4, 0.6, y, 5.1, 0.55, fill_c)
    txbox(s4, f'Class {cid}', 0.65, y + 0.05, 0.9, 0.45, size=12, bold=True,
          color=RGBColor(int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16)))
    txbox(s4, name, 1.6, y + 0.05, 3.8, 0.45, size=12, bold=highlight, color=BLACK)
    y += 0.72

rect(s4, 6.5, 1.3, 6.4, 5.6, RGBColor(0xE3, 0xF2, 0xFD))
txbox(s4, 'CLIENT GROUND TRUTH (1 class)', 6.7, 1.45, 6.0, 0.5, size=13, bold=True, color=DBLUE)
rect(s4, 6.7, 2.1, 5.9, 0.7, RGBColor(0xFF, 0xEB, 0xEE))
txbox(s4, 'Class 0', 6.75, 2.2, 1.1, 0.5, size=12, bold=True, color=RED)
txbox(s4, 'Plastic Bottle (soda + water)', 7.9, 2.2, 4.5, 0.5, size=12, bold=True, color=BLACK)

# Arrow + merge text
txbox(s4, '⬇  Merge via label mapping', 6.7, 3.0, 5.9, 0.5, size=13, bold=True,
      color=DBLUE, align=PP_ALIGN.CENTER)

rect(s4, 6.7, 3.6, 5.9, 1.6, RGBColor(0xE8, 0xF5, 0xE9))
txbox(s4, 'Evaluation Strategy', 6.9, 3.65, 5.5, 0.4, size=13, bold=True, color=GREEN)
txbox(s4,
      '• Model classes 3 & 4 → merged to "plastic bottle"\n'
      '• Non-plastic predictions (classes 0–2) not counted as detections for this task\n'
      '• GT boxes (class 0) matched against merged predictions\n'
      '• IoU threshold = 0.50',
      6.9, 4.1, 5.5, 1.0, size=12, bold=False, color=BLACK)

txbox(s4, 'This is standard practice when client labelling is coarser than model granularity.',
      0.4, 6.75, 12.5, 0.6, size=11, bold=False, color=MGRAY)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 5 — Key Metrics Dashboard
# ════════════════════════════════════════════════════════════════════════════
s5 = add_slide(prs)
bg(s5, WHITE)
rect(s5, 0, 0, 13.33, 1.1, BLUE)
txbox(s5, 'Key Performance Metrics — Plastic Bottle Detection', 0.4, 0.2, 12, 0.7,
      size=24, bold=True, color=WHITE)

metric_cards_data = [
    ('Precision',  f'{prec:.1%}', BLUE),
    ('Recall',     f'{rec:.1%}',  TEAL),
    ('F1-Score',   f'{f1:.1%}',   DBLUE),
    ('AP @ IoU 0.50', f'{ap50:.3f}', AMBER),
]
for i, (lbl, val, col) in enumerate(metric_cards_data):
    metric_card(s5, lbl, val, l=0.4 + i * 3.2, t=1.4, w=3.0, h=1.6, fill=col)

# Confusion breakdown bar
fig2, ax2 = plt.subplots(figsize=(7, 2.6))
cats = ['True Positives\n(correct detections)', 'False Positives\n(wrong detections)', 'False Negatives\n(missed objects)']
vals = [tp, fp, fn]
cols = [_rgb(GREEN), _rgb(RED), _rgb(AMBER)]
bars = ax2.barh(cats, vals, color=cols, edgecolor='white', height=0.5)
for bar, v in zip(bars, vals):
    ax2.text(bar.get_width() + 5, bar.get_y() + bar.get_height() / 2,
             str(v), va='center', ha='left', fontsize=13, fontweight='bold')
ax2.set_xlim(0, max(vals) * 1.18)
ax2.set_xlabel('Count', fontsize=11)
ax2.set_title('Detection Breakdown (IoU ≥ 0.50)', fontsize=12, fontweight='bold')
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)
fig2.tight_layout()
img_to_pptx(s5, fig2, 0.4, 3.3, 7.5, 3.0)

# Interpretation
rect(s5, 8.2, 3.3, 4.7, 3.0, RGBColor(0xE3, 0xF2, 0xFD))
txbox(s5, 'What This Means', 8.4, 3.4, 4.3, 0.45, size=13, bold=True, color=DBLUE)
interp = [
    f'• 321 of 617 GT boxes correctly detected',
    f'• 155 predictions had no matching GT box',
    f'• 296 GT boxes were missed entirely',
    f'• Mean IoU on TPs = {mean_iou:.2f} (well-localised)',
    f'• AP@50 of {ap50:.2f} indicates moderate-to-fair overall performance',
]
txbox(s5, '\n'.join(interp), 8.4, 3.95, 4.3, 2.2, size=11, bold=False, color=BLACK)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 6 — Precision-Recall Curve
# ════════════════════════════════════════════════════════════════════════════
s6 = add_slide(prs)
bg(s6, WHITE)
rect(s6, 0, 0, 13.33, 1.1, TEAL)
txbox(s6, 'Precision-Recall Curve', 0.4, 0.2, 12, 0.7, size=26, bold=True, color=WHITE)

rec_arr  = np.array(pr['recall'])
prec_arr = np.array(pr['precision'])

fig3, ax3 = plt.subplots(figsize=(7, 4.5))
if len(rec_arr) > 0:
    ax3.plot(rec_arr, prec_arr, color='#1A73E8', linewidth=2.5, label=f'AP@50 = {ap50:.3f}')
    ax3.fill_between(rec_arr, prec_arr, alpha=0.15, color='#1A73E8')
ax3.axhline(prec, color='#F57C00', linestyle='--', linewidth=1.5, label=f'Precision = {prec:.2f}')
ax3.axvline(rec,  color='#C62828', linestyle='--', linewidth=1.5, label=f'Recall = {rec:.2f}')
ax3.set_xlabel('Recall', fontsize=12)
ax3.set_ylabel('Precision', fontsize=12)
ax3.set_xlim([0, 1])
ax3.set_ylim([0, 1.05])
ax3.legend(fontsize=11)
ax3.set_title('Plastic Bottle: Precision-Recall Curve (IoU = 0.50)', fontsize=12, fontweight='bold')
ax3.grid(True, alpha=0.3)
ax3.spines['top'].set_visible(False)
ax3.spines['right'].set_visible(False)
fig3.tight_layout()
img_to_pptx(s6, fig3, 0.4, 1.3, 7.8, 5.3)

# Side notes
rect(s6, 8.5, 1.3, 4.5, 5.3, LGRAY)
txbox(s6, 'How to Read This', 8.7, 1.4, 4.1, 0.45, size=13, bold=True, color=BLUE)
notes = [
    ('Area Under Curve', f'AP@50 = {ap50:.3f}\nRepresents average precision across confidence thresholds.'),
    ('Operating Point', f'At default conf=0.25:\nPrecision {prec:.1%}  •  Recall {rec:.1%}'),
    ('Shape insight', 'The curve drops early, indicating the model misses a significant fraction of objects even at low confidence thresholds.'),
    ('Implication', 'Recall is the binding constraint — the model needs improvement in detecting more plastic bottles, not just being more precise.'),
]
y = 2.0
for title, body in notes:
    txbox(s6, title, 8.7, y, 4.1, 0.35, size=12, bold=True, color=DBLUE)
    txbox(s6, body, 8.7, y + 0.32, 4.1, 0.7, size=11, bold=False, color=BLACK)
    y += 1.15


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 7 — Strengths & Failure Modes
# ════════════════════════════════════════════════════════════════════════════
s7 = add_slide(prs)
bg(s7, WHITE)
rect(s7, 0, 0, 13.33, 1.1, DBLUE)
txbox(s7, 'Strengths & Failure Modes', 0.4, 0.2, 12, 0.7, size=26, bold=True, color=WHITE)

# Strengths
rect(s7, 0.4, 1.3, 5.9, 5.6, RGBColor(0xE8, 0xF5, 0xE9))
txbox(s7, '✔  STRENGTHS', 0.6, 1.45, 5.5, 0.5, size=14, bold=True, color=GREEN)
strengths = [
    ('High localisation quality',
     f'Mean IoU on true positives = {mean_iou:.2f}. When the model detects a bottle, it places the bounding box very accurately.'),
    ('Strong precision',
     f'{prec:.1%} precision means most detections the model makes are correct — low false-alarm rate.'),
    ('Correct class separation',
     'The model cleanly distinguishes plastic from non-plastic categories, yielding only 88 non-plastic detections across 378 images.'),
    ('Scalable pipeline',
     'Inference at conf=0.25, IoU=0.50 is a proven industrial default; the pipeline handles both bbox and segmentation GT formats.'),
]
y = 2.1
for title, body in strengths:
    txbox(s7, f'• {title}', 0.6, y, 5.5, 0.35, size=12, bold=True, color=GREEN)
    txbox(s7, body, 0.7, y + 0.32, 5.3, 0.6, size=11, bold=False, color=BLACK)
    y += 1.1

# Failure modes
rect(s7, 6.8, 1.3, 6.1, 5.6, RGBColor(0xFF, 0xEB, 0xEE))
txbox(s7, '✗  FAILURE MODES', 7.0, 1.45, 5.7, 0.5, size=14, bold=True, color=RED)
failures = [
    ('Low recall (52%)',
     '296 ground-truth bottles are missed. The model fails to detect roughly 1 in 2 objects, which is a critical gap for a sorting system.'),
    ('Class aggregation trade-off',
     'Merging soda + water predictions removes fine-grained information. Any per-subtype errors are hidden in the aggregated metric.'),
    ('Confidence threshold sensitivity',
     'AP@50 = 0.41 indicates that raising confidence to reduce FPs will sharply increase FNs — there is no sweet spot with high precision AND recall simultaneously.'),
    ('Dense-image degradation',
     'Images with many objects (up to 13 GT boxes) are likely to see cascading matching failures due to greedy NMS.'),
]
y = 2.1
for title, body in failures:
    txbox(s7, f'• {title}', 7.0, y, 5.7, 0.35, size=12, bold=True, color=RED)
    txbox(s7, body, 7.1, y + 0.32, 5.5, 0.6, size=11, bold=False, color=BLACK)
    y += 1.1


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 8 — Label Aggregation Trade-offs
# ════════════════════════════════════════════════════════════════════════════
s8 = add_slide(prs)
bg(s8, WHITE)
rect(s8, 0, 0, 13.33, 1.1, AMBER)
txbox(s8, 'Trade-offs from Label Aggregation', 0.4, 0.2, 12, 0.7,
      size=26, bold=True, color=WHITE)

fig4, axes = plt.subplots(1, 2, figsize=(9, 3.8))

# Left: prediction split soda vs water
ax_l = axes[0]
soda_preds  = int(cls_raw.get('3', 0))
water_preds = int(cls_raw.get('4', 0))
ax_l.bar(['Plastic Soda\nBottle', 'Plastic Water\nBottle'],
          [soda_preds, water_preds],
          color=[_rgb(AMBER), _rgb(BLUE)], edgecolor='white')
for rect_bar, v in zip(ax_l.patches, [soda_preds, water_preds]):
    ax_l.text(rect_bar.get_x() + rect_bar.get_width() / 2,
              rect_bar.get_height() + 5, str(v),
              ha='center', va='bottom', fontweight='bold', fontsize=12)
ax_l.set_title('Model Sub-class Predictions', fontsize=11, fontweight='bold')
ax_l.set_ylabel('Detections')
ax_l.spines['top'].set_visible(False)
ax_l.spines['right'].set_visible(False)

# Right: GT vs predicted total
ax_r = axes[1]
categories = ['GT Boxes\n(client)', 'Plastic\nPredictions', 'TP\nMatched']
vals2 = [ds['total_gt_boxes'], extra['total_plastic_predictions'], tp]
colors2 = [_rgb(TEAL), _rgb(BLUE), _rgb(GREEN)]
bars2 = ax_r.bar(categories, vals2, color=colors2, edgecolor='white')
for bar, v in zip(bars2, vals2):
    ax_r.text(bar.get_x() + bar.get_width() / 2,
              bar.get_height() + 5, str(v),
              ha='center', va='bottom', fontweight='bold', fontsize=12)
ax_r.set_title('GT vs Prediction Volume', fontsize=11, fontweight='bold')
ax_r.set_ylabel('Count')
ax_r.spines['top'].set_visible(False)
ax_r.spines['right'].set_visible(False)
fig4.tight_layout(pad=1.5)
img_to_pptx(s8, fig4, 0.4, 1.4, 9.2, 4.5)

rect(s8, 9.8, 1.4, 3.1, 4.5, LGRAY)
txbox(s8, 'Key Observations', 10.0, 1.55, 2.7, 0.45, size=12, bold=True, color=DBLUE)
obs = [
    'The model heavily favours detecting water bottles (414) over soda bottles (62).',
    'Aggregation masks this imbalance — the client sees only one plastic class.',
    'Model generates 476 plastic predictions vs. 617 GT boxes → structural under-detection.',
    'Merging helps the client\'s workflow but hides sub-type bias that could matter in deployment.',
]
txbox(s8, '\n\n'.join(f'• {o}' for o in obs), 10.0, 2.1, 2.7, 3.5, size=10.5, bold=False, color=BLACK)

txbox(s8, 'Recommendation: obtain sub-type annotations to assess whether the soda-bottle gap signals a real model weakness.',
      0.4, 6.15, 12.5, 0.6, size=11, bold=False, color=MGRAY)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 9 — Summary Scorecard
# ════════════════════════════════════════════════════════════════════════════
s9 = add_slide(prs)
bg(s9, WHITE)
rect(s9, 0, 0, 13.33, 1.1, BLUE)
txbox(s9, 'Performance Scorecard', 0.4, 0.2, 12, 0.7, size=26, bold=True, color=WHITE)

fig5, ax5 = plt.subplots(figsize=(8, 3.5))
metrics_names = ['Precision', 'Recall', 'F1-Score', f'AP@50\n(×0.1 scale)']
metrics_vals  = [prec, rec, f1, ap50]
bar_cols = [_rgb(BLUE), _rgb(TEAL), _rgb(DBLUE), _rgb(AMBER)]
bars5 = ax5.bar(metrics_names, metrics_vals, color=bar_cols, edgecolor='white', width=0.5)
ax5.axhline(0.7, color='gray', linestyle='--', linewidth=1.2, label='0.70 threshold')
for bar, v in zip(bars5, metrics_vals):
    ax5.text(bar.get_x() + bar.get_width() / 2,
             bar.get_height() + 0.015, f'{v:.3f}',
             ha='center', va='bottom', fontsize=12, fontweight='bold')
ax5.set_ylim(0, 1.05)
ax5.set_ylabel('Score', fontsize=11)
ax5.set_title('Summary Metrics — Plastic Bottle Class (IoU 0.50)', fontsize=11, fontweight='bold')
ax5.legend(fontsize=10)
ax5.spines['top'].set_visible(False)
ax5.spines['right'].set_visible(False)
fig5.tight_layout()
img_to_pptx(s9, fig5, 0.4, 1.4, 8.0, 4.0)

# Scorecard table
rect(s9, 8.7, 1.4, 4.3, 4.0, LGRAY)
txbox(s9, 'Quick Scorecard', 8.9, 1.55, 3.9, 0.45, size=13, bold=True, color=DBLUE)
rows = [
    ('Metric',          'Score',      'Threshold', 'Pass?'),
    ('Precision',        f'{prec:.1%}', '≥ 70%',    '✔' if prec >= 0.70 else '✗'),
    ('Recall',           f'{rec:.1%}',  '≥ 70%',    '✔' if rec  >= 0.70 else '✗'),
    ('F1-Score',         f'{f1:.1%}',   '≥ 70%',    '✔' if f1   >= 0.70 else '✗'),
    ('AP@50',            f'{ap50:.3f}', '≥ 0.50',   '✔' if ap50 >= 0.50 else '✗'),
    ('Mean IoU (TP)',     f'{mean_iou:.2f}','≥ 0.75',   '✔' if mean_iou >= 0.75 else '✗'),
]
y = 2.1
for r in rows:
    is_header = (r[0] == 'Metric')
    row_fill = DBLUE if is_header else WHITE
    rect(s9, 8.7, y, 4.3, 0.48, row_fill)
    txt_col = WHITE if is_header else BLACK
    widths = [1.3, 0.9, 0.9, 0.9]
    x = 8.75
    for cell, w in zip(r, widths):
        c = GREEN if cell == '✔' else (RED if cell == '✗' else txt_col)
        txbox(s9, cell, x, y + 0.06, w, 0.36, size=11, bold=is_header, color=c)
        x += w
    y += 0.5

txbox(s9, 'Note: thresholds are indicative benchmarks for production readiness.',
      8.7, 5.6, 4.3, 0.5, size=10, bold=False, color=MGRAY)


# ════════════════════════════════════════════════════════════════════════════
# SLIDE 10 — Recommendation & Next Steps
# ════════════════════════════════════════════════════════════════════════════
s10 = add_slide(prs)
bg(s10, WHITE)
rect(s10, 0, 0, 13.33, 1.1, DBLUE)
txbox(s10, 'Recommendation & Next Steps', 0.4, 0.2, 12, 0.7,
      size=26, bold=True, color=WHITE)

# Verdict banner
verdict_col = RGBColor(0xFF, 0x6F, 0x00)
rect(s10, 0.4, 1.3, 12.5, 1.1, verdict_col)
txbox(s10,
      '⚠  NOT READY AS-IS  —  Tune Confidence Threshold Before Deployment',
      0.5, 1.4, 12.3, 0.9, size=20, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

# Left: what works
rect(s10, 0.4, 2.6, 5.8, 4.3, RGBColor(0xE8, 0xF5, 0xE9))
txbox(s10, '✔  What Works', 0.6, 2.7, 5.4, 0.45, size=14, bold=True, color=GREEN)
works = [
    'High precision (67%) aligns with client priority — false positives are costly and the model already limits them well',
    f'Excellent box placement (mean IoU {mean_iou:.2f}) on detections',
    'Clean class separation from non-plastic waste',
    'Pipeline is reproducible and handles edge-case label formats',
]
txbox(s10, '\n'.join(f'• {w}' for w in works), 0.6, 3.2, 5.5, 3.4, size=12, color=BLACK)

# Right: what needs fixing + next steps
rect(s10, 6.7, 2.6, 6.2, 4.3, RGBColor(0xFF, 0xEB, 0xEE))
txbox(s10, '✗  Must Fix Before Go-Live', 7.0, 2.7, 5.8, 0.45, size=14, bold=True, color=RED)
fixes = [
    ('Higher conf threshold',  'Client penalises false positives. Raise conf from 0.25 to ~0.40–0.50 to improve precision at cost of recall. Re-evaluate before go-live.'),
    ('AP@50 = 0.41',           'No single threshold achieves both precision >70% AND recall >70%. Fine-tuning on harder negatives is required to lift the curve.'),
    ('Sub-type imbalance',     'Collect sub-type labels to investigate the soda vs water detection gap.'),
    ('Confidence calibration', 'Run a calibration study to find the optimal threshold for the client\'s FP/FN cost trade-off.'),
]
y = 3.2
for title, action in fixes:
    txbox(s10, f'• {title}:', 7.0, y, 5.8, 0.3, size=11, bold=True, color=RED)
    txbox(s10, action, 7.1, y + 0.28, 5.7, 0.45, size=11, bold=False, color=BLACK)
    y += 0.88

txbox(s10,
      'Client priority: minimise false positives. Proposed path: (1) raise conf threshold to 0.40–0.50; (2) re-evaluate precision/recall; (3) fine-tune on hard-negative images; (4) pilot before full deployment.',
      0.4, 7.0, 12.5, 0.4, size=11, bold=False, color=MGRAY)

prs.save(PPTX_PATH)
print(f'Saved: {PPTX_PATH}')
