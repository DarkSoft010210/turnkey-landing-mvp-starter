"""Geometry and daylight helpers for the furniture studio."""

import random

import bpy
from mathutils import Vector


def color(code):
    vals = [int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x < 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in vals)


def mat(name, code, rough=0.62, metal=0, grain=0, glow=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    bs = nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color(code), 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    if glow:
        bs.inputs["Emission Color"].default_value = (*color(code), 1)
        bs.inputs["Emission Strength"].default_value = glow
    if grain:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 3.8
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.33
        bump.inputs["Distance"].default_value = 0.018
        m.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        m.node_tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return m


def add(name, data, at):
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = at
    return obj


def mesh(name, points, faces, material, smooth=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    shape = add(name, data, (0, 0, 0))
    return surface(shape, material, smooth=smooth)


def surface(shape, material, bevel=0, smooth=False):
    shape.data.materials.append(material)
    if smooth:
        for face in shape.data.polygons:
            face.use_smooth = True
    if bevel:
        edge = shape.modifiers.new("Round edges", "BEVEL")
        edge.width, edge.segments = bevel, 6 if bevel > 0.025 else 3
        shape.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return shape


def block(x, y, z, w, d, h, material, bevel=0.004, yaw=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z))
    shape = bpy.context.object
    shape.dimensions = (w, d, h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    shape.rotation_euler.z = yaw
    return surface(shape, material, bevel)


def tube(a, b, r, material, r2=None, bevel=0.002, n=48):
    a, b = Vector(a), Vector(b)
    axis = b - a
    bpy.ops.mesh.primitive_cone_add(
        vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=axis.length, location=(a + b) / 2
    )
    item = bpy.context.object
    item.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    return surface(item, material, bevel, smooth=True)


def post(x, y, z, r, h, material, r2=None, bevel=0.003, n=48):
    return tube((x, y, z), (x, y, z + h), r, material, r2, bevel, n)


def softbox(origin, target, size, height, power, tint):
    light = bpy.data.lights.new("Soft source", "AREA")
    light.shape = "RECTANGLE"
    light.size = size
    light.size_y = height
    light.energy = power
    light.color = color(tint)
    lamp = add("Daylight", light, origin)
    lamp.rotation_euler = (Vector(target) - lamp.location).to_track_quat("-Z", "Y").to_euler()


def setup(eye, aim, lens, bright=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(41)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.max_bounces = 6
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 91
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("Sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.82, 0.9, 1, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.79 * bright
    scene.world = world
    camera = add("Camera", bpy.data.cameras.new("Interior"), eye)
    camera.data.lens = lens
    camera.data.clip_start = 0.06
    camera.rotation_euler = (Vector(aim) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    sun = bpy.data.lights.new("Late morning", "SUN")
    sun.energy = 5.8 * bright
    sun.angle = 0.048
    sun.color = color("ffebce")
    obj = add("Late morning", sun, (-8, -4, 7))
    obj.rotation_euler = Vector((0.93, 0.74, -0.59)).to_track_quat("-Z", "Y").to_euler()
    softbox((-4.35, -1, 2.5), (0.1, 1.3, 1.4), 4.4, 3.4, 430 * bright, "e4ecff")
    softbox((0.9, -3.45, 3.1), (-0.1, 1.7, 0.74), 3.7, 3.6, 70 * bright, "ffecda")
    return scene
