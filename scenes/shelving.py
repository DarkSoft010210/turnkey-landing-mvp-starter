"""Original 4 × 3 shelving study. Render with Blender 5.3's bpy. No external textures."""

import argparse
import math
import random
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector
from stage import block, color, mat, mesh, post, setup, tube

OUT = Path(__file__).resolve().parents[1] / "docs" / "images"
CAMERAS = {
    "room": ((1.92, -4.18, 1.69), (0.03, 0.06, 0.92), 58),
    "detail": ((1.7, -1.99, 1.13), (0.441, -0.07, 0.666), 84),
    "side": ((-2.27, -3.72, 1.72), (-0.12, -0.03, 0.74), 58),
}
FINISHES = {"moss": "697056", "clay": "a05239", "chalk": "e1dbcb"}


def oak(axis, name, light="e8bd83", dark="af7d4a", scale=8):
    wood = mat(name, light, rough=0.46)
    tree = wood.node_tree
    nodes = tree.nodes
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    tree.links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    mapping.inputs["Scale"].default_value = axis
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 5
    noise.inputs["Roughness"].default_value = 0.58
    noise.inputs["Distortion"].default_value = 1.05
    tree.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.29
    ramp.color_ramp.elements[0].color = (*color(dark), 1)
    ramp.color_ramp.elements[1].position = 0.69
    ramp.color_ramp.elements[1].color = (*color(light), 1)
    tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    shader = nodes["Principled BSDF"]
    tree.links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.19
    bump.inputs["Distance"].default_value = 0.0007
    tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return wood


def vessel(x, y, z, profile, finish, n=80):
    vertices = []
    for r, h in profile:
        vertices.extend((x + cos(i * tau / n) * r, y + sin(i * tau / n) * r, z + h) for i in range(n))
    faces = []
    for step in range(len(profile) - 1):
        for i in range(n):
            j = (i + 1) % n
            a = step * n
            faces.append((a + i, a + j, a + n + j, a + n + i))
    obj = mesh("Wheel-thrown ceramic", vertices, faces, finish, smooth=True)
    mod = obj.modifiers.new("Smooth profile", "SUBSURF")
    mod.levels = mod.render_levels = 2


def picture(x, y, z, w, h, frame):
    cream = mat("Cotton paper", "f9eed1", grain=130)
    rust = mat("Ink, burnt umber", "b14725")
    black = mat("Ink, midnight", "283731")
    block(x, y, z, w, 0.038, h, frame, 0.004)
    block(x, y - 0.021, z, w - 0.034, 0.007, h - 0.034, cream, 0.001)
    for dx, dz, r, paint in [(-0.04, 0.187, 0.293, rust), (0.039, -0.068, 0.314, black)]:
        depth = y - (0.025 if paint == rust else 0.027)
        tube((x + dx * w, depth, z + dz * h), (x + dx * w, depth - 0.001, z + dz * h), r * w, paint, bevel=0, n=96)
    block(x - 0.03 * w, y - 0.029, z - 0.194 * h, 0.69 * w, 0.002, 0.25 * h, cream, 0)
    block(x + 0.07 * w, y - 0.032, z - 0.24 * h, 0.48 * w, 0.002, 0.129 * h, black, 0)
    for i in range(3):
        block(x - w * 0.23, y - 0.031, z - (0.378 + i * 0.013) * h, (0.2 - 0.024 * i) * w, 0.002, 0.002, black, 0)


def books(x, y, z, count, palette, upright=True):
    paper = mat("Page block", "eee0bd", grain=260)
    for i in range(count):
        w = random.uniform(0.019, 0.041)
        h = random.uniform(0.19, 0.295)
        d = random.uniform(0.137, 0.2)
        cover = palette[random.randrange(len(palette))]
        offset = y + random.uniform(-0.017, 0.019)
        if upright:
            block(x + w / 2, offset, z + h / 2, w, d, h, cover, 0.0024)
            block(x + w / 2, offset - 0.002, z + h, w - 0.004, d - 0.009, 0.001, paper, 0)
            for k in range(1 + i % 3):
                block(x + w / 2, offset - d / 2 - 0.0004, z + h * (0.78 - k * 0.035), w * 0.63, 0.001, 0.003, paper, 0)
            block(x + w / 2, offset - d / 2 - 0.0006, z + 0.026, w * 0.4, 0.001, 0.009, paper, 0)
            x += w + 0.002
        else:
            block(x, offset, z + w / 2, h, d, w, cover, 0.002)
            block(x, offset - 0.001, z + w / 2, h - 0.008, d + 0.002, w - 0.006, paper, 0.001)
            block(x, offset - d / 2 - 0.002, z + w / 2, h - 0.005, 0.004, w - 0.003, cover, 0.001)
            for k in range(3):
                block(x - h * 0.39 + k * 0.006, offset - d / 2 - 0.0043, z + w / 2, 0.002, 0.001, w * 0.68, paper, 0)
            x += random.uniform(-0.016, 0.023)
            z += w
    return z


def houseplant(x, y, z, scale, pot):
    profile = [
        (0.01, 0),
        (0.059, 0),
        (0.066, 0.001),
        (0.069, 0.01),
        (0.081, 0.126),
        (0.079, 0.136),
        (0.071, 0.136),
        (0.07, 0.11),
        (0.041, 0.11),
        (0.001, 0.11),
    ]
    vessel(x, y, z, [(r * scale, h * scale) for r, h in profile], pot)
    root = Vector((x, y, z + 0.112 * scale))
    greens = [mat("Foliage", c, rough=0.48) for c in ("425633", "566c39", "78914b", "576e30")]
    for i in range(17):
        angle = i * 2.39
        f = i / 17
        direction = Vector((cos(angle), sin(angle), 0))
        side = Vector((-sin(angle), cos(angle), 0))
        tip = root + (direction * (0.075 + 0.17 * f) + Vector((0, 0, 0.35 - 0.28 * f))) * scale
        begin = root.lerp(tip, 0.46)
        tube(root, begin, 0.0019 * scale, greens[0], bevel=0, n=8)
        vertices = []
        for j in range(15):
            t = j / 14
            center = begin.lerp(tip, t) + Vector((0, 0, 0.061 * scale * sin(t * math.pi)))
            breadth = side * (sin(t * math.pi) ** 0.92) * (0.033 + 0.017 * f) * scale
            vertices.extend(
                [center - breadth, center - Vector((0, 0, 0.006 * scale * sin(t * math.pi))), center + breadth]
            )
        quads = [(k, k + 1, k + 4, k + 3) for k in range(42) if k % 3 != 2]
        mesh("Leaf", vertices, quads, greens[i % 4], smooth=True)


def workshop(view, finish):
    scene = setup(*CAMERAS[view], bright=0.91)
    wood = oak((0.39, 7, 18), "Ash, across")
    vertical = oak((17, 6, 0.4), "Ash, upright")
    floor = oak((0.39, 9, 1), "Limed oak", "d5bc98", "a38160", 4.4)
    paint = mat("Lacquered face", FINISHES[finish], rough=0.51, grain=280)
    wall = mat("Plaster", "e2d9c9", grain=210)
    ink = mat("Ink", "292e28", grain=94)
    clay = mat("Terracotta", "b35838", grain=150)
    paper = mat("Ivory stoneware", "f2e7cb", grain=151)
    sand = mat("Warm gray", "ac9d84", grain=153)
    brass = mat("Brass", "c0a472", rough=0.32, metal=0.74)
    palette = [
        mat("Book cloth", c, grain=110)
        for c in ("ede0c7", "a8331b", "dc9637", "424f44", "e9e4d8", "233c51", "48481e", "f0e2d4")
    ]
    block(0, 0.45, 1.92, 12, 0.055, 3.98, wall, 0)
    block(0, 0.405, 0.035, 12, 0.035, 0.07, wall, 0.002)
    for i in range(24):
        block(0, 0.345 - i * 0.21, -0.019, 12, 0.209, 0.038, floor, 0.0007)
    for i in range(5):
        block(-3.2, -4 + i * 0.91, 2.1, 0.04, 0.079, 4.2, ink, 0)
    for i in range(6):
        block(-3.2, -1.98, 1.04 + i * 0.71, 0.04, 4.5, 0.068, ink, 0)
    block(0.43, -1.19, 0.007, 2.82, 1.36, 0.014, mat("Bouclé", "d8ceb6", grain=520), 0.006)
    for i in range(3):
        block(0.43, -0.561 - 0.018 * i, 0.015, 2.82, 0.004, 0.001, sand, 0)
    picture(-0.06, 0.377, 1.695, 0.603, 0.811, vertical)
    for x in (-0.736, 0.736):
        for y in (-0.068, 0.126):
            post(x, y, 0.004, 0.021, 0.1, vertical, r2=0.029, bevel=0.003)
    for level in range(4):
        block(0, 0.035, 0.11 + level * 0.36, 1.62, 0.34, 0.02, wood, 0.003)
    for row in range(3):
        for col in range(5):
            block(-0.8 + col * 0.4, 0.035, 0.29 + row * 0.36, 0.02, 0.339, 0.34, vertical, 0.002)
    for col, row in ((0, 0), (1, 0), (3, 1), (3, 0)):
        x, z = -0.6 + 0.4 * col, 0.29 + 0.36 * row
        block(x, 0.198, z, 0.377, 0.012, 0.336, wood, 0.001)
        block(x, -0.119, z, 0.374, 0.019, 0.334, paint, 0.004)
        tube((x + 0.132, -0.132, z + 0.094), (x + 0.132, -0.158, z + 0.094), 0.009, brass, r2=0.014)
        tube((x + 0.132, -0.158, z + 0.094), (x + 0.132, -0.164, z + 0.094), 0.018, wood)
    books(-0.754, 0.026, 0.48, 7, palette)
    books(0.067, 0.035, 0.12, 9, palette)
    books(0.447, 0.02, 0.84, 8, palette)
    books(-0.574, 0.012, 0.84, 3, palette, False)
    stack = books(0.177, 0.029, 0.48, 2, palette, False)
    vessel(
        0.176,
        0.038,
        stack,
        [
            (0.002, 0),
            (0.047, 0),
            (0.051, 0.014),
            (0.082, 0.023),
            (0.141, 0.091),
            (0.139, 0.1),
            (0.129, 0.084),
            (0.085, 0.044),
            (0.001, 0.017),
        ],
        ink,
    )
    vessel(
        -0.21,
        0.024,
        0.48,
        [
            (0.002, 0),
            (0.053, 0),
            (0.06, 0.01),
            (0.082, 0.075),
            (0.047, 0.11),
            (0.023, 0.122),
            (0.029, 0.169),
            (0.029, 0.186),
            (0.022, 0.186),
            (0.019, 0.153),
            (0.009, 0.02),
        ],
        clay,
    )
    houseplant(-0.22, 0.016, 0.84, 0.68, sand)
    houseplant(1.165, -0.095, 0, 2.35, clay)
    vessel(
        0.201,
        0.011,
        0.84,
        [
            (0.002, 0),
            (0.047, 0),
            (0.062, 0.001),
            (0.081, 0.051),
            (0.069, 0.12),
            (0.042, 0.171),
            (0.043, 0.226),
            (0.033, 0.234),
            (0.029, 0.232),
            (0.026, 0.16),
            (0.005, 0.07),
        ],
        paper,
    )
    books(0.43, 0.027, 1.2, 2, palette, False)
    lamp = mat("Vermilion enamel", "b33920", 0.26, 0.12)
    post(-0.552, 0.027, 1.2, 0.108, 0.019, lamp, bevel=0.008)
    post(-0.552, 0.027, 1.211, 0.058, 0.21, lamp, 0.033)
    shade = [(0.19 * cos(t * math.pi / 2), 0.14 * sin(t * math.pi / 2)) for t in (i / 20 for i in range(21))]
    vessel(-0.552, 0.027, 1.407, shade, lamp)
    post(-0.552, 0.027, 1.407, 0.184, 0.004, mat("Diffuser", "ffeed1", glow=1.5))
    post(-0.552, 0.027, 1.545, 0.01, 0.01, brass)
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--width", type=int, default=1500)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--view", choices=list(CAMERAS), default="room")
    parser.add_argument("--finish", choices=list(FINISHES), default="moss")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    scene = workshop(args.view, args.finish)
    scene.cycles.samples = args.samples
    scene.render.resolution_x = args.width
    scene.render.resolution_y = round(args.width * 0.88)
    scene.render.filepath = str((args.out / f"{args.view}-{args.finish}.webp").resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
