# Define scene-level parameters exposed by the generator UI.
import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty


class SIMREADY_PG_settings(bpy.types.PropertyGroup):
    # Overall cabinet dimensions, panel thickness, and assembly clearance.
    width: FloatProperty(name="Width", default=0.7, min=0.2, max=5.0, unit="LENGTH")
    depth: FloatProperty(name="Depth", default=0.35, min=0.2, max=5.0, unit="LENGTH")
    height: FloatProperty(name="Height", default=0.8, min=0.3, max=5.0, unit="LENGTH")
    thickness: FloatProperty(name="Panel Thickness", default=0.02, min=0.005, max=0.1, unit="LENGTH")
    clearance: FloatProperty(name="Clearance", default=0.003, min=0.001, max=0.02, unit="LENGTH")
    # Layout options: number of drawers, optional door, and drawer-zone allocation.
    drawer_count: IntProperty(name="Drawer Count", default=2, min=0, max=6)
    has_door: BoolProperty(name="Include Door", default=True)
    drawer_zone_ratio: FloatProperty(name="Drawer Zone Ratio", default=0.5, min=0.2, max=0.8, subtype="FACTOR")
    # Optional simplified handle geometry.
    add_handles: BoolProperty(name="Generate Handles", default=True)
    # Density assumptions for generated solid panels and handles, in kg/m^3.
    panel_density: FloatProperty(name="Panel Density (kg/m³)", default=650.0, min=1.0, max=30000.0)
    handle_density: FloatProperty(name="Handle Density (kg/m³)", default=2700.0, min=1.0, max=30000.0)
