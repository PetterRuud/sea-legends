# The book of the introduction for "New graphics": paper, ornament, cover and end papers. The maps are made by book_maps.py.
#   uv run --with numpy,pillow,opencv-python-headless python art/book.py <folder with the files below> [paper] [cover] [ends]
# writes to game/data/book. Needs, all free to use: Paper001 and Paper003 of ambientcg.com (2K-JPG, the files ..._NormalGL.jpg), "Brown Leather" of polyhaven.com
# (brown_leather_Diffuse.jpg and brown_leather_Displacement.jpg, 2K) and the font Lobster (lobster.ttf, for the title only).
# The open book is 960x720 units, which is 320x400 pixels of the original; S pixels for one unit.
import os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'data', 'book'); S = 3
PAGES = ((6, 8, 476, 712), (476, 8, 953, 712))  # as in the original
KIND = {'mid': (170, 173, 139), 'top': (141, 155, 134), 'foot': (183, 185, 145), 'edge': (104, 113, 78), 'stain': (150, 138, 112)}  # colours of the paper
INK = np.array((.085, .08, .062), np.float32)

def save(name, a, quality=88):
	Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(OUT, name), quality=quality, method=6); print(name, os.path.getsize(os.path.join(OUT, name)) // 1024, 'KB')

def noise(h, w, size, seed):
	g = np.random.default_rng(seed).random((int(h / size) + 4, int(w / size) + 4), np.float32); y, x = np.mgrid[0:h, 0:w].astype(np.float32) / size
	return cv2.remap(cv2.GaussianBlur(g, (0, 0), .55), x + 1, y + 1, cv2.INTER_CUBIC)

def cloud(h, w, size, seed, parts=5):
	s = sum(noise(h, w, max(size / 2 ** k, 1.5), seed + k) * .55 ** k for k in range(parts)) / sum(.55 ** k for k in range(parts)); return np.clip((s - .5) * 2.2 + .5, 0, 1)

def soft(a, s): return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)

# ---- strokes of a pen

def bez(*p, n=60):
	p = np.array(p, float).reshape(-1, 2); t = np.linspace(0, 1, n)[:, None]
	return np.concatenate([(1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in (p[i:i + 4] for i in range(0, len(p) - 1, 3))])

def spiral(cx, cy, r0, r1, a0, turns, n=140):
	t = np.linspace(0, 1, n); a = np.radians(a0) + turns * 2 * np.pi * t; r = r0 + (r1 - r0) * t ** .8; return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)

class Pen:
	"""Draws on both sides of the middle at once, with strokes that swell."""
	def __init__(self, w, h, k): self.w, self.k = w, k; self.a = np.zeros((h * k, w * k), np.uint8)
	def at(self, p, m): return np.round((np.asarray(p, float) * [m, 1] + [self.w / 2, 0]) * self.k * 16).astype(np.int32)
	def line(self, p, w0, w1=None, belly=0.0):
		w1 = w0 if w1 is None else w1; n = len(p); t = np.linspace(0, 1, n); w = w0 + (w1 - w0) * t + belly * np.sin(np.pi * t); d = np.gradient(p, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]; q = np.stack([-d[:, 1], d[:, 0]], 1); l, r = p + q * w[:, None] / 2, p - q * w[:, None] / 2
		for m in (1, -1):
			for i in range(n - 1): cv2.fillConvexPoly(self.a, self.at([l[i], l[i + 1], r[i + 1], r[i]], m), 255, cv2.LINE_AA, 4)
			for e, v in ((p[0], w[0]), (p[-1], w[-1])): cv2.circle(self.a, tuple(int(c) for c in self.at(e, m)), int(v / 2 * self.k * 16), 255, -1, cv2.LINE_AA, 4)
	def dot(self, x, y, r):
		for m in (1, -1): cv2.circle(self.a, tuple(int(c) for c in self.at((x, y), m)), int(r * self.k * 16), 255, -1, cv2.LINE_AA, 4)
	def leaf(self, x, y, angle, l, w, curl):
		a = np.radians(angle); d = np.array([np.cos(a), np.sin(a)]); q = np.array([-d[1], d[0]]); p = np.array([x, y]); self.line(bez(p, p + d * l * .35, p + d * l * .7 + q * l * curl * .3, p + d * l + q * l * curl), .5, .3, w)

def ornament(s, w=380, h=56):
	"""What stands at the top of each page, and upside down at its foot: how much ink there is."""
	p = Pen(w, h, 16)
	# the double rule with its arches
	p.line(bez((3.5, 21), (3, 9), (13, 5), (24, 6), (33, 6.5), (40, 10), (44, 15)), .9, 1.7); p.line(bez((44, 15), (46, 17.5), (49, 18.5), (54, 18.5), (75, 18.5), (95, 18.5), (112, 18.5)), 1.7, 1.7)
	p.line(bez((112, 18.5), (118, 18.5), (120, 15), (121, 10)), 1.7, .6); p.dot(121.3, 8.6, 1.3)
	p.line(bez((9, 27), (14, 22.5), (24, 21), (31, 24.5), (35, 26.5), (38, 28), (43, 28), (70, 28), (95, 28), (114, 28)), .7, .9)
	p.line(bez((44, 15), (41, 20), (36, 21), (32, 18)), 1.2, .5); p.dot(31.2, 17.2, 1.1)
	# the two scrolls at the end
	p.line(bez((114, 28), (124, 28), (127, 36), (136, 42), (145, 48.5), (159, 49), (163, 42)), .9, 2.2, .8); p.line(spiral(155.6, 36.6, 9.2, 1.2, 36, -1.45), 2.2, .7); p.dot(155.4, 36.4, 1.7)
	p.line(bez((112, 18.5), (128, 18), (138, 22), (147, 18), (154, 15), (160, 10), (166, 11)), .8, 1.8, .5); p.line(spiral(168, 18.2, 7.2, 1.0, -106, 1.35), 1.8, .6); p.dot(168.2, 18.0, 1.4)
	for leaf in ((139, 43.8, 200, 12, 2.8, .5), (146, 46.6, 214, 12, 3.0, .5), (132.5, 39.5, 190, 10, 2.4, .5), (163.6, 41.5, 25, 11, 2.8, -.5), (164.6, 37.4, -2, 12.5, 3.2, -.5), (163.6, 33.0, -30, 11, 2.8, -.45),
			(174.6, 15.6, -28, 9.5, 2.6, -.5), (171.6, 12.2, -62, 9.5, 2.8, -.5), (166, 11, -92, 9, 2.6, -.5), (174.9, 20.8, 8, 9, 2.4, -.45), (147, 18.4, -118, 10, 2.6, -.5), (140.5, 20.3, -132, 10, 2.4, -.5), (134, 20.6, -142, 9, 2.0, -.5)): p.leaf(*leaf)
	# the lily in the middle
	p.line(bez((0, 30), (4.6, 34), (6.2, 38), (0, 47)), 1.0, .4); p.line(bez((0, 31), (2.2, 35), (2.6, 39), (0, 46)), 2.6, .3)
	p.line(bez((1.6, 28.5), (5, 31), (9, 33), (12.5, 37.5), (15, 41), (12, 45), (8.8, 42.4)), 1.0, 1.0, 2.4); p.dot(9.2, 41.6, 1.5)
	p.line(bez((0, 27.4), (3, 27.4), (5, 27.4), (7.6, 27.4)), 2.4, 1.6); p.line(bez((1.2, 26), (2, 22), (5.5, 19.5), (7.8, 14.5)), 1.4, .5, 1.0); p.line(bez((0, 26), (0, 22), (0, 18), (0, 12.5)), 2.0, .5, .6); p.dot(8.1, 13.2, 1.0); p.dot(0, 11, 1.2)
	return np.clip(cv2.resize(p.a, (w * s, h * s), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * 1.15, 0, 1)

# ---- the open book

def tile(path, h, w, k):
	t = cv2.imread(path)[..., ::-1].astype(np.float32) / 255; t = cv2.resize(t, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); return np.tile(t, (h // t.shape[0] + 1, w // t.shape[1] + 1, 1))[:h, :w]

def page(files, side, seed):
	x0, y0, x1, y1 = PAGES[side]; h, w = (y1 - y0) * S, (x1 - x0) * S; q = 2; hh, ww = h // q, w // q; c = {k: np.array(v, np.float32) / 255 for k, v in KIND.items()}; mix = lambda a, b, t: a + (b - a) * t[..., None]
	y, x = np.mgrid[0:hh, 0:ww].astype(np.float32); u, v = x / ww, y / hh; big = cloud(hh, ww, 170 * S / q, seed * 31); fine = cloud(hh, ww, 46 * S / q, seed * 31 + 9)
	p = mix(np.broadcast_to(c['top'], (hh, ww, 3)), c['foot'], np.clip(v * 1.15 - .1 + (big - .5) * .9, 0, 1)); p = mix(p, c['mid'], np.full((hh, ww), .35))
	# stains with a darker rim, darker edges, and the shade of the fold
	st = cloud(hh, ww, 120 * S / q, seed * 31 + 20); p = mix(p, c['stain'], np.clip((st - .56) * 2.2, 0, .42)); rim = np.exp(-(np.maximum(st - .66, .66 - st) / np.where(st > .66, .006, .03)) ** 2) * .085 * np.clip((fine - .3) * 2.5, 0, 1); p = p * (1 - rim[..., None]) * (1 + (fine - .5)[..., None] * .10)
	d = np.minimum(np.minimum(u, 1 - u) * (x1 - x0), np.minimum(v, 1 - v) * (y1 - y0)) + (fine - .5) * 26; p = mix(p, c['edge'], np.clip(1 - d / 46, 0, 1) ** 1.7 * .85)
	fold = (1 - u if side == 0 else u) * (x1 - x0); p = p * (1 - .62 * np.exp(-fold / 5) - .18 * np.exp(-fold / 42) + .045 * np.exp(-((fold - 105) / 60) ** 2))[..., None]; p = cv2.resize(p, (w, h), interpolation=cv2.INTER_CUBIC)
	n1, n3 = (tile(os.path.join(files, f'Paper00{k}_2K-JPG_NormalGL.jpg'), h, w, f * S / 3) * 2 - 1 for k, f in ((1, .55), (3, .62))); lit = 1 + (-(n1[..., 0] * .55) + n1[..., 1] * .75) * .20 + (-(n3[..., 0] * .55) + n3[..., 1] * .75) * .22
	return np.clip(p * (lit - soft(np.random.default_rng(seed + 5).random((h, w), np.float32) > .99988, .42 * S) * 1.3)[..., None], 0, 1)

def paper(files):
	o = np.zeros((720 * S, 960 * S, 3), np.float32); a = ornament(S); dry = 1 - np.random.default_rng(3).random(a.shape, np.float32) * .22
	for side, (x0, y0, x1, y1) in enumerate(PAGES):
		for k in range(5, 0, -1):  # the edges of the pages below
			e = k * .8; l, r = (x0 - e, x1) if side == 0 else (x0, x1 + e); o[int((y0 + 2) * S):int((y1 + e) * S), max(int(l * S), 0):int(r * S)] = np.array(KIND['edge'], np.float32) / 255 * (.95 if k % 2 else .55)
		p = page(files, side, side + 1); h, w = p.shape[:2]; x = (w - a.shape[1]) // 2 + (3 if side == 0 else -3) * S
		for y, b in ((30 * S, a), (h - 32 * S - a.shape[0], a[::-1])): m = (b * .93 * dry)[..., None]; p[y:y + a.shape[0], x:x + a.shape[1]] = p[y:y + a.shape[0], x:x + a.shape[1]] * (1 - m) + INK * m
		o[y0 * S:y1 * S, x0 * S:x1 * S] = p
	save('paper.webp', o, 90)

# ---- the closed book: colours, which way the surface faces, and how rough and metallic it is, for a model that Godot lights

T = 2; W, H = 520, 720  # of a cover

def pressed():
	"""Frames, scrolls and arches pressed into the leather."""
	a = np.zeros((H * T, W * T), np.uint8); line = lambda p, w: cv2.polylines(a, [np.round(np.asarray(p, float) * T * 16).astype(np.int32)], False, 255, max(1, round(w * T)), cv2.LINE_AA, 4)
	x0, y0, x1, y1 = 44, 26, W - 24, H - 26; cx = (x0 + x1) / 2; cy = H / 2
	for d, w in ((0, 2.2), (6, 1), (34, 1), (39, 2.0)): line([(x0 + d, y0 + d), (x1 - d, y0 + d), (x1 - d, y1 - d), (x0 + d, y1 - d), (x0 + d, y0 + d)], w)
	def run(a0, b0, n, side):  # a running scroll between the frames
		a0, b0 = np.array(a0, float), np.array(b0, float); d = (b0 - a0) / n; l = np.hypot(*d); u = d / l; v = np.array([-u[1], u[0]]) * side
		for k in range(n): o = a0 + d * k; g = 1 if k % 2 == 0 else -1; q = lambda X, Y: o + u * X * l + v * Y * g * l; line(bez(q(0, -.28), q(.25, -.55), q(.75, .55), q(1, .28)), 1.3); line(q(.5, -.12) + spiral(0, 0, l * .24, l * .05, 0, 1.1 * g), 1.2)
	run((x0 + 34, y0 + 20), (x1 - 34, y0 + 20), 16, 1); run((x0 + 34, y1 - 20), (x1 - 34, y1 - 20), 16, 1); run((x0 + 20, y0 + 34), (x0 + 20, y1 - 34), 23, 1); run((x1 - 20, y0 + 34), (x1 - 20, y1 - 34), 23, 1)
	for m in (1, -1):  # the field in the middle, with arches at the top and foot
		Y = lambda y: cy + m * (np.asarray(y) - cy)
		for d, w in ((0, 2.2), (7, 1.1)):
			l, r = x0 + 74 + d, x1 - 74 - d; t = 150 + d; c = bez((l, t + 60), (l, t + 28), (l + 26, t + 26), (l + 34, t + 12), (l + 50, t - 26), (cx - 60, t - 34), (cx - 30, t - 40), (cx - 16, t - 44), (cx - 8, t - 56), (cx, t - 66)); c = np.concatenate([c, (c * [-1, 1] + [2 * cx, 0])[::-1]]); c[:, 1] = Y(c[:, 1]); line(c, w); line([(l, Y(t + 60)), (l, cy)], w); line([(r, Y(t + 60)), (r, cy)], w)
		for sx in (1, -1):
			X = lambda x: cx + sx * (cx - np.asarray(x) - 12)
			for x, y, r, t0, tr in ((118, 100, 26, 90, 1.5), (152, 128, 18, -90, -1.4), (160, 82, 14, 180, 1.2)): sp = spiral(0, 0, r, 3, t0, tr); line(np.stack([X(x + sp[:, 0]), Y(y + sp[:, 1])], 1), 1.8)
			for k in range(5): q = bez((58 + k * 5, 172 + k * 9), (74 + k * 5, 170 + k * 8), (84 + k * 4, 180 + k * 8), (88 + k * 3, 196 + k * 7)); line(np.stack([X(q[:, 0]), Y(q[:, 1])], 1), 1.6)
			q = spiral(0, 0, 20, 4, -90, 1.6); line(np.stack([cx + sx * (q[:, 0] + 20), Y(168 + q[:, 1])], 1), 1.8)
	yy, xx = np.mgrid[0:H * T, 0:W * T].astype(np.float32) / T; g = np.minimum(np.abs((xx + yy) % 15 - 7.5), np.abs((xx - yy) % 15 - 7.5)); inside = (np.abs(xx - cx) < (x1 - x0) / 2 - 86) & (np.abs(yy - cy) < 150); near = np.hypot((xx - cx) / 160, (yy - cy) / 78) > 1
	return a.astype(np.float32) / 255, np.clip(1.1 - g * 1.4, 0, 1) * inside * near

def leather(files, h, w):
	d, b = cv2.imread(os.path.join(files, 'brown_leather_Diffuse.jpg'))[..., ::-1].astype(np.float32) / 255, cv2.imread(os.path.join(files, 'brown_leather_Displacement.jpg'), 0).astype(np.float32) / 255; k = .62 * T / 3
	d, b = (cv2.resize(np.tile(v, (2, 2, 1) if v.ndim == 3 else (2, 2)), None, fx=k, fy=k, interpolation=cv2.INTER_AREA)[:h, :w] for v in (d, b)); g = d.mean(-1); return np.array([.300, .125, .088]) * ((g / g.mean()) ** .8)[..., None], b

def written(files, words, size, w, h, cx, y, pitch):
	im = Image.new('L', (w, h)); f = ImageFont.truetype(os.path.join(files, 'lobster.ttf'), round(size * T)); d = ImageDraw.Draw(im)
	for k, word in enumerate(words): d.text(((cx - (4 if k == 0 and len(words) > 1 else 0)) * T, (y + k * pitch) * T), word, 255, f, anchor='ms')
	return np.asarray(im).astype(np.float32) / 255

def solid(name, colour, height, metal, rough):
	"""Saves one side of the book: its colours, and in one more picture which way it faces (red, green) and how metallic (blue)."""
	gx, gy = (cv2.Sobel(height, cv2.CV_32F, *d, ksize=3) / 8 for d in ((1, 0), (0, 1))); n = np.stack([-gx, gy, np.ones_like(height)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
	save(f'{name}.webp', colour, 86); save(f'{name}_way.webp', np.dstack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.clip(metal * .5 + (1 - rough) * .5, 0, 1)]), 90)

def cover(files, name, words, size, y, pitch, brass, gold, turned, gap=0):
	"""gap: so far from the letters the pressed lines stop."""
	h, w = H * T, W * T; base, b = leather(files, h, w); line, small = pressed(); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / T
	title = written(files, words, size, w, h, W / 2 + (10 if not turned else -10), y, pitch)
	if gap: near = 1 - soft(cv2.dilate((title > .3).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * gap * T + 1,) * 2)).astype(np.float32), 1.2 * T); line = line * near; small = small * near
	hm = b * 1.0 * T - soft(line, .5 * T) * 1.5 * T - soft(small, .4 * T) * .6 * T - np.exp(-((xx - 25) / 3.0) ** 2) * 5 * T  # the joint next to the spine
	for d in (W - xx, yy, H - yy): hm -= np.clip(8 - d, 0, 8) ** 2 * .05 * T
	o = base * (1 - .45 * soft(line, 1.0 * T))[..., None]; metal = np.zeros((h, w), np.float32)
	for Y in (yy, H - yy):  # corners of brass at the outer side
		X = W - xx; m = soft((X < 62) & (Y < 16) | (X < 16) & (Y < 88) | (np.hypot(X - 20, Y - 20) < 26), 2.6 * T); m = np.clip((m - .5) * 9 + .5, 0, 1); r = np.hypot(X - 20, Y - 20)
		up = soft(m, 1.6 * T) * 6 * T + np.exp(-((r - 14) / 2.2) ** 2) * 3 * T + np.exp(-(r / 5) ** 2) * 5 * T - np.exp(-((np.minimum(X, Y) - 11) / 1.2) ** 2) * (r > 24) * 2 * T
		o *= (1 - .5 * np.roll(soft(m, 3 * T), 4 * T, 0))[..., None]; o = o * (1 - m[..., None]) + np.array(brass) * m[..., None]; hm = hm * (1 - m) + up * m * .55; metal = np.maximum(metal, m)
	m = title[:, ::-1] if turned else title; # this side is seen from the back of the book, with the spine at the right: everything is mirrored, the words are not
	dist = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / T; up = soft(np.sqrt(np.minimum(dist, 3.0) * 3.0), .45 * T) * .62 * T + b * .55 * T; o *= (1 - .6 * np.clip(np.roll(soft(m, 1.3 * T), (int(1.6 * T), int(1.1 * T)), (0, 1)) * 1.3, 0, 1))[..., None]
	o = o * (1 - m[..., None]) + np.array(gold) * m[..., None]; hm = hm * (1 - m) + up * m; metal = np.maximum(metal, m); side = (lambda v: v[:, ::-1]) if turned else (lambda v: v); solid(name, side(o), side(hm), side(metal), side(.62 - .12 * b + .1 * line - .36 * metal))

def spine(files):
	w, h = 120 * T, H * T; base, b = leather(files, h, w); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / T; hm = b * T; metal = np.zeros((h, w), np.float32)
	for y in (70, 190, 330, 470, 610): band = np.clip(1.4 - np.abs(yy - y) / 9, 0, 1); hm += soft(band, 1.5 * T) * 7 * T; g = np.clip(1.6 - np.abs(np.abs(yy - y) - 15) / .8, 0, 1); metal = np.maximum(metal, g * .9)
	m = written(files, ['Sea', 'Legends'], 27, w, h, 60, 256, 25); metal = np.maximum(metal, m); hm += soft(m, .5 * T) * 1.2 * T; o = base * (1 - metal[..., None]) + np.array([.95, .66, .27]) * metal[..., None]; solid('spine', o, hm, metal, .62 - .12 * b - .36 * metal)

def ends():
	"""The blue marbled paper inside the covers."""
	h, w = 1080, 720; k = 1.5; y, x = np.mgrid[0:h, 0:w].astype(np.float32); u, v = ((cloud(h, w, 150 * k, s) - .5) * 190 * k for s in (71, 83)); a = cloud(h + 600, w + 600, 105 * k, 95, 6); a = cv2.remap(a, x + 300 + u, y + 300 + v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
	fine = cloud(h, w, 26 * k, 99); vein = np.exp(-((a - .52) / .035) ** 2) + .6 * np.exp(-((a - .70) / .02) ** 2); t = np.clip(a * 1.25 - .1, 0, 1)[..., None]
	o = np.array([.085, .215, .285]) * (1 - t) + np.array([.255, .450, .500]) * t; o = o * (1 + (fine - .5) * .16)[..., None] + vein[..., None] * np.array([.10, .13, .13]) * .55; dots = soft(np.random.default_rng(5).random((h, w)) > .9994, 1.6 * k) * 9; o *= (1 - np.clip(dots, 0, .35))[..., None]; save('ends.webp', o, 84)

if __name__ == '__main__':
	files = sys.argv[1]; which = sys.argv[2:] or ['paper', 'cover', 'ends']; os.makedirs(OUT, exist_ok=True)
	if 'paper' in which: paper(files)
	if 'cover' in which: cover(files, 'front', ['Sea', 'Legends'], 116, 348, 92, (.95, .68, .30), (.98, .72, .30), False, 9); cover(files, 'back', ['The End'], 82, 372, 0, (.72, .40, .20), (.80, .45, .22), True); spine(files)
	if 'ends' in which: ends()
