"""SimReady Asset Generator extension for Blender 4.2+."""

import bpy
from bpy.props import PointerProperty
from .properties import SIMREADY_PG_settings
from .operators import SIMREADY_OT_generate_cabinet
from .panels import SIMREADY_PT_generator


CLASSES = (SIMREADY_PG_settings, SIMREADY_OT_generate_cabinet, SIMREADY_PT_generator)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.simready_settings = PointerProperty(type=SIMREADY_PG_settings)


def unregister():
    del bpy.types.Scene.simready_settings
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
