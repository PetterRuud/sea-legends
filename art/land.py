# The houses, forts and rocks of the land for "New graphics".
#   blender -b --factory-startup -P art/land.py -- <folder with the Poly Haven material> <folder for the results> [buildings] [rocks]
# buildings.glb: house_0 to house_6, fort_wood, fort_tower, fort_stone and the same forts as *_damaged; rocks.glb: rock_0 to rock_8. The shapes are made here by
# number after the look of the original's pictures; surfaces and boulders are from Poly Haven (CC0). Nothing in them is from the original.
# Metres, origin in the middle on the ground, walls go 3 m below it. The front, as in picture 0 of the original, looks to -Z in Godot.
# buildings_color.webp has the ambient occlusion in it, but no sun. The colours of the corners darken what is burnt: multiply with them.
# While they are made, things are seen as in picture 0: x to the right, y away from the viewer, z up.
import bpy, bmesh, json, math, os, struct, sys
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

args = sys.argv[sys.argv.index('--') + 1:]
PH, OUT = args[0], args[1]; what = args[2:] or ['buildings', 'rocks']
SIZE = 2048; DEEP = 3.0
UP = np.array([0.0, 0, 1]); X = np.array([1.0, 0, 0]); Y = np.array([0.0, 1, 0])

def lin(*c): c = np.array(c, float) / 255; return np.where(c < 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def srgb(v): v = np.clip(v, 0, 1); return np.where(v < 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def noise(p, seed=0):		# smooth noise from 0 to 1
	p = np.asarray(p, float) + seed * 17.31; i = np.floor(p).astype(np.int64); f = p - i; f = f * f * (3 - 2 * f); r = 0
	for c in range(8):
		o = np.array([c & 1, c >> 1 & 1, c >> 2]); j = i + o
		h = (j[..., 0] * 374761393 + j[..., 1] * 668265263 + j[..., 2] * 2147483647 + 1274126177) & 0xffffffff
		h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h = ((h ^ (h >> 16)) & 0xffff) / 65535
		r = r + h * np.prod(np.where(o, f, 1 - f), axis=-1)
	return r
def cloud(p, seed=0): return 0.55 * noise(p, seed) + 0.3 * noise(np.asarray(p) * 2.1, seed + 1) + 0.15 * noise(np.asarray(p) * 4.3, seed + 2)

# Surfaces: texture and the size of it in metres, the mean colour it gets, a second one that shows where the first is worn, and how they weather.
#   con, sat: how much of the contrast and colour of the texture is kept; boards: width of planks, courses: height of the layers of thatch;
#   streak: dark traces of rain from the top; damp: dark foot; moss, bleach: grey wood; vary: spots of light and dark
MATS = {
	'lime': dict(a=('white_rough_plaster', 2.8), to=(214, 206, 190), b=('coral_fort_wall_01', 3.2), to2=(182, 170, 150), twice=1.63, worn=0.24, streak=0.42, damp=0.6, moss=0.25, vary=0.14),
	'lime_fort': dict(a=('white_rough_plaster', 4.2), to=(200, 190, 170), b=('coral_fort_wall_01', 4.0), to2=(172, 159, 136), twice=1.63, worn=0.42, con=0.7, sat=0.7, streak=0.85, damp=0.6, moss=0.45, vary=0.2),
	'coral': dict(a=('coral_fort_wall_02', 4.0), to=(158, 143, 118), b=('medieval_blocks_05', 5.0), to2=(160, 146, 121), worn=0.5, con=0.72, sat=0.6, streak=0.8, damp=0.65, moss=0.6, vary=0.24),
	'block': dict(a=('medieval_blocks_05', 4.6), to=(168, 156, 132), b=('coral_fort_wall_01', 4.2), to2=(172, 162, 142), worn=0.42, con=0.75, sat=0.55, streak=0.8, damp=0.65, moss=0.6, vary=0.22),
	'trim': dict(a=('coral_fort_wall_01', 4.0), to=(178, 168, 148), streak=0.6, damp=0.5, moss=0.5, vary=0.2),
	'fieldstone': dict(relief=1.5, a=('coral_stone_wall', 3.9), to=(146, 135, 116), b=('coral_stone_wall', 3.4), to2=(128, 120, 106), worn=0.5, streak=0.5, damp=0.6, moss=0.6, vary=0.22),
	'ochre': dict(a=('rough_plaster_broken', 3.4), to=(190, 152, 102), b=('white_rough_plaster', 2.8), to2=(188, 168, 132), twice=1.57, sat=0.85, worn=0.34, streak=0.55, damp=0.7, moss=0.3, vary=0.18),
	'timber': dict(a=('weathered_planks', 2.4), to=(78, 60, 46), bleach=0.35, vary=0.2, damp=0.3),
	'timber_grey': dict(a=('old_planks_02', 2.4), to=(128, 112, 92), bleach=0.55, vary=0.2, damp=0.4),
	'planks': dict(a=('old_planks_02', 2.8), to=(116, 92, 68), b=('weathered_planks', 2.8), to2=(98, 78, 60), worn=0.45, bleach=0.6, damp=0.5, streak=0.35, moss=0.2, vary=0.26, boards=0.34),
	'planks_dark': dict(a=('weathered_planks', 2.6), to=(84, 66, 50), b=('old_planks_02', 2.6), to2=(104, 86, 66), worn=0.4, bleach=0.5, damp=0.5, streak=0.3, vary=0.24, boards=0.3),
	'door': dict(boards=0.26, a=('weathered_planks', 1.9), to=(82, 58, 40), bleach=0.25, damp=0.4, vary=0.15),
	'shutter': dict(boards=0.17, a=('old_planks_02', 1.7), to=(94, 100, 82), bleach=0.4, vary=0.2),
	'logs': dict(a=('old_planks_02', 2.2), to=(122, 98, 70), b=('weathered_planks', 2.4), to2=(96, 78, 60), worn=0.45, bleach=0.65, damp=0.6, streak=0.3, moss=0.2, vary=0.25),
	'tiles': dict(a=('clay_roof_tiles_02', 3.3), to=(158, 84, 54), b=('clay_roof_tiles_02', 3.3), to2=(128, 78, 56), worn=0.5, moss=0.35, vary=0.24, roof=0.7),
	'tiles_old': dict(a=('clay_roof_tiles_02', 3.3), to=(132, 86, 62), b=('clay_roof_tiles_02', 3.3), to2=(108, 84, 66), worn=0.5, moss=0.6, vary=0.26, roof=0.9),
	'shingles': dict(a=('clay_roof_tiles_03', 3.0), to=(116, 92, 70), b=('clay_roof_tiles_03', 3.0), to2=(98, 82, 66), worn=0.5, sat=0.5, moss=0.35, bleach=0.3, vary=0.26, roof=0.7),
	'roof_planks': dict(a=('weathered_brown_planks', 3.0), to=(122, 98, 72), b=('weathered_brown_planks', 2.6), to2=(104, 90, 72), worn=0.5, moss=0.4, bleach=0.5, vary=0.26, roof=0.7),
	'thatch': dict(relief=1.6, courses=0.42, a=('thatch_roof_angled', 3.0), to=(156, 130, 90), b=('thatch_roof_angled', 2.4), to2=(132, 116, 88), worn=0.5, vary=0.3, moss=0.2, roof=0.9),
	'thatch_dark': dict(relief=1.6, courses=0.36, a=('thatch_roof_angled', 3.0), to=(124, 104, 76), b=('thatch_roof_angled', 2.4), to2=(104, 92, 74), worn=0.5, vary=0.3, moss=0.35, roof=0.9),
	'floor': dict(a=('coral_fort_wall_01', 4.4), to=(158, 148, 128), vary=0.25, moss=0.4),
	'rubble': dict(a=('coral_fort_wall_02', 2.4), to=(134, 121, 100), b=('coral_stone_wall', 2.2), to2=(126, 116, 99), worn=0.5, sat=0.6, vary=0.4),
	'char': dict(a=('weathered_planks', 2.0), to=(30, 26, 24), b=('old_planks_02', 2.0), to2=(58, 50, 44), worn=0.42, vary=0.5),
	'iron': dict(flat=(46, 45, 46), vary=0.3), 'dark': dict(flat=(16, 14, 12)), 'bell': dict(flat=(104, 88, 54), vary=0.3)}
NAMES = list(MATS)

class Thing:
	"""Triangles in parts that are closed bodies each, and so can be broken. Every corner has its place on a chart of the surface in metres."""
	def __init__(self, name, density=1.0):
		self.name = name; self.V = []; self.U = []; self.M = []; self.C = []; self.D = []; self.T = []; self.P = []; self.K = []; self.O = []; self.density = density; self.part = self.parts = 0; self.meta = {}; self.chart = 0; self.r = np.random.default_rng(len(name) * 7 + ord(name[-1]))
	def new(self): self.parts += 1; self.part = self.parts; return self.part
	def tri(self, v, u, mat, chart, dens, top, kill=False):
		self.V.append(v); self.U.append(u); self.M.append(NAMES.index(mat)); self.C.append(chart); self.D.append(dens); self.T.append(top); self.P.append(self.part); self.K.append(kill); self.O.append(len(self.O))
	def poly(self, pts, mat, out, holes=(), dens=1.0, top=None, kill=False, up=UP, chart=None):		# a flat face, with holes
		pts = np.asarray(pts, float); n = unit(out); s = np.asarray(up, float) - n * (np.asarray(up, float) @ n)
		if np.linalg.norm(s) < 0.05: s = Y - n * (Y @ n)
		s = unit(s); r = np.cross(s, n); rings = [pts] + [np.asarray(h, float) for h in holes]; flat = np.concatenate(rings)
		if chart is None: self.chart += 1; chart = self.chart
		if top is None: top = pts[:, 2].max()
		o = np.array([self.r.uniform(0, 5), 0.0])
		for t in tessellate_polygon([[Vector((p @ r, p @ s, 0)) for p in ring] for ring in rings]):
			v = flat[list(t)]
			if np.cross(v[1] - v[0], v[2] - v[0]) @ n < 0: v = v[::-1]
			if np.linalg.norm(np.cross(v[1] - v[0], v[2] - v[0])) < 1e-7: continue
			self.tri(v, np.stack([v @ r, v @ s], 1) + o, mat, chart, dens, top, kill)
	def grid(self, P, U, mat, out, dens=1.0, top=None):		# a curved face: points in rows, out(middle) points outwards
		P = np.asarray(P, float); U = np.asarray(U, float); self.chart += 1; top = P[..., 2].max() if top is None else top
		for i in range(P.shape[0] - 1):
			for j in range(P.shape[1] - 1):
				for t in ((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1)):
					v = np.array([P[k] for k in t]); u = np.array([U[k] for k in t]); n = np.cross(v[1] - v[0], v[2] - v[0])
					if np.linalg.norm(n) < 1e-7: continue
					if n @ (out(v.mean(0)) if callable(out) else np.asarray(out, float)) < 0: v = v[::-1]; u = u[::-1]
					self.tri(v, u, mat, self.chart, dens, top)
	# -- bodies
	def box(self, x0, x1, y0, y1, z0, z1, mat, top=None, dens=1.0, lid=None, bottom=True, taper=0.0, new=True, ld=None):		# taper: how much smaller it is at the top on each side
		if new: self.new()
		a = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; k = taper; b = [(x0 + k, y0 + k), (x1 - k, y0 + k), (x1 - k, y1 - k), (x0 + k, y1 - k)]; small = 2 * (x1 - x0 + y1 - y0) < 14 and not taper; lay = 0; ch = None
		if small: self.chart += 1; ch = self.chart
		for i in range(4):
			j = (i + 1) % 4; q = [(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)]; n = np.cross(np.subtract(q[1], q[0]), np.subtract(q[3], q[0])); L = math.dist(a[i], a[j])
			if small:		# the four sides beside each other on one chart
				v = np.array(q, float); u = np.array([[lay, z0], [lay + L, z0], [lay + L, z1], [lay, z1]])
				for t in (0, 1, 2), (0, 2, 3): self.tri(v[list(t)], u[list(t)], mat, ch, dens, z1 if top is None else top)
				lay += L
			else: self.poly(q, mat, n, dens=dens, top=top)
		self.poly([(*p, z1) for p in b], lid or mat, UP, dens=dens if ld is None else ld, top=top); self.poly([(*p, z0) for p in a], mat, -UP, dens=0.25, kill=not bottom)
	def beam(self, a, b, width, depth, n, mat, dens=1.0):		# a piece of timber or a pilaster on a wall
		self.new(); a, b, n = (np.asarray(v, float) for v in (a, b, n)); d = unit(b - a); s = np.cross(n, d) * width / 2; o = n * depth; i = -n * 0.05; self.chart += 1; ch = self.chart; L = np.linalg.norm(b - a); w = 0
		ring = [a - s + i, a - s + o, a + s + o, a + s + i]
		for k in range(4):
			p, q = ring[k], ring[(k + 1) % 4]; e = np.linalg.norm(q - p); v = np.array([p, q, q + d * L, p + d * L]); u = np.array([[w, 0], [w + e, 0], [w + e, L], [w, L]]); m = np.cross(v[1] - v[0], v[3] - v[0]); w += e
			for t in (0, 1, 2), (0, 2, 3):
				t = list(t) if m @ (v.mean(0) - (a + b) / 2 - n * depth / 2) > 0 else list(t)[::-1]; self.tri(v[t], u[t], mat, ch, dens, max(a[2], b[2]), k == 3)
		for p, out in (ring, -d), ([q + d * L for q in ring], d): self.poly(p, mat, out, dens=dens)
	def lathe(self, center, prof, sides, mat, dens=1.0, turn=0.0, axis=None, new=True, cap=True, mats=None):		# prof: radius and height from below
		if new: self.new()
		c = np.asarray(center, float); a = np.arange(sides + 1) / sides * 2 * math.pi + turn; A = np.eye(3) if axis is None else axis; prof = np.array(prof, float)
		ring = np.stack([np.cos(a), np.sin(a), 0 * a], 1); P = c + (ring[None] * prof[:, 0, None, None] + UP * prof[:, 1, None, None]) @ A.T; way = prof[0, 1] + np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); mid = c + A @ UP * 0
		for i in range(len(prof) - 1):
			R = max(prof[i, 0], prof[i + 1, 0]); u = np.stack([np.stack([a * R, 0 * a + way[k]], 1) for k in (i, i + 1)]); d = dens * (0.3 if axis is None and prof[i + 1, 1] + c[2] <= 0 else 1); n = prof[i + 1] - prof[i]; slope = np.array([n[1], -n[0]])
			f = lambda m: A @ (lambda q: unit(np.array([q[0], q[1], 0])) * slope[0] + UP * slope[1])(A.T @ (m - c)); self.grid(P[i:i + 2], u, mats[i] if mats else mat, f, d, top=P[..., 2].max())
		for k, s in (0, -1), (-1, 1):
			if prof[k, 0] > 1e-3: self.poly(P[k][:-1], mat, A @ UP * s, dens=dens if cap else 0.3)
	# -- walls: o the place of u = 0, v = 0; r to the right as seen from outside; s up along the wall
	def wall(self, o, r, outline, mat, openings=(), s=UP, dens=1.0, foot=True, top=None, thick=None):
		o, r, s = (np.asarray(v, float) for v in (o, r, s)); n = np.cross(r, s); at = lambda q, d=0.0: np.array([o + r * u + s * v + n * d for u, v in q]); holes = []; extra = []
		for w in openings:
			w = dict(dict(u=0, v=1, w=1, h=1, arch=False, depth=0.35, back='dark', side=mat, frame=None, shutters=None, sill=None), **w); q = self.hole(w['u'], w['v'], w['w'], w['h'], w['arch']); holes.append(at(q)); m = len(q)
			if w.get('bare'): continue
			self.chart += 1; ch = self.chart; run = 0; t0 = o[2] + w['v'] + w['h']; D = w['depth'] if thick is None or not w.get('through') else thick
			for i in range(m):
				a, b = at([q[i], q[(i + 1) % m]]); c, d = at([q[(i + 1) % m], q[i]], -D); L = np.linalg.norm(b - a); v = np.array([a, b, c, d]); u = np.array([[run, 0], [run + L, 0], [run + L, D], [run, D]]); run += L; mid = at([(w['u'], w['v'] + w['h'] / 2)], -D / 2)[0]
				for t in (0, 1, 2), (0, 2, 3):
					t = list(t); N = np.cross(v[t[1]] - v[t[0]], v[t[2]] - v[t[0]]); t = t if N @ (mid - v.mean(0)) > 0 else t[::-1]; self.tri(v[t], u[t], w['side'], ch, dens, t0)
			if not w.get('through'): self.poly(at(q, -D), w['back'], n, dens=0.15 if w['back'] == 'dark' else dens, up=s)
			extra.append(w)
		self.poly(at(outline), mat, n, holes, dens, top=top, up=s)
		if foot:		# below the ground
			low = [p for p in at(outline) if abs(p[2]) < 1e-6]
			if len(low) == 2: self.poly([low[0], low[1], low[1] - UP * DEEP, low[0] - UP * DEEP], mat, np.cross(r, UP), dens=0.3, top=0)
		body = self.part
		for w in extra:
			u, v, W, h = w['u'], w['v'], w['w'], w['h']
			if w['frame']: self.ring(o, r, s, w, *w['frame'], dens)
			if w['sill']: self.beam(at([(u - W / 2 - 0.22, v - 0.12)])[0], at([(u + W / 2 + 0.22, v - 0.12)])[0], 0.2, 0.2, n, w['sill'], dens)
			if w['shutters']:
				e = w['frame'][0] if w['frame'] else 0.05
				for side in (-1, 1):
					a = u + side * (W / 2 + e + W * 0.27); self.beam(at([(a, v)])[0], at([(a, v + h)])[0], W * 0.5, 0.07, n, w['shutters'], dens)
			if w.get('bars'):
				for b in w['bars']: self.beam(at([b[0]], -w['depth'])[0], at([b[1]], -w['depth'])[0], 0.18, 0.08, n, 'timber', dens)
		self.part = body
	def hole(self, u, v, w, h, arch, k=6):
		if not arch: return [(u - w / 2, v), (u + w / 2, v), (u + w / 2, v + h), (u - w / 2, v + h)]
		R = w / 2; return [(u - R, v), (u + R, v)] + [(u + R * math.cos(a), v + h - R + R * math.sin(a)) for a in np.linspace(0, math.pi, k + 1)]
	def ring(self, o, r, s, w, width, out, mat, dens):		# a raised border around an opening
		self.new(); n = np.cross(r, s); at = lambda q, d: np.array([o + r * u + s * v + n * d for u, v in q]); g = w['v'] < 0.05; inner = self.hole(w['u'], w['v'], w['w'], w['h'], w['arch']); outer = self.hole(w['u'], w['v'] - (0 if g else width), w['w'] + 2 * width, w['h'] + (1 if g else 2) * width, w['arch'])
		m = len(inner); I, O = at(inner, out), at(outer, out); self.chart += 1; ch = self.chart; c = at([(w['u'], w['v'] + w['h'] / 2)], 0)[0]
		for i in range(m):
			j = (i + 1) % m
			if g and i == 0: continue
			for v, away in ((O[i], O[j], I[j], I[i]), n), ((O[i], O[j], O[j] - n * (out + 0.04), O[i] - n * (out + 0.04)), None), ((I[i], I[j], I[j] - n * (out + 0.04), I[i] - n * (out + 0.04)), 0):
				v = np.array(v); d = n if away is n else (v.mean(0) - c) * (1 if away is None else -1); self.poly(v, mat, d - (0 if away is n else n * (d @ n)), dens=dens, up=s)
	def house(self, x0, x1, y0, y1, ze, zr, mat, front=(), right=(), back=(), left=(), dens=1.0, lid=True):		# walls with gables at the front and the back
		self.new(); m = (x0 + x1) / 2; w = (x1 - x0) / 2; gable = [(-w, 0), (w, 0), (w, ze), (0, zr), (-w, ze)] if zr > ze else [(-w, 0), (w, 0), (w, ze), (-w, ze)]; d = (y1 - y0) / 2; side = [(-d, 0), (d, 0), (d, ze), (-d, ze)]; yc = (y0 + y1) / 2
		self.wall((m, y0, 0), X, gable, mat, front, dens=dens, top=ze)
		self.wall((m, y1, 0), -X, gable, mat, back, dens=dens, top=ze); self.wall((x1, yc, 0), Y, side, mat, right, dens=dens); self.wall((x0, yc, 0), -Y, side, mat, left, dens=dens)
		self.poly([(x0, y0, -DEEP), (x1, y0, -DEEP), (x1, y1, -DEEP), (x0, y1, -DEEP)], mat, -UP, kill=True)
		for a, b in (x0, x1), (x1, x0): self.poly([(a, y0, ze), (a, y1, ze), (m, y1, zr), (m, y0, zr)], mat, (a - m, 0, 1), kill=True)
	def gable_roof(self, x0, x1, y0, y1, ze, zr, mat, edge, side=0.5, front=0.4, thick=0.2, sag=0.08, seg=4, cap=None):		# two slopes, the ridge a little uneven
		self.new(); m = (x0 + x1) / 2; k = (zr - ze) / (x1 - m); ys = np.linspace(y0 - front, y1 + front, seg + 1); wob = np.array([-sag * math.sin(math.pi * i / seg) + self.r.uniform(-0.12, 0.12) * sag for i in range(seg + 1)]); E = x1 - m + side; z = lambda e: zr - k * e
		sl = math.hypot(E, k * E)
		for sgn in (-1, 1):
			row = lambda e, dz, w=1.0: [(m + sgn * e, y, z(e) + dz + wob[i] * w) for i, y in enumerate(ys)]; u = [[(y, q) for y in ys] for q in (0, sl / 2, sl)]
			self.grid([row(E, thick, 0.5), row(E / 2, thick, 1.2), row(0, thick)], u, mat, (sgn * k, 0, 1), top=99); self.grid([row(E, 0, 0.5), row(0, 0)], [u[0], u[2]], edge, (-sgn * k, 0, -1), 0.4)
			self.grid([row(E, 0, 0.5), row(E, thick, 0.5)], [[(y, 0) for y in ys], [(y, thick) for y in ys]], edge, (sgn, 0, 0))
			for i, out in (0, -1), (seg, 1): self.poly([row(E, 0, 0.5)[i], row(0, 0)[i], row(0, thick)[i], row(E, thick, 0.5)[i]], edge, (0, out, 0))
		if cap:
			self.new(); a, b, c = ([(m + e, y, zr + thick + h + wob[i]) for i, y in enumerate(ys)] for e, h in ((-0.24, 0.03 - 0.24 * k), (0, 0.12), (0.24, 0.03 - 0.24 * k))); u = [[(y, q) for y in ys] for q in (0, 0.3, 0.6)]
			self.grid([a, b, c], u, cap, UP); self.grid([a, c], [u[0], u[2]], cap, -UP, 0.2)
			for i, out in (0, -1), (seg, 1): self.poly([a[i], b[i], c[i]], cap, (0, out, 0))
	def slope(self, a, b, c, d, thick, mat, edge, dens=1.0):		# a slab: a, b the lower edge, c, d the upper one
		self.new(); q = np.array([a, b, c, d], float); n = unit(np.cross(q[1] - q[0], q[3] - q[0])); n = n if n[2] > 0 else -n; t = q + UP * thick
		self.poly(t, mat, n, dens=dens, top=99); self.poly(q, edge, -n, dens=0.4); c = q.mean(0)
		for i in range(4):
			j = (i + 1) % 4; f = np.array([q[i], q[j], t[j], t[i]]); d = f.mean(0) - c; self.poly(f, edge, d * [1, 1, 0], dens=dens)
	def copy(self, parts, matrix, flip=False):		# the same parts once more, with the same places in the pictures
		R = np.array(matrix)[:3, :3]; T = np.array(matrix)[:3, 3]; new = {}
		for i in [i for i in range(len(self.P)) if self.P[i] in parts]:
			p = self.P[i]
			if p not in new: new[p] = self.new()
			self.V.append(self.V[i] @ R.T + T); [getattr(self, k).append(getattr(self, k)[i]) for k in 'UMCDTKO']; self.P.append(new[p])
	def cannon(self, at, way, first={}):		# the front of a barrel that looks out
		w = unit(np.asarray(way, float)); s = unit(np.cross(UP, w)); u = np.cross(w, s); M = np.stack([s, u, w], 1); at = np.asarray(at, float)
		if self.name not in first:
			p0 = self.parts + 1; self.lathe((0, 0, 0), [(0.2, -1.6), (0.23, -1.5), (0.215, -0.5), (0.18, 0.0), (0.165, 0.85), (0.215, 1.0), (0.2, 1.12), (0.1, 1.12), (0.09, 0.8)], 8, 'iron', dens=0.8, cap=False); first[self.name] = set(range(p0, self.parts + 1)); T = np.eye(4); T[:3, :3] = M; T[:3, 3] = at
			for i in range(len(self.P)):
				if self.P[i] in first[self.name]: self.V[i] = self.V[i] @ M.T + at
			self.gun = (M, at); return
		M0, a0 = self.gun; T = np.eye(4); T[:3, :3] = M @ M0.T; T[:3, 3] = at - T[:3, :3] @ a0; self.copy(first[self.name], T)
	def twins(self):		# opposite sides that are alike get the same place in the picture: they are never seen together
		mid = self.V.mean(1); key = lambda m: tuple(np.round(m * 200).astype(int)); own = {}; found = {}
		for i in range(len(self.V)): own.setdefault((key(mid[i]), self.M[i]), i)
		for c in np.unique(self.C):
			I = np.where(self.C == c)[0]; J = []
			for i in I:
				j = next((own[k] for d in np.ndindex(3, 3, 3) for k in [(tuple(np.add(key(mid[i] * [-1, -1, 1]), np.subtract(d, 1))), self.M[i])] if k in own), None)
				if j is None: break
				o = [next((q for q in range(3) if np.abs(self.V[j][q] * [-1, -1, 1] - self.V[i][k]).max() < 0.006), None) for k in range(3)]
				if None in o or len(set(o)) < 3: break
				J.append((j, o))
			if len(J) < len(I) or self.C[J[0][0]] <= c or len({self.C[j] for j, _ in J}) > 1 or (self.O[I] != I).any(): continue
			for i, (j, o) in zip(I, J):		# the later one takes the place of the first
				if self.O[j] == j: inv = np.argsort(o); self.O[j] = i; self.V[j] = self.V[j][o]
	def done(self):
		self.V = np.array(self.V); self.U = np.array(self.U); self.M = np.array(self.M); self.C = np.array(self.C); self.D = np.array(self.D); self.T = np.array(self.T); self.P = np.array(self.P); self.K = np.array(self.K); self.O = np.array(self.O)
		self.V[..., :2] *= -1
		if self.name.startswith('fort'): self.twins()
		self.hidden = find_hidden(self.V, self.P, self.K); return self
def find_hidden(V, P, K, only=None):		# faces that lie wholly inside other parts
	trees = {}; box = {}; bad = K.copy()
	for p in np.unique(P):
		v = V[P == p]; trees[p] = BVHTree.FromPolygons([Vector(q) for q in v.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(v))]); q = v.reshape(-1, 3); box[p] = (q.min(0), q.max(0))
	d = Vector((0.53, 0.31, 0.79)).normalized()
	def inside(x, p):
		if np.any(x < box[p][0]) or np.any(x > box[p][1]): return False
		o = Vector(x); n = 0
		while n < 60:
			h = trees[p].ray_cast(o, d)
			if h[0] is None: break
			n += 1; o = h[0] + d * 1e-4
		return n % 2 == 1
	N = unit(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])); mid = V.mean(1); spots = np.array([(a, b, 9 - a - b) for a in range(10) for b in range(10 - a)]) / 9; spots = spots[np.argsort(np.abs(spots - 1 / 3).sum(1))]
	for i in range(len(V)):
		if bad[i] or only is not None and not only[i]: continue
		if V[i][:, 2].max() < -DEEP + 0.01: bad[i] = True; continue
		pts = mid[i] * 0.02 + (spots @ V[i]) * 0.98
		bad[i] = all(any(inside(x + N[i] * 0.015, p) for p in trees if p != P[i]) for x in pts)
	return bad

# ---- the houses

def house_0():		# plastered cottage
	t = Thing('house_0', 1.35); win = lambda u, back='dark', sh='shutter': dict(boards=0.17, u=u, v=1.35, w=1.0, h=2.1, depth=0.3, back=back, frame=(0.16, 0.07, 'lime'), shutters=sh if back == 'dark' else None, sill='lime')
	lancet = [dict(u=u, v=5.75, w=0.5, h=1.25, arch=True, depth=0.3, frame=(0.12, 0.06, 'lime')) for u in (-0.42, 0.42)]
	t.house(-4.3, 4.3, -3.9, 3.9, 4.85, 8.2, 'lime', [win(-2.05), win(2.05)] + lancet, [win(-1.85), win(1.85, 'shutter')], [win(-2.05, 'shutter'), win(2.05)] + lancet, [win(-1.85), dict(u=1.85, v=0.25, w=1.15, h=2.6, depth=0.25, back='door', frame=(0.18, 0.07, 'lime'))])
	t.box(-4.42, 4.42, -4.02, 4.02, -DEEP, 0.62, 'trim', bottom=False, ld=0.12)
	for x in (-1, 1):
		for y in (-1, 1): t.box(x * 4.12 - 0.24, x * 4.12 + 0.24, y * 3.72 - 0.24, y * 3.72 + 0.24, 0.5, 4.85, 'lime')
	for y in (-1, 1): t.beam((0, y * 3.9, 0.5), (0, y * 3.9, 5.3), 0.34, 0.07, (0, y, 0), 'lime'); t.beam((-4.2, y * 3.9, 4.86), (4.2, y * 3.9, 4.86), 0.3, 0.1, (0, y, 0), 'timber_grey')
	for x in (-1, 1): t.beam((x * 4.3, 0, 0.5), (x * 4.3, 0, 4.7), 0.34, 0.07, (x, 0, 0), 'lime')
	t.gable_roof(-4.3, 4.3, -3.9, 3.9, 4.85, 8.2, 'shingles', 'timber', 0.6, 0.5, 0.2, 0.1, 4, 'shingles')
	t.box(0.55, 1.45, 0.6, 1.5, 6.6, 9.15, 'lime'); t.box(0.45, 1.55, 0.5, 1.6, 8.95, 9.15, 'trim'); t.box(0.7, 1.3, 0.75, 1.35, 9.1, 9.4, 'trim'); return t.done()

def house_1():		# tavern: ochre plaster, dark timber, red tiles
	t = Thing('house_1', 1.35); x0, x1, y0, y1 = -5.6, 3.5, -1.6, 5.6; fr = (0.13, 0.07, 'timber'); win = lambda u, v=1.5, w=1.0, h=1.35, sh='door': dict(boards=0.26, u=u, v=v, w=w, h=h, depth=0.25, frame=fr, shutters=sh)
	t.house(x0, x1, y0, y1, 5.0, 8.75, 'ochre', [win(-0.9, 5.9, 0.7, 0.9, None), win(0.9, 5.9, 0.7, 0.9, None)], [dict(u=-1.4, v=0.1, w=1.2, h=2.4, depth=0.2, back='door', frame=fr), win(1.1, 1.2, 1.0, 1.3, None)], [win(-2.3), win(2.3)], [win(-1.8), win(1.8)])
	t.new(); d = -5.6; w = (x1 - x0) / 2; m = (x0 + x1) / 2		# the lower part in front
	t.wall((m, d, 0), X, [(-w, 0), (w, 0), (w, 3.3), (-w, 3.3)], 'ochre', [win(-2.3, 1.2), win(2.3, 1.2)]); t.wall((x1, d, 0), Y, [(0, 0), (4.2, 0), (4.2, 5.4), (0, 3.3)], 'ochre', [win(1.9, 1.2, 0.8, 1.2, None)]); t.wall((x0, d, 0), -Y, [(0, 0), (0, 3.3), (-4.2, 5.4), (-4.2, 0)], 'ochre', [win(-1.0, 1.3, 0.75, 1.1, None), win(-3.0, 1.3, 0.75, 1.1, None)])
	t.slope((x0 - 0.45, d - 0.55, 3.05), (x1 + 0.45, d - 0.55, 3.05), (x1 + 0.45, y0 + 0.1, 5.42), (x0 - 0.45, y0 + 0.1, 5.42), 0.2, 'tiles', 'timber')
	t.gable_roof(x0, x1, y0, y1, 5.0, 8.75, 'tiles', 'timber', 0.6, 0.55, 0.2, 0.1, 4, 'tiles')
	t.slope((x1 + 2.9, y0 - 0.3, 2.75), (x1 + 2.9, y1 - 0.6, 2.75), (x1 - 0.1, y1 - 0.6, 4.1), (x1 - 0.1, y0 - 0.3, 4.1), 0.18, 'tiles', 'timber')		# the porch at the side
	for y in (y0, 0.7, 2.9, y1 - 0.9): t.box(x1 + 2.45, x1 + 2.67, y - 0.11, y + 0.11, -DEEP, 2.95, 'timber', bottom=False)
	t.beam((x1 + 2.56, y0 - 0.2, 2.85), (x1 + 2.56, y1 - 0.7, 2.85), 0.2, 0.2, (1, 0, 0), 'timber'); t.box(x1 - 0.2, x1 + 2.7, y0 - 0.2, y1 - 0.7, -DEEP, 0.18, 'trim', bottom=False)
	for y, s in (y0, -1), (y1, 1):		# timber of the gables
		n = (0, s, 0); B = lambda a, b, w=0.24, q=0.09: t.beam((m + a[0], y, a[1]), (m + b[0], y, b[1]), w, q, n, 'timber')
		B((-w, 5.0), (w, 5.0), 0.3, 0.12); B((0, 5.0), (0, 8.5)); B((-0.1, 5.6), (-2.1, 6.9)); B((0.1, 5.6), (2.1, 6.9)); B((0, 6.7), (-1.2, 7.7), 0.2); B((0, 6.7), (1.2, 7.7), 0.2); B((-2.3, 5.0), (-2.3, 6.8), 0.2); B((2.3, 5.0), (2.3, 6.8), 0.2)
	for u in (-w + 0.14, 0, w - 0.14): t.beam((m + u, y1, 0), (m + u, y1, 5.0), 0.28, 0.08, (0, 1, 0), 'timber'); t.beam((m + u, d, 0), (m + u, d, 3.2), 0.28, 0.08, (0, -1, 0), 'timber')
	for y in (y0 + 0.14, (y0 + y1) / 2, y1 - 0.14): t.beam((x0, y, 0), (x0, y, 4.9), 0.28, 0.08, (-1, 0, 0), 'timber'); t.beam((x1, y, 0), (x1, y, 4.9), 0.28, 0.08, (1, 0, 0), 'timber')
	for y in (d + 0.14, d + 2.0): t.beam((x0, y, 0), (x0, y, 3.3 + (y - d) * 0.5), 0.26, 0.08, (-1, 0, 0), 'timber')
	t.beam((x1, d + 0.14, 0), (x1, d + 0.14, 3.3), 0.26, 0.08, (1, 0, 0), 'timber'); t.beam((x0, y0, 2.9), (x0, y1, 2.9), 0.2, 0.07, (-1, 0, 0), 'timber'); t.beam((x0 + 0.1, y1, 3.6), (x1 - 0.1, y1, 3.6), 0.2, 0.07, (0, 1, 0), 'timber')
	t.box(x0 - 0.08, x1 + 0.08, d - 0.08, y1 + 0.08, -DEEP, 0.35, 'trim', bottom=False, ld=0.12); return t.done()

def house_2():		# church with a bell gable and a lantern
	t = Thing('house_2', 1.25); f = -7.9; y0, y1 = -7.0, 7.7; fr = (0.16, 0.08, 'trim')
	side = [dict(u=u, v=3.5, w=0.8, h=1.7, arch=True, depth=0.45, frame=(0.14, 0.06, 'trim'), sill='trim') for u in (-4.6, 0, 4.6)]
	t.house(-5.0, 5.0, y0, y1, 7.0, 10.4, 'lime', (), side, [dict(u=0, v=6.2, w=0.9, h=1.5, arch=True, depth=0.4, frame=fr)], side)
	t.gable_roof(-5.0, 5.0, y0 + 0.4, y1, 7.0, 10.4, 'tiles_old', 'lime', 0.55, 0.35, 0.22, 0.03, 5, 'tiles_old')
	half = [(5.5, 0), (5.5, 7.7), (1.75, 11.3), (1.75, 13.0), (1.45, 13.35), (0.75, 14.05), (0.35, 14.3), (0.35, 14.75)]; line = [(-5.5, 0)] + half + [(-x, y) for x, y in half[::-1][:-1]]
	bell = dict(u=0, v=11.35, w=1.55, h=2.1, arch=True, through=True); door = dict(u=0, v=0.05, w=3.0, h=4.4, arch=True, depth=0.7, back='door', frame=(0.5, 0.16, 'trim'), bars=[((-1.3, 1.3), (1.3, 1.3)), ((-1.3, 2.7), (1.3, 2.7)), ((0, 0.1), (0, 4.2))])
	win = [dict(u=u, v=5.75, w=0.75, h=1.4, arch=True, depth=0.45, frame=(0.14, 0.07, 'trim'), sill='trim') for u in (-2.35, 2.35)] + [dict(u=0, v=7.9, w=0.8, h=1.3, arch=True, depth=0.45, frame=(0.14, 0.07, 'trim'))]
	t.new(); t.wall((0, f, 0), X, line, 'lime', [door, bell] + win, thick=0.95, top=11.3); t.wall((0, f + 0.95, 0), -X, [(-x, y) for x, y in line[::-1]], 'lime', [dict(bell, bare=True)], top=11.3)
	for (a, b), (c, d) in zip(line, line[1:] + line[:1]):
		if b or d: t.poly([(a, f, b), (c, f, d), (c, f + 0.95, d), (a, f + 0.95, b)], 'trim' if abs(d - b) < abs(c - a) * 4 else 'lime', ((d - b), 0, -(c - a)), top=11.3)
	for x in (-1, 1):
		t.box(x * 5.25 - 0.55, x * 5.25 + 0.55, f - 0.3, f + 0.6, -DEEP, 7.4, 'lime', bottom=False); t.beam((x * 5.6, f - 0.02, 7.62), (x * 1.75, f - 0.02, 11.32), 0.24, 0.14, (0, -1, 0), 'trim')
		for y in (y0 + 0.3, -2.3, 2.3, y1 - 0.45):		# buttresses
			t.new(); a = x * 5.0; b = x * 5.75; q = [(a, y - 0.45), (b, y - 0.45), (b, y + 0.45), (a, y + 0.45)]; lo = [(*c, 0) for c in q]; hi = [(a, y - 0.45, 6.5), (b, y - 0.45, 5.5), (b, y + 0.45, 5.5), (a, y + 0.45, 6.5)]
			for i in range(4):
				j = (i + 1) % 4; e = np.array([lo[i], lo[j], hi[j], hi[i]]); o = e.mean(0) - np.mean(lo + hi, 0); o[2] = 0; t.poly(e, 'lime', o); t.poly([lo[i], lo[j], np.subtract(lo[j], (0, 0, DEEP)), np.subtract(lo[i], (0, 0, DEEP))], 'lime', o, dens=0.3)
			t.poly(hi, 'trim', (x, 0, 1)); t.poly([np.subtract(c, (0, 0, DEEP)) for c in lo], 'lime', -UP, kill=True)
	t.beam((-1.95, f - 0.02, 11.28), (1.95, f - 0.02, 11.28), 0.22, 0.16, (0, -1, 0), 'trim'); t.beam((-1.95, f + 0.95, 11.28), (1.95, f + 0.95, 11.28), 0.22, 0.12, (0, 1, 0), 'trim')
	t.lathe((0, f + 0.47, 11.95), [(0.4, 0), (0.3, 0.15), (0.24, 0.55), (0.08, 0.7)], 8, 'bell'); t.box(-0.85, 0.85, f + 0.4, f + 0.54, 12.62, 12.76, 'timber'); t.box(-5.12, 5.12, y0, y1 + 0.12, -DEEP, 0.7, 'trim', bottom=False, ld=0.12)
	c = (0, 3.0, 0); a8 = math.pi / 8; t.lathe(c, [(1.62, 8.9), (1.62, 12.1), (1.9, 12.25), (1.9, 12.45)], 8, 'lime', turn=a8, mats=['lime', 'trim', 'trim'])
	for i in range(8):
		a = i * math.pi / 4; n = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-n[1], n[0], 0]); o = np.array(c) + n * 1.52; t.new(); q = t.hole(0, 10.75, 0.62, 1.2, True, 4); t.poly([o + s * u + UP * v for u, v in q], 'dark', n, dens=0.15); t.poly([o - n * 0.1 + s * u + UP * v for u, v in q], 'dark', -n, kill=True)
	t.lathe(c, [(2.05, 12.35), (1.1, 13.35), (0.12, 14.3), (0.1, 14.8)], 8, 'tiles_old', turn=a8); return t.done()

def house_3():		# long wooden barracks
	t = Thing('house_3', 1.2); fr = (0.14, 0.08, 'timber_grey'); w = lambda u, back='dark': dict(u=u, v=1.45, w=1.35, h=1.15, depth=0.2, back=back, frame=fr); x, y = 5.4, 9.6
	door = dict(u=0, v=0.15, w=2.2, h=2.5, depth=0.15, back='door', frame=(0.18, 0.1, 'timber_grey'), bars=[((-1.05, 0.7), (1.05, 0.7)), ((-1.05, 2.0), (1.05, 2.0)), ((0, 0.2), (0, 2.6))]); small = dict(u=0, v=4.35, w=1.0, h=0.7, depth=0.2, frame=fr)
	S = lambda *b: [w(u, k) for u, k in zip((-7.0, -2.4, 2.4, 7.0), b)]
	t.house(-x, x, -y, y, 3.75, 6.35, 'planks_dark', [w(-3.5), w(3.5), door, small], S('dark', 'dark', 'shutter', 'dark'), [w(-3.5), w(0, 'shutter'), w(3.5), small], S('dark', 'shutter', 'dark', 'dark'))
	for a in (-1, 1):
		for b in (-1, 1): t.box(a * x - 0.18, a * x + 0.18, b * y - 0.18, b * y + 0.18, -DEEP, 3.8, 'timber_grey', bottom=False)
		t.beam((-x, a * y, 3.72), (x, a * y, 3.72), 0.26, 0.12, (0, a, 0), 'timber_grey'); t.beam((-x, a * y, 0.2), (x, a * y, 0.2), 0.3, 0.1, (0, a, 0), 'timber_grey'); t.beam((a * x, -y, 0.2), (a * x, y, 0.2), 0.3, 0.1, (a, 0, 0), 'timber_grey')
		for q in (-4.7, 0, 4.7): t.beam((a * x, q, 0.2), (a * x, q, 3.6), 0.26, 0.12, (a, 0, 0), 'timber_grey')
		t.beam((-1.7, a * y, 0.2), (-1.7, a * y, 4.5), 0.22, 0.1, (0, a, 0), 'timber_grey'); t.beam((1.7, a * y, 0.2), (1.7, a * y, 4.5), 0.22, 0.1, (0, a, 0), 'timber_grey')
	t.gable_roof(-x, x, -y, y, 3.75, 6.35, 'thatch_dark', 'thatch_dark', 1.0, 0.9, 0.34, 0.16, 6, 'thatch_dark'); return t.done()

def house_4():		# round watchtower of field stone
	t = Thing('house_4', 1.35); n = 20; t.lathe((0, 0, 0), [(3.75, -DEEP), (3.75, 0), (3.2, 2.0), (2.85, 4.4), (2.6, 7.4), (2.45, 11.3), (2.85, 11.7), (2.85, 12.35), (2.42, 12.6), (2.4, 14.5), (2.78, 14.8), (2.78, 15.25)], n, 'fieldstone', mats=['fieldstone'] * 5 + ['trim', 'trim', 'trim', 'fieldstone', 'trim', 'trim'])
	t.lathe((0, 0, 0), [(3.05, 15.1), (3.0, 15.3), (1.4, 16.15), (0.2, 16.75), (0.1, 17.1)], n, 'roof_planks', mats=['timber', 'roof_planks', 'roof_planks', 'timber'])
	for i in range(6):		# buttresses in steps
		a = i * math.pi / 3; c, s = math.cos(a), math.sin(a); r = np.array([-s, c, 0]); o = np.array([c, s, 0]); t.new(); w = 0.55; q = [(2.2, 0), (5.0, 0), (4.7, 1.1), (4.1, 1.3), (3.8, 2.9), (3.3, 3.1), (2.95, 4.6), (2.2, 4.7)]
		P = lambda k, e: o * k[0] + UP * k[1] + r * e * w * (1 - 0.06 * k[1])
		t.poly([P(k, 1) for k in q], 'fieldstone', r); t.poly([P(k, -1) for k in q], 'fieldstone', -r); mid = o * 3.2 + UP * 1.5
		for j in range(len(q)):
			f = np.array([P(q[j], -1), P(q[j], 1), P(q[(j + 1) % len(q)], 1), P(q[(j + 1) % len(q)], -1)]); e = np.subtract(q[(j + 1) % len(q)], q[j]); t.poly(f, 'fieldstone', o * e[1] - UP * e[0], kill=j == 0)
	def panel(a, z, w, h, r, back, arch=True, fr='trim', width=0.16):
		n = np.array([math.cos(a), math.sin(a), 0]); t.new(); o = n * r; s = np.cross(UP, n); t.ring(o, s, UP, dict(u=0, v=z, w=w, h=h, arch=arch), width, 0.1, fr, 1.0); q = t.hole(0, z, w, h, arch); t.new(); t.poly([o + n * 0.04 + s * u + UP * v for u, v in q], back, n, dens=0.15 if back == 'dark' else 1); t.poly([o - n * 0.1 + s * u + UP * v for u, v in q], back, -n, kill=True)
	panel(-math.pi / 2 - 0.0, 0.05, 1.2, 2.4, 3.5, 'door')
	for a, z, r in (-math.pi / 2, 6.6, 2.62), (0.2, 5.2, 2.76), (2.4, 8.4, 2.55), (3.6, 5.6, 2.74): panel(a, z, 0.45, 1.0, r, 'dark', False)
	for i in range(4): panel(-math.pi / 2 + i * math.pi / 2, 13.0, 0.7, 1.1, 2.4, 'dark', False, 'trim', 0.12)
	return t.done()

def house_5():		# store of field stone, few openings
	t = Thing('house_5', 1.35); slot = [dict(u=u, v=4.0, w=0.6, h=0.85, depth=0.4, frame=(0.14, 0.05, 'trim')) for u in (-3.0, 3.0)]; x, y = 4.3, 4.1
	t.house(-x, x, -y, y, 5.35, 8.6, 'fieldstone', slot, slot, slot + [dict(u=0, v=0.1, w=1.7, h=2.6, depth=0.3, back='door', frame=(0.2, 0.08, 'trim'))], slot)
	t.gable_roof(-x, x, -y, y, 5.35, 8.6, 'roof_planks', 'timber', 0.6, 0.45, 0.18, 0.12, 4, 'timber')
	t.box(-x - 0.14, x + 0.14, -y - 0.14, y + 0.14, -DEEP, 0.85, 'fieldstone', bottom=False, ld=0.12); return t.done()

def house_6():		# wooden barn, open below the eaves
	t = Thing('house_6', 1.2); x, y, ze, zr = 6.2, 7.3, 4.8, 8.05; fr = (0.17, 0.1, 'timber_grey')
	loft = [dict(u=0, v=5.35, w=1.25, h=1.4, depth=0.25, frame=fr)]
	n = 9; pitch = 2 * y / n; gap = [dict(u=-y + pitch * (i + 0.5), v=4.0, w=pitch - 0.3, h=0.66, depth=0.25) for i in range(n)]
	t.house(-x, x, -y, y, ze, zr, 'planks', loft + [dict(u=0, v=0.05, w=2.0, h=2.9, depth=0.3, frame=(0.24, 0.14, 'timber_grey')), dict(u=3.7, v=1.7, w=1.1, h=1.2, depth=0.2, frame=fr)], gap, loft + [dict(u=-3.4, v=1.6, w=1.1, h=1.2, depth=0.2, frame=fr), dict(u=1.0, v=0.05, w=1.4, h=2.3, depth=0.15, back='door', frame=fr)], gap)
	for a in (-1, 1):
		for i in range(n + 1): q = -y + pitch * i; t.beam((a * x, q, 0), (a * x + a * 0.02, q + t.r.normal(0, 0.05), ze - 0.1), 0.27 + t.r.uniform(-0.03, 0.05), 0.15, (a, 0, 0), 'timber_grey' if i % 3 == 0 else 'timber')
		t.beam((a * x, -y, 3.86), (a * x, y, 3.86), 0.24, 0.12, (a, 0, 0), 'timber')
		for z, w in (4.8, 0.32), (3.3, 0.24): t.beam((-x - 0.1, a * y, z), (x + 0.1, a * y, z + t.r.normal(0, 0.04)), w, 0.15, (0, a, 0), 'timber_grey')
		for u in (-x + 0.14, -4.4, -2.1, 2.1, 4.7, x - 0.14): t.beam((u, a * y, 0), (u + t.r.normal(0, 0.05), a * y, 4.7), 0.28, 0.12, (0, a, 0), 'timber_grey' if abs(u) > 5 else 'timber')
		t.beam((-3.6, a * y, 4.95), (-1.5, a * y, 6.85), 0.22, 0.1, (0, a, 0), 'timber_grey'); t.beam((3.6, a * y, 4.95), (1.5, a * y, 6.85), 0.22, 0.1, (0, a, 0), 'timber_grey')
	t.gable_roof(-x, x, -y, y, ze, zr, 'thatch_dark', 'thatch_dark', 0.95, 0.75, 0.32, 0.2, 5, 'thatch_dark'); return t.done()

# ---- the forts

def fort_tower():		# a square castle: sloping foot, rampart with merlons, four corner towers
	t = Thing('fort_tower'); B, A = 20.0, 16.4; H = 11.6; s0 = unit(np.array([0, B - A, H])); L = math.hypot(B - A, H); quarter = lambda k: Matrix.Rotation(k * math.pi / 2, 4, 'Z')
	def turn(k, v): c, s = (1, 0, -1, 0)[k], (0, 1, 0, -1)[k]; return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]])
	gate = dict(u=0, v=0.05, w=5.0, h=8.0, arch=True, depth=2.6, back='door', side='trim', frame=(0.75, 0.25, 'trim'))
	t.new()
	for k in range(4): t.wall(turn(k, np.array([0, -B, 0])), turn(k, X), [(-B, 0), (B, 0), (A, L), (-A, L)], 'coral', [gate] if k == 0 else [], s=turn(k, s0), top=H)
	t.poly([(-A, -A, H), (A, -A, H), (A, A, H), (-A, A, H)], 'floor', UP, dens=0.3)
	t.poly([(-B, -B, -DEEP), (B, -B, -DEEP), (B, B, -DEEP), (-B, B, -DEEP)], 'coral', -UP, kill=True)
	keep = t.part; t.new(); slits = [dict(u=u, v=2.0, w=0.55, h=2.0, depth=0.8, frame=(0.2, 0.08, 'trim')) for u in (-6.6, 0, 6.6)]		# the rampart
	W = 16.9
	for k in range(4):
		t.wall(turn(k, np.array([0, -W, H + 0.35])), turn(k, X), [(-W, 0), (W, 0), (W, 5.6), (-W, 5.6)], 'lime_fort', slits, foot=False)
	p = t.part; t.poly([(-W, -W, H + 5.95), (W, -W, H + 5.95), (W, W, H + 5.95), (-W, W, H + 5.95)], 'floor', UP, dens=0.3); t.poly([(-W, -W, H + 0.35), (W, -W, H + 0.35), (W, W, H + 0.35), (-W, W, H + 0.35)], 'trim', -UP, dens=0.4)
	t.box(-A - 0.75, A + 0.75, -A - 0.75, A + 0.75, H - 0.15, H + 0.4, 'trim', dens=0.8, ld=0.1)		# the band between
	c0 = 13.6; first = None
	for k in range(4):		# corner towers; the two others are copies
		sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k]; cx, cy = sx * c0, sy * c0; h = 4.35; z0, z1 = H + 0.1, H + 8.3
		if k >= 2: t.copy(first[k - 2], Matrix.Rotation(math.pi, 4, 'Z')); continue
		a = t.parts + 1; t.new(); slit = [dict(u=0, v=2.6, w=0.55, h=2.0, depth=0.7, frame=(0.2, 0.08, 'trim'))]
		for o, r in ((cx, cy - h), X), ((cx + h, cy), Y), ((cx, cy + h), -X), ((cx - h, cy), -Y):
			outward = (o[1] < -W) or (o[0] * sx > W); t.wall((*o, z0), r, [(-h, 0), (h, 0), (h, z1 - z0), (-h, z1 - z0)], 'lime_fort', slit if outward else (), foot=False)
		t.poly([(cx - h, cy - h, z1), (cx + h, cy - h, z1), (cx + h, cy + h, z1), (cx - h, cy + h, z1)], 'floor', UP, dens=0.35); t.poly([(cx - h, cy - h, z0), (cx + h, cy - h, z0), (cx + h, cy + h, z0), (cx - h, cy + h, z0)], 'trim', -UP, dens=0.4)
		for i in range(4):		# merlons with sloping tops at the corners and in the middle
			for q in (-1, 0, 1):
				if q == 1: continue
				d = 1.15; m = h - d / 2; w = 1.05 if q == 0 else d / 2; r = turn(i, X); n = turn(i, -Y); c = np.array([cx, cy, 0]) + n * m + r * (q * (h - d / 2) if q else 0); e = np.abs(r) * w + np.abs(n) * d / 2; t.box(c[0] - e[0], c[0] + e[0], c[1] - e[1], c[1] + e[1], z1 - 0.05, z1 + 2.0 + t.r.uniform(-0.08, 0.05), 'lime_fort', top=z1 + 2, lid='trim')
		first = (first or []) + [set(range(a, t.parts + 1))]
	z = H + 5.95
	for k in range(4):		# parapet, merlons and guns between the towers
		if k >= 2: t.copy(first[k], Matrix.Rotation(math.pi, 4, 'Z')); continue
		a = t.parts + 1; r = turn(k, X); n = turn(k, -Y)
		def bar(u0, u1, d0, d1, z0, z1, mat='lime_fort'): p = r * u0 + n * d0; q = r * u1 + n * d1; t.box(min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1]), z0, z1, mat, top=z + 1.9, lid='trim', dens=0.9)
		bar(-9.2, 9.2, W - 1.2, W, z - 0.05, z + 0.55)
		for u in (-7.4, -3.7, 0, 3.7, 7.4): bar(u - 1.05, u + 1.05, W - 1.2, W, z + 0.5, z + 1.95 + t.r.uniform(-0.1, 0.06))
		first.append(set(range(a, t.parts + 1)))
	for k in range(4):
		for u in (-5.55, -1.85, 1.85, 5.55): t.cannon(turn(k, X) * u + turn(k, -Y) * (W - 0.35) + UP * (z + 0.95), turn(k, -Y))
		for u in (-1.92, ): t.cannon(turn(k, X) * (c0 - u) + turn(k, -Y) * (c0 + 4.0) + UP * (H + 8.3 + 0.55), turn(k, -Y)); t.cannon(turn(k, X) * (-c0 + u) + turn(k, -Y) * (c0 + 4.0) + UP * (H + 8.3 + 0.55), turn(k, -Y))
	for u in (-17.6, -11.6, -5.4, 5.4, 11.6, 17.6):		# wedges against the front, steps between them
		t.new(); w0, w1 = 1.35, 0.7; z1 = 7.2 if abs(u) < 6 else 6.4; yb = -B - 3.0; yt = -B + z1 * (B - A) / H + 0.05; lo = [(u - w0, yb, 0), (u + w0, yb, 0), (u + w0, -B + 1.5, 0), (u - w0, -B + 1.5, 0)]; hi = [(u - w1, yt - 0.1, z1), (u + w1, yt - 0.1, z1), (u + w1, yt + 1.5, z1), (u - w1, yt + 1.5, z1)]
		for i in range(4): j = (i + 1) % 4; q = np.array([lo[i], lo[j], hi[j], hi[i]]); n = np.cross(q[1] - q[0], q[3] - q[0]); t.poly(q, 'coral', n, top=z1); b = np.array([lo[i], lo[j]]); t.poly([b[0], b[1], b[1] - UP * DEEP, b[0] - UP * DEEP], 'coral', n * [1, 1, 0], dens=0.25)
		t.poly(hi, 'trim', UP); t.poly([np.subtract(q, (0, 0, DEEP)) for q in lo], 'coral', -UP, kill=True)
	for a, b in (-17.6, -5.4), (5.4, 17.6):
		for i in range(4): z1 = 1.15 * (i + 1); t.box(a, b, -B - 2.2 + i * 0.75, -B + 2.2, -DEEP if i == 0 else 1.15 * i - 0.1, z1, 'block', bottom=False, dens=0.8, lid='trim')
	return t.done()

def fort_stone():		# four great towers with tiled roofs, walls with guns between them
	t = Thing('fort_stone'); c0 = 18.2; b, a = 7.9, 6.5; Hs = 13.4; first = None
	def turn(k, v): c, s = (1, 0, -1, 0)[k], (0, 1, 0, -1)[k]; return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]])
	s0 = unit(np.array([0, b - a, Hs])); L = math.hypot(b - a, Hs)
	for k in range(4):
		sx, sy = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k]
		if k >= 2: t.copy(first[k - 2], Matrix.Rotation(math.pi, 4, 'Z')); continue
		p0 = t.parts + 1; C = np.array([sx * c0, sy * c0, 0]); t.new()
		for i in range(4):
			n = turn(i, -Y); out = n[0] * sx > 0.5 or n[1] * sy > 0.5; slit = [dict(u=u, v=7.6, w=0.5, h=2.0, depth=0.8, frame=(0.2, 0.08, 'trim')) for u in (-1.9, 1.9)]
			t.wall(C + turn(i, np.array([0, -b, 0])), turn(i, X), [(-b, 0), (b, 0), (a, L), (-a, L)], 'block', slit if out else (), s=turn(i, s0), top=Hs, dens=1.0 if out else 0.7)
		t.poly([C + (x * a, y * a, Hs) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 'floor', UP, dens=0.2); t.poly([C + (x * b, y * b, -DEEP) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 'block', -UP, kill=True)
		w = 7.1; t.new(); port = [dict(u=u, v=0.75, w=1.3, h=1.35, depth=1.4, frame=(0.18, 0.08, 'trim')) for u in (-3.2, 3.2)]		# upper storey with ports
		for i in range(4):
			n = turn(i, -Y); out = n[0] * sx > 0.5 or n[1] * sy > 0.5; t.wall(C + turn(i, np.array([0, -w, Hs])), turn(i, X), [(-w, 0), (w, 0), (w, 2.75), (-w, 2.75)], 'trim', port if out else (), foot=False)
		t.poly([C + (x * w, y * w, Hs + 2.75) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 'trim', UP, dens=0.2); t.poly([C + (x * w, y * w, Hs) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 'trim', -UP, dens=0.5)
		t.box(C[0] - w - 0.22, C[0] + w + 0.22, C[1] - w - 0.22, C[1] + w + 0.22, Hs - 0.2, Hs + 0.25, 'trim', dens=0.8, ld=0.1)
		t.new(); e = w + 0.55; z = Hs + 2.7; r2 = 2.2; zt = 18.4; eave = [C + (x * e, y * e, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; top = [C + (x * r2, y * r2, zt) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]		# low hipped roof
		for i in range(4):
			j = (i + 1) % 4; q = np.array([eave[i] + UP * 0.25, eave[j] + UP * 0.25, top[j], top[i]]); m = q.mean(0) - C; t.poly(q, 'tiles_old', np.array([m[0], m[1], 0]) / np.linalg.norm(m[:2]) * 0.35 + UP, top=99); t.poly([eave[i], eave[j], eave[j] + UP * 0.25, eave[i] + UP * 0.25], 'timber', m * [1, 1, 0])
		t.poly(top, 'tiles_old', UP, top=99); t.poly(eave, 'timber', -UP, dens=0.4)
		for i in range(4):		# wedges at the foot
			n = turn(i, -Y); r = turn(i, X)
			if not (n[0] * sx > 0.5 or n[1] * sy > 0.5): continue
			for u in (-6.6, -2.3, 2.3, 6.6):
				t.new(); o = C + r * u; z1 = 6.6; lo = [o - r * 0.85 + n * (b + 1.5), o + r * 0.85 + n * (b + 1.5), o + r * 0.85 + n * (b - 1.5), o - r * 0.85 + n * (b - 1.5)]; q = b - z1 * (b - a) / Hs; hi = [o - r * 0.45 + n * (q + 0.1) + UP * z1, o + r * 0.45 + n * (q + 0.1) + UP * z1, o + r * 0.45 + n * (q - 1) + UP * z1, o - r * 0.45 + n * (q - 1) + UP * z1]
				for g in range(4): h = (g + 1) % 4; f = np.array([lo[g], lo[h], hi[h], hi[g]]); m = np.cross(f[1] - f[0], f[3] - f[0]); t.poly(f, 'block', m, top=z1); t.poly([lo[g], lo[h], lo[h] - UP * DEEP, lo[g] - UP * DEEP], 'block', m * [1, 1, 0], dens=0.25)
				t.poly(hi, 'trim', UP); t.poly([q - UP * DEEP for q in lo], 'block', -UP, kill=True)
		first = (first or []) + [set(range(p0, t.parts + 1))]
	y0 = 20.2; H = 10.4; s1 = unit(np.array([0, 1.0, H])); l1 = math.hypot(1.0, H); half = 11.8
	for k in range(4):		# the walls between
		n = turn(k, -Y); r = turn(k, X); t.new(); gate = [dict(u=0, v=0.05, w=3.6, h=5.2, arch=True, depth=1.8, back='door', side='trim', frame=(0.6, 0.2, 'trim'))] if k == 2 else []
		t.wall(n * y0, r, [(-half, 0), (half, 0), (half, l1), (-half, l1)], 'coral', gate, s=turn(k, s1), top=H); i0 = y0 - 5.2; top = [r * -half + n * (y0 - 1), r * half + n * (y0 - 1), r * half + n * i0, r * -half + n * i0]; low = [r * -half + n * y0, r * half + n * y0, r * half + n * i0, r * -half + n * i0]
		t.poly([q + UP * H for q in top], 'floor', UP, dens=0.3); t.poly([low[2], low[3], top[3] + UP * H, top[2] + UP * H], 'coral', -n, dens=0.4)
		for i in (1, 3): j = (i + 1) % 4; t.poly([low[i], low[j], top[j] + UP * H, top[i] + UP * H], 'coral', r * (1 if i == 1 else -1), dens=0.2); t.poly([low[i], low[j], low[j] - UP * DEEP, low[i] - UP * DEEP], 'coral', r * (1 if i == 1 else -1), kill=True)
		t.poly([low[2], low[3], low[3] - UP * DEEP, low[2] - UP * DEEP], 'coral', -n, dens=0.15); t.poly([q - UP * DEEP for q in low], 'coral', -UP, kill=True)
		def bar(u0, u1, d0, d1, z0, z1, mat, lid='trim', d=0.9): p = r * u0 + n * d0; q = r * u1 + n * d1; t.box(min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1]), z0, z1, mat, top=H + 1.9, lid=lid, dens=d)
		bar(-half, half, y0 - 2.1, y0 - 0.75, H - 0.1, H + 0.55, 'trim')
		for u0, u1 in (-half, -8.9), (-7.3, -3.7), (-2.1, 2.1), (3.7, 7.3), (8.9, half): bar(u0, u1, y0 - 2.1, y0 - 0.85, H + 0.5, H + 1.85, 'coral')
		for u in (-8.1, -2.9, 2.9, 8.1): t.cannon(n * (y0 - 1.1) + r * u + UP * (H + 0.95), n)
		for u in (-6.5, 6.5) if k == 2 else (-8.5, -2.8, 2.8, 8.5):
			t.new(); o = r * u; z1 = 4.6; lo = [o - r * 0.8 + n * (y0 + 1.5), o + r * 0.8 + n * (y0 + 1.5), o + r * 0.8 + n * (y0 - 1.5), o - r * 0.8 + n * (y0 - 1.5)]; q = y0 - z1 / H; hi = [o - r * 0.4 + n * (q + 0.1) + UP * z1, o + r * 0.4 + n * (q + 0.1) + UP * z1, o + r * 0.4 + n * (q - 1) + UP * z1, o - r * 0.4 + n * (q - 1) + UP * z1]
			for g in range(4): h = (g + 1) % 4; f = np.array([lo[g], lo[h], hi[h], hi[g]]); m = np.cross(f[1] - f[0], f[3] - f[0]); t.poly(f, 'block', m, top=z1); t.poly([lo[g], lo[h], lo[h] - UP * DEEP, lo[g] - UP * DEEP], 'block', m * [1, 1, 0], dens=0.25)
			t.poly(hi, 'trim', UP); t.poly([q - UP * DEEP for q in lo], 'block', -UP, kill=True)
		for sgn in (-1, 1):		# guns in the ports of the towers
			for u in (-3.2, 3.2): t.cannon(n * (c0 + 7.1 - 0.75) + r * (sgn * c0 + u) + UP * (Hs + 1.4), n)
	t.new(); t.poly([(-17, -17, 0.05), (17, -17, 0.05), (17, 17, 0.05), (-17, 17, 0.05)], 'floor', UP, dens=0.15); t.poly([(-17, -17, -0.2), (17, -17, -0.2), (17, 17, -0.2), (-17, 17, -0.2)], 'floor', -UP, kill=True); return t.done()

def fort_wood():		# palisade of logs, two towers with roofs of thatch at opposite corners
	t = Thing('fort_wood'); r0 = np.random.default_rng(5); W = 19.0; kinds = 22; logs = []; q = np.random.default_rng(11)
	def turn(k, v): c, s = (1, 0, -1, 0)[k], (0, 1, 0, -1)[k]; return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]])
	for i in range(kinds):		# the logs, side by side out of sight first; every one of the wall is a copy
		p0 = t.parts + 1; R = r0.uniform(0.25, 0.34); h = 7.3 + r0.uniform(-0.25, 0.3); t.lathe(((i - kinds / 2) * 0.58, 45, 0), [(R * 1.05, -DEEP), (R * 0.95, h - 0.55), (0, h)], 6, 'logs', turn=r0.uniform(0, 6), cap=False); logs.append((t.part, R, h, (i - kinds / 2) * 0.58))
	spare = t.parts
	for k in range(4):
		n = turn(k, -Y); r = turn(k, X); u = -W; i = 0
		while u < W - 0.2:
			p, R, h, x0 = logs[r0.integers(kinds)]; u += R; a = r0.uniform(0, 6.283); at = r * u + n * (W + r0.normal(0, 0.05)) + UP * r0.normal(-0.05, 0.14); M = np.eye(4); M[:3, 3] = at; M[:3, :3] = np.array(Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(r0.normal(0, 0.008), 3, 'X')); M[:3, 3] -= M[:3, :3] @ [x0, 45, 0]; u += R * 0.94
			t.copy({p}, M); t.meta[t.parts] = (k, u - R * 0.94, R)
	for x in (-1, 1):
		for y in (-1, 1): t.lathe((x * W, y * W, 0), [(0.62, -DEEP), (0.6, 0), (0.54, 7.9), (0.42, 8.2)], 8, 'timber_grey')
	for k in range(4):		# beams, walk, ports with guns
		n = turn(k, -Y); r = turn(k, X)
		for z in (1.7, 5.9): t.beam(r * -W + n * (W + 0.27) + UP * z, r * W + n * (W + 0.27) + UP * z, 0.28, 0.16, n, 'timber', dens=0.8)
		a, b = r * -(W - 0.4) + n * (W - 0.35), r * (W - 0.4) + n * (W - 2.2); t.box(min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1]), 5.2, 5.45, 'planks', dens=0.35)
		for u in (-11.2, -3.8, 3.8, 11.2):
			o = r * u + n * (W + 0.3); t.ring(o, r, UP, dict(u=0, v=2.75, w=1.35, h=1.3, arch=False), 0.24, 0.22, 'timber', 1.0); t.new(); s = [(-0.7, 2.7), (0.7, 2.7), (0.7, 4.1), (-0.7, 4.1)]; t.poly([o + r * c + UP * d + n * 0.06 for c, d in s], 'dark', n, dens=0.15); t.poly([o + r * c + UP * d - n * 0.1 for c, d in s], 'dark', -n, kill=True); t.cannon(o + UP * 3.35 - n * 0.15, n)
	# the gate in the side of picture 6
	n, r = X, Y; o = n * (W + 0.32); t.ring(o, r, UP, dict(u=0, v=0.0, w=3.4, h=4.6, arch=False), 0.4, 0.3, 'timber_grey', 1.0); t.new(); s = [(-1.7, 0), (1.7, 0), (1.7, 4.6), (-1.7, 4.6)]; t.poly([o + r * c + UP * d + n * 0.12 for c, d in s], 'door', n); t.poly([o + r * c + UP * d - n * 0.1 for c, d in s], 'door', -n, kill=True)
	for z in (0.9, 3.6): t.beam(o + r * -1.6 + UP * z + n * 0.12, o + r * 1.6 + UP * z + n * 0.12, 0.3, 0.1, n, 'timber')
	for x, y in (-1, -1), (1, 1):		# the towers
		c = np.array([x * 12.3, y * 12.3, 0]); w = 3.3; first = t.parts + 1
		if x > 0: t.copy(tower, Matrix.Rotation(math.pi, 4, 'Z')); continue
		t.new(); win = [dict(u=0, v=7.45, w=2.6, h=1.45, depth=0.5, frame=(0.2, 0.1, 'timber_grey'))]
		for i in range(4): t.wall(c + turn(i, np.array([0, -w, 0])), turn(i, X), [(-w, 0), (w, 0), (w, 9.7), (-w, 9.7)], 'planks', win, foot=False)
		t.poly([c + (a * w, b * w, 9.7) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 'planks', UP, dens=0.2); t.poly([c + (a * w, b * w, 0) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 'planks', -UP, kill=True)
		for a in (-1, 1):
			for b in (-1, 1): t.box(c[0] + a * w - 0.24, c[0] + a * w + 0.24, c[1] + b * w - 0.24, c[1] + b * w + 0.24, -DEEP, 9.8, 'timber_grey', bottom=False)
		t.lathe(c, [(5.15, 8.95), (5.25, 9.25), (3.05, 11.35), (3.2, 11.45), (1.45, 13.2), (0.4, 14.05), (0.12, 14.4)], 16, 'thatch', mats=['thatch_dark', 'thatch', 'thatch_dark', 'thatch', 'thatch', 'timber']); tower = set(range(first, t.parts + 1))
	t.done(); t.hidden |= t.P <= spare; t.spare = spare; return t

def patches():		# what broken walls and burnt wood look like inside
	t = Thing('patches', 0.9)
	for i, m in enumerate(('rubble', 'char')): t.new(); t.poly([(i * 9, 0, 1), (i * 9 + 7, 0, 1), (i * 9 + 7, 7, 1), (i * 9, 7, 1)], m, UP, top=99)
	t = t.done(); t.hidden[:] = False; return t

# ---- one picture for all of them

def new_mesh(name, V, corner_normals=None):		# separate corners for every triangle
	me = bpy.data.meshes.new(name); n = len(V); me.vertices.add(n * 3); me.vertices.foreach_set('co', V.reshape(-1, 3).astype(np.float32).ravel()); me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32) * 3); me.update(calc_edges=True)
	if corner_normals is not None: me.normals_split_custom_set(corner_normals.reshape(-1, 3).tolist())
	return me
def add_object(name, me): o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def normals(V, P, M):		# round things are smooth, corners of buildings are not
	n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); area = np.linalg.norm(n, axis=1); n = n / np.maximum(area, 1e-12)[:, None]; round_ = np.isin(M, [NAMES.index(k) for k in ('logs', 'iron', 'bell')]); limit = np.where(round_, math.cos(math.radians(66)), math.cos(math.radians(38)))
	key = np.concatenate([np.repeat(P, 3)[:, None], np.round(V.reshape(-1, 3) * 500).astype(np.int64)], 1); _, idx = np.unique(key, axis=0, return_inverse=True); idx = idx.ravel(); order = np.argsort(idx, kind='stable'); start = np.searchsorted(idx[order], np.arange(idx.max() + 2)); out = np.zeros((len(V) * 3, 3))
	for a, b in zip(start[:-1], start[1:]):
		c = order[a:b]; t = c // 3; N = n[t]; w = (N @ N.T >= limit[t][:, None]) * area[t][None]; out[c] = w @ N
	return unit(out).reshape(-1, 3, 3)

def pack(things):		# gives every triangle its place in the picture; copies have that of the first
	V = []; U = []; ids = []; offset = 0; D = []
	for k, t in enumerate(things):
		need = np.zeros(len(t.V), bool); need[t.O[~t.hidden]] = True; t.need = need; i = np.where(need)[0]; ids += [(k, j) for j in i]
		mean = {}; 
		for c in np.unique(t.C[i]): mean[c] = t.D[i][t.C[i] == c].max() * t.density
		d = np.array([mean[c] for c in t.C[i]]); U.append(t.U[i] * d[:, None, None]); V.append(np.concatenate([t.V[i], np.repeat((t.C[i] + offset)[:, None, None], 3, 1)], 2)); offset += t.C.max() + 1
	for t, u in zip(things, U): print(t.name, 'area', round(np.abs(np.cross(u[:, 1] - u[:, 0], u[:, 2] - u[:, 0])).sum() / 2))
	V = np.concatenate(V); U = np.concatenate(U); key = np.concatenate([np.round(V.reshape(-1, 4) * [500, 500, 500, 1]).astype(np.int64), np.round(U.reshape(-1, 2) * 500).astype(np.int64)], 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
	me = bpy.data.meshes.new('pack'); me.from_pydata(V.reshape(-1, 4)[first][:, :3].tolist(), [], inv.reshape(-1, 3).tolist()); assert len(me.polygons) == len(V); uv = me.uv_layers.new(name='atlas'); q = np.concatenate([U.reshape(-1, 2)]) / 100
	start = np.array([p.loop_start for p in me.polygons]); assert (start == np.arange(len(V)) * 3).all(); lv = np.array([l.vertex_index for l in me.loops]); assert (lv == inv).all(); uv.data.foreach_set('uv', q.astype(np.float32).ravel())
	o = add_object('pack', me); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
	bpy.ops.uv.pack_islands(rotate=True, rotate_method=os.environ.get('ROT', 'ANY'), scale=True, margin_method='FRACTION', margin=0.0014, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
	new = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['atlas'].data.foreach_get('uv', new); new = new.reshape(-1, 3, 2); bpy.data.objects.remove(o)
	area = lambda a: np.abs(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])) if a.shape[2] == 3 else np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0])); scale = math.sqrt(area(new.astype(float)).sum() / area(U).sum()) * SIZE
	print(f'{len(V)} triangles in the picture, {scale:.1f} pixels a metre at density 1, {area(new.astype(float)).sum() / 2 * 100:.0f} % used'); A = [np.full((len(t.V), 3, 2), np.nan) for t in things]
	for (k, j), u in zip(ids, new): A[k][j] = u
	for k, t in enumerate(things): t.A = A[k][t.O]

def image(name, data=False): i = bpy.data.images.new(name, SIZE, SIZE, alpha=False, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; return i
def pixels(i): a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(i.size[1], i.size[0], 4)[..., :3]

def surface(name, target):		# the nodes of one surface; returns the two ends to bake from
	m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; N.clear(); d = MATS[name]; out = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); bs = N.new('ShaderNodeBsdfDiffuse')
	at = lambda n: (lambda a: (setattr(a, 'attribute_name', n), a)[1])(N.new('ShaderNodeAttribute')); pos = at('pos'); info = at('info'); uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'src'
	def const(c): r = N.new('ShaderNodeRGB'); r.outputs[0].default_value = (*c, 1); return r.outputs[0]
	def tex(key, f, size, shift=0.0, linear=False):
		p = os.path.join(PH, key, f + '.jpg'); i = bpy.data.images.load(p, check_existing=True)
		if linear: i.colorspace_settings.name = 'Non-Color'
		mp = N.new('ShaderNodeMapping'); mp.inputs[3].default_value = (1 / size,) * 3; mp.inputs[1].default_value = (shift, shift * 0.37, 0); L.new(uv.outputs[0], mp.inputs[0]); n = N.new('ShaderNodeTexImage'); n.image = i; L.new(mp.outputs[0], n.inputs[0]); return n.outputs[0], i
	def mean(i):
		if 'mean' not in i: a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(-1, 4)[::97, :3]; i['mean'] = [float(v) for v in np.where(a < 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean(0)]
		return np.array(i['mean'])
	def mix(f, a, b): x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L.new(f, x.inputs[0]); L.new(a, x.inputs[6]); L.new(b, x.inputs[7]); return x.outputs[2]
	def times(a, c): x = N.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; L.new(a, x.inputs[0]); x.inputs[1].default_value = c; return x.outputs[0]
	if 'flat' in d: col = const(lin(*d['flat'])); nor = None
	else:
		def layer(a, to, shift):
			c, i = tex(a[0], 'diff', a[1], shift)
			if 'sat' in d: h = N.new('ShaderNodeHueSaturation'); h.inputs[1].default_value = d['sat']; L.new(c, h.inputs[4]); c = h.outputs[0]
			if 'con' in d: h = N.new('ShaderNodeMix'); h.data_type = 'RGBA'; h.inputs[0].default_value = d['con']; h.inputs[6].default_value = (*(mean(i) * d.get('sat', 1) + mean(i).mean() * (1 - d.get('sat', 1))), 1); L.new(c, h.inputs[7]); c = h.outputs[2]
			mu = mean(i); mu = mu * d.get('sat', 1) + mu.mean() * (1 - d.get('sat', 1)); return times(c, lin(*to) / mu), tex(a[0], 'nor', a[1], shift, True)[0]
		col, nor = layer(d['a'], d['to'], 0.0)
		if 'twice' in d:		# the same surface once more in another size, in patches: nothing comes back in rows
			c2, n2 = layer((d['a'][0], d['a'][1] * d['twice']), d['to'], 0.37); mv = N.new('ShaderNodeVectorMath'); mv.inputs[1].default_value = (17.3, 5.1, 9.7); L.new(pos.outputs['Vector'], mv.inputs[0]); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 0.6; no.inputs['Detail'].default_value = 4; L.new(mv.outputs[0], no.inputs['Vector'])
			mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.46; mr.inputs[2].default_value = 0.54; L.new(no.outputs[0], mr.inputs[0]); col = mix(mr.outputs[0], col, c2); nor = mix(mr.outputs[0], nor, n2)
		if 'b' in d:
			c2, n2 = layer(d['b'], d['to2'], 0.43); no = N.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 0.33; no.inputs['Detail'].default_value = 6; no.inputs['Roughness'].default_value = 0.62; L.new(pos.outputs['Vector'], no.inputs['Vector'])
			mr = N.new('ShaderNodeMapRange'); thr = 0.5 + (0.5 - d['worn']) * 0.45; mr.inputs[1].default_value = thr - 0.035; mr.inputs[2].default_value = thr + 0.035; L.new(no.outputs[0], mr.inputs[0]); col = mix(mr.outputs[0], col, c2); nor = mix(mr.outputs[0], nor, n2)
	if nor is not None: nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'src'; nm.inputs[0].default_value = d.get('relief', 1.0); L.new(nor, nm.inputs[1]); L.new(nm.outputs[0], bs.inputs['Normal'])
	ti = N.new('ShaderNodeTexImage'); ti.image = target; N.active = ti
	def end(which):
		if which == 'normal': L.new(bs.outputs[0], out.inputs[0]); return
		L.new({'albedo': col, 'pos': pos.outputs['Vector'], 'src': uv.outputs[0], 'info': info.outputs['Vector']}[which], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])
	return m, ti, end

def use_metal(samples):
	s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
	try: p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', d.type != 'CPU') for d in p.devices]; s.cycles.device = 'GPU'
	except Exception as e: print('CPU', e)
	s.cycles.samples = samples; s.cycles.use_denoising = False

def spread(img, a):		# colours for the empty parts, from ever coarser pictures
	levels = [(img * a[..., None], a.astype(float))]
	while levels[-1][1].shape[0] > 1: c, w = levels[-1]; f = lambda v: (v[0::2, 0::2] + v[1::2, 0::2] + v[0::2, 1::2] + v[1::2, 1::2]) / 4; levels.append((f(c), f(w)))
	c, w = levels[-1]; full = c / np.maximum(w, 1e-9)[..., None]
	for c, w in reversed(levels[:-1]): up = full.repeat(2, 0).repeat(2, 1); t = np.clip(w * 4, 0, 1)[..., None]; full = c / np.maximum(w, 1e-9)[..., None] * t + up * (1 - t)
	return full

def save(img, path, quality):		# rows from below, as Blender has them
	i = bpy.data.images.new('out', img.shape[1], img.shape[0], alpha=False); i.colorspace_settings.name = 'Non-Color'; a = np.ones((*img.shape[:2], 4), np.float32); a[..., :3] = img; i.pixels.foreach_set(a.ravel()); i.file_format = 'WEBP'; i.filepath_raw = path; i.save(filepath=path, quality=quality); bpy.data.images.remove(i)

def bake(things):
	use_metal(1); V = []; N = []; U = []; A = []; M = []; pos = []; info = []; rest = []
	for k, t in enumerate(things):
		n = normals(t.V, t.P, t.M); t.N = n; at = np.array([k * 130.0, 0, 0]); i = t.need; V.append(t.V[i] + at); N.append(n[i]); U.append(t.U[i]); A.append(t.A[i]); M.append(t.M[i]); pos.append(t.V[i] + [0, 0, 0]); info.append(np.repeat(np.stack([t.M[i] / 64, np.clip(t.T[i], 0, 99) / 100, np.full(i.sum(), k / 64)], 1)[:, None], 3, 1)); rest.append(t.V[~t.need & ~t.hidden] + at)
	V, N, U, A, M, pos, info = (np.concatenate(v) for v in (V, N, U, A, M, pos, info)); me = new_mesh('bake', V, N)
	for name, d in ('src', U), ('atlas', A): me.uv_layers.new(name=name).data.foreach_set('uv', d.astype(np.float32).ravel())
	me.uv_layers['atlas'].active_render = True; me.uv_layers.active = me.uv_layers['atlas']
	for name, d in ('pos', pos), ('info', info): me.attributes.new(name, 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', d.astype(np.float32).ravel())
	target = image('target'); used = np.unique(M); ends = []; slot = {}
	for j, m in enumerate(used): mat, node, end = surface(NAMES[m], target); me.materials.append(mat); ends.append((node, end)); slot[m] = j
	me.polygons.foreach_set('material_index', np.array([slot[m] for m in M], np.int32)); o = add_object('bake', me); occ = add_object('rest', new_mesh('rest', np.concatenate(rest)))
	s = bpy.context.scene; b = s.render.bake; b.use_selected_to_active = False; b.margin_type = 'EXTEND'; b.margin = 6; b.use_clear = True; w = bpy.data.worlds.new('w'); s.world = w; w.light_settings.distance = 7.0; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; res = {}
	for name, kind, samples in ('albedo', 'EMIT', 32), ('pos', 'EMIT', 1), ('src', 'EMIT', 1), ('info', 'EMIT', 1), ('normal', 'NORMAL', 32), ('ao', 'AO', 160):
		im = image(name)
		for node, end in ends:
			node.image = im
			if name != 'ao': end(name)
			else: end('normal')
		s.cycles.samples = samples; bpy.ops.object.bake(type=kind, normal_space='TANGENT') if kind == 'NORMAL' else bpy.ops.object.bake(type=kind); res[name] = pixels(im).copy(); print('baked', name, flush=True)
	bpy.data.objects.remove(o); bpy.data.objects.remove(occ); return res

def weather(r):		# rain, damp, moss and sun on the surfaces, from the place of each pixel
	P, info, c, ao = r['pos'], r['info'], r['albedo'].astype(float), r['ao'][..., 0].astype(float); m = np.round(info[..., 0] * 64).astype(int); top = info[..., 1] * 100; have = (np.abs(r['normal']).sum(-1) > 0); z = P[..., 2]; get = lambda key: np.array([MATS[n].get(key, 0.0) for n in NAMES])[np.clip(m, 0, len(NAMES) - 1)]
	c = c * (1 + get('vary') * 1.5 * (cloud(P * 0.21, 3) - 0.5) * 2 + get('vary') * 0.7 * (noise(P * 1.3, 8) - 0.5) * 2)[..., None]; luma = c @ [0.3, 0.6, 0.1]
	k = get('bleach') * np.clip(cloud(P * [0.7, 0.7, 0.35], 21) * 2.4 - 0.75, 0, 1); c = c * (1 - k[..., None]) + (luma[..., None] * 1.25 * np.array([1.02, 1.0, 0.96])) * k[..., None]		# grey wood
	w = get('boards'); u = r['src'][..., 0] / np.where(w > 0, w, 1); n = np.floor(u); f = u - n; h = noise(np.stack([n * 7.7, 0 * n + 0.5, np.floor(P.sum(-1) * 0 + 0.5)], -1), 51); c = c * np.where(w > 0, (0.72 + 0.5 * h) * (1 - 0.6 * np.clip(1 - np.minimum(f, 1 - f) * w / 0.035, 0, 1)), 1)[..., None]		# planks: each has its own shade, dark joints
	w = get('courses'); v = r['src'][..., 1] / np.where(w > 0, w, 1) + 1.6 * noise(P * [0.9, 0.9, 0.5], 52) + 0.35 * noise(P * 4, 53); f = v - np.floor(v); st = noise(np.stack([r['src'][..., 0] * 9, v * 0.8, 0 * v], -1), 54); c = c * np.where(w > 0, (0.87 + 0.2 * f ** 0.6) * (0.68 + 0.64 * st), 1)[..., None]		# thatch: layers and straw
	drop = np.maximum(top - z, 0); s = 0.62 * noise(np.stack([P[..., 0] * 1.9, P[..., 1] * 1.9, z * 0.1], -1), 5) + 0.38 * noise(np.stack([P[..., 0] * 5.2, P[..., 1] * 5.2, z * 0.22], -1), 6)
	k = get('streak') * np.clip((s - 0.42) * 4.4, 0, 1) * (0.22 + 0.78 * np.exp(-drop / 2.6)) * (top < 90); c = c * (1 - 0.72 * k[..., None]) + c * np.array([0.50, 0.47, 0.40]) * 0.72 * k[..., None] * 0.6		# dark traces below edges
	k = get('streak') * 0.55 * np.exp(-drop / 0.45) * noise(P * 1.1, 14) * (top < 90); c = c * (1 - 0.6 * k[..., None])
	k = get('damp') * np.exp(-np.maximum(z, 0) / (0.5 + 1.5 * noise(P * [0.5, 0.5, 0.1], 9))) * (0.55 + 0.45 * noise(P * 1.7, 10)); c = c * (1 - 0.6 * k[..., None]) + lin(62, 60, 44) * (0.3 * k)[..., None]
	k = get('moss') * np.clip(cloud(P * 0.45, 31) * 2.6 - 1.15 + 0.5 * (1 - ao), 0, 1) * np.clip(noise(P * 3.3, 33) * 1.6 - 0.1, 0, 1); c = c * (1 - 0.7 * k[..., None]) + lin(74, 76, 48) * (0.55 * k)[..., None]
	k = get('roof'); rows = noise(P * [2.2, 2.2, 5.0], 41); c = c * (1 + k * 0.3 * (rows - 0.5))[..., None]
	a = ao * (1 - 0.3 * np.exp(-np.maximum(z, 0) / 0.6) * (z > -0.2)); a = np.where(z < 0, np.maximum(a, 0.6), a); a = np.clip(a, 0.03, 1); dirt = np.clip(1 - a, 0, 1) * (get('damp') + get('roof') > 0); c = c * (1 - 0.25 * dirt)[..., None]
	return np.clip(c * a[..., None] ** 1.05, 0.0015, 1), have

def shade(V, N, which, far=6.0, rays=40):		# ambient occlusion for corners
	tree = BVHTree.FromPolygons([Vector(v) for v in V.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(V))]); k = np.arange(rays) + 0.5; a = k * 2.39996; ray = np.stack([np.cos(a) * np.sqrt(k / rays), np.sin(a) * np.sqrt(k / rays), np.sqrt(1 - k / rays)], 1); seen = {}; out = np.ones(V.shape[:2])
	for i in np.where(which)[0]:
		for j in range(3):
			n = N[i, j]; key = (*np.round(V[i, j] * 50).astype(int), *np.round(n * 3).astype(int))
			if key not in seen: x = unit(np.cross(n, [0.3, 0.9, 0.2])); w = ray @ np.stack([x, np.cross(n, x), n]); o = Vector(V[i, j] * 0.97 + V[i].mean(0) * 0.03 + n * 0.05); seen[key] = 1 - np.mean([(lambda t: 0 if t[0] is None else 1 - 0.8 * t[3] / far)(tree.ray_cast(o, Vector(q), far)) for q in w])
			out[i, j] = max(seen[key], 0.08) ** 1.1
	return out

# ---- broken forts

class Broken:
	"""Triangles of a fort after shots and fire. Those that are left keep their places in the picture; new ones get theirs in the patches."""
	def __init__(self, t): self.t = t; k = ~t.K; self.V = t.V.copy(); self.A = t.A.copy(); self.M = t.M.copy(); self.P = t.P.copy(); self.K = t.K.copy(); self.H = t.hidden.copy(); self.G = np.full(len(t.V), -1); self.fires = []; self.touched = []
	def keep(self, k): 
		for n in 'VAMPKHG': setattr(self, n, getattr(self, n)[k])
	def add(self, V, patch, part=None):
		n = len(V); part = self.P.max() + 1 if part is None else part; self.V = np.concatenate([self.V, V]); self.A = np.concatenate([self.A, np.full((n, 3, 2), np.nan)]); self.M = np.concatenate([self.M, np.full(n, NAMES.index('char' if patch == 1 else 'rubble'))]); self.P = np.concatenate([self.P, np.broadcast_to(part, (n,))]); self.K = np.concatenate([self.K, np.zeros(n, bool)]); self.H = np.concatenate([self.H, np.zeros(n, bool)]); self.G = np.concatenate([self.G, np.broadcast_to(patch, (n,))])
	def cut(self, center, R, seed, patch=0, detail=2, rough=0.55, only=None):		# takes away a rugged ball from every part it meets
		r = np.random.default_rng(seed); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1); center = np.asarray(center, float); R = np.asarray(R, float)
		if detail > 2: bmesh.ops.triangulate(bm, faces=bm.faces)
		for v in bm.verts: d = np.array(v.co); f = 1 + rough * 1.7 * (float(noise(d * 2.3 + seed, seed)) - 0.5) + rough * 1.3 * (float(noise(d * 5.5 + seed, seed + 5)) - 0.5) + rough * 0.5 * r.uniform(-0.5, 0.5); v.co = center + (d + r.normal(0, 0.05, 3)) * R * f
		cm = bpy.data.meshes.new('cutter'); bm.to_mesh(cm); bm.free(); cm.attributes.new('src', 'INT', 'FACE').data.foreach_set('value', np.full(len(cm.polygons), -1, np.int32)); cm.uv_layers.new(name='atlas'); co = add_object('cutter', cm); lo, hi = (lambda q: (q.min(0), q.max(0)))(np.array([v.co for v in cm.vertices])); self.touched.append((center, R))
		for p in np.unique(self.P):
			i = np.where(self.P == p)[0]; v = self.V[i]; q = v.reshape(-1, 3)
			if only is not None and p not in only or np.any(q.max(0) < lo) or np.any(q.min(0) > hi): continue
			if np.linalg.norm(np.ptp(q, 0)) < 4.0 and np.linalg.norm(((q.max(0) + q.min(0)) / 2 - center) / R) < 1.35: self.keep(self.P != p); continue		# small things fall down whole
			_, first, inv = np.unique(np.round(q * 1000).astype(np.int64), axis=0, return_index=True, return_inverse=True); inv = inv.ravel().reshape(-1, 3); ok = (inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2]); i = i[ok]; inv = inv[ok]
			me = bpy.data.meshes.new('part'); me.from_pydata(q[first].tolist(), [], inv.tolist()); me.attributes.new('src', 'INT', 'FACE').data.foreach_set('value', i.astype(np.int32)); me.uv_layers.new(name='atlas').data.foreach_set('uv', np.nan_to_num(self.A[i]).astype(np.float32).ravel()); o = add_object('part', me)
			md = o.modifiers.new('b', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co; md.use_hole_tolerant = True; e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); lt = e.loop_triangles; n = len(lt); vi = np.empty(n * 3, np.int32); li = np.empty(n * 3, np.int32); pi = np.empty(n, np.int32); lt.foreach_get('vertices', vi); lt.foreach_get('loops', li); lt.foreach_get('polygon_index', pi)
			vs = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', vs); vs = vs.reshape(-1, 3); us = np.empty(len(e.loops) * 2, np.float32); e.uv_layers['atlas'].data.foreach_get('uv', us); us = us.reshape(-1, 2); src = np.empty(len(e.polygons), np.int32); e.attributes['src'].data.foreach_get('value', src); src = src[pi]; nv = vs[vi].reshape(-1, 3, 3).astype(float); nu = us[li].reshape(-1, 3, 2).astype(float); size = np.linalg.norm(np.cross(nv[:, 1] - nv[:, 0], nv[:, 2] - nv[:, 0]), axis=1); area = (size > 1e-6) & self.stands(vi.reshape(-1, 3), nv, size, q[:, 2].min()); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
			if np.linalg.norm(np.ptp(q, 0)) < 4.0 and size[(src >= 0) & area].sum() < 0.9 * np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1).sum(): self.keep(self.P != p); continue
			old = (src >= 0) & area; new = (src < 0) & area; j = src[old]; keep = np.ones(len(self.P), bool); keep[np.where(self.P == p)[0]] = False; M, K, H, G = self.M[j], self.K[j], self.H[j], self.G[j]; wood = NAMES[np.bincount(self.M[i]).argmax()] in ('planks', 'logs', 'timber', 'timber_grey', 'thatch', 'thatch_dark', 'door'); self.keep(keep)
			for n_, a in ('V', nv[old]), ('A', np.where(np.isnan(nu[old]) | H[:, None, None], np.nan, nu[old])), ('M', M), ('P', np.full(len(j), p)), ('K', K), ('H', H), ('G', G): setattr(self, n_, np.concatenate([getattr(self, n_), a]))
			self.add(nv[new], 1 if wood else patch, p)
		bpy.data.objects.remove(co)
	def stands(self, tris, V, size, floor):		# which triangles of a broken part still hang together with its foot or are large
		if not len(tris): return np.zeros(0, bool)
		up = np.arange(tris.max() + 1)
		def root(i):
			while up[i] != i: up[i] = up[up[i]]; i = up[i]
			return i
		for a, b, c in tris: up[root(a)] = root(b); up[root(b)] = root(c)
		comp = np.array([root(a) for a in tris[:, 0]]); ok = np.zeros(len(tris), bool)
		for k in np.unique(comp): i = comp == k; ok[i] = V[i][..., 2].min() < floor + 0.3 and size[i].sum() > 0.04 * size.sum()
		return ok
	def stones(self, centers, seed, patch=0):		# rubble: center, spread, height of the heap, number, size
		r = np.random.default_rng(seed)
		for c, sp, high, n, size in centers:
			c = np.asarray(c, float); a = np.linspace(0, 2 * math.pi, 11)[:-1]; ring = lambda f, z: np.stack([c[0] + np.cos(a) * sp[0] * f * r.uniform(0.75, 1.2, 10), c[1] + np.sin(a) * sp[1] * f * r.uniform(0.75, 1.2, 10), c[2] + z * high * r.uniform(0.75, 1.25, 10)], 1); rows = [ring(1.15, 0) - UP * 1.2, ring(0.95, 0.12), ring(0.6, 0.55), ring(0.25, 0.95)]; T = []		# the heap
			for p, q in zip(rows, rows[1:]):
				for i in range(10): j = (i + 1) % 10; T += [[p[i], p[j], q[j]], [p[i], q[j], q[i]]]
			T += [[rows[-1][i], rows[-1][(i + 1) % 10], rows[-1].mean(0) + UP * 0.1] for i in range(10)]; self.add(np.array(T), patch)
			for i in range(int(n * 0.7)):		# single blocks on and around it
				s = size * r.uniform(0.35, 1.0) ** 1.4; d = np.clip(r.normal(0, 0.55, 2), -1.25, 1.25); at = c + np.array([d[0] * sp[0], d[1] * sp[1], 0]); f = np.linalg.norm(d); at[2] = c[2] + high * max(0, 1 - f) ** 1.1 + s * 0.12; b = np.array([(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float) * [1, 0.75, 0.6] * s / 2 * (1 + r.uniform(-0.28, 0.2, (8, 1))) + r.normal(0, 0.05, (8, 3)) * s; R = np.array(Matrix.Rotation(r.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(r.normal(0, 0.5), 3, 'X') @ Matrix.Rotation(r.normal(0, 0.5), 3, 'Y')); b = b @ R.T + at
				self.add(np.array([[b[k] for k in f] for f in ((0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7), (4, 5, 6), (4, 6, 7))]), patch)
	def pole(self, a, b, w=0.13):		# a burnt timber
		a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); s = unit(np.cross(d, [0.3, 0.5, 0.8])) * w; u = np.cross(d, s); q = [s, u, -s, -u]; self.add(np.array([t for i in range(4) for t in ([a + q[i], a + q[(i + 1) % 4], b + q[(i + 1) % 4] * 0.6], [a + q[i], b + q[(i + 1) % 4] * 0.6, b + q[i] * 0.6])]), 1)
	def crack(self, points, n, width, seed):		# a dark crooked line on a wall, with side branches
		r = np.random.default_rng(seed); p = np.asarray(points, float); n = unit(n)
		def line(p, width, m):
			s = np.linspace(0, 1, m); q = np.stack([np.interp(s, np.linspace(0, 1, len(p)), p[:, k]) for k in range(3)], 1); d = unit(p[-1] - p[0]); o = np.cross(n, d); L = np.linalg.norm(p[-1] - p[0]); w = np.cumsum(r.normal(0, 1, m)); w = w - w[0] - (w[-1] - w[0]) * s; q = q + o * (w * 0.045 * L ** 0.7 + r.uniform(-0.12, 0.12, m))[:, None] + n * 0.05 + d * (r.uniform(-0.3, 0.3, m) * L / m)[:, None]; w = width * (0.15 + np.linspace(1, 0.1, m)) * r.uniform(0.35, 1.3, m); w[-1] = 0.01; a, b = q + o * w[:, None] / 2, q - o * w[:, None] / 2; f = np.array([t for i in range(m - 1) for t in ([a[i], b[i], b[i + 1]], [a[i], b[i + 1], a[i + 1]])]); bad = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]) @ n < 0; f[bad] = f[bad][:, ::-1]; self.add(f, 1); return q, d, o, L
		q, d, o, L = line(p, width, 16)
		for i, sg in (5, 1), (9, -1): e = unit(d + o * sg * r.uniform(0.7, 1.4)) * L * r.uniform(0.2, 0.35); line(np.array([q[i] - n * 0.05, q[i] - n * 0.05 + e]), width * 0.55, 7)
	def finish(self, name, patch_uv, step=5.0):
		near = np.zeros(len(self.V), bool); mid = self.V.mean(1)
		for c, R in self.touched: near |= np.linalg.norm((mid - c) / (R + 2.0), axis=1) < 1.6
		lost = self.H & near & ~self.K; new = (self.G >= 0); bad = find_hidden(self.V, self.P, self.K, lost | new); gone = self.K | (self.H & ~lost) | bad; self.G[lost & (self.G < 0)] = 0; self.keep(~gone)
		N0 = normals(self.V, self.P, self.M)
		for _ in range(3):		# smaller triangles where soot is, so that it can fade
			L = np.linalg.norm(self.V - np.roll(self.V, -1, 1), axis=2); half = (self.V + np.roll(self.V, -1, 1)) / 2; f = np.zeros(L.shape, bool)
			for c, R, k in self.fires: f |= np.linalg.norm((half - c) / R, axis=2) < 2.1
			f &= (L > step) & (self.M != NAMES.index('logs'))[:, None]; go = np.where(f.any(1))[0]
			if not len(go): break
			out = {n: [] for n in 'VAMPKHG'}; NN = []
			for i in go:
				V, A, B = self.V[i], self.A[i], N0[i]; m = lambda x, k: (x[k] + x[(k + 1) % 3]) / 2; k = int(np.argmax(np.where(f[i], L[i], 0))); a, b, c = k, (k + 1) % 3, (k + 2) % 3
				for t in (0, 1): g = lambda x: np.array([x[a], m(x, k), x[c]]) if t == 0 else np.array([m(x, k), x[b], x[c]]); out['V'].append(g(V)); out['A'].append(g(A)); NN.append(unit(g(B))); [out[n].append(getattr(self, n)[i]) for n in 'MPKHG']
			keep = np.ones(len(self.V), bool); keep[go] = False; N0 = np.concatenate([N0[keep], NN]); self.keep(keep)
			for n in 'VAMPKHG': setattr(self, n, np.concatenate([getattr(self, n), np.array(out[n], getattr(self, n).dtype)]))
		for i in np.where(self.G >= 0)[0]:		# places in the patches, seen along the axis the face looks to
			v = self.V[i]; n = np.abs(np.cross(v[1] - v[0], v[2] - v[0])); k = int(np.argmax(n)); u = v[:, [j for j in range(3) if j != k]]; lo = u.min(0); ext = u.max(0) - lo; s = min(1, 6.6 / max(ext.max(), 1e-6)); off = np.mod(lo, 6.8) ; off = np.minimum(off, 6.8 - ext * s); q = 0.1 + np.maximum(off, 0) + (u - lo) * s; self.A[i] = patch_uv(self.G[i], q)
		soot = np.zeros((len(self.V), 3))
		for c, R, k in self.fires: d = (self.V - c) / R; d[..., 2] = np.where(d[..., 2] > 0, d[..., 2] * 0.62, d[..., 2] * 1.3); e = np.linalg.norm(d, axis=2) * (0.75 + 0.5 * noise(self.V * 0.6, 3)); soot = 1 - (1 - soot) * (1 - k * np.clip(1.35 - e, 0, 1) ** 0.8)
		self.tint = 1 - soot[..., None] * (1 - np.array([0.13, 0.12, 0.115])); self.tint *= shade(self.V, N0, self.G >= 0)[..., None]		# the new parts have no occlusion in the picture
		self.name = name; self.N = N0; self.hidden = np.zeros(len(self.V), bool); assert not np.isnan(self.A).any(), np.isnan(self.A).any((1, 2)).sum(); return self

def turned(*p): return np.array([-p[0], -p[1], p[2]], float)		# from the way it is seen to the model

def tower_broken(t, uv):
	b = Broken(t); P = turned
	b.cut(P(-17.6, -17.4, 21.6), (7.4, 6.6, 6.2), 3, detail=3); b.cut(P(-19.0, -18.6, 16.2), (4.6, 4.0, 3.8), 9, detail=3); b.cut(P(5.0, -17.0, 18.8), (4.6, 2.6, 2.6), 5); b.cut(P(18.6, 4.0, 8.2), (4.2, 5.2, 4.6), 7, detail=3); b.cut(P(17.0, 1.0, 18.6), (2.8, 6.5, 3.2), 12, detail=3); b.cut(P(13.0, 17.5, 20.5), (5.0, 3.8, 3.2), 15); b.cut(P(-18.8, 6.0, 6.0), (2.6, 3.2, 2.9), 17); b.cut(P(-4.0, 17.2, 17.8), (4.5, 2.4, 2.4), 19); b.cut(P(-8.6, -18.6, 9.2), (1.9, 2.0, 1.8), 23); b.cut(P(6.0, 18.6, 7.0), (2.4, 2.4, 2.2), 29)
	b.stones([(P(-18.5, -20.5, 0), (5.5, 4.0), 3.0, 34, 1.7), (P(22.0, 4.0, 0), (3.6, 6.5), 3.4, 36, 1.7), (P(-21.0, 6.0, 0), (2.6, 4.0), 1.6, 14, 1.3), (P(6.0, -21.5, 0), (4.0, 2.0), 1.2, 14, 1.3), (P(9.0, 21.0, 0), (5.5, 2.6), 1.8, 18, 1.4)], 4)
	at = lambda u, z: (u, -(20.0 - z * 3.6 / 11.6), z); b.crack([P(*at(-6, 10.8)), P(*at(-8.5, 7.5)), P(*at(-7.6, 4.6))], P(0, -1, 0.31), 0.3, 1); b.crack([P(*at(3.2, 8.6)), P(*at(6.5, 9.6)), P(*at(11.5, 9.0))], P(0, -1, 0.31), 0.3, 2); b.crack([P(-2.5, -16.9, 17.2), P(-3.2, -16.9, 14.6), P(-1.8, -16.9, 12.4)], P(0, -1, 0), 0.3, 3)
	sd = lambda s, u, z: (s * (20.0 - z * 3.6 / 11.6), u, z); b.crack([P(*sd(1, 9, 9)), P(*sd(1, 12, 6.5)), P(*sd(1, 13.5, 2.5))], P(1, 0, 0.31), 0.3, 5); b.crack([P(*sd(-1, -4, 10)), P(*sd(-1, -1, 7)), P(*sd(-1, 3, 6.5))], P(-1, 0, 0.31), 0.3, 6); b.crack([P(*sd(1, -9, 10.5)), P(*sd(1, -6, 8.4)), P(*sd(1, -2, 8))], P(1, 0, 0.31), 0.3, 8)
	b.fires = [(P(-14, -16, 19), np.array([7.0, 6, 6]), 0.8), (P(18, 3, 11), np.array([6.0, 7, 8]), 0.85), (P(5, -17, 18), np.array([5.0, 4, 4]), 0.7), (P(-19, 6, 7), np.array([4.0, 4.5, 6]), 0.7), (P(13, 17, 19), np.array([5.5, 5, 4]), 0.7)]; return b.finish('fort_tower_damaged', uv)

def stone_broken(t, uv):
	b = Broken(t); P = turned
	b.cut(P(20.5, -19.5, 17.5), (8.2, 7.4, 5.0), 4, detail=3); b.cut(P(24.0, -23.0, 11.5), (3.6, 3.6, 4.6), 6, detail=3); b.cut(P(-2.0, -19.6, 11.8), (6.5, 3.4, 5.2), 8, detail=3); b.cut(P(-19.5, -21.5, 17.6), (4.4, 4.6, 2.6), 10); b.cut(P(-19.6, 1.5, 12.6), (4.2, 7.6, 5.8), 12, detail=3); b.cut(P(-24.6, -18.2, 6.0), (2.4, 2.6, 2.4), 14); b.cut(P(20.0, 20.5, 18.0), (5.4, 6.6, 3.0), 16, detail=3); b.cut(P(20.0, 4.0, 12.0), (3.2, 4.4, 3.2), 18); b.cut(P(4.0, 19.6, 11.8), (5.0, 3.2, 3.4), 20); b.cut(P(-16.5, 24.6, 13.4), (3.0, 2.6, 3.6), 22)
	b.stones([(P(24.5, -25.0, 0), (5.5, 4.0), 3.2, 36, 1.8), (P(-2.0, -22.0, 0), (7.0, 3.0), 2.6, 34, 1.7), (P(-22.5, 1.5, 0), (3.0, 6.5), 2.6, 28, 1.6), (P(-26.0, -18, 0), (2.0, 3.0), 1.2, 10, 1.2), (P(22.5, 4.0, 0), (2.4, 4.5), 1.6, 14, 1.4), (P(4.0, 22.5, 0), (5.0, 2.4), 1.5, 14, 1.4), (P(0.0, -15.0, 0), (6.0, 2.5), 1.6, 10, 1.5)], 6)
	w = lambda u, z: (u, -(18.2 + 7.9 - z * 1.4 / 13.4), z); b.crack([P(*w(-15.5, 13)), P(*w(-17.6, 9)), P(*w(-16.2, 5))], P(0, -1, 0.1), 0.3, 1); b.crack([P(*w(15, 12)), P(*w(17.0, 8.5)), P(*w(15.4, 4.5))], P(0, -1, 0.1), 0.3, 2); v = lambda s, u, z: (s * (18.2 + 7.9 - z * 1.4 / 13.4), u, z); b.crack([P(*v(1, -17, 12)), P(*v(1, -15, 8)), P(*v(1, -16.5, 3))], P(1, 0, 0.1), 0.3, 3); b.crack([P(*v(-1, 16, 12.6)), P(*v(-1, 18, 9)), P(*v(-1, 17, 5))], P(-1, 0, 0.1), 0.3, 4)
	for a, c in ((14.5, -14, 16.2), (22.0, -20.5, 18.6)), ((16.0, -24.5, 15.8), (19.0, -17.5, 18.2)), ((25.0, -14.0, 16.0), (20.0, -18.0, 18.4)), ((16, 24, 16.2), (20.6, 19.0, 18.6)): b.pole(P(*a), P(*c), 0.16)
	b.fires = [(P(20, -20, 15), np.array([8.0, 8, 7]), 0.85), (P(-2, -20, 9), np.array([7.0, 5, 6]), 0.75), (P(-20, 1.5, 9), np.array([5.0, 7, 6]), 0.75), (P(20, 20.5, 17), np.array([7.0, 7, 4]), 0.75), (P(-19, -22, 17), np.array([5.0, 5, 4]), 0.6), (P(4, 20, 11), np.array([5.0, 4, 4]), 0.6)]; return b.finish('fort_stone_damaged', uv)

def wood_broken(t, uv):
	b = Broken(t); P = turned; r = np.random.default_rng(3); drop = np.zeros(len(b.V), bool)
	holes = {0: [(3.0, 5.5, 1.6), (-13.5, 2.2, 4.4)], 1: [(-6.0, 4.0, 2.2), (9.0, 3.0, 4.2)], 2: [(5.0, 4.6, 1.8), (-12.0, 2.5, 4.0)], 3: [(-2.0, 6.5, 1.3), (12.0, 2.4, 4.0)]}; W = 19.0; n0 = len(b.V); P0 = b.P.copy()
	for p, (k, u, R) in t.meta.items():		# logs that are shot or burnt down to a stump
		h = 9.0
		for c, w, low in holes[k]:
			d = abs(u - c) / w
			if d < 1: h = min(h, low + (7.2 - low) * d ** 2.2 + r.normal(0, 0.55))
		if h > 6.9: continue
		h = max(h, 0.25); i = np.where(P0 == p)[0]; v = b.V[i]; z = v[..., 2]; gone = (z >= h).all(1); tip = v[..., 2].max(); axis = v[z > tip - 0.05].mean(0); drop[i[gone]] = True
		for j in i[~gone]:
			v = b.V[j]; m = v[:, 2] > h
			if not m.any() or np.isnan(b.A[j]).any(): continue
			e = np.stack([v[1] - v[0], v[2] - v[0]], 1); a = b.A[j]; g = np.stack([a[1] - a[0], a[2] - a[0]], 1); new = v.copy()
			for q in np.where(m)[0]:
				low = v[~m]; k0 = low[np.argmin(np.linalg.norm((low - v[q])[:, :2], axis=1))]; f = (h + 0.35 * math.sin(37.7 * v[q][0] + 61.1 * v[q][1]) - k0[2]) / max(v[q][2] - k0[2], 1e-3); new[q] = k0 + (v[q] - k0) * min(max(f, 0.02), 1)
			w = np.linalg.lstsq(e, (new - v[0]).T, rcond=None)[0]; b.V[j] = new; b.A[j] = (a[0][:, None] + g @ w).T
		c = b.V[i[~gone]].reshape(-1, 3); c = c[c[:, 2] > h - 0.5]
		if len(c) > 3:
			o = c.mean(0); order = np.argsort(np.arctan2(c[:, 1] - o[1], c[:, 0] - o[0])); c = c[order]; o = o + UP * r.uniform(-0.15, 0.4); b.add(np.array([[c[q], c[(q + 1) % len(c)], o] for q in range(len(c))]), 1, p)
	drop = np.concatenate([drop, np.zeros(len(b.V) - len(drop), bool)]); b.keep(~drop); logs = set(t.meta); other = [p for p in np.unique(b.P) if p not in logs and p > t.spare]
	def turn(k, v): c, s = (1, 0, -1, 0)[k], (0, 1, 0, -1)[k]; return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]])
	for k, hs in holes.items():		# beams, walk and guns there
		for c, w, low in hs:
			if w > 3.5: b.cut(P(*(turn(k, X) * c + turn(k, -Y) * (W - 0.4) + UP * (low + 3.4))), np.abs(turn(k, X)) * w * 0.8 + np.abs(turn(k, Y)) * 2.8 + UP * 3.2, 30 + k, 1, only=other)
	A, B = np.array([-12.3, -12.3, 0]), np.array([12.3, 12.3, 0]); b.cut(P(-12.0, -12.6, 13.2), (6.4, 6.4, 4.5), 41, 1, 3, 0.35); b.cut(P(15.0, 14.2, 12.2), (3.6, 4.2, 3.4), 43, 1, 3); b.touched.append((P(*A), np.array([6.0, 6, 12])))
	for i in range(7): a = i * 0.9 + 0.3; o = np.array([math.cos(a), math.sin(a), 0]); b.pole(P(*(A + o * 4.4 + UP * 9.2)), P(*(A + o * r.uniform(0.6, 2.2) + UP * r.uniform(10.4, 12.4))), 0.13)
	for i in range(26):		# charred logs that lie at the gaps
		k, (c, w, low) = [(k, h) for k in range(4) for h in holes[k]][r.integers(8)]; o = turn(k, X) * (c + r.normal(0, w * 0.6)) + turn(k, -Y) * (W + r.uniform(-2.5, 2.6)); d = unit(np.array([r.normal(), r.normal(), r.uniform(-0.05, 0.25)])); L = r.uniform(1.5, 4.5); b.pole(P(*(o + UP * 0.2)), P(*(o + d * L + UP * 0.25)), 0.24)
	b.stones([(P(*(turn(k, X) * c + turn(k, -Y) * (W + 0.3))), ((w, 1.8) if k % 2 == 0 else (1.8, w)), 0.8, 7, 0.9) for k, hs in holes.items() for c, w, low in hs if w > 3.5], 8, 1)
	b.fires = [(P(*(turn(k, X) * c + turn(k, -Y) * W + UP * (low + 1.5))), np.abs(turn(k, X)) * w * 1.05 + np.abs(turn(k, Y)) * 4 + UP * 4.6, 0.9) for k, hs in holes.items() for c, w, low in hs] + [(P(*(A + UP * 10)), np.array([5.0, 5, 5]), 0.95), (P(*(B + [2, 2, 11])), np.array([4.5, 4.5, 4]), 0.85)]; return b.finish('fort_wood_damaged', uv, 4.0)

# ---- files

def glb(path, things, color, normal, rough=0.92):		# the pictures stay beside the file
	data = bytearray(); views = []; acc = []; meshes = []; nodes = []
	def put(a, target, kind, comp, minmax=False, norm=False):
		while len(data) % 4: data.append(0)
		views.append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes, target=target)); data.extend(a.tobytes()); d = dict(bufferView=len(views) - 1, componentType=comp, count=len(a), type=kind)
		if minmax: d.update(min=[float(v) for v in a.min(0)], max=[float(v) for v in a.max(0)])
		if norm: d['normalized'] = True
		acc.append(d); return len(acc) - 1
	for t in things:
		k = ~t.hidden; y = lambda v: v[..., [0, 2, 1]] * [1, 1, -1]; V = y(t.V[k]).reshape(-1, 3); N = y(t.N[k]).reshape(-1, 3); A = t.A[k].reshape(-1, 2) * [1, -1] + [0, 1]; C = (t.tint[k] if hasattr(t, 'tint') else np.ones((k.sum(), 3, 3))).reshape(-1, 3); C = np.concatenate([np.clip(C * 255 + 0.5, 0, 255), np.full((len(C), 1), 255)], 1).astype(np.uint8)
		row = np.concatenate([np.round(V * 2000), np.round(N * 500), np.round(A * 65536), C], 1).astype(np.int64); _, first, inv = np.unique(row, axis=0, return_index=True, return_inverse=True); I = inv.ravel().reshape(-1, 3); I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])].ravel()
		at = dict(POSITION=put(V[first].astype(np.float32), 34962, 'VEC3', 5126, True), NORMAL=put(unit(N[first]).astype(np.float32), 34962, 'VEC3', 5126), TEXCOORD_0=put(A[first].astype(np.float32), 34962, 'VEC2', 5126), COLOR_0=put(C[first], 34962, 'VEC4', 5121, norm=True)); ix = put(I.astype(np.uint32), 34963, 'SCALAR', 5125)
		nodes.append(dict(name=t.name, mesh=len(meshes))); meshes.append(dict(name=t.name, primitives=[dict(attributes=at, indices=ix, material=0)])); print(f'{t.name}: {len(I) // 3} triangles, {len(first)} corners, from {V.min(0).round(1)} to {V.max(0).round(1)}')
	tex = lambda i: dict(sampler=0, extensions=dict(EXT_texture_webp=dict(source=i)))
	j = dict(asset=dict(version='2.0', generator='art/land.py'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(data))], extensionsUsed=['EXT_texture_webp'], extensionsRequired=['EXT_texture_webp'], samplers=[dict(magFilter=9729, minFilter=9987)], images=[dict(uri=color, mimeType='image/webp'), dict(uri=normal, mimeType='image/webp')], textures=[tex(0), tex(1)], materials=[dict(name='land', pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0, roughnessFactor=rough), normalTexture=dict(index=1))])
	J = json.dumps(j).encode(); J += b' ' * (-len(J) % 4); data += b'\0' * (-len(data) % 4); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(J) + len(data)) + struct.pack('<II', len(J), 0x4E4F534A) + J + struct.pack('<II', len(data), 0x004E4942) + data)

def buildings():
	things = [f() for f in (house_0, house_1, house_2, house_3, house_4, house_5, house_6, fort_wood, fort_tower, fort_stone, patches)]
	for t in things: print(t.name, (~t.hidden).sum(), 'of', len(t.V), 'triangles', flush=True)
	pack(things); p = things[-1]; corner = [(p.A[p.M == NAMES.index(m)].reshape(-1, 2), p.V[p.M == NAMES.index(m)].reshape(-1, 3)) for m in ('rubble', 'char')]; maps = []
	for a, v in corner: q = np.stack([-v[:, 0] - (-v[:, 0]).min(), -v[:, 1] - (-v[:, 1]).min(), np.ones(len(v))], 1); maps.append(np.linalg.lstsq(q, a, rcond=None)[0])
	uv = lambda k, q: np.concatenate([q, np.ones((len(q), 1))], 1) @ maps[k]
	if not os.environ.get('SHAPES'):
		r = bake(things)
		c, have = weather(r); n = r['normal'] * 2 - 1; n = np.where(have[..., None], n, [0, 0, 1]); n = unit(spread(n, have)); save(srgb(spread(c, have)), os.path.join(OUT, 'buildings_color.webp'), 94); save(n / 2 + 0.5, os.path.join(OUT, 'buildings_normal.webp'), 100)
	else: [setattr(t, 'N', normals(t.V, t.P, t.M)) for t in things]
	by = {t.name: t for t in things}; broken = [f(by[k], uv) for k, f in (('fort_wood', wood_broken), ('fort_tower', tower_broken), ('fort_stone', stone_broken))]
	glb(os.path.join(OUT, 'buildings.glb'), things[:-1] + broken, 'buildings_color.webp', 'buildings_normal.webp')

# ---- rocks

# model, part of it, turned by, width, depth and height above the ground, mean colour, layers: way they are stacked, thickness, depth of the joints; share of ochre
ROCKS = {
	2: ('rock_moss_set_01', 'rock_moss_set_01_rock04', (0, 0, 120), (14.0, 10.4, 9.4), (116, 110, 101), (0.25, 0.1, 0.96), 1.2, 0.18, 0.14),
	3: ('namaqualand_boulder_06', None, (0, 0, 78), (16.0, 10.5, 9.4), (118, 106, 90), (-0.35, 0.2, 0.9), 1.7, 0.2, 0.34),
	4: ('namaqualand_boulder_04', None, (0, 0, 185), (12.0, 10.5, 8.2), (114, 105, 92), (0.55, 0.2, 0.8), 1.4, 0.2, 0.28),
	5: ('rock_moss_set_01', 'rock_moss_set_01_rock05', (0, 0, 20), (16.0, 9.5, 6.8), (110, 101, 89), (0.12, -0.25, 0.95), 1.1, 0.2, 0.24),
	6: ('namaqualand_boulder_05', None, (0, 6, 0), (18.0, 9.5, 6.6), (140, 129, 109), (0.18, 0.2, 0.96), 0.62, 0.2, 0.36),
	7: ('namaqualand_boulder_06', None, (90, 0, 10), (10.0, 8.4, 13.0), (119, 114, 105), (0.08, -0.06, 0.99), 0.72, 0.24, 0.12),
	8: ('namaqualand_boulder_03', None, (0, 13, -62), (17.5, 11.5, 11.0), (106, 100, 90), (0.8, 0.1, 0.6), 0.85, 0.3, 0.2)}
# the groups: rock, place, turned by, size. Seen from the front as in the pictures of the original
GROUPS = {
	0: [(6, (-9.6, 0.5, -0.4), 8, 0.56), (5, (-6.0, 3.4, 0.0), 200, 0.72), (3, (1.0, 1.2, -0.6), 25, 0.62), (4, (5.6, -2.8, -1.0), 120, 0.55), (8, (9.0, 1.4, -0.2), 10, 0.62), (6, (-3.4, -3.4, -1.4), 170, 0.42)],
	1: [(6, (-15.0, 0.0, -0.6), 15, 0.62), (7, (-6.4, 3.4, -0.4), 40, 0.92), (2, (-5.8, -3.2, -0.6), 5, 0.62), (3, (0.4, 2.8, 0.0), 150, 0.86), (8, (7.6, 3.6, 0.4), 5, 1.02), (4, (14.2, 0.4, -0.5), 65, 0.86), (5, (3.6, -4.2, -1.2), 185, 0.62), (2, (-10.2, 4.6, -1.0), 210, 0.7)]}
SUNK = 2.6

class Piece:
	def __init__(self, name, V, N, A, tint=None): self.name, self.V, self.N, self.A = name, V, N, A; self.hidden = np.zeros(len(V), bool); self.tint = np.ones((*V.shape[:2], 3)) if tint is None else tint

def triangles(me):		# corners, normals and places in the picture
	me.calc_loop_triangles(); n = len(me.loop_triangles); li = np.empty(n * 3, np.int32); vi = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get('loops', li); me.loop_triangles.foreach_get('vertices', vi); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); c = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', c); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['atlas'].data.foreach_get('uv', u)
	return v.reshape(-1, 3)[vi].reshape(-1, 3, 3).astype(float), c.reshape(-1, 3)[li].reshape(-1, 3, 3).astype(float), u.reshape(-1, 2)[li].reshape(-1, 3, 2).astype(float)

def rocks():
	use_metal(1); s = bpy.context.scene; high = []; low = []; ends = []; target = image('target')
	for k, (model, part, turn, size, colour, way, thick, deep, ochre) in ROCKS.items():
		old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(PH, model, model + '.gltf')); new = [o for o in bpy.data.objects if o not in old]; o = next(o for o in new if o.type == 'MESH' and (part is None or o.name.startswith(part))); me = o.data.copy(); me.transform(o.matrix_world); mat = o.data.materials[0].copy(); [bpy.data.objects.remove(q) for q in new]
		me.transform(Matrix.Rotation(math.radians(turn[2]), 4, 'Z') @ Matrix.Rotation(math.radians(turn[1]), 4, 'Y') @ Matrix.Rotation(math.radians(turn[0]), 4, 'X')); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
		if len(bm.faces) < 30000: bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True)
		bm.to_mesh(me); bm.free(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(float); lo, hi = v.min(0), v.max(0); full = np.array([size[0], size[1], size[2] + SUNK]); v = (v - (lo + hi) / 2) / (hi - lo) * full + [0, 0, size[2] - full[2] / 2]
		me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update(); n = np.empty(len(v) * 3, np.float32); me.vertex_normals.foreach_get('vector', n); n = n.reshape(-1, 3); way = unit(way); q = v + 0.9 * (np.stack([noise(v * 0.23, k * 3 + i) for i in range(3)], 1) - 0.5) * 2; h = (q @ way) / thick; h = h + 0.35 * np.sin(h * 1.7 + k); f = h - np.floor(h); layer = noise(np.stack([np.floor(h) * 5.1, 0 * h, 0 * h + k], 1), 61); side = 1 - np.abs(n @ way) ** 2		# layers: each sticks out by its own measure, joints between them
		joint = np.exp(-(np.minimum(f, 1 - f) / 0.11) ** 2) * np.clip(noise(v * 0.5, 63) * 2 - 0.4, 0, 1); move = deep * side * (1.6 * (layer - 0.5) - 1.3 * joint) + 0.16 * (cloud(v * 0.9, 65) - 0.5) + 0.07 * (cloud(v * 3.1, 66) - 0.5); v = v + n * move[:, None]; me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.update()
		vein = np.clip(cloud(np.stack([q @ way * 1.3, v[:, 0] * 0.16, v[:, 1] * 0.16], 1), 71) * 3.2 - 2.0 + ochre * 2.0, 0, 1) * np.clip(noise(v * 0.7, 72) * 1.8 - 0.3, 0, 1); grey = (0.68 + 0.64 * layer * side + 0.32 * (1 - side)) * (0.8 + 0.4 * cloud(v * 0.35, 73)) * (1 - 0.5 * joint * side); top = np.clip(n[:, 2], 0, 1) * noise(v * 1.7, 74)
		t = grey[:, None] * ((1 - 0.6 * vein[:, None]) + 0.6 * vein[:, None] * np.array([1.5, 1.0, 0.52])) * (1 + 0.28 * top[:, None]); me.attributes.new('tone', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', t.astype(np.float32).ravel())
		at = Vector((k * 60, 0, 0)); o = add_object(f'high_{k}', me); me.materials.clear(); me.materials.append(mat); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); o.location = at; high.append(o)
		T = mat.node_tree; N = T.nodes; L = T.links; bs = next(q for q in N if q.type == 'BSDF_PRINCIPLED'); im = bs.inputs[0].links[0].from_socket; tex = im.node; img = next(q.image for q in N if q.type == 'TEX_IMAGE' and ('diff' in q.image.name.lower() or q == tex)); a = np.empty(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(-1, 4)[::97, :3]; a = a[a.sum(1) > 0.06]; mu = np.where(a < 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).mean(0); sat = 0.42
		hs = N.new('ShaderNodeHueSaturation'); hs.inputs[1].default_value = sat; L.new(im, hs.inputs[4]); mu = mu * sat + mu.max() * (1 - sat); vm = N.new('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY'; L.new(hs.outputs[0], vm.inputs[0]); vm.inputs[1].default_value = lin(*colour) / mu; ta = N.new('ShaderNodeAttribute'); ta.attribute_name = 'tone'; vn = N.new('ShaderNodeVectorMath'); vn.operation = 'MULTIPLY'; L.new(vm.outputs[0], vn.inputs[0]); L.new(ta.outputs['Vector'], vn.inputs[1])
		em = N.new('ShaderNodeEmission'); L.new(vn.outputs[0], em.inputs[0]); df = N.new('ShaderNodeBsdfDiffuse')
		if bs.inputs['Normal'].links: L.new(bs.inputs['Normal'].links[0].from_socket, df.inputs['Normal'])
		out = next(q for q in N if q.type == 'OUTPUT_MATERIAL'); ends.append(lambda w, L=L, em=em, df=df, out=out: L.new((em if w == 'albedo' else df).outputs[0], out.inputs[0]))
		lm = me.copy(); l = add_object(f'low_{k}', lm); l.location = at; [lm.uv_layers.remove(u) for u in list(lm.uv_layers)]; lm.materials.clear(); bpy.context.view_layer.objects.active = l; md = l.modifiers.new('d', 'DECIMATE'); md.ratio = 1500 / len(lm.polygons); bpy.ops.object.modifier_apply(modifier='d'); low.append(l); print('rock', k, len(me.polygons), 'to', len(lm.polygons), flush=True)
	bpy.ops.object.select_all(action='DESELECT'); lens = [len(l.data.polygons) for l in low]; [l.select_set(True) for l in low]; bpy.context.view_layer.objects.active = low[0]; bpy.ops.object.join(); J = low[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
	bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); J.data.uv_layers.new(name='atlas') if 'atlas' not in J.data.uv_layers else None; bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0, area_weight=0.6); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=0.0016, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
	m = bpy.data.materials.new('low'); m.use_nodes = True; ti = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = ti; J.data.materials.clear(); J.data.materials.append(m); J.data.polygons.foreach_set('material_index', np.zeros(len(J.data.polygons), np.int32)); J.data.polygons.foreach_set('use_smooth', np.ones(len(J.data.polygons), bool)); J.data.update()
	b = s.render.bake; b.use_selected_to_active = True; b.cage_extrusion = 0.5; b.max_ray_distance = 1.4; b.margin_type = 'EXTEND'; b.margin = 6; w = bpy.data.worlds.new('w'); s.world = w; w.light_settings.distance = 4.0; bpy.ops.object.select_all(action='DESELECT'); [h.select_set(True) for h in high]; J.select_set(True); bpy.context.view_layer.objects.active = J; res = {}
	for name, kind, samples in ('albedo', 'EMIT', 16), ('normal', 'NORMAL', 16), ('ao', 'AO', 128):
		im = image(name); ti.image = im; [e(name) for e in ends]; s.cycles.samples = samples; bpy.ops.object.bake(type=kind); res[name] = pixels(im).copy()
	have = np.abs(res['normal']).sum(-1) > 0; c = res['albedo'] * np.clip(res['ao'], 0.04, 1) ** 1.1; n = np.where(have[..., None], res['normal'] * 2 - 1, [0, 0, 1]); save(srgb(spread(np.clip(c, 0, 1), have)), os.path.join(OUT, 'rocks_color.webp'), 94); save(unit(spread(n, have)) / 2 + 0.5, os.path.join(OUT, 'rocks_normal.webp'), 100)
	V, N, A = triangles(J.data); at = np.round(V[:, 0, 0] / 60).astype(int); at = np.round(V.mean(1)[:, 0] / 60).astype(int); things = {}; flip = lambda v: v * [-1, -1, 1]; small = {}
	for k in ROCKS:
		i = at == k; v = V[i] - [k * 60, 0, 0]; things[k] = Piece(f'rock_{k}', flip(v), flip(N[i]), A[i]); g = v.reshape(-1, 3); a = A[i].reshape(-1, 2); _, first, inv = np.unique(np.round(g * 2000).astype(np.int64), axis=0, return_index=True, return_inverse=True)
		lm = bpy.data.meshes.new('lod'); lm.from_pydata(g[first].tolist(), [], inv.ravel().reshape(-1, 3).tolist()); lm.uv_layers.new(name='atlas').data.foreach_set('uv', a.astype(np.float32).ravel()); lm.polygons.foreach_set('use_smooth', np.ones(len(lm.polygons), bool)); l = add_object('lod', lm); md = l.modifiers.new('d', 'DECIMATE'); md.ratio = 420 / len(lm.polygons); md.delimit = {'UV'}; small[k] = triangles(l.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()); bpy.data.objects.remove(l)
	for k, parts in GROUPS.items():
		G = []
		for q, place, turn, size in parts: R = np.array(Matrix.Rotation(math.radians(turn), 3, 'Z')); v, n, a = small[q]; G.append((v * size @ R.T + place, n @ R.T, a))
		v, n, a = (np.concatenate(x) for x in zip(*G)); keep = v[..., 2].max(1) > -SUNK; v, n, a = v[keep], n[keep], a[keep]; o = shade(v, unit(n), np.ones(len(v), bool), 5.0); things[k] = Piece(f'rock_{k}', flip(v), flip(n), a, np.repeat(np.clip(o * 1.25, 0, 1)[..., None], 3, 2))
	glb(os.path.join(OUT, 'rocks.glb'), [things[k] for k in sorted(things)], 'rocks_color.webp', 'rocks_normal.webp')

if __name__ == '__main__':
	bpy.ops.wm.read_factory_settings(use_empty=True); os.makedirs(OUT, exist_ok=True)
	if 'buildings' in what: buildings()
	if 'rocks' in what: rocks()
