"""
Upload model dan dataset ke HuggingFace Hub.

Jalankan SETELAH:
  1. huggingface-cli login
  2. Membuat kedua repo di huggingface.co

Ganti HF_USERNAME di bawah dengan username HuggingFace kamu.
"""

import os
from huggingface_hub import HfApi

# ── GANTI INI ─────────────────────────────────────────────────────────────────
HF_USERNAME      = "ninditya"          # contoh: "ninditya"
MODEL_REPO       = "aquasense-waste-detection-model"
DATASET_REPO     = "aquasense-waste-detection-dataset"
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR         = "/Users/ninditya/plankton/case_study_3"
MODEL_REPO_ID    = f"{HF_USERNAME}/{MODEL_REPO}"
DATASET_REPO_ID  = f"{HF_USERNAME}/{DATASET_REPO}"

api = HfApi()

# ── 1. Upload model weights ───────────────────────────────────────────────────
print("=" * 60)
print(f"Uploading model → {MODEL_REPO_ID}")
print("=" * 60)

api.upload_file(
    path_or_fileobj=os.path.join(BASE_DIR, "best.pt"),
    path_in_repo="best.pt",
    repo_id=MODEL_REPO_ID,
    repo_type="model",
    commit_message="Add YOLOv8 waste detection model weights",
)
print("✓ best.pt uploaded")

# Upload model card (README)
model_card = f"""---
license: other
tags:
  - object-detection
  - yolov8
  - waste-detection
  - plastic-bottles
---

# AquaSense Waste Detection Model

YOLOv8 object detection model for automated waste sorting.

## Classes (5)
| ID | Name |
|----|------|
| 0 | aluminum_soda_cans |
| 1 | glass_beverage_bottles |
| 2 | paper_cups |
| 3 | plastic_soda_bottles |
| 4 | plastic_water_bottles |

## Evaluation Results (client plastic bottle class)
| Metric | Value |
|--------|-------|
| Precision | 67.4% |
| Recall | 52.0% |
| F1-Score | 58.7% |
| AP@50 | 0.410 |
| Mean IoU (TP) | 0.832 |

## Usage
```python
from ultralytics import YOLO
from huggingface_hub import hf_hub_download

model_path = hf_hub_download(repo_id="{MODEL_REPO_ID}", filename="best.pt")
model = YOLO(model_path)
results = model.predict("your_image.jpg", conf=0.40)
```

## Dataset
Test images and labels: [{HF_USERNAME}/{DATASET_REPO}](https://huggingface.co/datasets/{HF_USERNAME}/{DATASET_REPO})
"""

api.upload_file(
    path_or_fileobj=model_card.encode(),
    path_in_repo="README.md",
    repo_id=MODEL_REPO_ID,
    repo_type="model",
    commit_message="Add model card",
)
print("✓ Model card uploaded")

# ── 2. Upload dataset (images + labels) ──────────────────────────────────────
print()
print("=" * 60)
print(f"Uploading dataset → {DATASET_REPO_ID}")
print("=" * 60)

# Upload images folder
print("Uploading images (378 files, ~40 MB)...")
api.upload_folder(
    folder_path=os.path.join(BASE_DIR, "images", "images"),
    path_in_repo="images",
    repo_id=DATASET_REPO_ID,
    repo_type="dataset",
    commit_message="Add test images",
)
print("✓ Images uploaded")

# Upload labels folder
print("Uploading labels (378 files)...")
api.upload_folder(
    folder_path=os.path.join(BASE_DIR, "labels", "labels"),
    path_in_repo="labels",
    repo_id=DATASET_REPO_ID,
    repo_type="dataset",
    commit_message="Add YOLO ground-truth labels",
)
print("✓ Labels uploaded")

# Upload dataset card
dataset_card = f"""---
task_categories:
  - object-detection
tags:
  - waste-detection
  - plastic-bottles
  - yolo
license: other
---

# AquaSense Waste Detection Dataset

Test set used to evaluate the YOLOv8 waste detection model.

## Contents
| Folder | Files | Description |
|--------|-------|-------------|
| `images/` | 378 `.jpg` | Test images |
| `labels/` | 378 `.txt` | YOLO ground-truth labels (class 0 = plastic bottle) |

## Label Format
YOLO normalised coordinates.
- 5 fields → bounding box: `class cx cy w h`
- >5 fields → polygon segmentation: `class x1 y1 x2 y2 ...`

## Ground-Truth Class
Client labelling scheme uses a **single class**:
- `0` = plastic bottle (combines plastic soda + water bottles)

## Model
[{HF_USERNAME}/{MODEL_REPO}](https://huggingface.co/{HF_USERNAME}/{MODEL_REPO})
"""

api.upload_file(
    path_or_fileobj=dataset_card.encode(),
    path_in_repo="README.md",
    repo_id=DATASET_REPO_ID,
    repo_type="dataset",
    commit_message="Add dataset card",
)
print("✓ Dataset card uploaded")

# ── 3. Print final links ──────────────────────────────────────────────────────
print()
print("=" * 60)
print("DONE — copy these links into README.md:")
print("=" * 60)
print(f"Model   : https://huggingface.co/{MODEL_REPO_ID}")
print(f"Dataset : https://huggingface.co/datasets/{DATASET_REPO_ID}")
print()
print("Usage snippet for README:")
print(f"""
```python
from huggingface_hub import hf_hub_download
model_path = hf_hub_download(repo_id="{MODEL_REPO_ID}", filename="best.pt")
```
""")
