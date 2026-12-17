"""Evidence-based compatibility evaluation for V10 pair relationships."""


def compatibility(relations: dict, feature_a: dict, feature_b: dict):
    """Return an explicit score and reasons; it does not imply character meaning."""
    reasons = []
    score = 0.0

    horizontal_gap = relations["left_right_gap"]
    vertical_gap = relations["above_below_gap"]
    avg_height = (feature_a["height"] + feature_b["height"]) / 2
    avg_width = (feature_a["width"] + feature_b["width"]) / 2

    narrow_component = (
        min(feature_a["aspect_ratio"], feature_b["aspect_ratio"]) < 0.45
        or min(feature_a["width"], feature_b["width"]) <= 3
    )
    tall_component = min(feature_a["height"], feature_b["height"]) >= 15

    if relations["left_right"] in ("left", "right"):
        if relations["horizontal_alignment"] and horizontal_gap <= 7:
            if tall_component:
                score += 0.45
                reasons.append("tall_aligned_horizontal_neighbors")
            elif max(feature_a["height"], feature_b["height"]) >= 8:
                score += 0.20
                reasons.append("aligned_horizontal_neighbors")
        if relations["horizontal_overlap_ratio"] >= 0.5 and horizontal_gap <= 10:
            score += 0.15
            reasons.append("horizontal_edge_continuity")

    if relations["above_below"] in ("above", "below"):
        if relations["vertical_alignment"] and vertical_gap <= 10 and narrow_component:
            score += 0.55
            reasons.append("narrow_vertical_continuity")
        elif narrow_component and vertical_gap <= 10 and relations["horizontal_overlap_ratio"] >= 0.75:
            score += 0.55
            reasons.append("narrow_vertical_edge_continuity")
        elif relations["vertical_alignment"] and vertical_gap <= 3:
            score += 0.25
            reasons.append("short_vertical_proximity")

    if relations["horizontal_overlap_ratio"] >= 0.75:
        score += 0.10
        reasons.append("strong_horizontal_overlap")
    if relations["vertical_overlap_ratio"] >= 0.75:
        score += 0.10
        reasons.append("strong_vertical_overlap")
    if relations["containment"] != "none":
        score -= 0.25
        reasons.append("containment_requires_caution")
    if relations["scale_ratio"] > 3:
        score -= 0.10
        reasons.append("incompatible_scale")

    # Components that share substantial scale evidence receive only a small
    # reinforcement. It never creates a link by itself.
    common_support = set(feature_a["multiscale_support"]) & set(feature_b["multiscale_support"])
    if common_support:
        score += 0.05
        reasons.append("shared_multiscale_evidence")

    compatible = score >= 0.55
    return {
        "compatible": compatible,
        "score": round(float(score), 3),
        "reasons": reasons,
    }


def group_compatibility(relations: dict, feature_a: dict, feature_b: dict):
    """Assess whether two members can coexist in one coherent structure.

    Unlike link compatibility, this check ignores absolute separation so that
    a chain of fragmented components can remain one group. Scale and axis
    contradictions are hard vetoes for complete-link clustering.
    """
    reasons = []
    narrow_vertical_continuity = (
        relations["above_below"] in ("above", "below")
        and relations["above_below_gap"] <= 10
        and relations["horizontal_overlap_ratio"] >= 0.75
        and min(feature_a["width"], feature_b["width"]) <= 3
    )
    if relations["scale_ratio"] > 3 and not narrow_vertical_continuity:
        reasons.append("incompatible_scale")

    horizontal_structure = (
        relations["vertical_overlap_ratio"] >= 0.5
        and relations["horizontal_alignment"]
    )
    vertical_structure = (
        relations["horizontal_overlap_ratio"] >= 0.5
        and (relations["vertical_alignment"] or min(feature_a["width"], feature_b["width"]) <= 3)
    )
    if not horizontal_structure and not vertical_structure:
        reasons.append("incompatible_axis_or_alignment")

    return {
        "compatible": not reasons,
        "reasons": reasons,
    }
