"""Makes the pictures of the map of a battle for "New graphics", game/data/map: things.webp and things_way.webp (ships, boat, forts and houses from above), frame.webp (the
golden chain), wood.webp, grain.webp (waves, sand and woods), paper.webp (the scroll) and signs.webp (the middle button, the wind arrow and the flags). Nothing in them is from the original; its sizes are kept.
usage: uv run --with numpy --with pillow --with scipy art/battle_map.py <folder of battle_map_things.py> <picture of battle_map_frame.py> <folder with sapele_veneer_02_diffuse.jpg of Poly Haven> game/data/map
game/src/new_battle_map.gd has the same places as here."""
import pathlib, sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from scipy import ndimage

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import buttons, frame as icon_frame

UNIT = 6  # pixels for one of the original's
THINGS = ["warship", "hooker", "pinnace", "galleon", "fluyt", "pink", "batship", "brig", "frigate", "wargal", "boat", "fort_stone", "fort_tower", "fort_wood", "house_0", "house_1", "house_2", "house_3", "house_4"]
CELL, COLUMNS = 320, 7
# As in art/battle_map_frame.py.
RUN, HIGH = 72, 12
PLACES = {"along": (0, 0, RUN, HIGH), "along_blue": (80, 0, RUN, HIGH), "down": (0, 80, HIGH, RUN), "down_blue": (20, 80, HIGH, RUN), "corner": (40, 20, 20, 20), "top": (70, 20, 60, 30), "bottom": (70, 60, 60, 30)}
WOOD = (190, 113, 77)  # the middle of the wood
SIGN = (24, 28)  # the room for each flag; its pole stands at 3, 26
PAPER, EDGE = (216, 216, 252), (128, 128, 248)


def load(file): return np.asarray(Image.open(file).convert("RGBA"), np.float32) / 255
def save(a, file, quality=90): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(file, quality=quality, method=6); print(file.name, file.stat().st_size // 1024, "KB")
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def grid(w, h, k): y, x = np.mgrid[0:round(h * k), 0:round(w * k)].astype(np.float32); return (x + .5) / k, (y + .5) / k


def smaller(a, w, h):  # with the colours of see-through points left out
    a = a.copy(); a[..., :3] *= a[..., 3:]; o = np.dstack([np.asarray(Image.fromarray(a[..., i]).resize((w, h), Image.BOX if a.shape[1] % w == 0 else Image.LANCZOS)) for i in range(4)])
    o[..., :3] /= np.maximum(o[..., 3:], 1e-3); return np.clip(o, 0, 1)


def grown(a, turns=12):  # colour a little further than the edge, so that nothing dark comes in when it is made smaller
    c, s = a[..., :3] * a[..., 3:], a[..., 3]; out = np.where(s[..., None] > .02, a[..., :3], 0); done = s > .02
    for k in range(turns):
        b = ndimage.uniform_filter(np.dstack([out * done[..., None], done.astype(np.float32)]), (3, 3, 1)); new = (b[..., 3] > 1e-3) & ~done; out[new] = (b[..., :3] / np.maximum(b[..., 3:], 1e-3))[new]; done |= new
    return np.dstack([out, s])


def things(folder, out):
    rows = -(-len(THINGS) // COLUMNS); look, way = np.zeros((rows * CELL, COLUMNS * CELL, 4), np.float32), np.full((rows * CELL, COLUMNS * CELL, 3), (.5, .5, 1), np.float32)
    for i, name in enumerate(THINGS):
        a, b = load(folder / f"{name}.png"), load(folder / f"{name}_way.png"); y, x = i // COLUMNS * CELL, i % COLUMNS * CELL; ys, xs = np.nonzero(a[..., 3] > .3); n = a.shape[0]
        look[y:y + CELL, x:x + CELL] = grown(smaller(a, CELL, CELL)); w = grown(smaller(b, CELL, CELL)); way[y:y + CELL, x:x + CELL] = np.where(w[..., :3].sum(-1, keepdims=True) > .1, w[..., :3], (.5, .5, 1))
        print(f"{name}: {(xs.max() + 1 - xs.min()) / n:.3f} x {(ys.max() + 1 - ys.min()) / n:.3f} of its cell")
    save(look, out / "things.webp", 88); save(way, out / "things_way.webp", 85)


def chain(file, out):
    a = load(file); k = a.shape[0] // 176; o = np.zeros_like(a)
    for name, (x, y, w, h) in PLACES.items():
        part = a[y * k:(y + h) * k, x * k:(x + w) * k]; mode = ("nearest", "wrap") if w == RUN else ("wrap", "nearest") if h == RUN else ("constant", "constant"); s = part[..., 3]
        s = ndimage.shift(s, (1.1 * k, 1.0 * k), order=1, mode="grid-wrap" if "wrap" in mode else "constant"); s = ndimage.gaussian_filter(s, .75 * k, mode=mode) * .62
        gold = 1 - step(1.0, 1.4, part[..., 2] / np.maximum(part[..., 1], 1e-3)); part = part.copy(); part[..., :3] = np.clip(part[..., :3] * (1 + np.array([.20, .04, -.16]) * gold[..., None]), 0, 1)  # as warm as the original's
        alpha = part[..., 3] + s * (1 - part[..., 3]); c = part[..., :3] * part[..., 3:] + np.array([.16, .07, .03]) * (s * (1 - part[..., 3]))[..., None]
        o[y * k:(y + h) * k, x * k:(x + w) * k] = np.dstack([c / np.maximum(alpha, 1e-3)[..., None], alpha])
    save(o, out / "frame.webp", 92)


def wood(folder, out):
    """A piece that goes on without a seam, brought to the colour the original's wood has."""
    a = np.asarray(Image.open(folder / "sapele_veneer_02_diffuse.jpg").convert("RGB"), np.float32) / 255; a = a[500:500 + 1280, 300:300 + 1280]; n, over = 1024, 256
    line = lambda v: np.where(v < .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4); a = line(a)
    t = step(0, 1, np.linspace(0, 1, over))[:, None, None]; a = np.concatenate([a[:over] * t + a[n:n + over] * (1 - t), a[over:n]]); t = t.reshape(1, over, 1); a = np.concatenate([a[:, :over] * t + a[:, n:n + over] * (1 - t), a[:, over:n]], 1)
    g = a / a.mean((0, 1)); m = g.mean(-1, keepdims=True); g = .35 * g + .65 * m; g /= ndimage.gaussian_filter(m, (160, 160, 0), mode="wrap") ** .8
    c = line(np.array(WOOD) / 255) * g ** 1.0; c = np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055); save(c, out / "wood.webp", 88)


def grain(out):
    """The light on the waves (red), on sand (green) and on woods and rock (blue) as a piece without seams: noise with a chosen size and way, lit from the upper left."""
    n = 512; fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing="ij"); f = np.hypot(fx, fy) + 1e-6; way = np.arctan2(fy, fx); rng = np.random.default_rng(1660); o = []

    def lit(weight, across=1.0):  # weight: how much there is of each size, in waves for the whole piece
        h = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * weight).real; h /= h.std(); gy, gx = np.gradient(np.pad(h, 2, "wrap")); l = (gx * .62 + gy * .70 * across)[2:-2, 2:-2]; return l / l.std()
    size = lambda at, wide: np.exp(-(np.log(f / at) / wide) ** 2)
    crest = np.abs(np.cos(way - np.radians(38))); waves = lit(size(9, .62) * crest ** 5 / f) + .55 * lit(size(24, .55) * crest ** 3 / f) + .22 * lit(size(60, .5) * crest / f)
    sand = lit(size(110, .5) / f) + .55 * lit(size(16, .5) * np.abs(np.cos(way - np.radians(60))) ** 4 / f); rough = lit(size(26, .45) / f) + .5 * lit(size(70, .5) / f)
    for l in (waves, sand, rough): l = l / l.std(); o.append(.5 + .5 * np.tanh(l * .42))
    save(np.dstack(o), out / "grain.webp", 90)


def paper(out):
    """The scroll as nine pieces: 19, 12 and 14 wide, 13, 12 and 13 high, like the original's. The middle ones are stretched."""
    k = UNIT * 3; W, H = 45, 38; X, Y = grid(W, H, k); o = np.zeros((H * k, W * k, 4), np.float32)

    def lay(m, c, a=1.0): m = np.clip(m, 0, 1) * a; o[..., :3] = np.where((o[..., 3:] + m[..., None]) > 1e-4, (o[..., :3] * o[..., 3:] * (1 - m[..., None]) + np.asarray(c) * m[..., None]) / np.maximum(m + o[..., 3] * (1 - m), 1e-4)[..., None], 0); o[..., 3] = m + o[..., 3] * (1 - m)
    def inside(l, t, r, b, round_=0.): dx, dy = np.minimum(X - l, r - X), np.minimum(Y - t, b - Y); d = np.minimum(dx, dy); c = (dx < round_) & (dy < round_); return np.where(c, round_ - np.hypot(round_ - dx, round_ - dy), d)
    soft = lambda d, w=.12: step(-w, w, d)
    sheet, edge, white = np.array(PAPER) / 255, np.array(EDGE) / 255, np.ones(3)
    left, right, foot = 10, 36.2, 25.2  # the sheet, and where the roll at its foot begins, which goes further to the right

    def end(cx, cy, rx, ry):  # of a roll: the sheet goes round and round into the dark
        q = np.hypot((X - cx) / rx, (Y - cy) / ry); lay(soft((1 - q) * ry), edge); hole = np.array([.13, .13, .19]) + np.array([.30, .30, .36]) * np.clip((Y - cy) / ry * .6 + (X - cx) / rx * .35 + .30, 0, 1)[..., None]; lay(soft((1 - q) * ry - .6), hole)
        a = (np.arctan2((Y - cy) / ry, (X - cx) / rx) / (2 * np.pi) + .30) % 1; u = (1 - q) * ry
        for turn in (0, 1): at = 1.2 + 2.1 * (a + turn); lay(soft(.42 - np.abs(u - at), .22) * step(0, .10, a + turn) * step(0, .5, q * ry), np.array([.62, .62, .86]) * (.62 + .38 * np.clip(-(X - cx) / rx * .7 - (Y - cy) / ry * .5 + .4, 0, 1))[..., None])

    end(5.9, 6.4, 5.6, 6.0)
    d = np.minimum(inside(left, .3, 99, foot + 3), inside(-9, .3, right, 99, 2.4)); lay(soft(d), edge); t = sheet * (1 - .05 * np.exp(-np.clip(foot - Y, 0, None) / 1.4) + .02 * np.exp(-(Y - .3) / 2))[..., None]; lay(soft(np.minimum(X - left - .6, np.minimum(Y - .9, d))), t)
    t0, b0 = foot, 37.6; mid, half = (t0 + b0) / 2, (b0 - t0) / 2; d = inside(left + .1, t0, 44.6, b0, 4.6); lay(soft(d), edge); v = (Y - mid) / half
    c = sheet * (1 - .17 * step(.2, 1, v) - .05 * step(.4, 1, -v))[..., None]; c = c + (white - c) * np.exp(-((v + .08) / .46) ** 2)[..., None]; lay(soft(d - .6), c); end(left + 3.7, mid, 3.5, half - .1)
    save(smaller(o, W * UNIT, H * UNIT), out / "paper.webp", 95)


def middle_button(state):
    """Two heads of arrows that meet, black in the wood as those of art/buttons.py. Its third state looks like the first in the original."""
    size, over = icon_frame.SIZE, buttons.OVER; k = buttons.UNIT * over; mask = Image.new("L", (size * over, size * over))
    for side in (1, -1): ImageDraw.Draw(mask).polygon([((12.3 + side * (x - .3) + .0) * k, (12.2 + y) * k) for x, y in [(-7.9, -6.3), (-6.7, -6.1), (-.9, 0), (-6.7, 6.1), (-7.9, 6.3), (-4.6, 0)]], fill=255)
    if state == 1: mask = ImageChops.offset(mask, k, k)
    o = Image.new("RGBA", mask.size)
    for colour, by, strength in [((255, 234, 222), buttons.LIGHT, 1), ((70, 42, 18), -buttons.SHADOW, .85), ((12, 12, 12), 0, 1)]:
        layer = Image.new("RGBA", mask.size, colour); moved = ImageChops.offset(mask, round(by * k), round(by * k)).filter(ImageFilter.GaussianBlur(buttons.SOFT * k)) if by else mask; layer.putalpha(moved.point(lambda v: int(v * strength))); o.alpha_composite(layer)
    return np.asarray(icon_frame.bevel(o.resize((size, size), Image.LANCZOS), state == 1).resize((144, 144), Image.LANCZOS), np.float32) / 255


def arrow():
    """Points up; 40 long in a square of 44."""
    k, n = UNIT * 4, 44; im = Image.new("L", (n * k, n * k)); half = [(0, -20), (8, -4.6), (3.0, -6.6), (2.3, 4), (2.3, 6), (6.8, 11.6), (6.8, 15.4), (2.4, 11.6), (2.4, 13.4), (6.8, 18.6), (6.8, 20), (4.6, 20), (0, 16.6)]
    ImageDraw.Draw(im).polygon([((n / 2 + x) * k, (n / 2 + y) * k) for x, y in half + [(-x, y) for x, y in half[::-1]]], fill=255); m = np.asarray(im) > 127; d = ndimage.distance_transform_edt(m) / k - ndimage.distance_transform_edt(~m) / k
    c = np.array([92, 180, 248]) / 255 * (.86 + .22 * step(.7, 2.6, d))[..., None]; o = np.dstack([c * step(.35, .75, d)[..., None] + np.array([.03, .05, .09]) * (1 - step(.35, .75, d))[..., None], step(-.12, .12, d)]); return smaller(o.astype(np.float32), n * UNIT, n * UNIT)


def cloth(country):
    """The flags as the original's map has them: 0 white, 1 pirates, 2 England, 3 Spain, 4 the Dutch, 5 France, 6 our own ships."""
    w, h = 512, 320; sheet = Image.open(pathlib.Path(__file__).parent.parent / "game/data/ships/flags.webp").convert("RGB")
    if country in (0, 1, 2, 4, 5): i = sheet.crop((country % 3 * 512, country // 3 * 320, country % 3 * 512 + 512, country // 3 * 320 + 320))
    else: i = Image.new("RGB", (w, h), "#77777a")
    d = ImageDraw.Draw(i)
    if country == 1:
        bone = "#ece6d6"
        for s in (-1, 1): d.line((256 - s * 96, 96, 256 + s * 96, 268), fill=bone, width=24); [d.ellipse((256 + a * 96 - 19, b - 19 + c, 256 + a * 96 + 19, b + 19 + c), fill=bone) for a, b in ((-1, 96), (1, 96), (-1, 268), (1, 268)) for c in (-12, 12)]
        d.ellipse((186, 34, 326, 176), fill=bone); d.rounded_rectangle((218, 140, 294, 214), 14, fill=bone); [d.ellipse((256 + s * 33 - 21, 92, 256 + s * 33 + 21, 136), fill="#141414") for s in (-1, 1)]; d.polygon([(256, 142), (244, 166), (268, 166)], fill="#141414"); [d.line((x, 186, x, 214), fill="#141414", width=6) for x in (238, 256, 274)]
    if country == 3:  # a small castle on the yellow
        d.rectangle((0, 0, w, h), fill="#b3151a"); d.rectangle((0, h * .28, w, h * .72), fill="#e0b83c"); x, y, u = w * .27, h * .5, h * .03; red = "#a01218"
        for a, b, e, f in ((-3.4, -4.6, -1.6, 5.4), (1.6, -4.6, 3.4, 5.4), (-.9, -5.6, .9, 5.4), (-3.4, .6, 3.4, 5.4)): d.rectangle((x + a * u, y + b * u, x + e * u, y + f * u), fill=red)
        d.rectangle((x - .7 * u, y + 2.7 * u, x + .7 * u, y + 5.4 * u), fill="#e0b83c")
    if country == 5:  # larger lilies than at sea, as this flag is small
        one = sheet.crop((1024 + 12, 320 + 6, 1024 + 74, 320 + 70)); d.rectangle((0, 0, w, h), fill="#eeece4")
        for x, y in ((64, 44), (184, 44), (304, 44), (424, 44), (124, 150), (244, 150), (364, 150), (484, 150), (64, 256), (184, 256), (304, 256), (424, 256)):
            big = one.resize((104, 108), Image.LANCZOS); mask = Image.fromarray((np.clip((np.asarray(big, float)[..., 0] - np.asarray(big, float)[..., 2] - 40) / 50, 0, 1) * 255).astype(np.uint8)); i.paste(Image.new("RGB", big.size, "#c0921e"), (x - 52, y - 40), mask)
    return np.asarray(i, np.float32) / 255


def flag(country):
    k = UNIT * 4; X, Y = grid(*SIGN, k); foot, pole = (3, 26), 21; art = cloth(country); w, h = 16.6, 10.6; x0, y0 = foot[0] + .9, foot[1] - pole + .3; u = (X - x0) / w; phase = 2 * np.pi * (u * 1.2 + .16); v = (Y - y0) / h - .075 * np.clip(u * 3, 0, 1) * np.sin(phase)
    o = np.zeros(X.shape + (4,), np.float32); d = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h); c = np.dstack([ndimage.map_coordinates(art[..., i], [np.clip(v, 0, 1) * 319, np.clip(u, 0, 1) * 511], order=1) for i in range(3)])
    c *= (1 + .24 * np.cos(phase + .5) * np.clip(u * 4, 0, 1))[..., None]; e = step(.18, .5, d)[..., None]; c = c * e + np.array([.08, .06, .05]) * (1 - e); o[...] = np.dstack([np.clip(c, 0, 1), step(-.06, .06, d)])
    r = 1.15; p = np.minimum(r - np.abs(X - foot[0]), np.minimum(Y - (foot[1] - pole - .6), foot[1] - Y)); m = step(-.06, .06, p)[..., None]; e = step(.2, .45, p)[..., None]; c = np.array([.60, .38, .18]) * (1.2 - .5 * (X - foot[0]) / r)[..., None] * e + np.array([.10, .06, .03]) * (1 - e)
    o[..., :3] = o[..., :3] * (1 - m) + c * m; o[..., 3] = np.maximum(o[..., 3], m[..., 0]); return smaller(o, SIGN[0] * UNIT, SIGN[1] * UNIT)


def signs():
    """Seven flags; under them the three states of the middle button and the arrow."""
    o = np.zeros((440, 1024, 4), np.float32); w, h = SIGN[0] * UNIT, SIGN[1] * UNIT
    for i in range(7): o[:h, i * (w + 2):i * (w + 2) + w] = flag(i)
    for i in range(3): o[172:172 + 144, i * 148:i * 148 + 144] = middle_button(i)
    o[172:172 + 264, 448:448 + 264] = arrow(); return grown(o)


if __name__ == "__main__":
    folder, picture, dl, out = map(pathlib.Path, sys.argv[1:5]); out.mkdir(parents=True, exist_ok=True)
    things(folder, out); chain(picture, out); wood(dl, out); grain(out); paper(out); save(signs(), out / "signs.webp", 92)
