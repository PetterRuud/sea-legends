"""Renders the menu icons: /Applications/Blender.app/Contents/MacOS/Blender -b -P art/icons.py -- <folder for the pictures> [names]"""
import bpy, bmesh, math, os, pathlib, random, sys
from mathutils import Vector

FONT = pathlib.Path(__file__).resolve().parent / "fell_english.ttf"
DRAFT = "DRAFT" in os.environ  # quick and noisy
ARGS = sys.argv[sys.argv.index("--") + 1:]
pi = math.pi


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(4)


def material(name, build):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    build(n, l, n["Principled BSDF"])
    return m


def ramp(n, colours):
    r = n.new("ShaderNodeValToRGB")
    while len(r.color_ramp.elements) < len(colours):
        r.color_ramp.elements.new(0.5)
    for e, (at, c) in zip(r.color_ramp.elements, colours):
        e.position, e.color = at, (*c, 1)
    return r


def noise(n, l, scale, stretch=(1, 1, 1), detail=8):
    t, m, x = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"), n.new("ShaderNodeTexNoise")
    m.inputs["Scale"].default_value = stretch
    x.inputs["Scale"].default_value, x.inputs["Detail"].default_value = scale, detail
    l.new(t.outputs["Object"], m.inputs[0])
    l.new(m.outputs[0], x.inputs["Vector"])
    return x


def bump(n, l, source, to, strength):
    b = n.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = 0.05
    l.new(source, b.inputs["Height"])
    l.new(b.outputs[0], to.inputs["Normal"])


def wood(dark, light, stretch=(1, 9, 9), rough=0.55):
    def build(n, l, p):
        x = noise(n, l, 2.2, stretch)
        r = ramp(n, [(0.3, dark), (0.52, tuple((a + b) / 2 for a, b in zip(dark, light))), (0.72, light)])
        l.new(x.outputs[0], r.inputs[0])
        l.new(r.outputs[0], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = rough
        bump(n, l, x.outputs[0], p, 0.5)
    return material("wood", build)


def metal(colour, dark, rough=0.35, scale=5, spots=0.4):
    def build(n, l, p):
        x = noise(n, l, scale)
        r = ramp(n, [(0.35, dark), (0.6, colour)])
        l.new(x.outputs[0], r.inputs[0])
        l.new(r.outputs[0], p.inputs["Base Color"])
        p.inputs["Metallic"].default_value = 1
        p.inputs["Roughness"].default_value = rough
        bump(n, l, x.outputs[0], p, spots)
    return material("metal", build)


def cloth(light, dark):
    def build(n, l, p):
        x = noise(n, l, 3)
        r = ramp(n, [(0.3, dark), (0.65, light)])
        l.new(x.outputs[0], r.inputs[0])
        l.new(r.outputs[0], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = 0.9
        bump(n, l, x.outputs[0], p, 0.3)
    return material("cloth", build)


def finish(o, mat, bevel=0.0, smooth=True):
    o.data.materials.append(mat)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
    if smooth:
        for f in o.data.polygons:
            f.use_smooth = True
        w = o.modifiers.new("n", "WEIGHTED_NORMAL")
        w.keep_sharp = True
    return o


def mesh(name, verts, faces):
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.validate()
    b = bmesh.new()
    b.from_mesh(d)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(d)
    b.free()
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    return o


def box(size, at, mat, bevel=0.03, turn=(0, 0, 0)):
    x, y, z = (s / 2 for s in size)
    v = [(i * x, j * y, k * z) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    o = mesh("box", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o.location, o.rotation_euler = at, turn
    return finish(o, mat, bevel, bevel > 0)


def lathe(profile, mat, at=(0, 0, 0), turn=(0, 0, 0), steps=96):
    """Turns a line of (radius, height) around z."""
    v, f, k = [], [], len(profile)
    for i in range(steps):
        a = 2 * pi * i / steps
        v += [(r * math.cos(a), r * math.sin(a), z) for r, z in profile]
        j = (i + 1) % steps
        f += [(i * k + q, j * k + q, j * k + q + 1, i * k + q + 1) for q in range(k - 1)]
    o = mesh("lathe", v, f)
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()
    o.location, o.rotation_euler = at, turn
    o = finish(o, mat)
    o.modifiers.clear()
    o.data.set_sharp_from_angle(angle=math.radians(35))
    return o


def rod(a, b, r, mat, r2=None):
    a, b = Vector(a), Vector(b)
    o = lathe([(0, 0), (r, 0), (r2 if r2 is not None else r, (b - a).length), (0, (b - a).length)], mat, steps=16)
    o.location = a
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    return o


def scene(target, distance, height, turn, size, out, far=1, pixels=512, ground=True):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = 24 if DRAFT else 128, True
    s.render.film_transparent = True
    s.cycles.film_transparent_glass = True
    s.render.resolution_x = s.render.resolution_y = 256 if DRAFT else pixels
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - High Contrast"
    s.view_settings.exposure = 0.05
    t = Vector(target)
    c = bpy.data.cameras.new("c")
    c.type, c.ortho_scale = "ORTHO", size
    o = bpy.data.objects.new("c", c)
    o.location = t + Vector((distance * math.sin(turn), -distance * math.cos(turn), height))
    o.rotation_euler = (t - o.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(o)
    s.camera = o
    for at, power, colour, wide in [((-4, -4, 7), 900, (1, 0.86, 0.66), 2.5), ((5, -3, 3), 160, (0.6, 0.75, 1), 4), ((2, 5, 5), 500, (1, 0.8, 0.55), 2)]:
        d = bpy.data.lights.new("l", "AREA")
        d.energy, d.color, d.size = power * far * far, colour, wide * far
        l = bpy.data.objects.new("l", d)
        l.location = t + Vector(at) * far
        l.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
        bpy.context.collection.objects.link(l)
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.25, 0.18, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    s.world = w
    # Only its shadow is seen.
    g = mesh("g", [(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [(0, 1, 2, 3)])
    g.is_shadow_catcher = True
    g.hide_render = not ground
    if out.endswith(".webp"):
        s.render.image_settings.file_format, s.render.image_settings.color_mode, s.render.image_settings.quality = "WEBP", "RGBA", 92
    s.render.filepath = out
    bpy.ops.render.render(write_still=True)


OAK = ((0.045, 0.018, 0.007), (0.27, 0.125, 0.048))
IRON = ((0.13, 0.13, 0.14), (0.03, 0.028, 0.028))


COIN = [(0, 0), (0.5, 0), (0.52, 0.02), (0.52, 0.09), (0.5, 0.11), (0.43, 0.11), (0.41, 0.085), (0.24, 0.085), (0.22, 0.1), (0.1, 0.105), (0, 0.105)]


def gold_():
    return metal((0.95, 0.56, 0.1), (0.6, 0.29, 0.04), 0.3, 3, 0.06)


def money():
    rim, gold = COIN, gold_()
    for x, y, n in [(0.32, 0.15, 7), (-0.62, -0.1, 3)]:
        for i in range(n):
            lathe(rim, gold, (x + random.uniform(-.05, .05), y + random.uniform(-.05, .05), i * 0.112), (random.uniform(-.02, .02), 0, random.random()))
    lathe(rim, gold, (-0.42, -0.95, 0), (0, 0, 0))
    lathe(rim, gold, (0.42, -0.62, 0.42), (1.05, 0, 0.25))
    return (-0.12, -0.2, 0.33), 6, 3.8, 0.1, 2.6


def bag():
    oak, iron = wood(*OAK), metal(*IRON, 0.42, 6, 0.6)
    brass = metal((0.85, 0.5, 0.15), (0.35, 0.16, 0.04), 0.3)
    for i in range(3):
        for y in (-0.58, 0.58):
            box((1.9, 0.08, 0.262), (0, y, 0.14 + i * 0.267), oak, 0.018)
        for x in (-0.93, 0.93):
            box((0.08, 1.12, 0.262), (x, 0, 0.14 + i * 0.267), wood(*OAK, (9, 1, 9)), 0.018)
    n = 9
    for i in range(n):  # the planks of the lid
        a = pi * (i + 0.5) / n
        box((1.9, 0.225, 0.07), (0, -0.6 * math.cos(a), 0.83 + 0.5 * math.sin(a)), oak, 0.015, (math.atan2(0.5 * math.cos(a), 0.6 * math.sin(a)) , 0, 0))
    for x in (-0.9, 0.9):
        v = [(x + d, -0.58 * math.cos(pi * i / 24), 0.83 + 0.48 * math.sin(pi * i / 24)) for d in (-0.03, 0.03) for i in range(25)]
        finish(mesh("end", v, [tuple(range(25)), tuple(range(25, 50))] + [(i, i + 1, i + 26, i + 25) for i in range(24)]), oak, 0, False)
    for x in (-0.62, 0.62):  # iron bands
        w, v, f = 0.1, [], []
        line = [(-0.65, 0)] + [(-0.655 * math.cos(pi * i / 32), 0.83 + 0.555 * math.sin(pi * i / 32)) for i in range(33)] + [(0.65, 0)]
        for y, z in line:
            v += [(x - w, y, z), (x + w, y, z)]
        f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)]
        o = finish(mesh("band", v, f), iron)
        o.modifiers.clear()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.04
        for z in (0.12, 0.4, 0.7):
            lathe([(0.045, 0), (0.035, 0.03), (0, 0.045)], iron, (x, -0.67, z), (pi / 2, 0, 0), 20)
        for i in (6, 11, 16):
            a = pi * i / 32
            lathe([(0.045, 0), (0.035, 0.03), (0, 0.045)], iron, (x, -0.67 * math.cos(a), 0.83 + 0.57 * math.sin(a)), (pi / 2 - a, 0, 0), 20)
    box((1.98, 1.27, 0.05), (0, 0, 0.83), iron, 0.012)
    box((0.36, 0.07, 0.42), (0, -0.66, 0.74), brass, 0.03)
    lathe([(0.05, 0), (0.05, 0.02), (0, 0.02)], metal((0.01, 0.01, 0.01), (0, 0, 0), 0.8), (0, -0.69, 0.76), (pi / 2, 0, 0), 24)
    box((0.035, 0.02, 0.11), (0, -0.7, 0.7), metal((0.01, 0.01, 0.01), (0, 0, 0), 0.8), 0)
    return (0, 0, 0.62), 6, 3.1, 0.5, 2.75


def cannon():
    iron = metal((0.2, 0.2, 0.215), (0.06, 0.055, 0.055), 0.36, 5, 0.45)
    oak = wood(*OAK)
    p = [(0, -1.28), (0.09, -1.27), (0.12, -1.2), (0.09, -1.12), (0.07, -1.08), (0.2, -1.04), (0.36, -1.0), (0.4, -0.96), (0.4, -0.88), (0.36, -0.86), (0.345, -0.4), (0.37, -0.39), (0.37, -0.31), (0.335, -0.3), (0.3, 0.2), (0.325, 0.21), (0.325, 0.28), (0.285, 0.29), (0.235, 1.1), (0.26, 1.12), (0.27, 1.18), (0.31, 1.3), (0.31, 1.36), (0.28, 1.38), (0.15, 1.38), (0.14, 1.36), (0.14, 0.7), (0, 0.7)]
    lathe(p, iron, (-0.05, 0, 0.93), (0, pi / 2 - 0.07, 0))
    rod((0.02, -0.5, 0.9), (0.02, 0.5, 0.9), 0.095, iron)
    for y in (-0.36, 0.36):  # the stepped cheeks
        line = [(-1.05, 0.24), (0.72, 0.24), (0.72, 0.82), (0.14, 0.86), (-0.1, 0.86), (-0.32, 0.74), (-0.32, 0.64), (-0.6, 0.64), (-0.6, 0.52), (-0.86, 0.52), (-0.86, 0.4), (-1.05, 0.4)]
        k = len(line)
        v = [(x, y + d, z) for d in (-0.07, 0.07) for x, z in line]
        finish(mesh("cheek", v, [tuple(range(k)), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)]), oak, 0.02, False)
        box((0.36, 0.17, 0.05), (0.02, y, 1.0), iron, 0.015)
    box((1.6, 0.62, 0.1), (-0.15, 0, 0.3), oak)
    for x in (-0.72, 0.42):
        rod((x, -0.62, 0.21), (x, 0.62, 0.21), 0.07, oak)
        for y in (-0.53, 0.53):
            lathe([(0, -0.07), (0.19, -0.07), (0.215, -0.05), (0.215, 0.05), (0.19, 0.07), (0, 0.07)], wood(*OAK, (5, 5, 5)), (x, y, 0.215), (pi / 2, 0, 0), 48)
            lathe([(0.06, 0), (0.06, 0.05), (0, 0.06)], iron, (x, y + (0.07 if y > 0 else -0.07), 0.215), (-pi / 2 if y > 0 else pi / 2, 0, 0), 24)
    return (0.02, 0, 0.6), 6, 2.6, -0.42, 2.85


def barrel(place=(0, 0, 0)):
    oak, hoop = wood(*OAK, (9, 9, 1)), metal((0.3, 0.31, 0.33), (0.1, 0.085, 0.07), 0.36)
    at = lambda z: 0.5 + 0.13 * (1 - ((z - 0.75) / 0.75) ** 2)
    n = 18
    for i in range(n):  # staves
        v, f = [], []
        a0, a1 = 2 * pi * (i + 0.02) / n, 2 * pi * (i + 0.98) / n
        for k in range(17):
            z = 1.5 * k / 16
            r = at(z)
            v += [(q * math.cos(a), q * math.sin(a), z) for a, q in ((a0, r - 0.012), ((a0 + a1) / 2, r + 0.006), (a1, r - 0.012), (a1, r - 0.07), (a0, r - 0.07))]
        for k in range(16):
            f += [(5 * k + q, 5 * k + (q + 1) % 5, 5 * k + 5 + (q + 1) % 5, 5 * k + 5 + q) for q in range(5)]
        o = finish(mesh("stave", v, f + [(0, 1, 2, 3, 4), (80, 81, 82, 83, 84)]), oak, 0.006, False)
        o.location = place
    lathe([(0, 1.4), (0.47, 1.4), (0.47, 1.36)], wood(*OAK), place)
    for z in (0.1, 0.42, 1.08, 1.4):
        lathe([(at(z - 0.05), z - 0.05), (at(z - 0.05) + 0.022, z - 0.05), (at(z + 0.05) + 0.022, z + 0.05), (at(z + 0.05), z + 0.05)], hoop, place)


def bottle(where):
    def green(n_, l, p):
        p.inputs["Base Color"].default_value = (0.012, 0.075, 0.02, 1)
        p.inputs["Roughness"].default_value = 0.07
        p.inputs["Transmission Weight"].default_value = 0.35
        p.inputs["Coat Weight"].default_value = 0.6
    glass = material("glass", green)
    lathe([(0, 0.02), (0.27, 0), (0.31, 0.04), (0.315, 0.62), (0.29, 0.75), (0.15, 0.92), (0.1, 1.02), (0.095, 1.27), (0.12, 1.28), (0.12, 1.33), (0.09, 1.35), (0, 1.35)], glass, where)
    lathe([(0.085, 1.33), (0.095, 1.46), (0.08, 1.47), (0, 1.47)], wood((0.25, 0.13, 0.06), (0.6, 0.4, 0.22), (6, 6, 6)), where)
    lathe([(0.3165, 0.2), (0.319, 0.2), (0.319, 0.52), (0.3165, 0.52)], cloth((0.8, 0.64, 0.38), (0.5, 0.35, 0.17)), where)


def wine():
    barrel((0.42, 0.2, 0))
    bottle((-0.58, -0.42, 0))
    return (0, 0, 0.7), 6, 2.4, 0.0, 2.4


def map():
    def paper(n, l, p):
        x, y = noise(n, l, 1.6, detail=10), noise(n, l, 5, detail=10)
        r = ramp(n, [(0.32, (0.2, 0.085, 0.025)), (0.5, (0.46, 0.25, 0.09)), (0.68, (0.64, 0.41, 0.18))])
        l.new(x.outputs[0], r.inputs[0])
        # Islands, with a dark coast.
        t = ramp(n, [(0.545, (1, 1, 1)), (0.56, (0.16, 0.09, 0.04)), (0.585, (0.62, 0.58, 0.32))])
        z = noise(n, l, 1.15, detail=6)
        l.new(z.outputs[0], t.inputs[0])
        m = n.new("ShaderNodeMix")
        m.data_type, m.blend_type = "RGBA", "MULTIPLY"
        m.inputs["Factor"].default_value = 0.85
        l.new(r.outputs[0], m.inputs[6])
        l.new(t.outputs[0], m.inputs[7])
        l.new(m.outputs[2], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = 0.85
        bump(n, l, y.outputs[0], p, 0.35)
    skin = material("paper", paper)
    N, v = 120, []
    height = lambda x, y: 0.03 + 0.05 * math.sin(x * 2.6 + 0.5) * math.cos(y * 2.1) + 0.34 * max(0, abs(x) - 0.72) ** 1.3 + 0.05 * math.exp(-(x / 0.05) ** 2) + 0.04 * math.exp(-(y / 0.05) ** 2) + 0.06
    rag = lambda q, s: 0.028 * math.sin(q * 0.21 + s) + 0.016 * math.sin(q * 0.53 + 2 * s) + 0.008 * math.sin(q * 1.3 + 3 * s) - sum(d * math.exp(-((q - c) / 1.1) ** 2) for c, d in ((9 + s % 13, 0.09), (38 + s % 11, 0.13)))
    for j in range(N + 1):
        for i in range(N + 1):
            a, b = 2 * i / N - 1, 2 * j / N - 1
            x = a * (1.12 + abs(a) ** 6 * rag(60 * j / N, 10 if a < 0 else 95))
            y = b * (0.94 + abs(b) ** 6 * rag(60 * i / N, 173 if b < 0 else 250))
            v.append((x, y, height(x, y)))
    o = finish(mesh("map", v, [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)]), skin)
    o.modifiers.clear()
    o.modifiers.new("s", "SOLIDIFY").thickness = 0.012
    red, ink = cloth((0.3, 0.012, 0.008), (0.16, 0.006, 0.005)), cloth((0.09, 0.04, 0.02), (0.05, 0.02, 0.01))
    route = [(-0.75 + 1.15 * k / 9, -0.35 + 0.28 * math.sin(k * 0.62) + 0.055 * k) for k in range(10)]
    lift = lambda x, y: (x, y, height(x, y) + 0.012)
    for (a, b), (c, d) in zip(route, route[1:]):
        rod(lift(a, b), lift(a + (c - a) * 0.6, b + (d - b) * 0.6), 0.02, red)
    for s in (-1, 1):
        rod(lift(0.42, 0.3 - 0.13 * s), lift(0.68, 0.3 + 0.13 * s), 0.032, red)
    for k in range(8):  # compass
        a, r = k * pi / 4, 0.24 if k % 2 == 0 else 0.13
        rod(lift(0.62, -0.5), lift(0.62 + r * math.cos(a), -0.5 + r * math.sin(a)), 0.024, ink, 0.002)
    return (0, 0, 0.1), 3.2, 6, 0.12, 2.7


def ship():
    hull, pale = wood((0.05, 0.02, 0.008), (0.25, 0.115, 0.045)), wood((0.2, 0.09, 0.025), (0.42, 0.22, 0.07))
    sail, line = cloth((0.86, 0.78, 0.62), (0.6, 0.5, 0.36)), wood((0.03, 0.013, 0.006), (0.09, 0.04, 0.018))
    # The hull: ribs from stern to bow, each from the keel to the rail.
    S, R = 40, 12
    def rib(t):
        half = 0.27 * (1 - max(0, (t - 0.45) / 0.55) ** 2.4) * (0.72 + 0.28 * min(1, t / 0.3))
        top = 0.5 + 0.2 * (1 - t) ** 3 + 0.12 * t ** 4 + (0.13 if t < 0.24 else 0) + (0.05 if t > 0.84 else 0)
        keel = 0.02 + 0.1 * max(0, (t - 0.8) / 0.2) ** 2
        return half, top, keel
    v, f = [], []
    for s in range(S + 1):
        t = s / S
        half, top, keel = rib(t)
        for side in (-1, 1):
            for r in range(R + 1):
                h = r / R
                v.append((-1 + 1.95 * t + 0.12 * h * t ** 3, side * half * min(1, (h * 1.9) ** 0.55) * (1 - 0.16 * max(0, h - 0.5)), keel + (top - keel) * h))
    k = 2 * (R + 1)
    for s in range(S):
        for q in (0, R + 1):
            f += [(s * k + q + r, s * k + q + r + 1, (s + 1) * k + q + r + 1, (s + 1) * k + q + r) for r in range(R)]
        f.append((s * k + R - 2, s * k + 2 * R - 1, (s + 1) * k + 2 * R - 1, (s + 1) * k + R - 2))  # deck
    f.append(tuple(range(R + 1)) + tuple(range(2 * R + 1, R, -1)))
    o = finish(mesh("hull", v, f), hull)
    o.modifiers.clear()
    o.data.set_sharp_from_angle(angle=math.radians(40))
    for h, thick in ((0.62, 0.028), (0.97, 0.022)):  # wales
        for side in (-1, 1):
            old = None
            for s in range(S + 1):
                t = s / S
                half, top, keel = rib(t)
                p = (-1 + 1.95 * t + 0.12 * h * t ** 3, side * (half * min(1, (h * 1.9) ** 0.55) * (1 - 0.16 * max(0, h - 0.5)) + 0.004), keel + (top - keel) * h)
                if old and abs(old[2] - p[2]) < 0.08:
                    rod(old, p, thick, pale)
                old = p
    black = metal((0.01, 0.01, 0.01), (0, 0, 0), 0.7)
    for i in range(8):
        t = 0.17 + 0.085 * i
        box((0.055, 0.03, 0.05), (-1 + 1.95 * t, -rib(t)[0] * 0.97, 0.265 + 0.03 * (1 - t)), black, 0)

    def sheet(x, z0, z1, w0, w1, belly):
        n, v = 14, []
        for j in range(n + 1):
            for i in range(n + 1):
                a, b = 2 * i / n - 1, j / n
                w = w0 + (w1 - w0) * b
                v.append((x + belly * (1 - a * a * 0.8) * math.sin(pi * (0.12 + 0.76 * b)), a * w, z0 + (z1 - z0) * b + 0.05 * (1 - b) * (1 - a * a)))
        o = finish(mesh("sail", v, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]), sail)
        o.modifiers.clear()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.008
        rod((x, -w1 - 0.04, z1), (x, w1 + 0.04, z1), 0.016, line)

    for x, top, wide, parts in ((-0.66, 1.55, 0.36, ((0.78, 1.12), (1.16, 1.46))), (-0.06, 1.98, 0.5, ((0.72, 1.16), (1.2, 1.58), (1.62, 1.86))), (0.5, 1.74, 0.43, ((0.74, 1.12), (1.16, 1.46), (1.49, 1.66)))):
        rod((x, 0, 0.3), (x, 0, top), 0.03, line, 0.012)
        for i, (a, b) in enumerate(parts):
            sheet(x + 0.02, a, b, wide * (1 - 0.2 * i), wide * (0.86 - 0.2 * i), 0.15 - 0.03 * i)
        for side in (-1, 1):
            for d in (-0.12, 0.0, 0.1):
                rod((x + d - 0.05, side * 0.24, 0.56), (x, 0, top * 0.8), 0.006, line)
    rod((0.85, 0, 0.6), (1.42, 0, 0.88), 0.024, line, 0.01)
    for (a, b, c) in (((0.62, 0, 1.5), (1.34, 0, 0.87), (0.78, 0.03, 0.8)), ((0.6, 0, 1.2), (1.1, 0, 0.76), (0.7, 0.03, 0.72))):
        o = finish(mesh("jib", [a, b, c, tuple((p + q + r) / 3 + (0.07 if i == 1 else 0) for i, (p, q, r) in enumerate(zip(a, b, c)))], [(0, 1, 3), (1, 2, 3), (2, 0, 3)]), sail)
        o.modifiers.clear()
        o.modifiers.new("s", "SOLIDIFY").thickness = 0.006
    rod((0.5, 0, 1.7), (1.4, 0, 0.87), 0.006, line)
    rod((-0.06, 0, 1.94), (0.5, 0, 1.5), 0.006, line)
    finish(mesh("flag", [(-0.06, 0, 1.98), (-0.06, 0, 1.87), (-0.3, 0.03, 1.9), (-0.3, 0.03, 1.97)], [(0, 1, 2, 3)]), cloth((0.6, 0.04, 0.03), (0.4, 0.02, 0.02)), 0, False)
    return (0.16, 0, 0.98), 6, 1.5, 0.55, 2.6


# ---- The other icons. They return only how high and from which side they are looked at. ----

def paint(colour, rough=0.5, metallic=0.0, coat=0.0, alpha=1.0, spots=0.0, grain=6):
    def build(n, l, p):
        x = noise(n, l, grain)
        r = ramp(n, [(0.3, tuple(c * 0.6 for c in colour)), (0.65, colour)])
        l.new(x.outputs[0], r.inputs[0])
        l.new(r.outputs[0], p.inputs["Base Color"])
        p.inputs["Roughness"].default_value = rough
        p.inputs["Metallic"].default_value = metallic
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Alpha"].default_value = alpha
        if spots:
            bump(n, l, x.outputs[0], p, spots)
    return material("paint", build)


def steel():
    return metal((0.62, 0.64, 0.68), (0.36, 0.37, 0.4), 0.24, 4, 0.05)


def brass_():
    return metal((0.85, 0.5, 0.15), (0.45, 0.22, 0.05), 0.28, 4, 0.08)


def picture(w, h, colour, rough=0.8):
    """A material from a function of (x, y), both from 0 to 1, that gives (r, g, b) or (r, g, b, a) as seen on a screen."""
    im = bpy.data.images.new("p", w, h, alpha=True)
    px = []
    for j in range(h):
        for i in range(w):
            c = colour((i + 0.5) / w, (j + 0.5) / h)
            px += [*c[:3], c[3] if len(c) > 3 else 1]
    im.pixels = px

    def build(n, l, p):
        t = n.new("ShaderNodeTexImage")
        t.image = im
        x = noise(n, l, 4)
        r = ramp(n, [(0.3, (0.7, 0.66, 0.6)), (0.6, (1, 1, 1))])
        m = n.new("ShaderNodeMix")
        m.data_type, m.blend_type = "RGBA", "MULTIPLY"
        m.inputs["Factor"].default_value = 0.7
        l.new(x.outputs[0], r.inputs[0])
        l.new(t.outputs[0], m.inputs[6])
        l.new(r.outputs[0], m.inputs[7])
        l.new(m.outputs[2], p.inputs["Base Color"])
        l.new(t.outputs[1], p.inputs["Alpha"])
        p.inputs["Roughness"].default_value = rough
    return material("picture", build)


def put(build, at=(0, 0, 0), turn=(0, 0, 0), size=1.0):
    """Moves everything that build() makes."""
    old = set(bpy.data.objects)
    build()
    e = bpy.data.objects.new("group", None)
    bpy.context.collection.objects.link(e)
    for o in set(bpy.data.objects) - old - {e}:
        if o.parent is None:
            o.parent = e
    e.location, e.rotation_euler, e.scale = at, turn, (size,) * 3


def ball(r, mat, at=(0, 0, 0), stretch=(1, 1, 1), turn=(0, 0, 0)):
    o = lathe([(r * math.sin(pi * i / 24), -r * math.cos(pi * i / 24)) for i in range(25)], mat, at, turn, 40)
    o.scale = stretch
    return o


def tube(points, radius, mat, steps=14, closed=False):
    """A round bar through the points; the radius is a number or a function of 0..1."""
    q = [Vector(p) for p in points]
    k = len(q)
    v, f, up = [], [], None
    for i, p in enumerate(q):
        a = q[(i + 1) % k] if closed or i < k - 1 else q[i]
        b = q[i - 1] if closed or i else q[i]
        d = (a - b).normalized()
        if up is None:
            up = d.orthogonal().normalized()
        up = (up - d * up.dot(d)).normalized()
        side = d.cross(up)
        r = radius(i / (k - 1)) if callable(radius) else radius
        v += [p + (up * math.cos(2 * pi * j / steps) + side * math.sin(2 * pi * j / steps)) * r for j in range(steps)]
    for i in range(k if closed else k - 1):
        for j in range(steps):
            n = (j + 1) % steps
            c = (i + 1) % k
            f.append((i * steps + j, i * steps + n, c * steps + n, c * steps + j))
    if not closed:
        f += [tuple(range(steps)), tuple(range((k - 1) * steps, k * steps))]
    o = finish(mesh("tube", v, f), mat)
    o.modifiers.clear()
    o.data.set_sharp_from_angle(angle=math.radians(60))
    return o


def ring(r, thick, mat, at=(0, 0, 0), turn=(0, 0, 0), stretch=(1, 1, 1)):
    o = tube([(r * math.cos(2 * pi * i / 64), r * math.sin(2 * pi * i / 64), 0) for i in range(64)], thick, mat, closed=True)
    o.location, o.rotation_euler, o.scale = at, turn, stretch
    return o


def rope(a, b, r, mat, twist=9):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    u = d.orthogonal().normalized()
    w = d.cross(u)
    n = 90
    for k in range(3):
        pts = []
        for i in range(n + 1):
            t = 2 * pi * (twist * i / n + k / 3)
            pts.append(a + (b - a) * i / n + (u * math.cos(t) + w * math.sin(t)) * r * 0.5)
        tube(pts, r * 0.55, mat, 10)


def slab(line, thick, mat, at=(0, 0, 0), turn=(0, 0, 0), bevel=0.02):
    """The outline (x, y), lying, with its middle at z = 0."""
    k = len(line)
    v = [(x, y, z) for z in (-thick / 2, thick / 2) for x, y in line]
    o = mesh("slab", v, [tuple(range(k)), tuple(range(k, 2 * k))] + [(i, (i + 1) % k, (i + 1) % k + k, i + k) for i in range(k)])
    o.location, o.rotation_euler = at, turn
    return finish(o, mat, bevel, bevel > 0)


def smooth(points, steps=8):
    """A closed soft line through the points."""
    out, k = [], len(points)
    for i in range(k):
        a, b, c, d = (Vector(points[(i + q) % k]) for q in (-1, 0, 1, 2))
        for s in range(steps):
            t = s / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def sheet(shape, mat, nx=40, ny=40, thick=0.012):
    """shape(u, v), both from 0 to 1, gives a point."""
    v = [shape(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    o = mesh("sheet", v, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)])
    uv = o.data.uv_layers.new()
    for loop in o.data.loops:
        q = loop.vertex_index
        uv.data[loop.index].uv = (q % (nx + 1) / nx, q // (nx + 1) / ny)
    finish(o, mat)
    o.modifiers.clear()
    if thick:
        o.modifiers.new("s", "SOLIDIFY").thickness = thick
    return o


def melt(objects, voxel=0.025, rounds=6):
    """One soft body out of several."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = objects[0]
    m = o.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size, m.use_smooth_shade = "VOXEL", voxel, True
    m = o.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = 0.6, rounds
    return o


def words(text, size, thick, mat, at, turn):
    c = bpy.data.curves.new("t", "FONT")
    c.body, c.size, c.extrude, c.bevel_depth = text, size, thick, min(0.012, thick * 0.3)
    c.align_x, c.align_y = "CENTER", "CENTER"
    c.font = bpy.data.fonts.load(str(FONT))
    c.materials.append(mat)
    o = bpy.data.objects.new("t", c)
    o.location, o.rotation_euler = at, turn
    bpy.context.collection.objects.link(o)
    return o


def gem(r, colour, at, turn=(0, 0, 0), sides=8):
    m = paint(colour, 0.06, 0.55, 1.0)
    o = lathe([(0, -0.62 * r), (0.55 * r, -0.28 * r), (r, 0.06 * r), (r, 0.12 * r), (0.72 * r, 0.36 * r), (0.4 * r, 0.52 * r), (0, 0.52 * r)], m, at, turn, sides)
    for f in o.data.polygons:
        f.use_smooth = False
    return o


def pile(places):
    g = gold_()
    for x, y, n in places:
        for i in range(n):
            lathe(COIN, g, (x + random.uniform(-.04, .04), y + random.uniform(-.04, .04), i * 0.112), (random.uniform(-.02, .02), 0, random.random()))


def sack(at=(0, 0, 0)):
    m = cloth((0.27, 0.175, 0.085), (0.12, 0.07, 0.03))
    def shape(u, v):
        a = 2 * pi * u
        neck = 0.17 + 0.16 * max(0, (v - 0.86) / 0.14)
        k = min(1, max(0, (v - 0.55) / 0.3))
        k = k * k * (3 - 2 * k)
        r = (0.62 + 0.14 * math.sin(pi * min(1, v / 0.6))) * (1 - k) + neck * k
        r *= min(1, (v / 0.05 + 0.02)) ** 0.4 if v < 0.05 else 1
        r *= 1 + 0.10 * k * math.sin(9 * a) + 0.03 * math.sin(3 * a + 1 + 4 * v) + 0.02 * math.sin(5 * a - 6 * v)
        return (r * math.cos(a), r * math.sin(a) * 0.85, 1.3 * v ** 0.92)
    o = sheet(shape, m, 96, 60, 0.02)
    o.location = at
    r = cloth((0.5, 0.36, 0.18), (0.3, 0.2, 0.09))
    for z in (1.055, 1.1):
        ring(0.2, 0.028, r, (at[0], at[1], at[2] + z), stretch=(1, 0.88, 1))


def bean(mat, at, turn, size=1.0):
    def shape(u, v):
        a, b = 2 * pi * u, pi * (v - 0.5)
        x, y, z = 0.3 * math.cos(b) * math.cos(a), 0.2 * math.cos(b) * math.sin(a), 0.17 * math.sin(b)
        if z > 0:
            z = z * 0.75 - 0.07 * math.exp(-((y - 0.03 * math.sin(x * 9)) / 0.022) ** 2) * min(1, z / 0.04)
        return (x, y, z)
    o = sheet(shape, mat, 90, 70, 0)
    o.location, o.rotation_euler, o.scale = at, turn, (size,) * 3


def boll(at, size=1.0):
    def build():
        w = cloth((0.95, 0.93, 0.88), (0.72, 0.69, 0.62))
        b = [ball(0.2, w, (0.17 * math.cos(i * 1.257), 0.17 * math.sin(i * 1.257), 0.26)) for i in range(5)] + [ball(0.22, w, (0, 0, 0.38))]
        for _ in range(26):
            a, h = random.uniform(0, 2 * pi), random.uniform(0.15, 0.5)
            b.append(ball(random.uniform(0.05, 0.09), w, (0.3 * math.cos(a) * (1 - abs(h - 0.28)), 0.3 * math.sin(a) * (1 - abs(h - 0.28)), h)))
        melt(b, 0.02, 2)
        g = cloth((0.13, 0.2, 0.05), (0.05, 0.09, 0.02))
        for i in range(5):
            a = i * 1.257 + 0.6
            def leaf(u, v, a=a):
                w_ = 0.15 * math.sin(pi * min(1, v * 0.9 + 0.12)) * (2 * u - 1)
                r = 0.08 + 0.42 * v
                return (r * math.cos(a) - w_ * math.sin(a), r * math.sin(a) + w_ * math.cos(a), 0.05 + 0.3 * v * v)
            sheet(leaf, g, 8, 16)
    put(build, at, size=size)


def folded(colour, at, turn=0.0, layers=5, size=(1.1, 0.7)):
    def build():
        m = cloth(colour, tuple(c * 0.55 for c in colour))
        z = 0
        for i in range(layers):
            h = 0.085
            o = box((size[0] + random.uniform(-.03, .03), size[1] + random.uniform(-.03, .03), h), (random.uniform(-.015, .015), random.uniform(-.015, .015), z + h / 2), m, 0.04)
            o.modifiers["b"].segments = 5
            z += h * 0.97
    put(build, at, (0, 0, turn))


def horn(at, turn, size=1.0):
    def build():
        h = wood((0.05, 0.035, 0.025), (0.5, 0.38, 0.22), (2, 2, 2), 0.25)
        b = brass_()
        pts = [(0.85 * math.cos(a), 0.85 * math.sin(a), 0.21 - 0.11 * i / 40) for i in range(41) for a in [pi * (1.08 + 0.72 * i / 40)]]
        wide = lambda t: 0.21 * (1 - t) ** 0.75 + 0.05
        tube(pts, wide, h, 28)
        for k, more in ((0, 0.02), (3, 0.012), (30, 0.02), (40, 0.025)):
            q = pts[max(0, k - 1)], pts[min(40, k + 1)]
            tube([Vector(q[0]), Vector(q[1])], wide(k / 40) + more, b, 28)
        d = (Vector(pts[0]) - Vector(pts[1])).normalized()
        ball(0.06, b, Vector(pts[0]) + d * 0.05)
        d = (Vector(pts[40]) - Vector(pts[39])).normalized()
        rod(Vector(pts[40]), Vector(pts[40]) + d * 0.14, 0.04, b, 0.025)
    put(build, at, (0, 0, turn), size)


def shot(places, r=0.06):
    m = metal(*IRON, 0.35)
    for x, y in places:
        ball(r, m, (x, y, r))


def pistol_():
    """Lies along x, the muzzle to the left."""
    oak, iron, brass = wood((0.03, 0.01, 0.004), (0.17, 0.06, 0.02), (1, 7, 7), 0.3), steel(), brass_()
    stock = smooth([(-0.75, 0.0), (-0.2, -0.02), (0.18, -0.03), (0.42, -0.12), (0.68, -0.38), (0.86, -0.62), (1.0, -0.6), (1.0, -0.44), (0.8, -0.14), (0.6, 0.07), (0.4, 0.13), (0.0, 0.12), (-0.75, 0.12)])
    slab(stock, 0.17, oak, (0, 0, 0.13), bevel=0.05)
    rod((0.36, 0.14, 0.14), (-1.12, 0.14, 0.14), 0.085, iron, 0.062)
    rod((-1.12, 0.14, 0.14), (-1.17, 0.14, 0.14), 0.08, iron)
    rod((-1.165, 0.14, 0.14), (-1.18, 0.14, 0.14), 0.04, paint((0.01, 0.01, 0.01), 0.9))
    for x in (-0.68, -0.3):
        box((0.06, 0.2, 0.21), (x, 0.1, 0.14), brass, 0.03)
    slab(smooth([(0.02, 0.0), (0.3, -0.03), (0.52, 0.0), (0.4, 0.1), (0.05, 0.1)]), 0.03, iron, (0, 0, 0.23), bevel=0.01)
    slab(smooth([(0.3, 0.02), (0.38, 0.02), (0.42, 0.16), (0.34, 0.27), (0.2, 0.33), (0.17, 0.28), (0.28, 0.21), (0.32, 0.13)]), 0.06, iron, (0, 0, 0.27), bevel=0.015)
    slab(smooth([(0.02, 0.1), (0.1, 0.1), (0.12, 0.22), (0.1, 0.34), (0.05, 0.32), (0.05, 0.2)]), 0.06, iron, (0, 0, 0.26), bevel=0.012)
    tube([(0.12 + 0.17 * math.cos(a), -0.04 + 0.17 * math.sin(a), 0.13) for a in [pi * (1 + i / 20) for i in range(21)]], 0.02, brass, 10)
    tube([(0.14, -0.03, 0.13), (0.15, -0.09, 0.13), (0.12, -0.14, 0.13)], 0.018, iron, 10)
    ball(0.13, brass, (0.96, -0.55, 0.13), (1, 0.8, 0.85), (0, 0, 0.8))


def blade(length, width, mat, bend=0.0, thick=0.022, z=0.12):
    n, v = 50, []
    for i in range(n + 1):
        t = i / n
        w = width / 2 * (1 - 0.35 * t) * (1 if t < 0.88 else math.sqrt(max(0, 1 - ((t - 0.88) / 0.12) ** 2)) + 0.01)
        y = bend * t * t
        v += [(length * t, y - w, z), (length * t, y, z + thick), (length * t, y + w, z), (length * t, y, z - thick)]
    o = finish(mesh("blade", v, [(4 * i + q, 4 * i + (q + 1) % 4, 4 * i + 4 + (q + 1) % 4, 4 * i + 4 + q) for i in range(n) for q in range(4)] + [(0, 1, 2, 3), (4 * n, 4 * n + 1, 4 * n + 2, 4 * n + 3)]), mat, 0, False)
    return o


def grip(length, mat, z=0.12):
    rod((0, 0, z), (-length, 0, z), 0.05, mat, 0.042)
    w = brass_()
    for i in range(1, 9):
        ring(0.05, 0.007, w, (-length * i / 9, 0, z), (0, pi / 2, 0))


def rapier():
    s, b = steel(), brass_()
    blade(1.95, 0.095, s, 0, 0.022)
    grip(0.36, wood((0.02, 0.01, 0.006), (0.09, 0.04, 0.02)))
    ball(0.08, b, (-0.42, 0, 0.12))
    lathe([(0.02, 0), (0.12, 0.01), (0.2, 0.06), (0.235, 0.14), (0.225, 0.14), (0.19, 0.075), (0.11, 0.03), (0.02, 0.02)], b, (0.05, 0, 0.12), (0, -pi / 2, 0))
    rod((-0.02, -0.34, 0.12), (-0.02, 0.34, 0.12), 0.024, b)
    for y in (-0.34, 0.34):
        ball(0.042, b, (-0.02, y, 0.12))
    tube([(-0.02 - 0.4 * i / 20, -0.24 * math.sin(pi * (0.35 + 0.65 * i / 20)), 0.12) for i in range(21)], 0.02, b)


def sabre():
    s, b = steel(), brass_()
    blade(1.8, 0.17, s, 0.32, 0.024)
    grip(0.36, wood((0.02, 0.01, 0.006), (0.09, 0.04, 0.02)))
    ball(0.075, b, (-0.4, 0, 0.12), (1, 1.3, 1))
    slab(smooth([(0.04, -0.27), (0.07, 0), (0.04, 0.27), (-0.03, 0.26), (-0.04, 0), (-0.03, -0.26)]), 0.12, b, (0, 0, 0.12), bevel=0.03)
    tube([(-0.38 * i / 20, 0.0 - 0.25 * math.cos(pi / 2 * (i / 20) ** 2.2), 0.12) for i in range(21)], 0.026, b)


def dagger():
    s, i = steel(), metal(*IRON, 0.4)
    blade(1.25, 0.2, s, 0, 0.035)
    rod((0, 0, 0.12), (-0.38, 0, 0.12), 0.06, wood((0.03, 0.012, 0.006), (0.16, 0.065, 0.025), (6, 6, 6)), 0.05)
    slab(smooth([(0.05, -0.3), (0.06, 0), (0.05, 0.3), (-0.03, 0.32), (-0.04, 0), (-0.03, -0.32)]), 0.13, i, (0, 0, 0.12), bevel=0.03)
    ball(0.085, i, (-0.43, 0, 0.12))


def chicken(at=(0, 0, 0), size=1.0):
    def build():
        def build_(n, l, p):
            x = noise(n, l, 3.5)
            r = ramp(n, [(0.3, (0.09, 0.022, 0.006)), (0.5, (0.27, 0.085, 0.015)), (0.7, (0.44, 0.17, 0.035))])
            l.new(x.outputs[0], r.inputs[0])
            l.new(r.outputs[0], p.inputs["Base Color"])
            p.inputs["Roughness"].default_value = 0.42
            p.inputs["Coat Weight"].default_value = 0.25
            bump(n, l, noise(n, l, 22).outputs[0], p, 0.25)
        m = material("roast", build_)
        b = [ball(0.5, m, (-0.08, 0, 0.42), (1.2, 0.9, 0.8)), ball(0.36, m, (-0.42, 0, 0.5), (1, 1.05, 0.85))]
        for s in (-1, 1):
            b += [ball(0.27, m, (0.32, s * 0.33, 0.42), (1.25, 0.8, 1)), ball(0.15, m, (0.62, s * 0.29, 0.58)), ball(0.09, m, (0.78, s * 0.26, 0.68))]
            b += [ball(0.16, m, (-0.3, s * 0.47, 0.42), (1.6, 0.7, 0.9)), ball(0.11, m, (0.0, s * 0.53, 0.34), (1.7, 0.7, 0.8))]
        melt(b, 0.025, 8)
        bone = paint((0.8, 0.7, 0.52), 0.5)
        for s in (-1, 1):
            rod((0.76, s * 0.262, 0.665), (0.95, s * 0.235, 0.78), 0.04, bone)
            ball(0.06, bone, (0.96, s * 0.21, 0.8))
            ball(0.06, bone, (0.97, s * 0.265, 0.78))
    put(build, at, (0, 0, -0.5), size)


def book(cover, thick=0.34):
    """Lies with its back to the left."""
    w, h = 1.35, 1.75
    page = wood((0.42, 0.3, 0.16), (0.75, 0.62, 0.4), (0.5, 0.5, 40), 0.9)
    box((w - 0.06, h - 0.12, thick - 0.06), (0, 0, thick / 2), page, 0.01)
    for z in (0.03, thick - 0.03):
        box((w, h, 0.06), (0.02, 0, z), cover, 0.022)
    lathe([(0, -h / 2), (thick / 2, -h / 2), (thick / 2, h / 2), (0, h / 2)], cover, (-w / 2 + 0.03, 0, thick / 2), (pi / 2, 0, 0)).scale = (0.6, 1, 1)
    for y in (-0.6, -0.2, 0.2, 0.6):
        ring(thick / 2, 0.022, cover, (-w / 2 + 0.03, y, thick / 2), (pi / 2, 0, 0), (0.62, 1.02, 1))


def corners(mat, z, w=1.35, h=1.75):
    for x in (-1, 1):
        for y in (-1, 1):
            q = [(0, 0), (-0.27 * x, 0), (0, -0.27 * y)]
            slab(q if x * y > 0 else q[::-1], 0.025, mat, (0.02 + x * w / 2, y * h / 2, z + 0.008), bevel=0.006)


def leather_(colour):
    return paint(colour, 0.45, coat=0.15, spots=0.35, grain=14)


def arrow(mat, at, up=True):
    line = [(-0.12, -0.42), (0.12, -0.42), (0.12, 0.0), (0.36, 0.0), (0, 0.42), (-0.36, 0.0), (-0.12, 0.0)]
    return slab(line, 0.14, mat, at, (pi / 2, 0 if up else pi, 0), 0.03)


def disk(up):
    blue = paint((0.03, 0.055, 0.3), 0.4, coat=0.2, spots=0.05)
    slab([(-0.8, 0), (0.8, 0), (0.8, 1.45), (0.65, 1.6), (-0.8, 1.6)], 0.12, blue, (0, 0, 0), (pi / 2, 0, 0), 0.025)
    slab([(-0.58, 0.72), (0.58, 0.72), (0.58, 1.52), (-0.58, 1.52)], 0.02, paint((0.8, 0.74, 0.6), 0.8), (0, -0.063, 0), (pi / 2, 0, 0), 0.008)
    for z in (0.88, 1.02):
        box((0.95, 0.008, 0.022), (0, -0.075, z), paint((0.12, 0.08, 0.06), 0.8), 0)
    slab([(-0.42, 0.02), (0.42, 0.02), (0.42, 0.52), (-0.42, 0.52)], 0.03, steel(), (0, -0.063, 0), (pi / 2, 0, 0), 0.01)
    box((0.17, 0.01, 0.36), (0.18, -0.08, 0.27), paint((0.01, 0.012, 0.05), 0.6), 0)
    arrow(gold_(), (0, -0.25, 1.72 if up else 1.5), up)
    return 12, 0.32


def arch(door):
    stone = [paint((c, c * 0.97, c * 0.9), 0.85, spots=0.9, grain=5) for c in (0.16, 0.21, 0.27)]
    W, H, R, S = 1.15, 2.2, 0.62, 1.05  # half the width, height, inside of the arch, where it starts to bend
    out = R + 0.24
    half = lambda z: out if z < S else math.sqrt(max(0, out * out - (z - S) ** 2))
    z, row = 0.0, 0
    while z < H - 0.01:
        h = 0.275
        inner = max(0, half(z) - 0.05)
        for s in (-1, 1):
            x, first = inner, True
            while x < W - 0.02:
                w = min(random.uniform(0.3, 0.5), W - x)
                if W - x - w < 0.12:
                    w = W - x
                box((w - 0.02, 0.4, h - 0.02), (s * (x + w / 2), 0.05 + random.uniform(-.015, .015), z + h / 2), random.choice(stone), 0.03)
                x += w
        z += h
        row += 1
    for i in range(4):
        for s in (-1, 1):
            box((0.25, 0.5, S / 4 - 0.015), (s * (R + 0.12), 0, S * (i + 0.5) / 4), random.choice(stone), 0.03)
    n = 9
    for i in range(n):
        a = pi * (i + 0.5) / n
        box((0.25, 0.5, 0.245), ((R + 0.12) * math.cos(a), 0, S + (R + 0.12) * math.sin(a)), random.choice(stone), 0.03, (0, -a, 0))
    box((2 * W, 0.9, 0.08), (0, -0.2, 0.0), stone[2], 0.02)
    q = R + 0.1  # mortar behind the stones
    slab([(-W + 0.03, 0), (-q, 0), (-q, S)] + [(-q * math.cos(pi * i / 24), S + q * math.sin(pi * i / 24)) for i in range(1, 24)] + [(q, S), (q, 0), (W - 0.03, 0), (W - 0.03, H - 0.03), (-W + 0.03, H - 0.03)], 0.3, paint((0.07, 0.066, 0.06), 0.95, spots=0.6), (0, 0.06, 0), (pi / 2, 0, 0), 0)
    leaf = [(-R, 0.05), (R, 0.05), (R, S)] + [(R * math.cos(pi * i / 24), S + R * math.sin(pi * i / 24)) for i in range(1, 24)] + [(-R, S)]
    return leaf, R, S


# ---- Goods ----

def balls():
    m = metal(*IRON, 0.36, 5, 0.3)
    r = 0.25
    for k, n in enumerate((4, 3, 2, 1)):
        for i in range(n):
            for j in range(n):
                ball(r, m, ((i - (n - 1) / 2) * 2 * r, (j - (n - 1) / 2) * 2 * r, r + k * r * math.sqrt(2)))
    return 22, 0.5


def hull():
    bark, cut = wood((0.03, 0.014, 0.007), (0.15, 0.075, 0.035), (7, 7, 0.8), 0.9), wood((0.3, 0.16, 0.06), (0.55, 0.33, 0.14), (4, 4, 4))
    lathe([(0, 0), (0.46, 0), (0.42, 0.1), (0.4, 0.78), (0.37, 0.8)], bark, (-0.5, -0.1, 0))
    lathe([(0.375, 0.8), (0.36, 0.805), (0, 0.805)], cut, (-0.5, -0.1, 0))
    for r in (0.1, 0.18, 0.26, 0.33):
        ring(r, 0.006, wood(*OAK), (-0.5, -0.1, 0.806))
    s = steel()
    def axe():
        slab([(-0.1, 0.09), (0.1, 0.09), (0.1, -0.03), (0.2, -0.36), (0.0, -0.42), (-0.22, -0.36), (-0.1, -0.03)], 0.07, s, (0, 0, 0), (pi / 2, 0, pi / 2), 0.02)
        tube([(0, 0.25, 0.03), (0, -0.4, 0.04), (0, -1.15, -0.02)], lambda t: 0.045, wood((0.2, 0.09, 0.03), (0.5, 0.27, 0.1), (7, 1, 7)))
    put(axe, (-0.5, -0.1, 1.12), (0.55, 0, 1.75))
    new = wood((0.32, 0.15, 0.05), (0.62, 0.37, 0.15), (7, 7, 0.8))
    for i, (x, y, h, a) in enumerate(((0.32, 0.35, 1.75, 0.0), (0.62, 0.2, 1.6, 0.06), (0.92, 0.05, 1.7, 0.03))):
        box((0.3, 0.09, h), (x, y, h / 2), new, 0.012, (-0.1, a, 0.1))
    return 20, 0.1


def sails():
    c, r = cloth((0.8, 0.72, 0.56), (0.52, 0.43, 0.3)), wood((0.05, 0.02, 0.01), (0.2, 0.09, 0.04), (1, 8, 8))
    def shape(u, v):
        a = 2 * u - 1
        low = 0.62 + 0.18 * abs(math.sin(a * 5.2)) + 0.1 * math.sin(a * 11)
        z = 2.0 - (2.0 - low) * v
        return (a * (0.92 + 0.08 * v), 0.25 - 0.28 * math.sin(pi * v * 0.75) * (1 - a * a * 0.6) + 0.03 * math.sin(a * 14) * v, z)
    sheet(shape, c, 80, 40)
    rod((-1.12, 0.25, 2.03), (1.12, 0.25, 2.03), 0.05, r)
    line = cloth((0.5, 0.36, 0.18), (0.3, 0.2, 0.09))
    for i in range(9):
        ring(0.065, 0.014, line, (-0.9 + 0.225 * i, 0.25, 2.02), (0, pi / 2, 0))
    folded((0.74, 0.66, 0.5), (0.2, -0.55, 0), 0.25, 5, (1.2, 0.75))
    return 18, 0.25


def shop():
    put(bag, (0, 0.3, 0), (0, 0, 0.12))
    pile([(-0.75, -0.75, 3), (0.1, -1.0, 2), (0.62, -0.72, 1)])
    return 34, 0.35


def verf():
    skin = cloth((0.62, 0.45, 0.24), (0.4, 0.25, 0.1))
    ink = paint((0.035, 0.018, 0.01), 0.8)
    lift = lambda x, y: 0.05 + 0.02 * math.sin(3 * x) * math.cos(2 * y) + 0.5 * max(0, abs(x) - 0.95) ** 1.5
    sheet(lambda u, v: ((2 * u - 1) * 1.2, (2 * v - 1) * 1.12, lift((2 * u - 1) * 1.2, (2 * v - 1) * 1.12)), skin)
    def draw(points, r=0.014, closed=False):
        p = [(x, y, lift(x, y) + 0.012) for x, y in points]
        tube(p + (p[:1] if closed else []), r, ink, 8)
    draw([(-1.05, -0.97), (1.05, -0.97), (1.05, 0.97), (-1.05, 0.97)], 0.01, True)
    draw([(-1.05, -0.3), (1.05, -0.3)], 0.01)
    draw([(-0.8, 0.28), (-0.72, 0.0), (-0.6, -0.12), (0.5, -0.12), (0.68, 0.0), (0.8, 0.22), (0.5, 0.17), (0.0, 0.12), (-0.45, 0.16), (-0.5, 0.28)], 0.022, True)
    draw([(-0.7, 0.05), (0.7, 0.05)], 0.01)
    for x, h in ((-0.45, 0.72), (0.02, 0.9), (0.42, 0.78)):
        draw([(x, 0.12), (x, h)], 0.018)
        for k, w in ((0.35, 0.2), (0.62, 0.16), (0.86, 0.1)):
            y = 0.12 + (h - 0.12) * k
            draw([(x - w, y), (x + w, y)], 0.013)
    draw([(0.76, 0.2), (1.0, 0.33)], 0.016)
    draw(smooth([(-0.78, -0.75), (-0.7, -0.5), (0.0, -0.44), (0.5, -0.5), (0.82, -0.64), (0.5, -0.8), (0.0, -0.86), (-0.7, -0.8)], 5), 0.02, True)
    draw([(-0.76, -0.65), (0.8, -0.65)], 0.009)
    for x in (-0.45, 0.02, 0.42):
        draw([(x + 0.05 * math.cos(i * pi / 6), -0.65 + 0.05 * math.sin(i * pi / 6)) for i in range(12)], 0.012, True)
    return 62, 0.12


def coldst():
    put(sabre, (-0.62, -0.75, 0), (0, 0, 0.98))
    put(rapier, (0.62, -0.75, 0.06), (0, 0, pi - 0.98))
    return 66, 0.0


def jewel():
    gem(0.42, (0.02, 0.06, 0.5), (-0.5, 0.42, 0.3), (0.35, 0.1, 0.2))
    gem(0.36, (0.5, 0.01, 0.015), (0.52, -0.4, 0.26), (0.4, -0.15, 0.5), 6)
    g = gold_()
    ring(0.27, 0.05, g, (0.5, 0.42, 0.06), (0.12, 0, 0))
    ring(0.26, 0.045, g, (-0.12, -0.12, 0.17), (0.6, 0.2, 0))
    gem(0.15, (0.75, 0.85, 0.95), (0.5, 0.12, 0.14), (0.5, 0, 0))
    pearl = paint((0.85, 0.8, 0.74), 0.18, coat=1)
    for x, y, r in ((-0.72, -0.3, 0.12), (-0.5, -0.56, 0.13), (-0.88, -0.6, 0.1), (-0.15, -0.68, 0.11), (0.08, 0.72, 0.1)):
        ball(r, pearl, (x, y, r))
    return 48, 0.1


def diofmon():
    g = gold_()
    def build():
        ring(0.8, 0.085, g, stretch=(1, 1, 1))
        ring(0.68, 0.025, g)
        moon = [(0.64 * math.cos(a), 0.64 * math.sin(a)) for a in [pi * (0.8 + 1.4 * i / 30) for i in range(31)]]
        moon += [(0.48 * math.cos(a), 0.2 + 0.48 * math.sin(a)) for a in [pi * (2.12 - 1.24 * i / 30) for i in range(31)]]
        slab(moon, 0.2, paint((0.12, 0.42, 0.62), 0.05, 0.5, 1.0), (0, 0, 0.0), bevel=0.07)
        rod((-0.68, 0.02, 0.1), (0.68, 0.02, 0.1), 0.03, g)
        for i in range(12):
            a = 2 * pi * i / 12
            ball(0.045, g, (0.8 * math.cos(a), 0.8 * math.sin(a), 0.085))
        ring(0.11, 0.032, g, (0, 0.98, 0), (0, pi / 2, 0))
        for i in range(5):
            ring(0.08, 0.022, g, (0.02 * i, 1.12 + 0.12 * i, 0.02), (0, pi / 2 * (i % 2), 0), (0.75, 1, 1))
    put(build, (0, 0, 0.12))
    return 62, 0.15


def diofsun():
    g = gold_()
    def build():
        gem(0.72, (0.6, 0.012, 0.008), (0, 0, 0.12), sides=12)
        ring(0.74, 0.07, g, (0, 0, 0.12))
        for i in range(16):
            a = 2 * pi * i / 16
            r = 1.02 if i % 2 == 0 else 0.92
            rod((0.76 * math.cos(a), 0.76 * math.sin(a), 0.12), (r * math.cos(a), r * math.sin(a), 0.12), 0.075, g, 0.012)
        for i in range(4):
            a = pi / 4 + pi / 2 * i
            ball(0.075, g, (0.68 * math.cos(a), 0.68 * math.sin(a), 0.22))
        tube([(0.24 * math.cos(a), 1.22 + 0.24 * math.sin(a), 0.12) for a in [pi * (-0.5 + 1.6 * i / 30) for i in range(31)]], 0.03, g)
    put(build, (0, 0, 0.35))
    return 64, 0.2


def powder():
    barrel((0.42, 0.35, 0))
    horn((-0.35, -0.2, 0), 0.1, 0.95)
    grain = paint((0.015, 0.015, 0.017), 0.7)
    for _ in range(170):
        a, r = random.uniform(0, 2 * pi), abs(random.gauss(0, 0.13))
        ball(random.uniform(0.015, 0.032), grain, (0.72 + r * math.cos(a), -0.62 + r * math.sin(a), max(0.02, 0.12 - 0.5 * r)))
    return 26, 0.0


def pistol():
    put(pistol_, (0, 0.55, 0), (0, 0, 0.12))
    horn((-0.2, 0.0, 0), 0.12, 0.85)
    shot([(0.78, -0.5), (0.92, -0.42), (0.88, -0.6), (1.02, -0.54), (0.74, -0.68), (0.98, -0.72)], 0.065)
    return 62, 0.0


def orug():
    put(pistol_, (0, 0.4, 0), (0, 0, 0.15))
    pile([(-0.55, -0.55, 3), (0.12, -0.75, 1)])
    return 50, 0.0


def tobacco():
    put(sack, (0, 0.35, 0))
    m = cloth((0.27, 0.17, 0.035), (0.12, 0.075, 0.015))
    vein = cloth((0.5, 0.36, 0.14), (0.35, 0.22, 0.08))
    for k, (x, y, t) in enumerate(((-0.75, -0.4, -0.35), (-0.35, -0.68, -0.1), (0.05, -0.48, 0.25))):
        def leaf(u, v):
            a = 2 * u - 1
            w = 0.24 * math.sin(pi * min(1, v * 0.97 + 0.03)) ** 0.8
            return (1.0 * v, a * w * (1 + 0.06 * math.sin(v * 40)), 0.06 + 0.1 * abs(a) + 0.05 * math.sin(v * 9 + k) + 0.03 * math.sin(20 * v + 3 * a))
        def build():
            sheet(leaf, m, 24, 60)
            tube([Vector(leaf(0.5, i / 20)) + Vector((-0.08 * (1 - i / 20), 0, 0.012)) for i in range(20)], lambda q: 0.02 * (1 - q) + 0.005, vein, 8)
        put(build, (x, y, 0.05 * k), (0, 0, t))
    return 32, 0.0


def coffee():
    put(sack, (0, 0.35, 0))
    m = paint((0.16, 0.065, 0.025), 0.3, coat=0.3)
    for x, y, z, t, tilt in ((-0.6, -0.55, 0.16, 0.5, 0.35), (0.08, -0.72, 0.15, -0.4, 0.45), (0.68, -0.5, 0.16, 1.1, 0.4)):
        bean(m, (x, y, z), (tilt, 0, t), 1.15)
    return 30, 0.0


def cacao():
    put(sack, (0, 0.35, 0))
    m = paint((0.5, 0.17, 0.03), 0.4, coat=0.2, spots=0.3)
    def pod(u, v):
        a = 2 * pi * u
        r = 0.27 * math.sin(pi * v) ** 0.62 * (1 - 0.25 * v) * (1 + 0.09 * abs(math.sin(5 * a)))
        return (1.05 * v - 0.5, r * math.cos(a), r * math.sin(a) + 0.26)
    put(lambda: sheet(pod, m, 100, 50, 0), (-0.42, -0.6, 0), (0, 0, -0.2))
    b = paint((0.5, 0.29, 0.16), 0.6, spots=0.2)
    for x, y, t in ((0.4, -0.75, 0.4), (0.72, -0.5, -0.5), (0.85, -0.85, 1.2)):
        ball(0.17, b, (x, y, 0.1), (1.25, 0.8, 0.6), (0, 0, t))
    return 32, 0.0


def cotton():
    put(sack, (0, 0.35, 0))
    boll((-0.5, -0.6, 0), 1.05)
    boll((0.45, -0.68, 0), 0.95)
    return 30, 0.0


def sugar():
    put(sack, (0, 0.35, 0))
    m = paint((0.9, 0.87, 0.82), 0.6, spots=0.7, grain=30)
    for x, y, z, r, a in ((-0.55, -0.55, 0.14, 0.27, 0.3), (-0.12, -0.7, 0.13, 0.25, 0.9), (0.32, -0.52, 0.13, 0.26, 0.1), (0.66, -0.75, 0.12, 0.23, 0.6), (-0.32, -0.6, 0.38, 0.24, 0.5), (0.78, -0.4, 0.1, 0.19, 1.2)):
        box((r, r, r), (x, y, z), m, 0.022, (0, 0, a))
    for _ in range(60):
        a = random.uniform(-0.8, 0.9)
        ball(random.uniform(0.01, 0.022), m, (a, random.uniform(-1.0, -0.75), 0.015))
    return 30, 0.0


def linen():
    boll((-0.5, 0.35, 0), 1.25)
    boll((0.42, 0.55, 0), 1.05)
    folded((0.07, 0.2, 0.33), (0.18, -0.45, 0), 0.2, 6, (1.3, 0.75))
    return 34, 0.0


def leather():
    m = leather_((0.13, 0.045, 0.016))
    line = smooth([(-0.12, 0.98), (0.1, 0.98), (0.2, 0.72), (0.62, 0.86), (0.72, 0.68), (0.38, 0.42), (0.4, 0.0), (0.42, -0.35), (0.78, -0.66), (0.66, -0.84), (0.25, -0.62), (0.06, -0.72), (0.03, -1.0), (-0.04, -1.0), (-0.08, -0.72), (-0.28, -0.62), (-0.7, -0.84), (-0.8, -0.66), (-0.45, -0.35), (-0.42, 0.0), (-0.4, 0.42), (-0.74, 0.68), (-0.64, 0.86), (-0.22, 0.72)])
    slab(line, 0.05, m, (-0.3, 0.2, 0.05), (0, 0, 0.15), 0.018)
    def roll():
        folded((0.24, 0.085, 0.025), (0, 0, 0), 0.0, 5, (1.15, 0.6))
        for x in (-0.3, 0.3):
            box((0.05, 0.64, 0.45), (x, 0, 0.215), m, 0.015)
    put(roll, (0.45, -0.62, 0.08), (0, 0, 0.2))
    return 52, 0.0


def dyes():
    for x, y, c, r in ((-0.05, 0.5, (0.36, 0.006, 0.006), 0.62), (0.6, 0.05, (0.01, 0.02, 0.3), 0.58), (-0.6, -0.1, (0.5, 0.29, 0.008), 0.58), (0.08, -0.55, (0.01, 0.13, 0.02), 0.6)):
        m = paint(c, 0.95, spots=0.5, grain=30)
        def heap(u, v):
            a = 2 * pi * u
            q = r * v * (1 + 0.05 * math.sin(5 * a + x * 9) + 0.03 * math.sin(11 * a))
            return (q * math.cos(a), q * math.sin(a), 0.72 * r * 1.15 * (math.sqrt(1.0 + 0.02) - math.sqrt(v * v + 0.02)) * (1 + 0.04 * math.sin(7 * a + 5 * v)))
        o = sheet(heap, m, 80, 40, 0)
        o.location = (x, y, 0)
        for _ in range(45):
            a, d = random.uniform(0, 2 * pi), r * random.uniform(0.95, 1.2)
            ball(random.uniform(0.01, 0.028), m, (x + d * math.cos(a), y + d * math.sin(a), 0.015))
    return 36, 0.1


def food():
    tin = metal((0.6, 0.6, 0.6), (0.42, 0.42, 0.42), 0.3, 4, 0.08)
    lathe([(0, 0.02), (0.7, 0.02), (0.78, 0.05), (0.95, 0.14), (1.15, 0.17), (1.17, 0.19), (1.15, 0.205), (0.94, 0.175), (0.76, 0.085), (0.68, 0.06), (0, 0.06)], tin)
    chicken((-0.05, 0, 0.03), 1.0)
    g = cloth((0.1, 0.2, 0.03), (0.04, 0.09, 0.015))
    for i in range(16):
        a = 2 * pi * i / 16
        ball(0.12, g, (0.78 * math.cos(a), 0.74 * math.sin(a), 0.12), (1, 0.7, 0.35), (random.random(), 0, random.random() * 3))
    return 28, 0.0


def mfood():
    barrel((-0.35, 0.35, 0))
    chicken((0.35, -0.65, -0.03), 0.95)
    return 24, 0.0


def knife():
    put(dagger, (-0.4, -0.4, 0), (0, 0, pi / 4))
    return 66, 0.0


def sword():
    put(rapier, (-0.55, -0.55, 0), (0, 0, pi / 4))
    return 66, 0.0


def mahog():
    m = wood((0.06, 0.007, 0.004), (0.27, 0.035, 0.018), (7, 0.8, 7), 0.4)
    for k, row in enumerate((4, 3, 2)):
        for i in range(row):
            box((0.34, 2.0 + random.uniform(-.12, .12), 0.24), ((i - (row - 1) / 2) * 0.38, random.uniform(-.06, .06), 0.13 + k * 0.255), m, 0.018, (0, 0, random.uniform(-.02, .02)))
    return 30, -0.6


def rum():
    for x, z in ((-0.68, 0.63), (0.68, 0.63), (0, 1.76)):
        put(barrel, (x, 0.75, z), (pi / 2, 0, 0))
    m = wood(*OAK)
    for x in (-1.32, 1.32):
        box((0.2, 1.1, 0.24), (x, 0.0, 0.12), m, 0.02, (0, 0, 0))
    b = brass_()
    for x, z in ((-0.68, 0.4), (0.68, 0.4), (0, 1.53)):
        rod((x, -0.6, z), (x, -0.9, z - 0.03), 0.04, b)
        rod((x, -0.8, z), (x, -0.8, z + 0.13), 0.025, b)
        box((0.17, 0.035, 0.04), (x, -0.8, z + 0.14), b, 0.01)
    return 14, 0.42


def cuiras():
    s = steel()
    def shell(u, v):
        a = 2 * u - 1
        top = 1.42 - 0.17 * math.exp(-(a / 0.24) ** 4) - 0.5 * min(1, max(0, (abs(a) - 0.56) / 0.4)) ** 1.2
        z = top * v
        w = 0.46 + 0.17 * math.sin(pi * min(1, z / 1.5) ** 1.2) + 0.22 * max(0, 1 - z / 0.2) ** 2 - 0.12 * max(0, z - 1.0)
        t = a * 1.75
        d = 0.42 + 0.2 * math.sin(pi * min(1, z / 1.45)) + 0.2 * max(0, 1 - z / 0.2) ** 2 - 0.3 * max(0, z - 0.95)
        return (w * math.sin(t), -d * math.cos(t) - 0.05 * math.exp(-(a / 0.05) ** 2), z)
    def build():
        sheet(shell, s, 90, 60, 0.035)
        b = brass_()
        tube([shell(i / 60, 1) for i in range(61)], 0.028, b)
        tube([shell(i / 60, 0) for i in range(61)], 0.028, b)
        for i in range(9):
            ball(0.028, b, Vector(shell(0.14 + 0.09 * i, 0.16)) + Vector((0, -0.015, 0)))
        sheet(lambda u, v: (lambda p: (p[0] * 0.93, 0.35 - p[1] * 0.6, p[2]))(shell(u, v)), metal(*IRON, 0.5), 60, 40)
    put(build, (0.35, 0.1, 0), (0, 0, -0.25), 1.1)
    put(rapier, (-0.85, -0.35, 1.95), (0, pi / 2, 0), 0.9)
    return 14, 0.0


def cloth_():
    m = cloth((0.035, 0.2, 0.07), (0.012, 0.08, 0.025))
    w, b = cloth((0.88, 0.85, 0.78), (0.65, 0.6, 0.5)), brass_()
    q = [ball(0.4, m, (0, 0, 1.32), (1.08, 0.5, 0.75)), ball(0.36, m, (0, 0, 1.0), (1.0, 0.5, 1)), ball(0.42, m, (0, 0, 0.62), (1.05, 0.52, 0.8)), ball(0.5, m, (0, 0, 0.32), (1.12, 0.5, 0.6))]
    for s in (-1, 1):
        for i in range(12):
            t = i / 11
            q.append(ball(0.17 + 0.03 * t, m, (s * (0.36 + 0.5 * t), -0.03 - 0.06 * t, 1.42 - 0.8 * t - 0.1 * math.sin(pi * t))))
    melt(q, 0.028, 5)
    for s in (-1, 1):
        put(lambda: lathe([(0.17, 0), (0.24, -0.04), (0.27, -0.16), (0.21, -0.19), (0.05, -0.17)], w, steps=48), (s * 0.87, -0.09, 0.62), (0, -s * 0.55, 0))
        put(lambda: sheet(lambda u, v: (0.05 + 0.32 * u, -0.02 * math.sin(u * 20), -(0.12 + 0.2 * (1 - u)) * v), w, 30, 10), (0, -0.2, 1.62), (0.35, 0, 0 if s > 0 else pi)) if s > 0 else None
    # Lace at the neck, falling down the front.
    lathe([(0.12, 1.55), (0.2, 1.6), (0.24, 1.68), (0.19, 1.7), (0.12, 1.64)], w).scale = (1, 0.75, 1)
    for k in range(4):
        sheet(lambda u, v: ((2 * u - 1) * (0.1 + 0.08 * v), -0.24 - 0.02 * k * 0 - 0.03 * math.sin(u * 19 + k) - 0.03 * v, 1.6 - 0.12 * k - 0.17 * v), w, 40, 8)
    for i in range(6):
        ball(0.032, b, (0.02, -0.215 - 0.02 * (i > 3), 1.06 - 0.14 * i))
    folded((0.06, 0.32, 0.12), (0.42, -0.72, 0), 0.15, 4, (1.0, 0.6))
    return 18, 0.0


def trade():
    f = cloth((0.02, 0.16, 0.05), (0.01, 0.085, 0.025))
    sheet(lambda u, v: ((2 * u - 1) * 1.05, (2 * v - 1) * 0.95, 0.03 + 0.018 * math.sin(9 * u) * math.sin(8 * v + 1)), f, 40, 40, 0.03)
    put(lambda: pile([(-0.12, 0.22, 10), (0.6, -0.28, 4), (-0.55, -0.48, 2)]), (0, 0, 0.06))
    return 28, 0.15


# ---- Papers and books ----

def info():
    skin = cloth((0.72, 0.56, 0.33), (0.48, 0.32, 0.14))
    def side(t):  # from the upper roll down to the lower one
        if t < 0.3:
            a = 2 * pi * 1.5 * (t / 0.3)
            r = 0.09 + 0.1 * t / 0.3
            return (0.1 - r * math.sin(a), 1.75 - r * math.cos(a))
        if t < 0.7:
            k = (t - 0.3) / 0.4
            return (0.1 - 0.1 * math.sin(pi * k) + 0.0 - 0.25 * k, 1.94 - 1.72 * k - 0.0)
        k = (t - 0.7) / 0.3
        a, r = 2 * pi * 1.4 * k, 0.2 - 0.09 * k
        return (-0.15 - 0.0 - r * math.sin(a) - 0.0, 0.42 - r * math.cos(a) - 0.0)
    sheet(lambda u, v: ((2 * u - 1) * 0.72, side(v)[0], side(v)[1]), skin, 20, 260, 0.016)
    words("?", 1.35, 0.012, paint((0.16, 0.015, 0.01), 0.7), (0, -0.15, 1.1), (pi / 2 - 0.145, 0, 0))
    return 12, 0.3


def letter():
    p = cloth((0.78, 0.65, 0.43), (0.56, 0.41, 0.22))
    box((1.9, 1.25, 0.09), (0, 0, 0.06), p, 0.025)
    slab([(-0.94, 0.61), (0.94, 0.61), (0.12, -0.12), (-0.12, -0.12)], 0.025, p, (0, 0, 0.12), bevel=0.01)
    r = cloth((0.42, 0.012, 0.012), (0.22, 0.006, 0.006))
    box((0.24, 1.29, 0.13), (0, 0, 0.075), r, 0.015)
    box((1.94, 0.15, 0.12), (0, -0.12, 0.075), r, 0.015)
    wax = paint((0.36, 0.01, 0.008), 0.25, coat=0.5)
    o = slab(smooth([((0.27 + 0.03 * math.sin(k * 2.4)) * math.cos(k * pi / 6), (0.27 + 0.03 * math.sin(k * 2.4)) * math.sin(k * pi / 6)) for k in range(12)]), 0.08, wax, (0, -0.12, 0.17), bevel=0.03)
    ring(0.185, 0.018, wax, (0, -0.12, 0.215))
    for k in (0, 1):
        put(lambda: anchor(wax, 0.012), (0, -0.12, 0.215), size=0.26)
    return 58, 0.15


def anchor(mat, r):
    r = r / 0.26
    rod((0, -0.5, 0), (0, 0.42, 0), r, mat)
    ring(0.1, r * 0.8, mat, (0, 0.52, 0))
    rod((-0.26, 0.28, 0), (0.26, 0.28, 0), r, mat)
    tube([(0.46 * math.cos(a), -0.04 + 0.46 * math.sin(a), 0) for a in [pi * (1.05 + 0.9 * i / 24) for i in range(25)]], r, mat)
    for s in (-1, 1):
        slab([(s * 0.36, -0.12), (s * 0.54, -0.18), (s * 0.47, 0.08)][::s], r * 1.6, mat, bevel=0)


def shipslg():
    book(leather_((0.15, 0.045, 0.014)))
    g = gold_()
    corners(g, 0.34)
    put(lambda: anchor(g, 0.014), (0.05, 0, 0.35), size=0.75)
    ring(0.52, 0.018, g, (0.05, 0, 0.345))
    return 50, 0.35


def diary():
    book(leather_((0.3, 0.1, 0.025)), 0.28)
    dark = leather_((0.08, 0.025, 0.01))
    for x0, y0, x1, y1 in ((-0.5, -0.74, 0.58, -0.74), (-0.5, 0.74, 0.58, 0.74), (-0.5, -0.74, -0.5, 0.74), (0.58, -0.74, 0.58, 0.74)):
        rod((x0, y0, 0.282), (x1, y1, 0.282), 0.014, dark)
    for i in range(4):
        for j in range(5):
            ball(0.05, dark, (-0.31 + 0.235 * i, -0.52 + 0.26 * j, 0.282), (1, 1, 0.35))
    box((0.14, 1.81, 0.33), (0.36, 0, 0.14), dark, 0.02)
    box((0.2, 0.2, 0.05), (0.36, -0.2, 0.315), brass_(), 0.02)
    return 50, 0.35


def slbook():
    book(leather_((0.04, 0.036, 0.036)), 0.4)
    c = metal((0.6, 0.3, 0.14), (0.25, 0.1, 0.04), 0.4)
    corners(c, 0.4)
    words("LOG", 0.42, 0.01, c, (0.05, 0.1, 0.41), (0, 0, 0))
    for y in (-0.2, 0.42):
        rod((-0.35, y, 0.405), (0.45, y, 0.405), 0.012, c)
    return 50, 0.35


# ---- The game itself ----

def exit():
    leaf, R, S = arch(True)
    box((2 * R, 0.02, S + R), (0, 0.27, (S + R) / 2), paint((0.012, 0.014, 0.02), 1), 0)
    oak = wood(*OAK, (8, 8, 1))
    def door():
        n = 5
        for i in range(n):
            x = 2 * R * (i + 0.5) / n
            h = S + math.sqrt(max(0.02, R * R - (x - R) ** 2)) - 0.06
            box((2 * R / n - 0.012, 0.07, h), (x, 0, h / 2 + 0.05), oak, 0.012)
        i_ = metal(*IRON, 0.4)
        for z in (0.35, 1.05):
            box((1.05, 0.03, 0.09), (0.55, -0.045, z), i_, 0.01)
        ring(0.075, 0.018, i_, (1.02, -0.08, 0.72), (pi / 2, 0, 0))
    put(door, (-R, -0.02, 0), (0, 0, -1.0))
    put(lambda: arrow(gold_(), (0, 0, 0)), (0.22, -0.75, 0.5), (0, 0, 0), 1.0)
    return 10, 0.12


def exitn():
    leaf, R, S = arch(False)
    slab(leaf, 0.08, paint((0.035, 0.12, 0.33), 0.5, spots=0.2), (0, 0.05, 0), (pi / 2, 0, 0), 0.01)
    trim = paint((0.07, 0.22, 0.5), 0.45, spots=0.15)
    for x in (-0.31, 0.31):
        for z, h in ((0.36, 0.5), (0.98, 0.6)):
            box((0.44, 0.06, h), (x, -0.0, z), trim, 0.025)
    box((0.035, 0.05, S + R - 0.08), (0, 0.0, (S + R) / 2 + 0.03), trim, 0.01)
    slab([(0.5 * math.cos(pi * i / 20), 0.38 * math.sin(pi * i / 20)) for i in range(21)], 0.06, trim, (0, -0.0, 1.17), (pi / 2, 0, 0), 0.02)
    b = brass_()
    ball(0.06, b, (0.09, -0.1, 0.68))
    box((0.1, 0.03, 0.2), (0.09, -0.04, 0.68), b, 0.01)
    return 10, 0.12


def load():
    return disk(True)


def save():
    return disk(False)


def sound():
    b = gold_()
    def trumpet():
        lathe([(0.45, 0), (0.44, 0.02), (0.3, 0.14), (0.18, 0.32), (0.1, 0.6), (0.06, 0.9), (0.05, 1.0), (0.04, 1.0), (0.09, 0.6), (0.17, 0.32), (0.29, 0.14), (0.43, 0.02)], b)
        bend = lambda x0, x1, z, s: [((x0 + x1) / 2 + (x0 - x1) / 2 * math.cos(a), 0, z + s * abs(x1 - x0) / 2 * math.sin(a)) for a in [pi * i / 16 for i in range(17)]]
        tube([(0, 0, 0.95), (0, 0, 1.6)] + bend(0, 0.26, 1.65, 1) + [(0.26, 0, 1.6), (0.26, 0, 0.75)] + bend(0.26, 0.13, 0.7, -1) + [(0.13, 0.0, 0.75), (0.13, 0, 2.0)], 0.042, b)
        rod((0.13, 0, 2.0), (0.13, 0, 2.1), 0.04, b, 0.09)
        for x, z in ((0, 1.2), (0.26, 1.2), (0, 0.95)):
            rod((x, 0, z - 0.04), (x, 0, z + 0.04), 0.06, b)
        c = cloth((0.42, 0.012, 0.012), (0.22, 0.006, 0.006))
        rope((0.0, -0.03, 1.32), (0.26, -0.03, 1.32), 0.05, c, 3)
    put(trumpet, (-0.65, 0.1, 0))
    def drum():
        lathe([(0, 0.05), (0.5, 0.05), (0.5, 0.95), (0, 0.95)], paint((0.4, 0.02, 0.015), 0.4, coat=0.3))
        for z in (0.08, 0.92):
            lathe([(0.5, z - 0.08), (0.545, z - 0.08), (0.545, z + 0.08), (0.5, z + 0.08)], b)
        lathe([(0.5, 0.985), (0.49, 0.99), (0, 0.99)], cloth((0.8, 0.7, 0.52), (0.62, 0.5, 0.33)))
        r = cloth((0.8, 0.72, 0.55), (0.6, 0.5, 0.33))
        n = 14
        for i in range(n):
            a, c = 2 * pi * i / n, 2 * pi * (i + 0.5) / n
            e = 2 * pi * (i + 1) / n
            p = lambda q, z: (0.53 * math.cos(q), 0.53 * math.sin(q), z)
            rod(p(a, 0.86), p(c, 0.14), 0.014, r)
            rod(p(c, 0.14), p(e, 0.86), 0.014, r)
        w = wood((0.05, 0.02, 0.01), (0.22, 0.1, 0.04), (6, 6, 6))
        for x0, y0, x1, y1 in ((-0.55, -0.25, 0.4, 0.2), (0.6, -0.35, -0.3, 0.15)):
            rod((x0, y0, 1.03), (x1, y1, 1.05), 0.032, w, 0.02)
            ball(0.05, w, (x1, y1, 1.055), (1.3, 1, 1))
    put(drum, (0.42, -0.2, 0))
    return 24, 0.0


def detail():
    red = cloth((0.42, 0.015, 0.012), (0.2, 0.006, 0.006))
    d = Vector((1, -1, 0)).normalized()
    m = Vector((-0.12, 0.1, 0))
    lift = lambda p, z: (p.x, p.y, z)
    rope(lift(m - d * 1.25, 0.08), lift(m - d * 0.6, 0.08), 0.075, red, 5)
    rope(lift(m + d * 0.6, 0.08), lift(m + d * 1.45, 0.08), 0.075, red, 6)
    rope(lift(m - d * 0.62, 0.2), lift(m + d * 0.62, 0.2), 0.2, red, 1.9)
    b = brass_()
    ring(0.68, 0.06, b, lift(m, 0.42))
    lathe([(0, 0.06), (0.3, 0.05), (0.66, 0.0), (0.3, -0.05), (0, -0.06)], paint((0.3, 0.4, 0.45), 0.02, 0, 0, 0.05), lift(m, 0.42))
    h = Vector((1, 0.75, 0)).normalized()
    rod(lift(m + h * 0.7, 0.42), lift(m + h * 0.9, 0.42), 0.055, b)
    o = tube([lift(m + h * (0.88 + 0.65 * i / 12), 0.42) for i in range(13)], lambda t: 0.075 + 0.035 * math.sin(pi * t), wood((0.05, 0.02, 0.008), (0.26, 0.11, 0.04), (3, 3, 3), 0.3), 24)
    return 66, 0.0


def optbut():
    oak, b = wood(*OAK, (1, 8, 8)), brass_()
    box((2.1, 0.22, 1.75), (0, 0, 0.9), oak, 0.05)
    for x in (-1, 1):
        box((0.14, 0.3, 1.85), (x * 1.05, 0, 0.92), wood(*OAK, (8, 8, 1)), 0.03)
    slot, i_ = paint((0.01, 0.008, 0.006), 0.9), metal(*IRON, 0.35)
    for z, at in ((1.38, 0.42), (0.9, -0.3), (0.42, 0.12)):
        box((1.62, 0.03, 0.1), (0, -0.1, z), slot, 0.01)
        rope((-0.8, -0.14, z), (0.8, -0.14, z), 0.04, gold_(), 16)
        for k in range(9):
            box((0.018, 0.02, 0.07), (-0.72 + 0.18 * k, -0.115, z - 0.13), b, 0)
        box((0.15, 0.17, 0.3), (at, -0.2, z), steel(), 0.04)
        box((0.02, 0.02, 0.24), (at, -0.29, z), i_, 0.005)
    return 10, 0.22


def new():
    words("NEW", 1.3, 0.13, paint((0.015, 0.07, 0.36), 0.3, 0.2, 0.4), (0, 0, 0.5), (pi / 2, 0, 0))
    g = gold_()
    rod((-1.35, 0, 0.0), (1.35, 0, 0.0), 0.05, g)
    rod((-1.35, 0, 1.05), (1.35, 0, 1.05), 0.05, g)
    for x in (-1.35, 1.35):
        for z in (0, 1.05):
            ball(0.09, g, (x, 0, z))
    return 10, 0.18


def wait():
    oak, b = wood((0.04, 0.015, 0.006), (0.17, 0.075, 0.028), (2, 9, 9), 0.4), brass_()
    for z in (0.0, 1.88):
        lathe([(0, 0), (0.62, 0), (0.66, 0.04), (0.66, 0.1), (0.6, 0.14), (0, 0.14)], oak, (0, 0, z))
    for i in range(4):
        a = pi / 4 + i * pi / 2 + 0.35
        x, y = 0.54 * math.cos(a), 0.54 * math.sin(a)
        lathe([(0.03, 0.14), (0.055, 0.2), (0.03, 0.3), (0.045, 0.7), (0.065, 1.0), (0.045, 1.3), (0.03, 1.72), (0.055, 1.82), (0.03, 1.88)], b, (x, y, 0), steps=24)
    wide = lambda z: 0.05 + 0.38 * abs(math.sin(pi * (z - 0.14) / 0.87)) ** 0.7
    line = [(wide(0.16 + 1.7 * i / 60), 0.16 + 1.7 * i / 60) for i in range(61)]
    lathe(line, paint((0.6, 0.8, 0.95), 0.03, 0, 1.0, 0.2))
    s = paint((0.72, 0.5, 0.24), 0.9, spots=0.3, grain=40)
    lathe([(0, 0.17)] + [(wide(0.17 + 0.03 * i) * 0.94, 0.17 + 0.03 * i) for i in range(9)] + [(0.2, 0.55), (0, 0.66)], s)
    lathe([(0, 1.03)] + [(wide(1.03 + 0.04 * i) * 0.94, 1.03 + 0.04 * i) for i in range(1, 12)] + [(0.15, 1.42), (0, 1.36)], s)
    rod((0, 0, 0.6), (0, 0, 1.05), 0.012, s)
    return 12, 0.0


def ani():
    def colour(u, v):
        for k in range(9):
            if abs(v - (k + 0.5) / 9) < 0.028 and (0.045 < u < 0.125 or 0.875 < u < 0.955):
                return (0, 0, 0, 0)
        if 0.18 < u < 0.82:
            q = v * 3 % 1
            if 0.06 < q < 0.94:
                q = (q - 0.06) / 0.88
                x = (u - 0.18) / 0.64
                if q < 0.36 + 0.03 * math.sin(x * 25):
                    return (0.04, 0.16 + 0.1 * q, 0.36)
                if (x - 0.5) ** 2 + (q - 0.62) ** 2 < 0.02:
                    return (1.0, 0.86, 0.5)
                return (0.1 + 0.5 * (1 - q), 0.36 + 0.3 * (1 - q), 0.75)
        return (0.045, 0.04, 0.045)
    m = picture(200, 560, colour, 0.3)
    sheet(lambda u, v: ((2 * u - 1) * 0.6, 0.22 * math.sin(2 * pi * v), 0.05 + 2.1 * v), m, 10, 120, 0)
    return 10, 0.35


def mmenu():
    g, oak = gold_(), wood((0.16, 0.06, 0.03), (0.4, 0.18, 0.09), (1, 8, 8))
    box((2.1, 0.1, 2.1), (0, 0, 1.05), oak, 0.02)
    for x, z, w, h in ((0, 0.06, 2.2, 0.14), (0, 2.04, 2.2, 0.14), (-1.03, 1.05, 0.14, 2.1), (1.03, 1.05, 0.14, 2.1), (0, 0.9, 0.09, 1.7), (0, 1.62, 2.0, 0.07)):
        box((w, 0.2, h), (x, -0.03, z), g, 0.035)
    col = [(0.5, 0.01, 0.01), (0.02, 0.06, 0.5), (0.02, 0.3, 0.05)]
    for i in range(9):
        t = -1.03 + 2.06 * i / 8
        m = paint(col[i % 3], 0.08, 0.4, 1)
        for p in ((t, 0.06), (t, 2.04), (-1.03, 1.05 + t * 0.96), (1.03, 1.05 + t * 0.96)):
            ball(0.055, m, (p[0], -0.14, p[1]))
    ink = paint((0.03, 0.015, 0.01), 0.8)
    c = [(0.75, 0.5, 0.1), (0.05, 0.2, 0.5), (0.6, 0.6, 0.58), (0.03, 0.3, 0.07), (0.5, 0.02, 0.02), (0.35, 0.16, 0.05)]
    for i in range(6):
        x, z = (-0.72, 0.28)[i % 2], 1.32 - 0.43 * (i // 2)
        box((0.32, 0.1, 0.32), (x, -0.07, z), brass_(), 0.03)
        box((0.23, 0.06, 0.23), (x, -0.11, z), paint(c[i], 0.4), 0.02)
        box((0.32, 0.03, 0.055), (x + 0.42, -0.06, z), ink, 0.01)
    for x in (-0.72, -0.4, 0.4, 0.72):
        box((0.2, 0.08, 0.2), (x, -0.07, 1.83), paint(c[int(x * 10) % 6], 0.4), 0.03)
    return 8, 0.2


# ---- Flags ----

def flag(colour):
    m = picture(420, 280, colour)
    def shape(u, v):
        return (-0.72 + 1.75 * u, 0.13 * math.sin(6.5 * u + 0.6 * v) * u ** 0.6, 1.2 + 1.15 * v - 0.1 * u * u + 0.02 * math.sin(7 * u))
    sheet(shape, m, 90, 40, 0.01)
    w = wood(*OAK, (8, 8, 1), 0.4)
    rod((-0.77, 0, 0), (-0.77, 0, 2.5), 0.05, w, 0.038)
    g = gold_()
    lathe([(0, 0), (0.05, 0), (0.05, 0.03), (0.03, 0.05), (0.085, 0.13), (0.06, 0.2), (0, 0.27)], g, (-0.77, 0, 2.48), steps=32)
    for z in (1.24, 2.31):
        ring(0.05, 0.016, cloth((0.7, 0.6, 0.4), (0.5, 0.4, 0.25)), (-0.77, 0, z))
    return 8, 0.12


def engflg():
    red, white, blue = (0.72, 0.06, 0.08), (0.93, 0.91, 0.86), (0.05, 0.1, 0.42)
    def colour(u, v):
        x, y = (u - 0.5) * 1.5, v - 0.5
        d = min(abs(x), abs(y))
        if d < 0.095:
            return red
        if d < 0.15 or abs(abs(x) / 1.5 - abs(y)) < 0.095:
            return white
        return blue
    return flag(colour)


def frflg():
    def lily(x, y):
        if (x / 0.032) ** 2 + ((y - 0.02) / 0.095) ** 2 < 1:
            return True
        if abs(x) < 0.058 and abs(y + 0.032) < 0.012:
            return True
        q = abs(x) - 0.04
        r = math.hypot(q - 0.012, (y - 0.012) * 0.85)
        if 0.016 < r < 0.042 and (y > -0.005 or q < 0.0) and q > -0.03:
            return True
        return abs(x) < 0.05 * (-y / 0.09) and -0.09 < y < -0.03
    def colour(u, v):
        x, y = u * 1.5, v
        for i in range(4):
            for j in range(3):
                if i % 2 and j == 2:
                    continue
                if lily(x - 0.24 - 0.34 * i, y - (0.2 + 0.3 * j + (0.15 if i % 2 else 0))):
                    return (0.78, 0.5, 0.08)
        return (0.94, 0.92, 0.87)
    return flag(colour)


def spflg():
    red, gold = (0.68, 0.05, 0.06), (0.9, 0.68, 0.12)
    def colour(u, v):
        if v < 0.25 or v > 0.75:
            return red
        x, y = u * 1.5 - 0.48, v - 0.5  # a castle
        if abs(x) < 0.13 and -0.16 < y < 0.03 and not (abs(x) < 0.035 and y < -0.05):
            return red
        for t, h in ((-0.1, 0.1), (0, 0.17), (0.1, 0.1)):
            if abs(x - t) < 0.038 and 0 < y < h and not (y > h - 0.03 and abs(x - t) < 0.013):
                return red
        return gold
    return flag(colour)


def duflg():
    return flag(lambda u, v: (0.05, 0.12, 0.42) if v < 1 / 3 else (0.93, 0.91, 0.86) if v < 2 / 3 else (0.72, 0.08, 0.07))


def pirflg():
    def colour(u, v):
        x, y = (u - 0.5) * 1.5, v - 0.5
        bone, black = (0.9, 0.87, 0.78), (0.035, 0.033, 0.035)
        p = y - 0.1
        for s in (-1, 1):
            if (x - s * 0.075) ** 2 + (p - 0.005) ** 2 < 0.0021:
                return black
        if abs(x) < 0.022 * (1 - (p + 0.05) / 0.045 * 0.5) and -0.095 < p < -0.05:
            return black
        if (x / 0.185) ** 2 + ((p - 0.05) / 0.2) ** 2 < 1:
            return bone
        if abs(x) < 0.1 and -0.215 < p <= -0.1:
            return black if p < -0.14 and (x + 0.1) % 0.05 < 0.009 else bone
        for s in (-1, 1):
            a, b = 0.88 * x + s * 0.47 * (y + 0.24), -s * 0.47 * x + 0.88 * (y + 0.24)
            if abs(b) < 0.026 and abs(a) < 0.38:
                return bone
            if any((abs(a) - 0.39) ** 2 + (b - t) ** 2 < 0.0013 for t in (-0.03, 0.03)):
                return bone
        return black
    return flag(colour)


def heroflg():
    return flag(lambda u, v: (0.42, 0.42, 0.42))


def fit(up, turn, out, **more):
    """Looks from `up` degrees above the ground, at a distance where everything can be seen."""
    d = Vector((math.sin(turn), -math.cos(turn), math.tan(math.radians(up))))
    q = (-d).to_track_quat("-Z", "Y")
    x, y, g = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)), bpy.context.evaluated_depsgraph_get()
    p = []
    for o in bpy.data.objects:
        if o.type in ("MESH", "FONT"):
            e = o.evaluated_get(g)
            m = e.to_mesh()
            p += [e.matrix_world @ v.co for v in m.vertices]
            e.to_mesh_clear()
    a, b, z = [v.dot(x) for v in p], [v.dot(y) for v in p], [v.dot(d.normalized()) for v in p]
    middle = x * (max(a) + min(a)) / 2 + y * (max(b) + min(b)) / 2 + d.normalized() * (max(z) + min(z)) / 2
    size = max(max(a) - min(a), max(b) - min(b)) * 1.12
    far = 9 / d.length
    scene(middle, far, far * d.z, turn, size, out, size / 2.5, **more)


OTHERS = """balls hull sails info letter shop verf coldst diofmon diofsun exit exitn jewel load save pistol powder sound
cacao coffee cotton leather linen orug sugar tobacco detail dyes food knife mahog mfood shipslg sword rum cuiras optbut
new wait cloth ani engflg frflg spflg duflg slbook diary trade pirflg heroflg mmenu""".split()
SIX = ["money", "bag", "cannon", "ship", "map", "wine"]

if __name__ == "__main__":
    for name in ARGS[1:] or SIX + OTHERS:
        clear()
        view = globals()["cloth_" if name == "cloth" else name]()
        bpy.context.view_layer.update()
        if len(view) == 2:
            fit(*view, f"{ARGS[0]}/{name}.png")
        else:
            scene(*view, f"{ARGS[0]}/{name}.png")
