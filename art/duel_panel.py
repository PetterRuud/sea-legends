"""Makes the panel under a sword fight: game/data/duel/panel.webp and bars.webp. Everything is at the place of the original's panel (320x40 pixels), which is in the middle;
the wood goes on to both sides for wide windows. Colours, sizes and depths are the numbers below. Wood: "Rosewood Veneer 02" of Poly Haven (CC0).
The icons of the men are the port's own (game/data/icons.png).
usage: uv run --with numpy --with pillow --with scipy art/duel_panel.py <rosewood_veneer_02_diffuse.jpg> game/data/icons.png game/data/duel"""
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as nd

K = 2  # pixels for each of a screen of 1440x1080
SX, SY = 4.5 * K, 5.4 * K  # and for each of the original
WIDE = 568  # pixels of the original: 21:9 and a little more
LEFT = (WIDE - 320) // 2
FACES = [(3, 7, 31, 26), (286, 7, 31, 26)]
STRENGTH = [(38, 5, 32, 12), (250, 5, 32, 12)]
STAMINA = [(38, 23, 32, 12), (250, 23, 32, 12)]
MEN = [(114, y, 94, 5) for y in (5, 17, 29)]
ICONS = [((6, 1), 3), ((4, 0), 15), ((6, 8), 27)]  # place in icons.png and line
ICON_AT = (103, 219)
CELL, ICON = 144, 56
FLOOR = (116, 66, 36)
TINT = np.array((1.12, 1.18, 0.98))
RED, ORANGE, OURS, THEIRS = (196, 40, 40), (226, 134, 38), (92, 98, 214), (54, 52, 184)
RIB = 1.5  # pixels of the original: two for each step of the stamina


def lin(c):
    return (np.asarray(c, float) / 255) ** 2.2


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def distance(X, Y, x, y, w, h, r):
    """to a rectangle with round corners, in pixels of the original but for r; negative inside"""
    x0, x1, y0, y1, r = x * SX, (x + w) * SX, y * SY, (y + h) * SY, r * K
    qx, qy = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(Y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def lit(H, col, gloss, height):
    """light from the upper left"""
    gy, gx = np.gradient(H)
    N = np.stack([-gx, -gy, np.ones_like(H)], -1) / np.sqrt(1 + gx * gx + gy * gy)[..., None]
    sun = np.array([-0.5, -0.62, 0.75])
    sun /= np.linalg.norm(sun)
    half = sun + np.array([0, 0, 1.0])
    half /= np.linalg.norm(half)
    shine = np.clip(N @ half, 0, 1)
    shade = (0.42 - 0.12 * N[..., 1] + np.clip(N @ sun, 0, 1) * 0.86) * (0.90 + 0.16 * (1 - height))
    spec = gloss * (shine**38 * 0.55 + shine**9 * 0.10)
    return np.clip(col * shade[..., None] + spec[..., None] * np.array([1, 0.96, 0.88]), 0, 1) ** (1 / 2.2)


def panel(file):
    w, h = round(WIDE * SX), round(40 * SY)
    size = 900 * K
    wood = np.asarray(Image.open(file).convert("RGB").resize((size, size), Image.LANCZOS))
    wood = np.concatenate([wood, wood[:, ::-1]], 1)  # its ends fit
    first = round(LEFT * SX)
    wood = np.take(wood[:h], (np.arange(w) - first) % (2 * size), 1)
    col = lin(wood) * TINT
    grain = nd.gaussian_filter(col.mean(2), 0.7 * K)
    grain -= grain.mean()
    X, Y = np.meshgrid(np.arange(w) + 0.5 - LEFT * SX, np.arange(h) + 0.5)
    H = grain * 6 * K - 5 * K * (1 - step(0, 7 * K, np.minimum(Y, h - Y)))
    middle = np.abs(X - 161 * SX)
    H -= 2.5 * K * (1 - step(0.5 * K, 2.5 * K, middle))
    col *= (0.35 + 0.65 * step(0.5 * K, 2.2 * K, middle))[..., None]
    gloss = np.full((h, w), 0.10)
    cover = np.ones((h, w))
    for places, deep, frame in ((FACES, 4, 4), (STRENGTH + STAMINA, 5, 3), (MEN, 4, 2.5)):
        for place in places:
            d = distance(X, Y, *place, 3)
            inside = 1 - step(-0.8 * K, 0.8 * K, d)
            f = frame * K
            ring = (1 - step(-0.7 * K, 0.7 * K, d - f)) * (1 - inside)
            H += ring * 2.8 * K * np.sqrt(np.clip(1 - ((d - f / 2) / (f / 2)) ** 2, 0, 1))
            H = H * (1 - inside) - inside * deep * K
            col = col * (1 - inside[..., None]) + lin(FLOOR) * inside[..., None] * (1 + grain * 6)[..., None]
            gloss = gloss * (1 - inside) + 0.05 * inside
            # the shadow of the edge
            moved = nd.shift(inside, (5 * K, 4 * K), order=1)
            col *= (1 - 0.62 * inside * (1 - nd.gaussian_filter(moved, 2.0 * K)))[..., None]
            col *= (1 - 0.25 * nd.gaussian_filter(inside, 3 * K) * (1 - inside))[..., None]
    out = lit(H, col, gloss, Y / h)
    for x, y, a, b in FACES:  # a hole for the face, with the shadow of the edge on it
        near = np.minimum(Y - y * SY, (X - x * SX) * 1.2)
        inside = 1 - step(-0.8 * K, 0.8 * K, distance(X, Y, x, y, a, b, 3))
        shadow = 0.45 * np.exp(-np.maximum(near, 0) / (4 * K))
        cover = np.where(inside > 0, (1 - inside) + inside * shadow, cover)
        out = np.where((inside > 0.99)[..., None], 0, out)
    return Image.fromarray((np.dstack([out, cover]) * 255 + 0.5).astype(np.uint8), "RGBA")


def icons(im, file):
    all_ = Image.open(file).convert("RGBA")
    for (cx, cy), line in ICONS:
        a = np.asarray(all_.crop((cx * CELL + 10, cy * CELL + 10, (cx + 1) * CELL - 10, (cy + 1) * CELL - 10))).astype(float)
        n = np.arange(a.shape[0])
        x, y = np.meshgrid(np.minimum(n, n[::-1]), np.minimum(n, n[::-1]))
        a[..., 3] *= np.where(a[..., :3].max(-1) < 60, np.clip((np.minimum(x, y) - 1) / 14, 0, 1), 1)  # shadows that go on beyond the cell
        one = Image.fromarray(a.astype(np.uint8), "RGBA").resize((ICON * K, ICON * K), Image.LANCZOS)
        for x in ICON_AT:
            layer = Image.new("RGBA", im.size)
            layer.paste(one, (round((LEFT + x) * SX - ICON * K / 2), round((line + 5) * SY - ICON * K / 2)))
            shadow = Image.new("RGBA", im.size)
            dark = layer.getchannel("A").filter(ImageFilter.GaussianBlur(2.5 * K)).point(lambda v: int(v * 0.55))
            shadow.putalpha(Image.fromarray(np.roll(np.asarray(dark), (3 * K, 2 * K), (0, 1))))
            im.alpha_composite(shadow)
            im.alpha_composite(layer)
    return im


def bar(w, h, colour, ribs, gloss, high):
    """a full bar with 2 pixels of the original around it, for its shadow"""
    rng = np.random.default_rng(2)
    X, Y = np.meshgrid(np.arange(round((w + 4) * SX)) + 0.5 - 2 * SX, np.arange(round((h + 4) * SY)) + 0.5 - 2 * SY)
    d = distance(X, Y, 0, 0, w, h, 2.5)
    m = 1 - step(-0.7 * K, 0.7 * K, d)
    b = np.clip(-d / ((2.2 if ribs else 3.2) * K), 0, 1)
    H = high * K * np.sqrt(1 - (1 - b) ** 2) - 1.5 * K
    col = np.broadcast_to(lin(colour), (*H.shape, 3)).copy()
    if ribs:
        r = np.abs(np.sin(np.pi * X / SX / ribs))
        H += 2.6 * K * (r**0.7 - 0.6)
        col *= (0.45 + 0.65 * step(0, 0.55, r))[..., None]
    n = nd.gaussian_filter(rng.random(H.shape), (K, 7 * K))
    col *= (1 + 0.05 * (n - n.mean()) / n.std())[..., None]
    shadow = 0.5 * nd.gaussian_filter(nd.shift(m, (3 * K, 2.5 * K), order=1), 2 * K) * (1 - m)
    a = m + shadow
    out = lit(np.where(m > 0, H, 0), col, np.full(H.shape, gloss), 0.5) * np.clip(m / np.maximum(a, 1e-3), 0, 1)[..., None]
    return np.dstack([out, a])


def bars():
    """one below the other: strength, stamina, the men at the left and at the right"""
    all_ = [bar(30, 9.8, RED, 0, 0.6, 4.5), bar(30, 9.8, ORANGE, RIB, 0.4, 4.5), bar(45, 3.2, OURS, 0, 0.6, 3.2), bar(45, 3.2, THEIRS, 0, 0.6, 3.2)]
    sheet = np.zeros((sum(a.shape[0] for a in all_), max(a.shape[1] for a in all_), 4))
    y = 0
    for a in all_:
        sheet[y : y + a.shape[0], : a.shape[1]] = a
        print("bar at", y, a.shape)
        y += a.shape[0]
    return Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


if __name__ == "__main__":
    icons(panel(sys.argv[1]), sys.argv[2]).save(sys.argv[3] + "/panel.webp", quality=88, alpha_quality=95, method=6)
    bars().save(sys.argv[3] + "/bars.webp", lossless=True, method=6)
