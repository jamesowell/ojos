"""Independent metrics for Ojos evaluation reports."""

from math import comb
from .ground_truth import greedy_match


def _precision_recall(matches, predicted_count, reference_count):
    true_positives = len(matches)
    false_positives = predicted_count - true_positives
    false_negatives = reference_count - true_positives
    precision = true_positives / predicted_count if predicted_count else 0.0
    recall = true_positives / reference_count if reference_count else 1.0
    return {
        "precision": precision,
        "recall": recall,
        "true_positives": true_positives,
        "false_positives": false_positives,
        "false_negatives": false_negatives,
    }


def _box_from_component(component):
    return (
        component["x"], component["y"],
        component["x"] + component["w"],
        component["y"] + component["h"],
    )


def adjusted_rand_index(labels_a, labels_b):
    """Compute ARI without an external machine-learning dependency."""
    if not labels_a:
        return None

    contingency = {}
    for label_a, label_b in zip(labels_a, labels_b):
        key = (label_a, label_b)
        contingency[key] = contingency.get(key, 0) + 1

    row_sums = {}
    column_sums = {}
    for (row, column), count in contingency.items():
        row_sums[row] = row_sums.get(row, 0) + count
        column_sums[column] = column_sums.get(column, 0) + count

    sum_combined = sum(comb(count, 2) for count in contingency.values())
    sum_rows = sum(comb(count, 2) for count in row_sums.values())
    sum_columns = sum(comb(count, 2) for count in column_sums.values())
    total = len(labels_a)
    total_pairs = comb(total, 2)
    if total_pairs == 0:
        return 1.0

    expected = sum_rows * sum_columns / total_pairs
    maximum = (sum_rows + sum_columns) / 2
    denominator = maximum - expected
    if denominator == 0:
        return 1.0
    return (sum_combined - expected) / denominator


def evaluate(ground_truth, engine_report, elapsed_seconds=None):
    """Evaluate a V9-like report against independent ground truth."""
    reference_components = ground_truth["components"]
    predicted_components = engine_report.get("components", [])
    predicted_component_boxes = [_box_from_component(component) for component in predicted_components]
    reference_component_boxes = [tuple(component["box"]) for component in reference_components]

    component_matches = greedy_match(
        predicted_component_boxes, reference_component_boxes, iou_threshold=0.5
    )
    component_metrics = _precision_recall(
        component_matches, len(predicted_component_boxes), len(reference_component_boxes)
    )

    predicted_regions = [
        (region["x0"], region["y0"], region["x1"], region["y1"])
        for region in engine_report.get("groups", [])
    ]
    reference_regions = [tuple(region["box"]) for region in ground_truth["regions"]]
    region_matches = greedy_match(predicted_regions, reference_regions, iou_threshold=0.5)
    region_metrics = _precision_recall(
        region_matches, len(predicted_regions), len(reference_regions)
    )

    predicted_component_by_index = {}
    for predicted_index, reference_index, iou in component_matches:
        predicted_component_by_index[predicted_components[predicted_index]["id"]] = reference_index

    reference_group_by_component = {}
    for region_index, region in enumerate(ground_truth["regions"]):
        for component_id in region["component_ids"]:
            reference_group_by_component[component_id] = region_index

    ground_truth_labels = []
    predicted_labels = []
    for predicted_component_id, reference_index in predicted_component_by_index.items():
        reference_component_id = reference_components[reference_index]["id"]
        ground_truth_labels.append(reference_group_by_component[reference_component_id])
        predicted_group = None
        for group_index, group in enumerate(engine_report.get("groups", [])):
            if predicted_component_id in group.get("component_ids", []):
                predicted_group = group_index
                break
        predicted_labels.append(predicted_group if predicted_group is not None else -1)

    ari = adjusted_rand_index(ground_truth_labels, predicted_labels)

    fusion_count = 0
    split_count = 0
    for region_index, region in enumerate(ground_truth["regions"]):
        predicted_groups = set()
        for component_id in region["component_ids"]:
            for predicted_component_id, reference_index in predicted_component_by_index.items():
                if reference_components[reference_index]["id"] == component_id:
                    for group_index, group in enumerate(engine_report.get("groups", [])):
                        if predicted_component_id in group.get("component_ids", []):
                            predicted_groups.add(group_index)
                            break
        if len(predicted_groups) > 1:
            split_count += 1

    for group_index, group in enumerate(engine_report.get("groups", [])):
        matched_regions = set()
        for predicted_component_id in group.get("component_ids", []):
            if predicted_component_id not in predicted_component_by_index:
                continue
            reference_index = predicted_component_by_index[predicted_component_id]
            reference_component_id = reference_components[reference_index]["id"]
            if reference_component_id in reference_group_by_component:
                matched_regions.add(reference_group_by_component[reference_component_id])
        if len(matched_regions) > 1:
            fusion_count += 1

    return {
        "schema": "ojos.evaluation.v1",
        "case": ground_truth["id"],
        "difficulty": ground_truth["difficulty"],
        "elapsed_seconds": elapsed_seconds,
        "detection": {
            "components": component_metrics,
            "regions": region_metrics,
        },
        "grouping": {
            "adjusted_rand_index": ari,
            "incorrect_fusions": fusion_count,
            "incorrect_splits": split_count,
            "matched_components": len(component_matches),
        },
        "errors": {
            "missing_components": component_metrics["false_negatives"],
            "noise_components": component_metrics["false_positives"],
            "noise_regions": region_metrics["false_positives"],
            "missing_regions": region_metrics["false_negatives"],
        },
    }
