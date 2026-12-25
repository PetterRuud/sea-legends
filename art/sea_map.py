# The map of the Caribbean Sea for "New graphics", the land of the voyages and what lies on the map.
#   uv run --with numpy,scipy,numba,opencv-python-headless,pillow,pyshp,tifffile,imagecodecs python art/sea_map.py <folder> [sea voyage marks]
# <folder> has ne_10m_land, ne_10m_minor_islands and ne_10m_lakes of naturalearthdata.com, and N30W105.tif to N15W060.tif, the surface of ETOPO 2022 at 15 seconds
# by NOAA, all in the public domain. Writes game/data/papers/sea.webp (with names), sea_plain.webp, voyage.webp (transparent where the sea is), date.webp (the box for the date) and marks.webp (see marks()).
# The first three also have _sides, see art/papers.py. The numbers on the frame of the map and its line are drawn by game/src/new_papers.gd, as they go with the window.
# All places are pixels of the original's 640x480; the towns, the names and the lines of the degrees lie where the original has them, and the coasts are bent to that.
import os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from papers import DATA, FELL, FULL, H, S, SIDE, W, X0, T, catmull, creases, fbm, fixed, grid, mix, noise, over, paper, rgb, save, smaller, wood, write_webp

SQUARE = 26, 443.5  # the line round the map, above and below
CONIC = 318.052393, 566.273466, 5175.68869, 20.637664, .222141086  # the kind of map that the original's degrees come nearest to
# Where the original has its degrees: for each latitude the places of 90, 85 ... 60 west
DEGREES = {25: ((47,40),(138,45),(227,48),(318,49),(408,48),(497,46),(588,44)), 20: ((41,143),(133,149),(225,152),(318,153),(409,153),(502,149),(594,144)), 15: ((36,247),(130,251),(224,255),(318,256),(411,256),(506,253),(601,248)), 10: ((29,350),(125,355),(222,358),(318,359),(412,358),(512,356),(608,351))}
EDGES = (26, ((48,-90,25.93),(139,-85,26.07),(228,-80,26.22),(317,-75,26.38),(408,-70,26.22),(497,-65,26.07),(586,-60,25.93))), (444, ((24,-90,5.7),(121,-85,5.8),(221,-80,5.92),(317,-75,6.03),(413,-70,5.92),(515,-65,5.8),(613,-60,5.7)))
TOWNS = (580,303),(504,206),(262,209),(524,211),(444,188),(332,159),(46,199),(330,190),(276,360),(188,377),(538,226),(384,200),(270,166),(524,199),(148,93),(356,348),(446,353),(496,353),(400,326),(550,269)
# longitude, latitude, x, y: capes and bays where the original has them, found by eye
CAPES = '''
-81.17 25.12 178 56|-80.4 25.2 192 57|-80.15 25.9 198 40|-82.1 26.6 166 27|-80.03 26.9 201 12|-82.75 27.7 163 5
-84.95 21.86 105 119|-82.36 23.15 148 95|-81.15 23.2 175 94|-79.47 22.52 203 101|-77.1 21.65 240 121|-75.62 21.07 282 142|-74.13 20.25 308 158|-75.15 19.9 288 171|-75.86 19.97 271 166|-77.73 19.85 238 169|-77.1 20.4 257 150|-78.0 20.7 230 147|-78.85 21.55 222 133|-80.45 22.03 192 122|-81.2 22.05 180 119|-82.15 22.4 158 113|-82.3 22.7 157 107|-83.4 22.2 133 116|-84.5 21.77 118 123
-78.37 18.27 226 197|-76.19 17.92 270 206|-77.2 18.47 245 193|-77.16 17.7 253 213|-76.84 17.95 262 208
-73.42 19.83 322 167|-72.2 19.78 340 167|-71.75 19.7 351 171|-71.0 19.93 366 164|-69.93 19.67 388 170|-69.15 19.3 402 178|-69.63 19.2 387 179|-68.33 18.6 417 190|-68.65 18.2 411 199|-69.9 18.46 384 201|-71.45 17.6 357 214|-70.65 18.25 364 200|-72.6 18.2 345 202|-73.9 18.03 310 206|-74.46 18.35 295 199|-74.2 18.65 300 193|-72.35 18.55 331 193|-72.7 19.43 331 179
-67.15 18.5 435 190|-65.62 18.38 471 194|-67.19 17.95 433 206|-65.85 18.0 462 203|-66.1 18.47 446 190
-90.4 21.05 16 122|-90.5 19.85 4 155|-87.0 21.55 66 121|-86.75 21.1 74 127|-89.65 21.3 40 119|-87.45 20.2 62 152|-87.55 19.6 58 162|-87.83 18.2 50 193|-88.3 18.5 41 185|-88.2 17.5 45 199|-88.75 15.85 25 235|-87.95 15.85 45 236|-86.0 16.0 83 237|-84.3 15.85 112 241|-83.15 15.0 135 260|-83.35 14.05 133 282|-83.55 12.4 124 325|-83.7 10.93 120 345|-83.03 10.0 134 364|-82.2 9.2 148 385|-81.2 8.8 168 392|-79.65 9.56 188 378|-78.95 9.58 208 375|-77.35 8.65 243 391|-76.85 7.95 252 403|-76.45 8.9 265 382|-75.55 10.4 276 360|-74.85 11.1 295 348|-74.22 11.3 303 343|-72.9 11.55 325 336|-71.66 12.45 354 319|-71.3 11.85 365 328|-71.95 11.4 350 339|-71.6 10.95 357 350|-71.6 9.1 356 394|-72.1 10.0 345 372|-71.05 9.9 367 375
-70.3 11.9 381 328|-70.0 12.2 388 323|-69.8 11.5 390 338|-68.85 11.45 402 337|-68.3 10.8 420 349|-68.0 10.48 423 358|-66.93 10.6 446 355|-66.07 10.6 461 353|-64.7 10.15 478 364|-64.17 10.47 493 360|-64.3 10.65 495 356|-63.25 10.68 517 350|-61.85 10.72 540 352|-62.6 10.5 523 358|-62.5 10.0 534 365|-61.3 9.6 557 369|-60.7 8.6 577 384|-59.5 8.2 596 391|-58.4 6.9 614 403
-92.2 14.5 0 277|-90.5 13.9 30 292|-87.7 13.3 50 290|-87.6 12.9 48 297|-86.5 11.8 66 320|-85.9 11.1 80 340|-85.8 10.2 80 360|-85.1 9.6 93 372|-85.1 10.2 103 364|-83.75 8.5 122 398|-83.2 8.65 131 390|-82.9 8.05 137 408|-82.0 8.2 150 402|-80.9 7.25 171 425|-80.0 7.47 191 421|-80.4 8.15 182 405|-79.5 8.97 205 390|-78.35 8.1 223 413|-77.9 7.2 241 440|-77.6 6.8 250 454
-86.35 12.35 73 306|-85.9 11.9 82 318|-84.85 11.1 100 340
'''
CAPES = np.array([[float(v) for v in s.split()] for s in CAPES.strip().replace('\n', '|').split('|')])
# Small islands are drawn larger than they are, as on the original: a point on each, its middle and its height on the map
ISLES = {'Juventud': (-82.85,21.7,147.5,125.5,13), 'Grand Bahama': (-78.3,26.62,232,26.5,10), 'Great Abaco': (-77.15,26.35,253,35,27), 'Andros': (-78.05,24.7,235,67,24), 'New Providence': (-77.4,25.03,251,60,9), 'Eleuthera': (-76.2,25.1,270,63.5,23), 'Great Exuma': (-75.85,23.55,244.5,85,12), 'Great Inagua': (-73.35,21.05,320.5,140,14), 'Tortuga': (-72.8,20.05,334,159,7), 'Nevis': (-62.59,17.15,508.5,206,4), 'Saint Kitts': (-62.78,17.34,505,203.5,4), 'Sint Eustatius': (-62.97,17.49,524,199,3.4), 'Antigua': (-61.8,17.08,528.5,212,6), 'Barbuda': (-61.8,17.63,520,210,4), 'Guadeloupe': (-61.7,16.15,536.5,228,18), 'Dominica': (-61.35,15.42,545.5,250,16), 'Martinique': (-61.0,14.65,556.5,268.5,16), 'Saint Lucia': (-60.97,13.9,554,287,13), 'Grenada': (-61.68,12.12,547,324,5), 'Barbados': (-59.55,13.18,585.5,299,15), 'Tobago': (-60.7,11.25,568.5,339.5,5), 'Trinidad': (-61.25,10.45,554,353,19), 'Margarita': (-64.0,11.0,501.5,343,9), 'Curacao': (-69.0,12.2,408.5,325,12)}

def base(lon, lat): x0, y0, r0, k, n = CONIC; rho = r0 - k * np.asarray(lat, float); a = n * np.radians(np.asarray(lon, float) + 75); return np.stack([x0 + rho * np.sin(a), y0 + rho * np.cos(a) - r0], -1)
def unbase(p): x0, y0, r0, k, n = CONIC; dx = p[..., 0] - x0; dy = p[..., 1] - y0 + r0; return np.degrees(np.arctan2(dx, dy)) / n - 75, (r0 - np.hypot(dx, dy)) / k
def warp(at, to, far, smoothing): from scipy.interpolate import RBFInterpolator; far = np.array(far, float); return RBFInterpolator(np.r_[at, far], np.r_[to - at, np.zeros(far.shape)], kernel='thin_plate_spline', smoothing=smoothing)  # nothing moves far away
def lines(mask, polys, width, closed=False): cv2.polylines(mask, [fixed(p) for p in polys], closed, 255, max(1, int(round(width))), cv2.LINE_AA, 4)
def halve(m): return cv2.resize(m, (m.shape[1] // 2, m.shape[0] // 2), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def far_from(on): from scipy.ndimage import distance_transform_edt; return distance_transform_edt(~on).astype(np.float32)

class Land:
	"""coasts and lakes: polygons at the size of the picture; on: how much of a pixel is land; z: heights in metres."""
	def __init__(s, folder):
		import shapefile, tifffile; from scipy.interpolate import LinearNDInterpolator
		b = base(CAPES[:, 0], CAPES[:, 1]); move = warp(b, CAPES[:, 2:], [(-250,-200),(320,-200),(900,-200),(-250,240),(900,150),(900,420),(-250,700),(320,760),(900,700)], .05); at = lambda ll: (lambda q: T(q + move(q)))(base(ll[:, 0], ll[:, 1])); rings = []
		for n in ('ne_10m_land', 'ne_10m_minor_islands'):
			for shape in shapefile.Reader(os.path.join(folder, n)).iterShapes():
				if shape.bbox[2] < -108 or shape.bbox[0] > -44 or shape.bbox[3] < 0 or shape.bbox[1] > 32: continue
				parts = list(shape.parts) + [len(shape.points)]
				for i in range(len(parts) - 1):
					a = np.array(shape.points[parts[i]:parts[i + 1]], float)
					if a[:, 0].max() < -108 or a[:, 0].min() > -44 or a[:, 1].max() < 0 or a[:, 1].min() > 32: continue
					a[:, 0] = a[:, 0].clip(-112, -38); a[:, 1] = a[:, 1].clip(-4, 38); rings.append(a)
		own = {}
		for name, (lon, lat, *_) in ISLES.items():  # the polygon nearest to the point
			q = (lon, lat); own[min((0 if cv2.pointPolygonTest(a.astype(np.float32).reshape(-1, 1, 2), q, False) >= 0 else min(np.hypot(*(a - q).T)), i) for i, a in enumerate(rings) if len(a) < 3000)[1]] = name
		s.coasts = []; isles = []
		for i, a in enumerate(rings):
			b = base(a[:, 0], a[:, 1])
			if i in own: x, y, high = ISLES[own[i]][2:]; mid = (b.max(0) + b.min(0)) / 2; zoom = high / np.ptp(b[:, 1]); p = T((b - mid) * zoom + (x, y)); isles.append((p, mid, zoom, (x, y))); s.coasts.append(p)
			elif np.ptp(b, 0).max() >= 22: s.coasts.append(at(a))  # the original does not show other small islands
		s.lakes = []
		for shape in shapefile.Reader(os.path.join(folder, 'ne_10m_lakes')).iterShapes():
			a = np.array(shape.points[:(list(shape.parts) + [len(shape.points)])[1]]); m = a.mean(0)
			if any(abs(m[0] - u) < .5 and abs(m[1] - v) < .4 for u, v in ((-80.8, 26.9), (-86.35, 12.3), (-85.3, 11.5))): s.lakes.append(at(a))
		land = np.zeros((H * 2, W * 2), np.uint8); [cv2.fillPoly(land, [fixed(p * 2)], 255, cv2.LINE_8, 4) for p in s.coasts]; [cv2.fillPoly(land, [fixed(p * 2)], 0, cv2.LINE_8, 4) for p in s.lakes]; s.on = halve(land)
		# where on earth each pixel is
		lo, la = np.meshgrid(np.arange(-116, -34, .2), np.arange(-4, 36, .2)); g = np.stack([lo.ravel(), la.ravel()], 1); st = 6; ll = LinearNDInterpolator(at(g), g)(np.stack(np.meshgrid(np.arange(0, W + st, st), np.arange(0, H + st, st)), -1).astype(float)).astype(np.float32); assert not np.isnan(ll).any()
		Y, X = grid(); lon, lat = (cv2.remap(ll[..., i], X / st, Y / st, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) for i in (0, 1)); M = np.zeros((7200, 14400), np.float32)
		for r, n in enumerate((30, 15)):
			for c, w in enumerate((105, 90, 75, 60)): M[r * 3600:r * 3600 + 3600, c * 3600:c * 3600 + 3600] = tifffile.imread(os.path.join(folder, f'N{n}W{w:03d}.tif'))
		high = lambda lon, lat: cv2.remap(M, ((lon + 105) * 240 - .5).astype(np.float32), ((30 - lat) * 240 - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); s.z = high(lon, lat)
		for p, mid, zoom, c in isles: k = np.zeros((H, W), np.uint8); cv2.fillPoly(k, [fixed(p)], 255, cv2.LINE_8, 4); y, x = np.where(cv2.dilate(k, np.ones((5, 5), np.uint8)) > 0); lo1, la1 = unbase((np.stack([(x + .5 - X0) / S, (y + .5) / S], 1) - c) / zoom + mid); s.z[y, x] = high(lo1.reshape(1, -1), la1.reshape(1, -1))[0]
	def slope(s, blur): on = s.on > .5; z = np.where(on, np.maximum(s.z, 0), 0).astype(np.float32); z = cv2.GaussianBlur(z, (0, 0), blur) / np.maximum(cv2.GaussianBlur(on.astype(np.float32), (0, 0), blur), .25); gy, gx = np.gradient(z); m = np.hypot(gx, gy) + 1e-6; return z, (gx / m).astype(np.float32), (gy / m).astype(np.float32), m
	def outline(s, width): m = np.zeros((H * 2, W * 2), np.uint8); lines(m, [p * 2 for p in s.coasts], width, True); lines(m, [p * 2 for p in s.lakes], width * .8, True); return halve(m)

def along(src, ux, uy, n):
	"""Smears noise along the slopes: strokes of a pencil."""
	from numba import njit
	@njit(fastmath=True)
	def run(src, ux, uy, n):
		h, w = src.shape; out = np.zeros_like(src)
		for y in range(h):
			for x in range(w):
				s = src[y, x]; c = 1.
				for d in (-1., 1.):
					a, b = float(x), float(y)
					for i in range(n):
						q = min(max(int(a + .5), 0), w - 1); r = min(max(int(b + .5), 0), h - 1); a += ux[r, q] * d * 1.5; b += uy[r, q] * d * 1.5; q = int(a + .5); r = int(b + .5)
						if q < 0 or r < 0 or q >= w or r >= h: break
						s += src[r, q]; c += 1
				out[y, x] = s / c
		return out
	return run(src, ux, uy, n)

def text_on(mask, text, path, size, space=None, start=0):
	"""Letters along a line, in pixels of the mask, spread from end to end."""
	f = ImageFont.truetype(FELL, int(size)); p = catmull(path, 2.) if len(path) > 2 else np.linspace(path[0], path[1], 400); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; wide = [f.getlength(c) for c in text]; space = (s[-1] - sum(wide)) / max(1, len(text) - 1); at = start
	for c, a in zip(text, wide):
		place = lambda t: np.array([np.interp(t, s, p[:, i]) for i in (0, 1)]); x, y = place(at + a / 2); d = place(at + a + .01) - place(at); at += a + space
		if c == ' ': continue
		n = int(size * 2.4); g = Image.new('L', (n, n)); ImageDraw.Draw(g).text((n / 2, n / 2 + size * .34), c, font=f, fill=255, anchor='ms'); g = np.asarray(g.rotate(-np.degrees(np.arctan2(d[1], d[0])), Image.BICUBIC)); x0, y0 = int(round(x - n / 2)), int(round(y - n / 2)); a0, b0 = max(0, x0), max(0, y0); a1, b1 = min(mask.shape[1], x0 + n), min(mask.shape[0], y0 + n)
		if a1 > a0 and b1 > b0: mask[b0:b1, a0:a1] = np.maximum(mask[b0:b1, a0:a1], g[b0 - y0:b1 - y0, a0 - x0:a1 - x0])

NAMES = ('GULF OF', [(29,55),(66,50),(110,43)], 15.5), ('MEXICO', [(33,86),(80,78),(127,68)], 17), ('BAHAMA ISLANDS', [(286,34),(316,80),(368,137)], 8.6), ('ATLANTIC OCEAN', [(356,100),(426,111),(505,132),(560,158),(606,198)], 13.5), ('GREATER', [(138,146),(205,163),(269,190)], 10.5), ('ANTILLES', [(300,217),(370,230),(446,229)], 10.5), ('CARIBBEAN SEA', [(133,196),(178,232),(255,272),(380,299),(450,294),(514,274)], 25), ('LESSER', [(450,325),(492,331),(530,334)], 10.5), ('ANTILLES', [(617,333),(618,290),(613,243)], 10), ('NORTH PACIFIC', [(7,322),(47,372),(96,419)], 10.5), ('OCEAN', [(16,364),(37,389),(64,405)], 10.5)

def compass(m, at=(567, 87), r=27):  # with an O for the east, as the original has it
	k = 2; c = T(at) * k; r = r * S * k
	def point(a, l, w):
		d = np.array([np.sin(a), -np.cos(a)]); e = np.array([-d[1], d[0]])
		for s, fill in ((1, 255), (-1, 0)): p = np.array([c, c + d * l, c + (d * .72 + e * s * .72) * w]); cv2.fillPoly(m, [fixed(p)], fill, cv2.LINE_AA, 4); lines(m, [p], 3.2, True)
	for ra, wd in ((.98, 3.), (.92, 1.6), (.55, 2.2)): cv2.circle(m, tuple(int(v * 16) for v in c), int(r * .62 * ra * 16), 255, int(wd + .5), cv2.LINE_AA, 4)
	for i in range(32): d = np.array([np.sin(i * np.pi / 16), -np.cos(i * np.pi / 16)]); lines(m, [[c + d * r * .57, c + d * r * .61]], 2)
	for i in range(8): point((i + .5) * np.pi / 4, r * .55, r * .13)
	for i in (1, 3, 5, 7): point(i * np.pi / 4, r * .74, r * .17)
	for i in (0, 2, 4, 6): point(i * np.pi / 4, r, r * .2)
	for t, dx, dy in (('N', 0, -1.27), ('S', 0, 1.62), ('W', -1.4, .22), ('O', 1.42, .22)): text_on(m, t, [(c[0] + dx * r - 40, c[1] + dy * r), (c[0] + dx * r + 40, c[1] + dy * r)], 11 * S * k, start=(80 - ImageFont.truetype(FELL, int(11 * S * k)).getlength(t)) / 2)

def degrees():
	"""The lines of the degrees as the original has them, carried on over the wider picture. Also prints what the frame in game/src/new_papers.gd needs."""
	k = [(x, y, -90 + 5 * i, la) for la, row in DEGREES.items() for i, (x, y) in enumerate(row)] + [(x, y, lo, la) for y, row in EDGES for x, lo, la in row]; k = np.array(k, float); b = base(k[:, 2], k[:, 3]); g = warp(b, k[:, :2], [(-300,-100),(320,-100),(950,-100),(-300,240),(950,240),(-300,600),(320,600),(950,600)], .5); f = lambda lo, la: (lambda q: q + g(q))(base(lo, la)); L = {}
	for lo in range(105, 44, -5): L['lon', lo] = f(np.full(120, float(-lo)), np.linspace(2, 30, 120))
	for la in range(5, 31, 5): lo = np.linspace(-112, -38, 300); L['lat', la] = f(lo, np.full(300, float(la)))
	for (kind, v), p in L.items():
		if kind == 'lon': print('west', v, [round(float(np.interp(-y, -p[:, 1], p[:, 0])), 1) for y in SQUARE])
		else: p = p[np.abs(p[:, 0] - 320) < 590]; q = np.polyfit(p[:, 0] - 320, p[:, 1], 5); print('north', v, [float(f'{c:.4g}') for c in q[::-1]], 'off', round(float(np.abs(np.polyval(q, p[:, 0] - 320) - p[:, 1]).max()), 2))
	return L

def lettering():
	t = np.zeros((H * 2, W * 2), np.uint8); [text_on(t, n, T(p) * 2, size * S * 2) for n, p, size in NAMES]; compass(t); g = np.zeros_like(t); [lines(g, [T(p) * 2], 2) for p in degrees().values()]; g[:int(SQUARE[0] * S * 2)] = 0; g[int(SQUARE[1] * S * 2):] = 0
	t = halve(t); return t, halve(g), np.clip(cv2.GaussianBlur(cv2.dilate(t, np.ones((9, 9), np.uint8)), (0, 0), 3), 0, 1)

def inked(p, m, colour, seed=8, wear=.25):  # ink on paper: not quite even, and a little brown at the rim
	e = 1 - wear * np.clip(.5 + .5 * noise(H, W, 5, seed) + .4 * noise(H, W, 90, seed + 1), 0, 1); p = mix(p, p * rgb('d9b98a'), np.clip(cv2.GaussianBlur(m, (0, 0), 2.2) * .35, 0, 1)); return mix(p, rgb(colour)[None, None], np.clip(m * e, 0, 1))

def rim(v, u, t, up):  # a step in the wood, light from the upper left
	h, w = v.shape[:2]
	for (a, b), (c, d), light in (((u, u), (w - u, u + t), up), ((u, u), (u + t, h - u), up), ((u, h - u - t), (w - u, h - u), not up), ((w - u - t, u), (w - u, h - u), not up)): v[b:d, a:c] = v[b:d, a:c] * (1.24 if light else .48)

def box(x0, y0, x1, y1, seed, colour, steps):  # a wooden box: its place, its picture and the shadow that it throws
	a, b = T((x0, y0)).astype(int), T((x1, y1)).astype(int); w, h = b - a; v = wood(seed, h, w); v = v / v.mean((0, 1)) * rgb(colour); [rim(v, *s) for s in steps]; s = np.zeros((H, W), np.float32); s[a[1]:b[1], a[0]:b[0]] = 1; return a, b, np.clip(v, 0, 1), cv2.warpAffine(cv2.GaussianBlur(s, (0, 0), 12), np.float32([[1, 0, 7], [0, 1, 9]]), (W, H)) * (1 - s)

def sea(land):
	"""Near the original: white and pale yellow paper, a yellow glow along the coasts, land in olive and ochre wash, mountains in pencil."""
	L = land.on; on = L > .5; off = far_from(on); inside = far_from(~on); P = mix(paper(H, W, 6, 'fefdf6', 'f1ebcb', .2), rgb('fdfcf5')[None, None], .4); halo = np.exp(-off / (105 + 45 * fbm(H, W, 300, 61, 3)).clip(40)) * (~on) * np.clip(.8 + .35 * fbm(H, W, 210, 66, 4), .3, 1.1)
	P = mix(P, P * rgb('fbf7cd'), np.clip(halo * 1.1, 0, 1)); P = mix(P, P * rgb('fbf8dc'), np.clip(.4 + .6 * fbm(H, W, 700, 62, 4), 0, 1) * .6); P = mix(P, P * rgb('a9a68c'), np.exp(-off / 9) * (~on) * .38)
	z, ux, uy, s = land.slope(7); rough = np.random.default_rng(2).standard_normal((H, W)).astype(np.float32); st = along(cv2.GaussianBlur(rough, (0, 0), 1.5) * 3, ux, uy, 17); st = st / st.std(); _, ux2, uy2, s2 = land.slope(13)
	dark = cv2.GaussianBlur(.6 * (ux * .62 + uy * .78) * np.clip(s / 38, 0, 1) ** .7 + .75 * (ux2 * .62 + uy2 * .78) * np.clip(s2 / 22, 0, 1) ** .7, (0, 0), 2.4)  # 1 on the slopes away from the light
	wash = np.clip(.5 + .28 * fbm(H, W, 120, 63, 5) + .12 * fbm(H, W, 14, 64, 3), 0, 1); G = mix(rgb('e6dc9b')[None, None], rgb('c3b25a')[None, None], wash); G = mix(G, rgb('efe9c6')[None, None], np.clip(np.clip(z / 2600, 0, 1) * .8, 0, .8) * np.clip(.6 - dark, 0, 1)); G = mix(G, rgb('8d7a35')[None, None], np.clip(np.clip(dark, 0, 1) * (.75 + .45 * np.clip(st, -1.5, 1.5) * .6) * .85, 0, .62))
	G = mix(G, rgb('4d4a42')[None, None], np.clip((dark - .36) * 1.9, 0, 1) * np.clip(.55 + .4 * st, 0, 1) * .42); G = mix(G, rgb('fbf7e0')[None, None], np.clip(np.clip(-dark, 0, 1) * np.clip(.6 + .5 * st, 0, 1) * 1.3, 0, .85)); G = G * (1 + .07 * cv2.GaussianBlur(rough, (0, 0), 1.2))[..., None]; P = mix(P, mix(G, G * rgb('b9a75a'), np.exp(-inside / 14) * .5), L * .96)
	c = land.outline(5.2); c = np.clip(c * .9 + cv2.GaussianBlur(c, (0, 0), 2.4) * .5, 0, 1) * np.clip(.78 + .25 * fbm(H, W, 30, 65, 3) + .12 * rough, 0, 1); P = mix(P, rgb('4c4a45')[None, None], c * .9); t, g, clear = lettering(); a, b, v, shadow = box(497.5, 427, 633, 471.5, 8, 'b4783e', ((0, 6, True), (30, 5, False)))
	for x in (520, 554, 588): q = T((x - .5, 436.5)).astype(int) - a; z_ = int(26 * S); v[q[1]:q[1] + z_, q[0]:q[0] + z_] *= .93  # for the three buttons
	glow = np.zeros((H, W), np.float32); [cv2.circle(glow, tuple(int(i) for i in T((x + .5, y + .5))), 34, 1, -1, cv2.LINE_AA) for x, y in TOWNS]; glow = np.clip(cv2.GaussianBlur(glow, (0, 0), 9) * .5, 0, 1); y = grid(H, 1)[0]; edge = np.exp(-np.minimum(y, H - y) / 150) * .07; out = {}
	for name in ('sea', 'sea_plain'):
		q = P
		if name == 'sea': q = mix(q, mix(q, rgb('fbf7e0')[None, None], .55), clear * L * .7); q = inked(q, g * (1 - .9 * clear) * .75, '2a241c'); q = inked(q, t, '15110d', 9, .08)
		q = q * (1 - edge[..., None] * np.array([.7, 1., 1.35], np.float32)); q = mix(q, rgb('fffdf0')[None, None], glow) * (1 - .5 * shadow)[..., None]; q[a[1]:b[1], a[0]:b[0]] = v; out[name] = q
	return out

def voyage(land):
	"""The land grey and white as in the original, with its shadow on the sea."""
	L = land.on; z, ux, uy, s = land.slope(6); z2, ux2, uy2, s2 = land.slope(16); dark = .5 * (ux * .62 + uy * .78) * np.clip(s / 60, 0, 1) ** .8 + .6 * (ux2 * .62 + uy2 * .78) * np.clip(s2 / 30, 0, 1) ** .8; c = rgb('d9d8d2')[None, None] * (1 + .035 * fbm(H, W, 220, 5, 5))[..., None]; c = mix(c, rgb('f4f3ee')[None, None], np.clip(-dark * 1.1 + .25 * np.clip(z2 / 2600, 0, 1), 0, .8)); c = mix(c, rgb('8c8c8a')[None, None], np.clip(dark * 1.25, 0, .72)).astype(np.float32)
	e = land.outline(4.6); e[:12][L[:12] < .4] = 0; e *= .85; c = mix(np.clip(c, 0, 1), rgb('2b2a28')[None, None], e); a = np.maximum(L, e); s = cv2.warpAffine(cv2.GaussianBlur(L, (0, 0), 10), np.float32([[1, 0, 7], [0, 1, 9]]), (W, H)) * .34
	full = a + s * (1 - a); return np.dstack([c * (a / np.maximum(full, 1e-3))[..., None], full])

def date():
	"""The box for the date of a voyage with its shadow, 10 pixels of the original's further on each side: it goes with the corner of the window."""
	(x, y), (r, b), v, shadow = box(413, 418, 638.5, 468, 9, 'a56c38', ((0, 7, True), (27, 5, False))); m = int(10 * S); o = np.dstack([np.zeros((H, W, 3), np.float32), .5 * shadow]); o[y:b, x:r] = np.dstack([v, np.ones(v.shape[:2])]); return o[y - m:b + m, x - m:r + m]

# --- what lies on the map
def soft(a, k): return np.clip(a * k + .5, 0, 1)
def with_shadow(q, w, h, dx, dy, blur, much, at=(0, 0)):  # in the middle of a cell of w, h, moved by at
	o = np.zeros((h, w, 4), np.float32); x, y = (w - q.shape[1]) // 2 + at[0], (h - q.shape[0]) // 2 + at[1]; a = np.zeros((h, w), np.float32); a[y:y + q.shape[0], x:x + q.shape[1]] = q[..., 3]; s = cv2.warpAffine(cv2.GaussianBlur(a, (0, 0), blur), np.float32([[1, 0, dx], [0, 1, dy]]), (w, h)) * much; full = a + s * (1 - a)
	c = np.zeros((h, w, 3), np.float32) + rgb('14100c'); c[y:y + q.shape[0], x:x + q.shape[1]] = mix(c[y:y + q.shape[0], x:x + q.shape[1]], q[..., :3], q[..., 3]); return np.dstack([c, full])

def bead(colour, d=45):  # a glossy ball with a dark edge, as in the original
	k = 4; n = (d + 8) * k; Y, X = grid(n, n); x = (X - n / 2 + .5) / (d * k / 2); y = (Y - n / 2 + .5) / (d * k / 2); r = np.hypot(x, y); q = np.clip(r / .86, 0, 1); z = np.sqrt(np.clip(1 - q * q, 0, 1)); nx, ny = x / .86, y / .86; b = rgb(colour); o = b[None, None] * (.22 + 1.02 * np.clip(-.50 * nx - .62 * ny + .60 * z, 0, 1))[..., None]
	o = o + (1 - o) * (np.clip(-.40 * nx - .50 * ny + .77 * z, 0, 1) ** 26 * .95)[..., None]; o = o + b * (np.clip(.55 * nx + .65 * ny + .25 * z, 0, 1) ** 3 * .5)[..., None]; o = np.where((r > .86)[..., None], rgb('0c0a10'), o); return smaller(np.dstack([np.clip(o, 0, 1), soft(1 - r, d * k / 4)]), n // k, n // k)

def ship(width=116, sail='fbfaf4', shade='a9b4c0'):  # a brown hull, white sails, a dark edge, so that one sees it at once
	k = 6; w, h = 150, 130; c = np.zeros((h * k, w * k, 3), np.float32); al = np.zeros((h * k, w * k), np.float32); Y, X = grid(h * k, w * k) / k; M = lambda p: (lambda m: (cv2.fillPoly(m, [fixed(catmull(p, 1.) * k)], 255, cv2.LINE_AA, 4), m.astype(np.float32) / 255)[1])(np.zeros((h * k, w * k), np.uint8)); at = lambda p: tuple(int(v * k * 16) for v in p)
	def put(m, col, edge=1.25): e = np.clip(cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(edge * 2 * k) | 1,) * 2)), (0, 0), k * .25), 0, 1); c[:] = mix(c, rgb('15100c')[None, None], e); al[:] = np.maximum(al, e); c[:] = mix(c, np.clip(col, 0, 1).astype(np.float32), m)
	def spar(p, q, t, col): cv2.line(c, at(p), at(q), tuple(map(float, rgb(col))), int(t * k), cv2.LINE_AA, 4); cv2.line(al, at(p), at(q), 1., int(t * k), cv2.LINE_AA, 4)
	def cloth(p, x0, x1, y0, y1): u = np.clip((X - x0) / (x1 - x0), 0, 1); v = np.clip((Y - y0) / (y1 - y0), 0, 1); put(M(p), mix(rgb(sail)[None, None], rgb(shade)[None, None], np.clip(.10 + .62 * u ** 1.6 + .25 * v ** 2, 0, 1)) * (1 + .05 * np.sin(u * 9))[..., None])  # full of wind: bright on the side of the light
	for x, t in ((48, 24), (77, 10), (104, 28)): spar((x, 96), (x, t), 2.9, '2a1a10'); spar((x, 96), (x, t), 1.8, '8a5a30')
	spar((34, 92), (8, 78), 3.8, '15100c'); spar((34, 92), (8, 78), 2.4, '8a5a30'); cloth([(12,77),(44,34),(46,58),(38,84),(12,77)], 12, 60, 34, 84)
	for x, (w0, w1), ys in ((104, (12, 16), ((34, 58), (61, 86))), (77, (14, 20), ((16, 42), (45, 84))), (48, (11, 15), ((30, 54), (57, 86)))):
		for i, (y0, y1) in enumerate(ys): q = w0 + (w1 - w0) * i; r = w0 + (w1 - w0) * (i + 1) * .8; cloth([(x - q, y0), (x + q, y0), (x + r + 5, (y0 + y1) / 2), (x + r + 1, y1), (x - 2, y1 - 3.5), (x - r + 1, y1), (x - q + 3., (y0 + y1) / 2), (x - q, y0)], x - r, x + r + 6, y0, y1)
	bow = Y - 101 + .0009 * (X - 76) ** 2; col = mix(rgb('b9793a')[None, None], rgb('4e2c12')[None, None], np.clip((Y - 88) / 28, 0, 1) ** .8); col = mix(col, rgb('e8b878')[None, None], np.exp(-(bow / 2.2) ** 2) * .85); col[(np.abs(((X - 6) % 11) - 5.5) < 1.6) & (np.abs(bow) < 1.7) & (X > 42) & (X < 116)] = rgb('2a160a'); put(M([(24,90),(34,94),(74,96),(108,93),(124,84),(127,86),(124,100),(116,113),(76,117),(46,114),(33,104),(24,90)]), col, 1.4)
	return smaller(np.dstack([c, al]), int(w * width / 122), int(h * width / 122))

def flag(colour):  # a pointed flag at a pole; the foot of the pole is at 9, 90
	k = 4; w, h = 64, 96; o = np.zeros((h * k, w * k, 4), np.float32); Y, X = grid(h * k, w * k) / k; a = (X > 12) & (X < 48) & (np.abs(Y - 23 - (X - 12) * .10) < 16 * (1 - (X - 12) / 36)); dark = rgb('140c0a'); c = rgb(colour)[None, None] * (1 + .28 * np.cos((X - 12) / 36 * 5.2 + .4))[..., None]; c = mix(c, np.ones(3, np.float32), np.exp(-((X - 24) / 9) ** 2 - ((Y - 19) / 7) ** 2) * .75)
	o[cv2.dilate(a.astype(np.uint8), np.ones((9, 9))) > 0] = np.r_[dark, 1]; o[a] = np.dstack([np.clip(c, 0, 1), np.ones_like(X)])[a]; o[(np.abs(X - 9) < 5) & (Y > 3) & (Y < 90)] = np.r_[dark, 1]; p = (np.abs(X - 9) < 2.9) & (Y > 5) & (Y < 88); o[p] = np.dstack([np.clip(rgb('b87a3c') * (1.2 - .16 * (X - 6))[..., None], 0, 1), np.ones_like(X)])[p]; return smaller(o, w, h)

def swords(blade, hilt, up):  # two crossed ones, for a battle that was lost (points up) or won
	k = 6; n = 72; o = np.zeros((n * k, n * k, 4), np.float32); Y, X = (grid(n * k, n * k) + .5) / k - n / 2
	for side in (-1, 1):
		u = (X * side + Y * (-1 if up else 1)) / np.sqrt(2); v = (X * side * (1 if up else -1) + Y) / np.sqrt(2)  # u along the blade to its point
		for grow, dark in ((2.0, True), (0, False)):
			b = (np.abs(v) < np.minimum(3.0, (43 - u) * .35) + grow) & (u > -17) & (u < 41 + grow); g = (np.abs(np.hypot(u + 17, v * .9) - 8.6) < 2.3 + grow) & (u < -15 + grow); h = (np.abs(v) < 2.5 + grow) & (u > -30 - grow) & (u < -16); m = b | g | h
			if dark: o[m] = np.r_[rgb('100c10'), 1]; continue
			o[b] = np.dstack([np.clip(rgb(blade)[None, None] * np.where(v * side < 0, 1.12, .66)[..., None], 0, 1), np.ones_like(X)])[b]; o[g | h] = np.dstack([np.clip(rgb(hilt)[None, None] * (1.05 - .05 * (v + u + 17))[..., None], 0, 1), np.ones_like(X)])[g | h]
	return smaller(o, n, n)

def scroll(high=96, w=190):  # the lavender sheet, rolled up at the upper left and at its foot. 227 x 118; the corner of the sheet is at 14, 6
	h_, w_ = int(118 * S), int(227 * S); Y, X = grid(h_, w_); u = X / S - 14; v = Y / S - 6; h = high; dk = rgb('8c8cf0'); one = np.ones(3, np.float32); sheet = ((u > 0) & (u < w) & (v > 0) & (v < h)).astype(np.float32); top = (np.hypot((u + 4.5) / 5.2, (v - 5.5) / 6.2) < 1).astype(np.float32); f = (v - h) / 6.
	bottom = np.maximum(((np.abs(f) < 1) & (u > -1.5) & (u < w + 9)).astype(np.float32), np.hypot((u - w - 9) / 3., f) < 1); al = np.maximum(np.maximum(sheet, top), bottom); im = np.zeros((h_, w_, 3), np.float32); c = rgb('d9d9fa')[None, None] * (1 + .018 * fbm(h_, w_, 240, 12, 4) + .02 * np.cos(u / w * 6))[..., None]; c = c * (1 - .20 * np.exp(-(h - 6 - v).clip(0) / 3.) - .10 * np.exp(-u.clip(0) / 4.))[..., None]
	c = mix(c, dk[None, None], np.clip(1 - np.abs(np.minimum(np.minimum(u, w - u), v) - .4) / .5, 0, 1) * .8); im = mix(im, np.clip(c, 0, 1), sheet); g = np.sqrt(np.clip(1 - f * f, 0, 1)); c = rgb('eef4ff')[None, None] * np.clip(.50 + .35 * g - .38 * f, .35, 1.05)[..., None]; im = mix(im, np.clip(mix(c, dk[None, None], (np.abs(f) > .90) * .75), 0, 1), bottom)
	for cx, cy, rx, ry in ((-4.5, 5.5, 5.2, 6.2), (.4, h, 3., 6.)): r = np.hypot((u - cx) / rx, (v - cy) / ry); im = mix(im, np.clip(mix((dk * .8)[None, None], rgb('24243c')[None, None], (.5 + .5 * np.sin(r * 13 - np.arctan2(v - cy, u - cx))) * .75), 0, 1), (r < 1).astype(np.float32))
	q = np.dstack([im, cv2.GaussianBlur(al, (0, 0), .7)]).astype(np.float32); q[..., :3] = np.where((al > 0)[..., None], im, dk); return with_shadow(q, w_, h_, 8, 10, 10, .42)

def marks():
	"""One picture of 1024x1024 at 4.5 pixels for one of the original's: seven beads of 72x72 (no country, pirates, England, Spain, the Dutch, France, the hero's) and the
	ship of 160x160 at x 504 in the first row; at y 160 six flags of 88x120, the foot of each pole at 21, 102, and the swords, lost and won, of 88x88; at y 280 the numbers 5 to 100 in steps
	of 5, ten in a row, each 64x48 and white; at y 376 the scroll of 1021x531."""
	o = np.zeros((1024, 1024, 4), np.float32); put = lambda q, x, y: o.__setitem__((slice(y, y + q.shape[0]), slice(x, x + q.shape[1])), q)
	for i, c in enumerate(('a8a8a8', '2c2c30', '8420d0', 'b4a814', '1f7a26', '3850e8', 'd01c20')): put(with_shadow(bead(c), 72, 72, 3, 4, 3, .45), 72 * i, 0)
	put(with_shadow(ship(), 160, 160, 5, 6, 4, .4), 504, 0)
	for i, c in enumerate(('4aa0c8', 'd2c81c', 'a040dc', '58c868', '7c84f4', 'd8202a')): put(with_shadow(flag(c), 88, 120, 4, 4, 3, .35), 88 * i, 160)
	put(with_shadow(swords('9c9ca4', '6c78e0', True), 88, 88, 3, 4, 3, .4), 528, 160); put(with_shadow(swords('d03038', '9838c8', False), 88, 88, 3, 4, 3, .4), 616, 160)
	for i in range(20): m = Image.new('L', (128, 96)); ImageDraw.Draw(m).text((64, 48), f'{5 * i + 5}°', font=ImageFont.truetype(FELL, int(8.6 * S * 2)), fill=255, anchor='mm'); a = np.asarray(m.resize((64, 48), Image.LANCZOS)).astype(np.float32) / 255; put(np.dstack([np.ones((48, 64, 3), np.float32), a]), 64 * (i % 10), 280 + 48 * (i // 10))
	put(scroll(), 0, 376); return o

if __name__ == '__main__':
	what = sys.argv[2:] or ['sea', 'voyage', 'marks']; land = Land(sys.argv[1]) if 'sea' in what or 'voyage' in what else None
	if 'sea' in what:
		for n, p in sea(land).items(): save(p, n)
	if 'voyage' in what: save(voyage(land), 'voyage'); write_webp(date(), 'date')
	if 'marks' in what: write_webp(marks(), 'marks', 95)
