"""Compare native/cpu.h with Unicorn, one random instruction at a time.
usage: uv run --with unicorn --with capstone tools/cpu_check.py <cpu_test binary> [count]
(clang++ -std=c++17 -O2 -o work/cpu_test native/cpu_test.cpp)"""
import sys, random, struct, subprocess, collections
from unicorn import *; from unicorn.x86_const import *
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
R = random.Random(7); N = int(sys.argv[2]) if len(sys.argv) > 2 else 200000
REGS = [UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ESP, UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_EDI]
ONE = [o for o in range(256) if o not in (0x0f, 0x26, 0x2e, 0x36, 0x3e, 0x64, 0x65, 0x66, 0x67, 0xf0, 0xf2, 0xf3, 0x06, 0x07, 0x0e, 0x16, 0x17, 0x1e, 0x1f, 0x27, 0x2f, 0x37, 0x3f, 0x62, 0x63,
    0x6c, 0x6d, 0x6e, 0x6f, 0x8c, 0x8e, 0x9a, 0x9b, 0x9c, 0x9d, 0xc4, 0xc5, 0xc8, 0xca, 0xcb, 0xcc, 0xcd, 0xce, 0xcf, 0xd6, 0xe4, 0xe5, 0xe6, 0xe7, 0xea, 0xec, 0xed, 0xee, 0xef, 0xf1, 0xf4, 0xfa, 0xfb)]
TWO = list(range(0x80, 0xa0)) + [0xa3, 0xa4, 0xa5, 0xab, 0xac, 0xad, 0xaf, 0xb3, 0xb6, 0xb7, 0xba, 0xbb, 0xbc, 0xbd, 0xbe, 0xbf, 0xc0, 0xc1] + list(range(0xc8, 0xd0))
CF, PF, AF, ZF, SF, OF = 1, 4, 0x10, 0x40, 0x80, 0x800
val = lambda: R.choice([R.getrandbits(32), R.getrandbits(8), R.getrandbits(4), 0, 1, 0xffffffff, 0x80000000, 0x7fffffff, 0x8000, 0xffff, 0x7f, 0x80])
def case():
    two = R.random() < .25; op = R.choice(TWO if two else ONE)
    code = bytes([0x66] if R.random() < .2 else []) + (bytes([R.choice([0xf3, 0xf2])]) if op in (0xa4, 0xa5, 0xa6, 0xa7, 0xaa, 0xab, 0xac, 0xad, 0xae, 0xaf) and not two and R.random() < .6 else b'')
    regs = [val() for _ in range(8)]
    for i in (3, 4, 5, 6, 7): regs[i] = 0x9080 + R.randrange(-32, 32)
    string = not two and op in (0xa4, 0xa5, 0xa6, 0xa7, 0xaa, 0xab, 0xac, 0xad, 0xae, 0xaf)
    if string: regs[1] = R.randrange(0, 8)
    m = R.choice([0xc0 | R.getrandbits(6), 0x40 | R.getrandbits(3) << 3 | R.choice([3, 5, 6, 7]), R.getrandbits(3) << 3 | R.choice([3, 6, 7]), 0x44 | R.getrandbits(3) << 3])
    sib = R.choice([0x24, 0x64, 0x3b])
    if m >> 6 != 3 and m & 7 == 4 and sib == 0x3b: regs[3] = R.randrange(16)
    tail = bytes([m]) + (bytes([sib]) if m >> 6 != 3 and m & 7 == 4 else b'') + bytes([R.randrange(0, 32)]) + bytes(R.getrandbits(8) for _ in range(10))
    data = b''.join(struct.pack('<d', R.choice([R.uniform(-1e4, 1e4), 1.0, -0.5, 3e9, 0.0])) if R.random() < .5 else R.randbytes(8) for _ in range(32))
    return regs, 0x202 | (R.getrandbits(12) & 0x8d5), ((code + (b'\x0f' if two else b'') + bytes([op]) + tail)[:16]).ljust(16, b'\x90'), data, op | (0xf00 if two else 0)
def undefined(op, ins, n):
    m = ins.mnemonic.split()[-1]
    if m in ('mul', 'imul'): return SF | ZF | AF | PF
    if m in ('div', 'idiv'): return 0xfff
    if m in ('shl', 'sal', 'shr', 'sar', 'shld', 'shrd'): return AF | (0 if n == 1 else OF) | (CF if n >= 8 else 0) | (0xfff if m in ('shld', 'shrd') and n >= 16 else 0)
    if m in ('rol', 'ror', 'rcl', 'rcr'): return AF | (0 if n == 1 else OF)
    if m in ('and', 'or', 'xor', 'test'): return AF
    if m in ('bsf', 'bsr'): return 0xfff & ~ZF
    if m in ('bt', 'bts', 'btr', 'btc'): return OF | SF | AF | PF
    if m in ('aam', 'aad'): return OF | AF | CF
    return 0
cs = Cs(CS_ARCH_X86, CS_MODE_32); cases = []; seen = collections.Counter()
while len(cases) < N:
    c = case(); ins = next(cs.disasm(c[2], 0x8000, 1), None)
    if ins and not ins.mnemonic.startswith(('f', 'xbegin', 'xabort', 'lcall', 'ljmp', 'salc', 'bswap')) and not (ins.mnemonic in ('call', 'jmp') and (c[4] == 0xff and c[2][1 + (c[2][0] == 0x66)] >> 3 & 7 in (3, 5) or c[2][0] == 0x66)): cases.append((*c, ins))
# x87 has registers of its own, so it is checked by programs: load, operate, store.
inp = b''.join(struct.pack('<9I', *c[0], c[1]) + c[2] + c[3] for c in cases)
out = subprocess.run([sys.argv[1]], input=inp, capture_output=True).stdout; S = 11 * 4 + 256; assert len(out) == S * N
u = Uc(UC_ARCH_X86, UC_MODE_32); u.mem_map(0, 0x20000); bad = collections.Counter(); traps = [None]; skipped = 0
def onint(uc, n, _): traps[0] = n; uc.emu_stop()
u.hook_add(UC_HOOK_INTR, onint); EXTRA = [UC_X86_REG_EIP, UC_X86_REG_EFLAGS]
for k, (regs, fl, code, data, op, ins) in enumerate(cases):
    o = out[S * k:S * (k + 1)]; got = struct.unpack('<8IIIi', o[:44])
    for r, v in zip(REGS, regs): u.reg_write(r, v)
    u.reg_write(UC_X86_REG_EFLAGS, fl); u.mem_write(0x8000, code); u.ctl_remove_cache(0x8000, 0x8010); u.mem_write(0x9000, data); u.mem_write(0x9100, bytes(0x6f00)); u.mem_write(0, bytes(0x8000)); u.mem_write(0x8010, bytes(0xff0)); u.mem_write(0x10000, bytes(0x10000)); traps[0] = None
    try: u.emu_start(0x8000, 0x8000 + ins.size if ins.mnemonic.startswith('rep') else 0x7ff0, count=0 if ins.mnemonic.startswith('rep') else 1)
    except UcError as e:
        # Unicorn raises for division errors and for wild addresses.
        if (e.errno == UC_ERR_EXCEPTION) != (got[10] == 0): bad[ins.mnemonic + ' trap'] += 1
        u = Uc(UC_ARCH_X86, UC_MODE_32); u.mem_map(0, 0x20000); u.hook_add(UC_HOOK_INTR, onint); skipped += 1; continue
    if got[10] == 0 and traps[0] == 0: skipped += 1; continue
    want = [u.reg_read(r) for r in REGS] + [u.reg_read(x) for x in EXTRA]; n = code[ins.size - 1] & 31 if code[0] & 0xf0 == 0xc0 or op in (0xc0, 0xc1, 0xfa4, 0xfac) else 1 if op in (0xd0, 0xd1) else regs[1] & 31
    mask = 0x8d5 & ~undefined(op, ins, n)
    if n == 0 and op & 0xfff in (0xd2, 0xd3, 0xc0, 0xc1, 0xfa4, 0xfa5, 0xfac, 0xfad): mask = 0x8d5
    wr, gr = list(want[:9]), list(got[:9])
    if ins.mnemonic in ('bsf', 'bsr') and want[9] & ZF: wr = gr
    if ins.mnemonic in ('shld', 'shrd') and '66' == code[:1].hex() and n > 16: continue
    seen[ins.mnemonic] += 1
    if wr != gr or (want[9] ^ got[9]) & mask or bytes(u.mem_read(0x9000, 256)) != o[44:]:
        bad[ins.mnemonic] += 1
        if bad[ins.mnemonic] <= 2: print(f'{code[:ins.size].hex()} {ins.mnemonic} {ins.op_str}: in {[hex(x) for x in regs]} fl {fl:x}\n   original {[hex(x) for x in want]}\n   ours     {[hex(x) for x in got]}')
print(N, 'cases,', len(seen), 'mnemonics,', skipped, 'traps or wild addresses; different:', dict(bad))

# x87: load two or three values, operate, store results and the status word.
RUN = 40000; progs = []; bad = 0
OPS = [bytes([a, b]) for a in (0xd8, 0xdc) for b in (0xc1, 0xc9, 0xe1, 0xe9, 0xf1, 0xf9)] + [bytes([0xde, b]) for b in (0xc1, 0xc9, 0xe1, 0xe9, 0xf1, 0xf9)] + [bytes([a, m << 3 | 6]) for a in (0xd8, 0xdc, 0xda, 0xde) for m in (0, 1, 4, 5, 6, 7)] + [
    b'\xd9\xe0', b'\xd9\xe1', b'\xd9\xfa', b'\xd9\xfc', b'\xd9\xc9', b'\xd9\xfe', b'\xd9\xff', b'\xd9\xf3', b'\xd9\xf1', b'\xd9\xf8', b'\xd9\xfd', b'\xd8\xd1', b'\xd8\xd9', b'\xd8\x16', b'\xdc\x16', b'\xda\x16', b'\xde\x16', b'\xd9\xe4', b'\xd9\xe5']
STORE = [b'\xdd\x1f', b'\xd9\x1f', b'\xdb\x1f', b'\xdf\x1f', b'\xdf\x3f', b'\xdd\x17', b'\xdb\x17', b'\xdb\x3f']
for _ in range(RUN):
    op = R.choice(OPS); v = lambda: R.choice([R.uniform(-1e4, 1e4), R.uniform(-2, 2), 1.0, -0.5, 3e9, 0.0, R.randrange(-99, 99) + .5, float(R.randrange(-500, 500))])
    a, b = v(), v(); m = R.choice([struct.pack('<d', v()), struct.pack('<ff', v(), v()), struct.pack('<ii', R.randrange(-10**6, 10**6), 3)])
    if op in (b'\xd9\xfe', b'\xd9\xff', b'\xd9\xf3', b'\xd9\xf1', b'\xd9\xfd'): a = abs(a % 20) if op != b'\xd9\xf1' else 1.5; b = abs(b % 20) + .01
    if op == b'\xd9\xfa': b = abs(b)
    code = b'\xdd\x03\xdd\x01' + op + b'\x9b\xdf\xe0' + R.choice(STORE); progs.append((code.ljust(16, b'\x90'), struct.pack('<dd', a, b) + m, op))
regs = [0, 0x9008, 0, 0x9000, 0x90c0, 0, 0x9010, 0x9020]
out = subprocess.run([sys.argv[1]], input=b''.join(struct.pack('<9I', *regs, 0x202 | 6 << 24) + c + d.ljust(256, b'\0') for c, d, _ in progs), capture_output=True).stdout; kinds = collections.Counter()
for k, (code, data, op) in enumerate(progs):
    o = out[S * k:S * (k + 1)]; got = struct.unpack('<8IIIi', o[:44]); u = Uc(UC_ARCH_X86, UC_MODE_32); u.mem_map(0, 0x20000)
    for r, v in zip(REGS, regs): u.reg_write(r, v)
    u.mem_write(0x8000, code); u.mem_write(0x9000, data)
    try: u.emu_start(0x8000, 0x7ff0, count=6)
    except UcError as e: print('x87', e, code.hex()); continue
    ax = u.reg_read(UC_X86_REG_EAX); w = bytes(u.mem_read(0x9020, 10)); g = o[44 + 0x20:44 + 0x2a]; st = code[4 + len(op) + 3:][:2]
    same = w == g
    if not same and st in (b'\xdd\x1f', b'\xdd\x17'): x, y = struct.unpack('<d', w[:8])[0], struct.unpack('<d', g[:8])[0]; same = abs(x - y) <= 1e-12 * max(1, abs(x), abs(y)) or x != x and y != y
    if not same and st == b'\xd9\x1f': x, y = struct.unpack('<f', w[:4])[0], struct.unpack('<f', g[:4])[0]; same = abs(x - y) <= 1e-6 * max(1e-3, abs(x)) or x != x and y != y
    if not same and st == b'\xdb\x3f': same = abs(int.from_bytes(w, 'little') - int.from_bytes(g, 'little')) < 1 << 24
    cmp_ = op[0] in (0xd8, 0xdc, 0xda, 0xde) and op[1] in (0xd1, 0xd9, 0x16) or op in (b'\xd9\xe4', b'\xd9\xe5', b'\xd9\xf8')
    if not same or cmp_ and (ax ^ got[0]) & 0x4500:
        kinds[op.hex()] += 1
        if kinds[op.hex()] < 3: print('x87', code.hex(), struct.unpack('<dd', data[:16]), data[16:].hex(), 'original', hex(ax), w.hex(), 'ours', hex(got[0]), g.hex())
print(RUN, 'x87 programs; different:', dict(kinds))
