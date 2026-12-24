// Runs one instruction at a time on given states; see tools/cpu_check.py. With a number: makes so many random programs and runs each by step() and by blocks.h, which have to do the same.
#include "cpu.h"
struct T : Cpu {
	using Cpu::Cpu; int trap = -1;
	void interrupt(int n) override { trap = n; }
	u32 port_in(u16, int) override { return 0; } void port_out(u16, u32, int) override {}
	u8 vga_read(u32 o) override { return mem[VGA + o]; } void vga_write(u32 o, u8 v) override { mem[VGA + o] = v; }
};
static int blocks(int count) {
	static constexpr u32 SIZE = 0x140000, CODE = 0x110000, DATA = 0x120000, N = 0x10000; u64 x = 88172645463325252ull; auto R = [&](u32 k) { x ^= x << 13; x ^= x >> 7; x ^= x << 17; return (u32)(x >> 20) % k; };
	T a(SIZE), b(SIZE), one(SIZE); b.code(CODE, CODE + 0x1000); State fresh; a.state(fresh); int bad = 0, wild = 0; u64 done = 0; std::vector<u8> code, data(N);
	auto start = [&](T &c, const std::vector<u8> &p, const u32 *r, u32 flags) { State s(fresh.data); c.state(s); c.trap = -1; memcpy(c.r, r, 32); c.eip = CODE; c.set_flags(flags); memcpy(&c.mem[CODE], p.data(), p.size()); memcpy(&c.mem[DATA], data.data(), N); };
	for (int k = 0; k < count; k++) {
		for (auto &v : data) v = (u8)R(256); code.clear(); std::vector<size_t> starts; struct Jump { size_t at; int size; }; std::vector<Jump> jumps;
		auto add = [&](u32 v, int size) { for (int i = 0; i < size; i++) code.push_back((u8)(v >> 8 * i)); }; auto place = [&](int reg) { starts.push_back(code.size()); add(0xb8 + reg, 1); add(DATA + 0x2000 + R(0xc000), 4); };
		while (code.size() < 300) {
			static const u8 TWO[] = { 0xa3, 0xa4, 0xa5, 0xab, 0xac, 0xad, 0xaf, 0xb3, 0xb6, 0xb7, 0xba, 0xbb, 0xbc, 0xbd, 0xbe, 0xbf, 0xc0, 0xc1 }; const u32 op = R(256), two = op == 0x0f ? R(2) ? 0x80 + R(32) : TWO[R(sizeof TWO)] : 0;
			if ((two & 0xf0) == 0x80 || (op & 0xf0) == 0x70 || op == 0xeb || (op & 0xfc) == 0xe0) { starts.push_back(code.size()); add(op, 1); if (two) add(two, 1); jumps.push_back({ code.size(), two ? 4 : 1 }); add(0, two ? 4 : 1); continue; }
			if ((op & 0xe7) == 0x26 || (op & 0xfc) == 0x64 || (op & 0xfc) == 0xf0 || (op & 0xe6) == 0x06 || op == 0x17 || op == 0x8c || op == 0x8e || op == 0x9a || op == 0x9d || op == 0xf4 || (op & 0xf4) == 0xe4 || (op >= 0xc2 && op < 0xd0 && (op & 0xfe) != 0xc6)) continue; // jumps, prefixes, segments, interrupts, ports
			std::vector<u8> i; if (!R(6)) i.push_back(0x66); const bool string = op >= 0xa4 && op < 0xb0 && (op & 0xfe) != 0xa8; if (string && R(2)) i.push_back((u8)(0xf2 + R(2))); i.push_back((u8)op); if (two) i.push_back((u8)two);
			const u32 reg = R(8) << 3, rm = R(8), kind = op == 0x8d ? 1 + R(2) : R(3); auto more = [&](u32 v, int n) { for (int k = 0; k < n; k++) i.push_back((u8)(v >> 8 * k)); }; int base = -1;
			if ((op & 0xfc) == 0xa0) more(DATA + R(N - 8), 4); else if (!kind) more(0xc0 | reg | rm, 1); else if (kind == 1) more(reg | 5, 1), more(DATA + R(N - 8), 4); else base = rm, more(0x40 | reg | rm, 1), more(rm == 4 ? R(2) ? 0x24 : 0x0c | R(4) << 6 : R(256), 1), more(R(256), 1);
			for (int n = 0; n < 8; n++) i.push_back(R(2) ? (u8)R(256) : R(2) ? 0 : 0xff);
			u32 r[8]; for (u32 &v : r) v = DATA + 0x8000; r[ECX] = 3; r[EDX] = 0; start(one, i, r, 0x202); try { one.run(1); } catch (Fault &) { continue; } if (one.trap >= 0 || one.eip <= CODE || one.eip > CODE + 15) continue; i.resize(one.eip - CODE); // how long it is
			if (base >= 0) place(base); if (string) { place(ESI); place(EDI); starts.push_back(code.size()); add(0xb9, 1); add(R(9), 4); } if ((op & 0xf0) == 0x50 || (op & 0xfe) == 0x60 || op == 0x68 || op == 0x6a || op == 0x9c || op == 0xff) if (base != ESP) place(ESP);
			starts.push_back(code.size()); code.insert(code.end(), i.begin(), i.end());
		}
		for (auto &j : jumps) { std::vector<size_t> to; for (size_t s : starts) if (s >= j.at + j.size && s < j.at + 100) to.push_back(s); const u32 by = to.empty() ? 0 : (u32)(to[R((u32)std::min<size_t>(to.size(), 6))] - j.at - j.size); memcpy(&code[j.at], &by, j.size); }
		u32 r[8]; for (u32 &v : r) v = R(2) ? DATA + 0x2000 + R(0xc000) : R(2) ? R(64) : (u32)(x >> 9); r[ESP] = DATA + 0x8000; const u32 flags = 0x202 | (R(4096) & 0x8d5), steps = 1 + R(90);
		for (T *c : { &a, &b, &b }) { start(*c, code, r, flags); try { c->run(steps); } catch (Fault &) { c->trap = -2; } } // the second time the blocks are known
		if (a.trap == -2) { wild++; bad += b.trap != -2; continue; } done += steps;
		if (memcmp(a.r, b.r, 32) || a.eip != b.eip || a.flags() != b.flags() || a.trap != b.trap || memcmp(&a.mem[CODE], &b.mem[CODE], SIZE - CODE)) if (++bad < 6) {
			printf("different: program %d, %u instructions, traps %d %d, eip %x %x, flags %x %x, code", k, steps, a.trap, b.trap, a.eip, b.eip, a.flags(), b.flags()); for (u8 c : code) printf(" %02x", c); for (int i = 0; i < 8; i++) if (a.r[i] != b.r[i]) printf(" r%d %x %x", i, a.r[i], b.r[i]); puts("");
		}
	}
	printf("%d random programs, %d of them with a wild address, %llu instructions; different: %d\n", count, wild, (unsigned long long)done, bad); return bad != 0;
}
int main(int n, char **v) {
	if (n > 1) return blocks(atoi(v[1]));
	T c(0x20000); struct In { u32 r[8], flags; u8 code[16]; u8 data[256]; } in; struct Out { u32 r[8], eip, flags; int trap; u8 data[256]; } out;
	while (fread(&in, sizeof in, 1, stdin) == 1) {
		std::fill(c.mem.begin(), c.mem.begin() + 0x20000, 0);
		memcpy(c.r, in.r, 32); int steps = in.flags >> 24 ? in.flags >> 24 : 1; c.set_flags(in.flags & 0xffffff); c.eip = 0x8000; memcpy(&c.mem[0x8000], in.code, 16); memcpy(&c.mem[0x9000], in.data, 256); c.trap = -1;
		try { c.run(steps); } catch (Fault &) { c.trap = -2; }
		memcpy(out.r, c.r, 32); out.eip = c.eip; out.flags = c.flags(); out.trap = c.trap; memcpy(out.data, &c.mem[0x9000], 256); fwrite(&out, sizeof out, 1, stdout);
	}
}
