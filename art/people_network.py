"""Trains the network of the look "Repainted" further, so that it makes paintings of the original's pictures: game/data/people/painting.bin.
It learns from paintings of the Cleveland Museum of Art that are in the public domain (CC0). They are made small and put into few colours with dots,
as the game's pictures were, and the network has to give the painting back. The ones used are listed in people_paintings.txt and are not kept here.

usage: uv run --with torch --with numpy --with pillow art/people_network.py <folder for the paintings> <step ...>
steps: fetch          gets the paintings (about 700 MB)
       pairs <seed>   makes 200 pairs of a picture and its painting; run it with the seeds 1, 2 and 3
       patches        cuts 9000 pieces out of them
       train <from.pth> <to.pth> <minutes> <rate> <weight of the critic>
Start from realesr-animevideov3.pth (github.com/xinntao/Real-ESRGAN, release v0.2.5.0, BSD licence). The one in use took 4.5 minutes on an M1 Pro.
Then: tools/repaint_weights.py <to.pth> game/data/people/painting.bin"""
import concurrent.futures
import glob
import io
import os
import random
import sys
import time
import urllib.request

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "people_paintings.txt")
SMALL, PIECES = 48, 9000  # pixels of a piece, which is four times as large in the painting


def fetch(folder):
    os.makedirs(f"{folder}/img", exist_ok=True)

    def one(line):
        number, url = line.split("\t")
        path = f"{folder}/img/{number}.png"
        if not os.path.exists(path):
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
                i = Image.open(io.BytesIO(r.read())).convert("RGB")
            i.thumbnail((1800, 1800), Image.LANCZOS)
            i.save(path)

    with concurrent.futures.ThreadPoolExecutor(6) as e:
        list(e.map(one, open(LIST).read().split("\n")[:-1]))


def few_colours(im, n, others):
    """n colours of this picture and a few of others, as all pictures of a place share 256."""
    p = im.quantize(n, method=random.choice((0, 2)), dither=0).getpalette()[:3 * n]
    if others:
        p += others[:3 * random.randint(0, 60)]
    p = [min(252, v & 0xfc) for v in p[:768]]
    q = Image.new("P", (1, 1))
    q.putpalette(p + p[:3] * (256 - len(p) // 3))
    return q


def pairs(folder, seed, count=200):
    random.seed(seed)
    np.random.seed(seed)
    files = sorted(glob.glob(f"{folder}/img/*.png"))
    out, last = [], []
    for _ in range(count):
        im = Image.open(random.choice(files)).convert("RGB")
        w, h = im.size
        m = int(min(w, h) * .04)  # without the edge of the canvas
        im = im.crop((m, m, w - m, h - m))
        s = random.choice((640, 800, 1000, 1300, 1600)) / max(im.size)
        im = im.resize((max(256, round(im.width * s)), max(256, round(im.height * s))), Image.LANCZOS)
        im = im.crop((0, 0, im.width // 4 * 4, im.height // 4 * 4))
        # Brighter and more colourful than old varnish.
        im = ImageEnhance.Color(im).enhance(random.uniform(1, 2.2))
        a = (np.asarray(im, float) / 255) ** random.uniform(.5, 1.1)
        a = (a - .5) * random.uniform(.9, 1.3) + .5
        a = np.clip(a * np.random.uniform(.88, 1.12, 3), 0, 1)
        im = Image.fromarray((a * 255 + .5).astype("u1"))
        if random.random() < .5:
            im = im.transpose(0)
        small = im.resize((im.width // 4, im.height // 4), random.choice((Image.BOX, Image.BICUBIC, Image.LANCZOS)))
        if random.random() < .6:
            small = small.filter(ImageFilter.UnsharpMask(random.uniform(.6, 1.2), random.randint(20, 120), 0))
        n = random.choice((12, 20, 28, 40, 60, 90))
        palette = few_colours(small, n, last)
        last = palette.getpalette()[:3 * n]
        r = random.random()
        if r < .72:
            q = small.quantize(palette=palette, dither=Image.FLOYDSTEINBERG).convert("RGB")
        elif r < .88:  # fewer dots
            b = np.asarray(small, float)
            c = np.asarray(small.quantize(palette=palette, dither=0).convert("RGB"), float)
            q = Image.fromarray(np.clip(c + (b - c) * random.uniform(.3, .8), 0, 255).astype("u1")).quantize(palette=palette, dither=Image.FLOYDSTEINBERG).convert("RGB")
        else:
            q = small.quantize(palette=palette, dither=0).convert("RGB")
        out.append((np.asarray(q), np.asarray(im)))
    kept = np.empty(len(out), object)
    kept[:] = out
    np.save(f"{folder}/pairs{seed}.npy", kept, allow_pickle=True)


def patches(folder):
    rng = np.random.default_rng(5)
    P, K = SMALL, PIECES
    L = np.lib.format.open_memmap(f"{folder}/small.npy", "w+", "u1", (K, P, P, 3))
    H = np.lib.format.open_memmap(f"{folder}/large.npy", "w+", "u1", (K, 4 * P, 4 * P, 3))
    k = 0
    for s in (1, 2, 3):
        o = np.load(f"{folder}/pairs{s}.npy", allow_pickle=True)
        while k < K * s // 3:
            l, h = o[rng.integers(len(o))]
            y, x = rng.integers(l.shape[0] - P + 1), rng.integers(l.shape[1] - P + 1)
            a = h[4 * y:4 * y + 4 * P, 4 * x:4 * x + 4 * P]
            if a.std() < rng.uniform(4, 30):  # mostly pieces with something on them
                continue
            L[k], H[k] = l[y:y + P, x:x + P], a
            k += 1
    L.flush()
    H.flush()


def train(folder, start, to, minutes, rate, critic):
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"

    class Net(nn.Module):
        def __init__(self, n=16, f=64):
            super().__init__()
            b = [nn.Conv2d(3, f, 3, 1, 1), nn.PReLU(f)]
            for _ in range(n):
                b += [nn.Conv2d(f, f, 3, 1, 1), nn.PReLU(f)]
            self.body = nn.ModuleList(b + [nn.Conv2d(f, 48, 3, 1, 1)])

        def forward(self, x):
            o = x
            for layer in self.body:
                o = layer(o)
            return F.pixel_shuffle(o, 4) + F.interpolate(x, scale_factor=4, mode="nearest")

    class Critic(nn.Module):
        """Says which of two pictures is more like a painting."""

        def __init__(self, f=48):
            super().__init__()
            b, before = [], 3
            for size, step in ((f, 1), (f, 2), (2 * f, 1), (2 * f, 2), (4 * f, 1), (4 * f, 2)):
                b += [nn.utils.parametrizations.spectral_norm(nn.Conv2d(before, size, 3 if step == 1 else 4, step, 1)), nn.LeakyReLU(.2)]
                before = size
            self.b = nn.Sequential(*b, nn.utils.parametrizations.spectral_norm(nn.Conv2d(before, 1, 3, 1, 1)))

        def forward(self, x):
            return self.b(x)

    d = torch.load(start, map_location="cpu", weights_only=True)
    m = Net()
    m.load_state_dict(d.get("params_ema", d.get("params", d)))
    m = m.to(device).train()
    C = Critic().to(device)
    learn = torch.optim.Adam(m.parameters(), rate, betas=(.9, .99))
    learn_c = torch.optim.Adam(C.parameters(), 2e-4, betas=(.5, .99))
    L, H = np.load(f"{folder}/small.npy", mmap_mode="r"), np.load(f"{folder}/large.npy", mmap_mode="r")
    r = np.random.default_rng(int(time.time()))

    def batch(size=12):
        i = np.sort(r.integers(len(L), size=size))
        l, h = (torch.from_numpy(a[i]).to(device).permute(0, 3, 1, 2).float() / 255 for a in (L, H))
        if r.random() < .5:
            l, h = l.flip(3), h.flip(3)
        if r.random() < .5:
            l, h = l.transpose(2, 3), h.transpose(2, 3)
        return l, h

    def edges(x):
        return x[..., 1:] - x[..., :-1], x[..., 1:, :] - x[..., :-1, :]

    begin, k = time.time(), 0
    while (gone := time.time() - begin) < minutes * 60:
        for g in learn.param_groups:
            g["lr"] = rate * min(1, k / 100 + .05) * (1 - .9 * gone / minutes / 60)
        l, h = batch()
        y = m(l)
        (e1, e2), (h1, h2) = edges(y), edges(h)
        loss = F.l1_loss(y, h) + F.l1_loss(e1, h1) + F.l1_loss(e2, h2) + F.l1_loss(F.avg_pool2d(y, 4), F.avg_pool2d(h, 4))
        if critic:
            real, made = C(h).detach(), C(y)
            loss = loss + critic * (F.relu(1 + real.mean() - made).mean() + F.relu(1 - real + made.mean()).mean())
        learn.zero_grad()
        loss.backward()
        learn.step()
        if critic:
            real, made = C(h), C(y.detach())
            wrong = F.relu(1 - real + made.mean()).mean() + F.relu(1 + made - real.mean()).mean()
            learn_c.zero_grad()
            wrong.backward()
            learn_c.step()
        k += 1
        if k % 200 == 0:
            print(k, round(gone), round(loss.item(), 4), flush=True)
    torch.save({"params": {a: b.cpu() for a, b in m.state_dict().items()}}, to)


if __name__ == "__main__":
    folder, step, more = sys.argv[1], sys.argv[2], sys.argv[3:]
    if step == "fetch":
        fetch(folder)
    elif step == "pairs":
        pairs(folder, int(more[0]))
    elif step == "patches":
        patches(folder)
    else:
        train(folder, more[0], more[1], *map(float, more[2:]))
