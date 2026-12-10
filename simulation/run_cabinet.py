"""Run with Isaac Sim 6.2 python.bat, not system Python."""
import argparse
import json
import math
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("asset", type=Path)
parser.add_argument("--headless", action="store_true")
parser.add_argument("--report", type=Path, default=Path("cabinet_report.json"))
args = parser.parse_args()
if not args.asset.is_file():
    parser.error("Asset does not exist")

from isaacsim import SimulationApp
app = SimulationApp({"headless": args.headless})

try:
    import numpy as np
    import omni.usd
    from pxr import Usd, UsdGeom, UsdPhysics, Gf
    from isaacsim.core.experimental.prims import Articulation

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

    # Configure temporary position drives in the simulation stage only.
    joints = {}
    masses = {}
    for prim in Usd.PrimRange(root):
        if prim.HasAPI(UsdPhysics.MassAPI):
            masses[prim.GetName()] = UsdPhysics.MassAPI(prim).GetMassAttr().Get()
        angular = prim.IsA(UsdPhysics.RevoluteJoint)
        if not angular and not prim.IsA(UsdPhysics.PrismaticJoint):
            continue
        joint = UsdPhysics.RevoluteJoint(prim) if angular else UsdPhysics.PrismaticJoint(prim)
        lo, hi = joint.GetLowerLimitAttr().Get(), joint.GetUpperLimitAttr().Get()
        drive = UsdPhysics.DriveAPI.Apply(prim, "angular" if angular else "linear")
        drive.CreateTypeAttr("force")
        drive.CreateStiffnessAttr(100.0 if angular else 1000.0)
        drive.CreateDampingAttr(20.0 if angular else 100.0)
        drive.CreateMaxForceAttr(100.0)
        drive.CreateTargetPositionAttr(0.0)
        drive.CreateTargetVelocityAttr(0.0)
        joints[prim.GetName()] = (math.radians(lo) if angular else lo,
                                  math.radians(hi) if angular else hi)
    if not joints:
        raise RuntimeError("No movable joints found")

    import omni.timeline
    timeline = omni.timeline.get_timeline_interface()
    timeline.play()
    for _ in range(10):
        app.update()
    paths = Articulation.fetch_articulation_root_api_prim_paths("/Cabinet")
    if len(paths) != 1:
        raise RuntimeError(f"Expected one articulation root, found {paths}")
    robot = Articulation(paths)
    names = list(robot.dof_names)
    if set(names) != set(joints):
        raise RuntimeError(f"DOF mismatch: {names} vs {list(joints)}")
    print("DOFs:", names, "Links:", robot.link_names)
    report = {"asset": str(args.asset.resolve()), "dof_names": names,
              "link_names": list(robot.link_names), "authored_masses_kg": masses,
              "motion": []}
    # Exercise one joint at a time using drives, not teleportation.
    for i, name in enumerate(names):
        target = np.zeros((1, len(names)), dtype=np.float32)
        lo, hi = joints[name]
        target[0, i] = (lo + hi) / 2
        robot.set_dof_position_targets(target)
        for _ in range(240):
            app.update()
        actual = np.asarray(robot.get_dof_positions().numpy()).reshape(-1)
        report["motion"].append({"joint": name, "target": target[0].tolist(),
                                 "actual": actual.tolist()})
        print(name, "target:", target[0], "actual:", actual)
        robot.set_dof_position_targets(np.zeros_like(target))
        for _ in range(240):
            app.update()
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Report:", args.report.resolve())
    if not args.headless:
        while app.is_running():
            app.update()
finally:
    app.close()
