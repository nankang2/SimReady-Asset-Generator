# Author joint metadata in the closed cabinet coordinate frame.
import math


def configure_joint(part, body, joint_type, lower, upper):
    # Body and moving part share the cabinet root; their closed axes are aligned.
    axis = "Z" if joint_type == "revolute" else "Y"
    part["joint_type"] = joint_type
    part["joint_body0"] = body.name
    part["joint_body1"] = part.name
    # Semantic references remain meaningful if display names are edited.
    part["joint_body0_component"] = body["component_id"]
    part["joint_body1_component"] = part["component_id"]
    part["joint_axis"] = axis
    part["joint_anchor0"] = list(part.location - body.location)
    part["joint_anchor1"] = [0.0, 0.0, 0.0]
    part["joint_lower"] = lower
    part["joint_upper"] = upper
    part["joint_unit"] = "deg" if joint_type == "revolute" else "m"
    # Positive UI opening values map to negative signed joint coordinates.
    part["joint_opening"] = 0.0
    part.id_properties_ui("joint_opening").update(
        min=0.0, max=-lower, soft_min=0.0, soft_max=-lower,
        description="Kinematic opening in " + part["joint_unit"]
    )
    # Drive only the intended local transform channel, preserving the closed pose.
    if joint_type == "revolute":
        curve = part.driver_add("rotation_euler", 2)
        expression = "-opening * " + repr(math.pi / 180.0)
    else:
        curve = part.driver_add("location", 1)
        expression = repr(float(part.location.y)) + " - opening"
    driver = curve.driver
    driver.type = 'SCRIPTED'
    variable = driver.variables.new()
    variable.name = "opening"
    variable.type = 'SINGLE_PROP'
    variable.targets[0].id = part
    variable.targets[0].data_path = '["joint_opening"]'
    driver.expression = expression


def find_asset_root(obj):
    # Allow selection of any mesh or empty within a generated cabinet.
    while obj is not None:
        if obj.get("simready_asset_type") == "cabinet":
            return obj
        obj = obj.parent
    return None
