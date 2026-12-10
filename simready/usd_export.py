# Export generated cuboids as a standalone, closed-pose USD physics asset.
# Text USDA avoids requiring pxr in Blender's Python environment.
import math
import re
from pathlib import Path

import numpy as np
from mathutils import Matrix


def principal_inertia(tensor):
    matrix = np.asarray(tensor, dtype=float).reshape(3, 3)
    if not np.all(np.isfinite(matrix)) or not np.allclose(matrix, matrix.T):
        raise ValueError("Invalid inertia tensor")
    values, axes = np.linalg.eigh(matrix)
    if min(values) <= 0:
        raise ValueError("Principal moments must be positive")
    if np.linalg.det(axes) < 0:
        axes[:, 2] *= -1
    q = Matrix(axes.tolist()).to_quaternion()
    return values, (q.w, q.x, q.y, q.z)


def number(value):
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("Non-finite USD value")
    return format(value, ".12g")


def vec(values):
    return "(" + ", ".join(number(v) for v in values) + ")"


def identifier(value):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
        raise ValueError("Invalid USD identifier: " + value)
    return value


def export_cabinet(root, filepath):
    if "total_mass_kg" not in root:
        raise ValueError("Regenerate cabinet with mass properties")
    # Use the generated asset's clearance, not the current scene settings.
    if "clearance_m" not in root:
        raise ValueError("Regenerate cabinet to store clearance metadata")
    clearance = float(root["clearance_m"])
    if not math.isfinite(clearance) or clearance <= 0:
        raise ValueError("Clearance must be finite and positive")
    contact_offset = clearance / 6.0
    links = {identifier(obj["component_id"]): obj for obj in root.children
             if "mass_kg" in obj}
    if "Body" not in links:
        raise ValueError("Missing cabinet body")
    # Export in canonical asset-local coordinates, ignoring preview and root placement.
    lines = ['#usda 1.0', '(', '    defaultPrim = "Cabinet"',
             '    metersPerUnit = 1', '    kilogramsPerUnit = 1',
             '    upAxis = "Z"', ')', '', 'def Xform "Cabinet" {']
    def add(depth, line):
        lines.append("    " * depth + line)

    for name, link in sorted(links.items()):
        pos = (0, 0, 0) if name == "Body" else link["joint_anchor0"]
        moments, quat = principal_inertia(link["inertia_tensor_kg_m2"])
        add(1, f'def Xform "{name}" (prepend apiSchemas = ["PhysicsRigidBodyAPI", "PhysicsMassAPI"]) {{')
        add(2, f'double3 xformOp:translate = {vec(pos)}')
        add(2, 'uniform token[] xformOpOrder = ["xformOp:translate"]')
        add(2, f'float physics:mass = {number(link["mass_kg"])}')
        add(2, f'point3f physics:centerOfMass = {vec(link["center_of_mass_m"])}')
        add(2, f'float3 physics:diagonalInertia = {vec(moments)}')
        add(2, f'quatf physics:principalAxes = {vec(quat)}')
        for obj in sorted(link.children, key=lambda o: o.name):
            role = obj.get("geometry_role")
            if role not in ("visual", "collision"):
                continue
            name_geo = identifier(obj["component_id"])
            # Generated meshes have baked scale and aligned axes.
            transform = obj.matrix_parent_inverse @ obj.matrix_basis
            points = [transform @ v.co for v in obj.data.vertices]
            lo = [min(p[i] for p in points) for i in range(3)]
            hi = [max(p[i] for p in points) for i in range(3)]
            center = [(a+b)/2 for a,b in zip(lo,hi)]
            dims = [b-a for a,b in zip(lo,hi)]
            if min(dims) <= 0:
                raise ValueError("Degenerate geometry: " + name_geo)
            schema = ' (prepend apiSchemas = ["PhysicsCollisionAPI", "PhysxCollisionAPI"])' if role == "collision" else ''
            add(2, f'def Cube "{name_geo}"{schema} {{')
            add(3, 'double size = 1')
            add(3, 'float3[] extent = [(-0.5, -0.5, -0.5), (0.5, 0.5, 0.5)]')
            add(3, f'double3 xformOp:translate = {vec(center)}')
            add(3, f'double3 xformOp:scale = {vec(dims)}')
            add(3, 'uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:scale"]')
            if role == "collision":
                add(3, 'uniform token purpose = "guide"')
                add(3, 'bool physics:collisionEnabled = true')
                add(3, f'float physxCollision:contactOffset = {number(contact_offset)}')
                add(3, 'float physxCollision:restOffset = 0')
            add(2, '}')
        add(1, '}')

    add(1, 'def Scope "Joints" {')
    # A world fixed joint anchors the base and identifies the fixed articulation root.
    add(2, 'def PhysicsFixedJoint "BaseFixed" (prepend apiSchemas = ["PhysicsArticulationRootAPI"]) {')
    add(3, 'rel physics:body1 = </Cabinet/Body>')
    add(3, 'point3f physics:localPos0 = (0, 0, 0)')
    add(3, 'point3f physics:localPos1 = (0, 0, 0)')
    add(2, '}')
    for name, link in sorted(links.items()):
        if name == "Body":
            continue
        kind = {"revolute": "PhysicsRevoluteJoint", "prismatic": "PhysicsPrismaticJoint"}[link["joint_type"]]
        add(2, f'def {kind} "{name}_Joint" {{')
        add(3, 'rel physics:body0 = </Cabinet/Body>')
        add(3, f'rel physics:body1 = </Cabinet/{name}>')
        add(3, f'uniform token physics:axis = "{link["joint_axis"]}"')
        for i in (0, 1):
            add(3, f'point3f physics:localPos{i} = {vec(link[f"joint_anchor{i}"])}')
            add(3, f'quatf physics:localRot{i} = (1, 0, 0, 0)')
        add(3, f'float physics:lowerLimit = {number(link["joint_lower"])}')
        add(3, f'float physics:upperLimit = {number(link["joint_upper"])}')
        add(3, 'bool physics:collisionEnabled = false')
        add(2, '}')
    add(1, '}')
    add(0, '}')
    Path(filepath).write_text("\n".join(lines) + "\n", encoding="utf-8")
