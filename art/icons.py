"""Renders the menu icons: /Applications/Blender.app/Contents/MacOS/Blender -b -P art/icons.py -- <folder for the pictures> [names]"""
import bpy, bmesh, math, random, sys
from mathutils import Vector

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


def scene(target, distance, height, turn, size, out):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising = 128, True
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 512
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
        d.energy, d.color, d.size = power, colour, wide
        l = bpy.data.objects.new("l", d)
        l.location = t + Vector(at)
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
    s.render.filepath = out
    bpy.ops.render.render(write_still=True)


OAK = ((0.045, 0.018, 0.007), (0.27, 0.125, 0.048))
IRON = ((0.13, 0.13, 0.14), (0.03, 0.028, 0.028))


def money():
    gold = metal((0.95, 0.56, 0.1), (0.6, 0.29, 0.04), 0.3, 3, 0.06)
    rim = [(0, 0), (0.5, 0), (0.52, 0.02), (0.52, 0.09), (0.5, 0.11), (0.43, 0.11), (0.41, 0.085), (0.24, 0.085), (0.22, 0.1), (0.1, 0.105), (0, 0.105)]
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


def wine():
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
        o.location = (0.42, 0.2, 0)
    lathe([(0, 1.4), (0.47, 1.4), (0.47, 1.36)], wood(*OAK), (0.42, 0.2, 0))
    for z in (0.1, 0.42, 1.08, 1.4):
        lathe([(at(z - 0.05), z - 0.05), (at(z - 0.05) + 0.022, z - 0.05), (at(z + 0.05) + 0.022, z + 0.05), (at(z + 0.05), z + 0.05)], hoop, (0.42, 0.2, 0))

    def green(n_, l, p):
        p.inputs["Base Color"].default_value = (0.012, 0.075, 0.02, 1)
        p.inputs["Roughness"].default_value = 0.07
        p.inputs["Transmission Weight"].default_value = 0.35
        p.inputs["Coat Weight"].default_value = 0.6
    glass = material("glass", green)
    where = (-0.58, -0.42, 0)
    lathe([(0, 0.02), (0.27, 0), (0.31, 0.04), (0.315, 0.62), (0.29, 0.75), (0.15, 0.92), (0.1, 1.02), (0.095, 1.27), (0.12, 1.28), (0.12, 1.33), (0.09, 1.35), (0, 1.35)], glass, where)
    lathe([(0.085, 1.33), (0.095, 1.46), (0.08, 1.47), (0, 1.47)], wood((0.25, 0.13, 0.06), (0.6, 0.4, 0.22), (6, 6, 6)), where)
    lathe([(0.3165, 0.2), (0.319, 0.2), (0.319, 0.52), (0.3165, 0.52)], cloth((0.8, 0.64, 0.38), (0.5, 0.35, 0.17)), where)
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


for name in ARGS[1:] or ["money", "bag", "cannon", "ship", "map", "wine"]:
    clear()
    scene(*globals()[name](), f"{ARGS[0]}/{name}.png")
