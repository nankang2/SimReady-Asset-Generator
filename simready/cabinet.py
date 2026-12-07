import bpy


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
        # Locations are authored in cabinet/world coordinates at generation time.
        bpy.context.view_layer.update()
        matrix = obj.matrix_world.copy()
        obj.parent = parent
        obj.matrix_world = matrix
    return obj


def generate_cabinet(context, s, layout):
    w, d, h, t, gap, top_zone, face_h, door_h = layout
    coll = bpy.data.collections.new("SimReady_Cabinet")
    context.scene.collection.children.link(coll)
    root = bpy.data.objects.new("Cabinet_Root", None)
    coll.objects.link(root)
    body = bpy.data.objects.new("Cabinet_Body", None)
    coll.objects.link(body)
    body.parent = root
    # Cabinet width is X, depth Y; front is negative Y; Z is up.
    add_cube("Body_Bottom", (0, 0, t / 2), (w, d, t), coll, body)
    add_cube("Body_Top", (0, 0, h - t / 2), (w, d, t), coll, body)
    add_cube("Body_Left", (-w / 2 + t / 2, 0, h / 2), (t, d, h - 2 * t), coll, body)
    add_cube("Body_Right", (w / 2 - t / 2, 0, h / 2), (t, d, h - 2 * t), coll, body)
    add_cube("Body_Back", (0, d / 2 - t / 2, h / 2), (w - 2 * t, t, h - 2 * t), coll, body)
    if s.drawer_count and s.has_door:
        shelf_z = h - t - top_zone - t / 2
        add_cube("Body_Divider", (0, 0, shelf_z), (w - 2 * t, d - t, t), coll, body)
    usable_w = w - 2 * t - 2 * gap
    front_y = -d / 2 - t / 2
    for i in range(s.drawer_count):
        center_z = h - t - gap - (i + 0.5) * face_h - i * gap
        drawer_root = bpy.data.objects.new(f"Drawer_{i:02d}", None)
        coll.objects.link(drawer_root)
        drawer_root.parent = root
        drawer_root.location = (0, front_y, center_z)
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
        # Left hinge, on the rear edge of the door panel.
        door_root.location = (-usable_w / 2, -d / 2, door_z)
        add_cube("Door_00_Face", (0, front_y, door_z), (usable_w, t, door_h), coll, door_root)
        if s.add_handles:
            add_cube("Door_00_Handle", (usable_w / 2 - 0.035, front_y - t, door_z), (0.015, t, 0.1), coll, door_root)
    root["simready_asset_type"] = "cabinet"
    root["drawer_count"] = s.drawer_count
    root["has_door"] = s.has_door
    return root
