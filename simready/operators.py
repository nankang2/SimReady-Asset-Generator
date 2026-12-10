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


class SIMREADY_OT_export_usd(bpy.types.Operator):
    # File browser for the selected cabinet's standalone USDA asset.
    bl_idname = "simready.export_usd"
    bl_label = "Export USD Physics"
    filepath: bpy.props.StringProperty(subtype='FILE_PATH')
    filter_glob: bpy.props.StringProperty(default="*.usda", options={'HIDDEN'})
    asset_name: bpy.props.StringProperty(options={'HIDDEN'})

    def invoke(self, context, event):
        root = find_asset_root(context.active_object)
        if root is None or "total_mass_kg" not in root:
            self.report({'ERROR'}, "Select a cabinet with mass properties")
            return {'CANCELLED'}
        self.asset_name = root.name
        self.filepath = root.get("asset_id", "Cabinet") + ".usda"
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        from .usd_export import export_cabinet
        root = bpy.data.objects.get(self.asset_name)
        if root is None:
            self.report({'ERROR'}, "Cabinet no longer exists")
            return {'CANCELLED'}
        try:
            export_cabinet(root, bpy.path.ensure_ext(self.filepath, ".usda"))
        except (ValueError, OSError, KeyError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, "Exported USD physics asset")
        return {'FINISHED'}
