# Generate cabinet meshes and transform hierarchies for future simulation authoring.
import bpy
from .joints import configure_joint
from .collision import generate_colliders
from .mass import author_mass_properties
from .naming import allocate_asset_id, identify_component


def add_cube(name, location, dimensions, collection, parent=None):
    # Create a unit cube at the requested world-space position.
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    identify_component(obj, collection["asset_id"], name)
    obj.dimensions = dimensions
    # Bake dimensions into the mesh so the object has unit scale.
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # Move the object to the asset collection. Copy the membership list before unlinking.
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    if parent is not None:
        # Locations are authored in cabinet/world coordinates at generation time.
        # Refresh evaluated transforms before saving the world matrix.
        bpy.context.view_layer.update()
        # Preserve world placement while establishing the parent-relative transform.
        matrix = obj.matrix_world.copy()
        obj.parent = parent
        obj.matrix_world = matrix
    return obj


def generate_cabinet(context, s, layout):
    # Unpack validated layout dimensions and create a dedicated asset collection.
    w, d, h, t, gap, top_zone, face_h, door_h = layout
    asset_id = allocate_asset_id()
    coll = bpy.data.collections.new(asset_id)
    coll["asset_id"] = asset_id
    context.scene.collection.children.link(coll)
    # Asset root controls the whole cabinet; body groups the stationary shell meshes.
    # These empties are transform nodes, not physics rigid bodies yet.
    root = bpy.data.objects.new(f"{asset_id}_Root", None)
    identify_component(root, asset_id, "Root")
    coll.objects.link(root)
    body = bpy.data.objects.new(f"{asset_id}_Body", None)
    identify_component(body, asset_id, "Body")
    coll.objects.link(body)
    body.parent = root
    # Cabinet width is X, depth Y; front is negative Y; Z is up.
    # Build the shell: full-width top/bottom, side panels between them, and rear panel.
    add_cube("Body_Bottom", (0, 0, t / 2), (w, d, t), coll, body)
    add_cube("Body_Top", (0, 0, h - t / 2), (w, d, t), coll, body)
    add_cube("Body_Left", (-w / 2 + t / 2, 0, h / 2), (t, d, h - 2 * t), coll, body)
    add_cube("Body_Right", (w / 2 - t / 2, 0, h / 2), (t, d, h - 2 * t), coll, body)
    add_cube("Body_Back", (0, d / 2 - t / 2, h / 2), (w - 2 * t, t, h - 2 * t), coll, body)
    # Add a horizontal divider only when drawers and a lower door coexist.
    if s.drawer_count and s.has_door:
        shelf_z = h - t - top_zone - t / 2
        add_cube("Body_Divider", (0, 0, shelf_z), (w - 2 * t, d - t, t), coll, body)
    # Reserve side clearances and place the face centers outside the front of the shell.
    usable_w = w - 2 * t - 2 * gap
    front_y = -d / 2 - t / 2
    # Generate independent drawer groups from top to bottom.
    for i in range(s.drawer_count):
        # Offset each face by its height and the gap separating adjacent drawers.
        center_z = h - t - gap - (i + 0.5) * face_h - i * gap
        # Place the drawer origin at its closed face center for future prismatic motion.
        drawer_root = bpy.data.objects.new(f"{asset_id}_Drawer_{i:02d}", None)
        identify_component(drawer_root, asset_id, f"Drawer_{i:02d}")
        coll.objects.link(drawer_root)
        drawer_root.parent = root
        drawer_root.location = (0, front_y, center_z)
        add_cube(f"Drawer_{i:02d}_Face", (0, front_y, center_z), (usable_w, t, face_h), coll, drawer_root)
        # Build a simplified open-top tray behind the face; no rail or collision validation yet.
        tray_d = max(t * 3, d - 2 * t - 2 * gap)
        tray_h = min(face_h * 0.65, face_h - 2 * t)
        tray_y = -d / 2 + gap + tray_d / 2
        # Build the tray bottom, paired side walls, and rear wall.
        add_cube(f"Drawer_{i:02d}_Bottom", (0, tray_y, center_z - face_h / 2 + t / 2), (usable_w - t, tray_d, t), coll, drawer_root)
        for side, x in (("Left", -usable_w / 2 + t), ("Right", usable_w / 2 - t)):
            add_cube(f"Drawer_{i:02d}_{side}", (x, tray_y, center_z - face_h / 2 + tray_h / 2), (t, tray_d, tray_h), coll, drawer_root)
        add_cube(f"Drawer_{i:02d}_Back", (0, tray_y + tray_d / 2 - t / 2, center_z - face_h / 2 + tray_h / 2), (usable_w - t, t, tray_h), coll, drawer_root)
        # Attach the optional handle to the drawer group so it follows its motion.
        if s.add_handles:
            add_cube(f"Drawer_{i:02d}_Handle", (0, front_y - t, center_z), (min(0.12, w * 0.25), t, 0.015), coll, drawer_root)
        # Keep a conservative amount of tray depth inside the cabinet at full extension.
        travel = min(max(0.0, d - 0.1), tray_d * 0.8)
        configure_joint(drawer_root, body, "prismatic", -travel, 0.0)
    # Generate the optional lower door as an independent transform group.
    if s.has_door:
        door_z = t + gap + door_h / 2
        door_root = bpy.data.objects.new(f"{asset_id}_Door_00", None)
        identify_component(door_root, asset_id, "Door_00")
        coll.objects.link(door_root)
        door_root.parent = root
        # Left hinge, on the rear edge of the door panel.
        # The empty defines a vertical Z-axis pivot for future revolute motion.
        # Parenting preserves the authored world-space positions of the door meshes.
        door_root.location = (-usable_w / 2, -d / 2, door_z)
        add_cube("Door_00_Face", (0, front_y, door_z), (usable_w, t, door_h), coll, door_root)
        if s.add_handles:
            add_cube("Door_00_Handle", (usable_w / 2 - 0.035, front_y - t, door_z), (0.015, t, 0.1), coll, door_root)
        configure_joint(door_root, body, "revolute", -110.0, 0.0)
    # Store basic asset metadata on the root for later pipeline stages.
    root["simready_asset_type"] = "cabinet"
    # Preserve generation clearance, independent of later UI edits.
    root["clearance_m"] = gap
    root["drawer_count"] = s.drawer_count
    root["has_door"] = s.has_door
    generate_colliders(root, coll)
    author_mass_properties(root, s)
    return root
