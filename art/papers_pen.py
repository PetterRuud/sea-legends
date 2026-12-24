# A pen by number, for the treasure maps of "New graphics" (art/treasure_maps.py). Places are pixels of the original's screen of 640x480.
# Strokes press harder and softer, shake a little and sink into the paper. The points say what stands where; the strokes are our own.
import re
import cv2
import numpy as np
from papers_sheets import H, S, W, cloud, curve, mix, noise, nums, rgb, soft, step

PRESS = {'': (.5, .95, 1.08, 1, .92, .38), 'k': (1.05, .95, .7, .38, .1), 'b': (.12, .7, 1.1, .75, .12), 'e': (.85, 1, 1, 1, .85), 'g': (.3, .75, 1.35, 1.1, .3), 'u': (.12, .5, .8, 1, 1.05)}  # how hard the pen is pressed along a stroke

class Pen:
	def __init__(s, seed=1, w=1.0, nib=.24):
		s.m = np.zeros((H * 2, W * 2), np.uint8); s.t = np.zeros((H // 3, W // 3), np.float32); s.r = np.random.default_rng(seed); s.w = w; s.nib = nib; s.move = None; s.seed = seed; s.tone = 255; s.chalk = 0.0
	# ---- strokes
	def _px(s, p): return np.asarray(p, float) * (2 * S)
	def run(s, q, w):
		"""A row of close points with the width at each; both in pixels of the screen of 640."""
		q = s._px(q); r = np.maximum(np.asarray(w, float) * S, .55); lo = np.floor(q.min(0) - r.max() - 3).astype(int); hi = np.ceil(q.max(0) + r.max() + 3).astype(int); lo = np.maximum(lo, 0); hi = np.minimum(hi, [W * 2, H * 2])
		if hi[0] <= lo[0] or hi[1] <= lo[1]: return
		d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; n = max(2, int(d[-1] / max(.8, .32 * r.mean()))); t = np.linspace(0, d[-1], n); x = np.interp(t, d, q[:, 0]) - lo[0]; y = np.interp(t, d, q[:, 1]) - lo[1]; r = np.interp(t, d, r); o = np.zeros((hi[1] - lo[1], hi[0] - lo[0]), np.uint8); c = int(min(255, 150 + 105 * np.clip(r.max() / 3.4, 0, 1)) * s.tone / 255)
		for a, b, v in zip((x * 16).astype(int).tolist(), (y * 16).astype(int).tolist(), (r * 16).astype(int).tolist()): cv2.circle(o, (a, b), v, c, -1, cv2.LINE_AA, 4)
		m = s.m[lo[1]:hi[1], lo[0]:hi[0]]; np.maximum(m, o, out=m)
	def line(s, p, w=1.0, press='', shake=1.0, straight=False):
		p = nums(p)
		if len(p) < 2: return
		q = curve(p, .45) if len(p) > 2 and not straight else np.vstack([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / .5))) for a, b in zip(p, p[1:])]); n = len(q); L = np.hypot(*np.diff(q, axis=0).T).sum() + 1e-6
		def slow(gap, k): m = max(3, int(L / gap) + 2); return np.interp(np.linspace(0, m - 1, n), np.arange(m), s.r.standard_normal(m)) * k
		big = min(.16, L * .012) * shake; q = q + np.stack([slow(7, big) + slow(2.4, .026 * shake), slow(7, big) + slow(2.4, .026 * shake)], 1); g = np.gradient(q, axis=0); a = np.arctan2(g[:, 1], g[:, 0]); e = PRESS[press] if isinstance(press, str) else press
		s.run(q, np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(e)), e) * w * s.w * (1 - s.nib / 2 + s.nib * np.abs(np.sin(a + .7))) * np.clip(1 + slow(4.5, .11), .6, 1.5))
	def clear(s, p):
		"""What lies in front covers what lies behind."""
		p = nums(p); cv2.fillPoly(s.m, [np.round(s._px(p) * 16).astype(np.int32)], 0, cv2.LINE_AA, 4); m = np.zeros(s.t.shape, np.uint8); cv2.fillPoly(m, [np.round(p * S / 3 * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); s.t *= 1 - m.astype(np.float32) / 255
	def fill(s, p): cv2.fillPoly(s.m, [np.round(s._px(nums(p)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
	def scratch(s, text, w=.4):
		"""Thin gaps in what is already drawn, where the pen left the paper free."""
		for v in re.split('[;\n]', text):
			if v.split(): cv2.polylines(s.m, [np.round(s._px(curve(s.put(np.array(v.split(), float).reshape(-1, 2)), .5)) * 16).astype(np.int32)], False, 0, max(1, int(round(w * 2 * S))), cv2.LINE_AA, 4)
	def dot(s, x, y, r=.5): x, y = s.put([(x, y)])[0]; a = s.r.uniform(0, 3); s.run([(x - .3 * r * np.cos(a), y - .3 * r * np.sin(a)), (x + .3 * r * np.cos(a), y + .3 * r * np.sin(a))], [r * 1.9, r * 1.7])
	def dots(s, text, r=.5):
		for x, y in np.array(text.split(), float).reshape(-1, 2): s.dot(x, y, r * s.r.uniform(.75, 1.25))
	def at(s, x=0, y=0, k=1.0, ky=None, turn=0):
		"""Until the next at() all places are in measures of their own: k pixels for one, turned by some degrees, 0,0 at x, y."""
		a = np.radians(turn); s.move = None if x == 0 and y == 0 and k == 1 else (np.array([x, y], float), np.array([k, ky or k], float), np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])); return s
	def put(s, p): p = nums(p); return p if s.move is None else (p * s.move[1]) @ s.move[2] + s.move[0]
	def d(s, text, w=1.0):
		"""Many strokes: 'x y x y ...; x y ...'. Before a colon stand a width and letters: c closed, x covers what is behind, f filled, n no line, s straight; how it is pressed: k flick, b thin at both ends, e even, g swells, u ends thick."""
		for part in re.split('[;\n]', text):
			o, _, v = part.rpartition(':'); v = v.split()
			if not v: continue
			o = re.match(r'\s*([\d.]*)\s*([a-z]*)', o); f = o.group(2); p = s.put(np.array(v, float).reshape(-1, 2)); k = w * float(o.group(1) or 1)
			if 'c' in f: p = np.vstack([p, p[:1]])
			q = p if 's' in f else curve(p, .5)
			if 'x' in f: s.clear(q)
			if 'f' in f: s.fill(q)
			if 'n' not in f: s.line(p, k, next((c for c in f if c in PRESS), ''), straight='s' in f)
	def tint(s, p, k=.3, blur=2.0, grain=0.0):
		"""Soft grey: ink that was rubbed, or a wash. blur in pixels of the screen of 640."""
		m = np.zeros(s.t.shape, np.uint8); p = s.put(p); q = curve(p, .8) if len(p) > 2 else p; cv2.fillPoly(m, [np.round(q * S / 3 * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); s.t = np.maximum(s.t, soft(m.astype(np.float32) / 255, max(blur * S / 3, .3)) * k)
	# ---- things that come up again and again
	def hatch(s, edge, dx, dy, n, w=.55, vary=.5, bend=0.0, press='k', miss=.06):
		"""Short lines that begin at an edge, none like the other. bend: how much they curve, in parts of their length."""
		q = nums(edge); q = curve(q, .5) if len(q) > 2 else np.linspace(*q, 60)
		for i in range(n):
			if s.r.random() < miss: continue
			t = np.clip((i + .5 + s.r.normal() * .28) / n, 0, 1); a = q[int(t * (len(q) - 1))] + s.r.normal(size=2) * .15; k = 1 - vary * s.r.random(); v = np.array([dx, dy]) * k; u = np.array([-v[1], v[0]]) * bend; s.line([a, a + v * .5 + u, a + v * (1 + .08 * s.r.normal())], w * s.r.uniform(.75, 1.2), press)
	def waves(s, text, step=7.0, w=.62, deep=1.7, miss=.08, tone=.82):
		"""Rows of small waves: 'x y n' again and again; n waves to the right of x."""
		for x, y, n in np.array(text.split(), float).reshape(-1, 3):
			x += s.r.normal() * .4
			q = []; e = []; o, s.tone = s.tone, int(s.tone * tone)
			for i in range(int(n)):
				L = step * s.r.uniform(.78, 1.22); h = deep * s.r.uniform(.65, 1.2); yy = y + s.r.normal() * .35; q += [(x, yy - h * (.42 if q else s.r.uniform(.0, .5))), (x + L * s.r.uniform(.24, .36), yy + h * .5), (x + L * s.r.uniform(.56, .7), yy + h * s.r.uniform(.2, .42))]; e += [.4, 1.2, 1.1]; x += L
				if i == n - 1 or s.r.random() < miss + .16: s.line(q + [(x - L * .04, yy - h * s.r.uniform(.15, .6))], w, e + [.3]); q = []; e = []; x += L * .06
			s.tone = o
	def rings(s, x, y, rx, ry, n=3, w=.5, gap=1.0, a0=0, a1=360):
		"""Water that moves round a rock: pieces of ovals."""
		for i in range(n):
			X, Y = rx + i * 3.6 * gap, ry + i * 2.1 * gap; k = 3 + i // 2; o = s.r.uniform(0, 360)
			for j in range(k):
				b = o + j * 360 / k + s.r.uniform(-14, 14); L = s.r.uniform(34, 74) * (1 - .1 * i); c = (b + L / 2) % 360
				if not a0 <= c <= a1: continue
				a = np.radians(np.linspace(b, b + L, 9)); s.line(np.stack([x + X * np.cos(a), y + Y * np.sin(a)], 1), w * (1 - .1 * i), 'b')
	def oval(s, x, y, rx, ry, w=1.0, a0=0, a1=366, press='e', turn=0): a = np.radians(np.linspace(a0, a1, max(8, int((rx + ry) * abs(a1 - a0) / 90)))); s.line(s.put(np.stack([x + rx * np.cos(a) * np.cos(np.radians(turn)) - ry * np.sin(a) * np.sin(np.radians(turn)), y + rx * np.cos(a) * np.sin(np.radians(turn)) + ry * np.sin(a) * np.cos(np.radians(turn))], 1)), w, press)
	def frond(s, x, y, a, l, w=1.0, drop=.5, teeth=0):
		"""A leaf of a palm: from x, y in the direction a (degrees, 90 is up), hanging at its end."""
		a = np.radians(a); e = (x + l * np.cos(a), y - l * np.sin(a) + l * drop); m = (x + l * .55 * np.cos(a), y - l * .72 * np.sin(a) - l * .04); s.line([(x, y), m, e], w, (.6, 1.2, 1.25, .8, .15)); q = curve([(x, y), m, e], .4)
		for i in range(teeth): t = .28 + .66 * (i + s.r.random() * .5) / teeth; b = q[int(t * (len(q) - 1))]; k = l * .26 * s.r.uniform(.6, 1.1) * (1.15 - t * .6); s.line([b, (b[0] + k * .25 * np.sign(np.cos(a)), b[1] + k)], w * .6, 'k')
	def palm(s, x, y, h, lean=.1, w=1.0, l=.5, n=7, teeth=2, trunk=.055, ground=True, rings=True):
		"""A palm with its foot at x, y."""
		r = s.r; tx, ty = x + lean * h, y - h; b = h * trunk; c = curve([(x, y), (x + lean * h * .28, y - h * .5), (tx, ty)], .5); v = np.linspace(1.35, .75, len(c))[:, None] * [b, 0]; s.clear(np.vstack([c - v, (c + v)[::-1]])); s.line((c - v)[:: max(1, len(c) // 5)], .7 * w); s.line((c + v)[:: max(1, len(c) // 5)], .95 * w)
		if rings:
			for t in np.arange(.12, .9, max(.09, 2.1 / h)): q = c[int(t * (len(c) - 1))]; s.line([(q[0] - b, q[1] + .3), (q[0], q[1] + .7), (q[0] + b, q[1] - .1)], .5 * w)
		for i in range(n): a = -18 + 216 * (i + .5) / n + r.normal() * 7; s.frond(tx, ty, a, h * l * r.uniform(.8, 1.12), w, .30 + .25 * abs(np.cos(np.radians(a))), teeth)
		if ground: s.line([(x - h * .22, y + .5), (x - h * .05, y + .9), (x + h * .1, y + .4), (x + h * .30, y + .8)], .75 * w, 'b')
	def text(s, chars, font, size, places):
		"""Letters of a font, each at its own place (foot, middle)."""
		from PIL import Image, ImageDraw, ImageFont
		f = ImageFont.truetype(font, int(size * S * 2)); m = Image.new('L', (W * 2, H * 2)); d = ImageDraw.Draw(m)
		for c, (x, y) in zip(chars, places): d.text((x * S * 2, y * S * 2), c, font=f, fill=255, anchor='ms')
		s.m = np.maximum(s.m, np.array(m))
	# ---- ink on paper
	def ink(s):
		"""How much ink there is, with edges that ran into the fibres."""
		i = cv2.resize(s.m, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; y, x = np.mgrid[0:H, 0:W].astype(np.float32); g = s.seed * 7
		i = cv2.remap(i, x + noise(H, W, 4.5, 900 + g) * .55 + noise(H, W, 15, 901 + g) * .7, y + noise(H, W, 4.5, 902 + g) * .55 + noise(H, W, 15, 903 + g) * .7, cv2.INTER_LINEAR); i = soft(i, .62 + 1.9 * s.chalk)
		if s.chalk: i = np.clip(i * (1 + .22 * s.chalk) * (1 - .55 * s.chalk * step(.3, 1.9, noise(H, W, 1.7, 907 + g))), 0, 1)  # a soft pencil: its edges fade, and the fibres shine through
		dry = np.clip(.93 + .075 * cloud(H, W, 55, 904 + g, 3) - .16 * step(.9, 2.2, noise(H, W, 3.2, 905 + g)) + .05 * noise(H, W, 260, 906 + g), .55, 1); return np.clip(i * dry + .10 * soft(i, 2.6), 0, 1)
	def on(s, p, colour='20150e', strength=.94, rub='3a2f26'):
		t = cv2.resize(s.t, (W, H), interpolation=cv2.INTER_LINEAR) * np.clip(1 + .22 * cloud(H, W, 26, 950 + s.seed, 3) + .25 * noise(H, W, 2.6, 951 + s.seed), .3, 1.5); p = mix(p, p * rgb(rub), np.clip(t, 0, .9)); i = s.ink() * strength; return mix(p, rgb(colour)[None, None] * (.72 + .28 * p), i)
