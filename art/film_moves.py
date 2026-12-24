# How the parts of the picture move while the camera of two cartoons goes along the forest: so "New graphics" can show pictures between the few of the original.
#   uv run --with numpy,opencv-python-headless python art/film_moves.py <TEMPLE0.ANR of the player's game>
# writes game/data/book/moves.bin: for each step from one picture to the next 80x100 places, each with the way from left to right and down as two half floats, in pixels of the
# original and as seen halfway. There is nothing of the pictures in it. Used by game/shaders/film_move.gdshader; which film and pictures: MOVES in game/src/new_films.gd.
# The zoom in UNCLE is the same everywhere and is just calculated there. Other moves are left out: in front of them goes a leaf (TEMPLE 0-9) or people walk (UNCLE 232-257).
import gzip, os, sys
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../tools'))
import anr

W, H, CELL = 320, 400, 4
STEPS = range(10, 34)  # from the picture with this number, from 0; from 21 the camera also goes ahead, and what is near moves down fast
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)

def pictures(path):
	out = []
	for _, palette, page in anr.Animation(path).frames():
		if len(out) <= STEPS.stop: colours = np.frombuffer(palette, np.uint8)[:768].reshape(256, 3).astype(np.float32) * 255 / 63; out.append(cv2.GaussianBlur(colours[np.frombuffer(page, np.uint8).reshape(H, W)], (0, 0), .9, sigmaY=1.3))
	return out

def unlike(a, b, way, *sizes):
	"""How different the two pictures are where this way would lead, in areas of some sizes: (share, width, height)."""
	x0, y0, x1, y1 = X - way[..., 0] / 2, Y - way[..., 1] / 2, X + way[..., 0] / 2, Y + way[..., 1] / 2; at = lambda p, x, y: cv2.remap(p, np.float32(x), np.float32(y), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
	e = np.minimum(np.abs(at(a, x0, y0) - at(b, x1, y1)).sum(-1), 70); outside = (np.minimum(x0, x1) < 0) | (np.maximum(x0, x1) > W - 1) | (np.minimum(y0, y1) < 0) | (np.maximum(y0, y1) > H - 1); e[outside] = 26
	return sum(share * cv2.blur(e, (w, h)) for share, w, h in sizes)

def step(job):
	cv2.setNumThreads(1); i, a, b = job; best = np.full((H, W), 1e9, np.float32); way = np.zeros((H, W, 2), np.float32)
	for dx in np.arange(-52, 13):
		for dy in np.arange(-9, 10) if i < 21 else np.arange(-6, 40):
			e = unlike(a, b, np.float32([[[dx, dy]]]), (.45, 7, 9), (.35, 17, 21), (.2, 41, 51)) + .03 * abs(dy); m = e < best; best[m] = e[m]; way[m] = dx, dy
	for _ in range(2): way = np.stack([cv2.medianBlur(way[..., k], 5) for k in (0, 1)], -1)
	# Then parts of a pixel.
	small = ((.6, 9, 11), (.4, 21, 25)); best = unlike(a, b, way, *small)
	for s in (.5, .25, .125):
		for by in ((s, 0), (-s, 0), (0, s), (0, -s)): t = way + np.float32(by); e = unlike(a, b, t, *small); m = e < best - .05; best[m] = e[m]; way[m] = t[m]
	# For each place the mean of what belongs to the same thing.
	g = way.reshape(H // CELL, CELL, W // CELL, CELL, 2).transpose(0, 2, 1, 3, 4).reshape(H // CELL, W // CELL, CELL * CELL, 2); w = (np.abs(g - np.median(g, 2, keepdims=True)).max(-1, keepdims=True) < 1.5) + 1e-6; g = (g * w).sum(2) / w.sum(2)
	# At the edges one of the two pictures shows nothing: there it goes as beside them.
	for side in (1, -1):
		r = g[:, ::side]
		for y in range(r.shape[0]):
			near = r[max(y - 2, 0):y + 3, 9:20].reshape(-1, 2); low, high = near.min(0) - 1, near.max(0) + 1
			for x in range(8, -1, -1):
				if (r[y, x] < low).any() or (r[y, x] > high).any(): r[y, x] = r[y, x + 1]
	return i, np.round(g * 8) / 8

if __name__ == '__main__':
	p = pictures(sys.argv[1])
	with ProcessPoolExecutor() as pool: made = dict(pool.map(step, [(i, p[i], p[i + 1]) for i in STEPS]))
	data = gzip.compress(np.stack([made[i] for i in STEPS]).astype('<f2').tobytes(), 9, mtime=0); open(os.path.join(HERE, '../game/data/book/moves.bin'), 'wb').write(data); print(len(data), 'bytes')
