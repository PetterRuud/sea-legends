# The pictures of ships and forts on the instruments of a battle for "New graphics": game/data/panels/ship_*.webp, fort_*.webp, top.webp, stern.webp and ships.json.
# Everything is a picture of our own models in game/data/ships and game/data/land, in the colours of game/src/new_ships.gd. Two steps:
#   blender -b --factory-startup -P art/panel_ships.py -- <folder for the parts> [class ...] [forts] [top]     renders them, the bow to the left
#   uv run --with numpy,pillow python art/panel_ships.py <folder of the parts>                                 packs them into game/data/panels
# A ship is the picture of hull, masts and ropes, and one for each sail when it is set and when it is rolled up on its yard. Whoever draws them puts the sails
# over the ship in the order of "draw", from far to near. Their numbers are the order in which the original sets them, which is that of its own pictures.
import json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '../game/data/'); OUT = DATA + 'panels/'
WIDE = dict(warship=640, hooker=520, pinnace=670, galleon=660, fluyt=620, pink=410, batship=590, brig=545, frigate=620, wargal=645)  # pixels; 7.2 are one of the original's 146 across the plate
# m1.0: mast 1 (from the bow), its lowest square sail; p sprit, l lateen, g gaff, j jib or staysail, as they are listed in ships.py; + is the upper part of a sail, - the lower one.
ORDER = dict(
	warship='p0 l0 p1 m1.0 m0.0 m1.1 m0.1 m2.0 m1.2 m0.2 m2.1 m1.3 m0.3', hooker='j0 g1 g0 j1 j2 m0.0- m1.0 m0.0+', pinnace='j1 j0 l0 m1.0 m0.0 m1.1 m0.1 m1.2 m2.0 m0.2 p0 p1',
	galleon='p0 l0 l1 m1.0 m0.0 m1.1 m0.1', fluyt='j1 j0 l0 p0 m1.0 m0.0 m1.1 m0.1', pink='j0 l2 l1 l0', batship='j1 j0 l0 j2 m1.0 m0.0 m1.1 m0.1 m2.0 m1.2 m0.2 m2.1 p0 p1',
	brig='j1 j0 g0 m1.0 m0.0 m1.1 m0.1 m1.2 m0.2 p1 p0', frigate='j1 j0 g0 m1.0 m0.0 m1.1 m0.1 m2.0 m1.2 m0.2 p1 p0', wargal='j0 l0 m1.0 m0.0 m1.1 m0.1 p0')
ASTERN = 225  # pixels from the middle of a ship: what is behind that may be under the number of the sails, which stays above it ("free")
SPLIT = .73  # where the one square sail of the hooker's main mast becomes two
BLUE, GREEN, RED, YELLOW = (.52, .78, .86), (.18, .58, .16), (.66, .06, .06), (.93, .84, .20)
# At the mastheads, as in the original's pictures: the mast, flag, streamer or pennant, its colour, how far below the top.
TOPS = dict(warship=[(0, 'flag', BLUE, 0), (1, 'flag', (.80, .30, .10), 0), (2, 'flag', BLUE, 0)], hooker=[], pinnace=[], galleon=[(0, 'flag', BLUE, 0), (1, 'streamer', BLUE, 0), (2, 'flag', BLUE, 0)], fluyt=[(0, 'pennant', GREEN, 0), (1, 'pennant', GREEN, 0)],
	pink=[(0, 'pennant', RED, 0), (1, 'pennant', RED, 0)], batship=[(0, 'streamer', BLUE, 0), (1, 'streamer', BLUE, 0)], brig=[(0, 'streamer', GREEN, 0), (1, 'flag', BLUE, 0)], frigate=[(1, 'flag', BLUE, 0)],
	wargal=[(0, 'flag', YELLOW, 0), (1, 'flag', YELLOW, 0), (2, 'flag', YELLOW, 0), (0, 'pennant', GREEN, 1), (1, 'pennant', GREEN, 1)])
SIZES = dict(flag=(.078, .052), streamer=(.27, .034), pennant=(.15, .024))  # of the ship's length


def pack(folder):
	import numpy as np
	from PIL import Image
	os.makedirs(OUT, exist_ok=True); told = {}
	def save(i, name, q=88): i.save(OUT + name + '.webp', quality=q, alpha_quality=92, method=6, exact=False); print(name, i.size, os.path.getsize(OUT + name + '.webp') // 1024, 'KB')
	for name in WIDE:
		if not os.path.exists(f'{folder}/{name}.json'): continue
		t = json.load(open(f'{folder}/{name}.json')); parts = [('ship', Image.open(f'{folder}/{name}_ship.png'))] + [(f'{k}{s}', Image.open(f'{folder}/{name}_{k}{s}.png')) for k in range(len(t['draw'])) for s in 'sf']
		cut = []; free = t['flag'][1] - 26
		for n, i in parts:
			a = np.asarray(i.getchannel('A')); y, x = np.where(a > 3); b = tuple(map(int, (max(x.min() - 1, 0), max(y.min() - 1, 0), min(x.max() + 2, i.width), min(y.max() + 2, i.height)))) if len(x) else (0, 0, 2, 2); cut.append((n, i.crop(b), b[:2]))
			if len(x): free = min(free, *y[x > i.width / 2 + ASTERN], i.height)
		W = cut[0][1].width + 4; W = max(W, 512); x = y = high = 0; at = {}
		for n, i, b in [cut[0]] + sorted(cut[1:], key=lambda c: -c[1].height):  # rows, the high ones first
			if x + i.width > W: x, y, high = 0, y + high + 4, 0
			at[n] = [x, y, i.width, i.height, *b]; x += i.width + 4; high = max(high, i.height)
		sheet = Image.new('RGBA', (W, y + high))
		for n, i, b in cut: sheet.paste(i, tuple(at[n][:2]))
		save(sheet, 'ship_' + name); told[name] = dict(ship=at['ship'], sails=[[at[f'{k}s'], at[f'{k}f']] for k in range(len(t['draw']))], free=int(free), **t)
	old = json.load(open(OUT + 'ships.json')) if os.path.exists(OUT + 'ships.json') else {}
	for name in ('stone', 'tower', 'wood', 'town'):
		if os.path.exists(f'{folder}/fort_{name}.png'):
			i = Image.open(f'{folder}/fort_{name}.png'); b = i.getchannel('A').point(lambda v: 255 * (v > 3)).getbbox(); t = json.load(open(f'{folder}/fort_{name}.json')); save(i.crop(b), 'fort_' + name); told['fort_' + name] = dict(ground=t['ground'] - b[1], flag=[t['flag'][0] - b[0], t['flag'][1] - b[1]])
	for name in ('top', 'stern'):
		if os.path.exists(f'{folder}/{name}.png'): save(Image.open(f'{folder}/{name}.png'), name)
	old.update(told); json.dump(old, open(OUT + 'ships.json', 'w'), separators=(',', ':'))


if 'bpy' not in sys.modules and not sys.argv[0].lower().endswith('blender'):
	pack(sys.argv[1]); raise SystemExit

import bpy, bmesh
from mathutils import Matrix, Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; PARTS = os.path.abspath(ARGS[0]) + '/'; ONLY = ARGS[1:]; S = DATA + 'ships/'; os.makedirs(PARTS, exist_ok=True)
exec(re.search(r'^SHIPS = \{.*?^\}', open(os.path.join(HERE, 'ships.py')).read(), re.S | re.M)[0])
lin = lambda c: tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def colours():
	"""Those of new_ships.gd."""
	t = re.search(r'const COLOURS := \{(.*?)\n\}', open(os.path.join(HERE, '../game/src/new_ships.gd')).read(), re.S)[1]; out = {}
	for name, all_ in re.findall(r'^\t(\w+) = \{(.*)\},', t, re.M):
		out[name] = {k: tuple(float(x) for x in v.split(',')) if ',' in v else float(v) for k, v in ((a, c or b) for a, b, c in re.findall(r'(\w+) = (?:(?:Color|Vector2)\(([^)]*)\)|([\d.]+))', all_))}
	return out


class Nodes:
	def __init__(s, name):
		s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.n, s.l = s.m.node_tree.nodes, s.m.node_tree.links; s.n.clear()
		s.p, out = s.n.new('ShaderNodeBsdfPrincipled'), s.n.new('ShaderNodeOutputMaterial'); s.l.new(s.p.outputs[0], out.inputs[0]); s.p.inputs['Roughness'].default_value = .8
	def put(s, v, i):
		if hasattr(v, 'links'): s.l.new(v, i)
		else: i.default_value = (*v, 1) if isinstance(v, tuple) else v
	def mix(s, a, b, f, kind='MIX'):
		x = s.n.new('ShaderNodeMix'); x.data_type, x.blend_type = 'RGBA', kind; s.put(a, x.inputs[6]); s.put(b, x.inputs[7]); s.put(f, x.inputs[0]); return x.outputs[2]
	def sum(s, op, *v):
		x = s.n.new('ShaderNodeMath'); x.operation = op
		for q, i in zip(v, x.inputs): s.put(q, i)
		return x.outputs[0]
	def step(s, v, a, b): x = s.n.new('ShaderNodeMapRange'); x.interpolation_type = 'SMOOTHSTEP'; s.put(v, x.inputs[0]); x.inputs[1].default_value, x.inputs[2].default_value = a, b; return x.outputs[0]
	def tex(s, f, data=False):
		x = s.n.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(f, check_existing=True); x.image.alpha_mode = 'CHANNEL_PACKED'
		if data: x.image.colorspace_settings.name = 'Non-Color'
		return x
	def corner(s, o): c = s.n.new('ShaderNodeVertexColor'); c.layer_name = o.data.color_attributes[0].name; q = s.n.new('ShaderNodeSeparateColor'); s.l.new(c.outputs[0], q.inputs[0]); return q.outputs


def paint(part, name, o, k):
	"""As the shaders ship_hull and ship_sail do it."""
	s = Nodes(str(part))
	if part == 'hull':
		f = S + ('pinnace' if name in ('batship', 'frigate') else 'dutch'); t = s.tex(f + '_colour.webp').outputs[0]; g = s.n.new('ShaderNodeRGBToBW'); s.l.new(t, g.inputs[0]); grey = s.sum('MINIMUM', g.outputs[0], .35); high = s.sum('MULTIPLY', s.corner(o)[1], 2.0)
		by = lambda c, a, b: s.mix((0., 0., 0.), lin(c), s.sum('MULTIPLY_ADD', grey, b, a))
		c = s.mix(t, by(k['stain'], 0., 4.5), k['stained'])
		if 'upper' in k: c = s.mix(c, by(k['upper'], .25, 3.), s.sum('MULTIPLY', s.sum('MULTIPLY', s.step(high, k['upper_at'][0] - .02, k['upper_at'][0] + .02), s.sum('SUBTRACT', 1., s.step(high, k['upper_at'][1] - .02, k['upper_at'][1] + .02))), .9))
		c = s.mix(c, by(k['edge'], .35, 3.), s.sum('MULTIPLY', s.sum('MULTIPLY', s.step(high, .90, .93), s.sum('SUBTRACT', 1., s.step(high, 1., 1.05))), k['edged']))
		s.l.new(s.mix(c, (k['strength'],) * 3, 1., 'MULTIPLY'), s.p.inputs['Base Color']); b = s.n.new('ShaderNodeNormalMap'); s.l.new(s.tex(f + '_normal.webp', True).outputs[0], b.inputs[1]); s.l.new(b.outputs[0], s.p.inputs['Normal'])
	elif part in ('sail', 'rolled'):
		t = s.tex(S + 'canvas.webp').outputs[0]
		if part == 'sail':  # the red cross
			q = s.corner(o); u = s.n.new('ShaderNodeUVMap'); a = s.n.new('ShaderNodeSeparateXYZ'); s.l.new(u.outputs[0], a.inputs[0]); x, y = (s.sum('ABSOLUTE', s.sum('SUBTRACT', v, m)) for v, m in ((a.outputs[0], .5), (a.outputs[1], .48)))
			x, y = s.sum('DIVIDE', x, .33), s.sum('DIVIDE', y, .36); far, off = s.sum('MAXIMUM', x, y), s.sum('MINIMUM', x, y); wide = s.sum('MULTIPLY_ADD', s.sum('MULTIPLY', far, far), .30, .09)
			red = s.sum('MULTIPLY', s.sum('MULTIPLY', s.sum('LESS_THAN', off, wide), s.sum('LESS_THAN', far, 1.)), s.sum('MULTIPLY', s.sum('GREATER_THAN', q[2], .5), .9)); t = s.mix(t, (.50, .012, .012), red)
		s.l.new(t, s.p.inputs['Base Color']); s.l.new(t, s.p.inputs['Emission Color']); s.p.inputs['Emission Strength'].default_value = .75 if part == 'sail' else .5
	else:
		c = lin({'wood': (.36, .23, .13), 'rope': (.20, .15, .10), 'lamp': (.66, .58, .35), 'band': (.36, .28, .18)}.get(part, (1, 1, 1))) if isinstance(part, str) else lin(part)
		s.p.inputs['Base Color'].default_value = (*c, 1)
		if not isinstance(part, str): s.p.inputs['Emission Color'].default_value = (*c, 1); s.p.inputs['Emission Strength'].default_value = .45
	return s.m


def mesh(name, v, f, m, uv=None):
	d = bpy.data.meshes.new(name); d.from_pydata(v, [], f); d.materials.append(m); d.shade_smooth()
	if uv: l = d.uv_layers.new(); [setattr(l.data[i], 'uv', uv[q.vertex_index]) for i, q in enumerate(d.loops)]
	o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); return o


def roll(line, r, cloth, band, lumps):
	"""A sail rolled up along this line and tied to its yard."""
	v, f, uv, N, n = [], [], [], 14, 8 * lumps + 1; line = [Vector(p) for p in line]; long = [0]
	for a, b in zip(line, line[1:]): long.append(long[-1] + (b - a).length)
	def at(d):
		for k in range(len(line) - 1):
			if d <= long[k + 1] or k == len(line) - 2: return line[k].lerp(line[k + 1], (d - long[k]) / max(long[k + 1] - long[k], 1e-6)), (line[k + 1] - line[k]).normalized()
	made = []
	for i in range(n):
		t = i / (n - 1); p, way = at(t * long[-1]); a = way.cross(Vector((1, 0, .01))).normalized(); b = way.cross(a); q = abs(math.sin(math.pi * t * lumps)); e = r * (.62 + .38 * q) * (.55 + .45 * min(1, 6 * min(t, 1 - t) + .15))
		for k in range(N): w = 2 * math.pi * k / N; g = e * (1 + .10 * math.sin(5 * w + 3 * i)); v.append(p + a * math.cos(w) * g + b * math.sin(w) * g); uv.append((t * long[-1] / 14, k / N * .16 + .1))
	for i in range(n - 1): f += [(i * N + k, i * N + (k + 1) % N, (i + 1) * N + (k + 1) % N, (i + 1) * N + k) for k in range(N)]
	f += [tuple(range(N)), tuple(range((n - 1) * N, n * N))]; made.append(mesh('roll', v, f, cloth, uv))
	for i in range(1, lumps):
		p, way = at(i / lumps * long[-1]); bpy.ops.mesh.primitive_torus_add(location=p, major_radius=r * .64, minor_radius=r * .13, major_segments=16, minor_segments=6); q = bpy.context.object; q.rotation_euler = way.to_track_quat('Z', 'Y').to_euler(); q.data.materials.append(band); made.append(q)
	return made


def cloth_at(p, long, high, kind, m):
	"""In the wind, which comes from behind as in the original's pictures."""
	n, k = 40, 6; v, f = [], []
	for i in range(n + 1):
		t = i / n; h = high * (1 if kind == 'flag' else (1 - .75 * t) if kind == 'pennant' else 1 - .85 * t ** .7); w = {'flag': .10, 'pennant': .5, 'streamer': 1.35}[kind] * high * math.sin(t * {'flag': 7, 'pennant': 9, 'streamer': 15}[kind] + .4) * min(1, t * 3)
		for j in range(k + 1): v.append((p[0] - .3 * math.sin(6 * t), p[1] + long * t, p[2] - high * .5 + w - (j / k - .5) * h - .03 * long * t))
	for i in range(n): f += [(i * (k + 1) + j, i * (k + 1) + j + 1, (i + 1) * (k + 1) + j + 1, (i + 1) * (k + 1) + j) for j in range(k)]
	return mesh('top', v, f, m)


def camera(middle, way, up, w, h, per, sun=3.2):
	s = bpy.context.scene; s.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
	for d in pr.devices: d.use = True
	s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'GPU', 64, True; s.render.film_transparent = True; s.render.resolution_x, s.render.resolution_y = round(w * per), round(h * per)
	s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = 'AgX', 'AgX - Medium High Contrast', .35
	for q in [q for q in bpy.data.objects if q.type in ('CAMERA', 'LIGHT')]: bpy.data.objects.remove(q)
	c = bpy.data.cameras.new('c'); c.type, c.clip_end = 'ORTHO', 900; c.ortho_scale = max(s.render.resolution_x, s.render.resolution_y) / per; q = bpy.data.objects.new('c', c); way, up = Vector(way).normalized(), Vector(up); z = -way; x = up.cross(z).normalized(); y = z.cross(x)
	q.matrix_world = Matrix.Translation(Vector(middle) - way * 300) @ Matrix((x, y, z)).transposed().to_4x4(); bpy.context.collection.objects.link(q); s.camera = q
	for at, e, col, a in ((-x * .8 + y + z * .9, sun, (1, .93, .8), .04), (x * .7 - y * .1 + z, .7, (.7, .82, 1), .6)):
		d = bpy.data.lights.new('l', 'SUN'); d.energy, d.color, d.angle = e, col, a; g = bpy.data.objects.new('l', d); g.rotation_euler = (-at).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(g)
	wo = bpy.data.worlds.new('w'); wo.use_nodes = True; b = wo.node_tree.nodes['Background'].inputs; b[0].default_value, b[1].default_value = (.55, .62, .72, 1), .55; s.world = wo


def shoot(name): bpy.context.scene.render.filepath = PARTS + name + '.png'; bpy.ops.render.render(write_still=True)


def load(name, keep):
	bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.addons.get('cycles') or bpy.ops.preferences.addon_enable(module='cycles'); bpy.ops.import_scene.gltf(filepath=S + name + '.glb'); o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
	bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); k = COLOURS[name]; kinds = [m.name.split('.')[0] for m in o.data.materials]
	for i, part in enumerate(kinds): o.data.materials[i] = paint(part, name, o, k) if part in keep else o.data.materials[i]
	b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if kinds[f.material_index] not in keep], context='FACES'); b.to_mesh(o.data); b.free(); return o, kinds


def pieces(o, i):
	"""The parts of this material, each as its faces and corners."""
	b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); at = {}; left = {f for f in b.faces if f.material_index == i}; out = []
	for v in b.verts: at.setdefault(tuple(round(q, 3) for q in v.co), []).append(v)
	while left:
		piece, todo = set(), [left.pop()]
		while todo:
			f = todo.pop(); piece.add(f)
			for v in f.verts:
				for w in at[tuple(round(q, 3) for q in v.co)]:
					for g in w.link_faces:
						if g in left: left.discard(g); todo.append(g)
		out.append((sorted(f.index for f in piece), [v.co.copy() for f in piece for v in f.verts]))
	b.free(); return out


def ship(name):
	d = SHIPS[name]; L = d['size'][0]; o, kinds = load(name, ('hull', 'wood', 'rope', 'lamp', 'sail')); lines = {}  # each sail: where it is, and along what it is rolled up
	Y = lambda x: L / 2 - x
	for i, (x, foot, top, _, sails) in enumerate(d['masts']):
		for j, (b, t, w) in enumerate(sails): lines[f'm{i}.{j}'] = (Y(x), (b + t) / 2, None)
	for i, (x, b, t, w) in enumerate(d.get('sprits', [])): lines[f'p{i}'] = (Y(x), (b + t) / 2, None)
	for i, (x, a, b, c) in enumerate(d.get('lateens', [])): lines[f'l{i}'] = (Y((a[0] + b[0] + c[0]) / 3), (a[1] + b[1] + c[1]) / 3, (a, b))
	for i, (x, a, b, c, e) in enumerate(d.get('gaffs', [])): lines[f'g{i}'] = (Y((a[0] + b[0] + c[0] + e[0]) / 4), (a[1] + b[1] + c[1] + e[1]) / 4, (e, a, b))
	for i, (a, b, c) in enumerate(d.get('jibs', [])): lines[f'j{i}'] = (Y((a[0] + b[0] + c[0]) / 3), (a[1] + b[1] + c[1]) / 3, (a, (a[0] + (b[0] - a[0]) * .42, a[1] + (b[1] - a[1]) * .42)))
	found = [(f, v, sum(v, Vector()) / len(v)) for f, v in pieces(o, kinds.index('sail')) if len(f) > 8]; print(name, 'sails', len(found), 'expected', len(lines)); of = {}
	for far, n, k in sorted((math.hypot(c.y - y, c.z - z), n, k) for n, (y, z, _) in lines.items() for k, (_, _, c) in enumerate(found)):
		if n not in of and k not in [q[0] for q in of.values()]: of[n] = (k, far)
	print({n: round(q[1], 1) for n, q in of.items()})
	cloth, band = paint('rolled', name, o, None), paint('band', name, o, None); sails = []
	for n in ORDER[name].split():
		faces, v, c = found[of[n.rstrip('+-')][0]]; lo, hi = min(p.z for p in v), max(p.z for p in v); part = n[-1] if n[-1] in '+-' else ''; b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); keep = {b.faces[f] for f in faces}; cut = lo + SPLIT * (hi - lo)
		if part: keep = {f for f in keep if (f.calc_center_median().z > cut) == (part == '+')}
		bmesh.ops.delete(b, geom=[f for f in b.faces if f not in keep], context='FACES'); m = bpy.data.meshes.new(n); b.to_mesh(m); b.free(); [m.materials.append(q) for q in o.data.materials]; q = bpy.data.objects.new(n, m); bpy.context.collection.objects.link(q)
		v = [p.co for p in m.vertices]; lo, hi = min(p.z for p in v), max(p.z for p in v); along = lines[n.rstrip('+-')][2]; x = sum(p.x for p in v) / len(v)
		if along is None:  # square: along its upper edge
			e = [p for p in v if p.z > hi - .12 * (hi - lo)]; a, z = min(e, key=lambda p: p.x), max(e, key=lambda p: p.x); r = min(.075 * (hi - lo) + .12, .8); line = [p + Vector((0, .1, -.6 * r)) for p in (a, z)]; lumps = 6
		else:
			line = []
			for px, pz in along: near = min(v, key=lambda p: math.hypot(p.y - Y(px), p.z - pz)); line.append(Vector((near.x - .1, Y(px), pz)))
			long = sum((q - p).length for p, q in zip(line, line[1:])); r = .017 * long + .12; lumps = 7 if n[0] == 'l' else 5
		sails.append((n, q, roll(line, r, cloth, band, lumps), x))
	rail = max(p.z for _, v in pieces(o, kinds.index('hull')) for p in v) + .3  # the hull's highest place
	b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if kinds[f.material_index] == 'sail'], context='FACES'); b.to_mesh(o.data); b.free()
	tops = []
	for i, kind, colour, low in TOPS[name]:
		x, _, top, *_ = d['masts'][i]; long, high = (q * L for q in SIZES[kind]); tops.append(cloth_at((0, Y(x), top + .2 - low * SIZES['flag'][1] * L * 1.1), long, high, kind, paint(colour, name, o, None)))
	v = [p.co for q in [o, *[s[1] for s in sails], *tops] for p in q.data.vertices]; left, right, high = max(p.y for p in v), min(p.y for p in v), max(p.z for p in v); per = WIDE[name] / d['size'][0]; margin = 1.2; low = -2.2
	w, h = left - right + 2 * margin, high - low + margin; camera((0, (left + right) / 2, low + h / 2), (1, 0, 0), (0, 0, 1), w, h, per); s = bpy.context.scene; H = s.render.resolution_y
	place = lambda y, z: [round((left + margin - y) * per), round(H - (z - low) * per)]
	everything = [(k, state, q) for k, (_, a, b, _) in enumerate(sails) for state, q in (('s', [a]), ('f', b))]
	for _, _, q in everything:
		for p in q: p.hide_render = True
	shoot(name + '_ship')
	for p in [o, *tops]: p.is_holdout = True
	for k, state, q in everything:
		for p in q: p.hide_render = False
		shoot(f'{name}_{k}{state}')
		for p in q: p.hide_render = True
	json.dump(dict(water=place(0, 0)[1], rail=place(0, rail)[1], bow=place(Y(0), 0)[0], end=place(Y(L), 0)[0], flag=place(Y(L) + .012 * L, d['rail'][-1][1] + .10 * L), size=[s.render.resolution_x, H], draw=sorted(range(len(sails)), key=lambda k: -sails[k][3])), open(PARTS + name + '.json', 'w'))
	print('MADE', name, s.render.resolution_x, H)


def top_and_stern():
	o, kinds = load('frigate', ('hull', 'wood', 'lamp')); i = kinds.index('wood'); b = bmesh.new(); b.from_mesh(o.data)  # from above only the hull and the bowsprit
	bmesh.ops.delete(b, geom=[v for v in b.verts if any(f.material_index == i for f in v.link_faces) and (v.co.y < 8 or abs(v.co.x) > .7)], context='VERTS'); b.to_mesh(o.data); b.free(); v = [p.co for p in o.data.vertices]; lo, hi = min(p.y for p in v), max(p.y for p in v)
	camera((0, (lo + hi) / 2, 10), (0, 0, -1), (1, 0, 0), hi - lo + 1, 14, 400 / (hi - lo)); shoot('top')
	o, kinds = load('frigate', ('hull', 'wood', 'lamp')); i = kinds.index('wood'); b = bmesh.new(); b.from_mesh(o.data)  # from behind the hull and what holds the lamps
	bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index == i and any(v.co.y > lo + 4 or v.co.z > 10 or abs(v.co.x) < 1 for v in f.verts)], context='FACES'); b.to_mesh(o.data); b.free()
	camera((0, 0, 5), (0, 1, 0), (0, 0, 1), 16, 22, 26); shoot('stern')


def forts():
	for name, model, wide in (('stone', 'fort_stone', 560), ('tower', 'fort_tower', 480), ('wood', 'fort_wood', 520), ('town', 'house_0', 330)):
		bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles'); bpy.ops.import_scene.gltf(filepath=DATA + 'land/buildings.glb')
		for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name != model]: bpy.data.objects.remove(o)
		o = bpy.data.objects[model]; o.rotation_mode = 'XYZ'; bpy.context.view_layer.update(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); s = Nodes('land'); u = s.tex(DATA + 'land/buildings_color.webp'); t = u.outputs[0]
		if o.data.color_attributes: c = s.n.new('ShaderNodeVertexColor'); c.layer_name = o.data.color_attributes[0].name; t = s.mix(t, c.outputs[0], 1., 'MULTIPLY')
		s.l.new(t, s.p.inputs['Base Color']); b = s.n.new('ShaderNodeNormalMap'); s.l.new(s.tex(DATA + 'land/buildings_normal.webp', True).outputs[0], b.inputs[1]); s.l.new(b.outputs[0], s.p.inputs['Normal'])
		if name == 'wood' or name == 'town': pass
		o.data.materials.clear(); o.data.materials.append(s.m); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=(0, 0, 0), plane_no=(0, 0, 1), clear_inner=True); b.to_mesh(o.data); b.free()  # what is under the ground
		v = [p.co for p in o.data.vertices]; lo, hi = [min(p[i] for p in v) for i in range(3)], [max(p[i] for p in v) for i in range(3)]; per = wide / (hi[0] - lo[0]); up = .13; w, h = hi[0] - lo[0] + 2, hi[2] - lo[2] + (hi[1] - lo[1]) * up + 2
		way = Vector((0, 1, -up)).normalized(); camera(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2), way, (0, 0, 1), w, h, per, 4.2); shoot('fort_' + name); s = bpy.context.scene; H = s.render.resolution_y
		z = lambda p: H / 2 - ((p[2] - (lo[2] + hi[2]) / 2) + (p[1] - (lo[1] + hi[1]) / 2) * up) * per; peak = max(v, key=lambda p: (round(p.z), round(p.x, 1), p.y)); json.dump(dict(ground=round(z((0, lo[1], 0))), flag=[round((peak.x - lo[0] + 1) * per), round(z(peak))]), open(PARTS + f'fort_{name}.json', 'w')); print('MADE', name, [round(q, 1) for q in lo + hi])


COLOURS = colours()
for name in ONLY or [*WIDE, 'top', 'forts']: {'top': top_and_stern, 'forts': forts}.get(name, lambda: ship(name))()
