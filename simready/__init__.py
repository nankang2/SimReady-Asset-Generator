"""SimReady Asset Generator extension for Blender 4.2+."""

import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty, PointerProperty


class SIMREADY_PG_settings(bpy.types.PropertyGroup):
    width: FloatProperty(name="Width", default=0.7, min=0.2, max=5.0, unit="LENGTH")
    depth: FloatProperty(name="Depth", default=0.35, min=0.2, max=5.0, unit="LENGTH")
    height: FloatProperty(name="Height", default=0.8, min=0.3, max=5.0, unit="LENGTH")
    thickness: FloatProperty(name="Panel Thickness", default=0.02, min=0.005, max=0.1, unit="LENGTH")
    clearance: FloatProperty(name="Clearance", default=0.003, min=0.001, max=0.02, unit="LENGTH")
    drawer_count: IntProperty(name="Drawer Count", default=2, min=0, max=6)
    has_door: BoolProperty(name="Include Door", default=True)
    drawer_zone_ratio: FloatProperty(name="Drawer Zone Ratio", default=0.5, min=0.2, max=0.8, subtype="FACTOR")
    add_handles: BoolProperty(name="Generate Handles", default=True)


def add_cube(name, location, dimensions, collection, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    if parent is not None:
        matrix = obj.matrix_world.copy()
        obj.parent = parent
        obj.matrix_world = matrix
    return obj


class SIMREADY_OT_generate_cabinet(bpy.types.Operator):
    bl_idname = "simready.generate_cabinet"
    bl_label = "Generate Cabinet"
    bl_description = "Generate a cabinet with independently modeled drawers and optional door"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        s = context.scene.simready_settings
        if s.drawer_count == 0 and not s.has_door:
            self.report({'ERROR'}, "Enable at least one drawer or a door")
            return {'CANCELLED'}
        w, d, h, t, gap = s.width, s.depth, s.height, s.thickness, s.clearance
        if t * 2 >= min(w, d) or t * 3 >= h:
            self.report({'ERROR'}, "Panel thickness is too large for the cabinet")
            return {'CANCELLED'}
        inside_h = h - 2 * t
        top_zone = inside_h * (s.drawer_zone_ratio if s.has_door and s.drawer_count else 1.0) if s.drawer_count else 0.0
        face_h = (top_zone - gap * (s.drawer_count + 1)) / s.drawer_count if s.drawer_count else 0.0
        if s.drawer_count and face_h <= max(0.08, 2 * t):
            self.report({'ERROR'}, "Insufficient height per drawer; reduce count or adjust dimensions")
            return {'CANCELLED'}
        door_h = inside_h - top_zone - (t if s.drawer_count else 0) - 2 * gap if s.has_door else 0.0
        if s.has_door and door_h <= 0.15:
            self.report({'ERROR'}, "Not enough space for the door")
            return {'CANCELLED'}
        coll = bpy.data.collections.new("SimReady_Cabinet")
        context.scene.collection.children.link(coll)
        root = bpy.data.objects.new("Cabinet_Root", None)
        coll.objects.link(root)
        # Cabinet width is X, depth Y; front is negative Y; Z is up.
        add_cube("Body_Bottom", (0, 0, t / 2), (w, d, t), coll, root)
        add_cube("Body_Top", (0, 0, h - t / 2), (w, d, t), coll, root)
        add_cube("Body_Left", (-w / 2 + t / 2, 0, h / 2), (t, d, h - 2 * t), coll, root)
        add_cube("Body_Right", (w / 2 - t / 2, 0, h / 2), (t, d, h - 2 * t), coll, root)
        add_cube("Body_Back", (0, d / 2 - t / 2, h / 2), (w - 2 * t, t, h - 2 * t), coll, root)
        if s.drawer_count and s.has_door:
            shelf_z = h - t - top_zone - t / 2
            add_cube("Body_Divider", (0, 0, shelf_z), (w - 2 * t, d - t, t), coll, root)
        usable_w = w - 2 * t - 2 * gap
        front_y = -d / 2 - t / 2
        for i in range(s.drawer_count):
            center_z = h - t - gap - (i + 0.5) * face_h - i * gap
            drawer_root = bpy.data.objects.new(f"Drawer_{i:02d}", None)
            coll.objects.link(drawer_root)
            drawer_root.parent = root
            add_cube(f"Drawer_{i:02d}_Face", (0, front_y, center_z), (usable_w, t, face_h), coll, drawer_root)
            # Open-top drawer tray: deliberately simplified and physically separated.
            tray_d = max(t * 3, d - 2 * t - 2 * gap)
            tray_h = min(face_h * 0.65, face_h - 2 * t)
            tray_y = -d / 2 + gap + tray_d / 2
            add_cube(f"Drawer_{i:02d}_Bottom", (0, tray_y, center_z - face_h / 2 + t / 2), (usable_w - t, tray_d, t), coll, drawer_root)
            for side, x in (("Left", -usable_w / 2 + t), ("Right", usable_w / 2 - t)):
                add_cube(f"Drawer_{i:02d}_{side}", (x, tray_y, center_z - face_h / 2 + tray_h / 2), (t, tray_d, tray_h), coll, drawer_root)
            add_cube(f"Drawer_{i:02d}_Back", (0, tray_y + tray_d / 2 - t / 2, center_z - face_h / 2 + tray_h / 2), (usable_w - t, t, tray_h), coll, drawer_root)
            if s.add_handles:
                add_cube(f"Drawer_{i:02d}_Handle", (0, front_y - t, center_z), (min(0.12, w * 0.25), t, 0.015), coll, drawer_root)
        if s.has_door:
            door_z = t + gap + door_h / 2
            door_root = bpy.data.objects.new("Door_00", None)
            coll.objects.link(door_root)
            door_root.parent = root
            add_cube("Door_00_Face", (0, front_y, door_z), (usable_w, t, door_h), coll, door_root)
            if s.add_handles:
                add_cube("Door_00_Handle", (usable_w / 2 - 0.035, front_y - t, door_z), (0.015, t, 0.1), coll, door_root)
        root["simready_asset_type"] = "cabinet"
        root["drawer_count"] = s.drawer_count
        root["has_door"] = s.has_door
        self.report({'INFO'}, f"Generated cabinet with {s.drawer_count} drawer(s)")
        return {'FINISHED'}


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


CLASSES = (SIMREADY_PG_settings, SIMREADY_OT_generate_cabinet, SIMREADY_PT_generator)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.simready_settings = PointerProperty(type=SIMREADY_PG_settings)


def unregister():
    del bpy.types.Scene.simready_settings
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
