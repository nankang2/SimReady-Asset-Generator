import bpy


class SIMREADY_PT_generator(bpy.types.Panel):
    bl_label = "SimReady Asset Generator"
    bl_idname = "SIMREADY_PT_generator"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "SimReady"

    def draw(self, context):
        layout = self.layout
        s = context.scene.simready_settings
        col = layout.column(align=True)
        col.label(text="Cabinet Dimensions")
        col.prop(s, "width")
        col.prop(s, "depth")
        col.prop(s, "height")
        col.prop(s, "thickness")
        col.prop(s, "clearance")
        col.separator()
        col.label(text="Cabinet Layout")
        col.prop(s, "drawer_count")
        col.prop(s, "has_door")
        if s.has_door and s.drawer_count:
            col.prop(s, "drawer_zone_ratio")
        col.prop(s, "add_handles")
        col.separator()
        col.operator("simready.generate_cabinet", icon='MESH_CUBE')
        col.label(text="v0.0.1: geometry only")
