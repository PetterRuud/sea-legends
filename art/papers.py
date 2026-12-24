# The papers that fill the screen for "New graphics": the letter, the ship's log and the book at the start. Paper, wood, leather and ink are made here by number.
#   uv run --with numpy,scipy,opencv-python-headless,pillow python art/papers.py <folder> [letter log start board]
# writes game/data/papers/<name>.webp and, for the letter and the log, <name>_sides.webp with what a window wider than 16:9 shows besides: its right part, then its left.
# board_sides.webp is the wood beside a treasure map, which is 4:3 and lies on the same board (art/treasure_maps.py).
# <folder> is only for the book: ship.png and sea.png, both of the port's own models, made by art/papers_ship.py and art/papers_sea.gd.
# All places are pixels of the original's 640x480.
import os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'game', 'data'); OUT = os.path.join(DATA, 'papers'); FELL = os.path.join(HERE, 'fell_english.ttf')
S = 4.5; H = 2160; FULL = 3840; W = 5184; SIDE = (W - FULL) // 2; X0 = (W - 640 * S) / 2  # pixels for one of the original's; a picture for 16:9 and one for 2.4:1

def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)
def T(p): return np.asarray(p, float) * S + np.array([X0, 0])
def grid(h=H, w=W): return np.mgrid[0:h, 0:w].astype(np.float32)

def noise(h, w, cell, seed, sx=1.0):
	"""A wide picture has the same in its middle as one for 16:9 would have."""
	wide = w == W; base = FULL if wide else w; r = np.random.default_rng(seed); gh, gw = int(h / cell) + 4, int(base / (cell * sx)) + 4; g = r.standard_normal((gh, gw)).astype(np.float32); Y, X = grid(h, w); X = X / (cell * sx) + 1.3
	if wide: n = int(SIDE / (cell * sx)) + 3; e = np.random.default_rng(seed + 90001).standard_normal((gh, 2 * n)).astype(np.float32); g = np.hstack([e[:, :n], g, e[:, n:]]); X += n - SIDE / (cell * sx)
	return cv2.remap(g, X, Y / cell + 1.7, cv2.INTER_CUBIC) if g.shape[1] < 32000 else cv2.remap(g[:, :32000], X, Y / cell + 1.7, cv2.INTER_CUBIC)

def fbm(h, w, cell, seed, octaves=5, gain=.5, sx=1.0):
	s = np.zeros((h, w), np.float32); a = 1.; t = 0
	for i in range(octaves):
		if cell / 2 ** i < 1: break
		s += a * noise(h, w, cell / 2 ** i, seed + i * 17, sx); t += a * a; a *= gain
	return s / np.sqrt(t) * 1.3

def shade_of(z, strength, light=(-.6, -.75)):  # light on a sheet with heights z in pixels
	gy, gx = np.gradient(z); n = np.sqrt(1 + (gx * strength) ** 2 + (gy * strength) ** 2); l = np.array([light[0], light[1], 1.1]); l /= np.linalg.norm(l); return (l[2] - gx * strength * l[0] - gy * strength * l[1]) / n / l[2]

def paper(h, w, seed=1, light='f3e8c4', dark='c79f63', spots=1.):
	"""An old sheet: fibres, clouds of age, small spots."""
	t = np.clip(.16 + .13 * fbm(h, w, 900, seed, 6) + .05 * fbm(h, w, 160, seed + 3, 5), 0, 1); p = mix(rgb(light)[None, None], rgb(dark)[None, None], t); fib = noise(h, w, 2.6, seed + 20, 9) + noise(h, w, 22, seed + 21, .12)
	grain = np.random.default_rng(seed + 5).standard_normal((h, w)).astype(np.float32); grain = cv2.GaussianBlur(grain, (0, 0), 1.1) * 2.2; p = p * (1 + .011 * fib + .012 * grain)[..., None]
	return mix(p, p * rgb('b98a52'), smooth(2.45, 3.3, noise(h, w, 14, seed + 31) + .35 * noise(h, w, 300, seed + 32)) * spots * .55).astype(np.float32)

def catmull(p, step=4.):
	p = np.asarray(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
	for i in range(1, len(q) - 2): a, b, c, d = q[i - 1:i + 3]; n = max(2, int(np.hypot(*(c - b)) / step)); t = np.linspace(0, 1, n, endpoint=False)[:, None]; out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
	out.append(p[-1:]); return np.vstack(out)

def fixed(p): return np.round(np.asarray(p) * 16).astype(np.int32)
def filled(poly, h=H, w=W): m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [fixed(poly)], 255, cv2.LINE_AA, 4); return m
def thin(mask, q, width, value=255):  # a line that ends in a point
	for i, (a, b) in enumerate(zip(q, q[1:])): cv2.line(mask, tuple(map(int, fixed(a))), tuple(map(int, fixed(b))), value, max(1, int(width * (1 - i / len(q)))), cv2.LINE_AA, 4)

def wood(seed=3, h=H, w=W, base='b8704c'):  # a reddish board with the grain along it, as behind the original's papers
	g = fbm(h, w, 42, seed, 4, .6, sx=26); f = noise(h, w, 3.2, seed + 9, sx=70) + .7 * noise(h, w, 7, seed + 10, sx=45); big = fbm(h, w, 520, seed + 2, 3, .5, sx=2.2); pores = smooth(1.35, 2.3, noise(h, w, 2.6, seed + 14, sx=22) + .35 * noise(h, w, 30, seed + 15, sx=6))
	wave = np.sin((grid(h, w)[0] / 38 + fbm(h, w, 300, seed + 5, 3, .5, sx=5) * 2.6).astype(np.float32)) * .5; c = rgb(base)[None, None] * (1 + .034 * g + .024 * f + .040 * big + .022 * wave)[..., None]
	return np.clip(mix(mix(c, c * rgb('c9907a'), np.clip(.35 * wave + .3 * g, 0, 1) * .3), c * rgb('8a5a48'), pores * .22), 0, 1).astype(np.float32)

def rag(poly, seed, rough=9, step=3.):  # an outline of torn paper: these points, joined softly, with small and smaller teeth
	p = np.vstack([poly, poly[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = int(d[-1] / step); s = np.linspace(0, d[-1], n, endpoint=False); q = np.stack([np.interp(s, d, p[:, i]) for i in (0, 1)], 1); r = np.random.default_rng(seed)
	t = np.roll(q, -1, 0) - np.roll(q, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-6; o = np.zeros(n)
	for c, a in ((160, 1.), (60, .7), (22, .42), (9, .22)): m = max(4, int(n * step / c)); k = r.standard_normal(m); o += a * np.interp(np.linspace(0, m, n, endpoint=False), np.arange(m + 1), np.r_[k, k[0]])
	return q + np.stack([t[:, 1], -t[:, 0]], 1) * (o * rough)[:, None]

def creases(h, w, n, seed):  # a sheet that was crumpled once: many small faces that meet in soft lines
	r = np.random.default_rng(seed); q = 3; Y, X = np.mgrid[0:h:q, 0:w:q].astype(np.float32); X += cv2.resize(noise(h // 8, w // 8, 28, seed + 1), (X.shape[1], X.shape[0])) * 16; Y += cv2.resize(noise(h // 8, w // 8, 28, seed + 2), (X.shape[1], X.shape[0])) * 16; z = np.zeros(X.shape, np.float32)
	for i in range(n):
		a = r.uniform(0, np.pi); x, y = r.uniform(.05, .95) * FULL + SIDE, r.uniform(.05, .95) * h; L = r.uniform(120, 620); u = (X - x) * np.cos(a) + (Y - y) * np.sin(a); v = -(X - x) * np.sin(a) + (Y - y) * np.cos(a) + 20 * np.sin(u / L * r.uniform(1, 4)); f = np.exp(-(u / L) ** 4); s = r.uniform(8, 22) * (1 if r.random() < .5 else -1); z += s * f * np.exp(-np.abs(v) / r.uniform(24, 90)); r.uniform(.3, 1)
	return cv2.resize(z, (w, h), interpolation=cv2.INTER_CUBIC)

def lay(bg, p, a, off=(14, 20), blur=20, strength=.55):  # a sheet on the wood with its shadow
	s = np.roll(np.roll(cv2.GaussianBlur(a, (0, 0), blur), off[1], 0), off[0], 1); t = np.roll(np.roll(cv2.GaussianBlur(a, (0, 0), 4), 5, 0), 4, 1); return mix(bg * (1 - strength * s)[..., None] * (1 - .35 * t)[..., None], p, a)

def over(im, rgba, x, y):  # with its middle at x, y
	h, w = rgba.shape[:2]; x0, y0 = int(round(x - w / 2)), int(round(y - h / 2)); a, b = max(0, x0), max(0, y0); c, d = min(im.shape[1], x0 + w), min(im.shape[0], y0 + h)
	if c > a and d > b: p = rgba[b - y0:d - y0, a - x0:c - x0]; im[b:d, a:c] = mix(im[b:d, a:c], p[..., :3], p[..., 3])

def smaller(rgba, w, h):  # colours do not run over the edge
	q = rgba.astype(np.float32).copy(); q[..., :3] *= q[..., 3:]; q = cv2.resize(q, (w, h), interpolation=cv2.INTER_AREA if w < rgba.shape[1] else cv2.INTER_CUBIC); q[..., :3] /= np.maximum(q[..., 3:], 1e-3); return np.clip(q, 0, 1)

def write_webp(im, name, quality=92):
	os.makedirs(OUT, exist_ok=True); a = (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(a).save(os.path.join(OUT, name + '.webp'), quality=quality, method=6); print(name, a.shape[1], a.shape[0], os.path.getsize(os.path.join(OUT, name + '.webp')))

def save(im, name, quality=92):
	if im.shape[1] == W: write_webp(im[:, SIDE:-SIDE], name, quality); write_webp(np.hstack([im[:, -SIDE:], im[:, :SIDE]]), name + '_sides', quality)
	else: write_webp(im, name, quality)

def board(): w = wood(); n = int(SIDE + 480); return np.hstack([w[:, -n:], w[:, :n]])

# --- the letter
LETTER = [(18,14),(60,12),(140,14),(240,13),(330,15),(430,13),(520,14),(600,13),(625,16),(622,30),(612,52),(608,90),(611,130),(607,190),(612,260),(618,310),(616,360),(620,420),(618,450),(604,466),(560,467),(480,468),(380,466),(280,469),(180,467),(80,467),(26,466),(17,460),(25,430),(33,380),(34,330),(31,270),(29,200),(26,150),(19,100),(22,60),(26,34)]

def letter(seed=31):
	q = rag(T(LETTER), seed, 6); m = filled(q); d = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5) / S; p = paper(H, W, seed, 'fbf3da', 'e0c08a', .7); z = creases(H, W, 14, seed + 3); n = fbm(H, W, 260, seed + 4, 5); n2 = fbm(H, W, 60, seed + 5, 4)
	p = mix(p, p * rgb('e0ae6c'), np.clip(np.exp(-(d + 5 * n) / 17), 0, 1) * .62); p = mix(p, p * rgb('9a6632'), np.clip(np.exp(-(d + 1.2 * n2) / 2.6), 0, 1) * .62); r = np.random.default_rng(seed); t = np.zeros((H, W), np.uint8); c = q.mean(0)
	for i in np.linspace(0, len(q) - 1, 44): a = q[int(i)]; v = c - a; v /= np.hypot(*v); L = r.uniform(8, 34) * S; u = np.array([-v[1], v[0]]); thin(t, catmull([a - v * 4, a + v * L * .5 + u * r.normal() * 14, a + v * L + u * r.normal() * 34], 2.), r.uniform(3, 6))  # small tears
	ts = t.astype(np.float32) / 255; lift = np.exp(-d / 9) * 22 * (1 + .5 * n) + z * .30 + noise(H, W, 300, seed + 7) * 6; lit = shade_of(cv2.GaussianBlur(lift.astype(np.float32), (0, 0), 2), .055)
	return lay(wood(), np.clip(p * (1 + (lit - 1) * .9)[..., None] * (1 - .62 * ts)[..., None], 0, 1), m.astype(np.float32) / 255, (16, 22), 20, .6)

# --- the ship's log: the right page of an open book, seen a little from below
def log(seed=21):
	im = wood(); Y, X = grid(); x = (X - X0) / S; y = Y / S; ax = (np.arange(W) - X0) / S; col = y[:, :1]; f = lambda pts: np.interp(ax, *np.array(catmull(pts, .5)).T).astype(np.float32)
	top = f([(24,60),(27,50),(38,38),(60,31),(100,28),(180,28),(260,32),(340,40),(430,47),(520,48),(572,41)]); bot = f([(24,424),(40,408),(70,398),(130,395),(200,399),(290,407),(380,416),(470,422),(558,424)]); by = f([(24,434),(80,436),(200,440),(330,444),(460,448),(612,453)])
	right = 570 + 1.6 * noise(H, 1, 60, seed)[:, :1] + .9 * noise(H, 1, 14, seed + 1)[:, :1] - (col - 240) * .022 + 4 * np.exp(-((col - 46) / 8) ** 2); far = -(X0 / S) - 20; out = lambda q: filled(T(q)).astype(np.float32) / 255
	cover = [(far,76),(20,60),(570,52),(626,60),(617,452),(612,455),(330,447),(60,443),(58,447),(far,451)]; s = cv2.GaussianBlur(out([(a + 5, b + 8) for a, b in cover]), (0, 0), 26); im = im * (1 - .62 * s)[..., None]; im = mix(im, rgb('5a2416') * (1 + .10 * fbm(H, W, 30, seed + 3, 4))[..., None], out(cover))
	# the leaves from the side, on the right and below: thin lines light and dark
	r = np.random.default_rng(seed); rows = lambda sigma, much: cv2.GaussianBlur(r.standard_normal((1, 200)).astype(np.float32), (0, 0), sigma)[0] * much; rows(.8, 1); u = x - 565 - (y - 50) * -.018; v = np.clip(u / 45, 0, 1); jag = noise(H, W, 12, seed + 5, sx=.12); jj = noise(H, W, 50, seed + 6, sx=.05)
	lf = rgb('b88a58') * (1 + .26 * np.interp(np.clip(u + .35 * jag + .5 * jj, 0, 48) * 4, np.arange(200), rows(.7, 2.0))).astype(np.float32)[..., None]; lf = lf * (1.08 - .55 * v)[..., None] * (1 - .30 * smooth(.5, 2., noise(H, W, 90, seed + 8, sx=.2)))[..., None]; im = mix(im, lf, out([(560,44),(576,50),(590,54),(612,58),(604,448),(556,442)]))
	a, b = np.linspace(20, 560, 80), np.linspace(600, 20, 80); below = np.vstack([np.stack([a, np.interp(a, ax, bot) - 4], 1), [(606,436),(606,451)], np.stack([b, np.interp(b, ax, by)], 1)]); t = np.clip((y - bot[None]) / np.maximum(by - bot, 1)[None], 0, 1); k = t * 26 + .30 * noise(H, W, 30, seed + 9, sx=14)
	lb = rgb('a87a48') * (1 + .30 * np.interp(np.clip(k, 0, 26) * 7, np.arange(200), rows(.8, 1.9))).astype(np.float32)[..., None]; im = mix(im, lb * (1.0 - .52 * t)[..., None] * (1 - .45 * np.exp(-(x - 24) / 14))[..., None], out(below))
	# the page is round at the left, where it comes out of the middle
	p = paper(H, W, seed, 'fcf3d6', 'e2c48c', .6); d = x - 24; n = fbm(H, W, 220, seed + 11, 4); p = mix(p, p * rgb('eab46e'), np.clip(np.exp(-((d + 4 * n) / 62) ** 2), 0, 1) * .95); bend = np.interp(d, [0, 6, 16, 34, 60, 110, 560], [.42, .66, .86, .95, 1.0, 1.04, 1.0]).astype(np.float32); eT = y - top[None]; eB = bot[None] - y; eR = right - x
	e = np.minimum(np.minimum(eT, eB), eR) + .6 * n; p = p * bend[..., None]; p = mix(p, p * rgb('cf9a58'), np.exp(-np.clip(e, 0, None) / 7) * .65); p = mix(p, p * rgb('7a4a22'), np.exp(-np.clip(e, 0, None) / 1.5) * .6)
	rg = .5 * noise(H, W, 9, seed + 12) + .8 * noise(H, W, 34, seed + 13); mk = smooth(-.2, .2, eT + .35 * rg) * smooth(-.2, .2, eB + .35 * rg) * smooth(-.2, .2, eR + .5 * rg) * smooth(-.2, .2, d); im = im * (1 - .45 * np.roll(np.roll(cv2.GaussianBlur(mk, (0, 0), 10), 12, 0), 10, 1) * (1 - mk))[..., None]; tears = np.zeros((H, W), np.uint8)
	for yy, L in ((58,16),(76,24),(134,9),(203,26),(258,28),(322,16),(383,18),(400,14)): thin(tears, T(catmull([(575 - (yy - 240) * .022, yy + r.normal()), (575 - L * .5, yy + 2 + r.normal()), (570 - L, yy + 3 + 3 * r.normal())], .6)), 5)
	for xx, L in ((60,16),(105,10),(190,9),(290,8),(420,9),(500,14),(535,18)): b0 = np.interp(xx, ax, top); thin(tears, T(catmull([(xx, b0 - 1), (xx - 2 + r.normal(), b0 + L * .5), (xx - 6 + 2 * r.normal(), b0 + L)], .6)), 4, 200)
	ts = tears.astype(np.float32) / 255; im = mix(im, p * (1 - .75 * ts)[..., None] * (1 + .10 * np.roll(np.roll(ts, 4, 0), 3, 1))[..., None], mk)
	# the end of the left page
	dl = 24 - x; lm = smooth(-.2, .2, dl - .5) * smooth(-.2, .2, y - np.interp(ax, [far, -10, 12, 24], [27, 44, 52, 66])[None]) * smooth(-.2, .2, np.interp(ax, [far, 0, 24], [401, 418, 430])[None] - y); q = paper(H, W, seed + 30, 'fcf0cf', 'deb478', .6) * np.interp(dl, [0, 5, 14, 40, 140], [.40, .64, .86, .97, 1.]).astype(np.float32)[..., None]
	return np.clip(mix(im, mix(q, q * rgb('eab46e'), np.exp(-(np.clip(dl, 0, None) / 45) ** 2) * .95), lm), 0, 1)

# --- the book at the start
class Pen:
	def __init__(s, seed=4): s.m = np.zeros((H * 2, FULL * 2), np.uint8); s.r = np.random.default_rng(seed); s.k = 2 * S
	def line(s, p, w=1., ends=(.35, 1, .9, .3), shake=0.):
		q = catmull(p, .45); n = len(q); j = [np.interp(np.arange(n), np.linspace(0, n, max(3, n // 9)), s.r.standard_normal(max(3, n // 9))) * shake for _ in (0, 1)]; q = ((q + np.stack(j, 1)) * S + [480, 0]) * 2
		wd = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(ends)), ends) * w * s.k * (1 + .10 * np.interp(np.arange(n), np.linspace(0, n, max(3, n // 7)), s.r.standard_normal(max(3, n // 7))))
		for i in range(n - 1): v = max(1, (wd[i] + wd[i + 1]) / 2); cv2.line(s.m, tuple(map(int, fixed(q[i]))), tuple(map(int, fixed(q[i + 1]))), 255, max(1, int(round(v))), cv2.LINE_AA, 4)
	def ink(s): return cv2.resize(s.m, (FULL, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def ornament(pen, cx, cy, up=1, w=.62):  # two lines that end in leaves, a lily in the middle; up: 1 at the top of a page, -1 at its foot
	for m in (-1, 1):
		L = lambda q, k=1., e=(.8, 1, 1, .8): pen.line([(cx + m * x, cy + up * y) for x, y in q], w * k, e)
		L([(2,2.5),(5,-4.5),(11,-10.5),(19,-12),(26,-10),(30.5,-5.5),(31.5,-.8)]); L([(3.2,4),(8,-3.5),(14,-7.2),(21,-7),(26,-3),(29,3.5),(32,6.5)], .9); L([(31.5,-.8),(33,-2.6),(34.5,-4.2)], .8); L([(31.5,-.8),(31.6,-3.),(31.2,-6.)], .8); L([(31.5,-4.2),(56,-4.2),(82,-4.2)], 1.05, (1, 1, 1)); L([(32,4.2),(56,4.2),(84,4.2)], 1.05, (1, 1, 1)); L([(32,6.8),(32,4.2),(34,4.2)], .8)
		L([(82,-4.2),(82.4,-8),(83.5,-12.4)]); L([(83.5,-12.4),(86,-7.5),(92,-4),(97,-3.6)], .9); L([(84,4.2),(83.2,8.5),(86,13.5),(93,17.4),(102,18),(110,16.2)], 1.1, (.7, 1, 1.2, 1)); L([(86,5.),(87.5,9.5),(92,13.6),(99,15.2),(107,13)], .7)
		L([(110,16.2),(117,13),(121,7),(121.5,1),(119,-4),(114,-6),(109.5,-4),(108.5,.5),(111,3.4),(114.4,2.6),(114.6,-.4),(112.4,-1.2)], 1.05, (1, 1.1, 1, .8, .6)); L([(97,-3.6),(100.6,-6.8),(100.5,-11),(104,-8.8),(106,-11.6),(108.4,-8.8),(112.4,-10.8),(113.4,-8),(118,-8.4),(117.6,-5.4),(122,-4),(120.4,-1.2),(124.6,1.6),(121.8,3.6),(124.4,7.4),(120.8,8.8)], .85, (.8, 1, 1, .7))
		L([(107,13),(112,9.4),(115,5)], .6, (1, .8, .3)); L([(101,14.6),(108,10),(110.6,5.4)], .55, (1, .8, .3)); L([(97,-3.6),(101,-1),(103.6,3.4),(103,8.4),(99.6,11.6)], .75, (1, 1, .4)); L([(103.6,3.4),(106,6),(109,6.4)], .55, (1, .4)); L([(100.8,-4.6),(104.4,-2.4),(107,1.6)], .55, (1, .4)); L([(104,-8.6),(106,-6),(108.6,-5)], .5, (1, .4))
		L([(0,20),(2.4,13),(2.7,7.5),(1.2,2.4),(0,-1.2)], 1., (.6, 1, 1, .6)); L([(1.7,8.6),(4.2,3.4),(8.4,2.4),(11,5),(10,8.6),(7,8.8),(6.8,6.4)], .95, (1, 1.1, .9, .5)); L([(1.9,10.4),(5,11.2),(6.2,13.6)], .8, (1, .8, .4))

def picture(folder, h=int(218 * S), w=int(272 * S)):  # our sea, sky and coast, and our ship in front
	o = cv2.imread(os.path.join(folder, 'sea.png'))[..., ::-1]; o = cv2.resize(o, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
	o = mix(o, o * np.array([.94, .90, .87], np.float32), smooth(.05, .25, o[..., 2] - o[..., 0]) * (grid(h, w)[0] > h * .57))  # the sea a little calmer
	q = np.asarray(Image.open(os.path.join(folder, 'ship.png')).convert('RGBA')).astype(np.float32) / 255; ys, xs = np.where(q[..., 3] > .3); q = q[max(0, ys.min() - 2):ys.max() + 1, max(0, xs.min() - 2):xs.max() + 3]; f = h * .60 / q.shape[0]; q = smaller(q, int(q.shape[1] * f), int(q.shape[0] * f)); fade = np.ones(q.shape[0], np.float32); fade[-16:] = np.linspace(1, 0, 16) + .12 * np.random.default_rng(2).random(16); q[..., 3] *= np.clip(fade, 0, 1)[:, None]; q[..., :3] = np.clip(q[..., :3] * np.array([1.14, 1.10, 1.04], np.float32), 0, 1)
	x, y = w * .52, h * .735; m = cv2.flip(q, 0)[:int(h * .20)]; yy, xx = grid(*m.shape[:2]); m = cv2.remap(m, xx + 6 * np.sin(yy / 7) + 4 * np.sin(yy / 3.1), yy, cv2.INTER_LINEAR); m = np.dstack([m[..., :3] * rgb('2a6078') * 1.6, m[..., 3] * np.linspace(.5, 0, m.shape[0])[:, None]]).astype(np.float32); over(o, m, x, y + m.shape[0] / 2 - 12); over(o, q, x, y - q.shape[0] / 2)
	return np.clip(o, 0, 1)

def start(folder, seed=11):
	Y, X = grid(H, FULL); x = (X - 480) / S; y = Y / S; p = paper(H, FULL, seed, 'a7ad95', '7d8a62', .5); n = cv2.GaussianBlur(fbm(H, FULL, 700, seed + 1, 3), (0, 0), 40); n2 = cv2.GaussianBlur(fbm(H, FULL, 420, seed + 2, 3), (0, 0), 34)
	p = mix(p, p * rgb('b8dcd2') * 1.12, smooth(.2, 1., np.exp(-((x - 500) / 170) ** 2 - ((y - 90) / 150) ** 2) + .12 * n) * .8); p = mix(p, p * rgb('d2cf94') * 1.02, smooth(.2, 1.1, np.exp(-((x - 30) / 150) ** 2 - ((y - 440) / 160) ** 2) + .15 * n) * .7); p = mix(p, p * rgb('b9b48e'), smooth(-.3, 2.2, n2) * .42)
	L, R, G, top, B = -52, 692, 322, 3, 477; w = noise(1, H + FULL, 30, 3)[0][:FULL] * .25; edge = np.minimum(np.minimum(x - L, R - x), np.minimum(y - top - w[None], B - w[None] - y)); d = np.abs(x - G)
	# each page is round towards the middle, where it goes down between the covers
	bend = 1 - .46 * np.exp(-d / 9.) - .20 * np.exp(-d / 34.) + .05 * np.exp(-((d - 62) / 40) ** 2); side = np.where(x < G, 1 - .10 * np.exp(-d / 60), 1 + .05 * np.exp(-((d - 30) / 30) ** 2)); e = 1 - .30 * np.exp(-np.clip(edge, 0, None) / 7) - .14 * np.exp(-np.clip(edge, 0, None) / (26 + 6 * n)); p = p * (bend * side * e)[..., None]
	p = mix(p, p * rgb('6f7a3e'), np.exp(-np.clip(edge, 0, None) / 14) * .45); p = mix(p, np.ones_like(p) * rgb('0d0c0a'), (np.abs(x - G) < .5).astype(np.float32) * .6); pen = Pen()
	for cx in (164, 477): ornament(pen, cx, 38, 1); ornament(pen, cx, 439, -1)
	ink = pen.ink(); i = np.clip(ink * (1 - .16 * np.clip(.5 + .5 * fbm(H, FULL, 60, 9, 4), 0, 1.6)) + .16 * cv2.GaussianBlur(ink, (0, 0), 2.2), 0, 1) * .95; p = mix(p, rgb('15140f') * (.75 + .25 * p), i); im = p * smooth(-.3, .3, edge)[..., None]
	pic = picture(folder); x0, y0 = int(480 + 341 * S), int(131.5 * S); h, w_ = pic.shape[:2]; s = np.zeros((H, FULL), np.float32); s[y0 - 4:y0 + h + 4, x0 - 4:x0 + w_ + 4] = 1; im = im * (1 - .45 * cv2.GaussianBlur(s, (0, 0), 9))[..., None]; im[y0 - 5:y0 + h + 5, x0 - 5:x0 + w_ + 5] = rgb('0e0d0c'); im[y0:y0 + h, x0:x0 + w_] = pic
	return im

if __name__ == '__main__':
	for name in sys.argv[2:] or ['letter', 'log', 'start', 'board']: save({'letter': letter, 'log': log, 'start': lambda: start(sys.argv[1]), 'board': board}[name](), name + ('_sides' if name == 'board' else ''))
