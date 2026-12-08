# Connect UI actions to layout validation and geometry generation.
import bpy
from .layout import calculate_layout
from .cabinet import generate_cabinet
from .joints import find_asset_root
from .collision import toggle_colliders


class SIMREADY_OT_generate_cabinet(bpy.types.Operator):
    bl_idname = "simready.generate_cabinet"
    bl_label = "Generate Cabinet"
    bl_description = "Generate a cabinet with independently modeled drawers and optional door"
    # Enable redo-panel support and undo.
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        # Read scene settings and validate the layout before creating objects.
        s = context.scene.simready_settings
        try:
            layout = calculate_layout(s)
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        # Build the asset only after validation succeeds, then report completion.
        generate_cabinet(context, s, layout)
        self.report({'INFO'}, f"Generated cabinet with {s.drawer_count} drawer(s)")
        return {'FINISHED'}


class SIMREADY_OT_toggle_colliders(bpy.types.Operator):
    bl_idname = "simready.toggle_colliders"
    bl_label = "Toggle Collision Geometry"
    bl_options = {'UNDO'}

    def execute(self, context):
        root = find_asset_root(context.active_object)
        if root is None or not toggle_colliders(root):
            self.report({'WARNING'}, "Select a cabinet generated with collision geometry")
            return {'CANCELLED'}
        return {'FINISHED'}
