"""Geometric feature extraction for OJOS V10."""


def component_features(component: dict):
    width = component["w"]
    height = component["h"]
    area = component["area"]
    return {
        "bounds": (component["x"], component["y"], component["x"] + width, component["y"] + height),
        "center": (component["cx"], component["cy"]),
        "width": width,
        "height": height,
        "area": area,
        "aspect_ratio": width / max(1, height),
        "fill_ratio": area / max(1, width * height),
        "multiscale_support": tuple(component.get("multiscale_support", [])),
    }
