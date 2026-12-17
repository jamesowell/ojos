"""OJOS V10 experimental geometric pipeline."""

from __future__ import annotations

import json
import os

from PIL import Image, ImageDraw, ImageOps

from .compatibility import compatibility
from .detection import multiscale_analysis
from .features import component_features
from .grouping import build_structural_groups
from .relations import spatial_relations


def render_candidates(mask, groups, output_dir, prefix="v10"):
    tiles = []
    for index, group in enumerate(groups, 1):
        crop = mask[group["y0"]:group["y1"], group["x0"]:group["x1"]]
        if crop.size == 0:
            continue
        height, width = crop.shape
        target_height = 72
        pad = 8
        scale = (target_height - 2 * pad) / max(1, height)
        resized = Image.fromarray(crop).resize(
            (max(1, round(width * scale)), max(1, round(height * scale))),
            Image.Resampling.NEAREST,
        )
        tile = Image.new("L", (resized.width + 2 * pad, target_height), 255)
        tile.paste(ImageOps.invert(resized), (pad, (target_height - resized.height) // 2))
        tiles.append((index, tile, group))
        tile.save(os.path.join(output_dir, f"{prefix}_candidate_{index:03d}.png"))

    if tiles:
        tile_width = max(tile.width for _, tile, _ in tiles)
        columns = 8
        gap = 8
        rows = (len(tiles) + columns - 1) // columns
        sheet = Image.new(
            "RGB",
            (columns * (tile_width + gap) + gap, rows * (94) + gap),
            "white",
        )
        draw = ImageDraw.Draw(sheet)
        for index, (_, tile, group) in enumerate(tiles):
            x = gap + (index % columns) * (tile_width + gap)
            y = gap + (index // columns) * 94
            sheet.paste(tile.convert("RGB"), (x, y))
            draw.text((x, y + 74), f"{index + 1}: x{group['x0']}-{group['x1']}", fill="black")
        sheet.save(os.path.join(output_dir, f"{prefix}_contact_sheet.png"))


def run(input_path, output_dir, min_area=2):
    os.makedirs(output_dir, exist_ok=True)
    image = Image.open(input_path).convert("RGB")
    analysis = multiscale_analysis(image, min_area=min_area)
    components = analysis["components"]

    features = {
        index: component_features(component)
        for index, component in enumerate(components)
    }
    relations = {}
    compatibility_by_pair = {}
    ordered = sorted(range(len(components)), key=lambda index: (components[index]["x"], components[index]["y"]))
    for position, left_index in enumerate(ordered):
        for right_index in ordered[position + 1:]:
            left = components[left_index]
            right = components[right_index]
            # A pair farther than this bound cannot become a structural edge.
            if right["x"] - (left["x"] + left["w"]) > 12:
                break
            pair = tuple(sorted((left_index, right_index)))
            pair_relations = spatial_relations(
                left, right, features[left_index], features[right_index]
            )
            relations[pair] = pair_relations
            compatibility_by_pair[pair] = compatibility(
                pair_relations, features[left_index], features[right_index]
            )

    groups, edges = build_structural_groups(
        components, relations, compatibility_by_pair
    )

    raw = Image.fromarray(analysis["raw_mask"]).save(
        os.path.join(output_dir, "v10_01_otsu.png")
    )
    Image.fromarray(analysis["analysis_mask"]).save(
        os.path.join(output_dir, "v10_02_analysis_mask.png")
    )
    Image.fromarray(analysis["rules"]).save(
        os.path.join(output_dir, "v10_03_detected_rules.png")
    )

    visual = Image.fromarray(255 - analysis["analysis_mask"]).convert("RGB")
    draw = ImageDraw.Draw(visual)
    palette = [(220, 40, 40), (30, 90, 220), (20, 150, 70), (180, 80, 180)]
    for index, group in enumerate(groups):
        draw.rectangle(
            (group["x0"], group["y0"], group["x1"] - 1, group["y1"] - 1),
            outline=palette[index % len(palette)],
            width=1,
        )
    visual.save(os.path.join(output_dir, "v10_04_region_groups.png"))

    overlay = image.copy()
    overlay_draw = ImageDraw.Draw(overlay)
    for group in groups:
        overlay_draw.rectangle(
            (group["x0"], group["y0"], group["x1"] - 1, group["y1"] - 1),
            outline=(220, 30, 30),
            width=1,
        )
    overlay.save(os.path.join(output_dir, "v10_05_groups_on_original.png"))
    render_candidates(analysis["analysis_mask"], groups, output_dir)

    report = {
        "version": "V10",
        "method": "explicit spatial relations and conservative structural grouping",
        "input": os.path.basename(input_path),
        "input_size": list(image.size),
        "otsu_threshold": analysis["threshold"],
        "detection": {
            "scales": analysis["scales"],
            "rule_suppression_length": max(12, image.width // 20),
            "min_area": min_area,
        },
        "component_count": len(components),
        "group_count": len(groups),
        "components": components,
        "relations": [
            {"a": key[0], "b": key[1], **value}
            for key, value in relations.items()
        ],
        "compatibility": [
            {"a": key[0], "b": key[1], **value}
            for key, value in compatibility_by_pair.items()
        ],
        "edges": edges,
        "groups": groups,
        "limitations": [
            "Geometric grouping is not OCR or semantic recognition.",
            "Upscaling does not create new source information.",
            "Explicit relations may still be ambiguous for visually sparse structures.",
        ],
    }
    with open(os.path.join(output_dir, "v10_report.json"), "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    return report
