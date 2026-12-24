# The ships of battles and voyages for "New graphics", one model for each class of the game: game/data/ships/*.glb.
#   blender -b -P art/ships.py -- <folder with the Poly Haven models> [class ...]
# Length, height, masts, sails and the line of the rail are measured in the side views of the original's ships and given here in metres: x from the tip
# of the bowsprit to the stern, z from the water. The hulls are the free ship models of Poly Haven (CC0), as long and high as those; masts, yards, sails, ropes,
# flags and lanterns are made here. art/ships_paint.py makes the textures.
# In the models x is starboard, y the bow, z up. Colours of the corners, for ship.gdshaderinc: red = the damage at which a part is shot away (1 never),
# green = a number of its own for sails, height up to the rail for hulls, blue = 1 for a red cross on a sail.
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../game/data/ships')
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
MODELS = args[0]
# turn: brings the bow to +y. parts: which meshes make the hull, with how many triangles of all.
HULLS = {
	'large_01': dict(name='dutch_ship_large_01', turn=90, parts={'hull': 1.0}, triangles=26000),
	'large_02': dict(name='dutch_ship_large_02', turn=180, parts={'hull': 1.0}, triangles=26000),
	'medium': dict(name='dutch_ship_medium', turn=90, parts={'hull': 1.0}, triangles=20000),
	'pinnace': dict(name='ship_pinnace', turn=180, parts={'hull': 0.24, 'aft': 0.3, 'details': 0.28, 'deck': 0.12, 'interior': 0.06}, triangles=30000),
}
# beak: where that of the hull ends, if not where the rail of the original begins.
# Masts: x, foot, top, height of the platform, square sails from below (bottom, top, width). Triangles and gaffs: corners in the middle plane.
SHIPS = {
	'warship': dict(size=(55.4, 39.0), hull='large_01', rail=[(10.5, 5.2), (20, 6), (26, 5.2), (42, 5.5), (43.5, 6.9), (47, 8), (52, 8.8), (54.5, 11.0)], cross=True,
		bowsprit=((18, 5), (0.5, 10.8)), sprit_mast=(3, 10.2, 16.8), sprits=[(5, 4.2, 8.5, 9), (2.4, 9.9, 14.6, 7)],
		masts=[(21.5, 4, 36.3, 15.7, [(7, 15.2, 15), (16.6, 23.2, 13), (24.7, 30, 10), (30.8, 34, 7)]), (37, 4, 38.6, 16.4, [(6.8, 15.9, 17), (17, 24.4, 15), (25.3, 31.2, 11), (32, 36, 7.5)]), (46.7, 7, 28.7, 14.4, [(14.9, 21, 9.5), (21.8, 25.8, 6.5)])],
		lateens=[(46.7, (40.7, 8), (51.2, 18), (49.8, 8.7))], pennants=[0, 2], lamps=3),
	'hooker': dict(size=(36.4, 24.8), hull='medium', rail=[(8.5, 2.4), (12, 2.5), (20, 2.2), (28, 2.3), (36, 3.0)],
		bowsprit=((12, 2.3), (0, 4.4)), masts=[(22.2, 1.5, 24.8, 10, [(10.2, 21.5, 11.5)]), (31.3, 1.8, 18, 8.4, [(8.7, 14, 7.5)])],
		gaffs=[(22.2, (22.7, 11), (26.7, 13.7), (28.3, 4.7), (22.8, 4.5)), (31.3, (31.7, 9.2), (34.9, 10.9), (36.2, 4.4), (31.8, 3.9))],
		jibs=[((0.6, 4.5), (15.5, 14.5), (8, 5)), ((6.5, 3.5), (21, 9.6), (15, 3.7)), ((14.8, 3.0), (21.6, 7.9), (20.6, 3.4))], pennants=[], lamps=1),
	'pinnace': dict(size=(55.4, 34.2), hull='large_02', rail=[(10, 4.8), (17, 5.8), (26, 5.2), (28, 4.2), (37, 4.2), (43, 6.4), (48, 7.6), (54.6, 9.4)],
		bowsprit=((18, 5.2), (3.4, 13.8)), sprit_mast=(3.8, 13.2, 18), sprits=[(5.6, 7.3, 11.6, 8.5), (2.3, 11.7, 15.9, 6.5)],
		masts=[(20.9, 4.5, 30, 15.5, [(7, 15, 15), (16, 22.8, 12.5), (23.4, 29, 9)]), (36.5, 3.8, 34.2, 16, [(5.9, 15.5, 17), (16.6, 25, 13.5), (25.6, 31, 9.5)]), (48, 6.5, 21.5, 14, [(14.4, 20, 8.5)])],
		lateens=[(48, (42.5, 7.4), (53.6, 18.6), (54.6, 10))], jibs=[((5.3, 13.4), (16, 20.6), (12.3, 13.6)), ((8, 11.8), (17.5, 15), (14, 11.3))], pennants=[], lamps=1),
	'galleon': dict(size=(63.3, 41.4), hull='large_02', rail=[(8, 5.6), (12, 6.8), (17, 8.3), (23.3, 8.3), (25, 6.5), (34, 6.7), (36, 8), (47, 9), (49.5, 10), (61, 12.4)],
		bowsprit=((13, 6.3), (0, 13)), sprits=[(3.5, 5.7, 9.8, 9)],
		masts=[(16.9, 6, 35.5, 23.6, [(10, 22.4, 16.5), (24.3, 31.5, 11.5)]), (33, 5.5, 41.4, 28, [(9.5, 26, 20), (29, 37, 13.5)]), (44.7, 7, 34.4, 0, []), (56.3, 9, 29.5, 0, [])],
		lateens=[(44.7, (36.8, 10.6), (54, 35.5), (50.2, 11.6)), (56.3, (51.2, 12.7), (63, 29.5), (60.6, 13.2))], pennants=[0, 1, 2], lamps=1),
	'fluyt': dict(size=(47.5, 33.4), hull='medium', rail=[(5, 3.9), (12, 4.1), (28, 4.1), (36, 4.8), (42, 6), (47.3, 7.4)],
		bowsprit=((11, 4), (0, 9.2)), sprits=[(2.3, 4, 7.3, 6.5)],
		masts=[(15, 3, 29.4, 15.4, [(5.2, 14, 12.5), (14.8, 24.6, 11)]), (29.3, 3, 33.4, 16.4, [(5, 14.6, 15), (15.4, 28, 12.5)]), (40, 4.5, 20.7, 16.4, [])],
		lateens=[(40, (33, 6.2), (46.2, 21.3), (43.8, 7.6))], jibs=[((1.7, 11.6), (12.5, 25), (7.7, 14.4)), ((2.7, 9.6), (13, 15), (7.8, 9.8))], pennants=[0, 1], lamps=1),
	'pink': dict(size=(30.1, 19.3), hull='medium', beak=1.2, rail=[(5.5, 2.8), (10, 2.3), (20, 2.3), (26, 3.0)],
		bowsprit=((7, 2.1), (0, 2.8)), masts=[(6.8, 1.5, 11.6, 0, []), (15.2, 1.5, 13.6, 0, []), (24.6, 1.8, 12.6, 0, [])],
		lateens=[(6.8, (4.2, 3.2), (8.2, 15.6), (10.8, 3.2)), (15.2, (11.4, 3.2), (20, 18.9), (22, 4)), (24.6, (22.6, 3.4), (27, 10.2), (29.6, 3.9))],
		jibs=[((0.4, 3), (4.4, 9.4), (4, 3.3))], pennants=[0, 1], lamps=1),
	'batship': dict(size=(71.2, 52.0), hull='pinnace', rail=[(10, 8.6), (18, 9.3), (25, 8.4), (35, 7.6), (48, 7.9), (55, 9), (58, 11.6), (65, 13.4), (69.5, 14.6)],
		bowsprit=((19, 7.8), (4, 15.8)), sprit_mast=(3.8, 15.2, 23), sprits=[(6.2, 10.3, 14, 10.5), (2.2, 16.2, 20, 8)],
		masts=[(24, 6.5, 48, 22.2, [(11.4, 21.6, 19.5), (23.2, 35, 16.5), (35.8, 42.6, 11)]), (47.3, 6, 52, 23.4, [(10.3, 22.8, 22), (24.2, 39, 18.5), (39.6, 46.8, 12.5)]), (61.2, 10, 44, 25.4, [(26.2, 34, 12), (34.8, 39.4, 8.5)])],
		lateens=[(61.2, (53.2, 14.8), (70.8, 35.3), (67.4, 15.8))], jibs=[((5.5, 21), (21, 34.8), (14, 23)), ((6.5, 16.4), (21, 22.6), (14.5, 16.8)), ((26, 17.3), (43.5, 39), (37.8, 21))], pennants=[0, 1], lamps=3),
	'brig': dict(size=(39.6, 28.6), hull='medium', rail=[(8.5, 2.6), (12, 2.6), (20, 2.3), (30, 2.6), (39.5, 3.9)],
		bowsprit=((11, 2.5), (0, 9.3)), sprits=[(1.3, 6.4, 8.8, 6), (3.8, 3.2, 5.7, 5.5)],
		masts=[(14.4, 1.8, 25.7, 11.8, [(3.4, 9.5, 11), (10.2, 17.5, 10), (18.1, 22.4, 7)]), (28, 1.8, 28.6, 13.8, [(3.5, 10.1, 12), (11, 20, 11), (20.7, 25.4, 7.5)])],
		gaffs=[(28, (28.6, 10.0), (34.6, 12.8), (37.3, 4.9), (28.7, 4.2))], jibs=[((3.2, 9.4), (13, 18), (8.4, 11)), ((4.7, 6.9), (13, 11), (8.8, 6.9))], pennants=[0], lamps=1),
	'frigate': dict(size=(47.5, 33.9), hull='pinnace', rail=[(10, 4.7), (20, 4.3), (38, 4.3), (47.5, 5.6)],
		bowsprit=((13, 4.3), (0, 12.7)), sprits=[(2.4, 7.6, 10.4, 7), (7, 5.2, 7.7, 7)],
		masts=[(16.7, 3.2, 29.5, 13.4, [(5, 12.6, 14), (13.6, 20.7, 12), (21.2, 26.4, 8)]), (29, 3.2, 33.9, 14.6, [(5, 13.6, 16), (14.6, 24, 13.5), (24.7, 29.8, 9)]), (38.7, 3.6, 25.7, 13.4, [(13.7, 22.1, 9.5)])],
		gaffs=[(38.7, (39.2, 13), (44.2, 15.8), (46.3, 6.6), (39.3, 5.6))], jibs=[((1.7, 12.6), (15, 21.3), (7.5, 12.7)), ((5.3, 10.2), (15.4, 18.4), (10.7, 10.8))], pennants=[], lamps=2),
	'wargal': dict(size=(55.4, 38.2), hull='large_01', rail=[(7.5, 6.2), (16, 7.3), (24, 7.2), (26, 6.1), (34, 6.1), (35.5, 8.1), (41, 9), (43, 10), (55, 12)],
		bowsprit=((16, 6.2), (0, 14)), sprits=[(6, 7, 10.8, 8)],
		masts=[(17.5, 5, 35, 20, [(8, 18, 14), (19.4, 29, 12)]), (31.8, 5, 38.2, 20, [(7.4, 17.6, 16), (19.4, 30.6, 13)]), (44, 8, 31.7, 21.5, [])],
		lateens=[(44, (37.3, 11.2), (51, 26.6), (48.2, 12.2))], jibs=[((1.8, 15.2), (16.5, 30), (8.5, 16.2))], pennants=[0, 1], lamps=2),
}
BRACE = math.radians(-31)  # how far the yards are turned
NEVER = 1.0


class Part:
	"""Triangles of one material: corners with normal, texture place and colour."""
	def __init__(self): self.p, self.n, self.uv, self.c, self.f = [], [], [], [], []
	def add(self, p, n, uv, c, f):
		k = len(self.p); self.p += [tuple(v) for v in p]; self.n += [tuple(v) for v in n]; self.uv += [tuple(v) for v in uv]; self.c += [tuple(c)] * len(p) if len(np.shape(c)) == 1 else [tuple(v) for v in c]
		self.f += [tuple(i + k for i in t) for t in f]

def frame(d):
	d = Vector(d).normalized(); a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); return a, d.cross(a).normalized()

def tube(part, points, lost=NEVER, sides=8, close=True):
	"""points: (place, radius) one after the other"""
	a, b = frame(Vector(points[-1][0]) - Vector(points[0][0])); p, n, uv, f = [], [], [], []; length = 0
	for i, (q, r) in enumerate(points):
		if i: length += (Vector(q) - Vector(points[i - 1][0])).length
		for k in range(sides + 1):
			t = 2 * math.pi * k / sides; d = a * math.cos(t) + b * math.sin(t); p.append(Vector(q) + d * r); n.append(d); uv.append((k / sides, length))
	for i in range(len(points) - 1):
		for k in range(sides): j = i * (sides + 1) + k; f += [(j, j + 1, j + sides + 2), (j, j + sides + 2, j + sides + 1)]
	part.add(p, n, uv, (lost, 0, 0, 1), f)
	if close:
		for i, s in ((0, -1), (len(points) - 1, 1)):
			d = (Vector(points[-1][0]) - Vector(points[0][0])).normalized() * s; ring = p[i * (sides + 1):i * (sides + 1) + sides]; part.add(ring, [d] * sides, [(0, 0)] * sides, (lost, 0, 0, 1), [(0, k, k + 1) if s < 0 else (0, k + 1, k) for k in range(1, sides - 1)])

ROPE = 0.045
def rope(part, p, q, lost=NEVER, sag=0.0, parts=1):
	"""Three-sided; the shader makes far ropes wider and thinner in colour instead, or they would flicker."""
	p, q = Vector(p), Vector(q); a, b = frame(q - p); last = None
	for i in range(parts + 1):
		t = i / parts; m = p.lerp(q, t) - Vector((0, 0, sag * 4 * t * (1 - t))); ring = [a * math.cos(2.0944 * k) + b * math.sin(2.0944 * k) for k in range(3)]; now = ([m + d * ROPE for d in ring], ring)
		if last: part.add(last[0] + now[0], last[1] + now[1], [(0, 0)] * 6, (lost, 0, 0, 1), [t for k in range(3) for t in ((k, (k + 1) % 3, 3 + (k + 1) % 3), (k, 3 + (k + 1) % 3, 3 + k))])
		last = now

def cloth(part, f, nu, nv, colour, back=False):
	P = [[Vector(f(i / nu, j / nv)) for i in range(nu + 1)] for j in range(nv + 1)]; p, n, uv, t = [], [], [], []
	for j in range(nv + 1):
		for i in range(nu + 1):
			du = P[j][min(i + 1, nu)] - P[j][max(i - 1, 0)]; dv = P[min(j + 1, nv)][i] - P[max(j - 1, 0)][i]; k = du.cross(dv); k = k.normalized() if k.length > 1e-9 else Vector((1, 0, 0))
			p.append(P[j][i]); n.append(k); uv.append((i / nu, j / nv))
	for j in range(nv):
		for i in range(nu): k = j * (nu + 1) + i; t += [(k, k + nu + 1, k + 1), (k + 1, k + nu + 1, k + nu + 2)]
	part.add(p, n, uv, colour, t)

def smooth(xs, ys, x): return np.interp(x, xs, ys)


def hull_of(kind):
	"""The mesh of a Poly Haven ship with the bow at +y: corners, triangles with texture places and part, the line of its rail, half its width."""
	h = HULLS[kind]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f"{MODELS}/{h['name']}/{h['name']}.gltf"); turn = Matrix.Rotation(math.radians(h['turn']), 4, 'Z'); parts = []
	for i, (name, share) in enumerate(h['parts'].items()):
		o = bpy.data.objects[f"{h['name']}_{name}"]; o.data.transform(turn @ o.matrix_world); o.matrix_world = Matrix.Identity(4); bpy.context.view_layer.objects.active = o
		have = sum(len(p.vertices) - 2 for p in o.data.polygons); m = o.modifiers.new('fewer', 'DECIMATE'); m.ratio = min(1, h['triangles'] * share / have); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply({'object': o}, modifier='fewer') if False else None
		me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); print('HULL', kind, name, have, len(me.loop_triangles))
		co = np.array([v.co[:] for v in me.vertices]); uv = np.array([l.uv[:] for l in me.uv_layers[0].data]); no = np.array([l.normal[:] for l in me.loops]) if hasattr(me.loops[0], 'normal') else np.array([n.vector[:] for n in me.corner_normals])
		tri = np.array([t.vertices[:] for t in me.loop_triangles]); loops = np.array([t.loops[:] for t in me.loop_triangles]); parts.append((i, co, tri, uv[loops], no[loops]))
	al = np.concatenate([co for i, co, *_ in parts if list(h['parts'])[i] != 'interior']); y0, y1 = al[:, 1].min(), al[:, 1].max(); ys = np.arange(y0, y1 + .5, .5); rail = []; wide = []
	for y in ys:
		s = al[np.abs(al[:, 1] - y) < .6]; s = s if len(s) > 5 else al[np.argsort(np.abs(al[:, 1] - y))[:20]]; w = np.abs(s[:, 0]).max(); edge = s[np.abs(s[:, 0]) > w * .55]; rail.append(np.percentile(edge[:, 2], 99)); wl = s[np.abs(s[:, 2]) < .8]; wide.append((np.abs(wl[:, 0]).max() if len(wl) else 0, w))
	k = np.exp(-np.arange(-4, 5) ** 2 / 5.0); k /= k.sum(); rail = np.convolve(np.pad(rail, 4, 'edge'), k, 'valid'); return parts, ys, rail, np.array(wide)


def build(name, hulls):
	c = SHIPS[name]; L, H = c['size']; Y = lambda x: L / 2 - x; wood, sail, ropes, flag, pennant, lamp, glow, foam, hull = [Part() for _ in range(9)]
	kind = c['hull']; hulls.setdefault(kind, None) or hulls.__setitem__(kind, hull_of(kind)); parts, ys, rail, wide = hulls[kind]
	# --- the hull, so high that its rail is as near to the line of the original's as it can be with straight planks
	rx = np.array(c['rail']); bow, stern = Y(c.get('beak', rx[0, 0])), Y(rx[-1, 0]); sy = (bow - stern) / (ys[-1] - ys[0]); sx = sy * {'medium': .98, 'pinnace': .92}.get(kind, .86)
	place = lambda y: stern + (y - ys[0]) * sy; want = np.interp(-place(ys), -np.array([Y(x) for x in rx[:, 0]]), rx[:, 1]); mid = slice(int(.04 * len(ys)), int(.84 * len(ys)))
	# The height changes evenly from stern to bow, nothing else: bent to each step of that line, the planks came out wavy. Each hull keeps the steps of its own rail.
	ratio = np.polyval(np.polyfit(ys[mid], want[mid] / np.maximum(rail[mid], 1.0), 1, w=rail[mid]), ys); below = sy * .9
	seen = {}
	for i, co, tri, uv, no in parts:
		r = np.interp(co[:, 1], ys, ratio); top = np.interp(co[:, 1], ys, rail); z = np.where(co[:, 2] > 0, co[:, 2] * r, co[:, 2] * below); q = np.stack([co[:, 0] * sx, place(co[:, 1]), z], 1)
		high = np.clip(co[:, 2] / np.maximum(top, .5), 0, 2) / 2
		# what lies deep below the water is never seen
		keep = q[tri][:, :, 2].max(1) > -1.6; tri, uv, no = tri[keep], uv[keep], no[keep]; nn = no * np.stack([np.full(tri.shape, 1 / sx), np.full(tri.shape, 1 / sy), 1 / r[tri]], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True) + 1e-9
		p, n, t, col, f = [], [], [], [], []; index = {}
		for a in range(len(tri)):
			face = []
			for b in range(3):
				v = tri[a, b]; key = (v, *np.round(uv[a, b], 5), *np.round(nn[a, b], 2)); j = index.get(key)
				if j is None: j = index[key] = len(p); p.append(q[v]); n.append(nn[a, b]); t.append(atlas(kind, i, uv[a, b])); col.append((NEVER, high[v], i / 8, 1))
				face.append(j)
			f.append(tuple(face))
		hull.add(p, n, t, col, f)
	half = lambda y, k: np.interp(y, place(ys), wide[:, k]) * sx  # half the width at the water (0) and at most (1)
	rail_at = lambda y: float(np.interp(y, place(ys), rail * ratio))
	# --- masts and yards
	M = c['masts']; n = len(M); main = max(range(n), key=lambda i: M[i][2]); big = L / 50; heads = []
	limits = lambda i: (.62, .80) if i != main else (.80, .97)  # the damage that takes the upper masts away: the highest part, and all above the platform
	def yard(p, wide_, angle, lost, r):
		d = Vector((math.cos(angle), math.sin(angle), 0)) * wide_ / 2; p = Vector(p); tube(wood, [(p - d, r * .45), (p - d * .5, r * .85), (p, r), (p + d * .5, r * .85), (p + d, r * .45)], lost, 6)
	def square(y, z0, z1, w0, w1, lost, seed, r, belly=.17, cross=False, mast=NEVER):
		ca, sa = math.cos(BRACE), math.sin(BRACE); yard((-sa * .35, y + ca * .35, z1 + .1), w1 * 1.08, BRACE, min(lost + .16, mast), r)
		def f(u, v):
			u = 1 - 2 * u; w = (w1 * (1 - v) + w0 * v) / 2 * (1 - .05 * math.sin(math.pi * v)); z = z1 + (z0 - z1) * v + .10 * (z1 - z0) * (1 - u * u) * v ** 3; b = belly * w1 * ((math.sin(math.pi * min(1, v * .93 + .02)) ** .75) * (1 - abs(u) ** 2.6) ** .7 + .18 * v * (1 - u * u)) + .5
			x = u * w; return (x * ca - b * sa, y + x * sa + b * ca, z)
		cloth(sail, f, 12, 10, (lost, seed, 1 if cross else 0, 1))
		for s in (-1, 1): # the ropes to its lower corners
			rope(ropes, f(0 if s > 0 else 1, 1), (s * .2, y - .2, max(z0 - .9, rail_at(y) * .8)), lost)
	seeds = iter(np.linspace(.05, .95, 24)[np.random.default_rng(len(name) + int(L)).permutation(24)])
	for i, (x, foot, top, stand, sails) in enumerate(M):
		y = Y(x); r = big * (.42 if i == main else .36) * (.8 if stand == 0 else 1); upper, whole = limits(i); mid = sails[0][1] + .6 if sails else top * .55; split = stand or mid
		tube(wood, [((0, y, foot - 1), r), ((0, y, split + 1), r * .78)], NEVER, 10)
		if stand:
			tube(wood, [((0, y + r * .5, split - .8), r * .62), ((0, y + r * .5, split + (top - split) * .52), r * .42)], whole, 8); tube(wood, [((0, y + r * .8, split + (top - split) * .48), r * .4), ((0, y + r * .8, top), r * .16)], upper, 8)
			tube(wood, [((0, y, stand - .25), r * 1.2), ((0, y, stand), r * 3.0), ((0, y, stand + .12), r * 3.1)], whole if i != main else NEVER, 12); tube(wood, [((0, y, stand + .12), r * 3.0), ((0, y, stand + 1.0), r * 3.3)], whole, 12, False); tube(wood, [((0, y, stand + 1.0), r * 3.3), ((0, y, stand + .12), r * 2.9)], whole, 12, False)
		else: tube(wood, [((0, y, split + .9), r * .78), ((0, y, top), r * .3)], whole, 8)
		heads.append((y, split, top, upper, whole))
		for j, (z0, z1, w) in enumerate(sails):
			left = len(sails) - 1 - j; lost = NEVER if i == main and j == 0 else [upper - .22, whole - .20, whole + .02, whole + .02][min(left, 3)] if len(sails) > 1 else whole - .1
			below_w = sails[j - 1][2] * .94 if j else w * 1.0; square(y, z0, z1, below_w, w, min(lost, NEVER), next(seeds), r * .55, cross=c.get('cross', False), mast=NEVER if z1 < split + .5 else upper if z1 > split + (top - split) * .48 else whole)
		# shrouds with ratlines, on both sides, a little behind the mast
		reach = min(2.2 + H * .06, 5, y - stern - .9); back = max(y - reach - 1.2, stern + .4); many = 5 if big > .8 else 4; foot_z = rail_at(y - 1) * .93
		for s in (-1, 1):
			lo = [Vector((s * (half(v, 1) + .15), v, rail_at(v) * .93)) for v in [y - .4 - reach * k / (many - 1) for k in range(many)]]; hi = Vector((s * r, y - .1, split - .3)); ends = []
			for q in lo: rope(ropes, q, hi, NEVER)
			for k in range(1, int((split - foot_z) / 1.0)): t = k / ((split - foot_z) / 1.0); rope(ropes, lo[0].lerp(hi, t), lo[-1].lerp(hi, t), NEVER)
			if stand:
				lo = [Vector((s * r * 3.0, y + .3 - k * .9, stand + .1)) for k in range(3)]; hi = Vector((s * r * .4, y, split + (top - split) * .5))
				for q in lo: rope(ropes, q, hi, whole)
				for k in range(1, int((hi.z - stand) / 1.0)): t = k / ((hi.z - stand) / 1.0); rope(ropes, lo[0].lerp(hi, t), lo[-1].lerp(hi, t), whole)
				rope(ropes, (s * r * .5, y, top - .6), (s * (half(back, 1) + .1), back, rail_at(back) * .93), upper)
	# --- the bowsprit and what hangs there
	(bx, bz), (tx, tz) = c['bowsprit']; climb = (tz - bz) / (bx - tx)
	while bz > rail_at(Y(bx)) - .9 or bx < tx + .30 * (Y(tx) - stern): bx += .25; bz -= .25 * climb  # its foot is in the hull, behind the beak
	a, b = Vector((0, Y(bx), bz)), Vector((0, Y(tx), tz)); tube(wood, [(a, big * .34), (b, big * .15)], NEVER, 8); out = lambda x: a.lerp(b, (x - bx) / (tx - bx))
	if 'sprit_mast' in c: x, z0, z1 = c['sprit_mast']; tube(wood, [((0, Y(x), z0 - .4), big * .16), ((0, Y(x), z1), big * .07)], .75, 6); rope(ropes, (0, Y(x), z1 - .3), (0, heads[0][0], heads[0][1]), .75)
	for j, (x, z0, z1, w) in enumerate(c.get('sprits', [])): square(Y(x) - .6, z0, z1, w * .92, w, [.95, .55][j % 2], next(seeds), big * .13, .15, c.get('cross', False))
	# --- sails along the ship
	def three(p, q, r, lost, seed, swing=0.0, side=1, belly=.09, at=None):
		p, q, r = [Vector((0, Y(v[0]), v[1])) for v in (p, q, r)]; y = Y(at) if at is not None else p.y; size = (q - p).length
		if swing: p, q, r = [Matrix.Translation((0, y, 0)) @ Matrix.Rotation(swing, 4, 'Z') @ Matrix.Translation((0, -y, 0)) @ v for v in (p, q, r)]
		else: r.x += side * .10 * size
		def f(u, v): e, g = q.lerp(p, v), q.lerp(r, v); w = e.lerp(g, u); return w + Vector((side * belly * size * math.sin(math.pi * u) ** .8 * math.sin(math.pi * (.08 + .92 * v)) , 0, 0)) * (v ** .5)
		cloth(sail, f, 10, 12, (lost, seed, 0, 1)); return p, q, r
	for j, (x, p, q, r) in enumerate(c.get('lateens', [])):
		at = min(range(n), key=lambda i: abs(M[i][0] - x)); off = .3; lost = NEVER if j == len(c['lateens']) - 1 or at == main else .72; p, q, r = three(p, q, r, lost, next(seeds), math.radians(-13), 1, .07, x); d = (q - p).normalized(); tube(wood, [(p - d * .8, big * .10), (p.lerp(q, .4), big * .20), (q + d * .5, big * .07)], min(lost + .1, 1), 6); end = max(r.y - 2.0, stern + .3); rope(ropes, r, (0, end, rail_at(end)), lost)
		top_ = M[at][2]; rope(ropes, p.lerp(q, .75), (0, Y(M[at][0]), top_ - .5), limits(at)[1])
	for j, (x, p, q, r, s) in enumerate(c.get('gaffs', [])):
		P = [Matrix.Translation((0, Y(x), 0)) @ Matrix.Rotation(math.radians(-14), 4, 'Z') @ Matrix.Translation((0, -Y(x), 0)) @ Vector((0, Y(v[0]), v[1])) for v in (p, q, r, s)]; size = (P[1] - P[2]).length
		def f(u, v): return (P[0].lerp(P[1], u)).lerp(P[3].lerp(P[2], u), v) + Vector((.08 * size * math.sin(math.pi * u) ** .8 * math.sin(math.pi * (.1 + .85 * v)), 0, 0))
		lost = .9 if j else NEVER; cloth(sail, f, 10, 12, (lost, next(seeds), 0, 1)); tube(wood, [(P[0].lerp(P[1], -.08) + Vector((0, 0, .15)), big * .15), (P[1].lerp(P[0], -.08) + Vector((0, 0, .15)), big * .08)], NEVER, 6); tube(wood, [(P[3].lerp(P[2], -.05) - Vector((0, 0, .2)), big * .13), (P[2].lerp(P[3], -.05) - Vector((0, 0, .2)), big * .08)], NEVER, 6)
		at = min(range(n), key=lambda i: abs(M[i][0] - x)); rope(ropes, P[1], (0, Y(x), M[at][2] * .8), limits(at)[1])
	for j, (p, q, r) in enumerate(c.get('jibs', [])):
		lost = [.5, .7, .86][j % 3]; p, q, r = three(p, q, r, lost, next(seeds), 0, 1, .06); d = (q - p); rope(ropes, p - d * .1, q + d * .12, lost); rope(ropes, r, (1.0, r.y - 3, rail_at(r.y - 3)), lost)
	# --- stays from mast to mast and to the bow, backstays
	tip = b
	for i, (y, split, top, upper, whole) in enumerate(heads):
		if i == 0: rope(ropes, (0, y, top - .8), tip, upper); rope(ropes, (0, y, split), a.lerp(tip, .55), NEVER); rope(ropes, (0, y, split + (top - split) * .5), a.lerp(tip, .85), whole)
		else:
			py, ps, pt, pu, pw = heads[i - 1]; rope(ropes, (0, y, top - .8), (0, py, ps + (pt - ps) * .5), min(upper, pw)); rope(ropes, (0, y, split), (0, py, rail_at(py) + 1.2), NEVER); rope(ropes, (0, y, split + (top - split) * .5), (0, py, ps), whole)
	# --- flags: the country's on the highest mast and at the stern, pennants in the colour of the class where the original has them
	def cloth_flag(part, p, length, high, angle, lost, turns, seed):
		d = Vector((math.sin(angle), math.cos(angle), 0)); side = Vector((d.y, -d.x, 0)); p = Vector(p)
		def f(u, v): t = u ** .7; return p + d * u * length * .96 + side * .11 * length * math.sin(u * math.pi * turns + v * .8) * t + Vector((0, 0, -v * high * (1 if part is flag else 1 - .85 * u) - .06 * length * u * u - .03 * length * math.sin(u * math.pi * turns * .8)))
		cloth(part, f, 16 if part is flag else 28, 5 if part is flag else 2, (lost, seed, 0, 1))
	y, split, top, upper, whole = heads[main]; tube(wood, [((0, y, top - .6), .09 * big), ((0, y, top + 2.6 * big), .05 * big)], upper, 6); fl = 3.9 * big + .6; cloth_flag(flag, (0, y + .1, top + 2.5 * big), fl, fl * .62, .5, upper, 2.0, .3)
	sternz = rail_at(stern + .6); sy_ = stern + .5; tube(wood, [((0, sy_ + .4, sternz - 1.2), .11 * big), ((0, sy_ - .8, sternz + 5.0 * big), .06 * big)], NEVER, 6); e = 4.2 * big + .5; cloth_flag(flag, (0, sy_ - .75, sternz + 4.9 * big), e, e * .62, .55, NEVER, 1.8, .7)
	for i in c['pennants']:
		y, split, top, upper, whole = heads[i]; length = {'batship': 13, 'galleon': 10 if i == 1 else 4.5}.get(name, 5.5) * (1 if name in ('batship', 'galleon') else big + .2); at = top - (.2 if i != main else 1.0); cloth_flag(pennant, (0, y + .1, at), length, .9 * big + .3, .45, upper, 4.0, .1 + .3 * i)
	# --- lanterns at the stern
	q = np.array(hull.p); high = q[(q[:, 2] > rail_at(stern + .5) * .84) & (q[:, 1] < stern + 6)]; end = np.percentile(high[:, 1], 1.5); near = high[high[:, 1] < end + 1.2]; w = np.percentile(np.abs(near[:, 0]), 97); spots = []; s = .42 * big + .2; lz = np.percentile(near[:, 2], 95) + .1
	for k in {1: [0.0], 2: [-1, 1], 3: [-1, 0, 1]}[c['lamps']]:
		p = Vector((k * w * .9 if c['lamps'] > 1 else w * .5, end - .15 - (.1 if k else .2) * big, lz + (.5 * big if k == 0 and c['lamps'] == 3 else 0))); tube(wood, [(p - Vector((0, 0, .45)), .06), (p + Vector((-.15 * k, 1.3 + .3 * big, -.9 - .3 * big)), .08)], NEVER, 5); up = Vector((0, 0, 1)); t = s * (1.25 if k == 0 and c['lamps'] == 3 else 1); spots.append(p + up * t * 1.7)
		tube(wood, [(p - up * .5, .05), (p + up * t, .05)], NEVER, 5); tube(wood, [(p + up * t, t * .22), (p + up * t * 1.12, t * .42)], NEVER, 6); tube(lamp, [(p + up * t * 1.12, t * .38), (p + up * t * 2.2, t * .52)], NEVER, 6, False); tube(wood, [(p + up * t * 2.2, t * .62), (p + up * t * 2.45, t * .45), (p + up * t * 2.75, t * .08)], NEVER, 6)
		for j in range(6): g = j * math.pi / 3; d0 = Vector((math.cos(g), math.sin(g), 0)); tube(wood, [(p + up * t * 1.1 + d0 * t * .40, .035), (p + up * t * 2.22 + d0 * t * .55, .035)], NEVER, 3, False)
		m = p + up * t * 1.7; glow.add([m] * 4, [(0, 0, 1)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], (NEVER, 0, 0, 1), [(0, 1, 2), (0, 2, 3)])
	# --- a band around the hull at the water, for the foam
	line = [y for y in np.linspace(bow, stern, 60) if half(y, 0) > .12]; side = [(half(y, 0), y) for y in line]; ring = [(0, side[0][1] + .3)] + side + [(0, side[-1][1] - .3)] + [(-x, y) for x, y in side[::-1]]; m = len(ring); p, uv, f = [], [], []; far = 0
	for i in range(m + 1):
		x, y = ring[i % m]; x0, y0 = ring[(i - 1) % m]; x1, y1 = ring[(i + 1) % m]; d = Vector((y1 - y0, x0 - x1, 0)); d = d.normalized() if d.length > 1e-6 else Vector((0, 1, 0)); d = d if d.x * x + d.y * (y - ring[m // 4][1]) * .2 >= 0 else -d
		if i: far += math.hypot(x - x0, y - y0)
		for k in range(4): g = [-.7, 0, .7, 1.8][k] * (.7 + .5 * big); p.append((x + d.x * g, y + d.y * g, 0)); uv.append((far, k / 3))
	for i in range(m):
		for k in range(3): j = 4 * i + k; f += [(j, j + 4, j + 5), (j, j + 5, j + 1)]
	foam.add(p, [(0, 0, 1)] * len(p), uv, (NEVER, 0, 0, 1), f)
	return dict(hull=hull, wood=wood, sail=sail, rope=ropes, flag=flag, pennant=pennant, lamp=lamp, glow=glow, foam=foam), spots


# Where the textures of the pinnace lie in their one picture, 2x1: left the hull, right the four others. Those of the others fill theirs.
def atlas(kind, part, uv):
	u, v = float(uv[0]), float(uv[1])
	if kind != 'pinnace': return u, v
	u, v = u % 1 if not 0 <= u <= 1 else u, v % 1 if not 0 <= v <= 1 else v
	if part == 0: return u / 2, v
	k = part - 1; return .5 + (k % 2 + u) / 4, 1 - (k // 2 + 1 - v) / 2


def save(name, parts, spots):
	bpy.ops.wm.read_factory_settings(use_empty=True); total = 0; objects = []
	me = bpy.data.meshes.new(name); P, N, UV, C, F, S = [], [], [], [], [], []
	for s, (part, d) in enumerate(parts.items()):
		if not d.p: continue
		me.materials.append(bpy.data.materials.new(part)); k = len(P); P += d.p; N += d.n; UV += d.uv; C += d.c; F += [tuple(i + k for i in t) for t in d.f]; S += [len(me.materials) - 1] * len(d.f); print('  ', part, len(d.p), len(d.f)); total += len(d.f)
	me.from_pydata([Vector(p) for p in P], [], F); me.polygons.foreach_set('material_index', S); me.polygons.foreach_set('use_smooth', [True] * len(F))
	idx = np.array([v for f in F for v in f]); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.array([(float(a), float(b)) for a, b in UV])[idx].ravel()); col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); col.data.foreach_set('color', np.array(C, dtype=float)[idx].ravel())
	me.normals_split_custom_set([tuple(N[i]) for i in idx]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.color_attributes.active_color = col
	bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', export_format='GLB', export_apply=True, export_vertex_color='ACTIVE', export_tangents=True, export_yup=True, export_materials='EXPORT', export_animations=False)
	print('SHIP', name, total, os.path.getsize(f'{OUT}/{name}.glb') // 1024, 'KB lamps', [tuple(round(v, 2) for v in s) for s in spots])


os.makedirs(OUT, exist_ok=True); hulls = {}; made = {}
for name in args[1:] or SHIPS: made[name] = build(name, hulls)
for name, (parts, spots) in made.items(): save(name, parts, spots)
