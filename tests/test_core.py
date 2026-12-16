from PIL import Image

from ojos.core import run


def test_run_creates_v9_outputs(tmp_path):
    image_path = tmp_path / "input.png"
    output_dir = tmp_path / "output"
    Image.new("RGB", (64, 64), "white").save(image_path)

    report = run(str(image_path), str(output_dir))

    assert report["version"] == "V9"
    assert (output_dir / "v9_report.json").exists()
    assert (output_dir / "v9_01_otsu.png").exists()
    assert (output_dir / "v9_06_groups_on_original.png").exists()
