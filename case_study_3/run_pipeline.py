"""
Case Study 3: YOLOv8 inference + evaluation pipeline.

Ground-truth label format: YOLO normalised coordinates.
  - 5 fields  → bbox:    class cx cy w h
  - >5 fields → polygon: class x1 y1 x2 y2 ...  (segmentation / OBB)
    Converted to axis-aligned bbox for evaluation.

Client label scheme: class 0 = "plastic_bottle" (soda + water combined).
Model outputs: 5 classes (aluminum can, glass bottle, paper cup,
               plastic soda bottle, plastic water bottle).
Label alignment: merge model classes 3 & 4 (plastic soda + water) → plastic_bottle.
"""
import os
import glob
import json
from dataclasses import dataclass
from typing import List, Tuple, Dict

import numpy as np

BASE_DIR = '/Users/ninditya/plankton/case_study_3'
MODEL_PATH = os.path.join(BASE_DIR, 'best.pt')
IMAGES_DIR = os.path.join(BASE_DIR, 'images', 'images')
LABELS_DIR = os.path.join(BASE_DIR, 'labels', 'labels')
OUT_DIR = os.path.join(BASE_DIR, 'outputs')
os.makedirs(OUT_DIR, exist_ok=True)

CONF_THRESH = 0.25
IOU_THRESH = 0.50

# Client ground-truth: class 0 = plastic_bottle (soda + water merged)
CLIENT_PLASTIC_CLASS = 0


@dataclass
class Box:
    x1: float
    y1: float
    x2: float
    y2: float
    conf: float = 1.0
    cls: int = -1


def parse_label_line(parts: List[str]) -> Tuple[int, Box]:
    cls = int(float(parts[0]))
    coords = list(map(float, parts[1:]))
    if len(coords) == 4:
        # standard bbox: cx cy w h
        cx, cy, w, h = coords
        x1, y1 = cx - w / 2, cy - h / 2
        x2, y2 = cx + w / 2, cy + h / 2
    else:
        # polygon: x1 y1 x2 y2 ... → axis-aligned bbox
        xs = coords[0::2]
        ys = coords[1::2]
        x1, y1, x2, y2 = min(xs), min(ys), max(xs), max(ys)
    return cls, Box(x1, y1, x2, y2)


def iou(a: Box, b: Box) -> float:
    ix1, iy1 = max(a.x1, b.x1), max(a.y1, b.y1)
    ix2, iy2 = min(a.x2, b.x2), min(a.y2, b.y2)
    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0
    inter = (ix2 - ix1) * (iy2 - iy1)
    union = (a.x2 - a.x1) * (a.y2 - a.y1) + (b.x2 - b.x1) * (b.y2 - b.y1) - inter
    return inter / union if union > 0 else 0.0


def ap_from_pr(recalls, precisions):
    if not recalls:
        return 0.0
    mrec = [0.0] + list(recalls) + [1.0]
    mpre = [0.0] + list(precisions) + [0.0]
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])
    ap = sum((mrec[i + 1] - mrec[i]) * mpre[i + 1] for i in range(len(mrec) - 1))
    return ap


def load_ground_truth() -> Dict[str, List[Box]]:
    gt = {}
    for fp in glob.glob(os.path.join(LABELS_DIR, '*.txt')):
        name = os.path.splitext(os.path.basename(fp))[0]
        boxes = []
        with open(fp) as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) < 5:
                    continue
                cls, box = parse_label_line(parts)
                if cls == CLIENT_PLASTIC_CLASS:
                    boxes.append(box)
        gt[name] = boxes
    return gt


def run_inference():
    from ultralytics import YOLO
    model = YOLO(MODEL_PATH)
    names = model.names if isinstance(model.names, dict) else {i: n for i, n in enumerate(model.names)}
    print('Model classes:', names)

    # Identify plastic class IDs (robust keyword match)
    plastic_ids = set()
    for cid, name in names.items():
        n = name.lower().replace('_', ' ').replace('-', ' ')
        if 'plastic' in n or 'water bottle' in n or 'soda bottle' in n:
            plastic_ids.add(cid)
    print('Plastic class IDs:', plastic_ids)

    image_files = sorted(
        glob.glob(os.path.join(IMAGES_DIR, '*.jpg')) +
        glob.glob(os.path.join(IMAGES_DIR, '*.png'))
    )

    preds_by_image: Dict[str, List[Box]] = {}
    non_plastic_count = 0
    per_class_counts: Dict[int, int] = {}

    # zip with original paths because res.path returns sequential names (image0.jpg etc.)
    results = model.predict(source=image_files, conf=CONF_THRESH, iou=IOU_THRESH, verbose=False)
    for img_path, res in zip(image_files, results):
        img_name = os.path.splitext(os.path.basename(img_path))[0]
        plastic_boxes = []
        if res.boxes is not None and len(res.boxes):
            xyxyn = res.boxes.xyxyn.cpu().numpy()
            cls_arr = res.boxes.cls.cpu().numpy().astype(int)
            conf_arr = res.boxes.conf.cpu().numpy()
            for (x1, y1, x2, y2), c, cf in zip(xyxyn, cls_arr, conf_arr):
                per_class_counts[int(c)] = per_class_counts.get(int(c), 0) + 1
                if int(c) in plastic_ids:
                    plastic_boxes.append(Box(float(x1), float(y1), float(x2), float(y2),
                                            conf=float(cf), cls=int(c)))
                else:
                    non_plastic_count += 1
        preds_by_image[img_name] = plastic_boxes

    return preds_by_image, non_plastic_count, names, plastic_ids, per_class_counts


def evaluate(preds: Dict[str, List[Box]], gt: Dict[str, List[Box]]):
    tp = fp = fn = 0
    scores, is_tp, iou_tps = [], [], []

    for name, gt_boxes in gt.items():
        pred_boxes = sorted(preds.get(name, []), key=lambda b: b.conf, reverse=True)
        matched = set()
        for p in pred_boxes:
            best_iou, best_j = 0.0, -1
            for j, g in enumerate(gt_boxes):
                if j in matched:
                    continue
                v = iou(p, g)
                if v > best_iou:
                    best_iou, best_j = v, j
            if best_iou >= IOU_THRESH and best_j >= 0:
                tp += 1
                matched.add(best_j)
                scores.append(p.conf)
                is_tp.append(1)
                iou_tps.append(best_iou)
            else:
                fp += 1
                scores.append(p.conf)
                is_tp.append(0)
        fn += max(0, len(gt_boxes) - len(matched))

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0

    if scores:
        order = np.argsort(-np.array(scores))
        tps = np.array(is_tp)[order]
        cum_tp = np.cumsum(tps)
        cum_fp = np.cumsum(1 - tps)
        total_gt = tp + fn
        rec_curve = (cum_tp / total_gt).tolist() if total_gt else [0.0] * len(cum_tp)
        prec_curve = (cum_tp / (cum_tp + cum_fp)).tolist()
        ap = ap_from_pr(rec_curve, prec_curve)
    else:
        ap, rec_curve, prec_curve = 0.0, [], []

    return {
        'tp': int(tp), 'fp': int(fp), 'fn': int(fn),
        'precision': precision, 'recall': recall, 'f1': f1, 'ap50': ap,
        'mean_iou_tp': float(np.mean(iou_tps)) if iou_tps else 0.0,
    }, rec_curve, prec_curve


if __name__ == '__main__':
    print('Loading ground truth...')
    gt = load_ground_truth()
    total_gt_boxes = sum(len(v) for v in gt.values())
    boxes_per_img = [len(v) for v in gt.values()]
    images_with_boxes = sum(1 for v in gt.values() if v)

    dataset_summary = {
        'total_images': len(gt),
        'images_with_gt_boxes': images_with_boxes,
        'total_gt_boxes': total_gt_boxes,
        'min_boxes_per_image': int(min(boxes_per_img)) if boxes_per_img else 0,
        'median_boxes_per_image': float(np.median(boxes_per_img)) if boxes_per_img else 0,
        'mean_boxes_per_image': float(np.mean(boxes_per_img)) if boxes_per_img else 0,
        'max_boxes_per_image': int(max(boxes_per_img)) if boxes_per_img else 0,
    }
    print('GT summary:', dataset_summary)

    print('Running inference...')
    preds, non_plastic_count, model_names, plastic_ids, per_class_counts = run_inference()
    total_plastic_preds = sum(len(v) for v in preds.values())

    print('Evaluating...')
    metrics, rec_curve, prec_curve = evaluate(preds, gt)
    print('Metrics:', metrics)

    # Save outputs
    with open(os.path.join(OUT_DIR, 'metrics.json'), 'w') as f:
        json.dump(metrics, f, indent=2)
    with open(os.path.join(OUT_DIR, 'dataset_summary.json'), 'w') as f:
        json.dump(dataset_summary, f, indent=2)
    with open(os.path.join(OUT_DIR, 'model_names.json'), 'w') as f:
        json.dump({str(k): v for k, v in model_names.items()}, f, indent=2)
    with open(os.path.join(OUT_DIR, 'per_class_counts.json'), 'w') as f:
        json.dump({str(k): v for k, v in per_class_counts.items()}, f, indent=2)
    with open(os.path.join(OUT_DIR, 'pr_curve.json'), 'w') as f:
        json.dump({'recall': rec_curve, 'precision': prec_curve}, f, indent=2)

    extra = {
        'non_plastic_predictions_filtered_out': non_plastic_count,
        'total_plastic_predictions': total_plastic_preds,
        'plastic_model_class_ids': list(plastic_ids),
    }
    with open(os.path.join(OUT_DIR, 'extra.json'), 'w') as f:
        json.dump(extra, f, indent=2)

    print('Done. Outputs saved to', OUT_DIR)
