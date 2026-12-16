"""Ground-truth loading and matching helpers."""

import json
from pathlib import Path


def load_ground_truth(path):
    """Load a ground-truth JSON file without passing it to the visual engine."""
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def box_iou(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    intersection = max(0, ix1 - ix0) * max(0, iy1 - iy0)
    area_a = max(0, ax1 - ax0) * max(0, ay1 - ay0)
    area_b = max(0, bx1 - bx0) * max(0, by1 - by0)
    union = area_a + area_b - intersection
    return intersection / union if union else 0.0


def greedy_match(predicted, reference, iou_threshold=0.5):
    """Match boxes greedily by descending IoU."""
    candidates = []
    for predicted_index, predicted_box in enumerate(predicted):
        for reference_index, reference_box in enumerate(reference):
            iou = box_iou(predicted_box, reference_box)
            if iou >= iou_threshold:
                candidates.append((iou, predicted_index, reference_index))

    matches = []
    used_predicted = set()
    used_reference = set()
    for iou, predicted_index, reference_index in sorted(candidates, reverse=True):
        if predicted_index in used_predicted or reference_index in used_reference:
            continue
        used_predicted.add(predicted_index)
        used_reference.add(reference_index)
        matches.append((predicted_index, reference_index, iou))
    return matches
