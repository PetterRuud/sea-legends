"""Renders our own things of the icons with people, with the models, materials and light of icons.py and without the shadow on the ground:
/Applications/Blender.app/Contents/MacOS/Blender -b -P art/icon_things.py -- game/data/icons [names]
The people come out of the player's own files while the game starts, see game/src/icon_people.gd."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from icons import *

PIXELS = 300  # as large as game/src/icon_people.gd puts an icon together


def rgb(c):
    return tuple((v / 255) ** 2.2 for v in c)


def painted(c, rough=0.35, coat=0.3):
    return paint(rgb(c), rough, 0, coat)


# Each gives back how to look at it, as in icons.py; or nothing if 1 unit is the width of the icon and it has its place there.

def thing_cannon():
    cannon()
    return 14, -0.16


def thing_sword():
    """Stands on its hilt, which is of blued steel as in the original's icon."""
    s = metal((0.86, 0.88, 0.92), (0.7, 0.72, 0.76), 0.30, 4, 0.02)
    b = metal((0.30, 0.55, 0.66), (0.12, 0.27, 0.36), 0.26, 4, 0.05)

    def make():
        blade(1.75, 0.21, s, 0, 0.04, 0.12)
        rod((0, 0, 0.12), (-0.42, 0, 0.12), 0.062, wood((0.03, 0.02, 0.02), (0.12, 0.07, 0.05)), 0.05)
        for i in range(1, 9):
            ring(0.061, 0.009, b, (-0.42 * i / 9, 0, 0.12), (0, pi / 2, 0))
        ball(0.105, b, (-0.5, 0, 0.12))
        lathe([(0.02, 0), (0.15, 0.01), (0.25, 0.07), (0.30, 0.17), (0.285, 0.17), (0.235, 0.085), (0.14, 0.035), (0.02, 0.025)], b, (0.07, 0, 0.12), (0, -pi / 2, 0))
        rod((-0.02, -0.40, 0.12), (-0.02, 0.40, 0.12), 0.036, b)
        for y in (-0.40, 0.40):
            ball(0.06, b, (-0.02, y, 0.12))
        tube([(-0.02 - 0.47 * i / 20, -0.31 * math.sin(pi * (0.35 + 0.65 * i / 20)), 0.12) for i in range(21)], 0.034, b)
    put(make, (0, 0, 0.6), (0, -pi / 2, 0))
    return 4, pi / 2 - 0.22


def thing_spyglass():
    """Lies along x, the eye at the right."""
    w, br = painted((206, 212, 240)), brass_()
    for x0, x1, r in ((-1.5, -0.35, 0.17), (-0.35, 0.5, 0.14), (0.5, 1.2, 0.11)):
        rod((x0, 0, 0.5), (x1, 0, 0.5), r, w)
        for x in (x0, x1 - 0.10):
            rod((x, 0, 0.5), (x + 0.10, 0, 0.5), r + 0.028, br)
    rod((-1.62, 0, 0.5), (-1.48, 0, 0.5), 0.215, br)
    rod((1.2, 0, 0.5), (1.32, 0, 0.5), 0.135, br)
    return 6, 0


def thing_sail():
    """The right part of the icon: a sail seen from the side of its edge, with a rope along it, and a coil that hangs at the left."""
    c, r = cloth(rgb((176, 222, 234)), rgb((132, 192, 212))), cloth(rgb((236, 216, 96)), rgb((150, 132, 40)))

    def left(v):
        return 0.64 - 0.13 * math.sin(pi * min(1, v * 1.02)) - 0.10 * (1 - v) ** 3 + 0.02 * v

    def cord(n, at):
        tube([at(i / n) for i in range(n + 1)], 0.0165, r, 10)
    sheet(lambda u, v: (left(v) + (1.12 - left(v)) * u, 0.12 - 0.16 * math.sin(pi * u * 0.9) * math.sin(pi * (0.12 + 0.8 * v)) - 0.02 * math.sin(u * 17 + v * 3), 1.03 - 0.97 * v), c, 60, 60, 0.006)
    tube([(left(v / 30) - 0.004, 0.10, 1.03 - 0.97 * v / 30) for v in range(31)], 0.011, c)
    cord(24, lambda t: (0.60 + 0.33 * t, -0.09 - 0.02 * math.sin(pi * t), 1.03 - 0.50 * t - 0.06 * math.sin(pi * t)))
    cord(10, lambda t: (0.93 + 0.11 * t, -0.10, 0.53 + 0.20 * t * t))
    cord(16, lambda t: (0.79 + 0.22 * t, -0.10, 1.03 - 0.15 * math.sin(pi * t * 0.55) - 0.12 * t))
    cord(20, lambda t: (0.02 + 0.19 * t, -0.05, 0.99 - 0.16 * math.sin(pi * t)))
    cord(20, lambda t: (-0.02 + 0.17 * t, -0.06, 0.92 - 0.09 * math.sin(pi * t) + 0.1 * t))
    box((0.42, 0.3, 0.035), (0.82, 0.1, 0.045), wood(*OAK), 0.006)


def thing_bars():
    i = metal((0.34, 0.34, 0.36), (0.11, 0.11, 0.12), 0.42, 9, 0.35)
    for x in (0.215, 0.70):
        box((0.088, 0.088, 1.1), (x, 0.03, 0.5), i, 0.012)
    for z in (0.745, 0.27):
        box((1.1, 0.078, 0.088), (0.5, -0.03, z), i, 0.012)
        for x in (0.215, 0.70):
            box((0.135, 0.10, 0.135), (x, -0.04, z), i, 0.018)
            lathe([(0.034, 0), (0.027, 0.02), (0, 0.03)], i, (x, -0.09, z), (pi / 2, 0, 0), 24)


def thing_computer():
    """One of 1996: a screen with a tube and the case beside it."""
    g, d = painted((214, 210, 200), 0.5, 0.1), painted((60, 62, 66), 0.5, 0.1)

    def glow(x, y):
        k = max(0, 1 - ((x - 0.35) ** 2 + (y - 0.6) ** 2) * 2.2)
        s = 0.5 + 0.5 * math.sin(x * 9 + math.sin(y * 7) * 1.4)
        return 0.03 + 0.25 * k * s, 0.10 + 0.42 * k * s, 0.55 + 0.45 * k
    m = picture(64, 48, glow, 0.15)
    n, e = m.node_tree.nodes, m.node_tree.nodes["Principled BSDF"]
    m.node_tree.links.new([t for t in n if t.type == "TEX_IMAGE"][0].outputs[0], e.inputs["Emission Color"])
    e.inputs["Emission Strength"].default_value = 0.8
    box((1.2, 0.16, 1.0), (0, 0, 0.72), g, 0.05)
    box((1.0, 0.7, 0.84), (0, 0.42, 0.72), g, 0.12)
    box((0.7, 0.6, 0.1), (0, 0.25, 0.1), g, 0.04)
    box((0.34, 0.34, 0.16), (0, 0.25, 0.2), g, 0.03)
    box((1.0, 0.02, 0.78), (0, -0.075, 0.755), d, 0.03)
    o = mesh("screen", [(-0.45, -0.095, 0.40), (0.45, -0.095, 0.40), (0.45, -0.095, 1.11), (-0.45, -0.095, 1.11)], [(0, 1, 2, 3)])
    uv = o.data.uv_layers.new()
    for l in o.data.loops:
        v = o.data.vertices[l.vertex_index].co
        uv.data[l.index].uv = ((v.x + 0.45) / 0.9, (v.z - 0.40) / 0.71)
    o.data.materials.append(m)
    box((0.05, 0.03, 0.03), (0.46, -0.09, 0.27), painted((90, 230, 90)), 0.005)
    box((0.42, 1.0, 1.22), (0.98, 0.25, 0.63), g, 0.03)
    for z in (1.08, 0.94):
        box((0.32, 0.02, 0.09), (0.98, -0.255, z), painted((190, 186, 176)), 0.008)
    for k in range(5):
        box((0.3, 0.02, 0.02), (0.98, -0.255, 0.2 + k * 0.05), d, 0.003)
    box((0.06, 0.03, 0.06), (1.09, -0.26, 0.72), painted((190, 186, 176)), 0.01)
    return 7, 0.22


for name in ARGS[1:] or "cannon sword spyglass sail bars computer".split():
    clear()
    view, to = globals()["thing_" + name](), f"{ARGS[0]}/{name}.webp"
    bpy.context.view_layer.update()
    if view:
        fit(*view, to, pixels=PIXELS, ground=False)
    else:
        scene((0.5, 0, 0.5), 5, 0, 0, 1.0, to, 0.45, pixels=PIXELS, ground=False)
