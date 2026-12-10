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
        col.label(text="Material Density")
        col.prop(s, "panel_density")
        if s.add_handles:
            col.prop(s, "handle_density")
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
        col.separator()
        col.label(text="Mass Properties")
        if "total_mass_kg" not in root:
            col.label(text="Regenerate cabinet for mass properties")
            return
        col.label(text=f'Total: {root["total_mass_kg"]:.3f} kg')
        for link in sorted(root.children, key=lambda obj: obj.name):
            if "mass_kg" not in link:
                continue
            col.label(text=f'{link["component_id"]}: {link["mass_kg"]:.3f} kg')
            com = link["center_of_mass_m"]
            col.label(text="COM: " + ", ".join(f"{v:.4f}" for v in com) + " m")
        col.label(text="Full inertia tensor in link Custom Properties")
        col.separator()
        col.label(text="USD Physics Export")
        col.operator("simready.export_usd", icon='EXPORT')
        col.label(text="Closed pose, fixed base, asset-local coordinates")
