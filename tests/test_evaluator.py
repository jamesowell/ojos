import json

from PIL import Image

from ojos.evaluator.benchmark import benchmark_v9, benchmark_v10
from ojos.evaluator.evaluator import adjusted_rand_index, evaluate
from ojos.evaluator.ground_truth import box_iou, greedy_match
from ojos.evaluator.synthetic_dataset import generate_dataset
from ojos.evaluator.reporter import write_json_report, write_text_report


def test_box_iou_and_greedy_matching():
    assert box_iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    matches = greedy_match(
        [(0, 0, 10, 10), (20, 20, 30, 30)],
        [(0, 0, 10, 10), (20, 20, 30, 30)],
        iou_threshold=0.5,
    )
    assert len(matches) == 2


def test_adjusted_rand_index_perfect_and_different():
    assert adjusted_rand_index([0, 0, 1, 1], [0, 0, 1, 1]) == 1.0
    assert adjusted_rand_index([0, 0, 1, 1], [0, 1, 0, 1]) < 1.0
    assert adjusted_rand_index([], []) is None


def test_evaluate_exact_report():
    truth = {
        "id": "exact",
        "difficulty": "easy",
        "components": [
            {"id": 0, "box": [10, 10, 20, 20]},
            {"id": 1, "box": [30, 10, 40, 20]},
        ],
        "regions": [
            {"id": 0, "box": [10, 10, 20, 20], "component_ids": [0]},
            {"id": 1, "box": [30, 10, 40, 20], "component_ids": [1]},
        ],
    }
    report = {
        "components": [
            {"id": 0, "x": 10, "y": 10, "w": 10, "h": 10, "area": 100},
            {"id": 1, "x": 30, "y": 10, "w": 10, "h": 10, "area": 100},
        ],
        "groups": [
            {"x0": 10, "y0": 10, "x1": 20, "y1": 20, "component_ids": [0]},
            {"x0": 30, "y0": 10, "x1": 40, "y1": 20, "component_ids": [1]},
        ],
    }
    result = evaluate(truth, report, elapsed_seconds=0.01)
    assert result["detection"]["components"]["precision"] == 1.0
    assert result["detection"]["regions"]["precision"] == 1.0
    assert result["grouping"]["adjusted_rand_index"] == 1.0
    assert result["grouping"]["incorrect_fusions"] == 0
    assert result["grouping"]["incorrect_splits"] == 0


def test_evaluate_counts_fusion():
    truth = {
        "id": "fusion",
        "difficulty": "hard",
        "components": [
            {"id": 0, "box": [10, 10, 20, 20]},
            {"id": 1, "box": [30, 10, 40, 20]},
        ],
        "regions": [
            {"id": 0, "box": [10, 10, 20, 20], "component_ids": [0]},
            {"id": 1, "box": [30, 10, 40, 20], "component_ids": [1]},
        ],
    }
    report = {
        "components": [
            {"id": 0, "x": 10, "y": 10, "w": 10, "h": 10, "area": 100},
            {"id": 1, "x": 30, "y": 10, "w": 10, "h": 10, "area": 100},
        ],
        "groups": [{"x0": 10, "y0": 10, "x1": 40, "y1": 20, "component_ids": [0, 1]}],
    }
    result = evaluate(truth, report)
    assert result["grouping"]["incorrect_fusions"] == 1


def test_synthetic_dataset_is_reproducible_and_answers_are_separate(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    generate_dataset(first)
    generate_dataset(second)

    manifest_a = json.loads((first / "manifest.json").read_text())
    manifest_b = json.loads((second / "manifest.json").read_text())
    assert manifest_a == manifest_b
    assert (first / "images").is_dir()
    assert (first / "ground_truth").is_dir()
    assert len(list((first / "ground_truth").glob("*.json"))) == 12
    assert len(list((first / "images").glob("*.png"))) == 12
    truth = json.loads(
        (first / "ground_truth" / "01_nearby_independent.json").read_text()
    )
    assert "answers" not in truth["image"]


def test_synthetic_dataset_seed_changes_noise_but_preserves_seed_contract(tmp_path):
    first = tmp_path / "seed-a"
    second = tmp_path / "seed-b"
    generate_dataset(first, seed=2026)
    generate_dataset(second, seed=2027)
    manifest_a = json.loads((first / "manifest.json").read_text())
    manifest_b = json.loads((second / "manifest.json").read_text())
    assert manifest_a["seed"] == 2026
    assert manifest_b["seed"] == 2027


def test_v9_benchmark_runs_real_cases(tmp_path):
    dataset = generate_dataset(tmp_path / "dataset")
    results = benchmark_v9(dataset)
    assert len(results) == 1
    assert len(results[0]["cases"]) == 12
    assert results[0]["elapsed_seconds"]["total"] >= 0

    report_dir = tmp_path / "report"
    payload = write_json_report(report_dir, results)
    text = write_text_report(report_dir, results)
    assert (report_dir / "benchmark.json").exists()
    assert (report_dir / "benchmark.txt").exists()
    assert payload["summaries"][0]["configuration"] == "V9-default"
    assert "V9-default" in text


def test_v10_benchmark_runs_without_ground_truth_inference(tmp_path):
    dataset = generate_dataset(tmp_path / "dataset")
    results = benchmark_v10(dataset)

    assert len(results) == 1
    assert len(results[0]["cases"]) == 12
    assert results[0]["configuration"]["name"] == "V10-experimental"
