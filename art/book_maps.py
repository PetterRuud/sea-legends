# The two maps on the first pages of the book for "New graphics", the West Indies and Europe, as an engraving and in colours; and the flags, ships and smoke that move on them.
#   uv run --with numpy,pillow,opencv-python-headless python art/book_maps.py <folder with ne_50m_land.geojson of naturalearthdata.com, public domain>
# writes game/data/book/map_0.webp (west) and map_1.webp (east), map_ink.webp (both side by side, white where there is ink) and marks.webp (see the end).
# Everything else is drawn here. The places of the flags are in game/src/book_map.gd.
import json, os, sys
import cv2
import numpy as np
from book import OUT, bez, save, spiral

W, H = 1340, 1154; Q = 3  # pixels of a map; it is drawn so many times larger
AREA = ((-103.5, -47.5), (-24.0, 38.0)); MIDDLE = (20.5, 45.5); ROSE = ((.80, .17), (.17, .14))
TOWNS = ((-3.7, 40.4, (.93, .80, .16)), (-.2, 51.6, (.60, .16, .70)), (4.9, 52.5, (.16, .55, .20)), (2.3, 48.8, (.22, .34, .86)))  # a coloured ball for each of the four countries

def project(which, p):
	a, b = AREA[which]; k = W / (b - a); m = lambda l: np.degrees(np.log(np.tan(np.pi / 4 + np.radians(l) / 2))); p = np.asarray(p, float).reshape(-1, 2); return np.stack([(p[:, 0] - a) * k, H * .5 - (m(p[:, 1]) - m(MIDDLE[which])) * k], 1)

def land(files, which):
	a = np.zeros((H * Q, W * Q), np.uint8); at = lambda r: np.round(project(which, r) * Q).astype(np.int32)
	for f in json.load(open(os.path.join(files, 'ne_50m_land.geojson')))['features']:
		g = f['geometry']
		for poly in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
			r = np.array(poly[0], float)[:, :2]; r = r[np.abs(r[:, 1]) < 80]
			if len(r) < 3 or r[:, 0].max() < AREA[which][0] or r[:, 0].min() > AREA[which][1]: continue
			cv2.fillPoly(a, [at(r)], 255); [cv2.fillPoly(a, [at(hole)], 0) for hole in poly[1:]]
	n, lab, st, _ = cv2.connectedComponentsWithStats(a); keep = st[:, cv2.CC_STAT_AREA] >= 160; keep[0] = False; return (keep[lab] * 255).astype(np.uint8)

class Ink:
	def __init__(self, w=W, h=H): self.a = np.zeros((h * Q, w * Q), np.uint8)
	def at(self, p): return [np.round(np.asarray(p, float) * Q * 16).astype(np.int32)]
	def line(self, p, w): cv2.polylines(self.a, self.at(p), False, 255, max(1, round(w * Q)), cv2.LINE_AA, 4)
	def fill(self, p, v=255): cv2.fillPoly(self.a, self.at(p), v, cv2.LINE_AA, 4)
	def shape(self, p, w=1.2, shade=0, gap=3.2, way=(.35, 1)):
		"""An outline with nothing behind it, and strokes on the part (0-1) that is in the shade, at the right."""
		p = np.asarray(p, float); self.fill(p, 0)
		if shade:
			m = np.zeros_like(self.a); cv2.fillPoly(m, self.at(p), 255, cv2.LINE_AA, 4); yy, xx = np.nonzero(m); x0, x1 = xx.min(), xx.max(); d = np.array(way) / np.hypot(*way); t = Ink(self.a.shape[1] // Q, self.a.shape[0] // Q); lo, hi = p.min(0), p.max(0); r = np.hypot(*(hi - lo))
			for k in np.arange(-r, r, gap): c = (lo + hi) / 2 + np.array([-d[1], d[0]]) * k; t.line([c - d * r, c + d * r], .7)
			X = np.arange(self.a.shape[1])[None]; self.a = np.maximum(self.a, np.where((m > 0) & (X > x1 - (x1 - x0) * shade), t.a, 0))
		self.line(np.concatenate([p, p[:1]]), w)

def ring(c, r, n=60, squeeze=1.0): t = np.linspace(0, 2 * np.pi, n); return np.stack([c[0] + r * np.sin(t), c[1] - r * squeeze * np.cos(t)], 1)

def rose(i, c, r):
	c = np.array(c, float)
	for rad in (1, .93, .42): i.line(ring(c, r * rad, 90), 1.3 if rad == 1 else .8)
	for k in range(32): d = np.array([np.sin(k * np.pi / 16), -np.cos(k * np.pi / 16)]); i.line([c + d * r * .93, c + d * r], .8)
	for k in [*range(1, 16, 2), *range(2, 16, 4), *range(0, 16, 4)]:
		t = k * np.pi / 8; l = 1.28 if k % 4 == 0 else .9 if k % 2 == 0 else .6; tip = c + r * l * np.array([np.sin(t), -np.cos(t)])
		for s in (1, -1): side = c + r * .15 * np.array([np.sin(t + s * np.pi / 8), -np.cos(t + s * np.pi / 8)]) * (1.6 if k % 4 == 0 else 1.2); i.fill([c, tip, side], 0 if s > 0 else 255); i.line([c, tip, side, c], .9)

# ---- drawings on the land, as on the original's maps

def arms(i, x, y, s):
	"""A coat of arms in a frame of scrolls."""
	P = lambda p, m=1: np.asarray(p, float) * [m * s, s] + [x, y]
	frame = bez((0, -58), (22, -70), (48, -62), (58, -46), (74, -30), (70, -8), (60, 6), (58, 30), (36, 52), (0, 70))
	i.shape(P(np.concatenate([frame, (frame * [-1, 1])[::-1]])), 1.6)
	for m in (1, -1):
		for cx, cy, r, a, t in ((62, -48, 15, 160, 1.3), (72, 4, 14, -150, 1.3), (44, 50, 13, -60, 1.35), (24, -66, 11, 150, 1.2)): i.shape(P(ring((cx, cy), r * .98), m), 1.0); i.line(P(spiral(cx, cy, r, 2, a, t), m), 1.5)
		for k in range(4): i.line(P(bez((60 + k * 3, 20 + k * 3), (76 + k * 4, 18 + k * 5), (88 + k * 2, 30 + k * 5), (84 - k * 2, 46 + k * 4)), m), 1.0)
		i.line(P(bez((8, 74), (30, 84), (56, 74), (78, 84)), m), 1.2); i.line(P(bez((8, 84), (30, 94), (56, 84), (78, 94)), m), 1.2); i.line(P([(78, 84), (72, 89), (78, 94)], m), 1.2)
	shield = bez((0, -40), (18, -44), (30, -42), (38, -38), (40, -8), (32, 24), (0, 44)); i.shape(P(np.concatenate([shield, (shield * [-1, 1])[::-1]])), 1.5)
	m = np.zeros_like(i.a); cv2.fillPoly(m, i.at(P(np.concatenate([shield, (shield * [-1, 1])[::-1]]))), 255, cv2.LINE_AA, 4); t = Ink(); [t.line(P([(k, -44), (k, 0)]), .7) for k in np.arange(-40, 0, 3.4)]; [t.line(P([(0, k), (40, k)]), .7) for k in np.arange(2, 46, 3.4)]; i.a = np.maximum(i.a, np.where(m > 0, t.a, 0))
	i.line(P([(0, -42), (0, 43)]), 1.2); i.line(P([(-39, 0), (39, 0)]), 1.2); i.shape(P([(12, -10), (12, -28), (16, -28), (16, -24), (19, -24), (19, -28), (23, -28), (23, -24), (26, -24), (26, -28), (30, -28), (30, -10)]), 1.0); i.shape(P([(-22, 8), (-16, 8), (-16, 14), (-10, 14), (-10, 20), (-16, 20), (-16, 30), (-22, 30), (-22, 20), (-28, 20), (-28, 14), (-22, 14)]), 1.0)
	for k in range(-2, 3): i.shape(P([(k * 9 - 4, -72), (k * 11, -88 + abs(k) * 2), (k * 9 + 4, -72)]), 1.0); i.shape(P(ring((k * 11, -90 + abs(k) * 2), 2.4, 14)), .9)  # a crown
	i.shape(P([(-24, -66), (24, -66), (24, -73), (-24, -73)]), 1.1)

def person(i, x, y, s, m):
	"""Someone with a crown of feathers and a spear; they stand beside the arms."""
	P = lambda p: np.asarray(p, float) * [m * s, s] + [x, y]
	i.line(P([(17, -78), (17, 0)]), 1.5); i.shape(P([(17, -90), (20.5, -80), (17, -76), (13.5, -80)]), 1.0)
	for a in (-3, 5): i.shape(P([(a - 3, -30), (a + 3.4, -30), (a + 2.6, -14), (a + 2.0, -3), (a + 6, 0), (a - 2, 0), (a - 2, -14)]), 1.0, .45)
	i.shape(P([(-6, -56), (6, -56), (7, -44), (5.4, -34), (-5.4, -34), (-7, -44)]), 1.1, .4); i.shape(P([(-7, -36), (7, -36), (10, -22), (5, -19), (0, -22), (-5, -19), (-10, -22)]), 1.1)
	for k in np.linspace(-7, 7, 7): i.line(P([(k * .8, -34), (k * 1.2, -22)]), .8)
	i.shape(P(bez((5, -55), (11, -52), (16, -50), (18, -46), (16, -43), (10, -47), (5, -49))), 1.0); i.shape(P(bez((-5, -55), (-11, -50), (-12, -42), (-8, -34), (-10, -40), (-8, -46), (-5, -49))), 1.0)
	i.shape(P(ring((0, -62), 5.2, 26, 1.15)), 1.1, .35)
	for a in np.linspace(-62, 62, 7): t = np.radians(a); d = np.array([np.sin(t), -np.cos(t)]); q = np.array([-d[1], d[0]]); c = np.array([0, -63]); i.shape(P(bez(c + d * 5, c + d * 9 + q * 3, c + d * 14 + q * 2, c + d * 16, c + d * 14 - q * 2, c + d * 9 - q * 3, c + d * 5)), .8)

def idol(i, x, y, s):
	"""An old statue on its steps."""
	P = lambda p: np.asarray(p, float) * s + [x, y]; box = lambda a, b, c, d: [(a, b), (c, b), (c, d), (a, d)]
	for k, w in enumerate((52, 42, 32)): i.shape(P(box(-w, -12 * (k + 1), w, -12 * k)), 1.3, .22); [i.line(P([(v, -12 * (k + 1)), (v, -12 * k)]), .7) for v in np.arange(-w + 10, w - 4, 13)]
	i.shape(P([(-25, -36), (25, -36), (23, -92), (-23, -92)]), 1.5, .3); [i.shape(P(box(a, -50, a + 14, -36)), 1.1) for a in (-18, 4)]
	for m in (1, -1): i.shape(P(np.array(bez((22, -88), (34, -84), (34, -66), (22, -60), (14, -58), (6, -60), (4, -66), (10, -70), (16, -70), (20, -74))) * [m, 1]), 1.1)
	i.shape(P([(-20, -92), (20, -92), (22, -126), (-22, -126)]), 1.5, .3); [i.shape(P(ring((a, -112), 5, 20)), 1.1) for a in (-9, 9)]; [i.fill(P(ring((a, -112), 2, 12))) for a in (-9, 9)]; i.shape(P([(-3, -108), (3, -108), (5, -101), (-5, -101)]), 1.0); i.shape(P(box(-11, -99, 11, -94)), 1.0); [i.line(P([(v, -99), (v, -94)]), .8) for v in (-6, 0, 6)]
	for a in np.linspace(-66, 66, 9): t = np.radians(a); d = np.array([np.sin(t), -np.cos(t)]); q = np.array([-d[1], d[0]]); c = np.array([0, -120]); i.shape(P(bez(c + d * 12, c + d * 22 + q * 7, c + d * 38 + q * 6, c + d * 42, c + d * 38 - q * 6, c + d * 22 - q * 7, c + d * 12)), 1.0); i.line(P([c + d * 14, c + d * 38]), .7)
	i.shape(P(box(-24, -134, 24, -124)), 1.2, .25)

def sun_stone(i, x, y, r):
	i.shape(ring((x, y), r), 1.6)
	for k in (.93, .72, .46): i.line(ring((x, y), r * k), 1.0)
	c = np.array([x, y], float); d = lambda t: np.array([np.sin(t), -np.cos(t)])
	for k in range(36): i.line([c + d(k * np.pi / 18) * r * .93, c + d(k * np.pi / 18) * r], .8)
	for k in range(8): t = k * np.pi / 4; i.shape([c + d(t - .16) * r * .48, c + d(t) * r * .90, c + d(t + .16) * r * .48], 1.0, .5)
	for k in range(16): i.shape(ring(c + d((k + .5) * np.pi / 8) * r * .60, r * .055, 12), .8)
	[i.shape(ring((x + a * r, y - .1 * r), r * .08, 14), .9) for a in (-.16, .16)]; i.line([(x, y - .06 * r), (x - .05 * r, y + .1 * r), (x + .05 * r, y + .1 * r)], .9); i.shape(ring((x, y + .24 * r), r * .13, 16, .55), .9)

def palm(i, x, y, s, lean=1.0):
	P = lambda p: np.asarray(p, float) * s + [x, y]; stem = bez((0, 0), (3 * lean, -24), (6 * lean, -48), (15 * lean, -70)); w = np.linspace(4.2, 2.2, len(stem))[:, None] * [1, 0]; i.shape(P(np.concatenate([stem - w, (stem + w)[::-1]])), 1.1, .45)
	for k in range(3, len(stem) - 2, 4): i.line(P([stem[k] - w[k], stem[k] + w[k] + [0, 1]]), .8)
	top = stem[-1]
	for a, l in ((-168, 34), (-140, 40), (-112, 36), (-80, 32), (-52, 36), (-26, 40), (2, 36), (28, 26), (160, 26)):
		t = np.radians(a); d = np.array([np.cos(t), np.sin(t)]); rib = bez(top, top + d * l * .4 + [0, -5], top + d * l * .8 + [0, 0], top + d * l + [0, 13]); i.line(P(rib), 1.1)
		for k in range(6, len(rib), 5): e = rib[k] - rib[k - 1]; e /= np.hypot(*e); q = np.array([-e[1], e[0]]); f = 9.5 * (1 - .55 * abs(k / len(rib) - .4)); i.line(P([rib[k], rib[k] + (e * .7 + q) * f * .8]), .85); i.line(P([rib[k], rib[k] + (e * .7 - q) * f * .8]), .85)
	[i.shape(P(ring(top + v, 2.6, 12)), .9) for v in ((-3, 3), (3, 4), (0, 1))]
	i.line(P(bez((-16, 1), (-8, -2), (8, -2), (18, 1))), 1.0); [i.line(P([(k, 0), (k + 2, -5)]), .8) for k in (-13, -9, 10, 14)]

def ship(i, x, y, s):
	"""A large ship under sail, to the left."""
	P = lambda p: np.asarray(p, float) * s + [x, y]
	hull = np.concatenate([bez((-60, -16), (-56, -2), (-46, 6), (-34, 8), (-10, 10), (20, 10), (44, 6), (54, -2), (58, -18), (60, -34)), bez((60, -34), (48, -32), (40, -28), (36, -20), (20, -17), (-20, -14), (-40, -18), (-46, -22), (-52, -22), (-60, -16))])
	for a, b in (((-58, -18), (-96, -38)), ((-30, -14), (-31, -96)), ((4, -14), (5, -116)), ((38, -24), (40, -92))): i.line(P([a, b]), 1.8)
	def sail(cx, y0, y1, w0, w1, belly): l = bez((cx - w0, y0), (cx - w0 - belly, y0 + (y1 - y0) * .4), (cx - w1 - belly, y0 + (y1 - y0) * .7), (cx - w1, y1)); r = bez((cx + w1, y1), (cx + w1 - belly * .6, y0 + (y1 - y0) * .7), (cx + w0 - belly * .6, y0 + (y1 - y0) * .4), (cx + w0, y0)); i.shape(P(np.concatenate([l, r])), 1.2, .5, 3.0, (1, .12)); i.line(P([(cx - w0 - 2, y0), (cx + w0 + 2, y0)]), 1.5)
	for q in ((-31, -90, -68, 9, 12, 5), (-31, -65, -26, 14, 18, 7), (5, -108, -82, 10, 14, 5), (5, -79, -28, 17, 22, 8), (39, -84, -64, 8, 11, 4)): sail(*q)
	i.shape(P(bez((32, -60), (40, -52), (54, -40), (60, -38), (54, -36), (40, -36), (32, -36))), 1.1, .5); i.shape(P(bez((-90, -36), (-76, -50), (-60, -70), (-40, -84), (-52, -60), (-60, -40), (-62, -24))), 1.1, .4)
	i.shape(P(hull), 1.6, .5, 3.0, (1, .06))
	for k in np.linspace(-42, 44, 10): i.shape(P([(k - 2, -8), (k + 2, -8), (k + 2, -3.6), (k - 2, -3.6)]), .9)
	i.line(P(bez((-52, -14), (-30, -8), (20, -11), (57, -20))), 1.0)
	for a, h in ((-31, -96), (5, -116), (40, -92)): i.shape(P(bez((a, h), (a - 8, h - 3), (a - 14, h + 3), (a - 22, h), (a - 14, h + 6), (a - 8, h + 2), (a, h + 5))), .9)
	for a in ((-31, -94), (5, -112)): [i.line(P([a, (a[0] + d, -16)]), .7) for d in (-16, -10, 12, 18)]
	for k in range(5): i.line(P(bez((-78 + k * 7, 12 + k * 3.2), (-40, 16 + k * 3), (20, 8 + k * 3.4), (78 - k * 6, 13 + k * 3))), .9)

def drawings(i, which):
	if which == 0: idol(i, 150, 345, 1.55); sun_stone(i, 62, 560, 54); arms(i, 985, 1036, .98); person(i, 845, 1128, 1.62, -1); person(i, 1128, 1128, 1.42, 1)
	else: arms(i, 690, 1022, 1.12); palm(i, 392, 1130, 1.75); palm(i, 455, 1138, 1.25, -1); ship(i, 1140, 1112, 1.10)

# ---- the maps

def hills(i, which, mask, taken, seed):
	r = np.random.default_rng(seed); d = cv2.distanceTransform(cv2.resize(mask, (W, H)), cv2.DIST_L2, 5); at = []
	where = (((-101, 24, 3.2, 26), (-99, 18.5, 3, 10), (-91, 15.4, 2.5, 8), (-75.5, 5, 1.8, 15), (-84, 34.5, 3, 12), (-72.5, 8.5, 1.5, 6), (-66, 9.8, 3, 7), (-63, 5, 3, 9)), ((8.5, 46.4, 3, 24), (0, 42.6, 2.4, 9), (-4, 37.2, 2.2, 7), (-3, 32.5, 4, 13), (6, 35.2, 4, 8), (13, 43, 1.4, 8), (22, 46.5, 2.5, 13), (21, 41, 2, 10), (10, 61, 2.5, 12), (31, 39, 4, 14), (-4.2, 40.6, 1.4, 6)))[which]
	for lon, lat, spread, m in where:
		for _ in range(m):
			p = project(which, (lon + r.normal() * spread * .75, lat + r.normal() * spread * .42))[0]; x, y = int(p[0]), int(p[1])
			if 18 < x < W - 18 and 18 < y < H - 18 and d[y, x] > 16 and not taken[y, x] and all(np.hypot((p[0] - q[0]) * .75, (p[1] - q[1]) * 1.5) > 19 for q in at): at.append(p)
	for p in sorted(at, key=lambda q: q[1]):
		w, h = r.uniform(12, 18), r.uniform(12, 19); t = np.linspace(-1, 1, 15); y = -h * np.exp(-(t * 1.5) ** 2) + r.normal(0, .5, 15); out = np.stack([p[0] + t * w, p[1] + y], 1); i.fill(np.concatenate([out, [[p[0] + w, p[1] + 1], [p[0] - w, p[1] + 1]]]), 0); i.line(out, 1.1)
		for k in range(6): u = .08 + k * .13; a = np.array([p[0] + u * w, p[1] - h * np.exp(-(u * 1.5) ** 2)]); i.line([a, a + [2.5 + k * .4, (h * .62) * (1 - k * .11)]], .75)

def trees(i, which, mask, taken, seed):
	r = np.random.default_rng(seed); d = cv2.distanceTransform(cv2.resize(mask, (W, H)), cv2.DIST_L2, 5); at = []; ink = cv2.resize(i.a, (W, H), interpolation=cv2.INTER_AREA)
	for lon, lat, spread, m in (((-90, 32, 5, 22), (-98, 30, 3, 10), (-60, 2, 7, 26), (-72, 0, 4, 14)), ((20, 53, 7, 36), (30, 57, 5, 22), (9, 51, 3, 8), (2, 46.6, 2, 6), (15, 62, 2, 6), (33, 50, 4, 14)))[which]:
		for _ in range(m):
			p = project(which, (lon + r.normal() * spread, lat + r.normal() * spread * .5))[0]; x, y = int(p[0]), int(p[1])
			if 14 < x < W - 14 and 20 < y < H - 10 and d[y, x] > 16 and not taken[y, x] and ink[y - 14:y + 4, x - 9:x + 9].max() < 60 and all(np.hypot(*(p - q)) > 17 for q in at): at.append(p)
	for p in sorted(at, key=lambda q: q[1]):
		t = np.linspace(0, 2 * np.pi, 22); rr = 5.2 + .8 * np.sin(t * 7 + r.uniform(0, 6)); c = p - [0, 8]; b = np.stack([c[0] + rr * np.cos(t), c[1] + rr * 1.15 * np.sin(t)], 1); i.line([p, p - [0, 4]], 1.2); i.fill(b, 0); i.line(b, .85); i.line([c + [1.5, -3], c + [3.4, 1.5]], .8); i.line([c + [-.5, -1], c + [1.6, 3.8]], .8)

def layers(files, which):
	"""Ink, land and the distance from it, each as large as the map."""
	m = land(files, which); sea = 255 - m; far = cv2.distanceTransform(sea, cv2.DIST_L2, 5) / Q; i = Ink(); c = np.array(ROSE[which]) * [W, H]
	for k in range(32): d = np.array([np.sin(k * np.pi / 16), np.cos(k * np.pi / 16)]); i.line([c + 62 * d, c + 2200 * d], 1.0 if k % 2 else 1.5)
	i.a = cv2.bitwise_and(i.a, sea); water = np.zeros(i.a.shape, np.float32)
	for k, at in enumerate((5.0, 10.2, 16.2, 23.4, 32.0)): water = np.maximum(water, np.clip(1.75 - np.abs(far - at) * 1.7, 0, 1) * (.95 - k * .13))  # lines along the coasts, paler farther out
	own = Ink(); drawings(own, which); solid = Ink(); solid.a = cv2.morphologyEx(own.a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (91, 91))); taken = cv2.dilate(cv2.resize(solid.a, (W, H), interpolation=cv2.INTER_AREA), np.ones((25, 25), np.uint8)) > 40
	hills(i, which, m, taken, 7); trees(i, which, m, taken, 11)
	edge = cv2.GaussianBlur(m, (0, 0), 2.6).astype(np.float32) / 255; coast = np.clip(2.6 - np.abs(edge - .5) * 5.6, 0, 1); inner = cv2.distanceTransform(m, cv2.DIST_L2, 5) / Q; yy, xx = np.mgrid[0:H * Q, 0:W * Q]; wide = cv2.GaussianBlur(m, (0, 0), 14)
	side = np.clip((wide.astype(np.float32) - cv2.warpAffine(wide, np.float32([[1, 0, -18], [0, 1, -18]]), (W * Q, H * Q)).astype(np.float32)) / 90, 0, 1); hatch = np.clip(1.4 - np.abs((xx + yy) % 13 - 6.5) * .9, 0, 1) * (inner < 7 * side + 1.5) * (m > 0) * .8
	a = np.maximum.reduce([i.a.astype(np.float32) / 255 * .9, water, coast, hatch * (side > .12)]); free = cv2.GaussianBlur((solid.a > 100).astype(np.float32), (0, 0), 6); a = a * (1 - np.clip(free * 1.4, 0, 1)) + own.a / 255. * .92
	j = Ink(); rose(j, c, 58); disc = Ink(); disc.fill(ring(c, 60)); a = a * (1 - disc.a / 255.) + j.a / 255. * .95
	if which == 1:
		for lon, lat, _ in TOWNS: b = Ink(); p = ball(lon, lat); b.fill(ring(p, 13.5)); a *= 1 - b.a / 255.; b = Ink(); b.line(ring(p, 12), 2.0); [b.line(ring(p + [2.2 * k, 2.2 * k], 11 - 3 * k)[22:42], 1.0) for k in (1, 2, 3)]; a = np.maximum(a, b.a / 255.)
	small = lambda v: cv2.resize(v.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA); return small(np.clip(a, 0, 1)), small(m) / 255, small(far)

def ball(lon, lat): return project(1, (lon, lat))[0] + [22, 6]

def colour(which, a, l, far):
	r = np.random.default_rng(3); n = cv2.GaussianBlur(cv2.resize(r.random((36, 42), np.float32), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 6)[..., None]; inner = cv2.distanceTransform((l > .5).astype(np.uint8), cv2.DIST_L2, 5); l3 = l[..., None]
	o = np.array([.62, .80, .90]) * (1 - .30 * np.exp(-far / 16))[..., None] * (.96 + .09 * n) * (1 - l3) + np.array([.95, .80, .62]) * (1 - np.array([.10, .28, .42]) * np.exp(-inner / 11)[..., None]) * (.95 + .10 * n) * l3
	k = a[..., None] * .9; o = o * (1 - k) + (np.array([.10, .30, .42]) * (1 - l3) + np.array([.42, .20, .08]) * l3) * k
	if which == 1:
		yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
		for lon, lat, c in TOWNS: p = ball(lon, lat); u, v = (xx - p[0]) / 12, (yy - p[1]) / 12; r2 = u * u + v * v; z = np.sqrt(np.clip(1 - r2, 0, 1)); lit = np.clip(-.45 * u - .55 * v + .7 * z, 0, 1); m = np.clip((1 - np.sqrt(r2)) * 12 + .5, 0, 1)[..., None]; o = o * (1 - m) + (np.array(c) * (.28 + .85 * lit)[..., None] + np.exp(-((u + .38) ** 2 + (v + .42) ** 2) / .035)[..., None] * .8) * m
	return o

# ---- what moves on them. marks.webp: 4 flags in colours, under them the same as ink (each 128x80, as in FLAGS), then a small ship (128x128) and 3 puffs of smoke (128x128)

FLAGS = ('spain', 'england', 'holland', 'france')

def flag(name, h=80, w=128):
	o = np.ones((h * Q, w * Q, 3), np.float32); y, x = np.mgrid[0:h * Q, 0:w * Q].astype(np.float32) / Q; red, blue, white = np.array([.80, .10, .10]), np.array([.10, .16, .52]), np.array([.96, .95, .90])
	if name == 'spain':  # red and yellow, as on the original's maps
		o[:] = red; o[(y > h * .25) & (y < h * .75)] = (.96, .78, .16); c = np.hypot((x - w * .34) / 1.0, y - h * .5); o[c < 10] = red; o[(c < 7) & ((x - w * .34) * (y - h * .5) > 0)] = (.96, .90, .70)
	elif name == 'holland': o[:] = red; o[y > h / 3] = white; o[y > h * 2 / 3] = blue
	elif name == 'france':  # white with golden lilies
		o[:] = white
		for k in range(4):
			for j in range(3):
				c = (x - (16 + k * 32 + (j % 2) * 0), y - (14 + j * 26)); lily = (np.hypot(c[0] / .55, c[1] / 1.2) < 7) | (np.hypot((np.abs(c[0]) - 5) / .7, (c[1] + 1) / 1.0) < 4) & (c[1] < 3) | (np.abs(c[1] - 3) < 1.4) & (np.abs(c[0]) < 7); o[lily] = (.86, .62, .14)
	else:
		o[:] = blue; u, v = (x - w / 2) / (w / 2), (y - h / 2) / (h / 2); d = np.minimum(np.abs(u - v), np.abs(u + v)); o[d < .30] = white; o[d < .10] = red; k = np.minimum(np.abs(x - w / 2), np.abs(y - h / 2)); o[k < 14] = white; o[k < 8] = red
	return cv2.resize(o, (w, h), interpolation=cv2.INTER_AREA)

def marks():
	o = np.zeros((160 + 128, 512, 4), np.float32); y, x = np.mgrid[0:80, 0:128].astype(np.float32)
	for k, name in enumerate(FLAGS):
		f = flag(name); edge = np.minimum(np.minimum(x, 127 - x), np.minimum(y, 79 - y)); rim = np.clip(3.2 - edge, 0, 1); lit = 1 + .16 * np.cos(x / 128 * 5.4 + .6); c = f * lit[..., None] * (1 - rim[..., None] * .8) + np.array([.22, .12, .05]) * rim[..., None] * .8
		o[:80, k * 128:k * 128 + 128] = np.dstack([c, np.ones((80, 128))]); tone = np.clip((1 - f.mean(-1) * lit) * 1.25 - .1, 0, 1); lines = np.clip(.5 + (tone - np.abs(((y + x * .25) % 8) / 4 - 1)) * 3.5, 0, 1) * (tone > .08); a = np.maximum(lines, rim)
		o[80:160, k * 128:k * 128 + 128] = np.dstack([np.full((80, 128, 3), .075) * a[..., None] + np.array([.66, .67, .54]) * (1 - a[..., None]), np.ones((80, 128))])
	# the ship: white sails on a brown hull, to the left
	big = 4; X, Y = 128 * big, 128 * big; c = np.zeros((Y, X, 3), np.float32); a = np.zeros((Y, X), np.uint8)
	def part(p, col, edge=(.20, .11, .05)):
		p = np.round(np.asarray(p, float) * big * 16).astype(np.int32); m = np.zeros((Y, X), np.uint8); cv2.fillPoly(m, [p], 255, cv2.LINE_AA, 4); g = (m / 255.)[..., None]; yy = np.linspace(1.06, .88, Y)[:, None, None]; c[:] = c * (1 - g) + np.array(col) * yy * g; e = np.zeros((Y, X), np.uint8); cv2.polylines(e, [p], True, 255, 2 * big // 2 + 1, cv2.LINE_AA, 4); g = (e / 255.)[..., None]; c[:] = c * (1 - g) + np.array(edge) * g; np.maximum(a, np.maximum(m, e), out=a)
	for m, t in ((40, 22), (66, 8), (92, 24)): part([(m - 1.3, t), (m + 1.3, t), (m + 1.3, 92), (m - 1.3, 92)], (.40, .24, .12))
	part([(6, 74), (32, 84), (32, 87), (6, 76)], (.40, .24, .12)); part(bez((10, 74), (18, 58), (28, 44), (37, 36), (34, 52), (32, 66), (31, 80)), (.93, .92, .88))
	for cx, t, b, w0, w1 in ((40, 28, 46, 9, 12), (40, 50, 80, 13, 16), (66, 14, 38, 11, 15), (66, 42, 80, 16, 20), (92, 30, 48, 8, 11), (92, 52, 78, 11, 14)): part(np.concatenate([bez((cx - w0, t), (cx - w0 - 6, t + (b - t) * .4), (cx - w1 - 7, t + (b - t) * .75), (cx - w1, b)), bez((cx + w1, b), (cx + w1 - 4, t + (b - t) * .7), (cx + w0 - 4, t + (b - t) * .4), (cx + w0, t))]), (.97, .96, .92))
	part(np.concatenate([bez((14, 84), (18, 100), (28, 108), (44, 110), (70, 112), (96, 110), (106, 104), (112, 94), (114, 82), (116, 74)), bez((116, 74), (106, 76), (100, 80), (96, 88), (76, 92), (48, 92), (34, 90), (28, 84), (22, 83), (14, 84))]), (.50, .29, .13)); part(bez((20, 95), (44, 100), (80, 101), (111, 92), (110, 96), (80, 105), (44, 104)), (.80, .58, .26))
	s = cv2.resize(np.dstack([c, a / 255.]).astype(np.float32), (128, 128), interpolation=cv2.INTER_AREA); s[..., :3] /= np.maximum(s[..., 3:], 1e-3); o[160:, :128] = np.clip(s, 0, 1)
	# smoke: closed, then in pieces
	r = np.random.default_rng(9)
	for k, (n, spread, size) in enumerate(((16, 15, 22), (22, 26, 20), (20, 38, 10))):
		h = np.full((128, 128), -1.0, np.float32); yy, xx = np.mgrid[0:128, 0:128].astype(np.float32)
		for _ in range(n): t = r.uniform(0, 2 * np.pi); d = spread * np.sqrt(r.uniform(0, 1)); q = size * r.uniform(.6, 1.0); p = (64 + np.cos(t) * d * 1.25, 62 + np.sin(t) * d * .8); d2 = q * q - (xx - p[0]) ** 2 - (yy - p[1]) ** 2; h = np.where(d2 > 0, np.maximum(h, np.sqrt(np.maximum(d2, 0))), h)
		m = cv2.GaussianBlur((h > .01).astype(np.float32), (0, 0), 1.0); hh = cv2.GaussianBlur(np.maximum(h, 0).astype(np.float32), (0, 0), 1.6); gx, gy = cv2.Sobel(hh, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(hh, cv2.CV_32F, 0, 1) / 8; nz = 1 / np.sqrt(gx * gx + gy * gy + 1); lit = np.clip((.5 * gx + .62 * gy) * nz + .55 * nz, 0, 1); o[160:, 128 * (k + 1):128 * (k + 2)] = np.dstack([np.array([.72, .72, .82]) + (np.array([1, 1, .98]) - [.72, .72, .82]) * lit[..., None], m * .97])
	save('marks.webp', o, 92)

if __name__ == '__main__':
	files = sys.argv[1]; ink = []
	for which in (0, 1): a, l, far = layers(files, which); ink.append(a); save(f'map_{which}.webp', colour(which, a, l, far), 88)
	save('map_ink.webp', np.concatenate(ink, 1), 90); marks()
