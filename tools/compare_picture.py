#!/usr/bin/env python3
"""Finds a screenshot of the port in a video of the original.
usage: uv run --with numpy tools/compare_picture.py <shot.ppm> <video.avi> [pictures per second, default 2]   (needs ffmpeg)
Prints the best moment and how many pixels differ there. Small colour differences (6 to 8 bit) are ignored."""
import subprocess
import sys

import numpy as np

with open(sys.argv[1], 'rb') as f:
    _, size, _, pixels = f.read().split(b'\n', 3)
w, h = map(int, size.split())
shot = np.frombuffer(pixels, np.uint8).reshape(h, w, 3).astype(int)
rate = float(sys.argv[3]) if len(sys.argv) > 3 else 2
# 320 pixels wide modes are recorded with doubled pixels
video = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[2], '-vf', f'fps={rate},scale={w}:{h}:flags=neighbor',
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, check=True).stdout
frames = np.frombuffer(video, np.uint8).reshape(-1, h, w, 3)
differ = [int((abs(shot - f).max(2) > 4).sum()) for f in frames]
best = int(np.argmin(differ))
print(f'{differ[best]} of {w * h} pixels differ, at {best / rate:.1f} s')
sys.exit(differ[best] > 0)
