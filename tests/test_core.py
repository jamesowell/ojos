from PIL import Image

from ojos.core import run
from ojos.v10.pipeline import run as run_v10, run_v10_1


def test_run_creates_v9_outputs(tmp_path):
    image_path = tmp_path / "input.png"
    output_dir = tmp_path / "output"
    Image.new("RGB", (64, 64), "white").save(image_path)

    report = run(str(image_path), str(output_dir))

    assert report["version"] == "V9"
    assert (output_dir / "v9_report.json").exists()
    assert (output_dir / "v9_01_otsu.png").exists()
    assert (output_dir / "v9_06_groups_on_original.png").exists()


def test_v10_creates_explicit_relation_outputs(tmp_path):
    image_path = tmp_path / "input.png"
    output_dir = tmp_path / "v10-output"
    Image.new("RGB", (64, 64), "white").save(image_path)

    report = run_v10(str(image_path), str(output_dir))

    assert report["version"] == "V10"
    assert report["detection"]["scales"]["1.0"] == 0
    assert (output_dir / "v10_report.json").exists()
    assert (output_dir / "v10_05_groups_on_original.png").exists()


def test_v10_1_reports_requested_and_effective_min_area(tmp_path):
    image_path = tmp_path / "input.png"
    output_dir = tmp_path / "v10-1-output"
    Image.new("RGB", (64, 64), "white").save(image_path)

    report = run_v10_1(str(image_path), str(output_dir), min_area=1)

    assert report["version"] == "V10.1"
    assert report["detection"]["min_area_requested"] == 1
    assert report["detection"]["min_area_effective"] == 4
    assert (output_dir / "v10_1_report.json").exists()
