#!/usr/bin/env python3
"""Decodes the battle maps in LAND.RES. See docs/formats.md.

land.py LAND.RES             check all maps
land.py LAND.RES NAME OUT    write OUT-colour.pgm and OUT-height.pgm (800x800; colours are palette numbers)
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import res_unpack
import sprite

NONE = 0xffffffff


def read(data):
    """Returns colours, heights (800x800 bytes) and the far landscape: {cell: (vertices, polygons)}."""
    offsets = struct.unpack_from('<251I', data)
    used = sorted({o for o in offsets if o != NONE})
    if used[-1] != len(data):
        raise ValueError('size')
    parts = [None if o == NONE else data[o:used[used.index(o) + 1]] for o in offsets[:250]]
    layers = []
    for first in (0, 100):
        layer = bytearray(800 * 800)
        for i in range(100):
            w, h, pixels, _ = sprite.decode(parts[first + i])
            if (w, h) != (80, 80):
                raise ValueError('tile size')
            for y in range(80):
                at = (i // 10 * 80 + y) * 800 + i % 10 * 80
                layer[at:at + 80] = pixels[80 * y:80 * y + 80]
        layers.append(bytes(layer))
    far = {}
    for cell in range(25):
        points, faces = parts[200 + 2 * cell:202 + 2 * cell]
        if points is None:
            continue
        vertices = list(struct.iter_unpack('<3i', points))
        polygons = []
        for r in struct.iter_unpack('<BBii8H', faces):
            corners = [n for n in r[6:] if n != 0x7fff]
            if len(corners) < 3 or max(corners) >= len(vertices):
                raise ValueError('polygon')
            polygons.append((r[1], corners))
        far[cell] = vertices, polygons
    return layers[0], layers[1], far


def main():
    with open(sys.argv[1], 'rb') as f:
        maps = [(name.lower(), body) for _, name, body in res_unpack.leaves(f.read())]
    if len(sys.argv) == 2:
        for name, body in maps:
            _, _, far = read(res_unpack.unpack(body))
            print(f'{name}: ok, {len(far)} far cells, {sum(len(p) for _, p in far.values())} polygons')
        return
    colours, heights, _ = read(res_unpack.unpack(dict(maps)[sys.argv[2].lower()]))
    for kind, layer in (('colour', colours), ('height', heights)):
        with open(f'{sys.argv[3]}-{kind}.pgm', 'wb') as f:
            f.write(b'P5 800 800 255\n' + layer)


if __name__ == '__main__':
    main()
