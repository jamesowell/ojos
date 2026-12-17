"""Explicit pairwise spatial relations for OJOS V10."""


def interval_overlap(a0, a1, b0, b1):
    return max(0, min(a1, b1) - max(a0, b0))


def spatial_relations(a: dict, b: dict, features_a: dict, features_b: dict):
    ax0, ay0, ax1, ay1 = features_a["bounds"]
    bx0, by0, bx1, by1 = features_b["bounds"]
    acx, acy = features_a["center"]
    bcx, bcy = features_b["center"]

    horizontal_overlap = interval_overlap(ax0, ax1, bx0, bx1)
    vertical_overlap = interval_overlap(ay0, ay1, by0, by1)
    horizontal_overlap_ratio = horizontal_overlap / max(
        1, min(ax1 - ax0, bx1 - bx0)
    )
    vertical_overlap_ratio = vertical_overlap / max(
        1, min(ay1 - ay0, by1 - by0)
    )

    if bx0 >= ax1:
        left_right_gap = bx0 - ax1
        left_right = "right"
    elif ax0 >= bx1:
        left_right_gap = ax0 - bx1
        left_right = "left"
    else:
        left_right_gap = 0
        left_right = "overlap"

    if by0 >= ay1:
        above_below_gap = by0 - ay1
        above_below = "below"
    elif ay0 >= by1:
        above_below_gap = ay0 - by1
        above_below = "above"
    else:
        above_below_gap = 0
        above_below = "overlap"

    a_contains_b = ax0 <= bx0 and ay0 <= by0 and ax1 >= bx1 and ay1 >= by1
    b_contains_a = bx0 <= ax0 and by0 <= ay0 and bx1 >= ax1 and by1 >= ay1

    return {
        "left_right": left_right,
        "left_right_gap": int(left_right_gap),
        "above_below": above_below,
        "above_below_gap": int(above_below_gap),
        "horizontal_overlap": int(horizontal_overlap),
        "vertical_overlap": int(vertical_overlap),
        "horizontal_overlap_ratio": round(float(horizontal_overlap_ratio), 3),
        "vertical_overlap_ratio": round(float(vertical_overlap_ratio), 3),
        "horizontal_alignment": abs(acy - bcy) <= max(1, min(features_a["height"], features_b["height"]) * 0.35),
        "vertical_alignment": abs(acx - bcx) <= max(1, min(features_a["width"], features_b["width"]) * 0.35),
        "containment": "a_contains_b" if a_contains_b else ("b_contains_a" if b_contains_a else "none"),
        "relative_distance": round(
            float(((bcx - acx) ** 2 + (bcy - acy) ** 2) ** 0.5), 3
        ),
        "scale_ratio": round(
            float(max(features_a["height"], features_b["height"]))
            / max(1.0, float(min(features_a["height"], features_b["height"]))),
            3,
        ),
    }
