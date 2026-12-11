"""Runtime tensor checks and conservative closed-pose collision checks."""
import numpy as np
from pxr import Usd, UsdPhysics, UsdGeom, PhysxSchema, Gf
from isaacsim.core.experimental.prims import RigidPrim

def check(name, metric, value, threshold, unit):
    value = float(value)
    return dict(joint=name, metric=metric, value=value, threshold=threshold,
                unit=unit, passed=bool(np.isfinite(value) and value <= threshold))

def inspect_asset(stage, root_path):
    root = stage.GetPrimAtPath(root_path)
    checks, boxes, expected = [], [], {}
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "guide"])
    for p in Usd.PrimRange(root):
        if p.HasAPI(UsdPhysics.MassAPI):
            api = UsdPhysics.MassAPI(p)
            q = api.GetPrincipalAxesAttr().Get()
            r = np.array(Gf.Matrix3d(q)).T
            expected[str(p.GetPath())] = (
                float(api.GetMassAttr().Get()),
                np.array(api.GetCenterOfMassAttr().Get()),
                r @ np.diag(api.GetDiagonalInertiaAttr().Get()) @ r.T)
        if p.HasAPI(UsdPhysics.CollisionAPI):
            owner = p.GetParent()
            api = PhysxSchema.PhysxCollisionAPI(p)
            enabled = UsdPhysics.CollisionAPI(p).GetCollisionEnabledAttr().Get()
            contact = api.GetContactOffsetAttr().Get()
            rest = api.GetRestOffsetAttr().Get()
            valid = (enabled and p.HasAPI(PhysxSchema.PhysxCollisionAPI)
                     and contact is not None and rest is not None
                     and np.isfinite(contact) and np.isfinite(rest)
                     and contact > rest and rest == 0)
            checks.append(check(str(p.GetPath()), "collision_configuration", not valid, 0, "bool"))
            b = cache.ComputeWorldBound(p).ComputeAlignedRange()
            lo, hi = np.array(b.GetMin()), np.array(b.GetMax())
            checks.append(check(str(p.GetPath()), "collision_bounds_invalid",
                                not (np.all(np.isfinite(lo)) and np.all(hi > lo)), 0, "bool"))
            boxes.append((str(owner.GetPath()), str(p.GetPath()), lo, hi))
    for path in expected:
        checks.append(check(path, "missing_colliders", not any(b[0]==path for b in boxes), 0, "bool"))
    for i, (owner, path, lo, hi) in enumerate(boxes):
        for other, other_path, a, b in boxes[i+1:]:
            if owner == other:
                continue
            depth = max(0., float(np.min(np.minimum(hi,b)-np.maximum(lo,a))))
            checks.append(check(path+" / "+other_path, "closed_pose_aabb_overlap", depth*1000, 0.1, "mm"))
    return expected, checks

class RuntimeChecks:
    def __init__(self, expected, root_path, robot):
        self.robot = robot
        names = list(robot.link_names)
        if not robot.is_physics_tensor_entity_valid():
            raise RuntimeError("Articulation tensor entity is not valid")
        masses = robot.get_link_masses().numpy().reshape(-1)
        coms, orientations = robot.get_link_coms()
        coms = coms.numpy().reshape(-1, 3)
        inertias = robot.get_link_inertias().numpy().reshape(-1, 9)
        if set(names) != {p.rsplit("/", 1)[-1] for p in expected}:
            raise RuntimeError("Runtime link names do not match authored mass links")
        self.checks = []
        self.values = {}
        for p, (mass, com, inertia) in expected.items():
            i = names.index(p.rsplit("/", 1)[-1])
            m = float(masses[i])
            c = coms[i]
            I = inertias[i].reshape(3,3)
            self.values[p] = dict(mass_kg=m, com_m=c.tolist(), inertia_kg_m2=I.tolist())
            self.checks.extend([
                check(p,"runtime_mass_relative_error",abs(m-mass)/mass*100,0.1,"%"),
                check(p,"runtime_com_error",np.linalg.norm(c-com)*1000,0.1,"mm"),
                check(p,"runtime_inertia_relative_error",np.linalg.norm(I-inertia)/np.linalg.norm(inertia)*100,0.1,"%")])
        self.base = RigidPrim(root_path+"/Body")
        self.initial = self.pose()
        self.drift = self.angle = 0.
    def pose(self):
        if not self.base.is_physics_tensor_entity_valid():
            raise RuntimeError("Base tensor entity is not valid")
        p, q = self.base.get_world_poses()
        return np.concatenate((p.numpy().reshape(-1,3)[0], q.numpy().reshape(-1,4)[0])).astype(float)
    def sample(self):
        p = self.pose()
        self.drift = max(self.drift, float(np.linalg.norm(p[:3]-self.initial[:3])*1000))
        q, r = p[3:], self.initial[3:]
        dot = abs(np.dot(q,r)/(np.linalg.norm(q)*np.linalg.norm(r)))
        self.angle = max(self.angle, float(np.degrees(2*np.arccos(np.clip(dot,0,1)))))
    def finish(self):
        return self.checks + [check("Body","base_translation_drift",self.drift,0.1,"mm"),
                              check("Body","base_rotation_drift",self.angle,0.1,"deg")]
