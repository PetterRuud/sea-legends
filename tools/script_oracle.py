"""Run scripts through the ORIGINAL interpreter (emulated) and record what it does.

usage: uv run --with unicorn tools/script_oracle.py work/sl.elf <out.json> <script or folder>...
       uv run --with unicorn tools/script_oracle.py work/sl.elf <out.json> --fuzz <count>

The output lists, per script, every builtin call, label and text in order. Compare with
the Godot port: godot --headless --path game -s tests/scripts.gd -- <out.json>
Builtins are not run; each returns a made-up number, see made_up() (same rule in the test).
Output contains original script text: keep it in work/."""
import re, sys, os, json, struct, random, csv
from unicorn import *
from unicorn.x86_const import *

ALLOC, ALLOC2, FREE, FATAL, SPRINTF = 0x6b180, 0x80e18, 0x80e20, 0x7ff00, 0x8c623
INIT, RUN, FORMAT, SET_INT, SET_TEXT, REGISTER = 0x52620, 0x54210, 0x54a10, 0x52960, 0x52ad0, 0x52d20
SET_LABEL_CB, SET_TEXT_CB = 0x52870, 0x52880
STATUS, POSITION, STOP = 0x14e67c, 0x14e680, 0x15013c
STUBS, HEAP, STACK, DONE = 0x300000, 0x400000, 0x2000000, 0x3ff000
LIMIT = 150          # events per script; then the script is stopped
E = (UC_X86_REG_EAX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ECX)

names = [r['name'] for r in csv.DictReader(open(os.path.join(os.path.dirname(__file__), '../symbols/script_builtins.csv')))]
names = list(dict.fromkeys(names))


def made_up(name, count):
    """Mostly small, sometimes negative, so that branches go both ways."""
    return (len(name) * 7 + count * 5) % 6 - 1


class Fatal(Exception): pass


class Machine:
    def __init__(self, elf):
        self.elf = elf; self.ready = None; d = open(elf, 'rb').read()
        self.u = u = Uc(UC_ARCH_X86, UC_MODE_32)
        u.mem_map(0, 0x200000); u.mem_map(STUBS, 0x100000); u.mem_map(HEAP, 0x1000000); u.mem_map(STACK, 0x100000)
        u.mem_write(0x10000, d[0x1000:0x1000 + 0xa5b4d]); u.mem_write(0xc0000, d[0x1000 + 166 * 4096:][:0x1166a0])
        self.fresh = bytes(u.mem_read(0xc0000, 0x1166a0))
        for a in (ALLOC, ALLOC2, FREE, FATAL, SPRINTF): u.hook_add(UC_HOOK_CODE, self.service, begin=a, end=a)
        u.hook_add(UC_HOOK_CODE, self.stub, begin=STUBS, end=STUBS + 0xffff)

    def text(self, a):
        b = bytearray()
        while (c := self.u.mem_read(a, 1)[0]): b.append(c); a += 1
        return bytes(b)

    def reg(self, r): return self.u.reg_read(r)
    def leave(self, value=None, pop=0):
        u = self.u; sp = self.reg(UC_X86_REG_ESP)
        u.reg_write(UC_X86_REG_EIP, struct.unpack('<I', u.mem_read(sp, 4))[0]); u.reg_write(UC_X86_REG_ESP, sp + 4 + pop)
        if value is not None: u.reg_write(UC_X86_REG_EAX, value & 0xffffffff)

    def service(self, u, a, size, _):
        if a == FATAL:
            p = self.reg(UC_X86_REG_EDX); self.fatal = self.text(p).decode('cp866') if p else '?'
            u.emu_stop()
        elif a == FREE: self.leave()
        elif a == SPRINTF:                           # needs the C runtime set up; arguments are on the stack
            to, form, *rest = struct.unpack('<6I', u.mem_read(self.reg(UC_X86_REG_ESP) + 4, 24)); form = self.text(form)
            kinds = re.findall(rb'%(.)', form); assert set(kinds) <= {b's', b'd'}, form
            out = form % tuple(self.text(v) if k == b's' else v - (v >> 31 << 32) for k, v in zip(kinds, rest))
            u.mem_write(to, out + b'\0'); self.leave(len(out))
        else:
            n = self.reg(UC_X86_REG_EAX); self.top = (self.top + 15) & ~15; r = self.top; self.top += n
            u.mem_write(r, b'\xcc' * n); self.leave(r)

    def event(self, e):
        self.events.append(e)
        if len(self.events) >= LIMIT: self.u.emu_stop()

    def stub(self, u, a, size, _):
        i = (a - STUBS) // 16
        if a == STUBS + 0xf005:                      # after the text formatter
            r = self.reg(UC_X86_REG_EAX)
            self.event(['text', self.text(r).hex() if r else None]); return
        if a == STUBS + 0xe000:
            self.event(['label', self.text(self.reg(UC_X86_REG_EAX)).decode('latin1')]); self.leave(); return
        if a >= STUBS + 0xe000: return
        sp = self.reg(UC_X86_REG_ESP); ret = struct.unpack('<I', u.mem_read(sp, 4))[0]
        extra = {0x539fa: 1, 0x53a20: 2}.get(ret, 0)
        n = 4 + extra if extra else struct.unpack('<H', u.mem_read(sp + 4 + 0x44, 2))[0]
        args = [self.reg(r) for r in E][:n]
        stack = struct.unpack('<2I', u.mem_read(sp + 4, 8))[:extra]
        out = []
        for v in args + list(stack):
            if HEAP <= v < self.top: out.append(self.text(v).hex())
            else: out.append(v - (v >> 31 << 32))
        self.event(['call', names[i], out])
        self.calls += 1
        self.leave(made_up(names[i], self.calls), 4 * extra)

    def call(self, f, *args):
        u = self.u; u.reg_write(UC_X86_REG_ESP, STACK + 0xff000)
        u.mem_write(STACK + 0xff000, struct.pack('<I', DONE))
        for r, v in zip(E, args): u.reg_write(r, v & 0xffffffff)
        u.emu_start(f, DONE, timeout=2_000_000)
        if self.fatal: raise Fatal(self.fatal)
        return self.reg(UC_X86_REG_EAX)

    def put(self, b):
        self.top = (self.top + 15) & ~15; r = self.top; self.top += len(b) + 1
        self.u.mem_write(r, b + b'\0'); return r

    def run(self, script, numbers, texts):
        u = self.u; self.fatal = None; self.calls = 0; self.events = []
        if not self.ready:                           # set up once, then restore from a copy
            u.mem_write(0xc0000, self.fresh); self.top = HEAP
            # text callback: call FORMAT; nop; ret
            u.mem_write(STUBS + 0xf000, b'\xe8' + struct.pack('<i', FORMAT - (STUBS + 0xf005)) + b'\x90\xc3')
            self.call(INIT, 1)
            for i, n in enumerate(names): self.call(REGISTER, self.put(n.encode()), STUBS + i * 16)
            self.ready = (bytes(u.mem_read(0xc0000, len(self.fresh))), bytes(u.mem_read(HEAP, self.top - HEAP)), self.top)
        data, heap, self.top = self.ready
        u.mem_write(0xc0000, data); u.mem_write(HEAP, heap)
        for k, v in numbers.items(): self.call(SET_INT, self.put(k.encode()), v)
        for k, v in texts.items(): self.call(SET_TEXT, self.put(k.encode()), self.put(v.encode()))
        self.call(SET_LABEL_CB, STUBS + 0xe000); self.call(SET_TEXT_CB, STUBS + 0xf000)
        events = self.events; s = self.put(script); status = None; position = None
        try:
            self.call(RUN, s)
            if len(self.events) < LIMIT:
                if self.reg(UC_X86_REG_EIP) != DONE: status = 'hang'
                else:
                    status = struct.unpack('<h', u.mem_read(STATUS, 2))[0]
                    if status: position = struct.unpack('<I', u.mem_read(POSITION, 4))[0] - s
        except Fatal as e: status = 'fatal'; position = str(e)
        except UcError as e: status = 'crash'; position = '%x' % self.reg(UC_X86_REG_EIP); self.__init__(self.elf)
        return dict(events=events[:LIMIT], status=status, position=position)


def fuzz(r):
    """Small random scripts, mostly valid, sprinkled with odd spellings and mistakes."""
    v = ['a', 'B', 'long_name_1', 'x', 'nobody', 'x[1]', 'x[ a ]', 'arr[a+1]']
    ws = lambda: r.choice(['', '', ' ', '  ', '\t', '\r\n', ' // note "q" end\r\n', ' ; note\r\n'])
    def ex(d=0):
        c = r.random()
        if d > 3 or c < .3: return r.choice([str(r.choice([0, 1, 2, 3, 7, 10, 100, 65536, 2147483647, 4294967297]))] + v)
        if c < .36: return ex(d + 1) + ws() + '/' + ws() + r.choice(['2', '3', '-7', '0'] if r.random() < .1 else ['2', '3', '10'])
        if c < .75: return ex(d + 1) + ws() + r.choice('+ - * < <= == != >= > & && | ||'.split() + (['=', '!', '%'] if r.random() < .03 else [])) + ws() + ex(d + 1)
        if c < .88: return '(' + ws() + ex(d + 1) + ws() + ')'
        if c < .94: return '-' + ws() + r.choice(['5', 'a', 'x[1]', '(a + 2)', '(' + ex(d + 1) + ')'])
        return call(d + 1)
    def call(d=0):
        n = r.choice(['random', 'get_food_day', 'TRADE', 'Night', 'show_letter'] + (['nofunc', 'a'] if r.random() < .03 else []))
        a = [r.choice([ex(d + 1), ex(d + 1), '"some  text"', '""', 'txt']) for _ in range(r.choice([0, 1, 1, 2, 3, 4, 5, 6] + ([7] if r.random() < .1 else [])))]
        return n + ws() + '(' + ws() + (ws() + ',' + ws()).join(a) + ws() + ')'
    def st(d=0):
        c = r.random()
        if c < .25: return call()
        # The original assigns name[i] = other[j] to the wrong variable (shared name buffer).
        # No shipped script does this, and the port does not copy it, so it is left out.
        if c < .32: return r.choice(['x[1]', 'arr[a]', 'x [ 2 ]']) + ws() + '=' + ws() + r.choice(['5', 'a + B', '(a - 7) * 2'])
        if c < .5: return r.choice(v[:4] + (['txt', 'random'] if r.random() < .03 else [])) + ws() + '=' + ws() + ex()
        if c < .65 and d < 3: return r.choice(['IF', 'if', 'If']) + ' ' + ex() + ' ' + ''.join(st(d + 1) + '\r\n' for _ in range(r.randint(0, 4))) + r.choice(['END', 'end'] + ([''] if r.random() < .05 else []))
        if c < .75: return r.choice(['L1', 'l2', 'L_3', 'l1']) + ws() + ':'
        if c < .85: return r.choice(['GOTO', 'UPTO', 'DOWNTO', 'goto']) + ' ' + r.choice(['L1', 'L2', 'l_3'])
        return '"' + ''.join(r.choice(['Hello ', ' there', '\r\n  ', '\xfea ', '\xfea\xfe', '\xfetxt', '\xfetxt,', '\xfea + 1 \xfe', '// c\r\n', ';', 'IF ', 'L1:']) for _ in range(r.randint(0, 6))) + '"'
    s = ''.join(ws() + st() + r.choice(['\r\n', ' ', '\r\n\r\n']) for _ in range(r.randint(1, 14)))
    if r.random() < .1: i = r.randrange(len(s)); s = s[:i] + s[i + r.randint(1, 3):]
    return s.encode('latin1') + r.choice([b'', b'\x1a', b'\x1a junk'])


if __name__ == '__main__':
    m = Machine(sys.argv[1]); scripts = []
    if sys.argv[3] == '--fuzz':
        r = random.Random(1995); scripts = [(f'fuzz{i}', fuzz(r)) for i in range(int(sys.argv[4]))]
    else:
        for p in sys.argv[3:]:
            files = sorted(os.path.join(p, f) for f in os.listdir(p)) if os.path.isdir(p) else [p]
            scripts += [('/'.join(f.split('/')[-2:]), open(f, 'rb').read()) for f in files]
    out = []
    for n, s in scripts:
        for numbers in ({'a': 1, 'B': -3}, {'a': 2, 'B': 5, 'x1': 9}):
            texts = {'txt': 'Some Name'}
            out.append(dict(name=n, script=s.hex(), numbers=numbers, texts=texts, **m.run(s, numbers, texts)))
    json.dump(dict(names=names, limit=LIMIT, runs=out), open(sys.argv[2], 'w'))
    import collections
    print(collections.Counter(o['position'] for o in out if isinstance(o['position'], str)))
    print(len(out), 'runs', collections.Counter(str(o['status']) for o in out), sum(len(o['events']) for o in out), 'events')
