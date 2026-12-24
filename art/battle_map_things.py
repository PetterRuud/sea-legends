# The ships, the boat, the forts and the houses of the port seen from straight above, for the map of a battle with "New graphics":
#   blender -b --factory-startup -P art/battle_map_things.py -- <folder for the pictures> [names]
# Writes <name>.png, as it looks in light from everywhere, and <name>_way.png, which way its surface faces (red to the right, green to the top of the
# picture). The light from one side is added by game/shaders/battle_map_things.gdshader, as the things turn. The bow, or the front, is at the top.
# art/battle_map.py puts them together. The models are those of game/data/ships and game/data/land; see there for what they are made from.
import bpy, math, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game')
args = sys.argv[sys.argv.index('--') + 1:]; OUT = args[0]; os.makedirs(OUT, exist_ok=True)
SHIPS = ['warship', 'hooker', 'pinnace', 'galleon', 'fluyt', 'pink', 'batship', 'brig', 'frigate', 'wargal']  # in the order of the game
THINGS = SHIPS + ['boat', 'fort_stone', 'fort_tower', 'fort_wood', 'house_0', 'house_1', 'house_2', 'house_3', 'house_4']
SIZE, FILL = 640, .90  # pixels of a picture, and how much of it the thing takes
HIDDEN = ('flag', 'pennant', 'glow', 'foam')  # the map has flags of its own
STAIN = {k: (tuple(map(float, c.split(','))), float(a), float(s)) for k, c, a, s in re.findall(r"^\t(\w+) = \{stain = Color\(([^)]*)\), stained = ([\d.]+), strength = ([\d.]+)", open(f'{ROOT}/src/new_ships.gd').read(), re.M)}


def linear(c): return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def picture(m, file):
    n = m.node_tree.nodes; t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{ROOT}/data/{file}', check_existing=True); t.image.alpha_mode = 'CHANNEL_PACKED'; return t


def dress(slot, thing):
    name = slot.material.name.split('.')[0]; m = bpy.data.materials.new(name + '_'); m.use_nodes = True; n, links = m.node_tree.nodes, m.node_tree.links; p = n['Principled BSDF']; p.inputs['Roughness'].default_value = .9; p.inputs['Specular IOR Level'].default_value = .1; colour = p.inputs['Base Color']
    if name == 'hull':  # as ship_hull.gdshader does it, without the paint
        stain, much, strong = STAIN[thing]; t = picture(m, f"ships/{'pinnace' if thing in ('batship', 'pinnace', 'frigate') else 'dutch'}_colour.webp"); grey = n.new('ShaderNodeRGBToBW'); links.new(t.outputs[0], grey.inputs[0])
        wood = n.new('ShaderNodeVectorMath'); wood.operation = 'SCALE'; wood.inputs[0].default_value = tuple(4.5 * v for v in linear(stain)); links.new(grey.outputs[0], wood.inputs['Scale'])
        mix = n.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[0].default_value = much; links.new(t.outputs[0], mix.inputs[6]); links.new(wood.outputs[0], mix.inputs[7])
        light = n.new('ShaderNodeVectorMath'); light.operation = 'SCALE'; light.inputs['Scale'].default_value = .55 + .55 * strong; links.new(mix.outputs[2], light.inputs[0]); links.new(light.outputs[0], colour)
    elif name == 'sail': links.new(picture(m, 'ships/canvas.webp').outputs[0], colour)
    elif name == 'crew': links.new(picture(m, 'ships/boat_crew.webp').outputs[0], colour)
    elif name == 'land': links.new(picture(m, 'land/buildings_color.webp').outputs[0], colour)
    else: colour.default_value = (*{'rope': (.05, .035, .025), 'lamp': (.4, .25, .08), 'oar': (.36, .22, .11)}.get(name, (.27, .15, .07)), 1)
    slot.material = m


def show(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; land = name.startswith(('fort', 'house'))
    bpy.ops.import_scene.gltf(filepath=f"{ROOT}/data/{'land/buildings' if land else 'ships/' + name}.glb")
    for o in [o for o in sc.objects if o.type == 'MESH' and land and o.name.split('.')[0] != name]: bpy.data.objects.remove(o)
    for o in [o for o in sc.objects if o.type == 'MESH']:  # one for each material, as some are not shown
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.mesh.separate(type='MATERIAL')
    for o in [o for o in sc.objects if o.type == 'MESH']:
        kind = o.material_slots[o.data.polygons[0].material_index].material.name.split('.')[0]
        if kind in HIDDEN: bpy.data.objects.remove(o); continue
        if kind == 'sail' and 'custom_normal' in o.data.attributes: o.data.attributes.remove(o.data.attributes['custom_normal'])  # they face the other way in Blender
        for s in o.material_slots: dress(s, name)
        if land: o.location = (0, 0, 0)
    bpy.context.view_layer.update(); parts = [o for o in sc.objects if o.type == 'MESH']
    at = [[(o.matrix_world @ v.co)[i] for o in parts for v in o.data.vertices] for i in range(3)]; lo, hi = [min(a) for a in at], [max(a) for a in at]; wide, long = hi[0] - lo[0], hi[1] - lo[1]
    print('SIZE', name, round(wide, 2), round(long, 2), 'metres')
    r = sc.render; r.resolution_x = r.resolution_y = SIZE; r.film_transparent = True; r.engine = 'CYCLES'; r.image_settings.color_mode = 'RGBA'; r.image_settings.color_depth = '16'; sc.view_settings.view_transform = 'Standard'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
    try:
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', True) for d in p.devices]; sc.cycles.device = 'GPU'
    except Exception as e: print(e)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.95, .97, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .85
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 1.5; sun.angle = 1.6; sc.collection.objects.link(bpy.data.objects.new('sun', sun))
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = max(wide, long) / FILL; c.clip_end = 1000; eye = bpy.data.objects.new('c', c); eye.location = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 300); sc.collection.objects.link(eye); sc.camera = eye
    r.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
    m = bpy.data.materials.new('way'); m.use_nodes = True; n, links = m.node_tree.nodes, m.node_tree.links; e = n.new('ShaderNodeEmission'); g = n.new('ShaderNodeNewGeometry'); links.new(e.outputs[0], n['Material Output'].inputs[0])
    up = n.new('ShaderNodeSeparateXYZ'); links.new(g.outputs['Normal'], up.inputs[0]); sign = n.new('ShaderNodeMath'); sign.operation = 'SIGN'; links.new(up.outputs[2], sign.inputs[0])  # thin things are seen from both sides
    turn = n.new('ShaderNodeVectorMath'); turn.operation = 'SCALE'; links.new(g.outputs['Normal'], turn.inputs[0]); links.new(sign.outputs[0], turn.inputs['Scale'])
    q = n.new('ShaderNodeVectorMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = q.inputs[2].default_value = (.5, .5, .5); links.new(turn.outputs[0], q.inputs[0]); links.new(q.outputs[0], e.inputs[0])
    for o in parts:
        for s in o.material_slots: s.material = m
    sc.view_settings.view_transform = 'Raw'; sc.cycles.samples = 32; sc.cycles.use_denoising = False; r.filepath = f'{OUT}/{name}_way.png'; bpy.ops.render.render(write_still=True)


for name in args[1:] or THINGS: show(name)
