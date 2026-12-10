# Compute SI mass properties for axis-aligned cuboids in each rigid link.
from itertools import product
from math import fsum


def integrate_boxes(boxes):
    # Each box is (lower corner, upper corner, density).
    # Partition at every face so overlapping volume is counted only once.
    edges = [sorted({b[k][i] for b in boxes for k in (0, 1)})
             for i in range(3)]
    cells = []
    for intervals in product(*(list(zip(e, e[1:])) for e in edges)):
        size = [hi - lo for lo, hi in intervals]
        if min(size) <= 0:
            continue
        center = [(lo + hi) / 2 for lo, hi in intervals]
        densities = [rho for lo, hi, rho in boxes
                     if all(lo[i] <= center[i] <= hi[i] for i in range(3))]
        if not densities:
            continue
        # Resolve mixed-material overlap deterministically in favor of denser material.
        mass = max(densities) * size[0] * size[1] * size[2]
        cells.append((mass, center, size))
    total = fsum(m for m, _, _ in cells)
    if total <= 0:
        raise ValueError("Mass must be positive")
    com = [fsum(m * c[i] for m, c, _ in cells) / total for i in range(3)]
    # Full symmetric inertia tensor about COM, expressed in link-local axes.
    tensor = []
    for i in range(3):
        for j in range(3):
            terms = []
            for m, c, size in cells:
                r = [c[k] - com[k] for k in range(3)]
                if i == j:
                    terms.append(m * sum(size[k] ** 2 / 12 + r[k] ** 2
                                         for k in range(3) if k != i))
                else:
                    terms.append(-m * r[i] * r[j])
            tensor.append(fsum(terms))
    return total, com, tensor


def author_mass_properties(root, settings):
    # Generated panels are axis-aligned in their link frame, with baked scale.
    # Read visual geometry only; never count collision proxies as material.
    total = 0.0
    for link in root.children:
        boxes = []
        for obj in link.children:
            if obj.type != 'MESH' or obj.get("geometry_role") != "visual":
                continue
            rho = (settings.handle_density if obj["component_id"].endswith("_Handle")
                   else settings.panel_density)
            transform = obj.matrix_parent_inverse @ obj.matrix_basis
            points = [transform @ v.co for v in obj.data.vertices]
            lo = [min(p[i] for p in points) for i in range(3)]
            hi = [max(p[i] for p in points) for i in range(3)]
            boxes.append((lo, hi, rho))
            obj["material_density_kg_m3"] = rho
        if not boxes:
            continue
        mass, com, tensor = integrate_boxes(boxes)
        link["mass_kg"] = mass
        link["center_of_mass_m"] = com
        link["inertia_tensor_kg_m2"] = tensor
        total += mass
    root["total_mass_kg"] = total
    root["mass_model"] = "axis_aligned_box_union_max_density"
    root["mass_units"] = "SI; one Blender unit assumed one meter"
