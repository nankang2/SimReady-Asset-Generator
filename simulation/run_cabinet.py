"""Run with Isaac Sim 6.2 python.bat, not system Python."""
import argparse
import json
import math
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("asset", type=Path)
parser.add_argument("--headless", action="store_true")
parser.add_argument("--report", type=Path, default=Path("cabinet_report.json"))
parser.add_argument("--mode", choices=("baseline", "sleep-off", "adaptive"), default="baseline")
args = parser.parse_args()
if args.report.exists():
    parser.error("Report already exists; choose a new path")
if not args.asset.is_file():
    parser.error("Asset does not exist")

from isaacsim import SimulationApp
app = SimulationApp({"headless": args.headless})

try:
    import omni.usd
    from pxr import Usd, UsdGeom, UsdPhysics, Gf
    from cabinet_sim import prepare, exercise

    # Reference the asset into a separate simulation stage.
    context = omni.usd.get_context()
    context.new_stage()
    stage = context.get_stage()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1.0)
    scene = UsdPhysics.Scene.Define(stage, "/PhysicsScene")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    scene.CreateGravityMagnitudeAttr(9.81)
    root = stage.DefinePrim("/Cabinet", "Xform")
    root.GetReferences().AddReference(str(args.asset.resolve()))
    app.update()

    joints, masses = prepare(stage, "/Cabinet", args.mode)
    import omni.timeline
    timeline = omni.timeline.get_timeline_interface()
    timeline.play()
    for _ in exercise("/Cabinet", joints, masses, args.asset.resolve(), args.report, args.mode):
        app.update()
    if not args.headless:
        while app.is_running():
            app.update()
finally:
    app.close()
