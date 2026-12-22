#!/usr/bin/env python3
"""Decodes the animations (.ANR). See docs/formats.md.

anr.py FILE...                 check: every frame must cover the whole picture; prints what each file holds
anr.py FILE --frame N OUT.ppm  write one frame (counted from 0)
"""
import struct
import sys

WIDTH, HEIGHT = 320, 400
SIZE = WIDTH * HEIGHT


def entries(data):
    """Name and contents of each entry, without the first, which is the archive itself."""
    count = struct.unpack_from('<H', data)[0]
    for i in range(1, count):
        name, offset, size = struct.unpack_from('<13s5xII', data, 2 + 28 * i)
        yield name.split(b'\0')[0].decode('latin1').lower(), data[offset:offset + size]


def draw(chunk, page, at):
    """Applies one .kdr to a page from pixel `at`. Returns the next pixel."""
    i = 0
    while i < len(chunk):
        c = chunk[i]
        i += 1
        if c & 0xc0 == 0xc0:  # copy from the line above
            n = ((c & 0x3f) + 1) * 4
            for k in range(at, at + n):
                page[k] = page[k - WIDTH]
            at += n
            continue
        n = c & 0x1f
        if c & 0x20:
            n = n << 8 | chunk[i]
            i += 1
        if c & 0xc0 == 0x40:  # run
            page[at:at + n] = bytes([chunk[i]]) * n
            i += 1
        elif c & 0xc0 == 0x80:  # literal pixels: first every 4th, then those one to the right, ...
            for k in range(min(4, n)):
                m = (n - k + 3) // 4
                page[at + k:at + n:4] = chunk[i:i + m]
                i += m
        at += n
    return at


class Animation:
    def __init__(self, path):
        with open(path, 'rb') as f:
            self.entries = list(entries(f.read()))
        header = self.entries[0][1]
        magic, version, count, self.chunk_count, self.pages = struct.unpack_from('<4H2B', header + b'\0\0')[:5]
        if magic != 0xaa55 or version != 0x210:
            raise ValueError('not an animation')
        # (time in ms, kind): 0 = frame, 5 = palette used from the next frame, 6 = palette used at once
        self.events = [(t, kind) for kind, t in (struct.unpack_from('<BxI', header, 14 + 10 * i) for i in range(count))]
        self.palette = self.entries[1][1]
        self.cues = []
        if self.entries[-1][0].endswith('.dat'):
            table = self.entries[-1][1]
            for i in range(1, len(table) // 94):
                kind, colour, first, last, x, y, text = struct.unpack_from('<bBiihh80s', table, 94 * i)
                self.cues.append((kind, colour, first, last, x, y, text.split(b'\0')[0]))

    def frames(self):
        """Yields time, palette, pixels."""
        chunks = iter([e for e in self.entries[2:] if e[0].endswith(('.kdr', '.pal'))])
        pages = [bytearray(SIZE) for _ in range(2)]
        shown, palette = 0, self.palette
        for time, kind in self.events:
            if kind in (5, 6):
                name, palette = next(chunks)
                if not name.endswith('.pal'):
                    raise ValueError(f'{name} where a palette was expected')
                continue
            if kind:
                raise ValueError(f'unknown event {kind}')
            page, at = pages[shown], 0
            while at < SIZE:
                name, chunk = next(chunks)
                if not name.endswith('.kdr'):
                    raise ValueError(f'{name} where a picture was expected')
                at = draw(chunk, page, at)
            if at != SIZE:
                raise ValueError(f'{name}: frame ends at {at}')
            if self.pages == 2:
                shown ^= 1
            yield time, palette, page
        if next(chunks, None):
            raise ValueError('pictures left over')


def main():
    args = sys.argv[1:]
    if '--frame' in args:
        path, _, number, out = args
        for i, (time, palette, page) in enumerate(Animation(path).frames()):
            if i == int(number):
                rgb = bytes(v * 255 // 63 for v in palette)
                with open(out, 'wb') as f:
                    f.write(b'P6 %d %d 255\n' % (WIDTH, HEIGHT) + b''.join(rgb[3 * p:3 * p + 3] for p in page))
                print(f'frame {i}, {time} ms')
                return 0
        return 'no such frame'
    failed = 0
    for path in args:
        try:
            a = Animation(path)
            times = [t for t, _, _ in a.frames()]
            print(f'{path}: {len(times)} frames, {times[-1] / 1000:.1f} s, {a.pages} page(s), {len(a.cues)} cues')
        except (ValueError, StopIteration, IndexError) as e:
            failed += 1
            print(f'{path}: FAILED {type(e).__name__} {e}')
    return failed


if __name__ == '__main__':
    sys.exit(main())
