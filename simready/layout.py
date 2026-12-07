"""Pure Python layout calculations and validation."""


def calculate_layout(s):
    if s.drawer_count == 0 and not s.has_door:
        raise ValueError("Enable at least one drawer or a door")
    w, d, h, t, gap = s.width, s.depth, s.height, s.thickness, s.clearance
    if t * 2 >= min(w, d) or t * 3 >= h:
        raise ValueError("Panel thickness is too large for the cabinet")
    inside_h = h - 2 * t
    top_zone = inside_h * (s.drawer_zone_ratio if s.has_door and s.drawer_count else 1.0) if s.drawer_count else 0.0
    face_h = (top_zone - gap * (s.drawer_count + 1)) / s.drawer_count if s.drawer_count else 0.0
    if s.drawer_count and face_h <= max(0.08, 2 * t):
        raise ValueError("Insufficient height per drawer; reduce count or adjust dimensions")
    door_h = inside_h - top_zone - (t if s.drawer_count else 0) - 2 * gap if s.has_door else 0.0
    if s.has_door and door_h <= 0.15:
        raise ValueError("Not enough space for the door")
    return w, d, h, t, gap, top_zone, face_h, door_h
