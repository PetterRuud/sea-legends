"""Run the ORIGINAL game headless, for reference pictures and for checking the port.

A small DOS/DPMI/VESA stand-in around the Unicorn CPU emulator. Not a player: no sound, no real-time clock.
Needs a relocated image: python3 tools/le2elf.py original/.../SL.COD work/sl_hi.elf 0x400000
Code and data addresses are the documented ones + BASE.

usage: uv run --with unicorn --with numpy --with pillow tools/original_vm.py <sl_hi.elf> <game copy> <cd folder> <out folder> <steps file>
Steps: `wait <ms>`, `shot <name>`, `move x y`, `click x y`, `rclick x y`, `key <scancode>`, `log <text>`.
The game writes into its folder, so give it a copy, never `original/`."""
import numpy as np
import sys, os, struct, time, fnmatch, collections
from unicorn import *
from unicorn.x86_const import *

BASE = 0x400000
HEAP, HEAP_END = 0x800000, 0x3000000
EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, EIP, FL = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX,
    UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EFLAGS)
CS, DS, ES, SS, FS, GS = (UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS, UC_X86_REG_FS, UC_X86_REG_GS)
GDT, LOWDOS, PSP, ENV, VBEINFO, IDLE = 0x1000, 0x20000, 0x4000, 0x5000, 0x6000, 0x7000
CODE_SEL, DATA_SEL, PSP_SEL, ENV_SEL = 0x08, 0x10, 0x18, 0x20
VGA = 0xA0000


class Exit(Exception): pass


class VM:
    def __init__(self, elf, game, cd, out, args='', verbose=False):
        self.game, self.cd, self.out, self.verbose = game, cd, out, verbose
        d = open(elf, 'rb').read()
        self.u = u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0, 0x200000); u.mem_map(BASE, 0x400000); u.mem_map(HEAP, HEAP_END - HEAP)
        for i in range(struct.unpack_from('<H', d, 44)[0]):
            _, off, va, _, fs, _, _, _ = struct.unpack_from('<8I', d, 52 + 32 * i); u.mem_write(va, d[off:off + fs])
        self.entry = struct.unpack_from('<I', d, 24)[0]
        for a in (0x794a8, 0x79e2f, 0x7aac9): u.mem_write(BASE + a, struct.pack('<H', DATA_SEL))
        self.top, self.low, self.next_sel = HEAP, LOWDOS, 0x28
        self.sel(CODE_SEL, 0, 0xfffff, 0x9b, 0xc); self.sel(DATA_SEL, 0, 0xfffff, 0x93, 0xc)
        self.sel(PSP_SEL, PSP, 0xffff, 0x93, 4); self.sel(ENV_SEL, ENV, 0xfff, 0x93, 4)
        u.reg_write(UC_X86_REG_GDTR, (0, GDT, 0xffff, 0))
        u.reg_write(CS, CODE_SEL)
        for r in (DS, SS, FS): u.reg_write(r, DATA_SEL)
        u.reg_write(GS, 0); u.reg_write(ES, PSP_SEL)
        u.reg_write(ESP, BASE + 0xc0000 + 0x1166a0); u.reg_write(FL, 0x202)
        u.mem_write(PSP + 0x80, bytes([len(args)]) + args.encode() + b'\r')
        u.mem_write(PSP + 0x2c, struct.pack('<H', ENV_SEL))
        u.mem_write(ENV, b'BLASTER=A220 I7 D1 H5 T6\0PATH=C:\\\0\0' + b'\1\0C:\\SL\\SL.COD\0')
        u.mem_write(IDLE, b'\xcf'); u.mem_write(IDLE + 16, b'\xcd\xfe\xeb\xfc')      # iretd: the default handler of every interrupt
        self.mode = 3; self.bank = 0; self.vram = bytearray(0x100000); self.pal = bytearray(768); self.dac = 0; self.dacr = 0
        self.files = {}; self.dta = PSP + 0x80; self.finds = {}
        self.vec = {}; self.rm = {}; self.ms = 0; self.irqs = collections.deque(); self.saved = []; self.restore = False; self.keys = collections.deque(); self.mouse_events = collections.deque(); self.scan = 0
        self.mouse = [320, 240, 0]; self.range = [0, 639, 0, 479]; self.mouse_cb = None; self.press = [0, 0]; self.release = [0, 0]
        self.pit = 65536; self.pit_latch = []; self.tick_left = 0.0; self.retrace = 0; self.unknown = collections.Counter(); self.log = []
        self.picm = 0; self.insvc = 0; self.period = 0
        u.hook_add(UC_HOOK_INTR, self.intr)
        u.hook_add(UC_HOOK_INSN, self.port_in, None, 1, 0, UC_X86_INS_IN)
        u.hook_add(UC_HOOK_INSN, self.port_out, None, 1, 0, UC_X86_INS_OUT)
        self.failure = None; self.planar = False; self.idx = {}; self.regs = {}

    # --- memory and registers
    def r(self, x): return self.u.reg_read(x)
    def w(self, x, v): self.u.reg_write(x, v & 0xffffffff)
    def lo(self, x, v): self.w(x, self.r(x) & 0xffff0000 | v & 0xffff)
    def rd(self, a, n): return bytes(self.u.mem_read(a, n))
    def u32(self, a): return struct.unpack('<I', self.rd(a, 4))[0]
    def text(self, a):
        b = bytearray()
        while (c := self.u.mem_read(a, 1)[0]) and len(b) < 300: b.append(c); a += 1
        return b.decode('cp866')
    def carry(self, on, code=None):
        f = self.r(FL); self.w(FL, f | 1 if on else f & ~1)
        if code is not None: self.lo(EAX, code)
    def sel(self, s, base, limit, access, flags):
        self.u.mem_write(GDT + s, struct.pack('<HHBBBB', limit & 0xffff, base & 0xffff, base >> 16 & 255, access, limit >> 16 & 15 | flags << 4, base >> 24))
    def selbase(self, s):
        b = self.rd(GDT + (s & 0xfff8), 8); return b[2] | b[3] << 8 | b[4] << 16 | b[7] << 24
    def note(self, *a):
        s = ' '.join(map(str, a)); self.log.append(s)
        if self.verbose: print(f'[{self.ms}] {s}', flush=True)
    def odd(self, what):
        if not self.unknown[what]: self.note('UNHANDLED', what, 'at', hex(self.r(EIP) - BASE))
        self.unknown[what] += 1

    # --- interrupts
    def intr(self, u, n, _):
        try:
            f = getattr(self, f'int{n:02x}', None)
            if f: f()
            elif n < 0x20: raise Exit(f'CPU exception {n} at {self.r(EIP) - BASE:#x}')
            else: self.odd(f'int {n:02x} ax={self.r(EAX) & 0xffff:04x}')
        except BaseException as e:
            self.failure = e; u.emu_stop()

    def intfe(self): self.restore = True; self.u.emu_stop()
    def int03(self): raise Exit('int 3 at %x' % (self.r(EIP) - BASE))

    def path(self, name):
        name = name.replace('/', '\\'); root = self.game
        if name[1:2] == ':':
            if name[0].upper() == 'D': root = self.cd
            elif name[0].upper() != 'C': return None
            name = name[2:]
        for part in [p for p in name.split('\\') if p not in ('', '.')]:
            if root == self.game and part.upper() == 'SL': continue
            hit = next((f for f in os.listdir(root) if f.upper() == part.upper()), part) if os.path.isdir(root) else part
            root = os.path.join(root, hit)
        return root

    def int21(self):
        a = self.r(EAX); ah = a >> 8 & 255; al = a & 255; dx = self.r(EDX); bx = self.r(EBX) & 0xffff
        if ah == 0x30: self.w(EAX, 0x0006); self.w(EBX, 0)
        elif a & 0xffff == 0xff00: self.w(EAX, 0xffff3447 if dx & 0xffff == 0x78 else a)   # DOS/4G
        elif ah == 0x25: self.vec[al] = (self.r(DS), dx)
        elif ah == 0x35: s, o = self.vec.get(al, (CODE_SEL, IDLE)); self.u.reg_write(ES, s if s & 0xfff8 else CODE_SEL); self.w(EBX, o)
        elif ah == 0x3d:
            p = self.path(self.text(dx)); self.note('open', self.text(dx))
            if p and os.path.isfile(p): self.openf(open(p, {0: 'rb', 1: 'r+b', 2: 'r+b'}[al & 3]))
            else: self.carry(True, 2)
        elif ah == 0x3c:
            self.note('create', self.text(dx)); self.openf(open(self.path(self.text(dx)), 'w+b'))
        elif ah == 0x3e: f = self.files.pop(bx, None); f and f.close(); self.carry(not f, None if f else 6)
        elif ah == 0x3f:
            if bx not in self.files: return self.carry(True, 6)
            b = self.files[bx].read(self.r(ECX)); self.u.mem_write(dx, b) if b else None; self.w(EAX, len(b)); self.carry(False)
        elif ah == 0x40:
            b = self.rd(dx, self.r(ECX))
            if bx in (1, 2): self.note('stdout', b.decode('cp866'))
            elif self.r(ECX): self.files[bx].write(b)
            else: self.files[bx].truncate()
            self.w(EAX, len(b)); self.carry(False)
        elif ah == 0x42:
            if bx not in self.files: return self.carry(True, 6)
            off = (self.r(ECX) & 0xffff) << 16 | dx & 0xffff; off -= off >> 31 << 32
            p = self.files[bx].seek(max(0, off + (0, self.files[bx].tell(), os.fstat(self.files[bx].fileno()).st_size)[al]))
            self.carry(False, p & 0xffff); self.lo(EDX, p >> 16)
        elif ah == 0x44:
            self.lo(EDX, 0x80d3 if bx < 5 else 0x0002); self.carry(False, 0x80d3 if bx < 5 else 2)
        elif ah == 0x41:
            p = self.path(self.text(dx)); self.note('delete', self.text(dx)); ok = p and os.path.isfile(p)
            if ok: os.remove(p)
            self.carry(not ok, None if ok else 2)
        elif ah == 0x43:
            p = self.path(self.text(dx)); ok = p and os.path.exists(p); self.carry(not ok, None if ok else 2); ok and self.lo(ECX, 0x20)
        elif ah in (0x4e, 0x4f):
            if ah == 0x4e:
                name = self.text(dx); self.note('find', name); head, _, pat = name.replace('/', '\\').rpartition('\\')
                d = self.path(head or '.'); pat = '*' if pat == '*.*' else pat
                self.finds = [os.path.join(d, f) for f in sorted(os.listdir(d)) if fnmatch.fnmatch(f.upper(), pat.upper())] if d and os.path.isdir(d) else []
            if not self.finds: return self.carry(True, 18)
            f = self.finds.pop(0)
            self.u.mem_write(self.dta + 0x15, struct.pack('<BHHI', 0x20, 0, 0x2021, os.path.getsize(f)) + os.path.basename(f).upper().encode()[:12] + b'\0')
            self.carry(False)
        elif ah == 0x1a: self.dta = dx
        elif ah == 0x2f: self.u.reg_write(ES, DATA_SEL); self.w(EBX, self.dta)
        elif ah == 0x2a: self.lo(ECX, 1996); self.lo(EDX, 0x0101); self.lo(EAX, 1)
        elif ah == 0x2c: t = self.ms // 10; self.lo(ECX, 12 << 8 | t // 6000 % 60); self.lo(EDX, t // 100 % 60 << 8 | t % 100)
        elif ah == 0x19: self.lo(EAX, 0x1902)
        elif ah == 0x0e: self.lo(EAX, 0x0e1a)
        elif ah == 0x47: self.u.mem_write(self.r(ESI), b'SL\0'); self.carry(False)
        elif ah == 0x3b: self.note('chdir', self.text(dx)); self.carry(False)
        elif ah == 0x36: self.lo(EAX, 64); self.lo(EBX, 30000); self.lo(ECX, 512); self.lo(EDX, 60000)
        elif ah == 0x48:
            n = self.r(EBX) * 4096 if a & 0x80000000 else self.r(EBX) * 16; p = self.alloc(n)
            self.w(EAX, p) if p else self.carry(True, 8); p and self.carry(False)
        elif ah in (0x49, 0x4a, 0x67, 0x0d): self.carry(False)
        elif ah == 0x62: self.lo(EBX, PSP_SEL)
        elif ah == 0x09: self.note('print', self.rd(dx, 200).split(b'$')[0].decode('cp866'))
        elif ah == 0x4c: raise Exit(f'game exited with {al}')
        else: self.odd(f'int21 ax={a & 0xffff:04x}')

    def openf(self, f):
        h = next(i for i in range(5, 250) if i not in self.files); self.files[h] = f; self.w(EAX, h); self.carry(False)

    def alloc(self, n):
        n = (n + 0xfff) & ~0xfff
        if self.top + n > HEAP_END: return None
        p = self.top; self.top += n; return p

    def int31(self):
        ax = self.r(EAX) & 0xffff; bx, cx, dx = (self.r(x) & 0xffff for x in (EBX, ECX, EDX)); self.carry(False)
        if ax == 0:
            s = self.next_sel; self.next_sel += 8 * max(1, cx)
            for i in range(max(1, cx)): self.sel(s + 8 * i, 0, 0, 0x93, 4)
            self.lo(EAX, s)
        elif ax in (1, 4, 5): pass
        elif ax == 2: s = self.next_sel; self.next_sel += 8; self.sel(s, bx << 4, 0xffff, 0x93, 4); self.lo(EAX, s)
        elif ax == 3: self.lo(EAX, 8)
        elif ax == 6: b = self.selbase(bx); self.lo(ECX, b >> 16); self.lo(EDX, b)
        elif ax == 7:
            b = bytearray(self.rd(GDT + (bx & 0xfff8), 8)); b[2:5] = bytes([dx & 255, dx >> 8, cx & 255]); b[7] = cx >> 8; self.u.mem_write(GDT + (bx & 0xfff8), bytes(b))
        elif ax == 8:
            n = cx << 16 | dx; b = bytearray(self.rd(GDT + (bx & 0xfff8), 8)); g = n > 0xfffff; n = n >> 12 if g else n
            b[0:2] = struct.pack('<H', n & 0xffff); b[6] = b[6] & 0x70 | (0x80 if g else 0) | n >> 16; self.u.mem_write(GDT + (bx & 0xfff8), bytes(b))
        elif ax == 9: b = bytearray(self.rd(GDT + (bx & 0xfff8), 8)); b[5] = cx & 0x9f | 0x10; b[6] = b[6] & 15 | cx >> 8 & 0xf0; self.u.mem_write(GDT + (bx & 0xfff8), bytes(b))
        elif ax == 0xa: s = self.next_sel; self.next_sel += 8; self.u.mem_write(GDT + s, self.rd(GDT + (bx & 0xfff8), 8)); self.lo(EAX, s)
        elif ax == 0x100:
            p = self.low; self.low += (bx * 16 + 15) & ~15; s = self.next_sel; self.next_sel += 8; self.sel(s, p, bx * 16, 0x93, 4)
            assert self.low < VGA; self.lo(EAX, p >> 4); self.lo(EDX, s); self.note('dos memory', hex(p), bx * 16)
        elif ax in (0x101, 0x102): pass
        elif ax == 0x200: s, o = self.rm.get(bx & 255, (0xf000, 0)); self.lo(ECX, s); self.lo(EDX, o)
        elif ax == 0x201: self.rm[bx & 255] = (cx, dx)
        elif ax == 0x204: s, o = self.vec.get(bx & 255, (CODE_SEL, IDLE)); self.lo(ECX, s); self.w(EDX, o)
        elif ax == 0x205: self.vec[bx & 255] = (cx, self.r(EDX)); self.note('vector', hex(bx), hex(self.r(EDX) - BASE))
        elif ax == 0x300: self.realmode(bx & 255)
        elif ax == 0x400: self.lo(EAX, 0x5a); self.lo(EBX, 5); self.lo(ECX, 4); self.lo(EDX, 0x870)
        elif ax == 0x500: self.u.mem_write(self.r(EDI), struct.pack('<12I', HEAP_END - self.top, *[(HEAP_END - self.top) // 4096] * 4, 0, 0, 0, 0, 0, 0, 0))
        elif ax == 0x501:
            p = self.alloc((bx << 16 | cx))
            if p is None: return self.carry(True, 0x8013)
            self.lo(EBX, p >> 16); self.lo(ECX, p); self.lo(ESI, p >> 16); self.lo(EDI, p)
        elif ax == 0x502: pass
        elif ax == 0x604: self.lo(EBX, 0); self.lo(ECX, 0x1000)
        elif ax in (0x600, 0x601, 0x702, 0x703): pass
        elif ax == 0x800: pass
        elif ax == 0x304: pass
        elif ax == 0x303: self.callback = (self.r(ESI), self.r(EDI)); self.lo(ECX, 0xf100); self.lo(EDX, 0)
        elif ax in (0x900, 0x901, 0x902):
            f = self.r(FL); self.lo(EAX, 0x900 | (f >> 9 & 1)); self.w(FL, f & ~0x200 if ax == 0x900 else f | 0x200 if ax == 0x901 else f)
        else: self.odd(f'dpmi {ax:04x} bx={bx:x}'); self.carry(True, 0x8001)

    def realmode(self, n):
        p = self.r(EDI); R = list(struct.unpack('<8I9H', self.rd(p, 50))); edi, esi, ebp, _, ebx, edx, ecx, eax, fl, es, ds, *_ = R
        ax = eax & 0xffff; fl &= ~1; at = es * 16 + (edi & 0xffff)
        if n == 0x10 and ax == 0x4f00:
            b = bytearray(256); b[0:4] = b'VESA'; struct.pack_into('<HIIIH', b, 4, 0x102, VBEINFO << 12 & 0xffff0000 | 0x200, 0, 0x100 | VBEINFO << 12 & 0xffff0000, 16)
            struct.pack_into('<IIH', b, 6, 0x06000180, 0, 0x100); struct.pack_into('<H', b, 14, 0x600); b[18] = 16
            self.u.mem_write(at, bytes(b)); self.u.mem_write(0x6100, struct.pack('<5H', 0x100, 0x101, 0x103, 0x105, 0xffff)); self.u.mem_write(0x6180, b'Reference\0'); ax = 0x4f
        elif n == 0x10 and ax == 0x4f01:
            m = ecx & 0x3fff; wh = {0x100: (640, 400), 0x101: (640, 480), 0x103: (800, 600), 0x105: (1024, 768)}.get(m); self.note('mode info', hex(m))
            if wh:
                b = struct.pack('<HBBHHHHIHHH9B', 0x1f, 7, 0, 64, 64, 0xa000, 0, 0, wh[0], *wh, 8, 16, 1, 8, 1, 4, 0, 1, 1)
                self.u.mem_write(at, b.ljust(256, b'\0')); ax = 0x4f
            else: ax = 0x14f
        elif n == 0x10: ax = self.video(ax, ebx, edx) or ax
        elif n == 0x33 and ax == 0xc: self.mouse_cb = ecx & 0xffff
        elif n == 0x2f and ax == 0x1500: ebx, ecx = 1, 3
        elif n == 0x2f and ax == 0x150b: eax = ax = 1; ebx = 0xadad
        elif n == 0x2f and ax == 0x1510:
            self.note('mscdex request', self.rd(es * 16 + (ebx & 0xffff), 26).hex()); self.u.mem_write(es * 16 + (ebx & 0xffff) + 3, struct.pack('<H', 0x100))
        elif n == 0x21 and ax >> 8 in (0x44, 0x19, 0x36, 0x1c, 0x32, 0x69):
            self.note('real int21', hex(ax), hex(ebx), hex(edx)); fl |= 1
        else: self.odd(f'real int {n:02x} ax={ax:04x} bx={ebx:x}')
        eax = eax & 0xffff0000 | ax; R[4:9] = [ebx, edx, ecx, eax, fl]; self.u.mem_write(p, struct.pack('<8I9H', *R))

    def int2f(self):
        ax = self.r(EAX) & 0xffff
        if ax == 0x1600: self.lo(EAX, 0)
        elif ax == 0x150b: self.lo(EAX, 1); self.lo(EBX, 0xadad)
        elif ax == 0x1500: self.lo(EBX, 1); self.lo(ECX, 3)
        else: self.odd(f'int2f ax={ax:04x}')

    # --- video
    def sync(self): self.vram[self.bank << 16:(self.bank + 1) << 16] = self.rd(VGA, 65536)
    # Unchained VGA: every access to the window is handled one by one.
    def set_planar(self, on):
        if on == self.planar: return
        self.planar = on
        if on:
            self.planes = [bytearray(65536 + 8) for _ in range(4)]; self.latch = [b''] * 4; self.mode1 = False; self.mask = 15; self.readp = 0; self.retarget()
            self.hooks = [self.u.hook_add(UC_HOOK_MEM_READ, self.plane_read, None, VGA, VGA + 0xffff), self.u.hook_add(UC_HOOK_MEM_WRITE, self.plane_write, None, VGA, VGA + 0xffff)]
        else:
            for h in self.hooks: self.u.hook_del(h)
    def retarget(self): self.targets = [self.planes[i] for i in range(4) if self.mask >> i & 1]
    def plane_read(self, u, _, a, n, v, __):
        o = a - VGA; self.latch = [p[o + n - 1] for p in self.planes]; u.mem_write(a, bytes(self.planes[self.readp][o:o + n]))
    def plane_write(self, u, _, a, n, v, __):
        o = a - VGA
        if self.mode1:
            for i in range(4):
                if self.mask >> i & 1: self.planes[i][o:o + n] = bytes([self.latch[i]]) * n
        else:
            b = (v & (1 << 8 * n) - 1).to_bytes(n, 'little')
            for p in self.targets: p[o:o + n] = b
    def vga_reg(self, port, i, v):
        self.regs[port, i] = v
        if port == 0x3c4 and i == 4: self.set_planar(not v & 8)
        elif not self.planar: return
        elif port == 0x3c4 and i == 2: self.mask = v & 15; self.retarget()
        elif port == 0x3ce and i == 4: self.readp = v & 3
        elif port == 0x3ce and i == 5: self.mode1 = v & 3 == 1; v & 2 and self.odd(f'write mode {v & 3}')
        elif port == 0x3ce and i == 8 and v != 255: self.odd('bit mask')
    def video(self, ax, bx, dx):
        bx &= 0xffff; dx &= 0xffff
        if ax == 0x4f05:
            if bx >> 8: return 0x4f
            if dx != self.bank: self.sync(); self.bank = dx & 15; self.u.mem_write(VGA, bytes(self.vram[self.bank << 16:(self.bank + 1) << 16]))
            return 0x4f
        if ax == 0x4f02 or ax >> 8 == 0:
            self.mode = bx & 0x3fff if ax == 0x4f02 else ax & 0x7f; self.note('video mode', hex(self.mode))
            self.set_planar(False); self.vram = bytearray(0x100000); self.bank = 0; self.u.mem_write(VGA, bytes(65536)); return 0x4f if ax == 0x4f02 else ax
        if ax == 0x4f03: return 0x4f
        if ax == 0x4f07: return 0x4f
        self.odd(f'int10 ax={ax:04x} bx={bx:x}')
    def int10(self):
        ax = self.r(EAX) & 0xffff
        if ax == 0x4f03: self.lo(EBX, self.mode)
        if ax >> 8 == 0x0f: self.lo(EAX, 0x5000 | self.mode & 255); self.lo(EBX, 0); return
        if ax == 0x1012:
            n = self.r(EBX) & 255; self.pal[3 * n:3 * n + 3 * (self.r(ECX) & 0xffff)] = self.rd(self.r(EDX), 3 * (self.r(ECX) & 0xffff)); return
        if ax == 0x1017:
            n = self.r(EBX) & 255; self.u.mem_write(self.r(EDX), bytes(self.pal[3 * n:3 * n + 3 * (self.r(ECX) & 0xffff)])); return
        v = self.video(ax, self.r(EBX), self.r(EDX))
        if v is not None: self.lo(EAX, v)
    def picture(self):
        from PIL import Image
        if self.planar:
            w, h = struct.unpack('<2H', self.rd(BASE + 0xf36a6, 4)); start = self.regs.get((0x3d4, 12), 0) << 8 | self.regs.get((0x3d4, 13), 0)
            px = np.roll(np.frombuffer(b''.join(bytes(p[:65536]) for p in self.planes), np.uint8).reshape(4, 65536), -start, 1)[:, :w * h // 4].T.reshape(h, w)
            im = Image.fromarray(px.copy(), 'P'); im.putpalette(bytes((c & 63) * 255 // 63 for c in self.pal)); return im
        self.sync(); w, h = {0x13: (320, 200), 0x101: (640, 480), 0x100: (640, 400), 0x103: (800, 600)}.get(self.mode, (640, 480))
        im = Image.frombytes('P', (w, h), bytes(self.vram[:w * h])); im.putpalette(bytes((c & 63) * 255 // 63 for c in self.pal)); return im

    # --- mouse
    def int33(self):
        ax = self.r(EAX) & 0xffff; cx, dx = self.r(ECX) & 0xffff, self.r(EDX) & 0xffff; x, y, b = self.mouse
        if ax == 0: self.lo(EAX, 0xffff); self.lo(EBX, 2)
        elif ax in (1, 2, 0xf, 0x13, 0x1a, 0x10, 8, 7):
            if ax == 7: self.range[:2] = [cx, dx]
            if ax == 8: self.range[2:] = [cx, dx]
        elif ax == 3: self.lo(EBX, b); self.lo(ECX, x); self.lo(EDX, y)
        elif ax == 4: self.mouse[:2] = [cx, dx]
        elif ax in (5, 6):
            t = self.press if ax == 5 else self.release; i = self.r(EBX) & 1; self.lo(EAX, b); self.lo(EBX, t[i]); t[i] = 0; self.lo(ECX, x); self.lo(EDX, y)
        elif ax == 0xb: self.lo(ECX, 0); self.lo(EDX, 0)
        elif ax in (0xc, 0x14): self.mouse_cb = (cx, self.r(EDX)); self.note('mouse handler', hex(self.r(EDX) - BASE), cx)
        elif ax == 0x1b: self.lo(EBX, 8); self.lo(ECX, 8); self.lo(EDX, 0)
        elif ax == 0x24: self.lo(EBX, 0x820); self.lo(ECX, 0x0400)
        else: self.odd(f'int33 ax={ax:04x}')
    def int16(self):
        ah = self.r(EAX) >> 8 & 255
        self.odd(f'int16 ah={ah:x}')
    def int1a(self): t = self.ms * 182 // 10000; self.lo(ECX, t >> 16); self.lo(EDX, t); self.lo(EAX, 0)

    # --- ports
    def port_in(self, u, port, size, _):
        if port == 0x60: return self.scan
        if port == 0x3da: self.retrace += 1; return (0, 0, 1, 1, 9, 9, 9, 1)[self.retrace >> 1 & 7]
        if port == 0x3c9: v = self.pal[self.dacr % 768]; self.dacr += 1; return v
        if port in (0x21, 0xa1): return self.picm
        if port in (0x20, 0xa0): return self.insvc
        if port == 0x40: self.retrace += 1; return (self.retrace * 37) & 255
        if port == 0x61: self.retrace += 1; return self.retrace & 0x30
        if port == 0x3cc: return 0x63
        if port in (0x3c5, 0x3cf, 0x3d5): return self.regs.get((port - 1, self.idx.get(port - 1, 0)), 0)
        self.odd(f'in {port:03x}'); return 0xff
    def port_out(self, u, port, size, v, _):
        if port in (0x3c4, 0x3ce, 0x3d4):
            self.idx[port] = v & 255
            if size == 2: self.vga_reg(port, v & 255, v >> 8 & 255)
        elif port in (0x3c5, 0x3cf, 0x3d5): self.vga_reg(port - 1, self.idx.get(port - 1, 0), v & 255)
        elif port == 0x3c2: pass
        elif port == 0x3c8: self.dac = (v & 255) * 3
        elif port == 0x3c7: self.dacr = (v & 255) * 3
        elif port == 0x3c9: self.pal[self.dac % 768] = v & 63; self.dac += 1
        elif port in (0x20, 0xa0): pass
        elif port in (0x21, 0xa1): self.picm = v & 255 if port == 0x21 else self.picm
        elif port == 0x43: self.pit_latch = []
        elif port == 0x40:
            self.pit_latch.append(v & 255)
            if len(self.pit_latch) == 2:
                self.pit = (self.pit_latch[0] | self.pit_latch[1] << 8) or 65536; self.pit_latch = []; self.note('timer', round(1193182 / self.pit, 1), 'Hz')
        elif port in (0x61, 0x3c6, 0x42): pass
        else: self.odd(f'out {port:03x}')

    # --- running
    def push(self, v): s = self.r(ESP) - 4; self.w(ESP, s); self.u.mem_write(s, struct.pack('<I', v & 0xffffffff))
    def enter(self, sel, off):
        self.push(self.r(FL)); self.push(self.r(CS)); self.push(self.r(EIP)); self.w(FL, self.r(FL) & ~0x200); self.w(EIP, off)
    def deliver(self):
        """Give one waiting interrupt to the game, if it accepts them now."""
        if not self.r(FL) & 0x200 or not self.irqs: return
        n = self.irqs.popleft()
        if n == 'mouse':
            ev, x, y, b = self.mouse_events.popleft()
            if self.mouse_cb and ev & self.mouse_cb:
                proc, regs = self.callback; R = [0] * 17; R[4], R[5], R[6], R[7] = b, y, x, ev & self.mouse_cb
                self.u.mem_write(regs, struct.pack('<8I9H', *R))
                # The DOS extender keeps the interrupted program's registers safe around this call.
                self.saved.append([(q, self.r(q)) for q in (EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP, EIP, FL, DS, ES, FS, GS, SS)])
                self.enter(CODE_SEL, proc); self.u.mem_write(self.r(ESP), struct.pack('<I', IDLE + 16)); self.w(ESI, 0x7800); self.w(EDI, regs)
            return
        if n == 9: self.scan = self.keys.popleft()
        s, o = self.vec.get(n, (0, 0))
        if o > BASE: self.enter(s, o)
    SLICE = 40000
    def run(self, ms):
        """Advance the game's clock. Speed: SLICE instructions per timer tick of the game."""
        end = self.ms + ms
        while self.ms < end:
            self.period += self.pit / 1193.182
            while self.period >= 1: self.period -= 1; self.ms += 1
            if 8 not in self.irqs: self.irqs.append(8)
            for _ in range(4):
                self.deliver()
                try: self.u.emu_start(self.r(EIP), 0, count=self.SLICE // 4)
                except UcError as e: raise Exit(f'{e} at {self.r(EIP) - BASE:#x} esp={self.r(ESP):x}')
                if self.failure: raise self.failure
                if self.restore:
                    self.restore = False
                    for q, v in self.saved.pop(): self.u.reg_write(q, v)
                if self.r(EIP) < 0x1000: raise Exit('ran into address 0; stack: ' + ' '.join(hex(v - BASE) for v in struct.unpack('<24I', self.rd(self.r(ESP), 96)) if v - BASE in range(0x10000, 0xb5b4d)))
    def key(self, code, hold=60):
        self.keys.append(code); self.irqs.append(9); self.run(hold); self.keys.append(code | 0x80); self.irqs.append(9); self.run(hold)
    def mouse_to(self, x, y, b=None):
        ev = 1 if [x, y] != self.mouse[:2] else 0; old = self.mouse[2]; b = old if b is None else b
        for i in (0, 1):
            if (b ^ old) >> i & 1:
                down = b >> i & 1; ev |= (2 if down else 4) << 2 * i; (self.press if down else self.release)[i] += 1
        self.mouse = [x, y, b]
        if ev: self.mouse_events.append((ev, x, y, b)); self.irqs.append('mouse')
    def click(self, x, y, button=1, hold=80):
        self.mouse_to(x, y); self.run(60); self.mouse_to(x, y, button); self.run(hold); self.mouse_to(x, y, 0); self.run(60)
    def do(self, line):
        c, *a = line.split()
        if c == 'wait': self.run(int(a[0]))
        elif c == 'shot': self.picture().save(os.path.join(self.out, a[0] + '.png')); self.note('shot', a[0])
        elif c == 'move': self.mouse_to(int(a[0]), int(a[1])); self.run(60)
        elif c == 'click': self.click(int(a[0]), int(a[1]))
        elif c == 'rclick': self.click(int(a[0]), int(a[1]), 2)
        elif c == 'key': self.key(int(a[0], 0))
        elif c == 'log': self.note(' '.join(a))
        else: raise SystemExit('bad step ' + line)


if __name__ == '__main__':
    vm = VM(*sys.argv[1:5], args=' C:\\SL\\', verbose=True); vm.w(EIP, vm.entry); t = time.time()
    try:
        for line in open(sys.argv[5]):
            if line.strip() and line[0] != '#': vm.do(line)
    except Exit as e: print('STOPPED:', e); vm.picture().save(os.path.join(vm.out, 'stopped.png'))
    print(f'{vm.ms} ms of game time in {time.time() - t:.1f} s; eip {vm.r(EIP) - BASE:#x}'); print(vm.unknown.most_common(20))
