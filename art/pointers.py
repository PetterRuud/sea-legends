# The mouse pointers for "New graphics": game/data/panels/pointers.webp, the original's 31 signs in its colours, drawn new. Two steps:
#   blender -b --factory-startup -P art/pointers.py -- <folder for the parts>        makes those that are different, most in one picture
#   uv run --with numpy,pillow,scipy python art/pointers.py <folder of the parts>     gives them their dark edge, and nine of them once more a white one for dark places
# In pointers.webp the 31 are in the order of the original's files, as the library counts them: 8 in a row, each in 45x35 of the original's pixels (640x480), one of which is
# EACH pixels here. Every shape fills the original's width and height, so that the point that counts stays where it was: FROM the upper left corner of its cell begins its picture.
# A pixel is .1 units in the models. All but the hand is made here by number, partly by art/icons.py; nothing is from the original but the sizes.
# The hand (art/hand.webp) is a picture of a model that was made with Tripo for this port: from above, as the original's, only turned, cut at the wrist and made lighter.
import math, os, random, sys

CELL, COLS, PER = (5.4, 3.6), 6, 90; HERE = os.path.dirname(os.path.abspath(__file__)); EACH = 5; FROM = (5, 2); pi = math.pi
SIZE = dict(normal=(14, 22), take=(18, 27), lens=(24, 17), speech=(23, 18), exit=(26, 22), pen=(23, 23), view=(22, 14), disable=(14, 14), ship=(24, 19), bag=(21, 16), fight=(23, 13), fighta=(23, 22), follow=(39, 19), attack=(13, 16), arrup=(12, 22), arrdn=(12, 22),
	pgup=(21, 22), pgdn=(21, 22), move=(22, 20), wait=(10, 20), textcur=(5, 20), inf=(21, 21))
ORDER = list(SIZE); WHITE = 'view exit lens normal ship speech take wait disable'.split()  # these again, with a white edge, one pixel larger on all sides; they come before "inf"


def pack(folder):
	import numpy as np
	from PIL import Image
	from scipy.ndimage import distance_transform_edt as edt
	grow = lambda a, r: Image.fromarray((np.clip(r + .5 - edt(np.asarray(a) < 128), 0, 1) * 255).astype('u1')); parts = Image.open(folder + '/pointers.png').convert('RGBA'); E = 20
	own = dict(take=Image.open(os.path.join(HERE, 'hand.webp')).convert('RGBA'), attack=Image.open(folder + '/attack.png'), inf=Image.open(folder + '/inf.png'), textcur=stroke(40))
	out = Image.new('RGBA', (8 * 45 * EACH, 4 * 35 * EACH)); names = [(n, False) for n in ORDER[:-1]] + [(n, True) for n in WHITE] + [('inf', False)]
	for k, (n, white) in enumerate(names):
		w, h = SIZE[n]; c = ORDER.index(n); x, y = c % COLS * 486 + 45, c // COLS * 324 + 45; i = own.get(n) or parts.crop((x - 24, y - 24, x + w * 9 + 24, y + h * 9 + 24)); i = i.crop(i.getchannel('A').point(lambda q: 255 * (q > 100)).getbbox())
		edge = .85 if n == 'take' else 0 if n == 'textcur' else 1; s = min((w - 2 * edge) * E / i.width, (h - 2 * edge) * E / i.height); i = i.resize((max(1, round(i.width * s)), max(1, round(i.height * s))), Image.LANCZOS)
		dx = edge * E if n in ('normal', 'pen', 'attack') else (w * E - i.width) / 2; dy = (h * E - i.height) / 2  # these three have their point in the corner
		if n == 'take': top = np.nonzero(np.asarray(i)[E // 2, :, 3] > 128)[0]; dx, dy = 5.7 * E - top.mean(), edge * E  # the tip of its finger is the point that counts
		p = Image.new('RGBA', (45 * E, 35 * E)); p.paste(i, (round((FROM[0] + white) * E + dx), round((FROM[1] + white) * E + dy))); b = Image.new('RGBA', p.size); a = p.getchannel('A')
		if white: b.paste((236, 236, 236, 255), (0, 0), grow(a, (1 + edge) * E))
		if edge: dark = Image.new('RGBA', p.size, (12, 8, 6, 255)); dark.putalpha(grow(a, edge * E)); b.alpha_composite(dark)
		b.alpha_composite(p); out.paste(b.resize((45 * EACH, 35 * EACH), Image.LANCZOS), (k % 8 * 45 * EACH, k // 8 * 35 * EACH))
	f = os.path.join(HERE, '../game/data/panels/pointers.webp'); os.makedirs(os.path.dirname(f), exist_ok=True); out.save(f, quality=92, alpha_quality=100, method=6); print(out.size, os.path.getsize(f) // 1024, 'KB')


def stroke(k):
	"""The mark for writing: a thin line with open ends, white above and black below, as it must be seen on light and dark paper. k: pixels for one of the original's."""
	import numpy as np
	from PIL import Image, ImageDraw
	m = Image.new('L', (5 * k, 20 * k)); d = ImageDraw.Draw(m); t = .95 * k
	for a, b in (((2.5, 2.2), (2.5, 17.8)), ((2.5, 2.4), (.55, .5)), ((2.5, 2.4), (4.45, .5)), ((2.5, 17.6), (.55, 19.5)), ((2.5, 17.6), (4.45, 19.5))):
		d.line([a[0] * k, a[1] * k, b[0] * k, b[1] * k], fill=255, width=round(t))
		for x, y in (a, b): d.ellipse([x * k - t / 2, y * k - t / 2, x * k + t / 2, y * k + t / 2], fill=255)
	q = np.clip((np.arange(m.height) / k - 3) / 13.5, 0, 1); a = np.zeros((m.height, m.width, 4), 'u1')
	for c, v in enumerate(((214, 255, 8), (255, 236, 8), (255, 222, 8))): a[..., c] = np.interp(q, [0, .12, 1], v)[:, None]
	a[..., 3] = np.asarray(m); return Image.fromarray(a)


if 'bpy' not in sys.modules and not sys.argv[0].lower().endswith('blender'):
	pack(sys.argv[1]); raise SystemExit

import bpy, bmesh
from mathutils import Euler, Matrix, Vector, noise as mnoise
ICONS = open(os.path.join(HERE, 'icons.py')).read().split('OTHERS = """')[0]; exec(ICONS, globals()); I = {'__file__': os.path.join(HERE, 'icons.py'), '__name__': 'icons'}; exec(ICONS, I)  # I: with its own helpers, as some have the same names here
c6 = lambda *c: tuple((v / 63) ** 2.2 for v in c)


def plain(colour, rough=.5, metallic=0.0, coat=0.0, glow=0.0, clear_=0.0):
	def build(n, l, p):
		for k, v in (('Base Color', (*colour, 1)), ('Roughness', rough), ('Metallic', metallic), ('Coat Weight', coat), ('Coat Roughness', .08), ('Transmission Weight', clear_)): p.inputs[k].default_value = v
		if glow: p.inputs['Emission Color'].default_value = (*colour, 1); p.inputs['Emission Strength'].default_value = glow
	return material('plain', build)


def slab(outline, z0, z1, mat, bevel=.05):
	"""A flat piece with this outline."""
	cu = bpy.data.curves.new('s', 'CURVE'); cu.dimensions, cu.fill_mode = '2D', 'BOTH'; s = cu.splines.new('POLY'); s.points.add(len(outline) - 1); s.use_cyclic_u = True
	for p, (x, y) in zip(s.points, outline): p.co = (x, y, 0, 1)
	cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = (z1 - z0) / 2 - bevel, bevel, 3, -bevel; o = bpy.data.objects.new('s', cu); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
	d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); q = bpy.data.objects.new('slab', d); q.location.z = (z0 + z1) / 2; bpy.context.collection.objects.link(q); d.materials.clear(); d.materials.append(mat); d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(30)); return q


wood_ = lambda: plain(c6(37, 25, 10), .5, 0, .2)
gold = lambda: plain(c6(54, 30, 8), .35, .4, .3)
dark = lambda: plain((.03, .03, .035), .6)
P = lambda x, y, z=0.0: (x / 10, -y / 10, z)


def tube(points, radii, mat, flat=1.0, steps=24, per=10):
	"""A soft body along points, with a radius at each."""
	p, r = [], []
	k = len(points)
	for i in range(k - 1):
		q = [Vector(points[min(max(i + j, 0), k - 1)]) for j in (-1, 0, 1, 2)]; w = [radii[min(max(i + j, 0), k - 1)] for j in (-1, 0, 1, 2)]
		for s in range(per + (i == k - 2)):
			t = s / per; f = lambda a, b, c, d: .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
			p.append(f(*q)); r.append(max(f(*w), .004))
	# round ends
	a, b = (p[0] - p[1]).normalized(), (p[-1] - p[-2]).normalized()
	head = [(p[0] + a * r[0] * math.sin(g), r[0] * math.cos(g)) for g in (1.5, 1.2, .8, .4)]; tail = [(p[-1] + b * r[-1] * math.sin(g), r[-1] * math.cos(g)) for g in (.4, .8, 1.2, 1.5)]
	line = head + list(zip(p, r)) + tail; v = []
	for i, (q, s) in enumerate(line):
		t = (line[min(i + 1, len(line) - 1)][0] - line[max(i - 1, 0)][0]).normalized(); u = t.cross(Vector((0, 0, 1))); u = u.normalized() if u.length > 1e-4 else Vector((1, 0, 0)); w = u.cross(t)
		v += [tuple(q + (u * math.cos(2 * pi * j / steps) + w * math.sin(2 * pi * j / steps) * flat) * s) for j in range(steps)]
	n = len(line); f = [(i * steps + j, i * steps + (j + 1) % steps, (i + 1) * steps + (j + 1) % steps, (i + 1) * steps + j) for i in range(n - 1) for j in range(steps)] + [tuple(range(steps)), tuple(range((n - 1) * steps, n * steps))]
	o = finish(mesh('tube', v, f), mat, 0, True); o.modifiers.clear(); return o


def field(x0, x1, y0, y1, height, colour, rough=.4, n=150, coat=.3):
	"""A skin given as height(x, y) with colour(x, y), in pixels of the original; None: nothing there."""
	nx, ny = n, int(n * (y1 - y0) / (x1 - x0)); at = {}; v, col, f = [], [], []
	for j in range(ny + 1):
		for i in range(nx + 1):
			x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny; h = height(x, y)
			if h is not None: at[i, j] = len(v); v.append((x / 10, -y / 10, h)); col.append(colour(x, y))
	for j in range(ny):
		for i in range(nx):
			q = [at.get(k) for k in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
			if None not in q: f.append(tuple(q))
	d = bpy.data.meshes.new('f'); d.from_pydata(v, [], f); d.shade_smooth(); a = d.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
	for k, c in enumerate(col): a.data[k].color = (*c, 1)
	o = bpy.data.objects.new('f', d); bpy.context.collection.objects.link(o)
	def skin(n_, l, p):
		c = n_.new('ShaderNodeVertexColor'); c.layer_name = 'Col'; l.new(c.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough; p.inputs['Coat Weight'].default_value = coat; p.inputs['Coat Roughness'].default_value = .15
	d.materials.append(material('skin', skin)); return o


blend = lambda a, b, t: tuple(p + (q - p) * min(1, max(0, t)) for p, q in zip(a, b))


def normal():
	q = [P(.6, .3), P(.6, 20.6), P(5.0, 16.9), P(7.2, 21.7), P(11.4, 20.6), P(9.0, 15.6), P(13.6, 13.6)]
	slab([(x, y) for x, y, _ in q], 0, .30, wood_(), .11)


def arrow_(x, top, bottom, up):
	s = 1 if up else -1; t, b = (top, bottom) if up else (bottom, top)
	m = wood_()
	slab([(p[0], p[1]) for p in (P(x, t), P(x - 5.6, t + s * 5.6), P(x - 1.9, t + s * 5.2), P(x - 1.7, b), P(x + 1.7, b), P(x + 1.9, t + s * 5.2), P(x + 5.6, t + s * 5.6))], 0, .3, m, .09)


def arrup(): arrow_(6, .4, 21.6, True)
def arrdn(): arrow_(6, .4, 21.6, False)
def pgup(): arrow_(5.6, .4, 21.6, True); arrow_(15.6, .4, 21.6, True)
def pgdn(): arrow_(5.6, .4, 21.6, False); arrow_(15.6, .4, 21.6, False)


def move():
	c = Vector(P(11, 10)); m = wood_(); q = []
	for k in range(4):
		a = pi / 2 * k; u, w = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); L = 1.08 if k % 2 == 0 else .98
		q += [c + u * .17 - w * .17, c + u * (L - .46) - w * .17, c + u * (L - .5) - w * .48, c + u * L, c + u * (L - .5) + w * .48, c + u * (L - .46) + w * .17]
	slab([(p.x, p.y) for p in q], 0, .3, m, .08)


def lens():
	c = (.95, -.88)
	I['ring'](.70, .13, gold(), (*c, .3))
	lathe([(0, .30), (.35, .33), (.62, .30), (.64, .26), (0, .2)], plain((.42, .66, .82), .08, 0, 1.0), (*c, 0), steps=48)
	tube([P(14.6, 3.4, .3), P(17, 2.2, .3), P(20, 2.4, .3)], [.10, .09, .10], gold())
	tube([P(20.2, 2.2, .3), P(21.4, 5, .3), P(21.8, 9, .3), P(21.2, 13.0, .3)], [.14, .18, .23, .17], wood_())


def speech():
	lip, tooth = (c6(36, 23, 10), c6(50, 50, 50))
	gap = (.02, .008, .006)
	cx, cy = 11.5, 8.4
	top = lambda x: 1.0 + .9 * math.exp(-((x - cx) / 1.7) ** 2) + 5.8 * (abs(x - cx) / 11.3) ** 2.3
	low = lambda x: 17.2 - 8.3 * (abs(x - cx) / 11.3) ** 2.5
	o0 = lambda x: cy - 2.0 * max(0, 1 - ((x - cx) / 8.8) ** 2) ** .7
	o1 = lambda x: cy + 1.9 * max(0, 1 - ((x - cx) / 8.8) ** 2) ** .7
	def height(x, y):
		a, b, c, d = top(x), o0(x), o1(x), low(x)
		if not (.3 < x < 22.7) or y < a or y > d or a > d: return None
		e = min(1, (11.2 - abs(x - cx)) / 5)
		if y < b: return .02 + .40 * max(0, e) ** .6 * max(0, math.sin(pi * ((y - a) / max(b - a, .01)) ** .8)) ** .7
		if y > c: return .02 + .52 * max(0, e) ** .6 * max(0, math.sin(pi * ((y - c) / max(d - c, .01)) ** 1.1)) ** .7
		t = abs(((x - cx) / 2.0) % 1 - .5); return .02 + .10 * min(1, (y - b) * 1.2, (c - y) * 1.2) * (1 - .8 * max(0, t - .4) * 10 * .3) if b + .45 < y < c - .45 else 0.0
	def colour(x, y):
		b, c = o0(x), o1(x)
		if y < b or y > c: return blend(lip, tuple(v * .6 for v in lip), .22 + .3 * mnoise.noise((x * 1.9, y * .22, 0)))
		t = abs(((x - cx) / 2.0) % 1 - .5); return blend(tooth, gap, max(0, t - .43) * 14) if b + .6 < y < c - .5 and abs(x - cx) < 7.6 else gap
	field(0, 23, 0, 18, height, colour, .32, 230, .5)


def view():
	skin, white = (c6(38, 25, 11), c6(52, 52, 52))
	iris = c6(33, 22, 8)
	cx, cy = 11, 7
	top = lambda x: 6.8 - 6.2 * max(0, 1 - (abs(x - cx) / 10.8) ** 2.0) ** .8
	low = lambda x: 7.2 + 6.2 * max(0, 1 - (abs(x - cx) / 10.8) ** 2.0) ** .8
	u0 = lambda x: 7.4 - 3.7 * max(0, 1 - ((x - 11.5) / 8.4) ** 2) ** .8
	u1 = lambda x: 7.4 + 3.5 * max(0, 1 - ((x - 11.5) / 8.4) ** 2) ** .8
	def height(x, y):
		a, b, c, d = top(x), u0(x), u1(x), low(x)
		if not (.3 < x < 21.7) or y < a or y > d: return None
		if y < b: return .02 + .30 * math.sin(pi * min(1, max(0, (y - a) / max(b - a, .01))) ** .7) ** .7 + .06
		if y > c: return .02 + .20 * math.sin(pi * min(1, max(0, (y - c) / max(d - c, .01)))) ** .7 + .06
		return .05 + .16 * (1 - ((x - 11.5) / 10) ** 2 - ((y - 7.3) / 8) ** 2)
	def colour(x, y):
		a, b, c, d = top(x), u0(x), u1(x), low(x)
		if y < b: return blend(skin, (.03, .012, .006), max(0, 1 - (b - y) / .7) + .55 * math.exp(-((y - (a * .55 + b * .45)) / .28) ** 2))
		if y > c: return blend(skin, (.05, .02, .01), max(0, 1 - (y - c) / .45))
		r = math.hypot(x - 11.6, y - 7.0)
		if math.hypot(x - 10.6, y - 5.9) < .62: return (1, 1, 1)
		if r < 1.35: return (.004, .004, .004)
		if r < 3.1: return blend(iris, tuple(v * .3 for v in iris), (r - 2.4) / .7) if r > 2.3 else blend(tuple(v * 1.7 for v in iris), iris, (r - 1.4))
		if x < 4.9: return blend((.55, .09, .06), white, (x - 3.6) / 1.3)
		return blend(white, tuple(v * .45 for v in white), 1 - (y - b) / 1.6)
	field(0, 22, 0, 14, height, colour, .3, 230, .5)


def disable():
	m = plain(c6(44, 6, 6), .45, 0, .3)
	q = []; c = Vector(P(7, 7))
	for k in range(4):
		a = pi / 4 + pi / 2 * k; u, w = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)); q += [c + u * .17 - w * .17, c + u * .88 - w * .17, c + u * .88 + w * .17]
	slab([(p.x, p.y) for p in q], 0, .28, m, .09)


def pen():
	white, shade = (c6(46, 46, 62), c6(28, 28, 60))
	m, d, s = plain(white, .6), plain(shade, .6), plain((.70, .62, .42), .5)
	a, b = Vector(P(.2, .2)), Vector(P(22.6, 22.6)); u = (b - a).normalized(); w = Vector((-u.y, u.x, 0)); L = (b - a).length
	bow = lambda t: a + u * L * t + w * .12 * math.sin(pi * t)
	tube([(*bow(t).xy, .16) for t in (0, .15, .4, .7, .96)], [.012, .04, .038, .028, .012], s)
	n = 64
	for i in range(n):
		t = .17 + .80 * i / n; l = .36 * math.sin(pi * min(1, max(0, (t - .15) / .85)) ** .62) ** .75 + .015
		for k in (-1, 1):
			p = bow(t); r = l * (1.0 if k > 0 else .82) * (.93 + .07 * math.sin(i * 7.3))
			if k < 0 and i in (30, 31, 47): r *= .45  # small gaps, as in a used feather
			e = p + w * k * r + u * r * .95; f = p + u * .040; g = e + u * .02
			finish(mesh('barb', [(*p.xy, .16), (*f.xy, .165), (*g.xy, .10 + .02 * (i % 2)), (*e.xy, .10)], [(0, 1, 2, 3)]), d if k > 0 and i % 6 < 2 or k > 0 and i % 2 else m, 0, False)


def limb(points, radii, m): return tube(points, radii, m)


def exit():
	cloth_ = plain(c6(38, 25, 11), .7)
	boot = plain(c6(42, 42, 11), .45, .1, .2)
	band = plain(c6(50, 50, 14), .4, .4)
	# the leg in front goes to the left, the other behind it to the right; shoes with curled toes
	tube([P(16.4, 6.5, .12), P(17.2, 10, .12), P(18.2, 13.4, .12)], [.24, .19, .15], plain((.035, .025, .018), .7))
	tube([P(18.4, 12.9, .14), P(20.2, 13.6, .16), P(22.0, 15.6, .16), P(23.6, 18.0, .14), P(23.2, 20.3, .14), P(21.2, 20.9, .14)], [.19, .24, .17, .13, .09, .04], boot)
	tube([P(17.4, 15.4, .14), P(18.4, 14.6, .15)], [.13, .16], boot)
	tube([P(15.2, 4.2, .32), P(13.8, 7.6, .36), P(11.6, 11.2, .34), P(10.6, 13.0, .32)], [.33, .31, .25, .20], cloth_)
	tube([P(11.2, 12.6, .34), P(9.0, 13.8, .36), P(6.6, 15.8, .34), P(4.2, 18.6, .30), P(2.0, 18.4, .28), P(1.4, 16.6, .28)], [.22, .29, .19, .14, .095, .04], boot)
	tube([P(12.2, 15.4, .30), P(10.8, 14.4, .32)], [.13, .17], boot)
	slab([(p[0], p[1]) for p in (P(11.6, .9), P(18.6, .9), P(18.6, 4.0), P(11.6, 4.0))], .1, .62, band, .1)


def group(build, x, y, size, turn=(-pi / 2, 0, 0), z=.2):
	"""An icon of art/icons.py, which stands on its ground, laid down; x, y: where its middle comes."""
	old = set(bpy.data.objects); random.seed(4); build(); new = [o for o in bpy.data.objects if o not in old]
	from mathutils import Euler
	bpy.context.view_layer.update(); r = Euler(turn).to_matrix().to_4x4(); pts = []
	for o in new:
		if o.parent is None: o.matrix_world = r @ o.matrix_world
	bpy.context.view_layer.update(); g = bpy.context.evaluated_depsgraph_get()
	for o in new:
		if o.type in ('MESH', 'FONT', 'CURVE'): pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
	lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]; k = size / 10 / (hi[0] - lo[0])
	m = Matrix.Translation(Vector(P(x, y, z)) - Vector([(a + b) / 2 * k for a, b in zip(lo, hi)])) @ Matrix.Scale(k, 4)
	for o in new:
		if o.parent is None: o.matrix_world = m @ o.matrix_world
	# Without their grain, as plain as the original's colours.
	for o in new:
		for s in getattr(o.data, 'materials', []) or []:
			if s: s.node_tree.nodes['Principled BSDF'].inputs['Normal'].links and s.node_tree.links.remove(s.node_tree.nodes['Principled BSDF'].inputs['Normal'].links[0])
	return new


tilt = lambda up, turn: Matrix.Rotation(-(pi / 2 - math.radians(up)), 3, 'X') @ Matrix.Rotation(turn, 3, 'Z')


def flat(points, z0, z1, m, bevel, dx=0): return slab([(p[0], p[1]) for p in (P(x + dx, y) for x, y in points)], z0, z1, m, bevel)


def bow_(a, b, c, n=8): return [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, b, c)) for t in [i / n for i in range(n + 1)]]  # a bent edge


def ship(x=0):
	"""Few big parts, so that one still sees the sails at the normal size. The bow to the left."""
	sail = plain(c6(50, 58, 60), .6)
	hull = plain(c6(34, 21, 7), .5, 0, .2); rail = plain(c6(52, 34, 16), .5)
	for q, y0, y1 in ((13.4, .5, 13), (19.6, 4.0, 13), (8.4, 4.4, 13)): rod(P(q + x, y0, .12), P(q + x, y1, .12), .05, hull)
	rod(P(7 + x, 12.6, .14), P(.6 + x, 11.0, .14), .045, hull)
	flat([(.9, 12.4), (5, 13.4), (19, 13.4), (23.4, 12.0), (22.6, 15.4), (21.2, 18.4), (6.2, 18.4), (3.4, 16.4)], 0, .34, hull, .10, x); flat([(2.4, 12.7), (5, 13.3), (19, 13.3), (23.3, 11.9), (23.1, 13.3), (19, 14.6), (5, 14.6), (3.0, 14.0)], .30, .42, rail, .03, x)
	for k in range(5): slab([(p[0], p[1]) for p in (P(x + 7.2 + 2.9 * k, 15.5), P(x + 8.5 + 2.9 * k, 15.5), P(x + 8.5 + 2.9 * k, 16.7), P(x + 7.2 + 2.9 * k, 16.7))], .30, .36, dark(), .01)
	flat(bow_((7.6, 4.6), (6.6, 9.4), (1.2, 11.6)) + bow_((1.2, 11.6), (5, 11.4), (7.9, 11.8)), .10, .26, sail, .05, x)  # the jib
	flat(bow_((10.7, 1.6), (9.8, 3.4), (9.9, 5.4)) + bow_((9.9, 5.4), (13, 4.7), (16.0, 5.4)) + bow_((16.0, 5.4), (16.3, 3.4), (15.8, 1.6)), .14, .36, sail, .09, x)
	flat(bow_((9.7, 6.0), (8.5, 8.8), (8.9, 12.2)) + bow_((8.9, 12.2), (12.6, 11.0), (16.6, 12.2)) + bow_((16.6, 12.2), (17.3, 9), (16.4, 6.0)), .16, .42, sail, .10, x)
	flat(bow_((18.1, 4.8), (17.4, 6.2), (17.7, 7.6)) + bow_((17.7, 7.6), (19.6, 7.1), (21.4, 7.6)) + bow_((21.4, 7.6), (21.6, 6), (21.0, 4.8)), .14, .34, sail, .07, x)
	flat(bow_((17.8, 8.2), (17.2, 10), (17.7, 11.8)) + bow_((17.7, 11.8), (20, 10.9), (22.6, 11.3)) + bow_((22.6, 11.3), (22.4, 9.6), (21.6, 8.2)), .14, .36, sail, .07, x)


def follow(): ship(0); ship(22.6)
def bag(): group(I['bag'], 10.5, 8, 20.6, tilt(22, -.32).to_euler(), .3)
def fight(): group(I['cannon'], 11.5, 6.6, 22.6, tilt(12, pi - .18).to_euler(), .3)


def fighta():
	group(I['cannon'], 11.5, 15.4, 22.6, tilt(12, pi - .18).to_euler(), .3)
	m = plain(c6(54, 63, 63), .4, 0, .2, .25)
	I['ring'](.30, .055, m, P(4.5, 4.5, .3))
	for k in range(4):
		a = pi / 2 * k; rod((.45 + .16 * math.cos(a), -.45 + .16 * math.sin(a), .3), (.45 + .46 * math.cos(a), -.45 + .46 * math.sin(a), .3), .05, m)


def wait():
	m = wood_(); b = plain(c6(20, 20, 58), .3, 0, .6)
	for y in (1.6, 18.4): slab([(p[0], p[1]) for p in (P(.5, y - 1.3), P(9.5, y - 1.3), P(9.5, y + 1.3), P(.5, y + 1.3))], 0, .5, m, .1)
	wide = lambda t: .05 + .33 * abs(math.sin(pi * (t * 2 % 1 if t % .5 else 0))) ** .65 if 0 < t < 1 else .3
	lathe([(max(.05, .36 * (1 - math.exp(-abs(t - .5) * 9)) * (1 if abs(t - .5) < .42 else .93)), t * 1.44) for t in [i / 48 for i in range(49)]], b, P(5, 17.2, .28), (-pi / 2, 0, 0), 40).rotation_euler = (-pi / 2, 0, 0)


def attack():
	"""A sabre with a blade that gets broader and an open guard, its point in the upper left corner."""
	steel, blue, pale = plain((.92, .95, .95), .4, 0, .2), plain((.16, .16, .75), .35, 0, .5), plain((.45, .45, .95), .35, 0, .5); A, B, C = (1.3, .7), (2.0, 7.2), (9.0, 12.6); n = 40; v, f = [], []
	for i in range(n + 1):
		t = i / n; x, y = [(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(A, B, C)]; dx, dy = [2 * (1 - t) * (b - a) + 2 * t * (c - b) for a, b, c in zip(A, B, C)]; l = math.hypot(dx, dy); nx, ny = -dy / l, dx / l; w = 1.2 * min(1, t / .22) ** .7 * (1 - .12 * t)
		v += [P(x + nx * w * .75, y + ny * w * .75, .05), P(x - nx * w * .1, y - ny * w * .1, .05 + .16 * w), P(x - nx * w * 1.05, y - ny * w * 1.05, .05)]
	for a in range(0, 3 * n, 3): f += [(a, a + 3, a + 4, a + 1), (a + 1, a + 4, a + 5, a + 2)]
	finish(mesh('blade', v, f), steel, 0, False).modifiers.clear()
	tube([P(7.0, 14.9, .25), P(8.3, 14.5, .3), P(9.6, 12.9, .34), P(11.0, 11.4, .3), P(11.6, 9.9, .25)], [.085, .075, .095, .075, .085], pale); tube([P(9.6, 12.9, .3), P(11.2, 14.3, .3), P(12.4, 15.4, .3)], [.09, .10, .125], blue)


def inf():
	"""An open scroll that stands, with a question mark on it."""
	paper, ink = plain((.70, .70, .98), .6), plain((.01, .10, .14), .6); r, H, W, n = 3.7, 9.0, 11.0, 60
	def roll(cy, cz, a0): return [(cy + r * (1 - .62 * (i / n) ** .9) * math.cos(a0 - 2.7 * pi * i / n), cz + r * (1 - .62 * (i / n) ** .9) * math.sin(a0 - 2.7 * pi * i / n)) for i in range(n + 1)]  # from the outside in
	line = roll(-r, 0, 0)[::-1] + [(0, H * k / 12) for k in range(1, 12)] + roll(r, H, pi); v = [p for y, z in line for p in ((-W / 20, y / 10, z / 10), (W / 20, y / 10, z / 10))]
	o = finish(mesh('paper', v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)]), paper, 0, True); o.modifiers.clear(); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness, m.offset = .045, 0
	c = bpy.data.curves.new('q', 'FONT'); c.body, c.size, c.align_x, c.extrude, c.offset = '?', 1.15, 'CENTER', .01, .035; c.font = bpy.data.fonts.load(os.path.join(HERE, '../game/data/josefin_slab.ttf')); q = bpy.data.objects.new('q', c); q.data.materials.append(ink)
	q.rotation_euler, q.location, q.scale = (pi / 2, 0, 0), (.06, -.05, .20), (1.25, 1, 1); bpy.context.collection.objects.link(q)


def ready(s, samples):
	s.render.engine = 'CYCLES'; bpy.ops.preferences.addon_enable(module='cycles'); p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
	for d in p.devices: d.use = True
	s.cycles.device, s.cycles.samples, s.cycles.use_denoising, s.render.film_transparent = 'GPU', samples, True, True


def alone(name, view, sky):
	"""A picture of its own for one, seen from there; light from the upper left."""
	clear(); globals()[name](); bpy.context.view_layer.update(); s = bpy.context.scene; ready(s, 48); s.render.resolution_x = s.render.resolution_y = 800; s.view_settings.look, s.view_settings.exposure = 'None', 0; s.view_settings.view_transform = 'Standard'
	g = bpy.context.evaluated_depsgraph_get(); p = []
	for o in s.objects:
		if o.type in ('MESH', 'FONT', 'CURVE'): e = o.evaluated_get(g); p += [o.matrix_world @ x.co for x in e.to_mesh().vertices]; e.to_mesh_clear()
	d = Vector(view).normalized(); r = (-d).to_track_quat('-Z', 'Y').to_matrix().to_4x4() if abs(d.z) < .99 else Matrix.Identity(4); p = [r.inverted() @ x for x in p]; lo, hi = [min(x[i] for x in p) for i in range(3)], [max(x[i] for x in p) for i in range(3)]
	c = bpy.data.cameras.new('c'); c.type, c.ortho_scale, c.clip_end = 'ORTHO', max(hi[0] - lo[0], hi[1] - lo[1]) * 1.05, 50; o = bpy.data.objects.new('c', c); o.matrix_world = r @ Matrix.Translation(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + 5)); bpy.context.collection.objects.link(o); s.camera = o
	w = bpy.data.worlds.new('w'); w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value, b.inputs[1].default_value = (*sky, 1), .5; s.world = w
	for power, at, size in ((4.4, (-.75, .6, .8), .15), (.6, (1, -.2, .6), .3)):
		l = bpy.data.lights.new('l', 'SUN'); l.energy, l.angle = power, size; o = bpy.data.objects.new('l', l); o.rotation_euler = (-(r.to_3x3() @ Vector(at))).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o)
	s.render.filepath = os.path.abspath(ARGS[0]) + f'/{name}.png'; bpy.ops.render.render(write_still=True)


clear(); random.seed(4)
for k, name in enumerate(ORDER):
	if name in ('take', 'attack', 'textcur', 'inf'): continue  # these have pictures of their own
	old = set(bpy.data.objects); globals()[name](); bpy.context.view_layer.update(); at = Vector((k % COLS * CELL[0] + .5, -(k // COLS) * CELL[1] - .5, 0))
	for o in set(bpy.data.objects) - old:
		if o.parent is None: o.matrix_world = Matrix.Translation(at) @ o.matrix_world
wide, high = COLS * CELL[0], 4 * CELL[1]; t = Vector((wide / 2, -high / 2, 0)); k = wide / 14; s = bpy.context.scene; ready(s, 96); s.render.resolution_x, s.render.resolution_y = round(wide * PER), round(high * PER); s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = 'AgX', 'AgX - Medium High Contrast', .35
c = bpy.data.cameras.new('c'); c.type, c.ortho_scale, c.clip_end = 'ORTHO', wide, 500; o = bpy.data.objects.new('c', c); o.location = t + Vector((0, 0, 40)); bpy.context.collection.objects.link(o); s.camera = o
for at, power, colour, size in [((-8, 10, 13), 3300, (1, .9, .76), 4), ((9, -4, 12), 500, (.75, .85, 1), 6), ((0, 16, 5), 900, (1, .88, .7), 4)]:
	d = bpy.data.lights.new('l', 'AREA'); d.energy, d.color, d.size = power * k * k, colour, size * k; q = bpy.data.objects.new('l', d); q.location = t + Vector(at) * k; q.rotation_euler = (-Vector(at)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(q)
wo = bpy.data.worlds.new('w'); wo.use_nodes = True; n, l = wo.node_tree.nodes, wo.node_tree.links; x, g = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeTexNoise'); r = ramp(n, [(.35, (.05, .04, .035)), (.5, (.32, .27, .22)), (.66, (.95, .88, .75))])
g.inputs['Scale'].default_value, g.inputs['Detail'].default_value = 1.3, 2; l.new(x.outputs['Generated'], g.inputs['Vector']); l.new(g.outputs[0], r.inputs[0]); l.new(r.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = 1; s.world = wo
s.render.filepath = os.path.abspath(ARGS[0]) + '/pointers.png'; bpy.ops.render.render(write_still=True); alone('attack', (0, 0, 1), (.5, .55, .65)); alone('inf', (-1, -1, .34), (.45, .5, .9)); print('MADE pointers')
