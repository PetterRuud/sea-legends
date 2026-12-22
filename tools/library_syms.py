"""Names the Miles AIL functions: each public function counts its nesting depth, prints its own name in debug mode,
then calls the implementation.
usage: library_syms.py sl.elf > symbols/library.csv"""
import re
import struct
import sys

TEXT, DATA = 0x10000, 0xc0000
DEPTH = struct.pack('<I', 0x1bd118)
image = open(sys.argv[1], 'rb').read()
text = image[0x1000:0x1000 + 0xa5b4d]
data = image[0x1000 + 166 * 4096:]

# push registers; mov reg,[depth]; inc reg
starts = [m.start() for m in re.finditer(rb'[\x50-\x57]*(?:\xa1|\x8b[\x05\x0d\x15\x1d\x2d\x35\x3d])' + re.escape(DEPTH)
                                         + rb'[\x40-\x47]', text)]
names = {DATA + m.start(): m[1].decode() for m in re.finditer(rb'(AIL_\w+)\([^\0]*\n\0', data)}
uses = sorted((m.start(), names[a]) for a in names for m in re.finditer(re.escape(struct.pack('<I', a)), text))

print('address,name')
for i, start in enumerate(starts):
    end = starts[i + 1] if i + 1 < len(starts) else start + 0x200
    inside = [(at, name) for at, name in uses if start <= at < end]
    if len(inside) != 1:
        print('unclear', hex(TEXT + start), inside, file=sys.stderr)
        continue
    at, name = inside[0]
    print(f'{TEXT + start:#x},{name}')
print(len(starts), 'starts', len(uses), 'names', file=sys.stderr)
