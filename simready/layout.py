"""Pure Python layout calculations and validation."""


def calculate_layout(s):
    # Reject an empty layout and dimensions that cannot accommodate the panels.
    if s.drawer_count == 0 and not s.has_door:
        raise ValueError("Enable at least one drawer or a door")
    w, d, h, t, gap = s.width, s.depth, s.height, s.thickness, s.clearance
    if t * 2 >= min(w, d) or t * 3 >= h:
        raise ValueError("Panel thickness is too large for the cabinet")
    # Remove the top and bottom panels from the available interior height.
    inside_h = h - 2 * t
    # Allocate the upper zone to drawers; drawer-only layouts use the full interior.
    top_zone = inside_h * (s.drawer_zone_ratio if s.has_door and s.drawer_count else 1.0) if s.drawer_count else 0.0
    # Divide the drawer zone equally after reserving gaps above, below, and between faces.
    face_h = (top_zone - gap * (s.drawer_count + 1)) / s.drawer_count if s.drawer_count else 0.0
    # Reject drawer faces below the minimum practical height used by this generator.
    if s.drawer_count and face_h <= max(0.08, 2 * t):
        raise ValueError("Insufficient height per drawer; reduce count or adjust dimensions")
    # Reserve the remaining lower zone for the door, divider (if present), and gaps.
    door_h = inside_h - top_zone - (t if s.drawer_count else 0) - 2 * gap if s.has_door else 0.0
    if s.has_door and door_h <= 0.15:
        raise ValueError("Not enough space for the door")
    # Return the validated dimensions in the order consumed by generate_cabinet.
    return w, d, h, t, gap, top_zone, face_h, door_h
