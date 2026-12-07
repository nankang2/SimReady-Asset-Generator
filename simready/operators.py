import bpy
from .layout import calculate_layout
from .cabinet import generate_cabinet


class SIMREADY_OT_generate_cabinet(bpy.types.Operator):
    bl_idname = "simready.generate_cabinet"
    bl_label = "Generate Cabinet"
    bl_description = "Generate a cabinet with independently modeled drawers and optional door"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        s = context.scene.simready_settings
        try:
            layout = calculate_layout(s)
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        generate_cabinet(context, s, layout)
        self.report({'INFO'}, f"Generated cabinet with {s.drawer_count} drawer(s)")
        return {'FINISHED'}
