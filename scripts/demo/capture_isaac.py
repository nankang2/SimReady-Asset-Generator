"""Isaac Sim 6.2 windowed worker. Capture actual drive-driven viewport frames."""
import argparse
import asyncio
import json
import sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--asset", type=Path, required=True)
p.add_argument("--output", type=Path, required=True)
p.add_argument("--stride", type=int, default=4)
p.add_argument("--mode", choices=("baseline", "sleep-off", "adaptive"), default="adaptive")
args = p.parse_args()
if args.stride < 1 or not args.asset.is_file() or not args.output.is_dir():
    p.error("Invalid asset, stride or output")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "simulation"))

from isaacsim import SimulationApp
app = SimulationApp({"headless": False, "width": 1280, "height": 720})

try:
    import omni.usd
    import omni.timeline
    from omni.kit.viewport.utility import get_active_viewport, capture_viewport_to_file
    from pxr import Usd, UsdGeom, UsdPhysics, UsdLux, Gf
    from cabinet_sim import prepare, exercise

    context = omni.usd.get_context()
    context.new_stage()
    stage = context.get_stage()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1.)
    root = stage.DefinePrim("/Cabinet", "Xform")
    root.GetReferences().AddReference(str(args.asset.resolve()))
    app.update()
    joints, masses = prepare(stage, "/Cabinet", args.mode)

    box = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
    bounds = box.ComputeWorldBound(root).ComputeAlignedRange()
    if bounds.IsEmpty():
        raise RuntimeError("Cabinet bounding box empty")
    center = bounds.GetMidpoint()
    span = bounds.GetSize().GetLength()
    target = center + Gf.Vec3d(0, -.15 * span, 0)
    eye = target + Gf.Vec3d(1.4, -2.8, 1.5) * span
    view = Gf.Matrix4d().SetLookAt(eye, target, Gf.Vec3d(0, 0, 1))
    camera = UsdGeom.Camera.Define(stage, "/DemoCamera")
    camera.AddTransformOp().Set(view.GetInverse())
    camera.CreateFocalLengthAttr(42.)
    light = UsdLux.DomeLight.Define(stage, "/DemoLight")
    light.CreateIntensityAttr(900.)
    viewport = get_active_viewport()
    if viewport is None:
        raise RuntimeError("No viewport: use the windowed Isaac Sim Python launcher")
    viewport.camera_path = camera.GetPath()
    viewport.resolution = (1280, 720)
    for _ in range(30):
        app.update()
    timeline = omni.timeline.get_timeline_interface()
    frames = 0
    pending = None
    pending_path = None
    # Capture requests are asynchronous; do not add extra physics updates just to capture.
    async def capture(path):
        helper = capture_viewport_to_file(viewport, file_path=str(path))
        await helper.wait_for_result(completion_frames=60)

    def finish_pending():
        if pending is not None:
            pending.result()
            if not pending_path.is_file() or pending_path.stat().st_size == 0:
                raise RuntimeError("Viewport capture did not produce " + str(pending_path))

    try:
        timeline.play()
        for i, _ in enumerate(exercise("/Cabinet", joints, masses, args.asset.resolve(),
                                       args.output / "isaac_report.json", args.mode)):
            app.update()
            if not app.is_running():
                raise RuntimeError("Isaac Sim closed during capture")
            if pending is not None and pending.done():
                finish_pending()
                pending = None
            if pending is None and i % args.stride == 0:
                pending_path = args.output / f"isaac_{frames:06d}.png"
                pending = asyncio.ensure_future(capture(pending_path))
                frames += 1
        timeline.stop()
        for _ in range(120):
            if pending is None or pending.done():
                break
            app.update()
        if pending is not None:
            if not pending.done():
                raise RuntimeError("Viewport capture timed out")
            finish_pending()
        if frames < 2:
            raise RuntimeError("Too few captured frames")
        (args.output / "isaac_capture.json").write_text(
            json.dumps({"frames": frames, "mode": args.mode,
                        "timing": "sampled viewport updates, edited for presentation"}, indent=2),
            encoding="utf-8")
    finally:
        timeline.stop()
        if pending is not None and not pending.done():
            pending.cancel()
finally:
    app.close()
