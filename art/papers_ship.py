# The ship in the book at the start of "New graphics": the port's own frigate from the side, transparent around it, for art/papers.py.
#   blender -b --factory-startup -P art/papers_ship.py -- <folder>
# writes <folder>/ship.png
import bpy, bmesh, os, re, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); SHIPS = os.path.join(HERE, '..', 'game', 'data', 'ships'); OUT = sys.argv[sys.argv.index('--') + 1]
PIXELS = 24  # for a metre
LIGHT = float(re.search(r'\tfrigate = \{strength = ([\d.]+)', open(os.path.join(HERE, '..', 'game', 'src', 'new_ships.gd')).read())[1]) / 3  # as light as in the game: the light here is three times that there
PLAIN = {'wood': (.23, .12, .055), 'oar': (.23, .12, .055), 'rope': (.05, .035, .025), 'flag': (.35, .35, .34), 'pennant': (.35, .35, .34), 'lamp': (.4, .25, .08)}

def picture(m, file): t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(SHIPS, file), check_existing=True); t.image.alpha_mode = 'CHANNEL_PACKED'; return t

def apart(o):  # the normals of sails and flags point away from the side that they face, which Cycles shows black: they are counted anew
	bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.mesh.separate(type='MATERIAL'); parts = list(bpy.context.selected_objects)
	for q in parts:
		used = q.data.materials[q.data.polygons[0].material_index].name.split('.')[0] if q.data.polygons else ''; own = q.data.attributes.get('custom_normal')
		if used in ('sail', 'flag', 'pennant') and own: q.data.attributes.remove(own)
	return parts

def dress(o):
	for slot in o.material_slots:
		name = slot.material.name.split('.')[0]; m = bpy.data.materials.new(name + '_'); m.use_nodes = True; nodes, links = m.node_tree.nodes, m.node_tree.links; p = nodes['Principled BSDF']; p.inputs['Roughness'].default_value = .8; p.inputs['Specular IOR Level'].default_value = .2; slot.material = m
		if name == 'hull': light = nodes.new('ShaderNodeVectorMath'); light.operation = 'SCALE'; light.inputs['Scale'].default_value = LIGHT; links.new(picture(m, 'frigate_colour.webp').outputs[0], light.inputs[0]); links.new(light.outputs[0], p.inputs['Base Color'])
		elif name == 'sail': links.new(picture(m, 'canvas.webp').outputs[0], p.inputs['Base Color'])
		elif name in PLAIN: p.inputs['Base Color'].default_value = (*PLAIN[name], 1)
		else: links.new(nodes.new('ShaderNodeBsdfTransparent').outputs[0], nodes['Material Output'].inputs['Surface'])  # foam and glow

bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=os.path.join(SHIPS, 'frigate.glb')); parts = [q for o in [o for o in s.objects if o.type == 'MESH'] for q in apart(o)]; [dress(o) for o in parts]; bpy.context.view_layer.update()
for o in parts:  # nothing below the water
	b = bmesh.new(); b.from_mesh(o.data); turn = o.matrix_world.inverted(); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=turn @ Vector((0, 0, .05)), plane_no=turn.to_3x3() @ Vector((0, 0, 1)), clear_inner=True); b.to_mesh(o.data); b.free()
at = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]; low, high = ([f(p[i] for p in at) for i in range(3)] for f in (min, max)); half = max(high[1] - low[1], high[2] + 1.5) * .53
r = s.render; r.resolution_x = r.resolution_y = int(2 * half * PIXELS / 8 + 1) * 8; r.film_transparent = True; r.engine = 'CYCLES'; s.cycles.samples = 64; s.cycles.use_denoising = True; s.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .85, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
l = bpy.data.lights.new('sun', 'SUN'); l.energy = 4.2; l.color = (1, .93, .8); l.angle = .03; o = bpy.data.objects.new('sun', l); o.rotation_euler = Vector((.75, -.55, .85)).to_track_quat('Z', 'Y').to_euler(); s.collection.objects.link(o)
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 2 * half; c.clip_end = 1000; o = bpy.data.objects.new('c', c); s.collection.objects.link(o); s.camera = o; d = Vector((1, -.42, .05)).normalized(); o.location = Vector((0, (low[1] + high[1]) / 2, (high[2] - 1.5) / 2)) + d * 300; o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
r.filepath = os.path.join(OUT, 'ship.png'); bpy.ops.render.render(write_still=True)
