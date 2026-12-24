# The ten pieces that swim on the water after a hit or where a ship sinks, for "New graphics", in the order of the original's ten pictures: a plank, a
# barrel, a spar with what is left of its ropes, a rib of the hull, two and two smaller planks, a piece of the side, two long planks, a hatch, a heap.
#   usage, in art: uv run --with numpy,pillow python pieces.py
# Makes game/data/pieces: pieces.glb and pieces_edge.webp. Nothing in them is from the original; the picture of the wood is game/data/ships/boat_wood.webp.
# Metres; a piece lies along x, y is across, z up from the water. Colours of the corners: what the picture of the wood is multiplied with, or, where
# alpha is 0, the colour itself. pieces_edge.webp: how far each place on the water is from the piece, 0.5 at its edge, 1 a metre outside.
import json, math, os, struct
import numpy as np
from PIL import Image
OUT = '../game/data/pieces'; DOWN = -.045; PLANK = 1 / 13; SHOWS = 1.8  # one board in the picture of the wood, which shows 1.8 m
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12); V = lambda *a: np.array(a, float)
GREY, OAK, ROPE, IRON = (.50, .46, .43, 1), (.84, .56, .35, 1), (.36, .28, .16, 0), (.07, .058, .05, 0)  # the shader makes the wood twice as light
rng = np.random.default_rng(1660)


def turned(x=0, y=0, z=0):
	c, s = math.cos, math.sin; return np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]]) @ np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]]) @ np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]])


class Piece:
	"""Triangles: corners with normal, place in the picture and colour. They are turned to look where their normals do."""
	def __init__(self): self.p, self.n, self.uv, self.c, self.f, self.k = [], [], [], [], [], 0
	def add(self, p, n, uv, c, f, at=(0, 0, 0), turn=np.eye(3), size=1.0):
		p, n, uv, f = np.asarray(p, float).reshape(-1, 3), np.asarray(n, float).reshape(-1, 3), np.asarray(uv, float).reshape(-1, 2), np.asarray(f, int).reshape(-1, 3)
		way = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]); wrong = (way * n[f].sum(1)).sum(1) < 0; f = f.copy(); f[wrong] = f[wrong][:, ::-1]; f = f[np.linalg.norm(way, axis=1) > 1e-9]
		self.p.append(p * size @ turn.T + np.asarray(at, float)); self.n.append(unit(n @ turn.T)); self.uv.append(uv); self.c.append(np.broadcast_to(np.asarray(c, float), (len(p), 4)).copy()); self.f.append(f + self.k); self.k += len(p)
	def all(self): return [np.concatenate(a) for a in (self.p, self.n, self.uv, self.c, self.f)]


def grid(w, h):
	i, j = np.meshgrid(np.arange(w - 1), np.arange(h - 1)); k = (j * w + i).ravel(); return np.concatenate([np.stack([k, k + 1, k + w + 1], 1), np.stack([k, k + w + 1, k + w], 1)])
def sheet(to, P, N, uv, c, **where): h, w = P.shape[:2]; to.add(P, np.broadcast_to(N, P.shape), np.broadcast_to(uv, (h, w, 2)), c, grid(w, h), **where)


def plank(to, L, W, T, colour, at=(0, 0, 0), turn=(0, 0, 0), jag=(.5, .5), seed=0):
	"""A board along x; its ends are broken: jag = how far the splinters reach in."""
	r = np.random.default_rng(seed); n = 17; y = np.linspace(-.5, .5, n) * W; t = np.linspace(0, 1, n); row = r.integers(13); u0 = r.random(); ends = []
	for deep in jag:
		q = r.random() * 9; ends.append(deep * (.5 * np.abs(np.sin(q + t * 5.3)) + .5 * r.random(n)))
	a, b = -L / 2 + ends[0], L / 2 - ends[1]; inner = [(-L / 2 + jag[0] * 1.3, b * 0 + 1), (L / 2 - jag[1] * 1.3, 0)]
	cut = np.array([0, .35, 1.0]); x = np.concatenate([a + (inner[0][0] - a) * cut[:, None], b + (inner[1][0] - b) * cut[::-1, None]]) if max(jag) else np.stack([a, b])
	thin = 1 - .75 * np.clip(1 - (x + L / 2) / (jag[0] * 1.3 + .001), 0, 1) - .75 * np.clip(1 - (L / 2 - x) / (jag[1] * 1.3 + .001), 0, 1); z = T / 2 * np.maximum(.15, thin)
	R = turned(*turn); uv = np.stack([u0 + x / SHOWS, np.broadcast_to((row + .04 + .92 * t) * PLANK, x.shape)], -1); c = np.array(colour) * (*(np.full(3, .82 + .30 * r.random())), 1); Y = np.broadcast_to(y, x.shape)
	for s in (1, -1): sheet(to, np.stack([x, Y, s * z], -1), V(0, 0, s), uv, c, at=at, turn=R)
	for j, s in ((0, -1), (-1, 1)): sheet(to, np.stack([np.stack([x[:, j], Y[:, j], q * z[:, j]], -1) for q in (-1, 1)]), V(0, s, 0), np.stack([np.stack([u0 + x[:, j] / SHOWS, np.full(len(x), (row + q) * PLANK)], -1) for q in (.3, .6)]), c, at=at, turn=R)
	for i, s in ((0, -1), (-1, 1)): sheet(to, np.stack([np.stack([x[i], Y[i], q * z[i]], -1) for q in (-1, 1)]), V(s, 0, 0), np.stack([np.stack([u0 + x[i] / SHOWS + .02 * q, (row + .04 + .92 * t) * PLANK], -1) for q in (-1, 1)]), c * (1.25, 1.2, 1.1, 1), at=at, turn=R)


def box(to, size, at, colour, turn=(0, 0, 0)):
	h = np.array(size) / 2; long = int(np.argmax(h)); row = rng.integers(13); u0 = rng.random(); R = turned(*turn)
	for k in range(3):
		i, j = [q for q in range(3) if q != k]
		if j == long: i, j = j, i
		for s in (-1, 1):
			q = np.zeros((4, 3)); q[:, k] = s * h[k]; q[:, i] = (-h[i], h[i], h[i], -h[i]); q[:, j] = (-h[j], -h[j], h[j], h[j]); n = np.zeros(3); n[k] = s
			to.add(q, np.tile(n, (4, 1)), np.stack([u0 + q[:, i] / SHOWS, (row + .5 + .4 * q[:, j] / h[j]) * PLANK], 1), colour, [(0, 1, 2), (0, 2, 3)], at, R)


def tube(to, points, radii, colour, sides=8, ends=True, boards=1, **where):
	Q, r = np.asarray(points, float), np.broadcast_to(np.asarray(radii, float), len(points)); d = unit(np.gradient(Q, axis=0)); a = unit(np.cross(d, np.where(np.abs(d[:, 2:]) < .9, V(0, 0, 1), V(1, 0, 0)))); b = np.cross(d, a); t = np.linspace(0, 2 * math.pi, sides + 1)
	ring = np.cos(t)[None, :, None] * a[:, None] + np.sin(t)[None, :, None] * b[:, None]; far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]) / SHOWS; row = rng.integers(13)
	slope = np.gradient(r) / (np.gradient(far) * SHOWS + 1e-9); sheet(to, Q[:, None] + ring * r[:, None, None], unit(ring - d[:, None] * slope[:, None, None]), np.stack(np.broadcast_arrays(far[:, None], ((row + .1 + .8 * np.abs(np.linspace(-1, 1, sides + 1))) * PLANK)[None]), -1), colour, **where)
	if ends:
		for i, s in ((0, -1), (-1, 1)): to.add(Q[i] + ring[i, :-1] * r[i], np.tile(d[i] * s, (sides, 1)), np.tile([far[i], (row + .5) * PLANK], (sides, 1)) + ring[i, :-1, 1:] * .02, np.array(colour) * (1.15, 1.1, 1, 1), [(0, k, k + 1) for k in range(1, sides - 1)], **where)


def curve(points, n=6):
	"""Smooth through the points."""
	p = np.array(points, float); p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); r = []
	for i in range(1, len(p) - 2):
		for t in np.linspace(0, 1, n, endpoint=i == len(p) - 3): a, b, c, d = p[i - 1:i + 3]; r.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
	return np.array(r)


def nails(to, places):
	t = np.linspace(0, 2 * math.pi, 7)[:-1]
	for q in places: p = np.concatenate([np.stack([.03 * np.cos(t), .03 * np.sin(t), 0 * t], 1), [(0, 0, .016)]]); to.add(p, unit(p + V(0, 0, .02)), np.zeros((7, 2)), IRON, [(k, (k + 1) % 6, 6) for k in range(6)], q)


def barrel(to, at, turn, size):
	"""1.5 m long before it is made smaller, along z from -0.75."""
	R = turned(*turn); wide = lambda z: .5 + .13 * (1 - ((z - .75) / .75) ** 2); n = 18; zs = np.linspace(0, 1.5, 9); where = dict(at=at, turn=R, size=size); t = np.linspace(0, 2 * math.pi, n + 1)
	for i in range(n):
		row, u, c = rng.integers(13), rng.random(), np.array(OAK) * (*(np.full(3, .78 + .34 * rng.random())), 1); m = (t[i] + t[i + 1]) / 2; w = np.array([t[i] + .012, m, t[i + 1] - .012])
		for inside in (0, 1):
			r = wide(zs)[:, None] + (np.array([-.012, .006, -.012]) if not inside else -.07); N = np.stack([np.cos(w), np.sin(w), 0 * w], 1) * (-1 if inside else 1); z = zs[:, None] + 0 * w
			sheet(to, np.stack([np.cos(w) * r, np.sin(w) * r, z - .75], -1), N[None], np.stack([u + z * size / SHOWS, np.broadcast_to((row + np.array([.1, .5, .9])) * PLANK, z.shape)], -1), c * ((.55, .5, .45, 1) if inside else (1, 1, 1, 1)), **where)
		for z, s in ((0, -1), (1.5, 1)):
			q = np.stack([np.stack([np.cos(w) * k, np.sin(w) * k, 0 * w + z - .75], 1) for k in (wide(z) - .07, wide(z))]); sheet(to, q, V(0, 0, s), np.stack([np.stack([u + 0 * w + k, (row + np.array([.2, .5, .8])) * PLANK], 1) for k in (0, .02)]), c * (1.1, 1.05, 1, 1), **where)
	for z, s in ((1.38, 1), (.12, -1)):  # the heads, five boards each
		for k in range(5):
			y = np.linspace(-.47, .47, 6)[k:k + 2] + (.004, -.004); row = rng.integers(13)
			q = [(a * math.sqrt(max(.47 ** 2 - b * b, 0)), b, z - .75) for b in np.linspace(*y, 4) for a in (-1, 1)]; q = np.array(q); to.add(q, np.tile(V(0, 0, s), (8, 1)), np.stack([q[:, 0] * size / SHOWS, (row + .1 + .8 * (q[:, 1] - y[0]) / (y[1] - y[0])) * PLANK], 1), np.array(OAK) * (.9, .85, .8, 1), [f for j in (0, 2, 4) for f in ((j, j + 1, j + 3), (j, j + 3, j + 2))], **where)
	for z in (.1, .42, 1.08, 1.4):
		T = np.linspace(0, 2 * math.pi, 19); q = np.stack([np.stack([np.cos(T) * (wide(z + d) + .02), np.sin(T) * (wide(z + d) + .02), 0 * T + z + d - .75], 1) for d in (-.05, .05)]); sheet(to, q, np.stack([np.cos(T), np.sin(T), 0 * T], 1)[None], np.zeros(2), IRON, **where)
		for d, s in ((-.05, -1), (.05, 1)): q = np.stack([np.stack([np.cos(T) * (wide(z + d) + k), np.sin(T) * (wide(z + d) + k), 0 * T + z + d - .75], 1) for k in (-.01, .02)]); sheet(to, q, V(0, 0, s), np.zeros(2), IRON, **where)


def piece(kind):
	o = Piece()
	if kind == 0: plank(o, 4.4, .34, .09, GREY, (0, 0, .05), (.06, .01, 0), (1.1, .6), 3)
	elif kind == 1: barrel(o, (0, 0, .20), (math.pi / 2 - .12, .35, .35), .68)
	elif kind == 2:
		x = np.linspace(-4.2, 3.6, 7); tube(o, np.stack([x, 0 * x, np.linspace(.06, .02, 7)], 1), np.linspace(.15, .10, 7), OAK, 12)
		for q in (-1.6, -1.45, -1.3, 1.9, 2.05):
			t = np.linspace(0, 2 * math.pi, 13); r = .15 - (q + 4.2) / 7.8 * .05 + .012; tube(o, np.stack([q + .05 * np.cos(t), r * np.cos(t), .045 + r * np.sin(t)], 1), .032, ROPE, 6, False)
		tube(o, curve([(-1.45, .12, .13), (-1.32, .45, .06), (-1.1, .9, .045), (-.75, 1.18, .05), (-.3, 1.3, .045), (.05, 1.24, .05), (.3, 1.05, .045)]), .028, ROPE, 6)
	elif kind == 3:
		t = np.linspace(-1, 1, 13); q = np.stack([t * 1.45, .55 * t * t - .2, 0 * t + .06], 1); d = unit(np.gradient(q, axis=0)); side = np.stack([-d[:, 1], d[:, 0], 0 * t], 1); u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]) / SHOWS
		for a, b, n in (((-1, 1), (1, 1), 'up'), ((-1, -1), (1, -1), 'down'), ((-1, -1), (-1, 1), 'in'), ((1, -1), (1, 1), 'out')):
			N = dict(up=V(0, 0, 1) + 0 * side, down=V(0, 0, -1) + 0 * side, out=side)[n] if n != 'in' else -side; sheet(o, np.stack([q + side * .12 * k[0] + V(0, 0, .10) * k[1] for k in (a, b)]), N[None], np.stack([np.stack([u, 0 * u + (4 + k) * PLANK], 1) for k in (.08, .92)]), OAK)
		for i, s in ((0, -1), (-1, 1)): o.add([q[i] + side[i] * .12 * a + V(0, 0, .10) * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], np.tile(d[i] * s, (4, 1)), np.array([(0, .1), (.05, .1), (.05, .14), (0, .14)]), np.array(OAK) * (1.1, 1.05, 1, 1), [(0, 1, 2), (0, 2, 3)])
	elif kind == 4: plank(o, 3.6, .40, .10, GREY, (0, 0, .05), (-.05, 0, 0), (.3, 1.3), 8); plank(o, 1.9, .24, .08, GREY, (.7, .24, .07), (.1, 0, .10), (.6, .6), 9)
	elif kind == 5: plank(o, 2.6, .26, .09, OAK, (0, -.1, .05), (.05, .02, .04), (.7, .5), 11); plank(o, 2.2, .22, .08, GREY, (.25, .18, .09), (0, -.03, -.16), (.5, .8), 12)
	elif kind == 6:
		for k, (L, j) in enumerate(((3.0, (.7, .4)), (3.7, (.4, 1.0)), (2.7, (.9, .5)))): plank(o, L, .33, .08, GREY, (.1 * (k - 1) * (-1) ** k, (k - 1) * .345, .13), (0, 0, 0), j, 20 + k)
		for x in (-.7, .75): box(o, (.20, 1.15, .16), (x, 0, .02), OAK)
		nails(o, [(x + d, (k - 1) * .345 + e, .17) for x in (-.7, .75) for k in range(3) for d, e in ((.05, .08), (-.05, -.08))])
	elif kind == 7: plank(o, 5.6, .36, .10, GREY, (0, 0, .05), (.04, .01, 0), (.9, 1.6), 31); plank(o, 3.4, .30, .08, OAK, (-.3, .28, .10), (.10, .0, .05), (1.1, .7), 32)
	elif kind == 8:
		for k in range(5): plank(o, 1.7, .26, .07, GREY, (0, (k - 2) * .275, .05), (0, 0, 0), (0, 0) if k != 4 else (0, .5), 40 + k)
		for x in (-.6, .6): box(o, (.16, 1.36, .07), (x, 0, .13), OAK)
		nails(o, [(x, (k - 2) * .275, .165) for x in (-.6, .6) for k in range(5)])
	elif kind == 9:
		for k, (L, y, a, s) in enumerate(((4.8, 0, .0, 51), (3.9, .36, .07, 52), (3.2, -.34, -.06, 53), (2.4, .1, .5, 54))): plank(o, L, .34, .08, GREY if k != 2 else OAK, (.2 * k - .3, y, .06 + .05 * (k == 3)), (.03 * k, 0, a), (1.0, 1.1), s)
	p, n, uv, c, f = o.all(); p[:, 2] += DOWN; return p, n, uv, c, f


def shut_in(p, n, f, rays=48):
	"""How much light from above and the sides gets to each corner, 0 to 1."""
	r = np.random.default_rng(7); d = unit(r.normal(size=(rays, 3))); d[:, 2] = np.abs(d[:, 2]) * .9 + .1; a, e, g = p[f[:, 0]], p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]; seen, most = np.zeros(len(p)), np.zeros(len(p)); o = p + n * .006
	for way in unit(d):
		w = np.clip(n @ way, 0, 1); h = np.cross(way, g); k = (e * h).sum(1); k = np.where(np.abs(k) < 1e-9, 1e-9, k); s = o[:, None] - a[None]; u = (s * h[None]).sum(2) / k; q = np.cross(s, e[None]); v = (q @ way) / k; t = (q * g[None]).sum(2) / k
		hit = ((u > 0) & (v > 0) & (u + v < 1) & (t > .004) & (t < 1.2)).any(1); seen += w * ~hit; most += w
	return np.where(most > 0, seen / np.maximum(most, 1e-6), .5)


CELL = (9.6, 4.8); DOTS = (128, 64)
def edge(p, f):
	"""How far each place is from what lies at the water."""
	w, h = DOTS; m = np.zeros((h, w), bool); a, b, c = (p[f[:, k]] for k in range(3)); r = np.random.default_rng(3)
	for u, v in r.random((900, 2)):
		if u + v > 1: u, v = 1 - u, 1 - v
		q = a + (b - a) * u + (c - a) * v; q = q[q[:, 2] < .12]; m[((q[:, 1] / CELL[1] + .5) * h).astype(int), ((q[:, 0] / CELL[0] + .5) * w).astype(int)] = True
	y, x = np.mgrid[0:h, 0:w]; at = np.stack([x.ravel(), y.ravel()], 1) * CELL[0] / w
	def far(k): q = at[k.ravel()]; return np.sqrt(((at[:, None] - q[None]) ** 2).sum(2).min(1)).reshape(h, w)
	return np.clip(.5 + .5 * (far(m) - far(~m)), 0, 1)


def write(meshes, path):
	"""A glTF file, as in boats.py."""
	data, views, access, out, nodes = bytearray(), [], [], [], []; turn = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
	def put(a, kind, indices=False):
		a = np.ascontiguousarray(a, np.uint32 if indices else np.float32); views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes, target=34963 if indices else 34962)); data.extend(a.tobytes()); q = dict(bufferView=len(views) - 1, componentType=5125 if indices else 5126, count=a.size if indices else len(a), type=kind)
		if kind == 'VEC3': q |= dict(min=a.min(0).tolist(), max=a.max(0).tolist())
		access.append(q); return len(access) - 1
	for name, (p, n, uv, c, f) in meshes.items():
		out.append(dict(name=name, primitives=[dict(attributes=dict(POSITION=put(turn(p), 'VEC3'), NORMAL=put(turn(n), 'VEC3'), TEXCOORD_0=put(uv, 'VEC2'), COLOR_0=put(c, 'VEC4')), indices=put(f.ravel(), 'SCALAR', True), material=0)])); nodes.append(dict(name=name, mesh=len(out) - 1))
	head = json.dumps(dict(asset=dict(version='2.0', generator='art/pieces.py'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=out, materials=[dict(name='wood')], accessors=access, bufferViews=views, buffers=[dict(byteLength=len(data))]), separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
	with open(path, 'wb') as o: o.write(struct.pack('<III', 0x46546c67, 2, 28 + len(head) + len(data)) + struct.pack('<II', len(head), 0x4e4f534a) + head + struct.pack('<II', len(data), 0x4e4942) + data)


if __name__ == '__main__':
	os.makedirs(OUT, exist_ok=True); meshes = {}; far = np.zeros((DOTS[1] * 5, DOTS[0] * 2))
	for k in range(10):
		p, n, uv, c, f = piece(k); c[:, :3] = np.clip(c[:, :3] * (.35 + .65 * shut_in(p, n, f))[:, None], 0, 1); meshes[f'piece_{k}'] = p, n, uv, c, f
		far[k // 2 * DOTS[1]:(k // 2 + 1) * DOTS[1], k % 2 * DOTS[0]:(k % 2 + 1) * DOTS[0]] = edge(p, f); print(k, 'corners', len(p), 'triangles', len(f), 'from', p.min(0).round(2), 'to', p.max(0).round(2))
	write(meshes, f'{OUT}/pieces.glb'); Image.fromarray((far * 255).round().astype(np.uint8)).convert('RGB').save(f'{OUT}/pieces_edge.webp', lossless=True); print({q: os.path.getsize(f'{OUT}/{q}') // 1024 for q in ('pieces.glb', 'pieces_edge.webp')}, 'KB')
