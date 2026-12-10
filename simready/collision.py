# Author simple box proxies in the owning component's local frame.
import bpy
from .naming import identify_component


def generate_colliders(root, collection):
    # Snapshot visual meshes before adding proxies to the hierarchy.
    visuals = [obj for obj in root.children_recursive if obj.type == 'MESH']
    proxy_collection = bpy.data.collections.new(root["asset_id"] + "_Collision")
    collection.children.link(proxy_collection)
    for visual in visuals:
        owner = visual.parent
        # Generated visual meshes are already unit-scale cuboids.
        mesh = visual.data.copy()
        proxy = bpy.data.objects.new("CollisionProxy", mesh)
        identify_component(proxy, root["asset_id"], visual["component_id"] + "_Collision")
        proxy_collection.objects.link(proxy)
        proxy.parent = owner
        proxy.matrix_parent_inverse = visual.matrix_parent_inverse.copy()
        proxy.matrix_basis = visual.matrix_basis.copy()
        visual["geometry_role"] = "visual"
        proxy["geometry_role"] = "collision"
        proxy["collision_shape"] = "box"
        proxy["collision_owner"] = owner["component_id"]
        proxy["collision_source"] = visual["component_id"]
        proxy["collision_dimensions"] = [
            max(v.co[i] for v in mesh.vertices) - min(v.co[i] for v in mesh.vertices)
            for i in range(3)
        ]
        proxy.display_type = 'WIRE'
        proxy.show_in_front = True
        proxy.hide_render = True
        proxy.hide_select = True
        proxy.hide_viewport = True
    root["collision_visible"] = False


def toggle_colliders(root):
    # Keep preview visibility scoped to the selected asset.
    proxies = [obj for obj in root.children_recursive
               if obj.get("geometry_role") == "collision"]
    if not proxies:
        return False
    visible = not root.get("collision_visible", False)
    for proxy in proxies:
        proxy.hide_viewport = not visible
    root["collision_visible"] = visible
    return True
