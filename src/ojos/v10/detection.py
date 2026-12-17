"""Component detection for OJOS V10."""

from __future__ import annotations

from typing import Iterable

import cv2
import numpy as np
from PIL import Image


def effective_min_area(min_area: int):
    """Validate the requested floor and apply V10's 4-pixel speckle filter."""
    if isinstance(min_area, bool) or not isinstance(min_area, int) or min_area < 1:
        raise ValueError("min_area must be a positive integer")
    return max(4, min_area)


def otsu_mask(image: Image.Image):
    gray = np.array(image.convert("L"))
    threshold, mask = cv2.threshold(
        gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    return mask, float(threshold)


def remove_rules(mask: np.ndarray, min_length: int):
    height, width = mask.shape
    horizontal = np.zeros_like(mask)
    vertical = np.zeros_like(mask)

    for y in range(height):
        span = int(np.count_nonzero(mask[y, :] > 0))
        if span >= max(min_length, round(width * 0.75)):
            horizontal[y, :] = mask[y, :]

    for x in range(width):
        span = int(np.count_nonzero(mask[:, x] > 0))
        if span >= max(min_length, round(height * 0.75)):
            vertical[:, x] = mask[:, x]

    rules = cv2.bitwise_or(horizontal, vertical)
    return cv2.subtract(mask, rules), rules


def extract_components(mask: np.ndarray, min_area: int = 2):
    count, labels, stats, centers = cv2.connectedComponentsWithStats(
        (mask > 0).astype("uint8"), 8
    )
    components = []
    for label, (x, y, w, h, area) in enumerate(stats[1:], 1):
        if area >= min_area:
            components.append(
                {
                    "id": len(components),
                    "label": int(label),
                    "x": int(x),
                    "y": int(y),
                    "w": int(w),
                    "h": int(h),
                    "area": int(area),
                    "cx": float(centers[label][0]),
                    "cy": float(centers[label][1]),
                }
            )
    return components


def resized_mask(mask: np.ndarray, scale: float):
    height = max(1, round(mask.shape[0] * scale))
    width = max(1, round(mask.shape[1] * scale))
    interpolation = cv2.INTER_NEAREST if scale >= 1 else cv2.INTER_AREA
    resized = cv2.resize(mask, (width, height), interpolation=interpolation)
    return (resized > 127).astype("uint8") * 255


def map_component(component: dict, scale: float):
    return {
        **component,
        "x": round(component["x"] / scale),
        "y": round(component["y"] / scale),
        "w": max(1, round(component["w"] / scale)),
        "h": max(1, round(component["h"] / scale)),
    }


def box_iou(a: dict, b: dict):
    ax1, ay1 = a["x"], a["y"]
    ax2, ay2 = ax1 + a["w"], ay1 + a["h"]
    bx1, by1 = b["x"], b["y"]
    bx2, by2 = bx1 + b["w"], by1 + b["h"]
    inter_w = max(0, min(ax2, bx2) - max(ax1, bx1))
    inter_h = max(0, min(ay2, by2) - max(ay1, by1))
    inter = inter_w * inter_h
    union = a["w"] * a["h"] + b["w"] * b["h"] - inter
    return inter / union if union else 0.0


def multiscale_analysis(image: Image.Image, min_area: int = 2):
    """Detect at down/upscale and retain original-coordinate evidence."""
    effective_area = effective_min_area(min_area)
    original_mask, threshold = otsu_mask(image)
    rule_length = max(12, image.width // 20)
    scale_results = {}
    for scale in (0.5, 1.0, 2.0):
        mask = resized_mask(original_mask, scale)
        analysis_mask, rules = remove_rules(mask, rule_length)
        components = extract_components(analysis_mask, min_area=effective_area)
        scale_results[scale] = {
            "mask": analysis_mask,
            "rules": rules,
            "components": [
                map_component(component, scale) if scale != 1.0 else component
                for component in components
            ],
        }

    original = scale_results[1.0]
    for component in original["components"]:
        supporting_scales = []
        for scale in (0.5, 2.0):
            for candidate in scale_results[scale]["components"]:
                if box_iou(component, candidate) >= 0.35:
                    supporting_scales.append(scale)
                    break
        component["multiscale_support"] = sorted(set(supporting_scales))

    return {
        "raw_mask": original_mask,
        "analysis_mask": original["mask"],
        "rules": original["rules"],
        "threshold": threshold,
        "components": original["components"],
        "min_area_requested": min_area,
        "min_area_effective": effective_area,
        "scales": {
            str(scale): len(result["components"])
            for scale, result in scale_results.items()
        },
    }
