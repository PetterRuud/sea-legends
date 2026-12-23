# The grounds of the land for "New graphics", four pictures of 1024x1024 below each other: sand, open land, rock and a wood from above (128 m wide).
#   uv run --with numpy,pillow,scipy python art/land_ground.py <folder>
# ground.webp: colours; for the wood also how open it lies to the sky (alpha). ground_way.webp: which way they face; for the wood also how high it is (alpha).
# The first three are by Poly Haven (CC0): aerial_beach_01, aerial_rocks_01, aerial_rocks_02. The wood is made here.
import io, json, os, sys, urllib.request
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

N = 1024; M = 128.0; P = M / N

def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'game-asset-fetch/1.0'}), timeout=120).read()

def fetched(name):
	files = json.loads(get(f'https://api.polyhaven.com/files/{name}')); one = lambda what: Image.open(io.BytesIO(get(files[what]['1k']['jpg']['url']))).convert('RGBA').resize((N, N))
	return one('Diffuse'), one('nor_gl')

def noise(cells, seed):
	g = np.random.RandomState(seed).rand(cells, cells); y, x = np.mgrid[0:N, 0:N] * cells / N; ix, iy = x.astype(int), y.astype(int); fx, fy = x - ix, y - iy; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
	a, b, c, d = g[iy % cells, ix % cells], g[iy % cells, (ix + 1) % cells], g[(iy + 1) % cells, ix % cells], g[(iy + 1) % cells, (ix + 1) % cells]
	return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
def cloudy(cells, octaves, seed): return sum(noise(cells * 2 ** k, seed + k) * 0.5 ** k for k in range(octaves)) / sum(0.5 ** k for k in range(octaves))

def wood():
	R = np.random.RandomState(5); H = np.full((N, N), -2.0); C = np.zeros((N, N, 3)); bent_x = (cloudy(48, 3, 1) - .5) * 2.6; bent_y = (cloudy(48, 3, 9) - .5) * 2.6; yy, xx = np.mgrid[0:N, 0:N] * P
	greens = np.array([[56, 80, 30], [48, 74, 30], [64, 86, 33], [44, 66, 29], [72, 88, 38], [52, 72, 35]]) / 255.
	for k in range(1500):		# a crown each
		r = R.choice([2.4, 3.2, 4.2, 5.4, 7.0], p=[.25, .27, .25, .16, .07]) * R.uniform(.85, 1.15); x, y = R.rand(2) * M; base = R.uniform(0, 2.5) + r * 0.55
		dx = (xx + bent_x * (.4 + r * .12) - x + M / 2) % M - M / 2; dy = (yy + bent_y * (.4 + r * .12) - y + M / 2) % M - M / 2
		d = np.sqrt(dx * dx + dy * dy) / r; h = base + np.sqrt(np.clip(1 - d * d, 0, 1)) * r * 0.75; on = (d < 1) & (h > H); H = np.where(on, h, H); C[on] = greens[R.randint(6)] * R.uniform(.85, 1.15)
	leaf = cloudy(170, 3, 33); clump = cloudy(64, 2, 55); H = H + (clump - .5) * 2.2 + (leaf - .5) * 1.3
	n = np.stack([-(np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * P), -(np.roll(H, -1, 0) - np.roll(H, 1, 0)) / (2 * P), np.full((N, N), 1.3)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
	free = np.ones((N, N))
	for s, a in ((2, .10), (6, .13), (16, .13)): free -= a * np.clip(gaussian_filter(H, s, mode='wrap') - H, -0.4, 4)
	C *= (0.72 + 0.56 * leaf)[..., None] * (0.85 + .3 * clump)[..., None]; byte = lambda *v: Image.fromarray((np.clip(np.dstack(v), 0, 1) * 255).astype(np.uint8))
	return byte(C, np.clip(free, 0.12 * 1.15, 1.15) / 1.15), byte(n * .5 + .5, (H - H.min()) / np.ptp(H))

out = sys.argv[1]; os.makedirs(out, exist_ok=True); both = [Image.new('RGBA', (N, 4 * N)) for _ in range(2)]
for i, pair in enumerate([fetched('aerial_beach_01'), fetched('aerial_rocks_01'), fetched('aerial_rocks_02'), wood()]):
	for whole, one in zip(both, pair): whole.paste(one, (0, i * N))
both[0].save(os.path.join(out, 'ground.webp'), quality=90, method=6, exact=True); both[1].save(os.path.join(out, 'ground_way.webp'), quality=92, method=6, exact=True)
