"""Independent validation geometries for OJOS V10.1."""

import json
import random
from pathlib import Path

from PIL import Image, ImageDraw


_CASES = (
    {
        "id": "staggered_rows",
        "size": (180, 110),
        "boxes": [
            (15, 25, 25, 65), (29, 30, 39, 70), (43, 26, 53, 66),
            (105, 25, 115, 65), (119, 30, 129, 70), (133, 26, 143, 66),
        ],
        "regions": [[0, 1, 2], [3, 4, 5]],
    },
    {
        "id": "diagonal_isolates",
        "size": (180, 110),
        "boxes": [
            (18, 12, 30, 25), (55, 32, 68, 45),
            (96, 55, 109, 68), (143, 82, 157, 96),
        ],
        "regions": [[0], [1], [2], [3]],
    },
    {
        "id": "vertical_fragments",
        "size": (120, 140),
        "boxes": [
            (40, 15, 51, 35), (40, 39, 51, 59),
            (40, 63, 51, 83), (40, 87, 51, 107),
        ],
        "regions": [[0, 1, 2, 3]],
    },
    {
        "id": "slanted_fragments",
        "size": (150, 120),
        "boxes": [
            (18, 25, 33, 38), (37, 34, 52, 47),
            (56, 43, 71, 56), (75, 52, 90, 65),
        ],
        "regions": [[0, 1, 2, 3]],
    },
    {
        "id": "separated_triplets",
        "size": (190, 100),
        "boxes": [
            (12, 32, 20, 64), (23, 32, 31, 64), (34, 32, 42, 64),
            (92, 32, 100, 64), (103, 32, 111, 64), (114, 32, 122, 64),
        ],
        "regions": [[0, 1, 2], [3, 4, 5]],
    },
    {
        "id": "dense_grid",
        "size": (130, 110),
        "boxes": [
            (15, 15, 23, 23), (38, 15, 46, 23), (61, 15, 69, 23),
            (15, 39, 23, 47), (38, 39, 46, 47), (61, 39, 69, 47),
            (15, 63, 23, 71), (38, 63, 46, 71), (61, 63, 69, 71),
        ],
        "regions": [[index] for index in range(9)],
    },
    {
        "id": "mixed_scale_pairs",
        "size": (160, 120),
        "boxes": [
            (24, 18, 29, 23), (23, 30, 36, 57),
            (94, 20, 107, 47), (99, 54, 104, 59),
        ],
        "regions": [[0, 1], [2, 3]],
    },
    {
        "id": "rules_and_blocks",
        "size": (180, 130),
        "boxes": [
            (18, 20, 29, 39), (38, 20, 49, 39),
            (90, 20, 101, 39), (110, 20, 121, 39),
        ],
        "regions": [[0], [1], [2], [3]],
        "horizontal_rule": (10, 95, 169, 95),
        "vertical_rule": (155, 12, 155, 116),
    },
    {
        "id": "noisy_irregular_clusters",
        "size": (170, 120),
        "boxes": [
            (20, 20, 31, 33), (36, 24, 47, 37), (52, 28, 63, 41),
            (96, 68, 109, 81), (115, 62, 128, 75),
        ],
        "regions": [[0, 1, 2], [3, 4]],
        "noise_points": 65,
    },
    {
        "id": "large_sparse_components",
        "size": (260, 150),
        "boxes": [
            (18, 30, 38, 92), (62, 34, 82, 96),
            (148, 28, 172, 100), (196, 35, 220, 107),
        ],
        "regions": [[0, 1], [2, 3]],
    },
    {
        "id": "small_fragmented_strokes",
        "size": (150, 100),
        "boxes": [
            (18, 34, 23, 55), (27, 34, 32, 55),
            (36, 34, 41, 55), (45, 34, 50, 55),
            (92, 24, 97, 45), (101, 31, 106, 52), (110, 38, 115, 59),
        ],
        "regions": [[0, 1, 2, 3], [4, 5, 6]],
    },
)


def generate_validation_dataset(output_dir, seed=7319):
    """Generate a deterministic holdout with geometries distinct from development."""
    output = Path(output_dir)
    images = output / "images"
    ground_truth = output / "ground_truth"
    images.mkdir(parents=True, exist_ok=True)
    ground_truth.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    cases = []

    for case_number, spec in enumerate(_CASES):
        image_width, image_height = spec["size"]
        image = Image.new("RGB", spec["size"], "white")
        draw = ImageDraw.Draw(image)
        dx = rng.randrange(0, 4)
        dy = rng.randrange(0, 4)
        boxes = [
            (x0 + dx, y0 + dy, x1 + dx, y1 + dy)
            for x0, y0, x1, y1 in spec["boxes"]
        ]
        for x0, y0, x1, y1 in boxes:
            draw.rectangle((x0, y0, x1 - 1, y1 - 1), fill="black")

        if "horizontal_rule" in spec:
            draw.line(spec["horizontal_rule"], fill="black", width=2)
        if "vertical_rule" in spec:
            draw.line(spec["vertical_rule"], fill="black", width=2)

        for _ in range(spec.get("noise_points", 0)):
            for _attempt in range(100):
                x = rng.randrange(5, image_width - 5)
                y = rng.randrange(5, image_height - 5)
                if not any(x0 <= x < x1 and y0 <= y < y1 for x0, y0, x1, y1 in boxes):
                    draw.point((x, y), fill="black")
                    break

        case_id = f"{case_number:02d}_{spec['id']}"
        image_name = f"{case_id}.png"
        image.save(images / image_name)
        components = [
            {"id": index, "box": list(box)}
            for index, box in enumerate(boxes)
        ]
        regions = []
        for region_index, component_ids in enumerate(spec["regions"]):
            members = [boxes[index] for index in component_ids]
            region_box = [
                min(box[0] for box in members),
                min(box[1] for box in members),
                max(box[2] for box in members),
                max(box[3] for box in members),
            ]
            regions.append(
                {
                    "id": region_index,
                    "box": region_box,
                    "component_ids": component_ids,
                }
            )
        truth = {
            "schema": "ojos.ground_truth.v1",
            "id": case_id,
            "difficulty": "validation",
            "image": f"../images/{image_name}",
            "size": [image_width, image_height],
            "components": components,
            "regions": regions,
        }
        (ground_truth / f"{case_id}.json").write_text(
            json.dumps(truth, indent=2), encoding="utf-8"
        )
        cases.append(case_id)

    manifest = {
        "schema": "ojos.validation_dataset.v1",
        "seed": seed,
        "case_count": len(cases),
        "cases": cases,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return output
