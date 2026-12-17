import json

import pytest

from ojos.evaluator.validation_dataset import generate_validation_dataset
from ojos.v10.compatibility import compatibility, group_compatibility
from ojos.v10.detection import effective_min_area
from ojos.v10.features import component_features
from ojos.v10.grouping import (
    build_globally_compatible_groups,
    build_structural_groups,
)
from ojos.v10.relations import spatial_relations


def _component(component_id, x, y, width, height):
    return {
        "id": component_id,
        "x": x,
        "y": y,
        "w": width,
        "h": height,
        "area": width * height,
        "cx": x + width / 2,
        "cy": y + height / 2,
    }


def _pair_evidence(components):
    features = {
        component["id"]: component_features(component)
        for component in components
    }
    relations = {}
    links = {}
    global_compatibility = {}
    for left_index, left in enumerate(components):
        for right_index in range(left_index + 1, len(components)):
            right = components[right_index]
            key = (left["id"], right["id"])
            relation = spatial_relations(
                left, right, features[left["id"]], features[right["id"]]
            )
            relations[key] = relation
            links[key] = compatibility(
                relation, features[left["id"]], features[right["id"]]
            )
            global_compatibility[key] = group_compatibility(
                relation, features[left["id"]], features[right["id"]]
            )
    return relations, links, global_compatibility


@pytest.mark.parametrize(
    ("requested", "effective"),
    [(1, 4), (2, 4), (3, 4), (4, 4), (5, 5)],
)
def test_effective_min_area_is_reportable(requested, effective):
    assert effective_min_area(requested) == effective


@pytest.mark.parametrize("invalid", [0, -1, 1.5, True, "2", None])
def test_effective_min_area_rejects_invalid_values(invalid):
    with pytest.raises(ValueError, match="positive integer"):
        effective_min_area(invalid)


def test_global_grouping_blocks_incompatible_ends_of_chain():
    components = [
        _component(0, 0, 50, 10, 20),
        _component(1, 12, 40, 10, 40),
        _component(2, 24, 0, 10, 120),
    ]
    relations, links, global_pairs = _pair_evidence(components)

    assert links[(0, 1)]["compatible"]
    assert links[(1, 2)]["compatible"]
    assert not links[(0, 2)]["compatible"]
    assert not global_pairs[(0, 2)]["compatible"]

    legacy_groups, _ = build_structural_groups(components, relations, links)
    groups, _ = build_globally_compatible_groups(
        components, relations, links, global_pairs
    )

    assert [group["component_count"] for group in legacy_groups] == [3]
    assert sorted(group["component_count"] for group in groups) == [1, 2]
    assert sorted(
        component_id
        for group in groups
        for component_id in group["component_ids"]
    ) == [0, 1, 2]


def test_global_grouping_preserves_a_compatible_fragment_chain():
    components = [
        _component(index, 20 + index * 5, 30, 3, 20)
        for index in range(5)
    ]
    relations, links, global_pairs = _pair_evidence(components)
    assert not links[(0, 4)]["compatible"]
    assert global_pairs[(0, 4)]["compatible"]

    groups, _ = build_globally_compatible_groups(
        components, relations, links, global_pairs
    )

    assert len(groups) == 1
    assert groups[0]["component_ids"] == [0, 1, 2, 3, 4]


def test_global_grouping_preserves_narrow_dot_to_stem_continuity():
    components = [
        _component(0, 25, 20, 3, 3),
        _component(1, 25, 30, 10, 10),
    ]
    relations, links, global_pairs = _pair_evidence(components)

    assert links[(0, 1)]["compatible"]
    assert global_pairs[(0, 1)]["compatible"]
    groups, _ = build_globally_compatible_groups(
        components, relations, links, global_pairs
    )

    assert len(groups) == 1
    assert groups[0]["component_ids"] == [0, 1]


def test_validation_dataset_has_distinct_seeded_cases(tmp_path):
    first = generate_validation_dataset(tmp_path / "seed-a", seed=7319)
    second = generate_validation_dataset(tmp_path / "seed-b", seed=19031)
    manifest_a = json.loads((first / "manifest.json").read_text())
    manifest_b = json.loads((second / "manifest.json").read_text())

    assert manifest_a["case_count"] == 11
    assert manifest_a["seed"] == 7319
    assert manifest_b["seed"] == 19031
    assert manifest_a["cases"] == manifest_b["cases"]
    assert (
        (first / "images" / f"{manifest_a['cases'][0]}.png").read_bytes()
        != (second / "images" / f"{manifest_b['cases'][0]}.png").read_bytes()
    )
