"""Shared cabinet test generator; callers advance Kit between yields."""
import json
import math
from pathlib import Path
import numpy as np
from pxr import Usd, UsdPhysics, Gf, PhysxSchema
from dynamics import linear_gains, trajectory, MODES
from isaacsim.core.experimental.prims import Articulation
from validation import validate_motion
from runtime_validation import inspect_asset, RuntimeChecks
import omni.usd
import omni.physx

def prepare(stage, root_path, mode="baseline"):
    if mode not in MODES:
        raise ValueError(mode)
    root = stage.GetPrimAtPath(root_path)
    if not root.IsValid():
        raise ValueError("Cabinet root not found: " + root_path)
    if not any(p.IsA(UsdPhysics.Scene) for p in stage.Traverse()):
        scene = UsdPhysics.Scene.Define(stage, "/PhysicsScene")
        scene.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
        scene.CreateGravityMagnitudeAttr(9.81)
    if mode == "sleep-off":
        for prim in Usd.PrimRange(root):
            if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
                PhysxSchema.PhysxArticulationAPI.Apply(prim).CreateSleepThresholdAttr(0.0)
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
        if mode == "adaptive" and not angular:
            body = stage.GetPrimAtPath(joint.GetBody1Rel().GetTargets()[0])
            mass = UsdPhysics.MassAPI(body).GetMassAttr().Get()
            kp, kd = linear_gains(mass)
            drive.CreateStiffnessAttr(kp)
            drive.CreateDampingAttr(kd)
        drive.CreateMaxForceAttr(100.0)
        drive.CreateTargetPositionAttr(0.0)
        drive.CreateTargetVelocityAttr(0.0)
        joints[prim.GetName()] = (math.radians(lo) if angular else lo,
                                  math.radians(hi) if angular else hi)
    if not joints:
        raise RuntimeError("No movable joints found")


    return joints, masses

def exercise(root_path, joints, masses, asset, report_path, mode="baseline"):
    stage = omni.usd.get_context().get_stage()
    expected, asset_checks = inspect_asset(stage, root_path)
    # Yield control to the caller instead of recursively updating Kit.
    for _ in range(10):
        yield
    paths = Articulation.fetch_articulation_root_api_prim_paths(root_path)
    if len(paths) != 1:
        raise RuntimeError(f"Expected one articulation root, found {paths}")
    robot = Articulation(paths)
    names = list(robot.dof_names)
    if set(names) != set(joints):
        raise RuntimeError(f"DOF mismatch: {names} vs {list(joints)}")
    print("DOFs:", names, "Links:", robot.link_names)
    report = {"asset": str(asset), "dof_names": names,
              "link_names": list(robot.link_names), "authored_masses_kg": masses,
              "motion": [], "validation": {"sampling": "PhysX post-step callback", "checks": asset_checks}}
    report["experiment"] = {"mode": mode, "drives": {}, "sleep_thresholds": {}}
    for prim in Usd.PrimRange(stage.GetPrimAtPath(root_path)):
        if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
            report["experiment"]["sleep_thresholds"][str(prim.GetPath())] = PhysxSchema.PhysxArticulationAPI(prim).GetSleepThresholdAttr().Get()
        if prim.GetName() in joints:
            drive = UsdPhysics.DriveAPI(prim, "angular" if prim.IsA(UsdPhysics.RevoluteJoint) else "linear")
            report["experiment"]["drives"][prim.GetName()] = dict(stiffness=drive.GetStiffnessAttr().Get(), damping=drive.GetDampingAttr().Get(), max_force=drive.GetMaxForceAttr().Get())
    angular_names = {p.GetName() for p in Usd.PrimRange(stage.GetPrimAtPath(root_path)) if p.IsA(UsdPhysics.RevoluteJoint)}
    runtime = RuntimeChecks(expected, root_path, robot)
    report["runtime_properties"] = runtime.values
    def sample():
        return np.asarray(robot.get_dof_positions().numpy()).reshape(-1).tolist()
    # Collect post-step samples; use simulated seconds rather than render updates.
    samples, times, errors = [], [], []
    def on_step(dt):
        try:
            samples.append(sample())
            times.append(float(dt))
            runtime.sample()
        except Exception as exc:
            errors.append(repr(exc))
    def phase():
        samples.clear()
        times.clear()
        for _ in range(20000):
            if errors:
                raise RuntimeError(errors[0])
            if sum(times) >= 4.0:
                return
            yield
        raise RuntimeError("Physics sampling timeout")
    subscription = omni.physx.get_physx_interface().subscribe_physics_on_step_events(on_step, False, 0)
    try:
        # Exercise one joint at a time using drives, not teleportation.
        for i, name in enumerate(names):
            target = np.zeros((1, len(names)), dtype=np.float32)
            lo, hi = joints[name]
            target[0, i] = (lo + hi) / 2
            robot.set_dof_position_targets(target)
            initial = sample()
            yield from phase()
            opening = [initial] + samples.copy()
            opening_dt = times.copy()
            actual = np.asarray(opening[-1])
            report["motion"].append({"joint": name, "target": target[0].tolist(),
                                     "actual": actual.tolist()})
            print(name, "target:", target[0], "actual:", actual)
            robot.set_dof_position_targets(np.zeros_like(target))
            initial = sample()
            yield from phase()
            closing = [initial] + samples.copy()
            closing_dt = times.copy()
            checks = validate_motion(names, joints, target[0].tolist(), opening, closing, angular_names, i)
            for check in checks:
                check["commanded_joint"] = name
            report["validation"]["checks"].extend(checks)
            report["motion"][-1]["opening_samples"] = opening
            report["motion"][-1]["closing_samples"] = closing
            report["motion"][-1]["opening_step_dt_s"] = opening_dt
            report["motion"][-1]["closing_step_dt_s"] = closing_dt
            tolerance = math.radians(0.5) if name in angular_names else 0.001
            report["motion"][-1]["diagnostics"] = dict(unit="rad" if name in angular_names else "m", opening=trajectory([x[i] for x in opening], opening_dt, float(target[0,i]), tolerance), closing=trajectory([x[i] for x in closing], closing_dt, 0.0, tolerance))

    finally:
        subscription = None
    report["validation"]["checks"].extend(runtime.finish())
    report["validation"]["passed"] = all(c["passed"] for c in report["validation"]["checks"])
    print("Validation:", "PASS" if report["validation"]["passed"] else "FAIL")
    Path(report_path).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Report:", Path(report_path).resolve())
