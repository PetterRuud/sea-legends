#!/usr/bin/env python3
"""Reads saved games (sl?????.sav). See docs/formats.md.

save.py FILE...          sections and their sizes; fails if a byte is left over
save.py FILE --vars      script variables
"""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import res_unpack

HEADER = 0x8f


class Reader:
    def __init__(self, data):
        self.data, self.at = data, 0

    def take(self, n):
        if n < 0 or self.at + n > len(self.data):
            raise ValueError(f'needs {n} bytes at {self.at:#x}')
        self.at += n
        return self.data[self.at - n:self.at]

    def number(self, size=4):
        return int.from_bytes(self.take(size), 'little', signed=True)

    def texts(self, count, size):
        """`count` zero-terminated texts of `size` bytes together."""
        block = self.take(size)
        parts = block.split(b'\0')[:-1]
        if len(parts) != count:
            raise ValueError(f'{len(parts)} texts, expected {count}')
        return [p.decode('cp850') for p in parts]

    def records(self, size, count_size=4):
        return [self.take(size) for _ in range(self.number(count_size))]


def read(path):
    """Returns the name of the save and its sections in file order."""
    with open(path, 'rb') as f:
        data = f.read()
    if data[:2] != b'SL':
        raise ValueError('not a saved game')
    r, s = Reader(res_unpack.unpack(data[HEADER:])), {}
    name = data[14:HEADER].split(b'\0')[0].decode('cp850')

    count = r.number()
    names = r.texts(count, r.number())
    if r.number() != count:
        raise ValueError('number of variables')
    s['variables'] = dict(zip(names, (r.number() for _ in names)))
    count = r.number()
    names = r.texts(count, r.number())
    s['texts'] = dict(zip(names, r.texts(count, r.number())))
    # The same tables, with the starting values, are in GLOBOBJ0.RES.
    s['ships'] = [r.take(208) for _ in range(248)]  # globship
    s['objects'] = r.take(11024)                    # globobj
    s['hero'] = r.take(264)                         # herovar
    s['captains'] = [r.take(70) for _ in range(303)]
    s['crew'] = r.take(240)                         # crewvar
    s['trade'] = r.take(0x370), r.take(0x28)        # meaning not checked
    s['list_625f0'] = r.records(0x89, 2)
    s['cities'] = [r.take(386) for _ in range(20)]
    s['block_6bc00'] = r.take(0x66b * 2 + 0x35 * 12 + 2 + 0x5d * 2)
    r.number(2)
    s['list_3f870'] = r.records(15, 2)
    # The scenario: timers, events, people and dialogue of every town and room.
    scenario = {'state': (r.number(), r.number())}
    scenario['lists'] = [r.records(size) for size in (16, 20, 16, 34, 29)]
    scenario['towns'] = []
    for _ in range(23):
        r.take(8)
        rooms = []
        for _ in range(10):
            r.take(8)
            rooms.append({'people': r.records(38), 'dialogue': r.records(41)})
        scenario['towns'].append(rooms)
    scenario['tables'] = [r.take(1024) for _ in range(3)]
    s['scenario'] = scenario
    s['battle'] = r.take(0xc4), r.take(0x50)
    s['block_3a500'] = r.take(4 + 2 + 2 + 14 * 10)
    s['animations_seen'] = [r.number() for _ in range(17)]
    s['last'] = r.number(1)
    if r.at != len(r.data):
        raise ValueError(f'{len(r.data) - r.at} bytes left over')
    return name, s


def main():
    show_variables = '--vars' in sys.argv
    failed = 0
    for path in [a for a in sys.argv[1:] if not a.startswith('--')]:
        try:
            name, s = read(path)
        except ValueError as e:
            print(f'{path}: FAILED {e}')
            failed += 1
            continue
        rooms = [room for town in s['scenario']['towns'] for room in town]
        print(f'{path}: "{name}", {len(s["variables"])} variables, {len(s["texts"])} texts, '
              f'{sum(len(x["people"]) for x in rooms)} people and {sum(len(x["dialogue"]) for x in rooms)} dialogues in rooms')
        if show_variables:
            for k, v in {**s['variables'], **s['texts']}.items():
                print(f'  {k} = {v!r}')
    return failed


if __name__ == '__main__':
    sys.exit(main())
