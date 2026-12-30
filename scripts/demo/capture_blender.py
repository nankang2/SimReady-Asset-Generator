"""Blender background worker: actual generated geometry, not a UI recording."""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from simready.cabinet import generate_cabinet
from simready.layout import calculate_layout
from simready.usd_export import export_cabinet

DEFAULT = dict(width=.7, depth=.35, height=.8, thickness=.02, clearance=.003,
               drawer_count=2, has_door=True, drawer_zone_ratio=.5,
               add_handles=True, panel_density=650., handle_density=2700.)


def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)


def build(config):
    settings = SimpleNamespace(**config)
    return generate_cabinet(bpy.context, settings, calculate_layout(settings))


def render(root, path, size=960, framing=None):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = True
    shading = scene.display.shading
    shading.light = 'STUDIO'
    shading.color_type = 'OBJECT'
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = 'BOTH'
    shading.background_type = 'WORLD'
    scene.world.color = (.85, .85, .83)
    bpy.context.view_layer.update()
    meshes = [obj for obj in root.children_recursive
              if obj.type == 'MESH' and not obj.hide_render]
    points = [obj.matrix_world @ Vector(v) for obj in meshes for v in obj.bound_box]
    low = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center = (low + high) / 2
    extent = (high - low).length
    if framing is not None:
        center, extent = framing
    camera = bpy.data.objects.new("DemoCamera", bpy.data.cameras.new("DemoCamera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.location = center + Vector((1.4, -2.5, 1.25)).normalized() * extent * 3
    camera.rotation_euler = (center - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = extent * 1.12
    for obj in meshes:
        name = obj.parent.get("component_id", "")
        obj.color = ((.58, .59, .60, 1) if name.startswith("Drawer")
                     else (.66, .67, .68, 1) if name.startswith("Door")
                     else (.73, .74, .75, 1))
        if obj.get("geometry_role") == "collision":
            obj.color = (.18, .29, .35, 1)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    data = camera.data
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.cameras.remove(data)
    return center.copy(), extent


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--size", type=int, default=960)
    p.add_argument("--motion-frames", type=int, default=66)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    out = args.output
    if not out.is_dir() or args.motion_frames < 3:
        raise ValueError("Worker output directory must already exist")
    entries = json.loads(args.manifest.read_text(encoding="utf-8"))["assets"]
    clear()
    root = build(DEFAULT)
    # Export before any preview or render-only changes.
    export_cabinet(root, out / "demo_cabinet.usda")
    links = [{key: (list(link[key]) if key in ("center_of_mass_m", "inertia_tensor_kg_m2") else link[key])
              for key in ("component_id", "mass_kg", "center_of_mass_m", "inertia_tensor_kg_m2")}
             for link in root.children if "mass_kg" in link]
    (out / "mass.json").write_text(json.dumps({"parameters": DEFAULT, "links": links,
        "total_mass_kg": root["total_mass_kg"]}, indent=2), encoding="utf-8")
    render(root, out / "closed.png", args.size)
    for link in root.children:
        if "joint_opening" in link:
            link["joint_opening"] = -float(link["joint_lower"]) * .5
            link.update_tag()
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    framing = render(root, out / "open.png", args.size)
    parts = sorted((link for link in root.children if "joint_opening" in link),
                   key=lambda link: link["component_id"])
    # Sequentially open each joint using its actual preview property (not simulation).
    # Keep the open-pose camera fixed over the sequence.
    for i in range(args.motion_frames):
        progress = i / (args.motion_frames - 1) * len(parts)
        for j, link in enumerate(parts):
            u = max(0., min(1., progress - j))
            u = u*u*(3.-2.*u)
            link["joint_opening"] = -float(link["joint_lower"]) * .5 * u
            link.update_tag()
        bpy.context.scene.frame_set(i + 2)
        bpy.context.view_layer.update()
        render(root, out / f"preview_{i:04d}.png", args.size, framing)
    # Render-only display of actual collision meshes; never change exported colliders.
    for obj in root.children_recursive:
        if obj.get("geometry_role") == "visual":
            obj.hide_render = True
        elif obj.get("geometry_role") == "collision":
            obj.hide_viewport = False
            obj.hide_render = False
            modifier = obj.modifiers.new("Demo wire display", "WIREFRAME")
            modifier.thickness = .004
            modifier.use_replace = True
    render(root, out / "collision.png", args.size)
    for i, entry in enumerate(entries[:10]):
        if entry["status"] != "exported":
            continue
        clear()
        root = build(entry["parameters"])
        render(root, out / f"variant_{i:04d}.png", args.size)
    print("Blender demo renders ready", flush=True)


if __name__ == "__main__":
    main()
