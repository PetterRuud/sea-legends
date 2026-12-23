# The rowing boat of battles and landings for "New graphics": a ship's longboat of about 1660 with six oars, six rowers, a helmsman and a man in the bow.
#   blender -b --factory-startup -P art/boats.py -- <folder with textures of Poly Haven> <folder for the results> [quick]
# Makes boat.glb and its pictures: boat_wood.webp and boat_crew.webp, each with the normals. Nothing in them is from the original. The wood is from Poly
# Haven (CC0): weathered_brown_planks.
# Metres; x is starboard, y the bow, z up from the water, as in art/ships.py. boat.glb has two meshes:
#   boat    what never moves: "wood", and "foam", a band on the water as ships have it
#   rowing  "crew" and "oar", with seven shape keys. The mesh itself is the first of eight poses of a stroke, the keys are the others, evenly in time: at
#           the time t of 0 to 1 in the stroke, key k (1 to 7) counts max(0, 1 - |8 t - k|). Two of them are mixed at any time.
# Colours of the corners: wood: red = how much light gets there, green = how light this plank is, blue = 1 inside the hull; oar: the same.
import bpy, math, os, sys
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import openvdb

args = sys.argv[sys.argv.index('--') + 1:]; WOODS, OUT, QUICK = args[0], args[1], 'quick' in args[2:]
os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(1660); V = lambda *a: np.array(a, dtype=np.float64)
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, dtype=np.float64) - a) / (b - a), 0, 1))

# --- the lines of the hull
LONG, WIDE, PLANK = 9.4, 2.55, 1 / 13  # PLANK: one board in the picture of the wood, which shows 1.8 m
at_of = lambda y: (y + LONG / 2) / LONG
def sheer(t): return .60 + .32 * np.maximum(0, (.42 - t) / .42) ** 2 + .52 * np.maximum(0, (t - .42) / .58) ** 2
def half(t): return np.where(t < .45, WIDE / 2 * (1 - .40 * (np.maximum(.45 - t, 0) / .45) ** 2.1), .035 + (WIDE / 2 - .035) * (1 - np.minimum(np.maximum(t - .45, 0) / .55, 1) ** 2.4) ** .86)
def keel(t): return -.46 + .40 * np.maximum(0, (.22 - t) / .22) ** 1.6 + .10 * np.maximum(0, (t - .75) / .25) ** 2
def hull(t, a):
	"""A place of the skin: t from stern to bow, a from the keel to the rail."""
	t, a = np.broadcast_arrays(np.asarray(t, float), np.asarray(a, float)); full = .72 + .75 * np.maximum(0, (t - .5) / .5) ** 1.6 + .55 * np.maximum(0, (.35 - t) / .35) ** 1.5
	x = half(t) * np.sin(a * math.pi / 2) ** full * (1 + .05 * (a - 1)); up = 1 - np.cos(a * math.pi / 2) ** 1.05; z = keel(t) + (sheer(t) - keel(t)) * up
	stem = LONG / 2 - .72 * (1 - up) ** 2.2; stern = -LONG / 2 + .20 * (1 - up); return np.stack([x, stern + (stem - stern) * t, z], -1)
def outward(t, a):
	e = 1e-3; t, a = np.broadcast_arrays(np.asarray(t, float), np.asarray(a, float)); du = hull(np.minimum(t + e, 1), a) - hull(np.maximum(t - e, 0), a); dv = hull(t, np.minimum(a + e, 1)) - hull(t, np.maximum(a - e, 0)); return unit(np.cross(du, dv))
def width_at(y, z):
	"""Half the width of the room inside at this height."""
	a = np.linspace(.02, 1, 60); p = hull(at_of(y), a); return float(np.interp(z, p[:, 2], p[:, 0])) - .035
rail = lambda y: float(sheer(at_of(y)))


class Part:
	"""Triangles of one material: corners with normal, texture place and colour. They are turned to look where their normals do."""
	def __init__(self): self.p, self.n, self.t, self.uv, self.c, self.f, self.moves = [], [], [], [], [], [], []
	def add(self, p, n, uv, c, f):
		p, n = np.asarray(p, float).reshape(-1, 3), np.asarray(n, float).reshape(-1, 3); uv = np.asarray(uv, float).reshape(-1, 2); k = sum(len(q) for q in self.p); f = np.asarray(f, int).reshape(-1, 3)
		way = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); wrong = (way * n[f].sum(1)).sum(1) < 0; f = f.copy(); f[wrong] = f[wrong][:, ::-1]; f = f[np.linalg.norm(way, axis=1) > 1e-9]
		self.p.append(p); self.n.append(unit(n)); self.uv.append(uv); self.c.append(np.broadcast_to(np.asarray(c, float), (len(p), 4)).copy()); self.f.append(f + k)
	def all(self): return [np.concatenate(a) for a in (self.p, self.n, self.uv, self.c, self.f)]

def cells(nu, nv, closed=False):
	"""The triangles of a grid of (nv + 1) rows with (nu + 1) corners."""
	i, j = np.meshgrid(np.arange(nu), np.arange(nv)); k = (j * (nu + 1) + i).ravel(); return np.concatenate([np.stack([k, k + 1, k + nu + 2], 1), np.stack([k, k + nu + 2, k + nu + 1], 1)])
def sheet(part, P, N, uv, c):
	"""P: rows x columns x 3."""
	h, w = P.shape[:2]; part.add(P, np.broadcast_to(N, P.shape), uv, np.broadcast_to(np.asarray(c, float), (h, w, 4)).reshape(-1, 4), cells(w - 1, h - 1))
shade = lambda inside=0.0: (1, .35 + .3 * rng.random(), inside, 1)
def along(p, row):
	"""Texture places of a board: its length runs along the picture. row: which board of the picture."""
	return p / 1.8, row * PLANK
def box(part, c, half_size, axes=np.eye(3), inside=0.0, bevel=.008, row=None):
	"""A piece of wood with worn edges; the first axis is its length."""
	row = rng.integers(13) if row is None else row; h = np.asarray(half_size, float); axes = np.asarray(axes, float); col = shade(inside); u0 = rng.random()
	for k in range(3):
		i, j = [(1, 2), (0, 2), (0, 1)][k]
		for s in (-1, 1):
			q = []; b = min(bevel, h[i] * .5, h[j] * .5)
			for a, d, e in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)): v = np.zeros(3); v[k] = s * h[k]; v[i] = a * (h[i] - b); v[j] = d * (h[j] - b); q.append(v)
			q = np.array(q); uv = np.stack([u0 + q[:, 0] / 1.8, (row + .5 + (q[:, 1] + q[:, 2]) / max(h[1], h[2]) * .4) * PLANK], 1) if k else np.stack([q[:, 1] / 1.8, (row + .5) * PLANK + q[:, 2] * .2], 1)
			part.add(np.asarray(c) + q @ axes, np.tile(axes[k] * s, (4, 1)), uv, col, [(0, 1, 2), (0, 2, 3)])
	for k in range(3):  # the worn edges between the faces
		i, j = [(1, 2), (0, 2), (0, 1)][k]
		if h[k] < .03: continue
		for s in (-1, 1):
			for t in (-1, 1):
				b = min(bevel, h[i] * .5, h[j] * .5); q = []
				for e in (-1, 1): v = np.zeros(3); v[k] = e * h[k]; v[i] = s * h[i]; v[j] = t * (h[j] - b); w = v.copy(); w[i] = s * (h[i] - b); w[j] = t * h[j]; q += [v, w]
				q = np.array(q); d = np.zeros(3); d[i], d[j] = s, t; part.add(np.asarray(c) + q @ axes, np.tile(d @ axes, (4, 1)), np.stack([u0 + q[:, 0] / 1.8, np.full(4, (row + .5) * PLANK)], 1), (1, col[1] + .22, inside, 1), [(0, 2, 3), (0, 3, 1)])
def tube(part, points, sides=6, c=None, row=None, close=True, flat=1.0, side=None):
	"""points: (place, radius) one after the other. flat: how thick it is across the way `side`."""
	Q = np.array([q for q, r in points], float); R = np.array([r for q, r in points], float); d = unit(Q[-1] - Q[0]); a = unit(np.cross(d, V(0, 0, 1) if abs(d[2]) < .9 else V(1, 0, 0))) if side is None else unit(side - d * (side @ d)); b = np.cross(d, a); c = shade() if c is None else c; row = rng.integers(13) if row is None else row
	t = np.linspace(0, 2 * math.pi, sides + 1); ring = np.cos(t)[:, None] * a * flat + np.sin(t)[:, None] * b; n = np.cos(t)[:, None] * a / flat + np.sin(t)[:, None] * b; far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]) / 1.8
	P = Q[:, None] + ring[None] * R[:, None, None]; sheet(part, P, unit(n)[None], np.stack(np.broadcast_arrays(far[:, None], (row + .1 + .8 * np.abs(np.linspace(-1, 1, sides + 1)))[None] * PLANK), -1).reshape(-1, 2), c)
	if close:
		for i, s in ((0, -1), (-1, 1)):
			if R[i] > .004: part.add(P[i, :-1], np.tile(d * s, (sides, 1)), np.tile([far[i], (row + .5) * PLANK], (sides, 1)), c, [(0, k, k + 1) for k in range(1, sides - 1)])
def sweep(part, Q, profile, side, up, c, row, normals=None):
	"""A bar with this profile, points of (side, up), along the places Q."""
	Q, side, up = np.asarray(Q), np.asarray(side), np.asarray(up); far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]) / 1.8; pr = np.asarray(profile, float); m = pr.mean(0)
	for k in range(len(pr) - 1):
		a, b = pr[k], pr[k + 1]; n = np.array([b[1] - a[1], a[0] - b[0]]); n = n if n @ ((a + b) / 2 - m) > 0 else -n
		P = np.stack([Q + side * a[0] + up * a[1], Q + side * b[0] + up * b[1]]); sheet(part, P, (side * n[0] + up * n[1])[None], np.stack(np.broadcast_arrays(far[None], np.array([[row + .15], [row + .85]]) * PLANK), -1).reshape(-1, 2), c)

# --- the hull: planks that lap over each other, ribs, benches, rail
STRAKES = 9; TS = np.concatenate([np.linspace(0, .7, 13), np.linspace(.76, .95, 5), [.98, 1]])
SEATS = [2.05, .90, -.25]; SEAT_Z = [rail(y) - .165 for y in SEATS]; FLOOR = .10
OARS = [(y - .43, s) for y in SEATS for s in (1, -1)]
def build_hull(wood):
	bands = np.concatenate([[.10], np.linspace(.27, 1, STRAKES)]); under_floor = np.array([np.interp(FLOOR - .03, hull(t, np.linspace(0, 1, 60))[:, 2], np.linspace(0, 1, 60)) for t in TS])
	for s in (1, -1):
		mirror = V(s, 1, 1)
		for k in range(STRAKES):
			a0, a1 = bands[k], bands[k + 1]; out0, out1 = .026, .003; fade = np.interp(TS, [0, .05, .9, 1], [.6, 1, 1, .25])  # near the stem the laps become flush
			lo, hi = hull(TS, a0) + outward(TS, a0) * (out0 * fade)[:, None], hull(TS, a1) + outward(TS, a1) * out1; under = hull(TS, a0) + outward(TS, a0) * out1; n = outward(TS, (a0 + a1) / 2); far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((lo + hi) / 2, axis=0), axis=1))]) / 1.8 + rng.random(); row = (k * 5 + (7 if s > 0 else 2)) % 13; col = shade()
			uv = np.stack(np.broadcast_arrays(far[None], np.array([[row + .06], [row + .96]]) * PLANK), -1).reshape(-1, 2); P = np.stack([lo, hi]) * mirror; sheet(wood, P, np.stack([n * .96 + V(0, 0, -.02), n]) * mirror, uv, col)
			sheet(wood, np.stack([under, lo]) * mirror, (V(0, 0, -1) + n * .25) * mirror, np.stack(np.broadcast_arrays(far[None], np.array([[row + .03], [row + .06]]) * PLANK), -1).reshape(-1, 2), (.8, col[1], 0, 1))
		for k in range(1, STRAKES):  # the same planks from inside
			lo, hi = np.maximum(bands[k], under_floor), np.maximum(bands[k + 1], under_floor); P = np.stack([hull(TS, lo) - outward(TS, lo) * .030, hull(TS, hi) - outward(TS, hi) * .012])  # each hangs a little over the one below, so that no gap shows from above
			far = P[0, :, 1] / 1.8 + rng.random(); row = (k * 5 + (3 if s > 0 else 9)) % 13
			sheet(wood, P * mirror, -outward(TS, (bands[k] + bands[k + 1]) / 2) * mirror, np.stack(np.broadcast_arrays(far[None], np.array([[row + .04], [row + .96]]) * PLANK), -1).reshape(-1, 2), shade(1))
		for y in np.arange(-4.15, 4.0, .46):  # ribs
			t = at_of(y); a = np.linspace(np.interp(t, TS, under_floor), .985, 4); Q = hull(t, a); n = -outward(np.full(4, t), a); d = V(0, 1, 0); r = rng.integers(13); sweep(wood, (Q + n * .02) * mirror, [(-.032, 0), (-.028, .045), (.028, .045), (.032, 0)], np.tile(d, (4, 1)), n * mirror, shade(1), r)
		Q = hull(TS, 1); o = outward(TS, 1); o = unit(o * V(1, 1, 0)); c = (1, .62, 0, 1)  # the rail, and the wale below it
		sweep(wood, Q * mirror, [(-.055, -.03), (-.055, .026), (-.040, .036), (.030, .036), (.044, .026), (.044, -.034), (.006, -.040)], o * mirror, np.tile(V(0, 0, 1), (len(TS), 1)), c, 4 if s > 0 else 6)
		a = np.full(len(TS), bands[-2] + .012); sweep(wood, (hull(TS, a) + outward(TS, a) * .012) * mirror, [(0, -.032), (.030, -.026), (.030, .026), (0, .034)], outward(TS, a) * mirror, np.tile(V(0, 0, 1), (len(TS), 1)), (1, .50, 0, 1), 1)
		Q = hull(TS[2:17], .80); sweep(wood, (Q - outward(TS[2:17], .80) * .055) * mirror, [(.03, -.03), (-.022, -.026), (-.022, .026), (.03, .03)], outward(TS[2:17], .80) * mirror, np.tile(V(0, 0, 1), (15, 1)), shade(1), 8)  # what the benches lie on
	# the stern: boards across, a post, the rudder and its tiller
	A = bands; x, z = hull(0, A)[:, 0], hull(0, A)[:, 2]; y = hull(0, A)[:, 1]
	for k in range(STRAKES):
		for inner in (0, 1):
			g = np.linspace(-1, 1, 5); P = np.stack([np.stack([g * (x[q] + (0 if inner else .018)), np.full(5, y[q] - .012 + .05 * inner), np.full(5, z[q])], -1) for q in (k, k + 1)]); row = (k * 3 + 5) % 13; sheet(wood, P, V(0, 1 if inner else -1, .1 * (1 - 2 * inner)), np.stack([P[..., 0].ravel() / 1.8 + .3 * k, np.repeat([(row + .05) * PLANK, (row + .95) * PLANK], 5)], -1), shade(inner))
	top = z[-1]; g = np.linspace(-1, 1, 7); Q = np.stack([g * (x[-1] + .02), np.full(7, y[-1] + .012), top + .02 + .07 * (1 - g * g)], -1); sweep(wood, Q, [(-.045, -.05), (-.045, .024), (-.03, .034), (.03, .034), (.045, .024), (.045, -.05)], np.tile(V(0, 1, 0), (7, 1)), np.tile(V(0, 0, 1), (7, 1)), (1, .6, 0, 1), 3)
	P = np.stack([Q - V(0, .015, 0), np.stack([Q[:, 0], Q[:, 1] - .015, np.full(7, top - .01)], -1)]); sheet(wood, P, V(0, -1, 0), np.stack([P[..., 0].ravel() / 1.8, np.repeat([.2, .24], 7)], -1), shade())
	stern = y[-1]; box(wood, (0, stern - .035 + .06, .22), (.50, .035, .05), np.array([(0, -.16, 1), (0, 1, .16), (1, 0, 0)]) / [[1.013], [1.013], [1]], bevel=.01)
	for q0, q1, w0, w1 in ((-.62, .36, .46, .34), (.36, 1.10, .34, .15)):  # the rudder, wide in the water and narrow above
		lean = lambda z: stern + .20 * (1 - (z + .06) / (top + .06)) - .07 - .06; P = []
		for z_, w in ((q0, w0), (q1, w1)): P.append([(lean(z_), z_), (lean(z_) - w, z_)])
		for s in (1, -1): p = [(s * .024, P[0][0][0], P[0][0][1]), (s * .024, P[0][1][0], P[0][1][1]), (s * .020, P[1][1][0], P[1][1][1]), (s * .024, P[1][0][0], P[1][0][1])]; wood.add(p, [(s, 0, 0)] * 4, [(q[2] / 1.8, (9.1 + (lean(q[2]) - q[1]) * 1.7) * PLANK) for q in p], (1, .5, 0, 1), [(0, 1, 2), (0, 2, 3)])
		p = [(-.024, P[0][1][0], P[0][1][1]), (.024, P[0][1][0], P[0][1][1]), (.020, P[1][1][0], P[1][1][1]), (-.020, P[1][1][0], P[1][1][1])]; wood.add(p, [(0, -1, 0)] * 4, [(q[2] / 1.8, .4) for q in p], (1, .7, 0, 1), [(0, 1, 2), (0, 2, 3)])
	box(wood, (0, stern - .21, 1.06), (.085, .075, .045), np.array([(0, 0, 1), (0, 1, 0), (1, 0, 0)]), bevel=.012); tube(wood, [(V(0, stern - .24, 1.07), .030), (V(.03, stern + .45, 1.10), .027), (V(*TILLER) + V(.01, .14, .0), .019)], 7, (1, .72, 0, 1), 2)
	# the stem
	a = np.linspace(0, 1, 9); Q = hull(1, a) * V(0, 1, 1); Q = np.concatenate([Q, [Q[-1] + V(0, .015, .16)]]); d = unit(np.gradient(Q, axis=0)); out = np.stack([np.zeros(10), d[:, 2], -d[:, 1]], -1); sweep(wood, Q, [(-.07, .13), (-.05, -.012), (-.036, -.075), (.036, -.075), (.05, -.012), (.07, .13), (-.07, .13)], np.tile(V(1, 0, 0), (10, 1)), -out, (1, .5, 0, 1), 5); e = Q[-1]; p = [e + V(x_, 0, 0) + out[-1] * y_ for x_, y_ in ((-.07, -.13), (-.05, .02), (-.036, .075), (.036, .075), (.05, .02), (.07, -.13))]; wood.add(p, [(0, 0, 1)] * 6, [(.1, .4)] * 6, (1, .7, 0, 1), [(0, i, i + 1) for i in range(1, 5)])
	# floor, benches with knees, the seats of the stern
	ys = np.concatenate([np.linspace(-4.45, -3, 6), np.linspace(-2.2, 2.2, 5), [2.7, 3.1, 3.5, 3.9, 4.15, 4.4]]); w = np.array([max(width_at(y, FLOOR) + .03, .04) for y in ys]); g = np.linspace(-1, 1, 5); P = np.stack([np.stack([g * q, np.full(5, y), np.full(5, FLOOR)], -1) for y, q in zip(ys, w)]); sheet(wood, P, V(0, 0, 1), np.stack([P[..., 1].ravel() / 1.8, P[..., 0].ravel() * PLANK / .20 + .5 * PLANK], -1), (1, .35, 1, 1))
	X = np.eye(3)
	for y, z in list(zip(SEATS, SEAT_Z)) + [(BOW[1], BOW[2])]:
		w = width_at(y, z) - .01; box(wood, (0, y, z - .022), (w, .125, .022), X, 1)
		for s in (1, -1): box(wood, (s * (w - .06), y, z + .06), (.075, .022, .055), X, 1); box(wood, (0, y + s * 0, z - .12), (.022, .06, .10), X, 1) if s > 0 else None
	for y in (-3.92, -3.68): box(wood, (0, y, HELM[2] - .04), (width_at(y - .1, HELM[2]) - .01, .112, .02), X, 1)
	for s in (1, -1): box(wood, (s * .82, -3.08, HELM[2] - .04), (.46, .13, .02), np.array([(s * .09, .996, 0), (.996, -s * .09, 0), (0, 0, 1)]), 1)
	box(wood, (0, -2.66, HELM[2] - .12), (.95, .018, .10), X, 1)
	for y in (-1.02, .13, 1.28): z = FLOOR + .05; box(wood, (0, y, z), (width_at(y, z) - .05, .035, .035), X, 1)  # the rowers' feet stand against these
	for y, s in OARS:  # pins for the oars, on a block
		t = at_of(y); p = hull(t, 1) * V(s, 1, 1) + V(0, 0, .036); d = unit((hull(t + .01, 1) - hull(t - .01, 1)) * V(s, 1, 1)); o = V(d[1], -d[0], 0); box(wood, p + V(0, 0, .014) - o * s * .004, (.21, .040, .016), np.array([d, o, V(0, 0, 1)]), bevel=.012)
		for e in (-1, 1): tube(wood, [(p + d * .062 * e + V(0, 0, .02), .015), (p + d * .066 * e + V(0, 0, .155), .012)], 4, (1, .75, 0, 1))
	for k in range(3):  # a coiled rope in the bow
		g = np.linspace(0, 2 * math.pi, 13); r = .19 - .032 * (k % 2) - .02 * (k // 2); Q = np.stack([.02 + r * np.cos(g), 3.72 + r * .9 * np.sin(g), np.full(13, rail(3.7) - .33 + .024 * k)], -1); o = unit(Q - V(.02, 3.72, 0) * 1 - V(0, 0, 1) * Q[:, 2:]); sweep(wood, Q, [(.017, 0), (.0, .016), (-.017, 0)], o, np.tile(V(0, 0, 1), (13, 1)), (.9, 1.1, 1, 1), 11)
	box(wood, (0, 3.75, rail(3.7) - .36), (.40, .25, .015), X, 1)

TILLER = (.05, -3.42, 1.06); HELM = (.33, -3.80, .52); BOW = (0.0, 3.02, rail(3.02) - .25)

# --- the oars: how one stroke goes. t = 0: the blades go into the water at the bow side
LOOM, BLADE = 3.25, .95
def stroke(t):
	"""How far the oar is turned to the bow, how deep the blade is (1 in the water, -1 above it), and how flat it lies."""
	a = 2 * math.pi * t; return math.radians(1.5 + 28.5 * math.cos(a)), math.tanh(2.3 * math.sin(a)) / math.tanh(2.3), float(step(.50, .66, t % 1) * (1 - step(.84, .97, t % 1)))
class Oar:
	def __init__(self, y, s, late=0.0): self.pin = hull(at_of(y), 1) * V(s, 1, 1) + V(0, 0, .036 + .024 + .022); self.s, self.late, self.inboard = s, late, abs(self.pin[0]) - .20
	def at(self, t):
		"""Its frame: to the blade, across, up; and the turn of the blade."""
		turn, deep, flat = stroke(t + self.late); low = math.asin((self.pin[2] + (.13 if deep > 0 else -.40) * abs(deep)) / LOOM); d = V(self.s * math.cos(turn) * math.cos(low), math.sin(turn) * math.cos(low), -math.sin(low)); a = unit(np.cross(V(0, 0, 1), d)); return np.array([d, a, np.cross(d, a)]), flat
	def places(self, t, far):
		return self.pin + self.at(t)[0][0] * far
def build_oars(part, oars):
	for o in oars:
		local = Part(); far = [-o.inboard, -o.inboard + .02, -o.inboard + .52, -o.inboard + .60, .25, LOOM - BLADE]; r = [.016, .019, .020, .031, .032, .024]; c = (1, .70 + .25 * rng.random(), 0, 1)
		tube(local, [(V(q, 0, 0), w) for q, w in zip(far, r)], 6, c, rng.integers(13)); k = np.linspace(LOOM - BLADE - .02, LOOM, 6); w = np.array([.022, .050, .070, .080, .084, .078]); h = np.array([.022, .016, .013, .012, .010, .007]); row = rng.integers(13)
		for s in (1, -1): P = np.stack([np.stack([k, np.zeros(6), -w], -1), np.stack([k, s * h, np.zeros(6)], -1), np.stack([k, np.zeros(6), w], -1)]); N = np.stack([np.tile(V(0, s, -.35), (6, 1)), np.tile(V(0, s, 0), (6, 1)), np.tile(V(0, s, .35), (6, 1))]); sheet(local, P, N, np.stack(np.broadcast_arrays(k[None] / 1.8, np.array([[row + .1], [row + .5], [row + .9]]) * PLANK), -1).reshape(-1, 2), c)
		p, n, uv, col, f = local.all(); poses = []
		for j in range(POSES):
			F, flat = o.at(j / POSES); g = flat * math.radians(72) * np.clip((p[:, 0] - .3) / .2, 0, 1) * o.s; q = np.stack([p[:, 0], p[:, 1] * np.cos(g) - p[:, 2] * np.sin(g), p[:, 1] * np.sin(g) + p[:, 2] * np.cos(g)], 1); m = np.stack([n[:, 0], n[:, 1] * np.cos(g) - n[:, 2] * np.sin(g), n[:, 1] * np.sin(g) + n[:, 2] * np.cos(g)], 1); poses.append((o.pin + q @ F, m @ F))
		part.add(poses[0][0], poses[0][1], uv, col, f); part.moves.append(poses)

# --- the people: a distance to a clothed body at every place, which becomes a fine mesh, a coarse one and a picture
def cone(P, a, b, r1, r2): ba = b - a; t = np.clip(((P - a) @ ba) / (ba @ ba), 0, 1); return np.linalg.norm(P - a - t[..., None] * ba, axis=-1) - (r1 + (r2 - r1) * t)
def egg(P, c, r, R=None):
	q = P - c; q = q @ R.T if R is not None else q; r = np.asarray(r, float); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def join(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def ridges(P, ways, seed):
	"""Folds: soft ridges across each of these ways; the length of a way says how many there are in a metre."""
	r = np.random.default_rng(seed); w = P + .016 * np.sin(P[..., [1, 2, 0]] * 23 + r.random(3) * 6) + .008 * np.sin(P[..., [2, 0, 1]] * 51 + r.random(3) * 6); f = 0
	for d in ways: f = f + (1 - np.abs(np.sin(w @ np.asarray(d, float) * math.pi + r.random() * 6))) ** 2 * (.55 + .45 * np.sin(w @ (r.normal(size=3) * 9) + r.random() * 6))
	return f / len(ways)
def spin(axis, a): return np.array(Matrix.Rotation(a, 3, Vector(axis)))
def bend(a, b, l1, l2, pole):
	"""Where the elbow is between shoulder and wrist, and the wrist when it is too far."""
	d = b - a; n = np.linalg.norm(d); m = min(n, (l1 + l2) * .995); d = d / n; b = a + d * m; x = (l1 * l1 - l2 * l2 + m * m) / (2 * m); h = math.sqrt(max(l1 * l1 - x * x, 1e-6)); q = unit(pole - d * (pole @ d)); return a + d * x + q * h, b

class Man:
	"""Sits at `seat` (on the bench, in the boat) and looks along `face` (0: to the bow). Its own axes: x to its right, y ahead, z up."""
	def __init__(self, seat, face, clothes, seed, oar=None, hands=None, lean=0.0, size=1.0, look=0.0, feet=.60):
		self.seat, self.turn, self.clothes, self.seed, self.oar, self.hands, self.lean, self.size, self.look, self.feet = V(*seat), spin((0, 0, 1), math.radians(face)), clothes, seed, oar, hands, lean, size, look, feet
	def own(self, p): return (p - self.seat) @ self.turn / self.size
	def boat(self, p): return p * self.size @ self.turn.T + self.seat
	def joints(self, t):
		"""All joints at this time of the stroke, and a frame for each bone."""
		if self.oar: turn, deep, flat = stroke(t + self.oar.late); lean = math.radians(5 + 24 * (turn / math.radians(28.5))) + math.radians(3) * deep
		else: lean = math.radians(self.lean + 1.8 * math.sin(2 * math.pi * t + self.seed))
		J = {}; hip = V(0, .0, .095); low = spin((1, 0, 0), -lean * .35); up = spin((1, 0, 0), -lean); J['hip'] = hip; J['waist'] = hip + low @ V(0, 0, .15); J['neck'] = J['waist'] + up @ V(0, .005, .315); nod = spin((0, 0, 1), self.look) @ spin((1, 0, 0), -lean * .30 - math.radians(4)); J['head'] = J['neck'] + spin((1, 0, 0), -lean * .55) @ V(0, .02, .165); J['low'], J['up'], J['nod'] = low, up, nod
		if self.oar:
			F, flat = self.oar.at(t); ends = [self.oar.places(t, -self.oar.inboard + q) for q in (.09, .43)]; ends = [self.own(e + F[2] * .010) for e in ends]; ends.sort(key=lambda e: e[0]); grip = unit(self.turn.T @ F[0])
		else: ends = [V(*h) for h in self.hands]; grip = V(1, 0, 0)
		for s, name, hand in ((-1, 'l', ends[0]), (1, 'r', ends[1])):
			a = J['neck'] + up @ V(s * .180, -.005, -.075); back = unit(a - hand) if self.oar else unit(a - hand); wrist = hand + back * .062 + V(0, 0, .012); reach = np.linalg.norm(wrist - a); a = a + unit(wrist - a) * .05 * float(step(.46, .60, reach)); e, wrist = bend(a, wrist, .295, .262, V(s * .55, -.35, -1.0)); J['arm' + name], J['elbow' + name], J['wrist' + name], J['hand' + name] = a, e, wrist, hand
			h = V(s * .092, .02, .09); f = V(s * (.13 if self.oar else .17), self.feet, -(self.seat[2] - FLOOR) / self.size + .085); k, f = bend(h, f, .43, .415, V(s * .25, .25, 1)); J['thigh' + name], J['knee' + name], J['foot' + name] = h, k, f
		J['grip'] = grip; return J
	def bones(self, J):
		"""Origin and axes of each bone, to carry the skin from one pose to another."""
		B = {'hip': (J['hip'], J['low']), 'chest': (J['waist'], J['up']), 'head': (J['head'], J['nod'])}
		def limb(a, b, n): d = unit(b - a); n = unit(n - d * (n @ d)); return a, np.stack([d, n, np.cross(d, n)], 1)
		for q in 'lr':
			a, e, w, h = (J[k + q] for k in ('arm', 'elbow', 'wrist', 'hand')); n = np.cross(e - a, w - e); B['upper' + q] = limb(a, e, n); B['fore' + q] = limb(e, w, n); B['hand' + q] = limb(h, h + J['grip'], h - w)
		return B
	# Each piece: item (what it is of), bone, distance, box. Items are smooth in themselves and laid over each other.
	def pieces(self, J):
		c = self.clothes; L = []; up, low, nod = J['up'], J['low'], J['nod']; coat = c['top'] == 'coat'; loose = c['top'] == 'shirt'; fat = .010 if coat else .004
		def con(item, bone, a, b, r1, r2): a, b = np.asarray(a, float), np.asarray(b, float); R = max(r1, r2); L.append((item, bone, lambda P: cone(P, a, b, r1, r2), np.minimum(a, b) - R, np.maximum(a, b) + R))
		def egg_(item, bone, m, r, R=None): m = np.asarray(m, float); R_ = R.T if R is not None else None; L.append((item, bone, lambda P: egg(P, m, r, R_), m - max(r), m + max(r)))
		W, N, H = J['waist'], J['neck'], J['head']; ch = lambda *p: W + up @ V(*p); he = lambda *p: H + nod @ V(*p)
		# breeches, stockings, shoes
		egg_('legs', 'hip', J['hip'] + V(0, -.01, -.005), (.178 + fat, .145, .115)); egg_('legs', 'hip', J['hip'] + low @ V(0, -.01, .08), (.155 + fat, .118, .11), low)
		for q, s in (('l', -1), ('r', 1)):
			h, k, f = J['thigh' + q], J['knee' + q], J['foot' + q]; con('legs', 'hip', h, k, .092, .072); con('legs', 'hip', h * .45 + k * .55, k * .92 + h * .08, .090, .080); con('legs', 'hip', k, k * .82 + f * .18, .068, .062); con('hose', 'hip', k, k * .55 + f * .45, .050, .054); con('hose', 'hip', k * .55 + f * .45, f, .054, .036); toe = f + V(s * .035, .175, -.045); con('shoe', 'hip', f + V(0, -.035, -.045), toe, .043, .034); con('shoe', 'hip', f + V(0, -.02, -.01), f + V(0, .06, -.035), .044, .040)
			if coat: con('top', 'hip', h + V(s * .012, -.03, .030), h * .18 + k * .82 + V(s * .012, 0, .016), .122, .112)
		# the body
		a = .012 if coat else .0; egg_('top', 'chest', ch(0, .008, .02), (.150 + a, .118 + a, .13), up); egg_('top', 'chest', ch(0, .012, .155), (.158 + a, .118 + a, .16), up); egg_('top', 'chest', ch(0, -.004, .215), (.172 + a, .098 + a, .085), up); [con('top', 'chest', ch(q * .035, -.012, .300), ch(q * .165, -.006, .245), .050, .056) for q in (-1, 1)]
		if coat or c['top'] == 'jacket': egg_('top', 'hip', J['hip'] + low @ V(0, -.012, .045), (.214 if coat else .176, .176 if coat else .136, .115 if coat else .10), low)
		con('neck', 'chest', N + up @ V(0, .0, -.05), H + nod @ V(0, -.012, -.09), .056, .052)
		if c.get('band'): egg_('band', 'chest', N + up @ V(0, .018, -.030), (.125, .098, .032), up)
		else: con('band' if c.get('scarf') else 'top', 'chest', N + up @ V(-.035, .006, -.020), N + up @ V(.035, .006, -.020), .052, .052)
		if c.get('scarf'): con('band', 'chest', N + up @ V(0, .075, -.045), N + up @ V(.012, .115, -.115), .022, .012)
		r = {'shirt': (.066, .064, .066, .048), 'jacket': (.066, .058, .057, .046), 'coat': (.070, .064, .064, .058), 'vest': (.062, .060, .064, .047)}[c['top']]; arm = 'sleeve' if c['top'] == 'vest' else 'top'; rolled = c.get('rolled', False)
		for q, s in (('l', -1), ('r', 1)):
			a, e, w, h = (J[k + q] for k in ('arm', 'elbow', 'wrist', 'hand')); con('top', 'chest', a * .55 + ch(s * .10, 0, .22) * .45, a, .066, .062 + fat); con(arm, 'upper' + q, a, e, r[0], r[1])
			if rolled: con(arm, 'fore' + q, e, e * .72 + w * .28, r[1] + .004, r[1]); con('skin', 'fore' + q, e, w, .046, .030)
			else: con(arm, 'fore' + q, e, e * .35 + w * .65, r[1], r[2] * .93); con(arm, 'fore' + q, e * .35 + w * .65, e * .05 + w * .95, r[2] * .93, r[3]); con('cuff' if coat or c['top'] != 'shirt' else arm, 'fore' + q, e * .10 + w * .90, e * .0 + w * 1.0, r[3] + (.012 if coat else -.004), r[3] + (.010 if coat else -.006))
			g = J['grip']; b = unit(h - w); n = unit(np.cross(g, b)); con('skin', 'hand' + q, w, h, .031, .036); con('skin', 'hand' + q, h - g * .030 + b * .008, h + g * .030 + b * .008, .036, .034); con('skin', 'hand' + q, h - g * .028 + b * .034 - n * .01, h + g * .028 + b * .034 - n * .01, .020, .019)
		# the head
		egg_('skin', 'head', he(0, -.004, .012), (.077, .096, .090), nod); egg_('skin', 'head', he(0, .036, -.050), (.056, .060, .070), nod); con('skin', 'head', he(-.012, .076, -.098), he(.012, .076, -.098), .019, .019); con('skin', 'head', he(0, .094, .004), he(0, .113, -.034), .009, .0135); con('skin', 'head', he(-.036, .078, .016), he(.036, .078, .016), .013, .013)
		for s in (-1, 1): egg_('skin', 'head', he(s * .040, .064, -.034), (.024, .022, .020), nod); egg_('skin', 'head', he(s * .078, -.004, -.018), (.012, .021, .031), nod)
		hair = c.get('hair', 'short')
		if hair != 'none': egg_('hair', 'head', he(0, -.022, .010), (.086, .092, .098), nod); con('hair', 'head', he(0, -.05, -.03), he(0, -.062, -.085 if hair == 'short' else -.150), .066, .052 if hair == 'short' else .060)
		if hair == 'long':
			for s in (-1, 1): con('hair', 'head', he(s * .068, -.012, -.02), he(s * .072, -.004, -.135), .026, .030)
		if c.get('beard'): egg_('beard', 'head', he(0, .046, -.090), (.054, .050, .042 + .012 * (c['beard'] > 1)), nod); con('beard', 'head', he(0, .082, -.095), he(0, .078, -.13 - .03 * (c['beard'] > 1)), .024, .012); con('beard', 'head', he(-.022, .098, -.057), he(.022, .098, -.057), .0095, .0095)
		kind = c['hat']; T = nod @ spin((1, 0, 0), math.radians(c.get('tilt', 6)))
		if kind == 'cap': egg_('hat', 'head', he(0, -.014, .038), (.090, .106, .094), nod); egg_('hat', 'head', he(0, -.035, .118), (.045, .055, .035), nod); L.append(('roll', 'head', lambda P: ring(P, he(0, -.010, .036), T, .086, .102, .017), H - .15, H + .15))
		if kind == 'cloth': egg_('hat', 'head', he(0, -.010, .024), (.084, .104, .093), nod); con('hat', 'head', he(.01, -.105, .01), he(.03, -.135, -.075), .020, .010); con('hat', 'head', he(-.01, -.105, .01), he(-.035, -.130, -.055), .018, .010)
		if kind == 'felt':
			w = c.get('brim', .185); egg_('hat', 'head', H + T @ V(0, -.010, .075), (.088, .102, .085), T); con('hat', 'head', H + T @ V(0, -.012, .09), H + T @ V(0, -.014, .125), .072, .060); L.append(('hat', 'head', lambda P: brim(P, H + T @ V(0, -.008, .058), T, w, self.seed), H - .27, H + .27)); L.append(('roll', 'head', lambda P: ring(P, H + T @ V(0, -.010, .080), T, .086, .100, .010), H - .2, H + .2))
		return L
	SOFT = {'legs': .045, 'top': .045, 'hose': .03, 'shoe': .02, 'skin': .016, 'sleeve': .03, 'hair': .03, 'beard': .02, 'hat': .012, 'band': .02, 'neck': .02, 'cuff': .01, 'roll': .01}
	def folds(self, item, P, J, d):
		"""How much further out the cloth is there."""
		s = self.seed * 17 + len(item); c = self.clothes
		if item == 'legs': return .010 * ridges(P, [(4, 16, 10), (-6, 13, 14), (3, 9, 20)], s) + .004 * np.sin(P[..., 1] * 60 + P[..., 0] * 20)
		if item in ('top', 'sleeve'):
			arms = 0; body = .0065 * ridges(P, [(9, 3, 13), (-10, 4, 12), (3, 8, 17)], s) if c['top'] != 'coat' else .008 * ridges(P, [(12, 3, 5), (-9, 6, 9)], s)
			for q in 'lr':
				a, e, w = J['arm' + q], J['elbow' + q], J['wrist' + q]; near = np.minimum(np.linalg.norm(P - e, axis=-1), .3); on = 1 - step(.055, .10, np.minimum(cone(P, a * .8 + e * .2, e, .05, .05), cone(P, e, w, .05, .05)) + .05); u = unit(e - a); v = unit(w - e); arms = arms + on * (.0115 * ridges(P, [u * 21 + V(4, 0, 3), v * 23 - V(3, 2, 4), (u + v) * 13], s + 5) * (.45 + .75 * np.exp(-(near / .10) ** 2))); body = body * (1 - on)
			return body + arms
		if item in ('hair', 'beard'): return .006 * ridges(P, [(38, 14, 5), (-22, 34, 6)], s)
		if item == 'hat': return .003 * ridges(P, [(10, 8, 14), (-9, 12, 7)], s) if c['hat'] != 'cloth' else .006 * ridges(P, [(14, 12, 20), (-14, 10, 18)], s)
		if item == 'roll' and c['hat'] == 'cap': return .0025 * np.sin(np.arctan2(P[..., 0] - J['head'][0], P[..., 1] - J['head'][1]) * 46)
		return 0
	def fine(self, J, size):
		"""The mesh of all of it, with the item each corner is of, and how much light gets there."""
		L = self.pieces(J); items = list(dict.fromkeys(p[0] for p in L)); lo = np.min([p[3] for p in L], 0) - .03; hi = np.max([p[4] for p in L], 0) + .03; n = np.ceil((hi - lo) / size).astype(int) + 1; all_ = np.full(n, .05, np.float32); which = np.zeros(n, np.uint8); ax = [lo[k] + np.arange(n[k]) * size for k in range(3)]
		for i, item in enumerate(items):
			mine = [p for p in L if p[0] == item]; a = np.maximum(((np.min([p[3] for p in mine], 0) - .04 - lo) / size).astype(int), 0); b = np.minimum(((np.max([p[4] for p in mine], 0) + .04 - lo) / size).astype(int) + 1, n); G = np.stack(np.meshgrid(*[ax[k][a[k]:b[k]] for k in range(3)], indexing='ij'), -1); d = None
			for p in mine: e = p[2](G); d = e if d is None else join(d, e, self.SOFT[item])
			if item == 'hair': q = (G - J['head']) @ J['nod']; d = np.maximum(d, (q[..., 1] - .030 - .25 * np.maximum(q[..., 2] - .03, 0)))  # not over the face
			if item == 'skin':
				for s in (-1, 1): m = J['head'] + J['nod'] @ V(s * .033, .104, -.006); e = -(np.linalg.norm(G - m, axis=-1) - .017); d = -join(-d, -e, .012)
				q = (G - J['head']) @ J['nod']; d = d + .0045 * np.exp(-((q[..., 2] + .072) / .004) ** 2 - (q[..., 0] / .026) ** 2) * (q[..., 1] > .06)
			near = d < .03
			if near.any(): f = self.folds(item, G[near], J, d[near]); d[near] = d[near] - f
			S = (slice(a[0], b[0]), slice(a[1], b[1]), slice(a[2], b[2])); less = d < all_[S]; all_[S] = np.where(less, d, all_[S]); which[S] = np.where(less, i, which[S])
		g = openvdb.FloatGrid(); g.background = .05; g.copyFromArray(all_); p, quads = g.convertToQuads(isovalue=0.0); quads = quads[:, ::-1]; i = np.clip(np.round(p).astype(int), 1, n - 2)
		k = tuple(i.T); nn = unit(np.stack([all_[i[:, 0] + 1, i[:, 1], i[:, 2]] - all_[i[:, 0] - 1, i[:, 1], i[:, 2]], all_[i[:, 0], i[:, 1] + 1, i[:, 2]] - all_[i[:, 0], i[:, 1] - 1, i[:, 2]], all_[i[:, 0], i[:, 1], i[:, 2] + 1] - all_[i[:, 0], i[:, 1], i[:, 2] - 1]], -1).astype(float)); light = np.ones(len(p))
		for far, much in ((.012, .35), (.025, .45), (.045, .55)): q = np.clip(np.round(p + nn * far / size).astype(int), 0, n - 1); light *= 1 - much * np.clip(1 - all_[tuple(q.T)] / far, 0, 1)
		return lo + p * size, quads, np.array(items)[which[k]], light
	def weights(self, P, J):
		"""How much each bone moves these corners: by the distance to what is on it."""
		B = list(self.bones(J)); D = np.full((len(P), len(B)), .5)
		for item, bone, f, a, b in self.pieces(J): k = B.index(bone); D[:, k] = np.minimum(D[:, k], np.maximum(f(P), -.02) + (.03 if item in ('skin', 'neck') and bone == 'chest' else 0))
		W = np.exp(-(D - D.min(1, keepdims=True)) / .014); W[W < .02] = 0; return B, W / W.sum(1, keepdims=True)
	def moved(self, P, N, rest, t):
		"""Places and normals at this time, in the boat."""
		B, W = self.weights(P, rest); a, b = self.bones(rest), self.bones(self.joints(t)); q, m = np.zeros_like(P), np.zeros_like(P)
		for k, name in enumerate(B): (o0, R0), (o1, R1) = a[name], b[name]; q += W[:, k:k + 1] * ((P - o0) @ R0 @ R1.T + o1); m += W[:, k:k + 1] * (N @ R0 @ R1.T)
		return self.boat(q), unit(m) @ self.turn.T
	def paint(self, P, item, light):
		"""The colour of each corner, as numbers and not as the screen shows them."""
		J = self.rest; c = self.clothes['colours']; out = np.zeros((len(P), 3)); lin = lambda h: np.array([(lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]); top = c['top']
		base = dict(legs=c['legs'], top=top, sleeve=c.get('sleeve', 'cfc4ae'), hose=c.get('hose', '9c917c'), shoe='2a1d15', skin=c.get('skin', 'b97f5e'), neck=c.get('skin', 'b97f5e'), hair=c.get('hair', '3a261a'), beard=c.get('hair', '3a261a'), hat=c['hat'], roll=c.get('roll', c['hat']), band=c.get('band', 'cfc4ae'), cuff=c.get('cuff', c.get('sleeve', 'cfc4ae')))
		for k, h in base.items(): out[item == k] = lin(h)
		if top == 'coat' or self.clothes['top'] == 'coat':  # it reaches to the knees, with an even hem
			for q in 'lr': a, b = J['thigh' + q], J['knee' + q]; on = np.isin(item, ['top', 'legs']) & (cone(P, a, b, .13, .13) < .02); u = (P - a) @ (b - a) / ((b - a) @ (b - a)); out[on] = np.where((u[on] < .84)[:, None], lin(top), lin(c['legs']))
		q = (P - J['head']) @ J['nod']; face = (item == 'skin') & (np.linalg.norm(q, axis=1) < .16); dark = lambda much, m: out.__setitem__(m, out[m] * (1 - np.asarray(much)[m][:, None]))
		for s in (-1, 1): dark(.80 * np.exp(-((q[:, 0] - s * .033) / .013) ** 2 - ((q[:, 2] + .006) / .0055) ** 2), face); dark(.55 * np.exp(-((q[:, 0] - s * .034) / .019) ** 2 - ((q[:, 2] - .016) / .0055) ** 2), face); out[face] += .05 * np.exp(-((q[face, 0] - s * .042) / .02) ** 2 - ((q[face, 2] + .034) / .018) ** 2)[:, None] * [1, .25, .15]
		dark(.45 * np.exp(-(q[:, 0] / .022) ** 2 - ((q[:, 2] + .072) / .006) ** 2), face); out[face] += .04 * np.exp(-(q[face, 0] / .014) ** 2 - ((q[face, 2] + .030) / .014) ** 2)[:, None] * [1, .3, .2]
		dark(.28 * step(-.030, -.075, q[:, 2]) * (np.abs(q[:, 0]) < .08), face)  # not shaved
		b = (P - J['waist']) @ J['up']; body = (item == 'top') & (np.abs(b[:, 0]) < .19) & (b[:, 2] > -.13) & (b[:, 2] < .30); front = body & (b[:, 1] > .03); kind = self.clothes['top']
		if kind in ('jacket', 'coat', 'vest'):
			dark(.55 * np.exp(-(b[:, 0] / .0045) ** 2), front); dots = np.exp(-((b[:, 0] - .016) / .007) ** 2 - ((((b[:, 2] + .5) % .042) - .021) / .007) ** 2); m = front & (dots > .3); out[m] = out[m] * (1 - dots[m][:, None]) + lin('a08a55' if kind == 'coat' else '8d7a5c') * dots[m][:, None]
		if kind in ('shirt', 'vest') and not self.clothes.get('band'): m = front & (np.abs(b[:, 0]) < .030 * step(.12, .27, b[:, 2])) & (b[:, 2] > .12); out[m] = lin(c.get('skin', 'b97f5e')) * .9 if kind == 'shirt' else lin(c.get('sleeve', 'cfc4ae'))
		belt = np.exp(-(np.abs(b[:, 2] + .035) / .020) ** 6); m = (item == 'top') & (np.abs(b[:, 0]) < .21) & (belt > .5)
		if self.clothes.get('belt'): out[m] = lin(c.get('belt', '3b2618'))
		if self.clothes.get('strap'): d = np.abs(b[:, 0] * .75 + (b[:, 2] - .10) * .62); m = body & (d < .024); out[m] = lin(c.get('belt', '3b2618')) * 1.1
		if c.get('stripes'): m = np.isin(item, ['top', 'sleeve']); k = .5 + .5 * np.sin(b[:, 0] * 2 * math.pi / .034); m &= (k > .72) & (np.abs(b[:, 0]) < .24); out[m] = lin(c['stripes'])
		J_ = J; worn = np.ones(len(P))  # knees and elbows are worn, hems dirty
		for q_ in 'lr': worn += .16 * np.exp(-(np.linalg.norm(P - J['knee' + q_], axis=1) / .09) ** 2) + .12 * np.exp(-(np.linalg.norm(P - J['elbow' + q_], axis=1) / .07) ** 2)
		n = ridges(P, [(7, 5, 6), (-5, 8, 3), (3, -4, 9)], self.seed + 40); out *= (worn * (.84 + .34 * n))[:, None]; high = self.boat(P)[:, 2] - rail(self.seat[1]); shut = .52 + .48 * step(-.42, .02, high)
		return np.clip(out * (light * shut)[:, None], 0, 1)

def ring(P, m, R, rx, ry, thick):
	q = (P - m) @ R; k = np.sqrt((q[..., 0] / rx) ** 2 + (q[..., 1] / ry) ** 2); r = np.hypot(q[..., 0], q[..., 1]); return np.hypot(r - r / np.maximum(k, 1e-6), q[..., 2]) - thick
def brim(P, m, R, wide, seed):
	q = (P - m) @ R; r = np.hypot(q[..., 0], q[..., 1]); a = np.arctan2(q[..., 0], q[..., 1]); u = np.clip((r - .08) / (wide - .08), 0, 1.2); r0 = np.random.default_rng(seed).random(4); lift = u ** 1.6 * (.022 * np.cos(2 * a + r0[0]) * (.6 + r0[1]) + .010 * np.cos(3 * a + 6 * r0[2]) - .012); edge = wide * (1 + .03 * np.cos(a + 6 * r0[3])); z = np.abs(q[..., 2] - lift); return np.hypot(np.maximum(z - .002, 0), np.maximum(r - edge, 0)) - .0065

# Who is there
RIGHT = [Oar(y, s, late) for (y, s), late in zip(OARS, (0, .012, -.008, .006, .0, -.012))]
def rower(k, clothes, size, look=0.0): y = SEATS[k // 2]; s = OARS[k][1]; return Man((s * .475, y, SEAT_Z[k // 2]), 180, clothes, 3 + k, oar=RIGHT[k], size=size, look=look)
CREW = [
	rower(0, dict(top='jacket', hat='cap', beard=1, hair='short', colours=dict(top='5a4632', legs='6d6250', hat='7c2a20', sleeve='c5b99f', hair='2e1c12')), 1.0, .10),
	rower(1, dict(top='shirt', hat='cloth', hair='long', rolled=True, colours=dict(top='c2b494', legs='4b4338', hat='9a8e78', hair='6a4526', skin='bd8461')), .98, -.12),
	rower(2, dict(top='vest', hat='felt', brim=.165, beard=2, tilt=10, colours=dict(top='46382b', legs='79694f', hat='3b2f25', roll='231a14', sleeve='bfb397', hair='44301f', skin='a9714f')), 1.03, .05),
	rower(3, dict(top='jacket', hat='cap', hair='short', scarf=True, colours=dict(top='46566a', legs='6f6450', hat='6a6358', band='8b2f22', hair='1d1511', skin='8c5a3d')), .97, -.06),
	rower(4, dict(top='shirt', hat='cap', beard=1, hair='short', rolled=True, colours=dict(top='a89c84', legs='3f4650', hat='45535a', hair='7b5a34', skin='c08862')), 1.01, .16),
	rower(5, dict(top='vest', hat='cloth', hair='long', colours=dict(top='6e3b26', legs='4e4639', hat='7d2c22', sleeve='c6bba4', hair='241812', skin='b0765a')), 1.0, -.10),
	Man(HELM, 8, dict(top='coat', hat='felt', brim=.215, tilt=4, beard=1, hair='long', belt=True, colours=dict(top='3a3430', legs='4d4034', hat='27211d', roll='6e5a3a', sleeve='c9c2b4', cuff='6b3a28', hair='2b1b11', belt='4a2f1c')), 21, hands=((-.27, .40, .555), (.21, .37, .19)), lean=4, size=1.04, look=.12, feet=.56),
	Man(BOW, 0, dict(top='coat', hat='felt', brim=.200, tilt=9, hair='long', band=True, strap=True, colours=dict(top='7a6240', legs='4a3d30', hat='2c2622', roll='8a2f22', band='cfc6b2', sleeve='c9c2b4', cuff='93794f', hair='5a3a20', belt='3b2618')), 31, hands=((-.20, .40, .17), (.22, .36, .20)), lean=5, size=1.02, look=-.25, feet=.58),
]
POSES = 8; REST = .23

# --- meshes, pictures and the file
def mesh_of(name, p, f):
	me = bpy.data.meshes.new(name); me.from_pydata([tuple(q) for q in p], [], [tuple(int(i) for i in t) for t in f]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def picture(a, name, quality=90, flip=True):
	"""a: as the screen shows it, 0 to 1."""
	h, w = a.shape[:2]; i = bpy.data.images.new('out', w, h, alpha=False); i.colorspace_settings.name = 'Non-Color' if 'normal' in name else 'sRGB'; px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(a, 0, 1); i.pixels.foreach_set(px.ravel()); s = bpy.context.scene.render.image_settings; s.file_format = 'WEBP'; s.quality = quality; s.color_mode = 'RGB'
	i.filepath_raw = f'{OUT}/{name}.webp'; i.file_format = 'WEBP'; i.save(quality=quality); bpy.data.images.remove(i); print('PICTURE', name, w, h, os.path.getsize(f'{OUT}/{name}.webp') // 1024, 'KB')
def read(path):
	i = bpy.data.images.load(path); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)[..., :3]
show = lambda c: np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
half_size = lambda a: a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, -1).mean((1, 3))

def make_woods():
	c, n, ao = (read(f'{WOODS}/weathered_brown_planks_{k}.jpg') for k in ('Diffuse', 'nor_gl', 'AO')); picture(half_size(c * (.4 + .6 * ao)), 'boat_wood'); picture(half_size(n), 'boat_wood_normal', 93)

def bake(low, high, size):
	"""The normals and colours of the fine mesh on the coarse one."""
	s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 1; s.cycles.device = 'CPU'; s.render.bake.use_selected_to_active = True; s.render.bake.cage_extrusion = .035; s.render.bake.max_ray_distance = .08; s.render.bake.margin = 6; m = bpy.data.materials.new('low'); m.use_nodes = True; node = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = node; low.data.materials.clear(); low.data.materials.append(m); out = {}
	h = bpy.data.materials.new('high'); h.use_nodes = True; t = h.node_tree; t.nodes.clear(); e = t.nodes.new('ShaderNodeEmission'); at = t.nodes.new('ShaderNodeAttribute'); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(at.outputs['Color'], e.inputs['Color']); t.links.new(e.outputs[0], o.inputs['Surface']); high.data.materials.clear(); high.data.materials.append(h)
	bpy.ops.object.select_all(action='DESELECT'); high.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
	for k in ('normal', 'colour'):
		i = bpy.data.images.new(k, size, size, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; node.image = i; at.attribute_name = k; bpy.ops.object.bake(type='NORMAL' if k == 'normal' else 'EMIT'); a = np.empty(size * size * 4, np.float32); i.pixels.foreach_get(a); out[k] = a.reshape(size, size, 4)[..., :3].copy(); bpy.data.images.remove(i)
	return out

def make_crew(part, faces=1130, cell=512):
	atlas = {}
	for k, man in enumerate(CREW):
		J = man.rest = man.joints(REST); P, quads, item, light = man.fine(J, .009 if QUICK else .0052); high = mesh_of('high', P, quads)
		c = high.data.color_attributes.new('colour', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.concatenate([man.paint(P, item, light), np.ones((len(P), 1))], 1).astype(np.float32).ravel())
		low = high.copy(); low.data = high.data.copy(); low.name = 'low'; bpy.context.scene.collection.objects.link(low); fine = low.vertex_groups.new(name='fine'); keep = np.select([np.isin(item, ['skin', 'beard', 'hat', 'roll', 'hair']), np.isin(item, ['shoe', 'hose', 'legs'])], [.62, .0], .35)
		for q in np.unique(keep): fine.add([int(i) for i in np.nonzero(keep == q)[0]], float(q), 'REPLACE')
		for level in (.2, 1):
			have = len(low.data.polygons) * (2 if len(low.data.polygons[0].vertices) == 4 else 1); m = low.modifiers.new('fewer', 'DECIMATE'); m.ratio = max(faces / have, .08) if level < 1 else faces / have; m.use_collapse_triangulate = True; m.vertex_group = 'fine'; m.invert_vertex_group = True; m.vertex_group_factor = 1; bpy.context.view_layer.objects.active = low; bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); bpy.ops.object.modifier_apply(modifier='fewer')
		while low.data.color_attributes: low.data.color_attributes.remove(low.data.color_attributes[0])
		bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=.012, area_weight=.3); bpy.ops.object.mode_set(mode='OBJECT'); got = bake(low, high, cell if QUICK else 2 * cell)
		for q, a in got.items(): atlas.setdefault(q, np.zeros((2 * cell, 4 * cell, 3), np.float32))[k // 4 * cell:k // 4 * cell + cell, k % 4 * cell:k % 4 * cell + cell] = a if QUICK else half_size(a)
		me = low.data; me.calc_loop_triangles(); me.calc_tangents(); get = lambda a, what, w: (lambda x: (a.foreach_get(what, x), x.reshape(-1, w))[1])(np.empty(len(a) * w)); co, vn, uv, tan, sign = get(me.vertices, 'co', 3), get(me.vertices, 'normal', 3), get(me.uv_layers[0].data, 'uv', 2), get(me.loops, 'tangent', 3), get(me.loops, 'bitangent_sign', 1); tri, loops = (np.array([getattr(t, q)[:] for t in me.loop_triangles]).reshape(-1) for q in ('vertices', 'loops'))
		_, first, back = np.unique(np.concatenate([tri[:, None], np.round(uv[loops] * 65536), np.round(tan[loops] * 4), sign[loops]], 1), axis=0, return_index=True, return_inverse=True); v, l, f = tri[first], loops[first], back.reshape(-1, 3); poses = [man.moved(co, vn, J, j / POSES) for j in range(POSES)]
		n = sum(len(q) for q in part.p); part.p.append(poses[0][0][v]); part.n.append(poses[0][1][v]); part.t.append(np.concatenate([tan[l] @ man.turn.T, sign[l]], 1)); part.uv.append(np.stack([(k % 4 + uv[l, 0]) / 4, (k // 4 + uv[l, 1]) / 2], 1)); part.c.append(np.ones((len(v), 4))); part.f.append(f + n); part.moves.append([(q[v], m[v]) for q, m in poses]); print('MAN', k, len(quads) * 2, '->', len(f), 'corners', len(v)); bpy.data.objects.remove(low); bpy.data.objects.remove(high)
	picture(atlas['normal'], 'boat_crew_normal', 93); picture(show(atlas['colour']), 'boat_crew', 90)

def make_light(parts):
	"""How much of the sky each corner of the wood sees, past the boat and the people."""
	P, F, n = [], [], 0
	for d in parts:
		p, _, _, _, f = d.all(); P.append(p); F.append(f + n); n += len(p)
	P, F = np.concatenate(P), np.concatenate(F); tree = BVHTree.FromPolygons([tuple(p) for p in P], [tuple(int(i) for i in f) for f in F]); r = np.random.default_rng(2); ways = unit(r.normal(size=(12 if QUICK else 40, 3)))
	d = parts[0]; p, nn, _, _, f = d.all(); much, count = np.zeros(len(p)), np.zeros(len(p)) + 1e-6
	for t in f:  # from places inside the triangles: many corners are hidden in other wood
		m = p[t].mean(0)
		for i in t:
			q = Vector(p[i] * .62 + m * .38 + nn[i] * .010); see = np.mean([tree.ray_cast(q, Vector(v), 1.6)[0] is None for v in unit(ways + nn[i] * 1.02)]); w = .02 + see; much[i] += see * w; count[i] += w
	# corners at one place that look the same way get the same light
	k = 0; out = much / count
	for c in d.c: c[:, 0] = np.clip(out[k:k + len(c)] * 1.15, .06, 1); k += len(c)

def make_foam(part):
	t = np.linspace(0, 1, 34); a = np.array([np.interp(0, hull(q, np.linspace(0, 1, 50))[:, 2], np.linspace(0, 1, 50)) for q in t]); side = hull(t, a); ring_ = np.concatenate([side, (side * V(-1, 1, 1))[::-1]]); m = len(ring_); d = np.roll(ring_, -1, 0) - np.roll(ring_, 1, 0); o = unit(np.stack([-d[:, 1], d[:, 0], np.zeros(m)], -1)); o = np.where(((o * ring_ * V(1, .2, 0)).sum(1) < 0)[:, None], -o, o); far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ring_[:, :2], axis=0), axis=1))]); i = np.concatenate([np.arange(m), [0]]); far = np.append(far, far[-1] + .3); P = np.stack([(ring_ + o * g) * V(1, 1, 0) for g in (-.12, 0, .26, .75)])[:, i]; sheet(part, P, V(0, 0, 1), np.stack(np.broadcast_arrays(far[None] * 2.2, (np.arange(4) / 3)[:, None]), -1).reshape(-1, 2), (1, 0, 0, 1))

def tangents(p, n, uv, f):
	"""The way the picture runs, for the normals of the wood."""
	a, b = p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]; c, d = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]; k = c[:, 0] * d[:, 1] - d[:, 0] * c[:, 1]; k = np.where(np.abs(k) < 1e-12, 1e-12, k)[:, None]; T, B = np.zeros_like(p), np.zeros_like(p)
	for i in range(3): np.add.at(T, f[:, i], unit((a * d[:, 1:] - b * c[:, 1:]) / k)); np.add.at(B, f[:, i], unit((b * c[:, :1] - a * d[:, :1]) / k))
	T = T - n * (T * n).sum(1, keepdims=True); bad = np.linalg.norm(T, axis=1) < 1e-6; T[bad] = np.cross(n[bad], V(.3, .5, .8)); T = unit(T); return np.concatenate([T, np.where((np.cross(n, T) * B).sum(1, keepdims=True) < 0, -1, 1)], 1)
def write(meshes, path):
	"""A glTF file, by hand: the exporter of Blender makes its own normals for shape keys, with hard edges wherever the picture is cut."""
	import json, struct
	data, views, access, out, nodes = bytearray(), [], [], [], []; turn = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); names = list(dict.fromkeys(q for m in meshes.values() for q in m))
	def put(a, kind, indices=False):
		a = np.ascontiguousarray(a, np.uint32 if indices else np.float32); views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes, target=34963 if indices else 34962)); data.extend(a.tobytes()); q = dict(bufferView=len(views) - 1, componentType=5125 if indices else 5126, count=a.size if indices else len(a), type=kind)
		if kind == 'VEC3': q |= dict(min=a.min(0).tolist(), max=a.max(0).tolist())
		access.append(q); return len(access) - 1
	for name, parts in meshes.items():
		surfaces = []; moving = any(d.moves for d in parts.values())
		for part, d in parts.items():
			p, n, uv, c, f = d.all(); t = np.concatenate(d.t) if d.t else tangents(p, n, uv, f); q = dict(attributes=dict(POSITION=put(turn(p), 'VEC3'), NORMAL=put(turn(n), 'VEC3'), TANGENT=put(np.concatenate([turn(t[:, :3]), t[:, 3:]], 1), 'VEC4'), TEXCOORD_0=put(np.stack([uv[:, 0], 1 - uv[:, 1]], 1), 'VEC2'), COLOR_0=put(c, 'VEC4')), indices=put(f.ravel(), 'SCALAR', True), material=names.index(part))
			if moving: P, N = ([np.concatenate([g[j][k] for g in d.moves]) for j in range(POSES)] for k in (0, 1)); q['targets'] = [dict(POSITION=put(turn(P[j] - P[0]), 'VEC3'), NORMAL=put(turn(N[j] - N[0]), 'VEC3')) for j in range(1, POSES)]
			surfaces.append(q); print('  ', name, part, 'corners', len(p), 'triangles', len(f))
		out.append(dict(name=name, primitives=surfaces) | (dict(weights=[0.0] * (POSES - 1), extras=dict(targetNames=[str(j) for j in range(1, POSES)])) if moving else {})); nodes.append(dict(name=name, mesh=len(out) - 1))
	head = json.dumps(dict(asset=dict(version='2.0', generator='art/boats.py'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=out, materials=[dict(name=q) for q in names], accessors=access, bufferViews=views, buffers=[dict(byteLength=len(data))]), separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
	with open(path, 'wb') as o: o.write(struct.pack('<III', 0x46546c67, 2, 28 + len(head) + len(data)) + struct.pack('<II', len(head), 0x4e4f534a) + head + struct.pack('<II', len(data), 0x4e4942) + data)

if __name__ == '__main__':
	bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.view_settings.view_transform = 'Standard'
	wood, foam, crew, oar = [Part() for _ in range(4)]; build_hull(wood); build_oars(oar, RIGHT); make_foam(foam); make_crew(crew); make_light([wood, crew]); make_woods()
	write(dict(boat=dict(wood=wood, foam=foam), rowing=dict(crew=crew, oar=oar)), f'{OUT}/boat.glb')
	print('BOAT', sum(len(f) for d in (wood, crew, oar) for f in d.f), 'triangles without foam', os.path.getsize(f'{OUT}/boat.glb') // 1024, 'KB; long', LONG, 'wide', WIDE)
