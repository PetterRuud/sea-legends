"""Turns realesr-animevideov3.pth (github.com/xinntao/Real-ESRGAN, release v0.2.5.0) into game/data/repaint.bin.
usage: uv run --with torch --with numpy tools/repaint_weights.py realesr-animevideov3.pth game/data/repaint.bin
The layout is described in game/shaders/repaint.glsl."""
import sys
import numpy as np
import torch

d = torch.load(sys.argv[1], map_location="cpu", weights_only=True)
d = d.get("params_ema", d.get("params", d))
# For Winograd's method, F(2x2, 3x3).
G = np.array([[1, 0, 0], [0.5, 0.5, 0.5], [0.5, -0.5, 0.5], [0, 0, 1]])
out = []
for layer in range(18):
    w = d[f"body.{2 * layer}.weight"].numpy()  # out, in, y, x
    b = d[f"body.{2 * layer}.bias"].numpy()
    if w.shape[1] == 3:
        w = np.concatenate([w, np.zeros_like(w[:, :1])], 1)
    groups_out, groups_in = w.shape[0] // 4, w.shape[1] // 4
    w = np.einsum("ay,oiyx,bx->oiab", G, w, G)
    w = w.reshape(groups_out, 4, groups_in, 4, 16).transpose(4, 2, 0, 3, 1)  # place, in, out, then a matrix by columns
    slope = np.zeros_like(b) if layer == 17 else d[f"body.{2 * layer + 1}.weight"].numpy()
    ends = np.stack([b.reshape(-1, 4), slope.reshape(-1, 4)], 1).ravel()
    out += [w.ravel(), np.pad(ends, (0, 128 - ends.size))]
np.concatenate(out).astype("<f2").tofile(sys.argv[2])
