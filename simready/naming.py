# Allocate a shared instance prefix across Blender data-block namespaces.
import bpy


def allocate_asset_id():
    # Include all scenes and unlinked data to avoid Blender's automatic suffixes.
    names = [item.name for group in (
        bpy.data.objects, bpy.data.collections, bpy.data.meshes
    ) for item in group]
    index = 0
    while True:
        asset_id = f"Cabinet_{index:03d}"
        if not any(name == asset_id or name.startswith(asset_id + "_")
                   or name.startswith(asset_id + ".") for name in names):
            return asset_id
        index += 1


def identify_component(obj, asset_id, component_id):
    # Store semantic identifiers independently of the editable display name.
    obj.name = f"{asset_id}_{component_id}"
    obj["asset_id"] = asset_id
    obj["component_id"] = component_id
    if obj.type == 'MESH':
        obj.data.name = obj.name
    return obj
