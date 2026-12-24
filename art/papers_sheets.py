# Five kinds of old paper by number, for the treasure maps of "New graphics" (art/treasure_maps.py): scroll, folded, parchment, crumpled, burnt.
# Nothing is loaded. Places are pixels of the original's screen of 640x480; the pictures have S pixels for one of them. Colours are 0..1.
import cv2
import numpy as np

S = 4.5; W, H = 2880, 2160

def rgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

def noise(h, w, cell, seed, sx=1.0):
	g = np.random.default_rng(seed).standard_normal((int(h / cell) + 4, int(w / (cell * sx)) + 4)).astype(np.float32); y, x = np.mgrid[0:h, 0:w].astype(np.float32)
	return cv2.remap(g, x / (cell * sx) + 1.3, y / cell + 1.7, cv2.INTER_CUBIC)

def cloud(h, w, cell, seed, parts=5, gain=.5, sx=1.0):
	s = np.zeros((h, w), np.float32); a = 1.0; t = 0
	for i in range(parts):
		if cell / 2 ** i < 1: break
		s += a * noise(h, w, cell / 2 ** i, seed + i * 17, sx); t += a * a; a *= gain
	return s / np.sqrt(t) * 1.3

def soft(a, s): return cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)
def fade(d, k): return np.exp(-np.clip(d, 0, None) / k)

def nums(s):
	"""Points, given as a list or written as 'x y x y ...'."""
	return np.array(s.split() if isinstance(s, str) else s, float).reshape(-1, 2)

def curve(p, gap=4.0):
	"""A soft line through the points."""
	p = nums(p); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
	for i in range(1, len(q) - 2):
		a, b, c, d = q[i - 1:i + 3]; t = np.linspace(0, 1, max(2, int(np.hypot(*(c - b)) / gap)), endpoint=False)[:, None]
		out.append(.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
	return np.vstack(out + [p[-1:]])

class Box:
	"""Where a sheet lies: its own measures are those of `base` (x0, y0, x1, y1); a map can have it a little larger, elsewhere, or as in a mirror."""
	def __init__(self, base, at=None, mirror=False):
		at = at or base; self.sx = (at[2] - at[0]) / (base[2] - base[0]); self.sy = (at[3] - at[1]) / (base[3] - base[1]); self.b, self.a, self.m = base, at, mirror
	def px(self, p):
		p = np.asarray(p, float).reshape(-1, 2); x = (self.b[0] + self.b[2] - p[:, 0]) if self.m else p[:, 0]
		return np.stack([((x - self.b[0]) * self.sx + self.a[0]) * S, ((p[:, 1] - self.b[1]) * self.sy + self.a[1]) * S], 1)
	def back(self):
		y, x = np.mgrid[0:H, 0:W].astype(np.float32); x = (x / S - self.a[0]) / self.sx + self.b[0]; y = (y / S - self.a[1]) / self.sy + self.b[1]
		return (self.b[0] + self.b[2] - x if self.m else x), y

def area(q, blur=0):
	m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.asarray(q) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); m = m.astype(np.float32) / 255
	return soft(m, blur) if blur else m

def torn(q, seed, rough=9, gap=3.0):
	"""An outline of torn paper: our points, with small and smaller teeth."""
	p = np.vstack([q, q[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; n = int(d[-1] / gap); s = np.linspace(0, d[-1], n, endpoint=False); q = np.stack([np.interp(s, d, p[:, i]) for i in (0, 1)], 1); r = np.random.default_rng(seed)
	t = np.roll(q, -1, 0) - np.roll(q, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-6; o = np.zeros(n)
	for c, a in ((160, 1.0), (60, .7), (22, .42), (9, .22)): m = max(4, int(n * gap / c)); k = r.standard_normal(m); o += a * np.interp(np.linspace(0, m, n, endpoint=False), np.arange(m + 1), np.r_[k, k[0]])
	return q + np.stack([t[:, 1], -t[:, 0]], 1) * (o * rough)[:, None]

def cracks(ways, seed, wide=5.0):
	"""Thin tears that begin wide at the edge. Pixels."""
	m = np.zeros((H, W), np.uint8); r = np.random.default_rng(seed)
	for p in ways:
		q = curve(p, 3.0); j = np.interp(np.arange(len(q)), np.linspace(0, len(q), 9), r.standard_normal(9)) * 2.5; q = q + j[:, None] * [.7, .7]; v = wide * r.uniform(.6, 1.2)
		for i in range(len(q) - 1): cv2.line(m, tuple(int(c * 16) for c in q[i]), tuple(int(c * 16) for c in q[i + 1]), 255, max(1, int(round(v * (1 - i / len(q))))), cv2.LINE_AA, 4)
	return m.astype(np.float32) / 255

def lit(z, k, light=(-.6, -.75, 1.1)):
	"""Light from the upper left on a sheet with these heights in pixels; 1 where it is flat."""
	gy, gx = np.gradient(z.astype(np.float32)); l = np.array(light, np.float32); l /= np.linalg.norm(l); n = np.sqrt(1 + (gx * k) ** 2 + (gy * k) ** 2); return (-gx * k * l[0] - gy * k * l[1] + l[2]) / n / l[2]

def paper(seed, light, dark, spots=1.0):
	"""An old sheet: fibres, cloudy ageing, small spots."""
	t = np.clip(.16 + .13 * cloud(H, W, 900, seed, 6) + .05 * cloud(H, W, 160, seed + 3), 0, 1); p = mix(rgb(light)[None, None], rgb(dark)[None, None], t)
	fib = noise(H, W, 2.6, seed + 20, 9) + noise(H, W, 22, seed + 21, .12); grain = soft(np.random.default_rng(seed + 5).standard_normal((H, W)), 1.1) * 2.2; p = p * (1 + .011 * fib + .012 * grain)[..., None]
	return mix(p, p * rgb('b98a52'), step(2.45, 3.3, noise(H, W, 14, seed + 31) + .35 * noise(H, W, 300, seed + 32)) * spots * .55).astype(np.float32)

def creases(n, seed, spread=1.0):
	"""A sheet that was crumpled once: heights, and the lines where it was bent."""
	r = np.random.default_rng(seed); q = 3; y, x = np.mgrid[0:H:q, 0:W:q].astype(np.float32); x += cv2.resize(noise(H // 8, W // 8, 28, seed + 1), x.shape[::-1]) * 16; y += cv2.resize(noise(H // 8, W // 8, 28, seed + 2), x.shape[::-1]) * 16; z = np.zeros(x.shape, np.float32); l = z.copy()
	for _ in range(n):
		a = r.uniform(0, np.pi); u = (x - r.uniform(.05, .95) * W) * np.cos(a) + (y - r.uniform(.05, .95) * H) * np.sin(a); a += np.pi / 2; v = (x - r.uniform(.05, .95) * W) * np.cos(a) + (y - r.uniform(.05, .95) * H) * np.sin(a); k = r.uniform(120, 620) * spread
		v = v + 20 * np.sin(u / k * r.uniform(1, 4)); f = np.exp(-(u / k) ** 4); z += r.uniform(8, 22) * (1 if r.random() < .5 else -1) * f * np.exp(-np.abs(v) / r.uniform(24, 90)); l = np.maximum(l, f * np.exp(-(v / 2.4) ** 2) * r.uniform(.3, 1))
	return cv2.resize(z, (W, H), interpolation=cv2.INTER_CUBIC), cv2.resize(l, (W, H), interpolation=cv2.INTER_CUBIC)

def wood(seed=3):
	"""The reddish board below every paper. It is made 3840 wide and cut, so that a picture of the same board can go on at both sides of a wide screen."""
	w = 3840; g = cloud(H, w, 42, seed, 4, .6, 26); f = noise(H, w, 3.2, seed + 9, 70) + .7 * noise(H, w, 7, seed + 10, 45); big = cloud(H, w, 520, seed + 2, 3, .5, 2.2); pores = step(1.35, 2.3, noise(H, w, 2.6, seed + 14, 22) + .35 * noise(H, w, 30, seed + 15, 6)); wave = np.sin((np.arange(H)[:, None] / 38 + cloud(H, w, 300, seed + 5, 3, .5, 5) * 2.6).astype(np.float32)) * .5
	c = rgb('b8704c')[None, None] * (1 + .034 * g + .024 * f + .040 * big + .022 * wave)[..., None]; c = mix(c, c * rgb('c9907a'), np.clip(.35 * wave + .3 * g, 0, 1) * .3); c = mix(c, c * rgb('8a5a48'), pores * .22); return np.clip(c, 0, 1)[:, 480:3360].astype(np.float32)

def lay(board, p, a, off=(16, 22), blur=20, strength=.58):
	"""A sheet on the board, with its shadow."""
	move = lambda m, x, y: np.roll(np.roll(m, y, 0), x, 1); return mix(board * (1 - strength * move(soft(a, blur), *off))[..., None] * (1 - .35 * move(soft(a, 4), 4, 5))[..., None], p, a)

# ---- the five papers. Each gives colour and how much of the board it covers.

TORN = nums('70 28 80 25.5 130 26 180 27 187 33 188 52 184 70 177 83 182 73 189.5 57 191 40 193 28 250 27 330 28 362 29 370 33 385 32.5 393 29 440 30 480 30 514 31 527 38 545 38 557 31 566 37 568 50 561 64 561 80 568 97 570 130 569 180 559 186.5 543 186 558 189.5 567 197 568 260 570 330 567 400 566 438 556 451 544 456 500 453 470 452 440 455 420 452.5 402 456 394 447 389 430 384 403 386 428 391 448 393 456 360 451 345 446 330 447 300 451 285 447 270 455.5 243 455.5 237 445 231 439 221 443 217 450 195 452 110 455 97 453 84 444 75 434 70 420 69 330 70 250 69 200 70 150 71 143 85 125 100 114 114 110 106 109 90 114 78 112 73 100 70 70')
TORN_BOX = (69, 25, 571, 456)

def burnt(at, mirror=False, seed=5, stain=360, bends=46):
	"""White and crumpled, burnt at the edges, with an old stain from top to foot."""
	b = Box(TORN_BOX, at, mirror); m = area(torn(b.px(TORN), seed, 6)); d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5); p = paper(seed, 'fcf6e8', 'e6cda2', .3); z, l = creases(bends, seed + 3); n1 = cloud(H, W, 150, seed + 7, 5, .6); n2 = cloud(H, W, 34, seed + 8, 4, .6); xx, yy = b.back()
	p = mix(p, p * rgb('a8794a'), np.clip(l * .40 * (.6 + .5 * n1), 0, 1)); p = mix(p, p * rgb('b9bcc0'), step(.9, 2.0, cloud(H, W, 420, seed + 11) + .35 * n2) * .17)
	p = mix(p, p * rgb('f3c682'), np.clip(np.exp(-((xx - stain + n1 * 7) / 25) ** 2) * (.60 + .25 * n1 + .12 * n2), 0, 1) * .55)
	k = d - (n1 * 13 + n2 * 7) * .8; reach = 22 + 26 * step(-.4, 1.6, cloud(H, W, 380, seed + 21, 3)); p = mix(p, p * rgb('d79a55'), fade(k, reach * 1.9) * .78); p = mix(p, p * rgb('7a4420'), fade(k, reach * .55) * .92); p = mix(p, np.ones_like(p) * rgb('1a100a'), step(5, -3, k + n2 * 3 - reach * .02) * .95)
	a = lit(z + soft(np.random.default_rng(seed).standard_normal((H, W)), 1.6) * .5, .050); c = lit(-np.exp(-d / 60) * 18, .055); return np.clip(p * (1 + (a - 1) * .95)[..., None] * (1 + (c - 1) * .55)[..., None], 0, 1), m

def facets(n, seed, stretch=1.0):
	"""The faces of a sheet that was a ball once: each has its own light, which runs from fold to fold; and the folds."""
	from scipy.spatial import Delaunay
	r = np.random.default_rng(seed); k = 2; q = np.stack([r.uniform(-.15, 1.15, n) * W, r.uniform(-.15, 1.15, n) * H], 1) / k; y, x = np.mgrid[0:H // k, 0:W // k].astype(np.float32); z = np.zeros(x.shape, np.float32); e = np.zeros(x.shape, np.uint8)
	for t in Delaunay(q * [1, stretch]).simplices:
		v = q[t]; c = v.mean(0); u = v[r.integers(3)] - c; u /= np.hypot(*u) + 1e-6; far = np.abs((v - c) @ u).max(); base = r.normal() * .42; run = r.uniform(.15, .85); i = np.round(v).astype(np.int32); x0, y0 = np.maximum(i.min(0) - 1, 0); x1, y1 = np.minimum(i.max(0) + 2, [W // k, H // k])
		if x1 <= x0 or y1 <= y0: continue
		f = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillConvexPoly(f, i - [x0, y0], 1); d = ((x[y0:y1, x0:x1] - c[0]) * u[0] + (y[y0:y1, x0:x1] - c[1]) * u[1]) / far; g = f > 0; z[y0:y1, x0:x1][g] = (base + run * d)[g]; cv2.polylines(e, [i], True, 255, 1, cv2.LINE_AA)
	return z, e.astype(np.float32) / 255

def crumpled(at, mirror=True, seed=9, tear=1.0):
	"""Brown, crumpled to a ball once and laid flat again; the edges dark. tear: how far the lower tear reaches up."""
	o = TORN.copy(); k = (np.abs(o[:, 0] - 387) < 8) & (o[:, 1] > 400); o[k, 1] = 447 - (447 - o[k, 1]) * tear
	b = Box(TORN_BOX, at, mirror); m = area(torn(b.px(o), seed, 5)); d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5); n1 = cloud(H, W, 150, seed + 7, 5, .6); n2 = cloud(H, W, 34, seed + 8, 4, .6); p = paper(seed, 'f8e2cb', 'e0b58a', .4); n3 = cloud(H, W, 420, seed + 6, 3)
	z = np.zeros((H // 2, W // 2), np.float32); e = z.copy(); y, x = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32); wx = x + cv2.resize(cloud(H // 4, W // 4, 40, seed + 1, 3), (W // 2, H // 2)) * 5; wy = y + cv2.resize(cloud(H // 4, W // 4, 40, seed + 2, 3), (W // 2, H // 2)) * 5
	wx, wy = wx.astype(np.float32), wy.astype(np.float32)
	for n, w in ((64, .50), (170, .46), (430, .24), (1100, .09)): f, g = facets(n, seed + n, 1.2); z += cv2.remap(f, wx, wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * w; e = np.maximum(e, cv2.remap(g, wx, wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * min(w * 1.7, 1))
	z = cv2.resize(soft(z, 1.4) * .75 + soft(z, 8) * .25, (W, H), interpolation=cv2.INTER_CUBIC); e = cv2.resize(e, (W, H), interpolation=cv2.INTER_CUBIC) * np.clip(.5 + .5 * n1, 0, 1); z = z + .10 * n3 + .04 * n2
	p = mix(p, p * rgb('dda678'), np.clip(.30 - z * 1.2, 0, 1) * .85); p = mix(p, p * rgb('cda070'), np.clip(-z * 1.1 - .25, 0, 1) * .70); p = mix(p, rgb('fff3ea')[None, None] * np.ones_like(p), np.clip(z * 1.5 - .05, 0, 1) * .62)
	p = mix(p, p * rgb('8a5a34'), np.clip(e * .30, 0, 1)); p = mix(p, np.ones_like(p) * rgb('fff4ea'), np.clip(np.roll(e, 3, 0) * .22, 0, 1)); p = mix(p, p * rgb('cfd8e4'), step(.7, 1.9, cloud(H, W, 200, seed + 12, 5) + z) * .35)
	k = d - (n1 * 12 + n2 * 6) * .8; p = mix(p, p * rgb('b0713c'), fade(k, 58) * .75); p = mix(p, p * rgb('6b4a26'), fade(k, 18) * .85); p = mix(p, np.ones_like(p) * rgb('24190f'), step(4, -3, k + n2 * 3) * .9); return np.clip(p, 0, 1), m

FOLD_BOX = (56, 13, 583, 464)
FOLD = {'top': nums('61 13 120 14.5 200 14.5 250 16.5 280 23 303 33 322 44 330 36 342 25 356 18 372 15 420 14.5 480 16.5 574 17'), 'right': nums('574 17 572 50 569.5 90 569 130 567 180 562 210 561 241 569 247 574.5 262 577 300 576 350 578 400 583 454'),
	'foot': nums('583 454 565 458 530 456 480 451 430 448 400 448 375 451 355 457 337 464 322 458 300 450 270 445 230 442.5 180 442.5 120 444 58 447'), 'left': nums('58 447 56 400 56 350 58 310 63 275 70 248 75 231 73 222 66 196 60 160 58.5 120 59 70 61 13')}
FOLD_X = nums('10 324 44 322 120 319.5 200 316 250 313 300 317.5 380 326.5 464 337 480 339'); FOLD_Y = nums('50 226.5 75 230 150 238 240 247 313 251.5 340 252.5 420 250 500 245 561 241 590 239')
# how dark the four parts of the folded sheet are, at places x, y: 0 white, 1 brown
FOLD_TONE = (((60, 15, .50), (150, 15, .42), (250, 20, .50), (318, 45, .66), (60, 90, .52), (160, 90, .46), (250, 100, .56), (300, 120, .84), (318, 130, .72), (62, 160, .44), (150, 160, .30), (240, 170, .42), (300, 190, .62), (70, 215, .16), (150, 212, .10), (230, 215, .22), (312, 240, .44), (100, 231, .04), (220, 243, .12)),
	((325, 50, .06), (360, 22, .22), (450, 18, .36), (570, 20, .44), (324, 130, .02), (380, 100, .10), (450, 90, .32), (520, 95, .56), (566, 100, .64), (322, 200, .06), (400, 175, .14), (480, 170, .36), (560, 180, .74), (316, 246, .16), (390, 236, .30), (470, 225, .52), (556, 232, .72)),
	((74, 238, .84), (150, 246, .86), (230, 254, .84), (306, 258, .60), (60, 290, .60), (130, 290, .80), (200, 282, .70), (270, 285, .26), (308, 300, .66), (60, 350, .34), (130, 340, .40), (210, 320, .14), (270, 330, .32), (310, 370, .78), (60, 400, .20), (130, 400, .06), (200, 380, .06), (260, 400, .34), (320, 430, .80), (62, 442, .34), (180, 438, .24), (280, 440, .56), (334, 458, .62)),
	((320, 258, .10), (400, 256, .06), (480, 252, .06), (558, 246, .02), (324, 310, .04), (400, 300, .02), (480, 300, .14), (570, 290, .12), (328, 370, .02), (400, 360, .10), (480, 360, .34), (572, 360, .46), (336, 430, .04), (400, 420, .08), (480, 420, .44), (574, 420, .58), (340, 458, .22), (440, 446, .20), (560, 450, .50)))

def folded(at, seed=13):
	"""Yellow, folded twice and opened again."""
	b = Box(FOLD_BOX, at); m = area(torn(np.vstack([curve(b.px(FOLD[k]), 3) for k in ('top', 'right', 'foot', 'left')]), seed, 1.1)); xx, yy = b.back(); n1 = cloud(H, W, 260, seed + 1, 5, .6); n2 = cloud(H, W, 60, seed + 2, 4, .6); fx = np.interp(yy[:, 0], *FOLD_X.T)[:, None] + noise(H, 1, 70, seed + 3)[:, :1] * .25; fy = np.interp(xx[0], *FOLD_Y.T[:]).astype(np.float32)[None] + noise(1, W, 70, seed + 4)[:1] * .25
	dx, dy = (xx - fx).astype(np.float32), (yy - fy).astype(np.float32); q = 12; tone = np.zeros((H, W), np.float32)
	for i, pts in enumerate(FOLD_TONE):  # soft shade between the places given above
		v = np.array(pts, np.float32); gx, gy = xx[::q, ::q], yy[::q, ::q]; ws = 0; ts = 0
		for x, y, t in v: w = np.exp(-((gx - x) ** 2 + (gy - y) ** 2) / 2600) + 1e-6; ws = ws + w; ts = ts + w * t
		g = cv2.resize(soft((ts / ws).astype(np.float32), 1.6), (W, H), interpolation=cv2.INTER_CUBIC); tone = np.where(((dx >= 0) == (i % 2 == 1)) & ((dy >= 0) == (i > 1)), g, tone)
	tone = np.clip(tone + .018 * n1 + .006 * n2, 0, 1); p = paper(seed, 'fef6d2', 'f1dca0', .5); p = p * np.stack([np.interp(tone, (0, .3, .6, .9), k) for k in ((1, .985, .935, .845), (1, .925, .785, .62), (1, .80, .545, .41))], 2).astype(np.float32)
	d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / S; side = np.minimum(np.where(yy < fy, 1.0, .8) * d, 60)  # the edges bend down
	p = mix(p, p * rgb('b0813f'), fade(side + n2 * .8, 6.5) * .62); p = mix(p, p * rgb('6b6040'), fade(d + n2 * .3, 1.6) * .75); right = np.clip((xx - 500) / 80, 0, 1); p = p * (1 - .32 * fade(d, 7) * right)[..., None]
	# the folds: a bright worn line, a thin shade beside it
	worn = np.clip(.65 + .4 * n2, 0, 1); p = p * (1 - .20 * fade(dx, 3.2) * (dx > 0) * 0 - .20 * fade(-dx, 2.6) * (dx <= 0))[..., None]; p = p * (1 - .26 * fade(dy, 3.6) * (dy > 0) * (dx < 0) - .10 * fade(-dy, 3) * (dy <= 0) * (dx > 0))[..., None]
	p = mix(p, np.ones_like(p) * rgb('fffbe8'), np.exp(-((dx - .35) / .42) ** 2) * worn * .75); p = mix(p, np.ones_like(p) * rgb('fffbe8'), np.exp(-((dy + .35) / .42) ** 2) * worn * .75); p = p * (1 - .42 * np.exp(-((dx + .45) / .30) ** 2) * worn - .34 * np.exp(-((dy - .5) / .30) ** 2) * worn)[..., None]
	z, l = creases(10, seed + 5, 1.5); p = mix(p, p * rgb('c8954e'), np.clip(l * .16, 0, 1)); return np.clip(p * (1 + (lit(z * .35 + n1 * 5, .06) - 1) * .8)[..., None], 0, 1), m

SKIN_BOX = (17, 12, 626, 467)
SKIN = nums('32 15 60 13 140 14.5 240 13.5 330 15 430 13 520 13.5 600 12 622 13 626 16 620 33 612 46 617 50 613 70 609 100 605 105 612 130 612 190 609 200 613 260 616 310 612 340 618 380 622 400 616 408 617 440 610 458 600 466 560 466 480 467 380 465.5 280 467 180 466 80 467 28 466 17 463 22 440 29 425 27 400 33 380 34 330 31 270 29 200 26 150 23 105 21 72 26 58 23 45 26 28')

def parchment(at=None, seed=31):
	"""A light skin with a torn and cracked edge, yellow to the outside; two corners are rolled."""
	b = Box(SKIN_BOX, at); q = torn(b.px(SKIN), seed, 5); m = area(q); d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / S; p = paper(seed, 'fdf7da', 'eed9a2', .6); z, l = creases(12, seed + 3); n = cloud(H, W, 260, seed + 4); n2 = cloud(H, W, 60, seed + 5, 4); xx, yy = b.back(); r = np.random.default_rng(seed)
	streak = noise(H, W, 60, seed + 9, .16) * step(120, 20, yy) + noise(H, W, 60, seed + 10, .16) * step(360, 450, yy); p = mix(p, p * rgb('f3cf80'), np.clip(np.exp(-(d + 9 * n - 6 * streak) / 26), 0, 1) * .85); p = mix(p, p * rgb('d79c5c'), np.clip(np.exp(-(d + 2.4 * n2 + 3 * n) / 7), 0, 1) * .55); p = mix(p, p * rgb('9a6632'), np.clip(np.exp(-(d + 1.0 * n2) / 2.0), 0, 1) * .60)
	way = []; c = q.mean(0)
	for i in np.linspace(0, len(q) - 1, 46): a = q[int(i)]; v = c - a; v /= np.hypot(*v); k = r.uniform(8, 30) * S; u = np.array([-v[1], v[0]]); way.append([a - v * 4, a + v * k * .5 + u * r.normal() * 14, a + v * k + u * r.normal() * 34])
	t = cracks(way, seed + 6); p = p * (1 - .58 * t)[..., None]; p = mix(p, p * 1.08, np.roll(np.roll(t, 3, 0), 3, 1) * .8)
	for x, y, k in ((619, 60, 1.0), (24, 440, 1.0), (620, 430, .35)):  # rolled corners: dark in the fold
		f = np.exp(-((xx - x) / 11) ** 2 - ((yy - y) / 46) ** 2) * k; p = mix(p, p * rgb('55452c'), np.clip(f, 0, 1) * .85)
	z = np.exp(-d / 9) * 22 * (1 + .5 * n) + z * .30 + noise(H, W, 300, seed + 7) * 6; return np.clip(p * (1 + (lit(soft(z, 2), .055) - 1) * .9)[..., None], 0, 1), m

ROLL_BOX = (10, 8, 628, 472)

def scroll(at=None, seed=4, tear=1.0):
	"""A sheet between two rolls; it lies in long waves, lit from the upper left. tear: how far the lower right tear reaches up."""
	from scipy.interpolate import CubicSpline
	b = Box(ROLL_BOX, at); xx, yy = b.back(); xs, ys = b.sx * S, b.sy * S; ax, ay = xx[0], yy[:, 0]
	def col(s): q = curve(nums(s), .5); o = np.argsort(q[:, 1]); return np.interp(ay, q[o, 1], q[o, 0]).astype(np.float32)[:, None]
	lo, li, ri, ro = col('16 20 26 110 33 215 31 300 19 385 10 460'), col('64 20 60 60 52 150 46 240 43 330 41 400 38 460'), col('588 8 588 77 586 190 587 300 585 400 580 470'), col('612 8 619 60 607 150 602 250 605 340 615 400 627 470')
	sheet = area(torn(np.vstack([curve(b.px(nums(s)), 3) for s in ('44 60 75 55 122 49 180 38 240 30 310 27 355 29 390 37 440 43 500 56 550 68 606 79', '620 470 585 470 560 466 520 459 465 450 420 445 350 442 290 442 240 445 175 451 120 456 70 460 30 460')]), seed, 3.2))
	p = paper(seed, 'fdeccb', 'c98f56', .6); n1 = cloud(H, W, 240, seed + 1, 5, .6); n2 = cloud(H, W, 46, seed + 2, 4, .6); f = CubicSpline([44, 70, 110, 170, 235, 300, 360, 420, 480, 540, 585], [0, 14, 26, 33, 33, 30, 27, 20, 13, 14, 4.0]); prof = f(np.clip(xx + (yy - 240) * .055, 44, 585)).astype(np.float32) * xs
	zc, l = creases(16, seed + 3, 1.3); L = np.array([-.62, -.55, .80]); L /= np.linalg.norm(L); gy, gx = np.gradient(prof + zc * .13 + noise(H, W, 420, seed + 41) * 9 + noise(H, W, 150, seed + 42) * 2.2 + noise(H, W, 26, seed + 43) * .10); light = (-gx * L[0] - gy * L[1] + L[2]) / np.sqrt(1 + gx * gx + gy * gy) / L[2]; light = light * (1.02 + .22 * np.exp(-((xx - 190) / 110) ** 2 - ((yy - 190) / 170) ** 2) + .16 * np.exp(-((xx - 566) / 20) ** 2))
	# older where it was handled: along the edges and near the rolls; browner on the right half
	d = cv2.distanceTransform((sheet > .5).astype(np.uint8), cv2.DIST_L2, 5); p = mix(p, p * rgb('b57a3e'), np.clip(np.exp(-d / np.clip(34 + 16 * n1, 14, 90)), 0, 1) * .75); p = mix(p, p * rgb('5a3216'), np.exp(-d / 9.0) * .6); p = mix(p, p * rgb('dba86a'), step(-.6, 2.6, n1 + .15 * n2) * .26)
	p = mix(p, p * rgb('eba04e'), np.exp(-((xx - 318 - n1 * 4) / 40) ** 2) * .60); p = mix(p, p * rgb('b9805a'), step(325, 430, xx + n1 * 6) * step(600, 520, xx + n1 * 5) * .74); p = mix(p, p * rgb('9a6a3a'), np.clip(l * .36, 0, 1))
	el, er = (xx - li) * xs, (ri - xx) * xs; sh = 1 - .82 * fade(el, 20 * xs) - .34 * fade(el, 54 * xs); sh *= 1 - .42 * fade(er, 7 * xs); p = p * np.clip(sh, .10, 1)[..., None]; p = mix(p, p * rgb('d8924e'), np.clip(1 - sh, 0, 1) * .80); p = p * np.clip(light, .35, 1.35)[..., None]; cut = np.zeros((H, W), np.float32)
	for i, (a, w0) in enumerate((('390 34 389 50 384 62 386 80 388 95', 2.6), ('176 455 174 440 175 425 173 413', 1.7), ('466 454 462 432 460 405 456 380 454 352', 1.9))):
		q = curve(b.px(nums(a)), 3.0); q = q[:int(len(q) * tear)] if i == 2 else q; r = np.random.default_rng(seed + i); w = np.linspace(w0 * S, .4, len(q)) * .5; j = np.interp(np.arange(len(q)), np.linspace(0, len(q), 12), r.standard_normal(12)) * 4; t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); nr = np.stack([-t[:, 1], t[:, 0]], 1); q = q + nr * j[:, None]; cut = np.maximum(cut, area(np.vstack([q + nr * w[:, None], (q - nr * w[:, None])[::-1]])))
	near = soft(cut, 7); p = p * (1 - .75 * np.clip(near * 3, 0, 1) * (cut < .5))[..., None]; p = mix(p, np.ones_like(p) * rgb('1c0e06'), cut)
	def roll(a, e, left, top, foot):  # the back of the paper, round; t goes from its free edge (0) to its outer side (1)
		sg = -1 if left else 1; w = np.abs(e - a); t = np.clip(np.abs(xx - a) / w, 0, 1); inside = ((xx - a) * sg >= 0) & ((xx - e) * sg <= 0); c = paper(seed + (7 if left else 8), 'f6dfb8', 'b98450', .8); g = cloud(H, W, 120, seed + (17 if left else 18), 5, .62, .35); c = mix(c, c * rgb('b98048'), step(-1.2, 2.2, g) * .60)
		nx = np.clip((t - .42) / .62 if left else (t - .30) / .75, -.97, .97) * sg; c = c * (.30 + .92 * np.clip(nx * L[0] + np.sqrt(1 - nx * nx) * L[2] * 1.05, 0, 1.3))[..., None]; c = mix(c, c * rgb('8a5426'), step(.70, 1.0, t) * .80); c = c * (1 - .55 * step(.86, 1.0, t))[..., None]
		c = mix(c, c * rgb('6a3c1a'), np.exp(-t * w / 2.2) * .70); c = c * (1 - step(1.1, 2.2, noise(H, W, 7, seed + 30, .10) + .4 * g) * .22)[..., None]; yt, yb = top(t), foot(t); k = soft(inside & (yy > yt) & (yy < yb), .8); de = np.minimum(np.abs(yy - yt), np.abs(yy - yb)) * ys; return mix(c, c * rgb('6a3c1a'), np.exp(-de / 9.0) * .65), k
	rw = lambda s: noise(1, W, 160, s)[:1] * 1.1; hump = lambda t, a, k, p_: np.clip((t - a) / (1 - a), 0, 1) ** p_ * k
	A = roll(li, lo, True, lambda t: 22 - 4.5 * np.sin(np.pi * np.clip(t * .62, 0, 1)) + hump(t, .62, 17, 2.2) + rw(61), lambda t: 441 + 17 * np.sqrt(t) - hump(t, .72, 17, 2.4) + rw(62)); B = roll(ri, ro, False, lambda t: 8 + 13 * t ** 1.5 + hump(t, .70, 20, 2.5) + rw(63), lambda t: 440 + 25 * np.sin(np.pi * np.clip(t * .70 + .18, 0, 1)) - hump(t, .70, 24, 2.4) + rw(64))
	al = sheet * ((xx >= lo + 3) & (xx <= ro - 3))
	for c, k in (A, B): p = mix(p, c, k); al = np.maximum(al, k)
	return np.clip(p, 0, 1).astype(np.float32), np.clip(al, 0, 1).astype(np.float32)
