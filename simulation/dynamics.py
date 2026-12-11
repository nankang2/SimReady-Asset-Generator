"""Diagnostic metrics are descriptive, not new acceptance thresholds."""
import math

MODES = ("baseline", "sleep-off", "adaptive")

def linear_gains(mass, omega=8.0, zeta=1.0):
    if not all(math.isfinite(x) and x > 0 for x in (mass, omega, zeta)):
        raise ValueError("Positive finite drive inputs required")
    return mass * omega**2, 2 * zeta * mass * omega

def trajectory(samples, dt, target, tolerance):
    if len(samples) != len(dt)+1 or not dt or not all(math.isfinite(x) for x in [*samples, *dt, target, tolerance]) or min(dt)<=0 or tolerance<=0:
        raise ValueError("Invalid trajectory")
    direction = 1 if target >= samples[0] else -1
    overshoot = max(0.0, max(direction*(x-target) for x in samples))
    last_bad = max((i for i,x in enumerate(samples) if abs(x-target)>tolerance), default=-1)
    settled = None if last_bad >= len(samples)-1 else sum(dt[:last_bad+1])
    tail = len(samples)-1
    while tail>0 and samples[tail-1]==samples[-1]:
        tail -= 1
    return dict(overshoot=overshoot, final_error=abs(samples[-1]-target),
                settling_time_s=settled, identical_tail_start_s=sum(dt[:tail]),
                identical_tail_samples=len(samples)-tail, duration_s=sum(dt))
