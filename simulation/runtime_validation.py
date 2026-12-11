"""Runtime tensor checks and conservative closed-pose collision checks."""
import numpy as np
from pxr import Usd, UsdPhysics, UsdGeom, PhysxSchema, Gf
import omni.physics.tensors as tensors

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
    def __init__(self, expected, root_path):
        self.sim = tensors.create_simulation_view("numpy")
        self.views = {p:self.sim.create_rigid_body_view(p) for p in expected}
        self.checks = []
        self.values = {}
        for p, (mass, com, inertia) in expected.items():
            v = self.views[p]
            if v.count != 1:
                raise RuntimeError("Expected one runtime rigid body: "+p)
            m = float(np.asarray(v.get_masses()).reshape(-1)[0])
            c = np.asarray(v.get_coms()).reshape(-1,7)[0,:3]
            I = np.asarray(v.get_inertias()).reshape(-1,9)[0].reshape(3,3,order="F")
            self.values[p] = dict(mass_kg=m, com_m=c.tolist(), inertia_kg_m2=I.tolist())
            self.checks.extend([
                check(p,"runtime_mass_relative_error",abs(m-mass)/mass*100,0.1,"%"),
                check(p,"runtime_com_error",np.linalg.norm(c-com)*1000,0.1,"mm"),
                check(p,"runtime_inertia_relative_error",np.linalg.norm(I-inertia)/np.linalg.norm(inertia)*100,0.1,"%")])
        self.base = self.views[root_path+"/Body"]
        self.initial = self.pose()
        self.drift = self.angle = 0.
    def pose(self):
        return np.asarray(self.base.get_transforms()).reshape(-1,7)[0].copy()
    def sample(self):
        p = self.pose()
        self.drift = max(self.drift, float(np.linalg.norm(p[:3]-self.initial[:3])*1000))
        q, r = p[3:], self.initial[3:]
        dot = abs(np.dot(q,r)/(np.linalg.norm(q)*np.linalg.norm(r)))
        self.angle = max(self.angle, float(np.degrees(2*np.arccos(np.clip(dot,0,1)))))
    def finish(self):
        return self.checks + [check("Body","base_translation_drift",self.drift,0.1,"mm"),
                              check("Body","base_rotation_drift",self.angle,0.1,"deg")]
