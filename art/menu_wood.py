# The wood of the menus for "New graphics": what Blender needs before, and everything that is made of its renders afterwards. Numbers and colours of the look are all here.
#   uv run --with numpy,pillow,opencv-python-headless,scipy python art/menu_wood.py <work folder> <maps|pages|pale|tile|frame|arrows|sky|ships> ...
# Order: maps, and art/ship_skies.py; then art/menu_page.py (twice, also "plain"), art/menu_pale.py and art/ship_pictures.py in Blender; then the others, which write to game/data/menu.
# Needs in <work folder>/tex, all by Poly Haven (CC0, 4K jpg): sapele_veneer_02_diffuse, sapele_veneer_02_displacement, sapele_veneer_diffuse, rosewood_veneer_02_diffuse.
import math, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

Image.MAX_IMAGE_PIXELS = None
D = os.path.join(os.path.abspath(sys.argv[1]), ''); OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'data', 'menu', ''); os.makedirs(OUT, exist_ok=True); os.makedirs(D + 'maps', exist_ok=True)
W, H, Z, X0 = 3840, 2160, 4.5, 480  # the board; Z of its pixels are one of the original's, and the page begins at X0
WOOD = np.array([190, 113, 77], np.float32)  # the middle tone of the original
RIM = np.array([222, 164, 112], np.float32)  # and of the rim of the chosen half
STAIN = np.array([.145, .17, .33], np.float32)  # how much darker a pale picture is than the wood; the port multiplies with it
LIGHT_LINE = .50  # how bright the light side of a scored line is

def st(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def save(name, a, quality):
	Image.fromarray(np.clip(a + .5, 0, 255).astype(np.uint8)).save(OUT + name, quality=quality, method=6); print(name, a.shape, os.path.getsize(OUT + name) // 1024, 'KB')
def soft(a, s, t=None): return cv2.GaussianBlur(a.astype(np.float32), (0, 0), sigmaX=s, sigmaY=t or s)

# ---- maps: colour, roughness and height of the board

def lin(a): a = a / 255.; return np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def enc(a): a = np.clip(a, 0, 1); return np.where(a < .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055) * 255
def tex(n, turn=0, gray=False): a = np.asarray(Image.open(D + f'tex/{n}.jpg').convert('L' if gray else 'RGB')).astype(np.float32); return np.rot90(a, turn) if turn else a
def part(t, x0, y0): return t[(np.arange(H) + y0) % t.shape[0]][:, (np.arange(W) + x0) % t.shape[1]]
def grade(a, contrast): # brings a piece of wood to the original's colour: its own light and dark around the wanted mean, with part of its own hue
	l = lin(a); r = l / l.reshape(-1, 3).mean(0); r = .35 * r + .65 * r.mean(-1, keepdims=True); return np.clip(lin(WOOD) * np.exp(np.log(np.maximum(r, .02)) * contrast), 0, 1)
def noise(sy, sx, seed): n = nd.gaussian_filter(np.random.default_rng(seed).standard_normal((H // 2, W // 2)).astype(np.float32), (sy / 2, sx / 2), mode='wrap'); return np.asarray(Image.fromarray(n / n.std()).resize((W, H), Image.BICUBIC))
def maps():
	c = np.exp(.62 * np.log(grade(part(tex('sapele_veneer_02_diffuse'), 300, 500), 1.15)) + .38 * np.log(grade(part(tex('sapele_veneer_diffuse', 1), 900, 200), .9)))
	c = c * np.exp(-.055 * (noise(16, 420, 1) * .6 + noise(5, 160, 2) * .4))[..., None]  # long, soft darker bands along the grain, as in the original's wood
	Image.fromarray(enc(c).astype(np.uint8)).save(D + 'maps/colour.png'); Image.fromarray(np.full((H, W), 107, np.uint8)).save(D + 'maps/rough.png')
	np.save(D + 'maps/height.npy', nd.gaussian_filter((part(tex('sapele_veneer_02_displacement', 0, True), 300, 500) / 255 - .5) * .10, .8).astype(np.float32))

# ---- pages: board.webp with its lines, town.webp without. The rim of the chosen half and the shadow beside the page are put on by the port (menu_page.gdshader); boxes and buttons are cut from town.webp

def page(plain):
	S = cv2.imread(D + f"render/page{'_plain' if plain else ''}.png", cv2.IMREAD_UNCHANGED)[..., 2::-1].astype(np.float32) / 257; S = S if S.shape[1] == W else cv2.resize(S, (W, H), interpolation=cv2.INTER_CUBIC)
	X = np.broadcast_to((np.arange(W, dtype=np.float32) + .5 - X0) / Z, (H, W)); Y = np.broadcast_to(((np.arange(H, dtype=np.float32) + .5) / Z)[:, None], (H, W)); g = WOOD / np.median(S[600:2000, 560:1860].reshape(-1, 3), 0); red = S[..., 0]
	# The metal and the stones keep their own colours; only the wood is turned to the middle tone.
	chain = np.zeros((H, W), np.float32)
	for d in (np.abs(Y - 1.9), np.abs(478.1 - Y)): chain = np.maximum(chain, (1 - st(4.2, 5.2, d)) * ((X > -1) & (X < 641)))
	for x in (1.9, 638.1) + (() if plain else (320,)): chain = np.maximum(chain, 1 - st(4.2, 5.2, np.abs(X - x)))
	for y in (6.3, 473.7): chain = np.maximum(chain, 1 - st(16.5, 18.5, np.hypot(X - 320, (Y - y) * 1.5)))
	for x in (4, 636):
		for y in (4, 476): chain = np.maximum(chain, 1 - st(6, 7, np.hypot(X - x, Y - y)))
	warm = np.clip((S[..., 1] / np.maximum(red, 1) - .56) * 9, 0, 1) + np.clip((S[..., 2] - S[..., 1]) / 40, 0, 1) + np.clip((red - S[..., 1] * 2.6) / 40, 0, 1); metal = (chain * np.clip(soft(np.clip(warm, 0, 1), 1.2) * 1.6, 0, 1))[..., None]
	q = S.mean(-1, keepdims=True); T = S * g * (1 - metal) + np.clip(q + (S - q) * 1.28, 0, 255) * 1.16 * metal
	# Calm: the slow differences of light over the page are made a little weaker, and a little more of its grain, as strong as in the original.
	slow = cv2.resize(soft(cv2.resize(T.mean(-1), (480, 270), interpolation=cv2.INTER_AREA), 25), (W, H)); T *= ((WOOD.mean() / slow) ** .6)[..., None] * (1 - chain[..., None]) + chain[..., None]
	l = T.mean(-1); T *= (np.clip(soft(l, 1.2) / soft(l, 60), .8, 1.2) ** .55 * (1 - chain) + chain)[..., None]
	if not plain: # the light side of each scored line
		wear = soft(np.random.default_rng(5).normal(size=(H, W)), 9); k = np.clip(LIGHT_LINE * (1 + .10 * wear / wear.std()), 0, .8); L = np.zeros((H, W), np.float32); b = lambda q: np.exp(-(q / .42) ** 2); inp = (X > 4) & (X < 636) & (np.abs(X - 320) > 4)
		for y in (43.5, 89.5): L = np.maximum(L, b(Y - y - 1.15) * inp)
		for l, r in ((7.5, 313.5), (327.5, 633.5)):
			on = (X > l) & (X < r); L = np.maximum(L, b(Y - 126.5 - 1.1) * on * (X > l + 1.6) * (X < r - 1.6)); L = np.maximum(L, b(Y - 474.5 - .45) * on); L = np.maximum(L, b(X - r - .45) * ((Y > 96) & (Y < 475)))
		T *= (1 + L * k * (1 - chain))[..., None]
	return T
def pages(): save('board.webp', page(False), 88); save('town.webp', page(True), 88)

# ---- pale: a darker tone for each thing, bare lines of wood at its edges

PW, PH = 1372, 1696  # 305x377 of the original
def tile_ship():
	global PW, PH
	size = PW, PH; PW, PH = 1152, 864; EDGE['tile'] = EDGE['fleet']; save('pale_tile.webp', cv2.resize(np.repeat(stain('tile')[..., None] * 204, 3, 2), (576, 432), interpolation=cv2.INTER_AREA), 70); PW, PH = size
def read(n): a = cv2.imread(D + f'render/{n}.png', cv2.IMREAD_UNCHANGED).astype(np.float32); a /= 65535. if a.max() > 255 else 255.; return cv2.resize(a, (PW, PH), interpolation=cv2.INTER_CUBIC)[..., [2, 1, 0, 3]]
def fibre(sx, sy, seed): r = soft(np.random.default_rng(seed).normal(size=(PH, PW)), sx, sy); return r / r.std()
def clouds(): # two heaps of cloud with a flat foot that run out to one side, and far islands on the horizon, where the original has some
	m = np.zeros((PH, PW), np.float32); isl = np.zeros_like(m)
	for x0, x1, base, high, seed in ((370, 1190, 340, 275, 3), (215, 585, 508, 118, 6)):
		r = np.random.default_rng(seed); q = np.zeros_like(m)
		for t, e, R in ((.02, .30, .20), (.08, .62, .24), (.17, .80, .26), (.27, 1.0, .30), (.38, .86, .25), (.47, .78, .20), (.54, .60, .20), (.62, .50, .15), (.69, .36, .15), (.76, .30, .11), (.82, .20, .10), (.88, .14, .07)):
			e *= r.uniform(.94, 1.06); x = x0 + (x1 - x0) * t; R *= high; y = base - e * high + R; cv2.circle(q, (int(x * 8), int(y * 8)), int(R * 8), 1, -1, cv2.LINE_AA, 3); cv2.rectangle(q, (int(x - R * .8), int(y)), (int(x + R * .8), base + 300), 1, -1)
		cv2.fillPoly(q, [np.array([[x0 - int(.12 * high), base], [x0, base - int(.18 * high)], [x0 + int((x1 - x0) * .85), base - int(.08 * high)], [x1, base]], np.int32)], 1, cv2.LINE_AA); q[base:] = 0; m = np.maximum(m, q)
	for x in range(560, PW): e = min(1, (x - 560) / 60) * (.4 + .6 * (x < 1000 or x > 1240)); h = (6 + 15 * max(0, math.sin((x - 560) / 120)) * e + 5 * abs(math.sin(x / 17.)) + 3 * abs(math.sin(x / 7.3 + 1))) * e; cv2.line(isl, (x, int(800 - h)), (x, 800), 1, 1)
	return np.maximum(m, isl)
def disc(n): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
# how far apart two depths, and two directions, have to be for a line; how wide the lines are, how strong, and how strong the joints between boards
EDGE = {'fleet': (.006, .35, 2, .55, 0), 'shop': (.0016, .085, 3, .92 * 1.35, .6), 'yard': (.004, .30, 3, .92 * 1.35, .35), 'arms': (.004, .30, 3, .92 * 1.35, .35)}
def stain(n):
	near, bend, wide, strong, joints = EDGE[n]; al = read(n)[..., 3]; half = lambda a: cv2.resize(a, (PW // 2, PH // 2), interpolation=cv2.INTER_AREA)
	def d(a): a = a if a.ndim == 3 else a[..., None]; o = np.zeros(a.shape[:2], np.float32); o[:, 1:-1] = np.abs(a[:, 2:] - a[:, :-2]).max(2); o[1:-1] = np.maximum(o[1:-1], np.abs(a[2:] - a[:-2]).max(2)); return o
	e = np.maximum(np.clip(d(half(read(n + '_id')[..., :3])) * 6, 0, 1), np.clip((d(half(read(n + '_depth')[..., 0])) - near) * .36 / near, 0, 1)); f = np.clip((d(half(read(n + '_normal')[..., :3] * 2 - 1)) - bend) * .77 / bend, 0, 1)
	E = cv2.resize(np.maximum(cv2.dilate(e, disc(wide)), cv2.dilate(f, disc(max(2, wide - 2))) * .8), (PW, PH), interpolation=cv2.INTER_CUBIC)
	if joints: # the dark lines between staves and boards, and the edges of iron bands, read from the picture with its light
		l = soft(np.sqrt(np.clip(read(n)[..., :3] / np.maximum(al, .05)[..., None], 0, 1) @ np.array([.3, .59, .11], np.float32)), 1.6); E = np.maximum(E * strong / .92, np.clip((cv2.morphologyEx(l, cv2.MORPH_BLACKHAT, disc(15)) - .045) * 16, 0, 1) * cv2.erode(al, np.ones((5, 5), np.uint8)) * joints).clip(0, 1) * .92
	else: E = E.clip(0, 1) * strong
	if n in ('yard', 'arms'): E *= cv2.erode((al > .5).astype(np.float32), disc(13))  # thin things on the bare wood need no line
	t = al * (1 - E); t = np.maximum(t, clouds() * (1 - al)) if n == 'fleet' else t
	return np.clip(soft(t, .8) * (1 + .09 * fibre(46, 1.1, 1) + .05 * fibre(14, .8, 2)), 0, 1.25)
def pale():
	for n in ('fleet', 'shop', 'yard', 'arms'):
		if os.path.exists(D + f'render/{n}_depth.png'): save(f'pale_{n}.webp', np.repeat(stain(n)[..., None] * 204, 3, 2), 60)  # 204 is once the stain

# ---- frame: 142x105 pixels of the original with 7 pixels of wood; and what lies under it gets a little shadow

def light(h, strength=1.): # height in pixels of the original -> factor for the colour; the light comes from the upper left. The same numbers are in shaders/menu_wood.gdshader
	h = soft(h, .9); gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8 * Z; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8 * Z; l = (-.50, -.58, .64); s = np.clip((l[2] - gx * l[0] - gy * l[1]) / np.sqrt(1 + gx * gx + gy * gy) / l[2], .12, 1.75)
	s = (1 + (s - 1) * strength) * (1 - np.clip(soft(h, 1.6 * Z) - h, 0, 3) * .13); up = np.clip(s - 1, 0, 1); dn = np.clip(1 - s, 0, 1); return np.stack([(1 + .62 * up) * (1 - .62 * dn), (1 + 1.05 * up) * (1 - .72 * dn), (1 + 1.35 * up) * (1 - .86 * dn)], -1)
def frame(w=142, h=105, t=7.):
	y, x = np.mgrid[0:round(h * Z), 0:round(w * Z)].astype(np.float32); X, Y = (x + .5) / Z, (y + .5) / Z; dx, dy = np.minimum(X, w - X), np.minimum(Y, h - Y); d = np.minimum(dx, dy); hh, ww = X.shape
	q = part(tex('rosewood_veneer_02_diffuse'), 700, 1500); g = np.where((dy <= dx)[..., None], q[200:200 + hh, 700:700 + ww], np.transpose(q[300:300 + ww, 1500:1500 + hh], (1, 0, 2))); g = lin(g).mean(-1, keepdims=True); g = (g / g.mean()) ** .30
	H_ = 2.2 * st(0, 1.0, d) - .72 * st(1.3, 2.0, d) * (1 - st(4.0, 5.4, d)) - 2.4 * st(5.9, 7.0, d); c = np.array([146, 94, 48], np.float32) * g ** 1.7 * light(H_, .9) * (1 - .45 * np.exp(-((dy - dx) / .16) ** 2))[..., None]
	a = st(-.02, .02, t - d); s = .55 * np.exp(-np.clip(np.minimum(X, Y) - t, 0, 99) / 1.1)  # of the frame, from the upper left
	save('frame.webp', np.concatenate([np.clip(c, 0, 255) * a[..., None], 255 * np.maximum(a, s * (dx > t) * (dy > t))[..., None]], -1), 90)

# ---- arrows: black and set into the wood like those of the buttons (art/buttons.py): up, down (12x22), and the small ones of a list, up and down (17x19)

def arrows():
	k = 16; S = np.zeros((22 * k, 64 * k, 4), np.float32); B = 8
	shapes = {0: [(6, 1.6), (10.6, 7.6), (9.4, 8.7), (6.9, 5.9), (6.9, 20.6), (5.1, 20.6), (5.1, 5.9), (2.6, 8.7), (1.4, 7.6)]}
	shapes[16] = [(x, 22 - y) for x, y in shapes[0]]; shapes[32] = [(8.5, 5.6), (13.6, 11.2), (12.9, 13.0), (8.5, 9.9), (4.1, 13.0), (3.4, 11.2)]; shapes[48] = [(x, 18.6 - y) for x, y in shapes[32]]
	def layer(dx, dy, colour, alpha, blur=0):
		m = np.zeros((22 * k * 4, 64 * k * 4), np.uint8)
		for o, q in shapes.items(): cv2.fillPoly(m, [np.round(np.array([[(o + dx + x) * k * 4 * 16, (dy + y) * k * 4 * 16] for x, y in q])).astype(np.int32)], 255, cv2.LINE_AA, 4)
		m = cv2.resize(m, (64 * k, 22 * k), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * alpha; m = soft(m, blur * k) if blur else m; a = m + S[..., 3] * (1 - m)
		S[..., :3] = (np.array(colour, np.float32) * m[..., None] + S[..., :3] * (S[..., 3] * (1 - m))[..., None]) / np.maximum(a, 1e-4)[..., None]; S[..., 3] = a
	layer(.55, .65, (255, 234, 222), 1, .06); layer(-.38, -.42, (70, 42, 18), .85, .06); layer(0, 0, (12, 12, 12), 1)
	save('arrows.webp', S * np.array([1, 1, 1, 255]), 90)

# ---- sky: what is behind the painted town in its frame

def sky(): save('town_sky.webp', np.asarray(Image.open(D + 'render/sky_day2.png').convert('RGB').crop((0, 230, 1280, 770)).resize((640, 455), Image.LANCZOS)).astype(np.float32), 85)

# ---- ships: the sky behind them; a little lighter in the dark, as the pictures are small; all but the two small ones nearer, as large as in the original

SHIPS = {'warship': 'night2', 'hooker': 'day2', 'pinnace': 'storm', 'galleon': 'day', 'fluyt': 'storm2', 'pink': 'day2', 'batship': 'evening', 'brig': 'dusk', 'frigate': 'night', 'wargal': 'dusk2'}
GAMMA = {'nigh': .80, 'even': .90, 'dusk': .94}
def ships():
	for k, sky in SHIPS.items():
		i = np.asarray(Image.open(D + f'render/ship_{k}.png')).astype(np.float32); i = i / 257 if i.max() > 255 else i; h, w = i.shape[:2]; s = np.asarray(Image.open(D + f'render/sky_{sky}.png').convert('RGB').resize((w, h), Image.LANCZOS)).astype(np.float32); a = i[..., 3:] / 255
		p = Image.fromarray((255 * np.clip((i[..., :3] * a + s * (1 - a)) / 255, 0, 1) ** GAMMA.get(sky[:4], 1)).astype(np.uint8)); x = .05 if k in ('warship', 'pinnace', 'galleon') else .10
		if k not in ('hooker', 'pink'): p = p.crop((round(w * x), round(h * .03), round(w * (x + .85)), round(h * .88)))
		save(f'ship_{k}.webp', np.asarray(p.resize((640, 455), Image.LANCZOS)).astype(np.float32), 86)

for what in sys.argv[2:]: globals()['tile_ship' if what == 'tile' else what]()
