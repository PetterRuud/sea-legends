"""Decode the run-length image format used by .spr, .ico, .vgp, .map, .sns and PERSON.RES entries.
u16 0x0400, u32 w*h, u16 w, u16 h, then runs (0x40|n, colour) and literals (n, n bytes), then an optional s16 x, y anchor."""
import struct
def is_sprite(d):
    if len(d)<10: return False
    m,raw,w,h=struct.unpack_from('<HIHH',d); return m==0x400 and raw==w*h>0
def decode(d):
    """Return (width, height, pixels, anchor or None)."""
    _,raw,w,h=struct.unpack_from('<HIHH',d); o=10; out=bytearray()
    while len(out)<raw:
        c=d[o]; n=c&63; o+=1
        if not 0<c<0x80 or not n: raise ValueError(f'opcode {c:#x}')
        if c&64: out+=d[o:o+1]*n; o+=1
        else: out+=d[o:o+n]; o+=n
    if len(out)!=raw or o>len(d): raise ValueError('size')
    if len(d)-o not in(0,4): raise ValueError('trailing data')
    return w,h,bytes(out),struct.unpack_from('<hh',d,o) if len(d)-o==4 else None
