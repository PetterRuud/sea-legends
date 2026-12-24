"""Makes the frame of the portraits, game/data/people/frame.webp: same place, size and colours as the original's (112x142 pixels with an opening of 100x130),
its shape in numbers, light from the upper left, and wood from Poly Haven (CC0: "Oak Veneer 01", oak_veneer_01_Diffuse.jpg).
usage: uv run --with numpy --with pillow art/people_frame.py <oak_veneer_01_Diffuse.jpg> game/data/people/frame.webp [pixels for each of the original's]"""
import sys

import numpy as np
from PIL import Image

WIDTH, HEIGHT, WOOD = 112, 142, 6
# How high the profile is, from the outer edge to the opening, in the original's pixels.
PROFILE = [(0, 0), (.35, .75), (.9, 1.15), (1.5, 1.2), (1.9, .85), (3.0, .35), (3.9, .42), (4.3, .75), (4.75, 1.0), (5.2, .8), (5.6, .25), (6, 0)]


def noise(h, w, cell, rng):
    a = rng.random((h // cell + 3, w // cell + 3))
    i = Image.fromarray((a * 255).astype("u1")).resize((w + 2 * cell, h + 2 * cell), Image.BICUBIC)
    return np.asarray(i, float)[:h, :w] / 255


def frame(k, wood):
    z = 4 if k < 8 else 2  # drawn larger, then made smaller
    K = k * z
    W, H = round(WIDTH * K), round(HEIGHT * K)
    X, Y = np.meshgrid(np.arange(W) + .5, np.arange(H) + .5)
    edges = np.stack([X, Y, W - X, H - Y])
    side = edges.argmin(0)
    d = edges.min(0) / K  # from the outer edge
    along = np.where((side == 0) | (side == 2), Y, X) / K
    px, py = zip(*PROFILE)
    t = np.linspace(0, WOOD, 1200)
    g = np.exp(-np.linspace(-2.5, 2.5, 61) ** 2)
    high = np.convolve(np.pad(np.interp(t, px, py), 30, "edge"), g / g.sum(), "valid")
    slope = np.interp(d, t, np.gradient(high, t))
    height = np.interp(d, t, high)
    rng = np.random.default_rng(3)
    wh, ww = wood.shape
    u = (along * ww / 150).astype(int) % ww
    v = ((d * 8 + side * 37) * wh / 512 * 1.6).astype(int) % wh
    grain = wood[v, u] if np.abs(np.diff(wood, axis=0)).mean() > np.abs(np.diff(wood, axis=1)).mean() else wood[u % wh, v % ww]
    grain = (grain - wood.mean()) / wood.std()
    blot = noise(H, W, int(9 * K), rng) - .5
    fine = noise(H, W, max(2, int(.8 * K)), rng) - .5
    # Light
    slope = slope + fine * .25 + grain * .05
    n = 1 / np.sqrt(1 + slope ** 2)
    nx, ny = np.choose(side, [-1, 0, 1, 0]) * slope * n, np.choose(side, [0, -1, 0, 1]) * slope * n
    L = np.array([-.45, -.62, .64])
    diffuse = np.clip(nx * L[0] + ny * L[1] + n * L[2], 0, 1)
    half = L + np.array([0, 0, 1])
    half /= np.linalg.norm(half)
    shine = np.clip(nx * half[0] + ny * half[1] + n * half[2], 0, 1) ** 28
    gold = np.clip((d > 4.05) * (d < 5.35) * 1.0 + (d > .55) * (d < 1.75) * .55, 0, 1)[..., None]
    brown = np.array([.46, .27, .115]) * (1 + .20 * grain[..., None]) * (1 + .5 * blot[..., None])
    gilt = np.array([.83, .58, .25]) * (1 + .08 * grain[..., None]) * (1 + .35 * blot[..., None])
    c = brown * (1 - gold) + gilt * gold
    corners = np.clip(.45 + .55 * height, .35, 1)
    c = c * (.22 + 1.15 * diffuse * corners)[..., None] + shine[..., None] * (np.array([.95, .78, .5]) * gold * .75 + np.array([.5, .42, .3]) * (1 - gold) * .35)
    two = np.sort(edges, 0)
    c = np.where((two[1] - two[0] < .12 * K)[..., None], c * .55, c)  # the joints at the corners
    c *= np.clip(d / .25, .25, 1)[..., None]
    # Its shadow on the painting
    x, y = X / K - WOOD, Y / K - WOOD
    near = np.minimum(np.where(x > 0, x, 99), np.where(y > 0, y, 99))
    far = np.minimum(WIDTH - WOOD - X / K, HEIGHT - WOOD - Y / K)
    shadow = np.maximum(.55 * np.exp(-near / 1.6), .25 * np.exp(-np.maximum(far, 0) / .7))
    alpha = np.where(d < WOOD, 1, shadow)
    c = np.where((d < WOOD)[..., None], c, 0)
    i = Image.fromarray((np.clip(np.dstack([c, alpha]), 0, 1) * 255 + .5).astype("u1"), "RGBA")
    return i.resize((round(WIDTH * k), round(HEIGHT * k)), Image.LANCZOS)


if __name__ == "__main__":
    veneer = np.asarray(Image.open(sys.argv[1]).convert("L"), float) / 255
    frame(float(sys.argv[3]) if len(sys.argv) > 3 else 6, veneer).save(sys.argv[2], quality=95, method=6, exact=True)
