# The trees of the land for "New graphics": pictures of them for planes that always turn to the viewer. Two steps:
#   blender -b --factory-startup -P art/land_trees.py -- <folder for the parts> [kind ...]        grows the trees and renders them, one .npz for each kind and side
#   uv run --with numpy,pillow python art/land_trees.py <folder of the parts> <folder for the atlases>
# Every leaf, frond and branch is made here by number; nothing in them is from the original or from anyone else. The kinds 0-8 are those of the
# original's tree.00-tree.08, 9-12 are trees of the rainforest, 13 and 14 bushes of the coast.
# trees_color.webp: colour without any light, straight alpha, colours spread into the transparent parts.
# trees_normal.webp: R, G = normal in the space of the view (R to the right, G up, 0.5 is 0), towards the viewer sqrt(1 - x2 - y2); B = ambient occlusion;
#   A = 1 for leaves (light shines through them), 0 for wood.
# trees.json: rectangles in pixels from the top left, sizes in metres, the place of the stem in metres from the lower left corner.
import json, math, os, sys
import numpy as np

NAMES = ['black_olive', 'ceiba', 'coconut_leaning', 'royal_palm_a', 'royal_palm_b', 'royal_palm_c', 'coconut_a', 'coconut_b', 'coconut_low',
	'jungle_emergent', 'jungle_dome', 'jungle_layered', 'jungle_fig', 'sea_grape', 'mangrove']
HEIGHT = 384; LOW = 180; SIDES = 4; BELOW = math.radians(4)		# seen from 4 degrees below; the bushes have LOW pixels, still 45 for a metre
ATLAS = (4096, 2048)

def pack(parts, out):
	from PIL import Image
	items = []
	for k in range(len(NAMES)):
		for s in range(SIDES):
			f = os.path.join(parts, f'{k:02d}_{s}.npz')
			if os.path.exists(f): items.append((k, s, np.load(f)))
	W, H = ATLAS; pad = (H - 5 * HEIGHT) // 5; data = {(k, s): d for k, s, d in items}; wide = lambda key: data[key]['color'].shape[1]
	low = sorted((k for k in data if data[k]['color'].shape[0] == LOW), key=wide); cells = [[k] for k in data if data[k]['color'].shape[0] == HEIGHT] + [low[i:i + 2] for i in range(0, len(low), 2)]
	size = lambda c: max(map(wide, c)); rows = [[] for _ in range(5)]; free = [W - pad // 2] * 5		# five rows, two bushes over each other
	for c in sorted(cells, key=size, reverse=True):
		r = max((r for r in range(5) if free[r] >= size(c) + pad // 2), key=lambda r: free[r], default=None)
		if r is None: raise SystemExit(f'no room for {c}, {size(c)} wide, free {free}')
		rows[r].append(c); free[r] -= size(c) + pad // 2
	col = np.zeros((H, W, 4), np.float32); nrm = np.zeros((H, W, 4), np.float32); rect = {}
	for r, row in enumerate(rows):
		gap = (W - sum(map(size, row))) / max(len(row), 1); x = gap / 2
		for c in row:
			for i, key in enumerate(c):
				d = data[key]; X = int(round(x)); h, w = d['color'].shape[:2]; Y = pad // 2 + r * (HEIGHT + pad) + i * (HEIGHT - LOW); rect[key] = (X, Y, w, h)
				col[Y:Y + h, X:X + w] = d['color']; nrm[Y:Y + h, X:X + w] = d['normal']
			x += size(c) + gap
	a = col[..., 3].copy()
	def spread(img, a):		# colour of the nearest leaves for the transparent parts: from ever coarser pictures
		levels = [(img * a[..., None], a)]
		while levels[-1][1].shape[0] > 1:
			c, w = levels[-1]; f = lambda v: (v[0::2, 0::2] + v[1::2, 0::2] + v[0::2, 1::2] + v[1::2, 1::2]) / 4
			levels.append((f(c), f(w)))
		c, w = levels[-1]; full = c / np.maximum(w, 1e-9)[..., None]
		for c, w in reversed(levels[:-1]):
			up = full.repeat(2, 0).repeat(2, 1); t = np.clip(w * 4, 0, 1)[..., None]
			full = c / np.maximum(w, 1e-9)[..., None] * t + up * (1 - t)
		return full
	srgb = lambda v: np.where(v < 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)
	solid = np.clip(a, 0, 1)
	c = srgb(np.clip(spread(col[..., :3], solid), 0, 1)); n = spread(nrm, solid)
	v = n[..., :3] / np.maximum(np.linalg.norm(n[..., :3], axis=2, keepdims=True), 1e-6)
	byte = lambda v: (np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8)
	os.makedirs(out, exist_ok=True)
	Image.fromarray(byte(np.dstack([c, solid]))).save(os.path.join(out, 'trees_color.webp'), lossless=True, exact=True, method=6)
	ao = np.zeros((H, W), np.float32); leaf = np.zeros((H, W), np.float32)
	for key, (X, Y, w, h) in rect.items(): ao[Y:Y + h, X:X + w] = data[key]['ao']; leaf[Y:Y + h, X:X + w] = data[key]['leaf']
	extra = spread(np.dstack([ao, leaf]), solid)
	Image.fromarray(byte(np.dstack([v[..., 0] / 2 + 0.5, v[..., 1] / 2 + 0.5, extra[..., 0], extra[..., 1]]))).save(os.path.join(out, 'trees_normal.webp'), lossless=True, exact=True, method=6)
	kinds = []
	for k, name in enumerate(NAMES):
		sides = [dict(rect=list(rect[k, s]), size=[round(float(v), 3) for v in data[k, s]['size']], stem=[round(float(v), 3) for v in data[k, s]['stem']]) for s in range(SIDES) if (k, s) in rect]
		if sides: kinds.append(dict(kind=k, name=name, bush=k > 12, jungle=8 < k < 13, sides=sides))
	json.dump(dict(atlas=[W, H], kinds=kinds), open(os.path.join(out, 'trees.json'), 'w'), indent=1)
	print('rows left', free)

try: import bpy
except ImportError:
	pack(*sys.argv[1:3]); sys.exit()

from mathutils import kdtree
args = sys.argv[sys.argv.index('--') + 1:]
OUT = args[0]; os.makedirs(OUT, exist_ok=True)
UP = np.array([0.0, 0, 1])

def lin(*c): c = np.array(c, float) / 255; return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def noise(p, seed=0):		# smooth noise from 0 to 1
	p = np.asarray(p, float) + seed * 17.31; i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); r = 0
	for c in range(8):
		o = np.array([c & 1, c >> 1 & 1, c >> 2]); j = i + o
		h = (j[..., 0] * 374761393 + j[..., 1] * 668265263 + j[..., 2] * 2147483647 + 1274126177) & 0xffffffff
		h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h = ((h ^ (h >> 16)) & 0xffff) / 65535
		r = r + h * np.prod(np.where(o, f, 1 - f), axis=-1)
	return r

class Grow:
	"""Collects the corners and faces of one tree. puff is the way the foliage around a leaf looks as a whole, weight how much it counts for the light."""
	def __init__(self, seed): self.r = np.random.default_rng(seed); self.v = []; self.f = []; self.c = []; self.p = []; self.w = []; self.l = []; self.n = 0
	def add(self, v, faces, c, puff=None, weight=0.0, leaf=1.0):
		v = np.asarray(v, float); m = len(v); self.v.append(v); self.f.append(np.asarray(faces) + self.n); self.n += m
		self.c.append(np.broadcast_to(c, (m, 3))); self.p.append(np.broadcast_to(UP if puff is None else puff, (m, 3)))
		self.w.append(np.broadcast_to(weight, (m,))); self.l.append(np.broadcast_to(leaf, (m,)))
	def tube(self, p, radius, sides=6, color=None, leaf=0.0, bumps=0.0, fins=()):		# color: a function of place, share of the length and angle; fins: roots like walls: angle, height, length
		p = np.asarray(p, float); n = len(p); radius = np.broadcast_to(radius, (n,)); t = unit(np.gradient(p, axis=0)); a = np.empty((n, 3))
		u = np.cross(t[0], [0.3, 0.9, 0.1]); u /= np.linalg.norm(u)
		for i in range(n): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); a[i] = u
		b = np.cross(t, a); q = np.arange(sides) / sides * 2 * math.pi
		d = a[:, None] * np.cos(q)[None, :, None] + b[:, None] * np.sin(q)[None, :, None]
		v = p[:, None] + d * radius[:, None, None]
		if bumps: v = v + d * (radius[:, None] * bumps * (noise(v * [1.7, 1.7, 0.4]) - 0.5 + 0.4 * (noise(v * [6, 6, 0.9], 5) - 0.5)))[..., None]
		if fins:
			z = p[:, 2:3] - p[0, 2]; turn = np.arctan2(d[..., 1], d[..., 0])
			for a0, high, far in fins:
				h = np.clip(1 - z / high, 0, 1); off = (turn - a0 + math.pi) % (2 * math.pi) - math.pi; v = v + d * (far * h ** 2.3 * np.exp(-(off / (0.13 + 0.12 * (1 - h))) ** 2))[..., None] * [1, 1, 0]
		i = np.arange(n - 1)[:, None] * sides + np.arange(sides); j = np.arange(n - 1)[:, None] * sides + (np.arange(sides) + 1) % sides
		c = color(v.reshape(-1, 3), np.repeat(np.linspace(0, 1, n), sides), np.tile(q, n))
		self.add(v.reshape(-1, 3), np.stack([i, j, j + sides, i + sides], -1).reshape(-1, 4), c, leaf=leaf)
	def leaves(self, at, way, normal, length, width, color, puff, weight, shape=((0.3, 0.42), (0.72, 0.4)), curl=0.18):		# shape: at which share of the length how much of the width
		m = len(at); way = unit(way); side = unit(np.cross(way, normal)); nor = np.cross(side, way); L = np.broadcast_to(length, (m,))[:, None]; W = np.broadcast_to(width, (m,))[:, None]
		z = lambda t: -nor * L * curl * t * t; n = len(shape); v = [at]
		for a, w in shape: v += [at + way * L * a + side * W * w + z(a) + nor * W * 0.12, at + way * L * a - side * W * w + z(a) + nor * W * 0.12]
		v = np.stack(v + [at + way * L + z(1)], 1).reshape(-1, 3); q = 2 * n + 2
		f = np.array([[0, 2, 1, 1]] + [[i, i + 1, i + 3, i + 2] for i in range(1, 2 * n - 1, 2)] + [[2 * n - 1, 2 * n, 2 * n + 1, 2 * n + 1]])
		self.add(v, (np.arange(m)[:, None, None] * q + f).reshape(-1, 4), np.repeat(color, q, 0), np.repeat(puff, q, 0), weight)
	def mesh(self, scale=1.0):
		v = np.concatenate(self.v) * scale; f = np.concatenate(self.f); me = bpy.data.meshes.new('tree'); tri = f[:, 2] == f[:, 3]
		loops = np.where(np.stack([np.zeros_like(tri)] * 3 + [tri], 1), -1, f).ravel(); loops = loops[loops >= 0]; size = np.where(tri, 3, 4)
		me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops.astype(np.int32))
		me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(size)[:-1]]).astype(np.int32))
		me.update(calc_edges=True)
		for name, d in ('col', self.c), ('puff', self.p): me.attributes.new(name, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.concatenate(d).astype(np.float32).ravel())
		for name, d in ('weight', self.w), ('leaf', self.l): me.attributes.new(name, 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(d).astype(np.float32))
		me.polygons.foreach_set('use_smooth', (np.concatenate([np.full(len(q), l[0] < 0.5) for q, l in zip(self.f, self.l)])))
		return me, v

# ---- palms

def bark_rings(base, ring, spacing, dark=0.55, moss=0.0):		# scars of old leaves, stains, darker near the ground
	def c(p, t, q):
		z = p[:, 2] + 0.05 * np.sin(q * 2 + p[:, 2]); s = np.abs((z / spacing) % 1 - 0.5) * 2; n = noise(p * [2.5, 2.5, 0.9]); m = noise(p * [9, 9, 5], 3)
		v = base * (0.72 + 0.5 * n + 0.25 * (m - 0.5))[:, None]; v = v * (1 - (s > 0.72) * (1 - dark))[:, None] + 0 * ring
		g = np.clip(1.6 * noise(p * [1.1, 1.1, 0.35], 7) - 0.75, 0, 1)[:, None] * moss; v = v * (1 - g) + lin(82, 88, 52) * g
		return v * np.clip(0.62 + p[:, 2:3] * 0.18, 0, 1)
	return c

def frond(g, at, azimuth, lift, bend, length, count, leaflet, width, color, droop=0.5, vee=0.35, ranks=(0.0,), wind=np.zeros(3), stalk=0.13, thick=0.035, ragged=0.04, twist=0.35, stem_color=lin(150, 148, 82), profile=None, live=1.0):
	"""One frond: a rib that bends down under its weight, leaflets on both sides that hang from it."""
	r = g.r; n = 26; s = np.linspace(0, 1, n); e = lift - bend * s ** 1.35; az = azimuth + 0.18 * r.normal() * s ** 2
	d = np.stack([np.cos(e) * np.cos(az), np.cos(e) * np.sin(az), np.sin(e)], 1) + wind * (s ** 1.5)[:, None]; d = unit(d)
	p = at + np.concatenate([np.zeros((1, 3)), np.cumsum((d[1:] + d[:-1]) / 2, 0)]) * length / (n - 1)
	g.tube(p, thick * (1.25 - 1.1 * s), 5, lambda v, t, q: np.broadcast_to(stem_color, (len(v), 3)) * (0.85 + 0.3 * t)[:, None], leaf=0.6)
	side0 = unit(np.cross(d, UP) + 1e-6); roll = 0.5 * r.normal()		# older fronds turn a little about their rib
	for sign in (-1, 1):
		t = stalk + (1 - stalk) * np.sort(np.clip((np.arange(count) + r.uniform(-0.3, 0.3, count)) / count, 0, 1)); keep = r.random(count) > ragged; t = t[keep]; m = len(t)
		at_ = np.stack([np.interp(t, s, p[:, i]) for i in range(3)], 1); D = unit(np.stack([np.interp(t, s, d[:, i]) for i in range(3)], 1))
		S = unit(np.stack([np.interp(t, s, side0[:, i]) for i in range(3)], 1)); N = np.cross(S, D); a = roll * t[:, None]; S, N = S * np.cos(a) + N * np.sin(a), N * np.cos(a) - S * np.sin(a)
		u = (t - stalk) / (1 - stalk); shape = profile(u) if profile else (0.55 + 0.45 * np.sin(math.pi * np.clip(u * 0.95 + 0.12, 0, 1))) * np.clip((1.04 - u) * 6, 0.25, 1) * np.clip(u * 9 + 0.45, 0, 1)
		L = leaflet * shape * r.uniform(0.88, 1.08, m); fwd = np.radians(38 + 30 * u + r.normal(0, 5, m)); v = vee + np.asarray(ranks)[r.integers(0, len(ranks), m)] + r.normal(0, 0.1, m)
		way = unit((S * sign * np.cos(v)[:, None] + N * np.sin(v)[:, None]) * np.cos(fwd)[:, None] + D * np.sin(fwd)[:, None] + wind * 0.6)
		nor = unit(N * np.cos(v)[:, None] - S * sign * np.sin(v)[:, None]); hang = droop * r.uniform(0.7, 1.3, m)
		tw = r.normal(0, twist, m)[:, None]; across0 = unit(np.cross(way, nor)); across = across0 * np.cos(tw) + nor * np.sin(tw)
		k = np.array([0, 0.18, 0.45, 0.75, 1.0]); w = np.array([0.55, 1.0, 0.95, 0.6, 0.06]) * width / 2
		q = at_[:, None] + (way[:, None] * (k * (1 - 0.35 * hang[:, None] * k))[..., None] - UP * (hang[:, None] * 0.75 * k ** 1.9)[..., None]) * L[:, None, None]
		quad = np.stack([q + across[:, None] * w[None, :, None], q - across[:, None] * w[None, :, None]], 2).reshape(-1, 3)
		i = np.arange(m)[:, None] * 10 + np.arange(4) * 2; f = np.stack([i, i + 1, i + 3, i + 2], -1).reshape(-1, 4)
		c = color(u, m); c = np.repeat(c, 10, 0) * np.tile(np.repeat([0.9, 1.0, 1.02, 1.05, 1.12], 2), m)[:, None]
		g.add(quad, f, c, np.repeat(unit(N * 0.7 + UP * 0.3 + unit(at_ - at) * 0.4), 10, 0), 0.3, live)

def leaf_color(r, base, dry=0.0, vary=0.13):		# dry: how much of the tips is brown
	def c(u, m):
		v = base * (1 + vary * r.normal(size=(m, 1))) * (1 + 0.05 * r.normal(size=(m, 3))); d = np.clip((u - (1 - dry)) * 3 + r.normal(0, 0.15, m), 0, 1)[:, None] * (dry > 0)
		return np.clip(v * (1 - d) + lin(140, 122, 82) * d, 0.004, 1)
	return c

def coconut(seed, height, lean, crown, fronds=27, trunk=0.15, droop=0.62, nuts=12, base=lin(94, 112, 54), dead=2, back=0.75, bark=lin(140, 126, 108)):
	"""lean: slope of the stem at the ground in radians; back: how much of it is gone at the top."""
	g = Grow(seed); r = g.r; n = 90; s = np.linspace(0, 1, n); a = lean * (1 - back * s ** 0.8); side = 0.06 * np.sin(s * 4 + seed)
	d = np.stack([np.sin(a), side, np.cos(a)], 1); p = np.concatenate([np.zeros((1, 3)), np.cumsum((d[1:] + d[:-1]) / 2, 0)]) / (n - 1); p *= (height - crown * 0.55) / p[-1, 2]
	rad = trunk * (1.0 - 0.32 * s + 0.75 * np.exp(-s * 16) + 0.12 * np.exp(-((s - 1) / 0.04) ** 2)); p[0, 2] -= 0.4
	fine = np.linspace(0, 1, int(height * 22)); q = np.stack([np.interp(fine, s, p[:, i]) for i in range(3)], 1)
	g.tube(q, np.interp(fine, s, rad), 26, bark_rings(bark, bark, 0.16, 0.62, 0.35), bumps=0.12)
	top = p[-1]; wind = np.array([0.17, 0.08, 0]); axis = unit(d[-1] + UP * 0.8)
	for i in range(fronds):
		age = (i + 0.5) / fronds; az = i * 2.39996 + r.normal(0, 0.15); lift = math.radians(84 - 112 * age ** 1.05 + r.normal(0, 5)); L = crown * (0.72 + 0.32 * min(1, age * 5)) * r.uniform(0.92, 1.06)
		b = base * np.array([1 + 0.16 * age, 1, 1 - 0.1 * age]) * (1.12 - 0.26 * age); at = top + np.array([math.cos(az), math.sin(az), 0]) * 0.12 + axis * (0.45 - 0.5 * age)
		frond(g, at, az, lift, math.radians(58 + 42 * age + r.normal(0, 8)), L, 100, crown * 0.205, 0.066, leaf_color(r, b, 0.03 + 0.12 * age ** 3), droop=droop * (0.55 + 0.65 * age), vee=0.42 - 0.4 * age, wind=wind, ragged=0.03 + 0.07 * age, thick=0.045)
	for i in range(dead):		# dry fronds that hang at the stem
		az = r.uniform(0, 6.28); at = top + np.array([math.cos(az), math.sin(az), 0]) * 0.14 - axis * 0.25
		frond(g, at, az, math.radians(-30), math.radians(52), crown * 0.8, 70, crown * 0.15, 0.05, leaf_color(r, lin(118, 104, 76)), droop=1.1, vee=-0.2, stem_color=lin(126, 114, 88), ragged=0.25, live=0.25)
	ball = np.array([[math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)] for b in np.radians([-88, -45, 0, 45, 88]) for a in np.arange(8) * math.pi / 4])
	bf = np.array([[i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j] for i in range(4) for j in range(8)])
	for i in range(nuts):
		az = (i // 4) * 2.1 + r.normal(0, 0.35); at = top + np.array([math.cos(az), math.sin(az), 0]) * r.uniform(0.3, 0.55) + UP * r.uniform(-0.55, -0.05)
		g.add(at + ball * [0.11, 0.11, 0.14], bf, lin(122, 128, 52) if r.random() < 0.6 else lin(156, 112, 58), leaf=0.0)
	fibre = lambda v, t, q: lin(120, 92, 60) * (0.6 + 0.7 * noise(v * 14))[:, None]
	g.tube(np.stack([top - axis * 0.45, top - axis * 0.1, top + axis * 0.3, top + axis * 0.6]), [trunk * 0.72, trunk * 1.25, trunk * 1.2, 0.05], 10, fibre)
	return g

def royal(seed, height, crown, fronds=19, trunk=0.33, lean=0.0, base=lin(74, 98, 46), bulge=0.45):
	"""Royal palm: a smooth pale stem like a column, a green shaft over it, dense fronds with leaflets in several rows."""
	g = Grow(seed); r = g.r; shaft = 1.75; H = height - crown * 0.62 - shaft; s = np.linspace(0, 1, int(H * 18)); x = lean * H * s ** 1.6
	p = np.stack([x, 0.05 * np.sin(s * 3), s * H], 1); p[0, 2] -= 0.4
	rad = trunk * (0.86 + 0.24 * np.exp(-((s - bulge) / 0.2) ** 2) - 0.2 * np.clip((s - bulge) / (1 - bulge), 0, 1) + 0.42 * np.exp(-s * 26))
	pale = lin(176, 171, 160)
	def c(v, t, q):
		z = v[:, 2]; ring = (np.abs((z / 0.3) % 1 - 0.5) > 0.44) * 0.14; n = noise(v * [3, 3, 0.8]); m = noise(v * [7, 7, 7], 2); stain = np.clip(noise(v * [2.2, 2.2, 0.16], 5) * 1.9 - 0.9, 0, 1)
		w = pale * (0.78 + 0.32 * n + 0.14 * (m - 0.5) - ring)[:, None]; w = w * (1 - stain[:, None] * 0.55) + lin(92, 92, 76) * stain[:, None] * 0.5
		return w * np.clip(0.6 + z * 0.22, 0, 1)[:, None]
	g.tube(p, rad, 26, c); top = p[-1]; axis = unit(p[-1] - p[-6]); k = np.linspace(0, 1, 16)
	g.tube(top + axis * (k * shaft)[:, None], rad[-1] * (1.02 + 0.3 * np.exp(-((k - 0.12) / 0.16) ** 2) - 0.42 * k), 16, lambda v, t, q: lin(108, 126, 62) * (0.8 + 0.35 * noise(v * [6, 6, 0.7]))[:, None], leaf=0.4)
	head = top + axis * shaft; wind = np.array([0.12, 0.07, 0])
	for i in range(fronds):
		age = (i + 0.5) / fronds; az = i * 2.39996 + r.normal(0, 0.12); lift = math.radians(80 - 88 * age + r.normal(0, 5)); at = head - axis * (0.55 * age) + np.array([math.cos(az), math.sin(az), 0]) * 0.1
		b = base * (1.16 - 0.24 * age) * np.array([1 + 0.12 * age, 1, 1])
		frond(g, at, az, lift, math.radians(66 + 30 * age + r.normal(0, 7)), crown * (0.78 + 0.26 * min(1, age * 4)) * r.uniform(0.93, 1.05), 185, crown * 0.235, 0.056, leaf_color(r, b, 0.1 * age ** 3),
			droop=0.55, vee=0.12, ranks=(0.75, 0.25, -0.2, -0.65), wind=wind, thick=0.04, stalk=0.07, twist=0.55, ragged=0.02)
	tip = head + axis * 1.0; g.tube(np.stack([head - axis * 0.3, tip, tip + axis * crown * 0.2 + wind * 0.3]), [0.07, 0.05, 0.012], 6, lambda v, t, q: np.broadcast_to(lin(128, 146, 72), (len(v), 3)), leaf=1.0)
	for i in range(5):		# flowers and fruit under the shaft
		az = i * 1.3 + r.uniform(0, 1); o = np.array([math.cos(az), math.sin(az), 0]); m = 420; t = r.random(m) ** 0.6
		at = top + o * (0.2 + 0.75 * t[:, None]) + UP * (0.25 * np.sin(t * 2.4) - 0.75 * t ** 2)[:, None] + r.normal(0, 0.1, (m, 3)) * (0.25 + t)[:, None]
		g.leaves(at, r.normal(size=(m, 3)) - UP * 1.4, r.normal(size=(m, 3)), 0.22, 0.018, np.broadcast_to(lin(158, 146, 98), (m, 3)) * r.uniform(0.6, 1.1, (m, 1)), np.broadcast_to(o, (m, 3)), 0.4)
	return g

# ---- broad-leaved trees: trunk and limbs grow to the middle of masses of foliage, each of tufts of leaves

def bark_plain(base, lichen=0.3, streak=0.5):
	def c(p, t, q):
		n = noise(p * [4, 4, 0.7]); m = noise(p * [1.3, 1.3, 1.0], 4); f = noise(p * 11, 9); v = base * (1 - streak / 2 + streak * n + 0.3 * (f - 0.5))[:, None]
		k = np.clip(m * 2.4 - 1.25, 0, 1)[:, None] * lichen; return v * (1 - k) + lin(150, 152, 132) * k * 0.8
	return c

def limbs(g, trunk, targets, tip=0.035, power=2.25, base=0.4, bark=None, thrift=0.45, sides=9, start=0.45, buttress=0, rise=0.35, foot=0.5):
	"""Branches from the trunk to every target: each joins where the way through the tree is short, as in real trees. Thicker, the more they carry."""
	r = g.r; pts = [p for p in trunk]; par = [i - 1 for i in range(len(trunk))]; path = [0.0]
	for i in range(1, len(trunk)): path.append(path[-1] + np.linalg.norm(trunk[i] - trunk[i - 1]))
	first = int(len(trunk) * start); chains = [list(range(len(trunk)))]; ends = []; order = np.argsort(np.linalg.norm(targets - trunk[-1], axis=1))
	for i in order:
		c = targets[i]; P = np.array(pts[first:]); q = np.array(path[first:]); cost = np.linalg.norm(P - c, axis=1) + thrift * q + 1.3 * np.maximum(0, P[:, 2] - c[2] + 0.4)
		j = first + int(np.argmin(cost)); a = pts[j]; dist = np.linalg.norm(c - a); m = max(4, int(dist / 0.45)); back = pts[par[j]] if par[j] >= 0 else a - UP
		h = np.linspace(0, 1, m + 1)[1:, None]; t0 = (unit(a - back) * 0.55 + unit(c - a) * 0.6 + UP * rise * 0.5) * dist; t1 = (unit(c - a) * 0.75 + UP * rise) * dist
		q = a * (2 * h ** 3 - 3 * h ** 2 + 1) + t0 * (h ** 3 - 2 * h ** 2 + h) + c * (3 * h ** 2 - 2 * h ** 3) + t1 * (h ** 3 - h ** 2)
		q = q + (np.stack([noise(q * 0.9, k) for k in (1, 2, 3)], 1) - 0.5) * 0.55 * np.sin(h * math.pi) * min(1, dist / 3)
		chain = [j]
		for v in q: par.append(chain[-1]); path.append(path[chain[-1]] + np.linalg.norm(v - pts[chain[-1]])); chain.append(len(pts)); pts.append(v)
		chains.append(chain); ends.append((i, chain[-1]))
	load = np.zeros(len(pts))
	for i, e in ends: load[e] += tip ** power
	for i in range(len(pts) - 1, 0, -1): load[par[i]] += load[i]
	rad = np.maximum(load, tip ** power) ** (1 / power); z0 = trunk[0][2]
	P = np.array(pts); T = chains[0]; k = rad[T[first]] ; f = base / k; rad = rad * (1 + (f - 1) * np.clip((rad - tip) / (k - tip + 1e-6), 0, 1))		# the trunk has the thickness asked for, the twigs keep theirs
	rad[T] = np.maximum(rad[T], np.interp(np.arange(len(T)), [0, len(T) - 1], [base, base * 0.42]))
	t = np.pad(np.minimum.accumulate(rad[T]), 6, 'edge'); rad[T] = np.convolve(t, np.ones(13) / 13, 'valid')		# no steps where limbs leave the trunk
	h = P[T][:, 2] - z0; rad[T] *= 1 + foot * np.exp(-h / (0.7 if foot > 0 else 0.25))
	for n, chain in enumerate(chains):
		q = P[chain]; w = rad[chain].copy()
		if n: w[0] = min(w[0], w[1] * 1.25)
		if n == 0:
			s = np.linspace(0, 1, len(q)); fine = np.linspace(0, 1, 160); q = np.stack([np.interp(fine, s, q[:, i]) for i in range(3)], 1); w = np.interp(fine, s, w)
			g.tube(q, w, 120 if buttress else 40, bark, bumps=0.3, fins=[(i / buttress * 6.283 + r.normal(0, 0.2), r.uniform(2.4, 4.2), base * r.uniform(1.3, 2.4)) for i in range(buttress)])
		else: g.tube(q, w, sides if w[0] > 0.09 else 5, bark, bumps=0.25 if w[0] > 0.09 else 0)
	return P

def foliage(g, clumps, crown_center, tufts, per, length, width, color, bark, flat=0.0, shape=((0.3, 0.42), (0.72, 0.4)), rare=None, tuft=0.42, inner=0.45, spread=1.0, twig=0.014, low=-0.6):
	"""clumps: centre and three radii each. The tufts sit on the upper and outer side of a clump, with gaps; leaves stand around the end of each twig."""
	r = g.r
	for c, R, tone in clumps:
		n = max(4, int(tufts * (R[0] * R[1]) / 2.2)); d = r.normal(size=(n * 3, 3)); d = unit(d); out = unit(c - crown_center + 1e-3)
		keep = (d[:, 2] + 0.35 * (d @ out) > low + 0.25 * r.random(len(d))); d = d[keep][:n]; n = len(d); f = 0.72 + 0.42 * noise(d * 1.9 + c, 11) - inner * r.random(n) ** 3
		t = c + d * R * f[:, None]; foot = c - np.array([0, 0, R[2] * 0.75]) - out * [0.2, 0.2, 0] * R
		fork = foot * 0.5 + t[r.choice(n, min(n, 5), replace=False)] * 0.5 + r.normal(0, 0.06, (min(n, 5), 3)) * R
		for q in fork: g.tube(np.stack([foot, (foot + q) / 2 + r.normal(0, 0.05, 3), q]), [twig * 2.4, twig * 2, twig * 1.5], 4, bark)
		for q in t:
			o = fork[np.argmin(np.linalg.norm(fork - q, axis=1))]; g.tube(np.stack([o, (o + q) / 2 + r.normal(0, 0.05, 3) * R + UP * 0.04, q]), [twig * 1.4, twig, twig * 0.5], 4, bark)
		m = int(per * r.uniform(0.85, 1.15)); N = n * m; T = np.repeat(t, m, 0); o = np.repeat(unit(d * [1, 1, 1.1] + UP * 0.35), m, 0); size = tuft * r.uniform(0.75, 1.2, n).repeat(m)[:, None]
		w = unit(r.normal(size=(N, 3)) * [1, 1, 1 - 0.75 * flat] + o * 0.75); at = T + w * size * r.random((N, 1)) ** 0.6 * [spread, spread, 1 - 0.45 * flat]
		nor = unit(UP * (0.9 + flat) + o * 0.5 + r.normal(0, 0.42, (N, 3))); way = unit(w + r.normal(0, 0.3, (N, 3)) - UP * 0.18)
		up = np.clip((at[:, 2] - c[2]) / R[2] * 0.5 + 0.5, 0, 1)[:, None]		# leaves on top have more sun: lighter and more yellow
		col = color * tone * (0.8 + 0.34 * up) * (1 + 0.1 * r.normal(size=(N, 1))) * (1 + np.array([0.1, 0.02, -0.06]) * (up - 0.4)) * (1 + 0.13 * r.normal(size=(n, 1)).repeat(m, 0))
		if rare is not None:
			pick = r.random(N) < rare[0]; col = np.where(pick[:, None], rare[1] * r.uniform(0.7, 1.2, (N, 1)), col)
		puff = unit(unit(at - T) * 0.5 + unit((at - c) / R) * 1.0 + unit(at - crown_center) * 0.45 + UP * 0.12)
		g.leaves(at, way, nor, length * r.uniform(0.75, 1.2, N), width * r.uniform(0.8, 1.15, N), np.clip(col, 0.003, 1), puff, 0.62, shape)

def shell(r, center, R, count, size, low=-0.25, uneven=0.3, squash=0.62, depth=0.35, seed=0, gap=1.05, top=1.0, vary=0.1):
	"""Places for masses of foliage in the outer part of an uneven crown, none too near to another."""
	out = []; tries = 0
	while len(out) < count and tries < 20000:
		tries += 1; d = unit(r.normal(size=3))
		if d[2] < low + 0.1 * r.normal(): continue
		f = (1 - uneven + 2 * uneven * float(noise(d * 1.35 + 5, seed))) * (1 - depth * r.random() ** 2); s = size * r.uniform(0.72, 1.25) * (1 - 0.18 * max(0, d[2])); c = center + d * R * f * [1, 1, top]
		if any(np.linalg.norm((c - q[0]) / [1, 1, 0.75]) < gap * (s + q[1][0]) * 0.62 for q in out): continue
		out.append((c, np.array([s, s, s * squash]) * r.uniform(0.9, 1.1, 3), 1 + vary * np.clip(r.normal(), -1.6, 1.3)))
	return out

def trunk_line(r, height, wander=0.35, steps=30, lean=0.0):
	s = np.linspace(0, 1, steps); a, b = r.uniform(0, 6.28, 2)
	return np.stack([wander * (np.sin(s * 3.3 + a) - math.sin(a)) + lean * height * s, wander * (np.sin(s * 2.6 + b) - math.sin(b)), s * height - 0.3], 1)

def feet(clumps): return np.array([c - [0, 0, R[2] * 0.75] for c, R, _ in clumps])

def black_olive(seed):		# storeys of flat foliage on level branches
	g = Grow(seed); r = g.r; line = trunk_line(r, 12.2, 0.25, 40); clumps = []; bark = bark_plain(lin(118, 106, 92), 0.4)
	for z, R in (4.6, 7.6), (6.6, 8.8), (8.4, 7.4), (10.0, 5.6), (11.6, 3.6), (12.9, 1.7):
		n = max(2, int(R * R * 0.56)); a0 = r.uniform(0, 6.28); arms = max(3, int(R * 0.9)); lift = r.uniform(-0.2, 0.2)
		for i in range(n):
			for _ in range(30):
				a = a0 + (r.integers(arms) + r.normal(0, 0.16)) / arms * 6.283; q = R * math.sqrt(r.uniform(0.05, 1)) * (0.72 + 0.5 * float(noise(np.array([math.cos(a), math.sin(a), z]) * 1.7, 3)))
				c = np.array([math.cos(a) * q, math.sin(a) * q, z + lift * math.cos(a - a0) + 0.07 * q + r.normal(0, 0.22)]); s = r.uniform(0.95, 1.6)
				if all(np.linalg.norm(c - k[0]) > 0.62 * (s + k[1][0]) for k in clumps): clumps.append((c, np.array([s, s, 0.42]), 1 + 0.1 * r.normal())); break
	limbs(g, line, feet(clumps), base=0.33, bark=bark, start=0.25, rise=0.05, thrift=0.25)
	foliage(g, clumps, np.array([0, 0, 7.0]), 26, 95, 0.17, 0.09, lin(84, 104, 44), bark, flat=0.75, rare=(0.008, lin(150, 84, 46)), tuft=0.44, shape=((0.45, 0.4), (0.8, 0.48)), low=-0.4)
	return g

def ceiba(seed):		# a pale column with roots like walls, great level limbs, a wide flat crown
	g = Grow(seed); r = g.r; line = trunk_line(r, 9.6, 0.3, 40); bark = bark_plain(lin(172, 166, 150), 0.5, 0.35)
	clumps = shell(r, np.array([0, 0, 9.2]), np.array([12.0, 11.4, 6.2]), 78, 1.75, low=0.0, uneven=0.2, squash=0.55, depth=0.45, seed=seed, gap=0.98)
	limbs(g, line, feet(clumps), base=0.85, bark=bark, start=0.62, rise=0.16, buttress=7, sides=12, tip=0.045, thrift=0.3)
	foliage(g, clumps, np.array([0, 0, 6.0]), 26, 95, 0.16, 0.07, lin(84, 104, 46), bark, flat=0.35, tuft=0.5, low=-0.45)
	return g

def broad(seed, trunk, base, center, R, count, size, color, leaf, bark, low=-0.35, uneven=0.3, squash=0.65, tufts=25, per=90, start=0.45, buttress=0, wander=0.45, rare=None, lianas=0, tuft=0.52, thrift=0.4, flat=0.15, gap=1.0, depth=0.35, vary=0.1, shape=((0.3, 0.42), (0.72, 0.4))):
	g = Grow(seed); r = g.r; line = trunk_line(r, trunk, wander, 40); center = np.array(center, float) + [line[-1, 0], line[-1, 1], 0]
	clumps = shell(r, center, np.array(R, float), count, size, low, uneven, squash, depth, seed, gap, vary=vary)
	limbs(g, line, feet(clumps), base=base, bark=bark, start=start, buttress=buttress, thrift=thrift)
	foliage(g, clumps, center - [0, 0, R[2] * 0.35], tufts, per, leaf[0], leaf[1], color, bark, flat=flat, rare=rare, tuft=tuft, shape=shape)
	for i in range(lianas):		# creepers that hang from the crown
		c = clumps[r.integers(len(clumps))][0]; n = r.integers(3, 8); L = r.uniform(2, 0.35 * c[2] + 1); s = np.linspace(0, 1, 14)[:, None]
		q = c + np.array([r.normal(0, 0.8), r.normal(0, 0.8), 0]) * s * s - UP * L * s; g.tube(q, 0.025, 4, bark)
		m = int(L * 70); t = r.random(m); at = np.stack([np.interp(t, s[:, 0], q[:, k]) for k in range(3)], 1) + r.normal(0, 0.2, (m, 3)) * np.clip(1.3 - t, 0.3, 1)[:, None]; o = unit(r.normal(size=(m, 3)) * [1, 1, 0.3])
		g.leaves(at, o - UP * 0.8, o + UP * 0.6, 0.2, 0.13, color * 1.05 * r.uniform(0.75, 1.2, (m, 1)), unit(o + UP * 0.2), 0.4)
	return g

def sea_grape(seed):		# many crooked stems from one place, round stiff leaves down to the sand
	g = Grow(seed); r = g.r; bark = bark_plain(lin(150, 136, 118), 0.3); R = np.array([3.3, 2.9, 2.55])
	clumps = shell(r, np.array([0, 0, 0.75]), R, 72, 0.6, low=-0.12, uneven=0.26, squash=0.72, depth=0.5, seed=seed, gap=0.92)
	for i in range(6):
		a = i * 1.05 + r.normal(0, 0.2); s = np.linspace(0, 1, 12); o = np.array([math.cos(a), math.sin(a), 0]); line = o * (0.15 + 1.1 * s ** 0.8)[:, None] + UP * (1.25 * s - 0.2)[:, None] + r.normal(0, 0.03, (12, 3))
		mine = [c for c in clumps if (math.atan2(c[0][1], c[0][0]) - a + 3.1416) % 6.283 - 3.1416 < 0.53 and (math.atan2(c[0][1], c[0][0]) - a + 3.1416) % 6.283 - 3.1416 > -0.53]
		if mine: limbs(g, line, feet(mine), base=0.075, tip=0.014, bark=bark, start=0.3)
	foliage(g, clumps, np.array([0, 0, 0.2]), 62, 30, 0.135, 0.145, lin(88, 108, 56), bark, tuft=0.26, shape=((0.08, 0.3), (0.35, 0.5), (0.7, 0.42), (0.92, 0.2)), rare=(0.02, lin(150, 112, 62)), twig=0.007)
	return g

def mangrove(seed):		# red mangrove: arched roots like stilts, small dark leaves
	g = Grow(seed); r = g.r; bark = bark_plain(lin(128, 104, 86), 0.35); clumps = shell(r, np.array([0, 0, 2.2]), np.array([3.4, 3.0, 1.85]), 74, 0.62, low=-0.45, uneven=0.26, squash=0.62, depth=0.45, seed=seed, gap=0.92)
	stems = [np.array([math.cos(a) * q, math.sin(a) * q, 0]) for a, q in ((0.4, 0.3), (2.3, 1.3), (4.1, 1.5), (5.6, 1.4))]
	near = [int(np.argmin([np.linalg.norm((c[0] - s)[:2]) for s in stems])) for c in clumps]
	for k, s0 in enumerate(stems):
		s = np.linspace(0, 1, 14); line = s0 + UP * (0.75 + 1.6 * s)[:, None] + r.normal(0, 0.02, (14, 3)) + s0 * (0.12 * s)[:, None]; mine = [c for c, i in zip(clumps, near) if i == k]
		if mine: limbs(g, line, feet(mine), base=0.075, tip=0.014, bark=bark, start=0.3, foot=-0.9)
		for i in range(17):		# roots: from the stem out and down in an arch, some fork
			a = r.uniform(0, 6.283); q = r.uniform(0.3, 1.5); h = r.uniform(0.75, 1.5); t = np.linspace(0, 1, 12); o = np.array([math.cos(a), math.sin(a), 0]); w = r.uniform(0.016, 0.034); c = s0 + UP * h
			line = c + o * (q * t ** 0.7)[:, None] + UP * (0.12 * np.sin(t * 2.2) - (h + 0.25) * t ** 2.4)[:, None] + r.normal(0, 0.012, (12, 3)); g.tube(line, w * (1.1 - 0.35 * t), 5, bark)
			if i % 3 == 0: e = line[5]; k = t[:, None]; g.tube(e + (o * 0.35 + r.normal(0, 0.2, 3) * [1, 1, 0]) * k ** 0.7 - UP * (e[2] + 0.2) * k ** 1.6, w * 0.7, 4, bark)
	foliage(g, clumps, np.array([0, 0, 1.5]), 85, 52, 0.1, 0.05, lin(70, 92, 42), bark, tuft=0.27, twig=0.006, rare=(0.012, lin(160, 148, 66)))
	return g

KINDS = [
	lambda: black_olive(4), lambda: ceiba(7),
	lambda: coconut(21, 14.5, 0.78, 5.3, fronds=29, trunk=0.17, back=0.72),
	lambda: royal(31, 20, 4.5), lambda: royal(32, 18.5, 4.9, fronds=21, trunk=0.37, bulge=0.35), lambda: royal(33, 21, 4.6, fronds=17, trunk=0.34, lean=0.05, bulge=0.55),
	lambda: coconut(41, 17.5, 0.12, 5.4, fronds=31), lambda: coconut(42, 20, -0.24, 5.5, fronds=29, back=0.9), lambda: coconut(43, 13.8, 0.06, 6.0, fronds=33, trunk=0.19, droop=0.5, nuts=16, dead=1),
	lambda: broad(51, 17.5, 0.55, (0, 0, 20.5), (8.2, 7.8, 7.0), 58, 1.95, lin(84, 106, 48), (0.18, 0.08), bark_plain(lin(150, 142, 124), 0.5), low=-0.2, uneven=0.34, start=0.62, buttress=6, lianas=4, per=88, tufts=22, squash=0.6),
	lambda: broad(52, 12.5, 0.5, (0, 0, 12.5), (8.6, 8.3, 9.2), 100, 1.95, lin(66, 90, 42), (0.17, 0.085), bark_plain(lin(108, 96, 80), 0.4), low=-0.72, uneven=0.26, start=0.3, lianas=4, per=84, tufts=24, squash=0.78, depth=0.25),
	lambda: broad(53, 17.0, 0.42, (0, 0, 15.6), (7.0, 6.6, 9.0), 74, 1.6, lin(94, 116, 52), (0.24, 0.12), bark_plain(lin(142, 134, 116), 0.5), low=-0.75, uneven=0.42, start=0.35, lianas=3, per=70, tufts=24, squash=0.45, flat=0.5, depth=0.5),
	lambda: broad(54, 8.5, 0.75, (0, 0, 9.6), (9.6, 9.2, 8.6), 118, 1.8, lin(78, 100, 44), (0.21, 0.12), bark_plain(lin(134, 126, 110), 0.4), low=-0.62, uneven=0.22, start=0.25, lianas=5, per=64, tufts=25, squash=0.8, depth=0.25, vary=0.12),
	lambda: sea_grape(61), lambda: mangrove(62)]

# ---- the pictures

def setup():
	bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
	try: p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', d.type != 'CPU') for d in p.devices]; s.cycles.device = 'GPU'
	except Exception as e: print('CPU', e)
	c = s.cycles; c.samples = 192; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 5; c.diffuse_bounces = 5; c.transmission_bounces = 5; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.4
	s.render.film_transparent = True; s.view_settings.view_transform = 'Raw'
	w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (1, 1, 1, 1); bg.inputs[1].default_value = 1
	v = s.view_layers[0]
	for name in ('alb', 'nrm', 'leaf'): a = v.aovs.add(); a.name = name; a.type = 'COLOR'
	m = bpy.data.materials.new('tree'); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; N.clear(); out = N.new('ShaderNodeOutputMaterial')
	at = lambda n: (lambda a: (setattr(a, 'attribute_name', n), a)[1])(N.new('ShaderNodeAttribute')); col, puff, weight, leaf = map(at, ('col', 'puff', 'weight', 'leaf')); geo = N.new('ShaderNodeNewGeometry')
	mix = N.new('ShaderNodeMix'); mix.data_type = 'VECTOR'; L.new(weight.outputs['Fac'], mix.inputs[0]); L.new(geo.outputs['Normal'], mix.inputs[4]); L.new(puff.outputs['Vector'], mix.inputs[5])
	nn = N.new('ShaderNodeVectorMath'); nn.operation = 'NORMALIZE'; L.new(mix.outputs[1], nn.inputs[0]); enc = N.new('ShaderNodeVectorMath'); enc.operation = 'MULTIPLY_ADD'; enc.inputs[1].default_value = enc.inputs[2].default_value = (0.5,) * 3; L.new(nn.outputs[0], enc.inputs[0])
	pale = N.new('ShaderNodeMix'); pale.data_type = 'RGBA'; pale.blend_type = 'MULTIPLY'; both = N.new('ShaderNodeMath'); both.operation = 'MULTIPLY'; L.new(geo.outputs['Backfacing'], both.inputs[0]); L.new(leaf.outputs['Fac'], both.inputs[1])
	L.new(both.outputs[0], pale.inputs[0]); L.new(col.outputs['Color'], pale.inputs[6]); pale.inputs[7].default_value = (1.12, 1.06, 1.3, 1)		# the lower side of leaves is a little paler
	for name, o in ('alb', pale.outputs[2]), ('nrm', enc.outputs[0]), ('leaf', leaf.outputs['Color']): a = N.new('ShaderNodeOutputAOV'); a.aov_name = name; L.new(o, a.inputs[0])
	d = N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (0.5, 0.5, 0.5, 1); tr = N.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value = (0.5, 0.5, 0.5, 1); ms = N.new('ShaderNodeMixShader')
	k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 0.35; L.new(leaf.outputs['Fac'], k.inputs[0]); L.new(k.outputs[0], ms.inputs[0]); L.new(d.outputs[0], ms.inputs[1]); L.new(tr.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs[0])
	cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 500
	return s, m, cam

def picture(s, cam, v, k, side):
	HEIGHT = LOW if k > 12 else globals()['HEIGHT']
	from mathutils import Matrix
	a = math.radians((80 if k == 1 else 30) + 360 / SIDES * side); away = np.array([math.cos(a) * math.cos(BELOW), math.sin(a) * math.cos(BELOW), math.sin(BELOW)])		# the way one looks: a little upwards
	right = unit(np.cross(away, UP)); up = np.cross(right, away); x = v @ right; y = v @ up; x0, x1 = x.min(), x.max(); y1 = y.max(); y0 = max(y.min(), -0.25); h = y1 - y0; h *= HEIGHT / (HEIGHT - 4); y0 -= h / HEIGHT; px = h / HEIGHT
	w = int(math.ceil((x1 - x0) / px)) + 4; cx = (x0 + x1) / 2; cy = y0 + h / 2; s.render.resolution_x = w; s.render.resolution_y = HEIGHT; cam.data.ortho_scale = max(w, HEIGHT) * px
	pos = right * cx + up * cy - away * 100; cam.matrix_world = Matrix([[*q, p] for q, p in zip(np.stack([right, up, -away], 1), pos)] + [[0, 0, 0, 1]])
	f = os.path.join(OUT, f'_{k}_{side}.exr'); r = s.render; r.image_settings.media_type = 'MULTI_LAYER_IMAGE'; r.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r.image_settings.color_depth = '32'; r.filepath = f; bpy.ops.render.render(write_still=True)
	return f, w, h, w * px, -x0 + (w * px - (x1 - x0)) / 2, -y0, right, up, away

def read(f, w):
	import OpenImageIO as oiio
	i = oiio.ImageInput.open(f); have = {}; k = 0
	while i.seek_subimage(k, 0):
		d = i.read_image(k, 0, 0, 99, 'float'); have.update({n.split('.', 1)[1]: d[..., j] for j, n in enumerate(i.spec().channelnames)}); k += 1
	i.close(); get = lambda n, c: np.stack([have[n + '.' + x] for x in c], -1)
	return get('Combined', 'RGBA'), get('alb', 'RGB'), get('nrm', 'RGB'), get('leaf', 'R')

s, material, cam = setup(); which = [int(a) for a in args[1:]] or range(len(KINDS))
for k in which:
	g = KINDS[k](); me, v = g.mesh({13: 0.84, 14: 0.88}.get(k, 1.0)); me.materials.append(material); o = bpy.data.objects.new('tree', me); s.collection.objects.link(o); print(NAMES[k], len(me.polygons), 'faces', v.min(0).round(1), v.max(0).round(1), flush=True)
	for side in range(SIDES):
		f, w, h, wm, sx, sy, right, up, away = picture(s, cam, v, k, side); comb, alb, nrm, leaf = read(f, w); os.remove(f); a = np.clip(comb[..., 3:], 0, 1); q = np.maximum(a, 1e-4)
		n = nrm / q * 2 - 1; n = np.stack([n @ right, n @ up, np.maximum(-(n @ away), 0.08)], -1); n = unit(n)
		ao = np.clip(comb[..., :3].mean(-1, keepdims=True) / q / 0.5, 0, 1)
		np.savez_compressed(os.path.join(OUT, f'{k:02d}_{side}.npz'), color=np.concatenate([alb / q, a], -1).astype(np.float32), normal=np.concatenate([n, ao], -1).astype(np.float32), ao=ao[..., 0].astype(np.float32), leaf=np.clip(leaf[..., 0] / q[..., 0], 0, 1).astype(np.float32), size=[wm, h], stem=[sx, sy])
	bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
