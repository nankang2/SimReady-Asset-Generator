"""Pure Python joint trajectory checks; angular values are radians."""
import math

def validate_motion(names, limits, target, opening, closing, angular_names, active):
    if not opening or not closing:
        raise ValueError("Missing trajectory samples")
    n = len(names)
    if any(len(row) != n or not all(math.isfinite(x) for x in row)
           for row in opening + closing):
        raise ValueError("Invalid trajectory sample")
    checks = []
    for j, name in enumerate(names):
        angular = name in angular_names
        scale = 180 / math.pi if angular else 1000
        unit = "deg" if angular else "mm"
        lo, hi = limits[name]
        values = [row[j] for row in opening + closing]
        metrics = [
            ("joint_limit_violation", max(0, lo-min(values), max(values)-hi), 0.1),
            ("return_to_zero_error", abs(closing[-1][j]), 0.5 if angular else 1.0),
        ]
        if j == active:
            metrics.append(("target_position_error", abs(opening[-1][j]-target[j]), 0.5 if angular else 1.0))
        else:
            metrics.append(("uncommanded_joint_displacement", max(map(abs, values)), 0.2 if angular else 0.5))
        for metric, raw, threshold in metrics:
            value = raw * scale
            checks.append(dict(joint=name, metric=metric, value=value, unit=unit,
                               threshold=threshold, passed=value <= threshold))
    return checks
