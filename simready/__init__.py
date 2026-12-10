"""SimReady Asset Generator extension for Blender 4.2+."""

import bpy
from bpy.props import PointerProperty
from .properties import SIMREADY_PG_settings
from .operators import SIMREADY_OT_generate_cabinet, SIMREADY_OT_toggle_colliders, SIMREADY_OT_export_usd
from .panels import SIMREADY_PT_generator


# Register the settings before the operator and panel that use them.
CLASSES = (SIMREADY_PG_settings, SIMREADY_OT_generate_cabinet, SIMREADY_OT_toggle_colliders, SIMREADY_OT_export_usd, SIMREADY_PT_generator)


def register():
    # Register Blender types and attach persistent settings to each scene.
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.simready_settings = PointerProperty(type=SIMREADY_PG_settings)


def unregister():
    # Remove the scene property before unregistering its type; reverse registration order.
    del bpy.types.Scene.simready_settings
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
