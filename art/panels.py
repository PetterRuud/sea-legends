# The instruments and the messages of a battle for "New graphics": plates, ring, card, scales and marks in game/data/panels. The ships on them: art/panel_ships.py.
#   blender -b --factory-startup -P art/panels.py -- <folder with oak_veneer_01_Diffuse.jpg and _Rough.jpg> <folder for the parts> [names]     renders the parts
#   uv run --with numpy,pillow,scipy python art/panels.py <folder of the parts> [names]     paints water and ground, and writes everything into game/data/panels
# The wood is "Oak Veneer 01" of Poly Haven, the rocks are those of game/data/land (Poly Haven as well), both CC0; all else is made here by number.
# One unit is 10 of the original's 146x74 pixels of a plate, across; down a pixel is 1.2 times as high. A plate is 14.6 x 8.88 units, its picture has .4 more on all sides
# for the shadow. PER pixels are one unit, a little more than at 4K. Lines on scales, letters and numbers are drawn in the game, see game/src/new_panels.gd.
import math, os, random, sys

PER = 72; W, H = 14.6, 8.88; HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '../game/data/panels/')
WAVE, WAVE_HIGH = 979, 80  # pixels of one wave picture, which repeats


def paint(folder, only):
	import numpy as np
	from PIL import Image
	from scipy.ndimage import map_coordinates
	os.makedirs(OUT, exist_ok=True)
	def save(i, name, q=90):
		if only and name not in only: return
		i.save(OUT + name + '.webp', quality=q, alpha_quality=95, method=6); print(name, i.size, os.path.getsize(OUT + name + '.webp') // 1024, 'KB')
	def picture(rgb, a): a = np.broadcast_to(a, rgb.shape[:2]); return Image.fromarray((np.clip(np.dstack([rgb, a]), 0, 1) * 255 + .5).astype('u1'))
	def noise(h, w, scale, seed, octaves=5):
		r = np.random.default_rng(seed); out = np.zeros((h, w)); a = 1
		for o in range(octaves):
			s = scale / 2 ** o; g = r.random((int(h / s) + 4, int(w / s) + 4)); y, x = np.mgrid[0:h, 0:w] / s; out += a * map_coordinates(g, [y, x], order=3, mode='reflect'); a *= .5
		return (out - out.min()) / (out.max() - out.min())
	def ramp(t, stops): t = np.clip(t, 0, 1); xs = [s[0] for s in stops]; return np.stack([np.interp(t, xs, [s[1][k] for s in stops]) for k in range(3)], -1)
	# The sea from above, for the disc of the compass.
	n = 1024; r = np.random.default_rng(4); k = np.fft.fftfreq(n, 60 / n) * 2 * np.pi; kx, ky = np.meshgrid(k, k); q = np.hypot(kx, ky); q[0, 0] = 1
	s = np.exp(-1 / (q * 7.5 ** 2 / 9.8) ** 2) / q ** 4 * (.15 + ((kx * .8 + ky * .6) / q) ** 2) * np.exp(-(q * .25) ** 2); s[0, 0] = 0; h = np.fft.ifft2(np.sqrt(s) * (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n)))).real; h /= h.std()
	gy, gx = np.gradient(h); N = np.dstack([-gx * 5.6, -gy * 5.6, np.ones_like(h)]); N /= np.linalg.norm(N, axis=-1, keepdims=True); L = np.array([-.55, -.60, .58]); L /= np.linalg.norm(L); d = np.clip(N @ L, 0, 1); half = L + [0, 0, 1]; half /= np.linalg.norm(half); shine = np.clip(N @ half, 0, 1) ** 60
	c = ramp(.5 + h * .16 + (d - .55) * .9, [(0, (.012, .045, .26)), (.45, (.035, .12, .50)), (.75, (.10, .27, .72)), (1, (.42, .62, .92))]); c = c * (.72 + .5 * d[..., None]) + shine[..., None] * np.array([.55, .62, .70]) * .55
	y, x = np.mgrid[0:n, 0:n] / n - .5; far = np.hypot(x, y); c *= (1.08 - 1.44 * np.clip(far - .32, 0, 1)[..., None]); i = picture(c[56:968, 56:968], np.ones((912, 912))).resize((508, 508), Image.LANCZOS); a = np.asarray(i).copy(); y, x = np.mgrid[0:508, 0:508] - 253.5; a[..., 3] = np.clip(253 - np.hypot(x, y), 0, 1) * 255; save(Image.fromarray(a), 'water', 86)
	# The edge of the water: three moments of its movement, below each other. Each repeats from left to right.
	w, big, high = 1224, 100, 3; sheet = Image.new('RGBA', (WAVE, 3 * WAVE_HIGH))
	for m in range(3):
		x = np.arange(w) / w * 2 * np.pi; y = np.mgrid[0:big, 0:w][0]; rgb = np.zeros((big, w, 3)); alpha = np.zeros((big, w))
		for layer, (lift, col, col2, f, amp) in enumerate([(26, (.20, .36, .80), (.55, .70, .97), 4, 15), (40, (.11, .22, .68), (.42, .58, .95), 5, 13), (56, (.06, .12, .55), (.25, .42, .88), 6, 11)]):
			ph = m * 2 * np.pi / 3 * (1 if layer % 2 else -1) + layer * 1.7; v = np.abs(np.sin((x * f + ph) / 2)) ** .75; top = lift + amp * (v - .5) + 1.6 * np.sin(11 * x + ph) + 1.0 * np.sin(23 * x + layer)
			t = (y - top) / 26; g = np.clip(y - top + .5, 0, 1); cc = ramp(t + (noise(big, w, 40, 9 + layer + m) - .5) * .5, [(0, (.93, .96, 1.0)), (.10, col2), (.9, col), (1, col)]); rgb = rgb * (1 - g[..., None]) + cc * g[..., None]; alpha = np.maximum(alpha, g)
		sheet.paste(picture(rgb, alpha).resize((WAVE, WAVE_HIGH), Image.LANCZOS), (0, m * WAVE_HIGH))
	save(sheet, 'waves')
	# The water of the depth, with the sky over it, and the sand.
	w, h_ = 1224, 700; y = np.linspace(0, 1, h_)[:, None] + (noise(h_, w, 260, 3) - .5) * .10; c = ramp(y * np.ones((1, w)), [(0, (.36, .55, .90)), (.08, (.20, .36, .80)), (.22, (.09, .18, .62)), (.5, (.035, .07, .42)), (1, (.012, .02, .22))])
	ray = np.clip(noise(1, w, 120, 8)[0][None, :], 0, 1); c += (ray[..., None] - .4) * .10 * np.exp(-y * 4)[..., None]; save(picture(c, np.ones((h_, w))).convert('RGB').resize((408, 233), Image.LANCZOS), 'deep')  # soft, so it may be small
	w, h_ = 1224, 880; line = 26 + 30 * noise(1, w, 420, 21, 4)[0]; y, x = np.mgrid[0:h_, 0:w]; base = noise(h_, w, 300, 22, 7); d = y - line; wide = np.asarray(Image.fromarray(noise(h_, w // 4, 70, 27, 5).astype('f4')).resize((w, h_), Image.BICUBIC))
	rip = np.sin((y + 70 * base + 16 * np.sin(x / 170)) / (6 + y / 80)); rip = np.sign(rip) * np.abs(rip) ** .7; t = .66 - d / 1500 + (wide - .5) * .8 + (base - .5) * .25 + rip * .085 * np.exp(-d / 500) + .22 * np.exp(-d / 14)
	c = ramp(t, [(0, (.15, .085, .03)), (.3, (.36, .21, .07)), (.52, (.56, .34, .13)), (.72, (.80, .53, .25)), (1, (.98, .80, .52))]) * (.90 + .22 * noise(h_, w, 5, 23, 2))[..., None]; c = c * .87 + np.array([14, 36, 120]) / 255 * .13; save(picture(c, np.clip(d + .5, 0, 1)).resize((816, 587), Image.LANCZOS), 'sand', 84)
	for name in sorted(os.listdir(folder)):
		if name[:6] != 'panel_' or name[-4:] != '.png': continue
		i = Image.open(folder + '/' + name).convert('RGBA'); name = name[6:-4]
		edge = dict(plate=.4, depth=.4, message=.4, ring=.38, gauge=.4, tag_wind=.17, tag_speed=.17, ruler_hull=.19, ruler_sails=.19).get(name)
		if edge:  # their shadow gets weaker to the edge of the picture
			a = np.asarray(i).astype(float); h_, w = a.shape[:2]; y, x = np.mgrid[0:h_, 0:w]; d = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h_ - 1 - y)) / (edge * PER); k = np.clip(d, 0, 1) ** 1.2; k[a[..., 3] > 235] = 1; a[..., 3] *= k; i = Image.fromarray(a.astype('u1'))
		if name == 'rocks':  # between the stones it is dark, not open water
			a = np.asarray(i).astype(float); h_, w = a.shape[:2]; top = np.argmax(np.vstack([a[..., 3] > 128, np.ones((1, w), bool)]), 0); top = np.array([top[max(0, x - 40):x + 41].max() for x in range(w)]).astype(float); top = np.convolve(np.pad(top, 30, 'edge'), np.ones(61) / 61, 'valid'); b = np.clip((np.mgrid[0:h_, 0:w][0] - top - 12) / 10, 0, 1)
			f = a[..., 3:] / 255; out = f + (1 - f) * b[..., None]; a[..., :3] = (a[..., :3] * f + np.array([20, 24, 24]) * (1 - f) * b[..., None]) / np.maximum(out, 1e-3); a[..., 3:] = out * 255; a[..., :3] = a[..., :3] * .84 + np.array([14, 36, 120]) * .16; i = Image.fromarray(a.astype('u1'))
		save(i, name)


if 'bpy' not in sys.modules and not sys.argv[0].lower().endswith('blender'):
	paint(sys.argv[1], sys.argv[2:]); raise SystemExit

import bpy, bmesh
from mathutils import Vector
exec(open(os.path.join(HERE, 'icons.py')).read().split('OTHERS = """')[0], globals())  # its materials and simple shapes
WOODS, PARTS, ONLY = ARGS[0], os.path.abspath(ARGS[1]) + '/', ARGS[2:]; os.makedirs(PARTS, exist_ok=True); random.seed(3)
X = lambda px: px / 10 - W / 2  # from pixels of a plate to units
Y = lambda py: H / 2 - py * 1.2 / 10


def walnut():
	"""The oak, stained dark and polished."""
	def build(n, l, p):
		t, m = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeMapping'); m.inputs['Scale'].default_value = (.06,) * 3; l.new(t.outputs['Object'], m.inputs[0])
		def tex(kind, data):
			x = n.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(f'{WOODS}/oak_veneer_01_{kind}.jpg', check_existing=True); x.projection, x.projection_blend = 'BOX', .2
			if data: x.image.colorspace_settings.name = 'Non-Color'
			l.new(m.outputs[0], x.inputs[0]); return x.outputs[0]
		h = n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = 1.1; g = n.new('ShaderNodeGamma'); g.inputs[1].default_value = 1.7; x = n.new('ShaderNodeMix'); x.data_type, x.blend_type = 'RGBA', 'MULTIPLY'; x.inputs['Factor'].default_value = 1; x.inputs[7].default_value = (.40, .20, .10, 1)
		l.new(tex('Diffuse', False), h.inputs['Color']); l.new(h.outputs[0], g.inputs[0]); l.new(g.outputs[0], x.inputs[6]); l.new(x.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value, p.inputs['Coat Weight'].default_value, p.inputs['Coat Roughness'].default_value = .38, .45, .25
		b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = .4, .04; q = n.new('ShaderNodeRGBToBW'); l.new(tex('Diffuse', False), q.inputs[0]); l.new(q.outputs[0], b.inputs['Height']); l.new(b.outputs[0], p.inputs['Normal'])
	return material('walnut', build)


brass = lambda: metal((.83, .55, .19), (.60, .36, .10), .26, 2.2, .04)
scale = lambda: metal((.80, .56, .22), (.60, .36, .10), .34, 2.2, .04)  # duller, so that its lines are easy to see


def plain(colour, rough=.5, glow=0.0):
	def build(n, l, p):
		p.inputs['Base Color'].default_value = (*colour, 1); p.inputs['Roughness'].default_value = rough
		if glow: p.inputs['Emission Color'].default_value = (*colour, 1); p.inputs['Emission Strength'].default_value = glow
	return material('plain', build)


def slab(outline, z0, z1, mat, bevel=.05, holes=()):
	"""A flat piece with this outline, with holes."""
	cu = bpy.data.curves.new('s', 'CURVE'); cu.dimensions, cu.fill_mode = '2D', 'BOTH'
	for line in (outline, *holes):
		s = cu.splines.new('POLY'); s.points.add(len(line) - 1); s.use_cyclic_u = True
		for p, (x, y) in zip(s.points, line): p.co = (x, y, 0, 1)
	cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = (z1 - z0) / 2 - bevel, bevel, 3, -bevel; o = bpy.data.objects.new('s', cu); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
	d = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); q = bpy.data.objects.new('slab', d); q.location.z = (z0 + z1) / 2; bpy.context.collection.objects.link(q); d.materials.clear(); d.materials.append(mat); d.shade_smooth(); d.set_sharp_from_angle(angle=math.radians(30)); return q


def rounded(w, h, r, at=(0, 0), steps=10):
	x, y = w / 2 - r, h / 2 - r; return [(at[0] + sx * x + r * math.cos(a0 + pi / 2 * k / steps), at[1] + sy * y + r * math.sin(a0 + pi / 2 * k / steps)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 3 * pi / 2)) for k in range(steps + 1)]


def circle(r, at=(0, 0), n=200): return [(at[0] + r * math.cos(2 * pi * i / n), at[1] + r * math.sin(2 * pi * i / n)) for i in range(n)]


def shoot(name, w, h, soft=1.6, middle=(0, 0, 0), shadow=0.0, way=None):
	"""Straight from above on w x h units, with the light from the upper left. shadow: how high the ground is that the shadow falls on, or None."""
	s = bpy.context.scene; s.render.engine = 'CYCLES'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
	for d in pr.devices: d.use = True
	s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'GPU', 128, True; s.render.film_transparent = True; s.render.resolution_x, s.render.resolution_y = round(w * PER), round(h * PER); s.view_settings.view_transform, s.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
	c = bpy.data.cameras.new('c'); c.type, c.ortho_scale, c.clip_end = 'ORTHO', max(w, h), 500; o = bpy.data.objects.new('c', c); t = Vector(middle); o.location = t + (Vector(way) * -40 if way else Vector((0, 0, 40))); o.rotation_euler = Vector(way).to_track_quat('-Z', 'Y').to_euler() if way else (0, 0, 0); bpy.context.collection.objects.link(o); s.camera = o; k = max(w, h) / 14
	for at, power, colour, wide in [((-8, 10, 13), 3300, (1, .9, .76), soft), ((9, -4, 12), 500, (.75, .85, 1), 6), ((0, 16, 5), 900, (1, .88, .7), 4)]:
		if way: at = (at[0], -at[2], at[1])
		d = bpy.data.lights.new('l', 'AREA'); d.energy, d.color, d.size = power * k * k, colour, wide * k; q = bpy.data.objects.new('l', d); q.location = t + Vector(at) * k; q.rotation_euler = (-Vector(at)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(q)
	wo = bpy.data.worlds.new('w'); wo.use_nodes = True; n, l = wo.node_tree.nodes, wo.node_tree.links; x, g = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeTexNoise'); r = ramp(n, [(.35, (.05, .04, .035)), (.5, (.32, .27, .22)), (.66, (.95, .88, .75))])  # the room, for the metal
	g.inputs['Scale'].default_value, g.inputs['Detail'].default_value = 1.3, 2; l.new(x.outputs['Generated'], g.inputs['Vector']); l.new(g.outputs[0], r.inputs[0]); l.new(r.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = .7; s.world = wo
	if shadow is not None: e = mesh('g', [(-90, -90, shadow), (90, -90, shadow), (90, 90, shadow), (-90, 90, shadow)], [(0, 1, 2, 3)]); e.is_shadow_catcher = True
	s.render.filepath = PARTS + f'panel_{name}.png'; bpy.ops.render.render(write_still=True); print('MADE', name)


def board(holes=()):
	slab(rounded(W - .3, H - .3, .15), 0, .25, walnut(), .03, holes); slab(rounded(W, H, .22), 0, .42, brass(), .09, [rounded(W - .52, H - .52, .12)[::-1]])


def frame(x0, x1, y0, y1): w, h, c = x1 - x0, y0 - y1, ((x0 + x1) / 2, (y0 + y1) / 2); slab(rounded(w + .24, h + .24, .12, c), .2, .42, brass(), .06, [rounded(w - .1, h - .1, .05, c)[::-1]])


def hole(x0, x1, y0, y1): return [(x0, y1), (x1, y1), (x1, y0), (x0, y0)]


def ruler(w, h, at=(0, 0), z=.25): slab(rounded(w, h, .05, at), z, z + .11, scale(), .03)


def plate(): board(); shoot('plate', W + .8, H + .8)


def ruler_hull(): ruler(10, .62); shoot('ruler_hull', 10.4, 1.0, shadow=.25)


def ruler_sails(): ruler(.62, 7); shoot('ruler_sails', 1.0, 7.4, shadow=.25)


def depth():
	at = X(8), X(121), Y(8), Y(69); board([hole(*at)]); frame(*at); ruler(.85, 5.9, (X(131.5), Y(44.5))); shoot('depth', W + .8, H + .8)


def message():
	at = X(6), X(56), Y(17.5), Y(56.5); board([hole(*at)]); frame(*at); x0, x1, y0, y1 = X(62), X(139.5), Y(8.5), Y(65.5); rag = []
	def paper(n, l, p):
		x = noise(n, l, .55, detail=9); r = ramp(n, [(.3, (.50, .33, .15)), (.5, (.70, .53, .30)), (.7, (.80, .65, .42))]); l.new(x.outputs[0], r.inputs[0]); l.new(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .9; bump(n, l, noise(n, l, 5).outputs[0], p, .2)
	q = rounded(x1 - x0, y0 - y1, .1, ((x0 + x1) / 2, (y0 + y1) / 2), 4)
	for a, b in zip(q, q[1:] + q[:1]):
		k = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / .12)); rag += [(a[0] + (b[0] - a[0]) * i / k + random.uniform(-.03, .03), a[1] + (b[1] - a[1]) * i / k + random.uniform(-.03, .03)) for i in range(k)]
	slab(rag, .26, .30, material('paper', paper), .01)
	for x in (x0 + .25, x1 - .25):
		for y in (y0 - .25, y1 + .25): lathe([(.11, 0), (.10, .05), (.05, .09), (0, .1)], brass(), (x, y, .3), steps=24)
	shoot('message', W + .8, H + .8)


def ring(): lathe([(4.02, .0), (4.02, .52), (4.08, .60), (4.16, .62), (4.22, .56), (4.30, .56), (4.36, .50), (4.42, .30), (4.42, 0)], brass(), steps=200); shoot('ring', 9.6, 9.6)


def card():
	"""With the points; it turns under the ring."""
	def paper(n, l, p):
		x = noise(n, l, .7, detail=9); r = ramp(n, [(.3, (.62, .50, .30)), (.55, (.80, .70, .50)), (.7, (.86, .77, .58))]); l.new(x.outputs[0], r.inputs[0]); l.new(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .7
	slab(circle(4.05), 0, .1, material('card', paper), .01, [circle(3.02)[::-1]]); ink = plain((.03, .02, .015), .7)
	for i in range(72): a = 2 * pi * i / 72; l = .22 if i % 3 == 0 else .12; box((l, .035, .01), ((3.98 - l / 2) * math.cos(a), (3.98 - l / 2) * math.sin(a), .105), ink, 0, (0, 0, a))
	for r in (3.09, 3.72): slab(circle(r + .015), .1, .11, ink, .001, [circle(r - .015)[::-1]])
	for i in range(1, 8, 2): c, s = math.cos(pi / 4 * i), math.sin(pi / 4 * i); slab([((3.42 + u) * c - w * s, (3.42 + u) * s + w * c) for u, w in ((.24, 0), (0, .11), (-.24, 0), (0, -.11))], .1, .112, ink, .001)
	shoot('card', 8.6, 8.6, shadow=None)


def gauge(): slab(rounded(1.9, 8.2, .2), 0, .22, walnut(), .03); slab(rounded(2.1, 8.4, .25), 0, .36, brass(), .07, [rounded(1.75, 8.05, .12)[::-1]]); ruler(.95, 6.7, (.32, .35)); shoot('gauge', 2.9, 9.2)


def slide():
	"""What shows the value on a scale; it points to the right. Blued steel."""
	slab([(-.55, .2), (-.55, -.2), (.1, -.2), (.5, 0), (.1, .2)], .1, .24, metal((.34, .55, .85), (.14, .30, .58), .3, 4, .05), .04); lathe([(.1, .24), (.1, .3), (0, .33)], brass(), (-.3, 0, 0), steps=32); shoot('slide', 1.5, .9, shadow=None)


def arrow():
	"""It points up. Steel, with two faces of the head and many thin barbs."""
	m, e, z, long, n = metal((.80, .86, .95), (.38, .47, .60), .3, 3, .1), metal((.38, .47, .60), (.23, .28, .36), .4), .25, 2.1, 15; rod((0, -long / 2 + .05, z), (0, long / 2 - .3, z), .036, m)
	for s in (-1, 1): finish(mesh('head', [(0, long / 2, z), (s * .17, long / 2 - .52, z), (0, long / 2 - .40, z + .09), (0, long / 2 - .40, z - .05)], [(0, 1, 2), (0, 1, 3), (1, 2, 3)]), m, 0, False)
	for i in range(n):
		y = -long / 2 + .045 * i; l = .21 * min(1, (n - i) / 4) * (.8 + .2 * min(1, i / 3))
		for s in (-1, 1): q = [(s * .02, y + .13), (s * l, y - .03), (s * l * 1.02, y - .008), (s * .02, y + .168)]; slab(q if s < 0 else q[::-1], z - .012, z + .02, e if i % 5 == 4 else m, .004)
	shoot('arrow', .9, long + .3, shadow=None)


def tag(text):
	slab(rounded(1.95, .74, .08), 0, .16, metal((.86, .62, .25), (.74, .50, .18), .34, 3, .12), .04); c = bpy.data.curves.new('t', 'FONT'); c.body, c.size, c.extrude, c.bevel_depth, c.offset = text, .58, .004, .008, .020; c.font = bpy.data.fonts.load(os.path.join(HERE, '../game/data/josefin_slab.ttf')); c.align_x = c.align_y = 'CENTER'
	o = bpy.data.objects.new('t', c); o.location, o.scale.x = (0, -.02, .17), .95; bpy.context.collection.objects.link(o); c.materials.append(plain((.012, .006, .002), .8)); shoot('tag_' + text.lower(), 2.3, 1.1)


iron = lambda: metal((.10, .10, .11), (.04, .04, .045), .35, 6, .2)


def iron_ball(r, x=0, y=0, z=.25): lathe([(r * math.cos(a), r * math.sin(a)) for a in [pi / 2 * k / 24 for k in range(-24, 25)]], iron(), (x, y, z), steps=48)


def shot_0(): iron_ball(.24); shoot('shot_0', 1.0, 1.0, shadow=None)  # a ball


def shot_1():  # shrapnel
	for x, y, r in ((-.22, -.05, .095), (-.05, .15, .105), (.16, .06, .10), (.02, -.10, .11), (.25, -.17, .085), (-.16, -.27, .09), (.26, .27, .08)): iron_ball(r, x, y)
	shoot('shot_1', 1.0, 1.0, shadow=None)


def shot_2():  # a bomb: in flames, as the original's
	for turn, size, colour, z in ((.0, 1, (.75, .03, .01), .02), (.35, .82, (.95, .22, .01), .05), (.1, .6, (1, .68, .05), .08)):
		q = []
		for i in range(18): a = 2 * pi * i / 18 + turn; r = size * (.44 if i % 2 else .27) * (1 + .18 * math.sin(i * 2.4)); q.append((r * math.cos(a) + .02, r * math.sin(a) + .06 * max(math.sin(a), 0)))
		slab(q, z, z + .03, plain(colour, .8, .55), .004)
	iron_ball(.17, 0, -.02); shoot('shot_2', 1.0, 1.0, shadow=None)


def rocks():
	"""A bank of our own rocks under water, seen from the side, with weeds on them."""
	bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, '../game/data/land/rocks.glb')); kinds = sorted((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: o.name); r = random.Random(11)
	def stone(n, l, p):
		x = n.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(os.path.join(HERE, '../game/data/land/rocks_color.webp'), check_existing=True); g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'], s.inputs[0]); a = n.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = .8; l.new(g.outputs['Position'], a.inputs['Vector'])
		m = n.new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; l.new(s.outputs[2], m.inputs[0]); m.inputs[1].default_value = .55; l.new(a.outputs[0], m.inputs[2]); q = n.new('ShaderNodeMapRange'); l.new(m.outputs[0], q.inputs[0]); q.inputs[1].default_value, q.inputs[2].default_value = .80, .98
		h = n.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value, h.inputs['Value'].default_value = .5, .8; l.new(x.outputs[0], h.inputs['Color']); w = n.new('ShaderNodeMix'); w.data_type = 'RGBA'; l.new(q.outputs[0], w.inputs[0]); l.new(h.outputs[0], w.inputs[6]); w.inputs[7].default_value = (.035, .12, .025, 1); l.new(w.outputs[2], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .85
	m = material('stone', stone); WIDE, HIGH = 11.34, 7.4; made = []
	line = lambda x: 1.3 - 1.5 * math.exp(-((x + 2.2) / 1.5) ** 2) - .5 * abs(math.sin(x * 1.3 + 1)) + .9 * math.exp(-((x - 2.4) / 1.1) ** 2)  # how high the bank is
	for row in range(9):
		for i in range(9):
			x = -6 + i * 1.5 + r.uniform(-.5, .5); size = r.uniform(1.1, 1.8) * (1 + .07 * row); z = HIGH / 2 - 2.3 + line(x) - row * .95 - size * .35 + r.uniform(-.15, .15); o = bpy.data.objects.new('r', r.choice(kinds).data.copy()); bpy.context.collection.objects.link(o); d = max(o.dimensions) or 1; o.data.materials.clear(); o.data.materials.append(m); bpy.context.view_layer.update(); d = max(o.dimensions)
			o.scale = (size * 1.35 / d,) * 3; o.location = (x, -row * .7, z); o.rotation_euler = (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6.3))
	for o in kinds: bpy.data.objects.remove(o)
	slab([(-6, -4), (6, -4), (6, 4), (-6, 4)], 0, .1, m).location = (0, 1.5, -5.2); shoot('rocks', WIDE, HIGH, way=(0, 1, 0), shadow=None)


PARTS_OF = dict(tag_wind=lambda: tag('WIND'), tag_speed=lambda: tag('SPEED'))
for name in ONLY or 'plate ruler_hull ruler_sails depth message ring card gauge slide arrow tag_wind tag_speed shot_0 shot_1 shot_2 rocks'.split(): clear(); bpy.ops.preferences.addon_enable(module='cycles'); random.seed(3); PARTS_OF.get(name, globals().get(name))()
