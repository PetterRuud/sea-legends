# The golden chain with stones round the map of a battle with "New graphics", as pieces that can be laid one after the other for a frame of any width:
#   blender -b --factory-startup -P art/battle_map_frame.py -- <picture>
# One unit is a pixel of the original's 640x480, PIXELS of the picture. All shapes are made here by number. art/battle_map.py cuts it (PLACES) and lays the shadow.
import bpy, math, sys

PIXELS, SIZE = 6, 176
RUN, HIGH = 72, 12  # how long a piece of the chain is, and the room it has across
# Where the pieces lie in the picture, x, y, width, height: chain and chain with the blue stone, along and down; the corner; the big stone at the top and at the bottom.
PLACES = {'along': (0, 0, RUN, HIGH), 'along_blue': (80, 0, RUN, HIGH), 'down': (0, 80, HIGH, RUN), 'down_blue': (20, 80, HIGH, RUN), 'corner': (40, 20, 20, 20), 'top': (70, 20, 60, 30), 'bottom': (70, 60, 60, 30)}


def material(name, colour, rough, metal=0, coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*colour, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; return m


def stone(name, colour, glow):  # light gathers in a polished stone on the side away from the lamp
    m = material(name, colour, .07, 0, 1); n, links = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; g = n.new('ShaderNodeNewGeometry'); d = n.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'
    d.inputs[1].default_value = (.62, -.62, .48); links.new(g.outputs['Normal'], d.inputs[0]); r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = .35; r.inputs[2].default_value = 1; r.inputs[4].default_value = 1
    links.new(d.outputs['Value'], r.inputs[0]); b.inputs['Emission Color'].default_value = (*glow, 1); links.new(r.outputs[0], b.inputs['Emission Strength']); return m


def mesh(make, m, **how):
    make(**how); o = bpy.context.object; me = o.data; me.shade_smooth(); me.materials.append(m); bpy.data.objects.remove(o); return me


def link(gold):  # a gold wire in the shape of an S
    c = bpy.data.curves.new('s', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .4; c.bevel_resolution = 4; s = c.splines.new('NURBS')
    points = [(-2.7, .9, 0), (-3.2, -.5, .1), (-2.2, -1.35, .35), (-1, -.7, .7), (0, 0, .9), (1, .7, .7), (2.2, 1.35, .35), (3.2, .5, .1), (2.7, -.9, 0)]; s.points.add(len(points) - 1)
    for a, p in zip(s.points, points): a.co = (*p, 1); a.radius = 1
    s.points[0].radius = s.points[-1].radius = .75; s.use_endpoint_u = True; s.order_u = 4; o = bpy.data.objects.new('s', c); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.materials.clear(); me.materials.append(gold); me.shade_smooth(); return me


bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
gold = material('gold', (1, .62, .20), .24, 1); dark = material('dark', (.34, .16, .045), .5, .75)
ball_of, ring_of = bpy.ops.mesh.primitive_uv_sphere_add, bpy.ops.mesh.primitive_torus_add
STONE = {k: mesh(ball_of, stone(k, c, g), segments=28, ring_count=16, radius=1) for k, c, g in (('red', (.55, .004, .004), (.75, .03, .02)), ('green', (.01, .17, .02), (.04, .45, .06)), ('blue', (.003, .025, .55), (.03, .16, .9)))}
ball = mesh(ball_of, gold, segments=20, ring_count=12, radius=1); back = mesh(ball_of, dark, segments=16, ring_count=8, radius=1); links = link(gold)
ring = mesh(ring_of, gold, major_radius=1, minor_radius=.26, major_segments=28, minor_segments=10); thin = mesh(ring_of, gold, major_radius=1, minor_radius=.17, major_segments=40, minor_segments=10)


def put(me, x, y, z, sx, sy, sz, turn=(0, 0, 0)):
    o = bpy.data.objects.new('o', me); sc.collection.objects.link(o); o.location = (x, -y, z); o.scale = (sx, sy, sz); o.rotation_euler = turn


def chain(x0, y0, blue, down):  # one piece, and as much of its neighbours that its ends are right
    def at(me, s, z, long, wide, high, turn=0, upright=False):
        x, y = (x0 + HIGH / 2, y0 + s) if down else (x0 + s, y0 + HIGH / 2); q = turn + (-math.pi / 2 if down else 0)
        put(me, x, y, z, long, wide, high, (0, math.pi / 2, q) if upright else (0, 0, q))
    stones = [(15, 'red'), (36, 'blue'), (57, 'red')] if blue else [(18, 'green'), (54, 'red')]; ends = []
    at(back, RUN / 2, -.2, RUN * .56, 2, .55); 
    for i in range(12): at(back, RUN * i / 11, -.25, 4.5, 1.7, .5)
    for s, k in stones:
        if k == 'green': at(STONE[k], s, 1, 2.4, 1.35, 1.2); at(thin, s, .7, 2.75, 1.75, 1.4); ends.append((s - 3.4, s + 3.4))
        if k == 'blue':
            at(STONE[k], s, 1.2, 5.2, 2.4, 2); at(thin, s, .7, 5.7, 2.9, 1.8); ends.append((s - 10.5, s + 10.5))
            for d in (-1, 1): at(ball, s + d * 8.2, .4, 2.4, 1.1, 1); at(ball, s + d * 10.6, .3, 1.1, .8, .8)
        if k == 'red':
            at(STONE[k], s, 1.2, 2.5, 2, 1.7); at(thin, s, .7, 2.8, 2.3, 1.6); ends.append((s - 9.6, s + 9.6))
            for d in (-1, 1):
                for j in range(4): at(ring, s + d * (4.1 + 1.45 * j), .6, 1.5, 1.5, 1.5, 0, True)
    place = 0
    for a, b in ends + [(RUN, RUN)]:
        room = a - place
        if room > 2.5:
            n = max(1, round(room / 7.6)); w = room / n
            for j in range(n):
                at(links, place + w * (j + .5), .45, w / 7.2, 1.12 * (1 if j % 2 else -1), 1)
                if j: at(ball, place + w * j, .7, .85, 1.5, 1.1)
        place = max(place, b)
    for s in (0, RUN): at(ball, s, .7, .85, 1.5, 1.1)


def rose(x, y, r, colour, z=0):  # a round stone in a gold setting
    put(STONE[colour], x, y, .35 * r + z, r * .8, r * .8, r * .62); put(ring, x, y, .8 + z, r * 1.02, r * 1.02, r); put(thin, x, y, .4 + z, r * 1.36, r * 1.36, r * .9)


for name, (x, y, w, h) in PLACES.items():
    if h == HIGH or w == HIGH: chain(x, y, name.endswith('blue'), w == HIGH)
    elif name == 'corner': rose(x + w / 2, y + h / 2, 3, 'blue')
    else:
        put(back, x + w / 2, y + h / 2, -.2, 21, 1.9, .5); rose(x + w / 2, y + h / 2, 6, 'red', .4)
        for d in (-1, 1): rose(x + w / 2 + d * 11.6, y + h / 2 + (-2.3 if name == 'top' else 2.3), 2.9, 'blue')

light = bpy.data.lights.new('key', 'AREA'); light.shape = 'DISK'; light.size = 900; light.energy = 1.15e8; light.color = (1, .96, .9); o = bpy.data.objects.new('key', light); sc.collection.objects.link(o)
from mathutils import Vector
o.location = (-2600 + SIZE / 2, 2300 - SIZE / 2, 1700); o.rotation_euler = (Vector((SIZE / 2, -SIZE / 2, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler()
# A room to be mirrored in the gold: light above, dark below.
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True; nt = world.node_tree; bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = .5; new = nt.nodes.new
g, tc, mp, ramp = new('ShaderNodeTexGradient'), new('ShaderNodeTexCoord'), new('ShaderNodeMapping'), new('ShaderNodeValToRGB'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(50))
for a, b in ((tc.outputs['Generated'], mp.inputs[0]), (mp.outputs[0], g.inputs[0]), (g.outputs[0], ramp.inputs[0]), (ramp.outputs[0], bg.inputs[0])): nt.links.new(a, b)
for e, c, at in zip(ramp.color_ramp.elements, ((.25, .22, .2, 1), (1.5, 1.4, 1.3, 1)), (.1, .9)): e.color = c; e.position = at
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = SIZE; c.clip_end = 1000; eye = bpy.data.objects.new('c', c); sc.collection.objects.link(eye); eye.location = (SIZE / 2, -SIZE / 2, 200); sc.camera = eye
r = sc.render; r.resolution_x = r.resolution_y = SIZE * PIXELS; r.film_transparent = True; r.engine = 'CYCLES'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '16'; sc.view_settings.view_transform = 'Standard'; sc.cycles.samples = 256; sc.cycles.use_denoising = True
try:
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; sc.cycles.device = 'GPU'
except Exception as e: print(e)
r.filepath = sys.argv[sys.argv.index('--') + 1]; bpy.ops.render.render(write_still=True)
