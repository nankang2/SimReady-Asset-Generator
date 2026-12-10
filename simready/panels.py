# Build the sidebar UI; geometry generation is delegated to the operator.
import bpy
from .joints import find_asset_root


class SIMREADY_PT_generator(bpy.types.Panel):
    # Place the panel in the 3D Viewport sidebar under the SimReady tab.
    bl_label = "SimReady Asset Generator"
    bl_idname = "SIMREADY_PT_generator"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "SimReady"

    def draw(self, context):
        layout = self.layout
        s = context.scene.simready_settings
        col = layout.column(align=True)
        # Bind dimension controls directly to the scene PropertyGroup.
        col.label(text="Cabinet Dimensions")
        col.prop(s, "width")
        col.prop(s, "depth")
        col.prop(s, "height")
        col.prop(s, "thickness")
        col.prop(s, "clearance")
        col.separator()
        # Show layout controls; the zone ratio matters only for mixed layouts.
        col.label(text="Cabinet Layout")
        col.prop(s, "drawer_count")
        col.prop(s, "has_door")
        if s.has_door and s.drawer_count:
            col.prop(s, "drawer_zone_ratio")
        col.prop(s, "add_handles")
        col.separator()
        # Invoke the registered operator by its bl_idname.
        col.operator("simready.generate_cabinet", icon='MESH_CUBE')
        col.separator()
        # Show controls for the selected cabinet, not global scene settings.
        col.label(text="Kinematic Preview")
        root = find_asset_root(context.active_object)
        if root is None:
            col.label(text="Select a generated cabinet")
            return
        col.label(text=root.get("asset_id", root.name))
        parts = sorted(
            (part for part in root.children if "joint_opening" in part),
            key=lambda part: part.name
        )
        if not parts:
            col.label(text="Regenerate cabinet for joint metadata")
        for part in parts:
            col.prop(part, '["joint_opening"]', text=part.get("component_id", part.name), slider=True)
        col.label(text="Preview only - no physics")
        col.separator()
        col.label(text="Collision Geometry")
        if "collision_visible" in root:
            label = "Hide Colliders" if root["collision_visible"] else "Show Colliders"
            col.operator("simready.toggle_colliders", text=label)
            col.label(text="Box proxies - no physics yet")
        else:
            col.label(text="Regenerate cabinet for collision proxies")
