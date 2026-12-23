# python sheets.py <name> <columns> <pictures ...>: moving pictures as sheets for smoke.gdshader and splinters.gdshader, in game/data/smoke. The pictures are
# files in work/smoke: <picture>_a.exr and _b.exr (light.py), and _c.exr if there are flames (glow.py), or <picture>.npy (splash.py), or <picture>.png (wood.py).
#   <name>.webp      light from the right, the left and above (the roots of it), and how much is covered; or just the picture, of wood
#   <name>_2.webp    half as large: light from below, behind and before
#   <name>_3.webp    the light of flames, the root of a quarter of it
#   <name>_way.png   how things move to the next picture: 1/2 is not at all, 0 and 1 are an eighth of the picture. So there is always one in between.
import os, sys
import cv2, numpy as np, OpenEXR
from PIL import Image
from scipy.ndimage import uniform_filter

HERE = os.path.dirname(os.path.abspath(__file__)); FROM = os.path.join(HERE, '../../work/smoke/'); OUT = os.path.join(HERE, '../../game/data/smoke/')
name, columns, names = sys.argv[1], int(sys.argv[2]), [FROM + n for n in sys.argv[3:]]
rows = -(-len(names) // columns)


def exr(path):
    with OpenEXR.File(path) as f:
        c = f.channels()
        return np.array(c['RGBA'].pixels, np.float32) if 'RGBA' in c else np.stack([np.array(c[k].pixels, np.float32) for k in 'RGBA'], -1)


def six(path):  # right, left, above, below, behind, before, covered
    if os.path.exists(path + '.npy'):
        return np.load(path + '.npy').astype(np.float32)
    a, b = exr(path + '_a.exr'), exr(path + '_b.exr')
    return np.concatenate([a[..., :3], b[..., :3], a[..., 3:]], -1)


def save(pictures, more, by=1, **how):
    h, w, n = pictures[0].shape
    o = np.zeros((rows * h, columns * w, n), np.float32)
    for i, p in enumerate(pictures):
        o[i // columns * h:i // columns * h + h, i % columns * w:i % columns * w + w] = p
    if by > 1:
        o = cv2.resize(o, (columns * w // by, rows * h // by), interpolation=cv2.INTER_AREA)
    file = name + more
    Image.fromarray((np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT + file, **how)
    if not os.path.exists(OUT + file + '.import'):
        flow = more == '_way.png'
        open(OUT + file + '.import', 'w').write(f'''[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://data/smoke/{file}"

[params]

compress/mode={0 if flow else 1}
compress/lossy_quality=0.92
mipmaps/generate={'false' if flow else 'true'}
process/fix_alpha_border=false
detect_3d/compress_to=0
''')


os.makedirs(OUT, exist_ok=True)
if os.path.exists(names[0] + '.png'):
    save([np.asarray(Image.open(n + '.png'), np.float32) / 255 for n in names], '.webp', quality=90, alpha_quality=90, method=6, exact=True)
    sys.exit()
cover, light, flames = [], [], []
for n in names:
    q = six(n)
    if q.shape[0] > 400:
        q = cv2.resize(q, (q.shape[1] // 2, q.shape[0] // 2), interpolation=cv2.INTER_AREA)
    a = np.clip(q[..., 6:7], 0, 1)
    c = np.sqrt(np.clip(q[..., :6] / np.maximum(a, 1e-4), 0, 1))
    w = (a > .12).astype(np.float32)
    c = c * w  # the colours reach out over the edge
    for _ in range(12):
        m = uniform_filter(w, (9, 9, 0))
        s = uniform_filter(c * w, (9, 9, 0)) / np.maximum(m, 1e-4)
        c = np.where(w > 0, c, s)
        w = np.maximum(w, (m > 1e-3).astype(np.float32))
    cover.append(a)
    light.append(c)
    if os.path.exists(n + '_c.exr'):
        flames.append(np.sqrt(np.clip(exr(n + '_c.exr')[..., :3] / 4, 0, 1)))
save([np.concatenate([c[..., :3], a], -1) for a, c in zip(cover, light)], '.webp', quality=88, alpha_quality=88, method=6, exact=True)
save([c[..., 3:] for c in light], '_2.webp', 2, quality=86, method=6)
if flames:
    save(flames, '_3.webp', quality=88, method=6)
grey = []
for i, (a, c) in enumerate(zip(cover, light)):
    g = (a * (.35 + .65 * (c[..., 2:3] * .5 + c[..., 5:6] * .5)))[..., 0] + (flames[i].mean(-1) if flames else 0) * .7
    grey.append(np.clip(g * 200, 0, 255).astype(np.uint8))
h, w = grey[0].shape
flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
ways = []
for i, g in enumerate(grey):
    f = flow.calc(g, grey[min(i + 1, len(grey) - 1)], None)
    m = np.clip(cover[i][..., 0] * 2, 0, 1) + 1e-5
    smooth = lambda p: sum(k * cv2.GaussianBlur(p, (0, 0), s) for s, k in ((8, 1), (30, .02), (90, .0004)))  # and on beyond the edge
    f = np.dstack([smooth(f[..., k] * m) for k in (0, 1)]) / smooth(m)[..., None] / np.array([w, h], np.float32)
    f = cv2.resize(f, (w // 8, h // 8), interpolation=cv2.INTER_AREA)
    ways.append(np.concatenate([np.clip(f * 4 + .5, 0, 1), np.zeros(f.shape[:2] + (1,), np.float32)], -1))
save(ways, '_way.png')
