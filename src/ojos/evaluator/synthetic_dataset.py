"""Deterministic synthetic images and separated ground truth for Ojos evaluation."""

import json
from pathlib import Path

from PIL import Image, ImageDraw


def _component(box, component_id):
    return {"id": component_id, "box": list(box)}


def generate_dataset(output_dir, seed=2026):
    """Generate a reproducible case directory and independent JSON ground truth."""
    output = Path(output_dir)
    images = output / "images"
    answers = output / "ground_truth"
    images.mkdir(parents=True, exist_ok=True)
    answers.mkdir(parents=True, exist_ok=True)

    cases = []
    cases.append(_isolated_case(images, answers, 0))
    cases.append(_proximity_case(images, answers, 1))
    cases.append(_related_case(images, answers, 2))
    cases.append(_noise_case(images, answers, 3, seed=seed))
    cases.append(_horizontal_rule_case(images, answers, 4))
    cases.append(_vertical_rule_case(images, answers, 5))
    cases.append(_dot_and_stroke_case(images, answers, 6))
    cases.append(_scale_case(images, answers, 7, scale=2))
    cases.append(_scale_case(images, answers, 8, scale=4))
    cases.append(_text_like_case(images, answers, 9))
    cases.append(_dense_noise_case(images, answers, 10, seed=seed))
    cases.append(_fragmented_structure_case(images, answers, 11))

    manifest = {
        "schema": "ojos.synthetic_dataset.v1",
        "seed": seed,
        "case_count": len(cases),
        "answers": "ground_truth/",
        "cases": [case["id"] for case in cases],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return output


def _save_case(images, answers, case_id, name, width, height, boxes, regions, components,
                draw_fn=None, difficulty="easy"):
    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    if draw_fn:
        draw_fn(draw)
    else:
        for box in boxes:
            draw.rectangle(box, fill="black")
    image_path = images / f"{case_id:02d}_{name}.png"
    image.save(image_path)

    truth = {
        "schema": "ojos.ground_truth.v1",
        "id": f"{case_id:02d}_{name}",
        "difficulty": difficulty,
        "image": f"../images/{image_path.name}",
        "size": [width, height],
        "components": components,
        "regions": regions,
    }
    truth_path = answers / f"{case_id:02d}_{name}.json"
    truth_path.write_text(json.dumps(truth, indent=2), encoding="utf-8")
    return {"id": truth["id"], "image": str(image_path), "ground_truth": str(truth_path)}


def _isolated_case(images, answers, case_id):
    boxes = [(20, 20, 29, 69), (50, 20, 59, 69), (80, 20, 89, 69)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    regions = [{"id": i, "box": list(box), "component_ids": [i]} for i, box in enumerate(boxes)]
    return _save_case(images, answers, case_id, "isolated", 140, 90, boxes, regions, components)


def _proximity_case(images, answers, case_id):
    boxes = [(20, 20, 29, 79), (34, 20, 43, 79), (80, 20, 89, 79), (94, 20, 103, 79)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    regions = [{"id": i, "box": list(box), "component_ids": [i]} for i, box in enumerate(boxes)]
    return _save_case(images, answers, case_id, "nearby_independent", 140, 100,
                      boxes, regions, components, difficulty="intermediate")


def _related_case(images, answers, case_id):
    boxes = [(20, 20, 29, 79), (34, 20, 43, 79), (48, 20, 57, 79)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    region = {"id": 0, "box": [20, 20, 57, 79], "component_ids": [0, 1, 2]}
    return _save_case(images, answers, case_id, "related_structure", 100, 100,
                      boxes, [region], components, difficulty="intermediate")


def _noise_case(images, answers, case_id, seed=2026):
    boxes = [(30, 30, 39, 39), (80, 30, 89, 39)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    regions = [{"id": i, "box": list(box), "component_ids": [i]} for i, box in enumerate(boxes)]

    def draw(draw):
        for box in boxes:
            draw.rectangle(box, fill="black")
        import random
        random.seed(seed + 42)
        for _ in range(80):
            x = random.randrange(10, 130)
            y = random.randrange(10, 90)
            if random.random() < 0.5:
                draw.point((x, y), fill="gray")
            else:
                draw.rectangle((x, y, x, y), fill="black")
    return _save_case(images, answers, case_id, "noise", 140, 100, boxes, regions,
                      components, draw_fn=draw, difficulty="hard")


def _horizontal_rule_case(images, answers, case_id):
    boxes = [(20, 45, 29, 54), (35, 45, 44, 54), (50, 45, 59, 54)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    regions = [{"id": i, "box": list(box), "component_ids": [i]} for i, box in enumerate(boxes)]

    def draw(draw):
        for box in boxes:
            draw.rectangle(box, fill="black")
        draw.line((10, 70, 130, 70), fill="black", width=2)
    return _save_case(images, answers, case_id, "horizontal_rule", 140, 100,
                      boxes, regions, components, draw_fn=draw, difficulty="hard")


def _vertical_rule_case(images, answers, case_id):
    boxes = [(45, 20, 54, 29), (45, 35, 54, 44), (45, 50, 54, 59)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    regions = [{"id": i, "box": list(box), "component_ids": [i]} for i, box in enumerate(boxes)]

    def draw(draw):
        for box in boxes:
            draw.rectangle(box, fill="black")
        draw.line((70, 10, 70, 90), fill="black", width=2)
    return _save_case(images, answers, case_id, "vertical_rule", 140, 100,
                      boxes, regions, components, draw_fn=draw, difficulty="hard")


def _dot_and_stroke_case(images, answers, case_id):
    boxes = [(25, 20, 27, 22), (25, 30, 34, 39), (65, 24, 74, 33), (65, 38, 67, 60)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    regions = [
        {"id": 0, "box": [25, 20, 34, 39], "component_ids": [0, 1]},
        {"id": 1, "box": [65, 24, 74, 60], "component_ids": [2, 3]},
    ]
    return _save_case(images, answers, case_id, "dots_and_strokes", 100, 80,
                      boxes, regions, components, difficulty="intermediate")


def _scale_case(images, answers, case_id, scale):
    width, height = 80 * scale, 50 * scale
    boxes = [
        (10 * scale, 10 * scale, (10 + 5) * scale, (10 + 20) * scale),
        (22 * scale, 10 * scale, (22 + 5) * scale, (10 + 20) * scale),
    ]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    regions = [{"id": i, "box": list(box), "component_ids": [i]} for i, box in enumerate(boxes)]
    return _save_case(images, answers, case_id, f"scale_{scale}x", width, height,
                      boxes, regions, components, difficulty="intermediate")


def _text_like_case(images, answers, case_id):
    boxes = []
    components = []
    regions = []
    x = 15
    for region_id in range(3):
        region_components = []
        for component_id_in_region in range(3):
            box = (x, 25, x + 6, 55)
            component_id = len(components)
            components.append(_component(box, component_id))
            region_components.append(component_id)
            boxes.append(box)
            x += 11
        regions.append({"id": region_id, "box": [region_components and boxes[len(boxes) - 3][0], 25,
                                                 boxes[len(boxes) - 1][2], 55],
                        "component_ids": region_components})
        x += 10
    return _save_case(images, answers, case_id, "text_like", 150, 80,
                      boxes, regions, components, difficulty="intermediate")


def _dense_noise_case(images, answers, case_id, seed=2026):
    boxes = [(20, 20, 25, 25), (30, 20, 35, 25), (40, 20, 45, 25),
             (20, 35, 25, 40), (30, 35, 35, 40), (40, 35, 45, 40)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    regions = [{"id": i, "box": list(box), "component_ids": [i]} for i, box in enumerate(boxes)]

    def draw(draw):
        for box in boxes:
            draw.rectangle(box, fill="black")
        import random
        random.seed(seed + 11)
        for _ in range(200):
            x = random.randrange(10, 90)
            y = random.randrange(10, 70)
            draw.point((x, y), fill="black")
    return _save_case(images, answers, case_id, "dense_noise", 100, 80,
                      boxes, regions, components, draw_fn=draw, difficulty="hard")


def _fragmented_structure_case(images, answers, case_id):
    boxes = [(20, 30, 23, 50), (25, 30, 28, 50), (30, 30, 33, 50),
             (40, 30, 43, 50), (45, 30, 48, 50)]
    components = [_component(box, i) for i, box in enumerate(boxes)]
    region = {"id": 0, "box": [20, 30, 48, 50], "component_ids": [0, 1, 2, 3, 4]}
    return _save_case(images, answers, case_id, "fragmented_structure", 90, 80,
                      boxes, [region], components, difficulty="hard")
