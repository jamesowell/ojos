"""Conservative structural grouping for OJOS V10."""


def build_structural_groups(components, relations, compatibility):
    """Union only explicit compatible edges, avoiding unsupported chains."""
    parent = list(range(len(components)))

    def find(value):
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    def union(left, right):
        root_left = find(left)
        root_right = find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    edges = []
    ordered = sorted(enumerate(components), key=lambda item: (item[1]["x"], item[1]["y"]))
    edge_map = {}
    for left_position, (left_index, left) in enumerate(ordered):
        for right_index, right in ordered[left_position + 1:]:
            key = tuple(sorted((left_index, right_index)))
            if key not in relations:
                continue
            pair_relation = relations[key]
            pair_compatibility = compatibility[key]
            if not pair_compatibility["compatible"]:
                continue

            # A horizontal run is grouped only when it has at least three
            # components and is tall enough to represent a structural line.
            horizontal_run = (
                pair_relation["left_right"] in ("left", "right")
                and pair_relation["above_below"] == "overlap"
                and pair_relation["horizontal_alignment"]
            )
            left_tall = left["h"] >= 15
            right_tall = right["h"] >= 15

            if horizontal_run and left_tall and right_tall:
                # Do not link an isolated pair merely because it is nearby.
                left_neighbors = sum(
                    1
                    for candidate_key, candidate_relation in relations.items()
                    if left_index in candidate_key
                    and candidate_relation["horizontal_alignment"]
                    and candidate_relation["left_right"] in ("left", "right")
                )
                right_neighbors = sum(
                    1
                    for candidate_key, candidate_relation in relations.items()
                    if right_index in candidate_key
                    and candidate_relation["horizontal_alignment"]
                    and candidate_relation["left_right"] in ("left", "right")
                )
                if left_neighbors < 2 and right_neighbors < 2:
                    continue

            union(left_index, right_index)
            edge_map[key] = {
                "a": left_index,
                "b": right_index,
                **pair_relation,
                **pair_compatibility,
            }
            edges.append(edge_map[key])

    buckets = {}
    for index in range(len(components)):
        buckets.setdefault(find(index), []).append(components[index])

    groups = []
    for members in buckets.values():
        x0 = min(component["x"] for component in members)
        y0 = min(component["y"] for component in members)
        x1 = max(component["x"] + component["w"] for component in members)
        y1 = max(component["y"] + component["h"] for component in members)
        groups.append(
            {
                "x0": x0,
                "y0": y0,
                "x1": x1,
                "y1": y1,
                "component_ids": [component["id"] for component in members],
                "component_count": len(members),
                "area": sum(component["area"] for component in members),
            }
        )
    groups.sort(key=lambda group: (group["x0"], group["y0"]))
    return groups, edges


def build_globally_compatible_groups(
    components, relations, compatibility, group_compatibility
):
    """Agglomerate supported edges only when every cross-pair remains coherent."""
    clusters = {index: {index} for index in range(len(components))}
    root_by_component = {index: index for index in range(len(components))}
    edges = []

    ordered_edges = sorted(
        (
            (key, value)
            for key, value in compatibility.items()
            if value["compatible"]
        ),
        key=lambda item: (-item[1]["score"], item[0]),
    )

    def horizontal_run_edge(key):
        relation = relations[key]
        left, right = key
        if not (
            relation["left_right"] in ("left", "right")
            and relation["above_below"] == "overlap"
            and relation["horizontal_alignment"]
            and components[left]["h"] >= 15
            and components[right]["h"] >= 15
        ):
            return True

        neighbors = {left: 0, right: 0}
        for candidate_key, candidate in compatibility.items():
            if not candidate["compatible"]:
                continue
            candidate_relation = relations[candidate_key]
            if not (
                candidate_relation["left_right"] in ("left", "right")
                and candidate_relation["above_below"] == "overlap"
                and candidate_relation["horizontal_alignment"]
            ):
                continue
            for member in neighbors:
                if member in candidate_key:
                    neighbors[member] += 1
        return max(neighbors.values()) >= 2

    for key, pair_compatibility in ordered_edges:
        left, right = key
        left_root = root_by_component[left]
        right_root = root_by_component[right]
        if left_root == right_root or not horizontal_run_edge(key):
            continue

        left_cluster = clusters[left_root]
        right_cluster = clusters[right_root]
        if any(
            not group_compatibility.get(tuple(sorted((a, b))), {}).get("compatible", False)
            for a in left_cluster
            for b in right_cluster
        ):
            continue

        merged = left_cluster | right_cluster
        new_root = min(merged)
        old_roots = (left_root, right_root)
        for old_root in old_roots:
            clusters.pop(old_root)
        clusters[new_root] = merged
        for member in merged:
            root_by_component[member] = new_root
        edges.append(
            {
                "a": left,
                "b": right,
                **relations[key],
                **pair_compatibility,
            }
        )

    groups = []
    for members in clusters.values():
        parts = [components[index] for index in sorted(members)]
        x0 = min(component["x"] for component in parts)
        y0 = min(component["y"] for component in parts)
        x1 = max(component["x"] + component["w"] for component in parts)
        y1 = max(component["y"] + component["h"] for component in parts)
        groups.append(
            {
                "x0": x0,
                "y0": y0,
                "x1": x1,
                "y1": y1,
                "component_ids": [component["id"] for component in parts],
                "component_count": len(parts),
                "area": sum(component["area"] for component in parts),
            }
        )
    groups.sort(key=lambda group: (group["x0"], group["y0"]))
    return groups, edges
