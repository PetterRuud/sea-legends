// x86 interpreter: what a DOS/4GW program of 1996 needs, and no more.
// Protected mode is 32-bit with flat code, one privilege level, no paging. Real mode is for its sound drivers.
// x87 uses double precision.
// step() does one instruction and is the measure of what is right; blocks.h does the same faster for the code the program spends its time in.
#pragma once
#include "state.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t; using u64 = uint64_t;
using s8 = int8_t; using s16 = int16_t; using s32 = int32_t; using s64 = int64_t;

struct Fault : std::runtime_error { using std::runtime_error::runtime_error; };

enum Reg { EAX, ECX, EDX, EBX, ESP, EBP, ESI, EDI };
enum Seg { ES, CS, SS, DS, FS, GS };

class Cpu;
// An instruction that was decoded, see blocks.h.
struct Op {
	using Run = int (*)(Cpu &, const Op *); Run run; // does it and those after it; returns how many instructions of the block are done
	u32 at, disp, imm, to;                           // its own address; numbers from the code; where a jump goes
	u8 a, b, base, index, scale, n;                  // registers, and which instruction of the block it is, from 1
};
struct Block { u32 at = 0, first = 0, raw = 0, other = 0, epoch = 0; u8 count = 0, size = 0; }; // its address, where its Ops and its bytes are kept, another version of the same code, when it was looked at last; instructions and bytes

class Cpu {
public:
	static constexpr u32 VGA = 0xA0000, VGA_SIZE = 0x10000, ABOVE = VGA + VGA_SIZE, GDT = 0x1000, CLOCK = 0x1a;
	u32 r[8] = {}, eip = 0;
	u16 sel[6] = {};
	u32 base[6] = {};
	bool cf = false, of = false, df = false, intf = true;
	bool real = false; // real mode: 16-bit code, segment * 16
	bool stop = false; // set to leave run() after the current instruction
	u8 *window = nullptr; // when set, video memory is plain memory: 64K at this address
	std::vector<u8> mem;
	u64 executed = 0;

	explicit Cpu(u32 size) : mem(size + 16) , size_(size), room_(size > ABOVE ? size - ABOVE : 0), plain_(ABOVE), plain_n_(room_) {}
	virtual ~Cpu() = default;

	virtual void interrupt(int n) = 0;
	virtual u32 port_in(u16 port, int size) = 0;
	virtual u64 steady(u16) { return 0; } // for how many instructions, this one too, reading the port surely gives the same and does nothing else
	virtual void port_out(u16 port, u32 value, int size) = 0;
	virtual u8 vga_read(u32 offset) = 0;
	virtual void vga_write(u32 offset, u8 value) = 0;

	template <class T> T rd(u32 a) {
		if (a - ABOVE >= room_) return far_rd<T>(a);
		T v; memcpy(&v, &mem[a], sizeof(T)); return v;
	}
	template <class T> void wr(u32 a, T v) {
		if (a - plain_ >= plain_n_) return far_wr<T>(a, v);
		memcpy(&mem[a], &v, sizeof(T));
	}
	u8 *ptr(u32 a, u32 n) { if (a >= size_ || n > size_ - a) bad(a); return &mem[a]; }

	u32 flags() const {
		return (cf ? 1 : 0) | 2 | (parity() ? 4 : 0) | (af_ & 0x10) | (zr_ == 0 ? 0x40 : 0) | (sr_ >> 31 << 7) | (intf ? 0x200 : 0) | (df ? 0x400 : 0) | (of ? 0x800 : 0);
	}
	void set_flags(u32 f) {
		cf = f & 1; pr_ = f & 4 ? 0 : 1; af_ = f & 0x10; zr_ = f & 0x40 ? 0 : 1; sr_ = f & 0x80 ? 0x80000000 : 0;
		intf = f & 0x200; df = f & 0x400; of = f & 0x800;
	}
	void descriptor(u16 s, u32 b, u32 limit, u8 access, u8 fl) {
		u8 d[8] = { (u8)limit, (u8)(limit >> 8), (u8)b, (u8)(b >> 8), (u8)(b >> 16), access, (u8)(limit >> 16 & 15 | fl << 4), (u8)(b >> 24) };
		memcpy(&mem[GDT + s], d, 8);
	}
	u32 selector_base(u16 s) const { const u8 *d = &mem[GDT + (s & 0xfff8)]; return d[2] | d[3] << 8 | d[4] << 16 | (u32)d[7] << 24; }
	void load_seg(int s, u16 v) { sel[s] = v; base[s] = real ? (u32)v << 4 : v & 0xfff8 ? selector_base(v) : 0; look_flat(); }
	u32 stack() const { return base[SS] + (real ? r[ESP] & 0xffff : r[ESP]); }
	void push(u32 v) { r[ESP] -= 4; wr<u32>(stack(), v); }
	void push16(u16 v) { r[ESP] -= 2; wr<u16>(stack(), v); }
	u32 pop() { u32 v = rd<u32>(stack()); r[ESP] += 4; return v; }

	// The code of the program, which blocks.h may keep decoded. Without this every instruction is done by step().
	void code(u32 from, u32 to) { code_ = from; code_n_ = to - from; plain_ = std::max(ABOVE, to); plain_n_ = size_ - plain_; forget(); }
	// Does this many instructions, fewer when `stop` is set. With `rest` it may end in the middle of nothing: when the program goes round and round without any change, the
	// rounds are only counted, and catch_up() brings the registers and the memory to where they belong. Needed before anybody looks at them or changes them.
	void run(u64 count, bool rest = false);
	void catch_up() { if (!round_) return; const u64 n = owed_ % round_, all = executed; round_ = owed_ = 0; run(n); executed = all; }
#ifdef CPU_TRACE
	struct Jump { u32 from, to, esp, eax; } ring_[256] = {}; u32 ring_n_ = 0; // the last jumps, for finding wild ones
	void print_jumps() { for (u32 i = 0; i < 256; i++) { Jump &j = ring_[ring_n_ + i & 255]; printf("%08x -> %08x esp=%08x eax=%08x\n", j.from, j.to, j.esp, j.eax); } for (int i = 0; i < 8; i++) printf("r%d=%08x ", i, r[i]); printf("\n"); }
#endif
	// Register state for saving around calls the DOS extender makes.
	struct Context { u32 r[8], eip, flags; u16 sel[6]; bool real; };
	Context save() const { Context c; memcpy(c.r, r, 32); c.eip = eip; c.flags = flags(); memcpy(c.sel, sel, 12); c.real = real; return c; }
	void restore(const Context &c) { memcpy(r, c.r, 32); eip = c.eip; real = c.real; set_flags(c.flags); for (int i = 0; i < 6; i++) load_seg(i, c.sel[i]); }

	// Between two instructions only.
	void state(State &s) {
		s(r, eip, sel, base, cf, of, df, intf, real, stop, executed, zr_, sr_, pr_, af_, st_, sti_, isint_, top_, fcw_, fsw_); s.memory(mem.data(), mem.size());
	}

	double st_value(int i) const { return st_[(top_ + i) & 7]; }
	int fpu_top() const { return top_; }
	void push_float(double v) { fpush(v); } // for hooks

private:
	friend struct Blocks;
	u32 size_, room_, plain_, plain_n_; // memory from `plain_` on can be written without a second look: it is neither video memory nor code
	u32 zr_ = 1, sr_ = 0, pr_ = 1, af_ = 0; // zero, sign, parity and adjust flags, kept as values
	u32 op_eip_ = 0;
	int seg_ = -1, rep_ = 0;
	bool op16_ = false, addr16_ = false;
	// ModRM
	int mod_ = 0, reg_ = 0, rm_ = 0; u32 ea_ = 0;
	// x87
	double st_[8] = {}; s64 sti_[8] = {}; bool isint_[8] = {}; int top_ = 0; u16 fcw_ = 0x37f, fsw_ = 0;

	[[noreturn]] void bad(u32 a) { char b[80]; snprintf(b, sizeof b, "bad address %08x at %08x", a, op_eip_); throw Fault(b); }
	[[noreturn]] void undefined(int op) {
		char b[120]; int n = snprintf(b, sizeof b, "unknown instruction %02x at %08x:", op, op_eip_);
		for (int i = 0; i < 8; i++) n += snprintf(b + n, sizeof b - n, " %02x", mem[(base[CS] + op_eip_ + i) % size_]);
		throw Fault(b);
	}
	template <class T> __attribute__((noinline)) T far_rd(u32 a) {
		if (a - (VGA - 3) < VGA_SIZE + 3) {
			if (window && a - VGA <= VGA_SIZE - sizeof(T)) { T v; memcpy(&v, window + (a - VGA), sizeof(T)); return v; }
			still_ = false; return vga_rd<T>(a);
		}
		if (a >= size_) bad(a);
		T v; memcpy(&v, &mem[a], sizeof(T)); return v;
	}
	template <class T> __attribute__((noinline)) void far_wr(u32 a, T v) {
		if (a - (VGA - 3) < VGA_SIZE + 3) {
			still_ = false; if (window && a - VGA <= VGA_SIZE - sizeof(T)) { memcpy(window + (a - VGA), &v, sizeof(T)); return; }
			return vga_wr<T>(a, v);
		}
		if (a >= size_) bad(a);
		if (noting_) note(a, sizeof(T));
		memcpy(&mem[a], &v, sizeof(T)); if (a - (code_ - 8) < code_n_ + 8) changed(a, sizeof(T));
	}
	// n bytes of one kind, for copies and fills at once; null when they must be done one by one.
	u8 *span(u32 a, u64 n, bool write) {
		if (a >= (write ? plain_ : ABOVE) && a + n <= size_) return write && noting_ ? nullptr : &mem[a];
		if (!window || a < VGA || a + n > ABOVE) return nullptr; if (write) still_ = false; return window + (a - VGA);
	}

	// --- blocks.h
	u32 code_ = 0, code_n_ = 0, epoch_ = 1, running_ = 0; std::vector<u32> at_; std::vector<Block> blocks_; std::vector<Op> ops_; std::vector<u8> raw_; bool flat_ = false;
	void look_flat() { flat_ = !real && !(base[ES] | base[CS] | base[SS] | base[DS]); }
	void changed(u32 a, u32 n); u64 poll(u64 count);
	void forget() { at_.assign(code_n_, 0); blocks_.assign(1, {}); ops_.clear(); raw_.clear(); running_ = 0; }
	// Flags of the last operation that was done fast: only what it was and its numbers. Everything outside of blocks.h finds them settled.
	enum Later { SETTLED, ADD, SUB, LOGIC, INC, DEC }; u32 fa_ = 0, fb_ = 0; u8 fk_ = 0; // the kind times 4, and 0 to 2 for the size
	void settle() { if (fk_) { const int k = fk_; fk_ = 0; if ((k & 3) == 2) settle_as<u32>(k >> 2); else if (k & 1) settle_as<u16>(k >> 2); else settle_as<u8>(k >> 2); } }
	template <class T> void settle_as(int k) { const T a = (T)fa_, b = (T)fb_; if (k == ADD) add<T>(a, b); else if (k == SUB) sub<T>(a, b); else if (k == LOGIC) logic<T>(a); else if (k == INC) inc<T>(a); else dec<T>(a); }

	// --- waiting: what a round of the program changed, to see whether it changed anything
	struct Note { u32 a, n; u8 was[8], now[8]; }; std::vector<Note> notes_; bool noting_ = false, still_ = true; u64 round_ = 0, owed_ = 0; // how long a round is while the program waits, and how much of it was only counted
	void note(u32 a, u32 n) { if (a < 0x100000 || notes_.size() >= 2000) { still_ = false; return; } Note k; k.a = a; k.n = n; memcpy(k.was, &mem[a], n); notes_.push_back(k); }
	void noting(bool on) { noting_ = on; plain_n_ = on ? 0 : size_ - plain_; if (on) notes_.clear(), still_ = true; }
	bool as_before() {
		for (auto &k : notes_) memcpy(k.now, &mem[k.a], k.n); for (size_t i = notes_.size(); i--;) memcpy(&mem[notes_[i].a], notes_[i].was, notes_[i].n);
		bool same = true; for (auto &k : notes_) same = same && !memcmp(&mem[k.a], k.now, k.n);
		for (auto &k : notes_) memcpy(&mem[k.a], k.now, k.n); return same;
	}
	std::vector<u8> registers() { settle(); State s; s(r, eip, sel, base, cf, of, df, intf, real, zr_, sr_, pr_, af_, st_, sti_, isint_, top_, fcw_, fsw_); return std::move(s.data); }

	template <class T> T vga_rd(u32 a) {
		if (a < VGA && a + sizeof(T) <= VGA) { T v; memcpy(&v, &mem[a], sizeof(T)); return v; }
		u8 b[sizeof(T)]; for (u32 i = 0; i < sizeof(T); i++) b[i] = a + i - VGA < VGA_SIZE ? vga_read(a + i - VGA) : mem[a + i];
		T v; memcpy(&v, b, sizeof(T)); return v;
	}
	template <class T> void vga_wr(u32 a, T v) {
		if (a < VGA && a + sizeof(T) <= VGA) { memcpy(&mem[a], &v, sizeof(T)); return; }
		u8 b[sizeof(T)]; memcpy(b, &v, sizeof(T));
		for (u32 i = 0; i < sizeof(T); i++) if (a + i - VGA < VGA_SIZE) vga_write(a + i - VGA, b[i]); else mem[a + i] = b[i];
	}

	bool parity() const { u8 v = (u8)pr_; v ^= v >> 4; v ^= v >> 2; v ^= v >> 1; return !(v & 1); }
	template <class T> static constexpr int BITS = sizeof(T) * 8;
	template <class T> static u32 sx(T v) { return (u32)(s32)(std::make_signed_t<T>)v; }
	template <class T> void szp(T v) { zr_ = v; sr_ = sx(v); pr_ = v; }

	template <class T> T fetch() { u32 a = base[CS] + eip; if (a >= size_) bad(a); T v; memcpy(&v, &mem[a], sizeof(T)); eip += sizeof(T); return v; }

	template <class T> T get(int i) const {
		if constexpr (sizeof(T) == 1) return (T)(r[i & 3] >> (i & 4 ? 8 : 0));
		else return (T)r[i];
	}
	template <class T> void set(int i, T v) {
		if constexpr (sizeof(T) == 1) { int s = i & 4 ? 8 : 0; r[i & 3] = r[i & 3] & ~(0xffu << s) | (u32)v << s; }
		else if constexpr (sizeof(T) == 2) r[i] = r[i] & 0xffff0000 | v;
		else r[i] = v;
	}
	void modrm() {
		u8 b = fetch<u8>(); mod_ = b >> 6; reg_ = b >> 3 & 7; rm_ = b & 7;
		if (mod_ == 3) return;
		int s = DS; u32 a;
		if (addr16_) {
			static const int B[8] = { EBX, EBX, EBP, EBP, -1, -1, EBP, EBX }, X[8] = { ESI, EDI, ESI, EDI, ESI, EDI, -1, -1 };
			if (mod_ == 0 && rm_ == 6) a = fetch<u16>();
			else {
				a = (B[rm_] >= 0 ? r[B[rm_]] : 0) + (X[rm_] >= 0 ? r[X[rm_]] : 0); if (B[rm_] == EBP) s = SS;
				if (mod_ == 1) a += sx(fetch<u8>()); else if (mod_ == 2) a += fetch<u16>();
			}
			a &= 0xffff;
		} else {
			int b0 = rm_; a = 0;
			if (rm_ == 4) {
				u8 sib = fetch<u8>(); b0 = sib & 7; int x = sib >> 3 & 7;
				if (x != 4) a = r[x] << (sib >> 6);
			}
			if (b0 == 5 && mod_ == 0) a += fetch<u32>();
			else { a += r[b0]; if (b0 == ESP || b0 == EBP) s = SS; }
			if (mod_ == 1) a += sx(fetch<u8>()); else if (mod_ == 2) a += fetch<u32>();
		}
		off_ = a; ea_ = a + base[seg_ >= 0 ? seg_ : s];
	}
	u32 off_ = 0;
	template <class T> T rm() { return mod_ == 3 ? get<T>(rm_) : rd<T>(ea_); }
	template <class T> void rm(T v) { if (mod_ == 3) set<T>(rm_, v); else wr<T>(ea_, v); }

	template <class T> T add(T a, T b, bool c = false) {
		T v = a + b + c; cf = c ? v <= a : v < a; of = (a ^ v) & (b ^ v) & (T)((T)1 << (BITS<T> - 1)); af_ = a ^ b ^ v; szp(v); return v;
	}
	template <class T> T sub(T a, T b, bool c = false) {
		T v = a - b - c; cf = c ? a <= b : a < b; of = (a ^ b) & (a ^ v) & (T)((T)1 << (BITS<T> - 1)); af_ = a ^ b ^ v; szp(v); return v;
	}
	template <class T> T logic(T v) { cf = of = false; af_ = 0; szp(v); return v; }
	template <class T> T alu(int op, T a, T b) {
		switch (op) {
			case 0: return add<T>(a, b);
			case 1: return logic<T>(a | b);
			case 2: return add<T>(a, b, cf);
			case 3: return sub<T>(a, b, cf);
			case 4: return logic<T>(a & b);
			case 5: return sub<T>(a, b);
			case 6: return logic<T>(a ^ b);
			default: sub<T>(a, b); return a;
		}
	}
	template <class T> T inc(T a) { bool c = cf; a = add<T>(a, 1); cf = c; return a; }
	template <class T> T dec(T a) { bool c = cf; a = sub<T>(a, 1); cf = c; return a; }
	template <class T> T shift(int op, T a, u32 n) {
		constexpr int B = BITS<T>; constexpr T TOP = (T)((T)1 << (B - 1));
		n &= 31; if (!n) return a;
		switch (op) {
			case 0: { u32 k = n % B; T v = k ? (T)(a << k | a >> (B - k)) : a; cf = v & 1; of = ((v & TOP) != 0) ^ cf; return v; }
			case 1: { u32 k = n % B; T v = k ? (T)(a >> k | a << (B - k)) : a; cf = v & TOP; of = (v ^ (T)(v << 1)) & TOP; return v; }
			case 2: { for (u32 k = n % (B + 1); k--;) { bool c = a & TOP; a = (T)(a << 1 | cf); cf = c; } of = ((a & TOP) != 0) ^ cf; return a; }
			case 3: { for (u32 k = n % (B + 1); k--;) { bool c = a & 1; a = (T)(a >> 1 | (cf ? TOP : 0)); cf = c; } of = (a ^ (T)(a << 1)) & TOP; return a; }
			case 5: { cf = n <= (u32)B && a >> (n - 1) & 1; of = a & TOP; T v = n < (u32)B ? (T)(a >> n) : 0; szp(v); return v; }
			case 7: { s32 s = (s32)sx(a); cf = s >> (n - 1) & 1; of = false; T v = (T)(s >> n); szp(v); return v; }
			default: { cf = n <= (u32)B && a >> (B - n) & 1; T v = n < (u32)B ? (T)(a << n) : 0; of = ((v & TOP) != 0) ^ cf; szp(v); return v; }
		}
	}
	bool cond(int c) const {
		bool z = zr_ == 0, s = sr_ >> 31, v;
		switch (c >> 1) {
			case 0: v = of; break; case 1: v = cf; break; case 2: v = z; break; case 3: v = cf || z; break;
			case 4: v = s; break; case 5: v = parity(); break; case 6: v = s != of; break; default: v = z || s != of;
		}
		return v != (c & 1);
	}
	void jump(bool yes, u32 d) { if (yes) { eip += d; if (op16_) eip &= 0xffff; } }

	template <class T> void acc_set(u64 v) {
		if constexpr (sizeof(T) == 1) set<u16>(EAX, (u16)v);
		else { set<T>(EAX, (T)v); set<T>(EDX, (T)(v >> BITS<T>)); }
	}
	template <class T> void group3() {
		modrm(); T a = rm<T>(); using S = std::make_signed_t<T>;
		switch (reg_) {
			case 0: case 1: logic<T>(a & fetch<T>()); break;
			case 2: rm<T>(~a); break;
			case 3: { T v = sub<T>(0, a); rm<T>(v); break; }
			case 4: { u64 v = (u64)get<T>(EAX) * a; acc_set<T>(v); szp<T>((T)v); cf = of = v >> BITS<T> != 0; break; }
			case 5: { s64 v = (s64)(S)get<T>(EAX) * (S)a; acc_set<T>((u64)v); szp<T>((T)v); cf = of = v != (S)v; break; }
			default: {
				if (!a) { interrupt(0); return; }
				u64 n = sizeof(T) == 1 ? get<u16>(EAX) : (u64)get<T>(EDX) << BITS<T> | get<T>(EAX); u64 q, m;
				if (reg_ == 6) { q = n / a; m = n % a; if (q >> BITS<T>) { interrupt(0); return; } }
				else {
					s64 sn = sizeof(T) == 1 ? (s16)n : sizeof(T) == 2 ? (s32)n : (s64)n; s64 d = (S)a;
					if (d == -1) { q = 0 - (u64)sn; m = 0; } else { q = (u64)(sn / d); m = (u64)(sn % d); }
					if ((s64)q != (S)q) { interrupt(0); return; }
				}
				if constexpr (sizeof(T) == 1) set<u16>(EAX, (u16)((u8)q | (u8)m << 8));
				else { set<T>(EAX, (T)q); set<T>(EDX, (T)m); }
			}
		}
	}
	template <class T> void group5() {
		modrm();
		switch (reg_) {
			case 0: rm<T>(inc<T>(rm<T>())); break;
			case 1: rm<T>(dec<T>(rm<T>())); break;
			case 2: { u32 t = rm<T>(); push_v<T>(eip); eip = t; break; }
			case 3: { u32 o = rd<T>(ea_); u16 s = rd<u16>(ea_ + sizeof(T)); push_v<T>(sel[CS]); push_v<T>(eip); load_seg(CS, s); eip = o; break; }
			case 4: eip = rm<T>(); break;
			case 5: { u32 o = rd<T>(ea_); load_seg(CS, rd<u16>(ea_ + sizeof(T))); eip = o; break; }
			case 6: push_v<T>(rm<T>()); break;
			default: undefined(0xff);
		}
	}
	template <class T> void string(int op) {
		int d = df ? -(int)sizeof(T) : (int)sizeof(T); u32 src = base[seg_ >= 0 ? seg_ : DS], dst = base[ES];
		u32 mask = addr16_ ? 0xffff : 0xffffffff;
		if (rep_ && !(r[ECX] & mask)) return;
		bool cmp = op == 3 || op == 7;
		// Fast path for plain copies and fills.
		if (rep_ && !df && !addr16_ && (op == 2 || op == 5)) {
			const u32 n = r[ECX]; const u64 bytes = (u64)n * sizeof(T); u8 *to = span(dst + r[EDI], bytes, true); const u8 *from = to && op == 2 ? span(src + r[ESI], bytes, false) : to;
			if (from && (op == 5 || from + bytes <= to || to + bytes <= from)) {
				if (op == 2) { memcpy(to, from, bytes); r[ESI] += (u32)bytes; }
				else { const T v = get<T>(EAX); for (u32 i = 0; i < n; i++) memcpy(to + i * sizeof(T), &v, sizeof(T)); }
				r[EDI] += (u32)bytes; r[ECX] = 0; return;
			}
		}
		do {
			u32 si = src + (r[ESI] & mask), di = dst + (r[EDI] & mask); bool usi = false, udi = false;
			switch (op) {
				case 0: wr<T>(di, (T)port_in((u16)r[EDX], sizeof(T))); udi = true; break;
				case 1: port_out((u16)r[EDX], rd<T>(si), sizeof(T)); usi = true; break;
				case 2: wr<T>(di, rd<T>(si)); usi = udi = true; break;
				case 3: { T a = rd<T>(si); sub<T>(a, rd<T>(di)); usi = udi = true; break; }
				case 5: wr<T>(di, get<T>(EAX)); udi = true; break;
				case 6: set<T>(EAX, rd<T>(si)); usi = true; break;
				case 7: sub<T>(get<T>(EAX), rd<T>(di)); udi = true; break;
			}
			if (usi) step_index(ESI, d); if (udi) step_index(EDI, d);
			if (!rep_) return;
			u32 c = (r[ECX] & mask) - 1; r[ECX] = r[ECX] & ~mask | c & mask;
			if (!(c & mask) || (cmp && (zr_ == 0) != (rep_ == 1))) return;
		} while (true);
	}
	void step_index(int i, int d) { if (addr16_) set<u16>(i, (u16)(r[i] + d)); else r[i] += d; }
	template <class T> void push_v(u32 v) { if constexpr (sizeof(T) == 2) push16((u16)v); else push(v); }
	template <class T> T pop_v() { T v = rd<T>(stack()); r[ESP] += sizeof(T); return v; }

	void step() {
		op_eip_ = eip; seg_ = -1; rep_ = 0; op16_ = addr16_ = real;
		u8 op;
		for (;;) {
			op = fetch<u8>();
			switch (op) {
				case 0x26: seg_ = ES; continue; case 0x2e: seg_ = CS; continue; case 0x36: seg_ = SS; continue;
				case 0x3e: seg_ = DS; continue; case 0x64: seg_ = FS; continue; case 0x65: seg_ = GS; continue;
				case 0x66: op16_ = !real; continue; case 0x67: addr16_ = !real; continue;
				case 0xf0: continue; case 0xf2: rep_ = 2; continue; case 0xf3: rep_ = 1; continue;
			}
			break;
		}
		if (op16_) exec<u16>(op); else exec<u32>(op);
	}
	template <class V> void exec(int op) {
		if (op < 0x40 && (op & 7) < 6) {
			int k = op >> 3;
			switch (op & 7) {
				case 0: { modrm(); u8 v = alu<u8>(k, rm<u8>(), get<u8>(reg_)); if (k != 7) rm<u8>(v); return; }
				case 1: { modrm(); V v = alu<V>(k, rm<V>(), get<V>(reg_)); if (k != 7) rm<V>(v); return; }
				case 2: { modrm(); u8 v = alu<u8>(k, get<u8>(reg_), rm<u8>()); if (k != 7) set<u8>(reg_, v); return; }
				case 3: { modrm(); V v = alu<V>(k, get<V>(reg_), rm<V>()); if (k != 7) set<V>(reg_, v); return; }
				case 4: { u8 v = alu<u8>(k, get<u8>(EAX), fetch<u8>()); if (k != 7) set<u8>(EAX, v); return; }
				default: { V v = alu<V>(k, get<V>(EAX), fetch<V>()); if (k != 7) set<V>(EAX, v); return; }
			}
		}
		switch (op) {
			case 0x06: case 0x0e: case 0x16: case 0x1e: push_v<V>(sel[op >> 3]); return;
			case 0x07: case 0x17: case 0x1f: load_seg(op >> 3, (u16)pop_v<V>()); return;
			case 0x0f: return exec0f<V>();
			case 0x27: case 0x2f: { // daa, das
				u8 a = get<u8>(EAX), o = a; bool c = cf; cf = false; bool sub_ = op == 0x2f;
				if ((a & 15) > 9 || af_ & 0x10) { a += sub_ ? -6 : 6; cf = c || (sub_ ? o < 6 : o > 0xf9); af_ = 0x10; } else af_ = 0;
				if (o > 0x99 || c) { a += sub_ ? -0x60 : 0x60; cf = true; }
				set<u8>(EAX, a); szp<u8>(a); return;
			}
			case 0x40: case 0x41: case 0x42: case 0x43: case 0x44: case 0x45: case 0x46: case 0x47: set<V>(op & 7, inc<V>(get<V>(op & 7))); return;
			case 0x48: case 0x49: case 0x4a: case 0x4b: case 0x4c: case 0x4d: case 0x4e: case 0x4f: set<V>(op & 7, dec<V>(get<V>(op & 7))); return;
			case 0x50: case 0x51: case 0x52: case 0x53: case 0x54: case 0x55: case 0x56: case 0x57: push_v<V>(r[op & 7]); return;
			case 0x58: case 0x59: case 0x5a: case 0x5b: case 0x5c: case 0x5d: case 0x5e: case 0x5f: { V v = pop_v<V>(); set<V>(op & 7, v); return; }
			case 0x60: { u32 sp = r[ESP]; for (int i = 0; i < 8; i++) push_v<V>(i == ESP ? sp : r[i]); return; }
			case 0x61: for (int i = 7; i >= 0; i--) { V v = pop_v<V>(); if (i != ESP) set<V>(i, v); } return;
			case 0x68: push_v<V>(fetch<V>()); return;
			case 0x69: { modrm(); V a = rm<V>(); imul_to<V>(reg_, a, fetch<V>()); return; }
			case 0x6a: push_v<V>(sx(fetch<u8>())); return;
			case 0x6b: { modrm(); V a = rm<V>(); imul_to<V>(reg_, a, (V)sx(fetch<u8>())); return; }
			case 0x6c: return string<u8>(0); case 0x6d: return string<V>(0); case 0x6e: return string<u8>(1); case 0x6f: return string<V>(1);
			case 0x70: case 0x71: case 0x72: case 0x73: case 0x74: case 0x75: case 0x76: case 0x77:
			case 0x78: case 0x79: case 0x7a: case 0x7b: case 0x7c: case 0x7d: case 0x7e: case 0x7f: { u32 d = sx(fetch<u8>()); jump(cond(op & 15), d); return; }
			case 0x80: case 0x82: { modrm(); u8 a = rm<u8>(), v = alu<u8>(reg_, a, fetch<u8>()); if (reg_ != 7) rm<u8>(v); return; }
			case 0x81: { modrm(); V a = rm<V>(), v = alu<V>(reg_, a, fetch<V>()); if (reg_ != 7) rm<V>(v); return; }
			case 0x83: { modrm(); V a = rm<V>(), v = alu<V>(reg_, a, (V)sx(fetch<u8>())); if (reg_ != 7) rm<V>(v); return; }
			case 0x84: modrm(); logic<u8>(rm<u8>() & get<u8>(reg_)); return;
			case 0x85: modrm(); logic<V>(rm<V>() & get<V>(reg_)); return;
			case 0x86: { modrm(); u8 a = rm<u8>(), b = get<u8>(reg_); rm<u8>(b); set<u8>(reg_, a); return; }
			case 0x87: { modrm(); V a = rm<V>(), b = get<V>(reg_); rm<V>(b); set<V>(reg_, a); return; }
			case 0x88: modrm(); rm<u8>(get<u8>(reg_)); return;
			case 0x89: modrm(); rm<V>(get<V>(reg_)); return;
			case 0x8a: modrm(); set<u8>(reg_, rm<u8>()); return;
			case 0x8b: modrm(); set<V>(reg_, rm<V>()); return;
			case 0x8c: modrm(); if (mod_ == 3) set<V>(rm_, sel[reg_]); else wr<u16>(ea_, sel[reg_]); return;
			case 0x8d: modrm(); set<V>(reg_, (V)off_); return;
			case 0x8e: modrm(); load_seg(reg_, rm<u16>()); return;
			case 0x8f: { V v = pop_v<V>(); modrm(); rm<V>(v); return; }
			case 0x90: return;
			case 0x91: case 0x92: case 0x93: case 0x94: case 0x95: case 0x96: case 0x97: { V a = get<V>(EAX), b = get<V>(op & 7); set<V>(EAX, b); set<V>(op & 7, a); return; }
			case 0x98: if (sizeof(V) == 2) set<u16>(EAX, (u16)sx(get<u8>(EAX))); else r[EAX] = sx(get<u16>(EAX)); return;
			case 0x99: set<V>(EDX, (V)((s32)sx(get<V>(EAX)) >> 31)); return;
			case 0x9a: { u32 o = fetch<V>(); u16 s = fetch<u16>(); push_v<V>(sel[CS]); push_v<V>(eip); load_seg(CS, s); eip = o; return; }
			case 0x9b: return;
			case 0x9c: push_v<V>(flags()); return;
			case 0x9d: { u32 f = pop_v<V>(); set_flags(f); return; }
			case 0x9e: { u32 f = flags(); set_flags(f & ~0xd5u | (r[EAX] >> 8 & 0xd5)); return; }
			case 0x9f: set<u8>(4, (u8)flags()); return;
			case 0xa0: { u32 a = moffs(); set<u8>(EAX, rd<u8>(a)); return; } case 0xa1: { u32 a = moffs(); set<V>(EAX, rd<V>(a)); return; }
			case 0xa2: { u32 a = moffs(); wr<u8>(a, get<u8>(EAX)); return; } case 0xa3: { u32 a = moffs(); wr<V>(a, get<V>(EAX)); return; }
			case 0xa4: return string<u8>(2); case 0xa5: return string<V>(2); case 0xa6: return string<u8>(3); case 0xa7: return string<V>(3);
			case 0xa8: logic<u8>(get<u8>(EAX) & fetch<u8>()); return; case 0xa9: logic<V>(get<V>(EAX) & fetch<V>()); return;
			case 0xaa: return string<u8>(5); case 0xab: return string<V>(5); case 0xac: return string<u8>(6); case 0xad: return string<V>(6);
			case 0xae: return string<u8>(7); case 0xaf: return string<V>(7);
			case 0xb0: case 0xb1: case 0xb2: case 0xb3: case 0xb4: case 0xb5: case 0xb6: case 0xb7: set<u8>(op & 7, fetch<u8>()); return;
			case 0xb8: case 0xb9: case 0xba: case 0xbb: case 0xbc: case 0xbd: case 0xbe: case 0xbf: set<V>(op & 7, fetch<V>()); return;
			case 0xc0: { modrm(); u8 a = rm<u8>(); rm<u8>(shift<u8>(reg_, a, fetch<u8>())); return; }
			case 0xc1: { modrm(); V a = rm<V>(); rm<V>(shift<V>(reg_, a, fetch<u8>())); return; }
			case 0xc2: { u16 n = fetch<u16>(); eip = pop_v<V>(); r[ESP] += n; return; }
			case 0xc3: eip = pop_v<V>(); return;
			case 0xc4: case 0xc5: { modrm(); V o = rd<V>(ea_); load_seg(op == 0xc4 ? ES : DS, rd<u16>(ea_ + sizeof(V))); set<V>(reg_, o); return; }
			case 0xc6: { modrm(); u8 v = fetch<u8>(); rm<u8>(v); return; }
			case 0xc7: { modrm(); V v = fetch<V>(); rm<V>(v); return; }
			case 0xc8: { u16 n = fetch<u16>(); fetch<u8>(); push_v<V>(r[EBP]); set<V>(EBP, (V)r[ESP]); r[ESP] -= n; return; }
			case 0xc9: r[ESP] = r[EBP]; set<V>(EBP, pop_v<V>()); return;
			case 0xca: case 0xcb: { u16 n = op == 0xca ? fetch<u16>() : 0; u32 o = pop_v<V>(); load_seg(CS, (u16)pop_v<V>()); eip = o; r[ESP] += n; return; }
			case 0xcc: interrupt(3); return;
			case 0xcd: { int n = fetch<u8>(); interrupt(n); if (n != CLOCK) epoch_++; return; } // a hook may have changed code
			case 0xce: if (of) interrupt(4); return;
			case 0xcf: { u32 o = pop_v<V>(); load_seg(CS, (u16)pop_v<V>()); set_flags(pop_v<V>()); eip = o; return; }
			case 0xd0: { modrm(); rm<u8>(shift<u8>(reg_, rm<u8>(), 1)); return; } case 0xd1: { modrm(); rm<V>(shift<V>(reg_, rm<V>(), 1)); return; }
			case 0xd2: { modrm(); rm<u8>(shift<u8>(reg_, rm<u8>(), r[ECX])); return; } case 0xd3: { modrm(); rm<V>(shift<V>(reg_, rm<V>(), r[ECX])); return; }
			case 0xd4: { u8 b = fetch<u8>(), a = get<u8>(EAX); if (!b) { interrupt(0); return; } set<u16>(EAX, (u16)(a % b | a / b << 8)); szp<u8>(a % b); return; }
			case 0xd5: { u8 b = fetch<u8>(); u8 v = (u8)(get<u8>(EAX) + get<u8>(4) * b); set<u16>(EAX, v); szp<u8>(v); return; }
			case 0xd7: set<u8>(EAX, rd<u8>(base[seg_ >= 0 ? seg_ : DS] + (addr16_ ? (r[EBX] + get<u8>(EAX)) & 0xffff : r[EBX] + get<u8>(EAX)))); return;
			case 0xd8: case 0xd9: case 0xda: case 0xdb: case 0xdc: case 0xdd: case 0xde: case 0xdf: return x87(op & 7);
			case 0xe0: case 0xe1: case 0xe2: {
				u32 d = sx(fetch<u8>()), c; if (addr16_) { c = (u16)(r[ECX] - 1); set<u16>(ECX, (u16)c); } else c = --r[ECX];
				jump(c && (op == 0xe2 || (zr_ == 0) == (op == 0xe1)), d); return;
			}
			case 0xe3: { u32 d = sx(fetch<u8>()); jump(!(addr16_ ? r[ECX] & 0xffff : r[ECX]), d); return; }
			case 0xe4: { u8 p = fetch<u8>(); set<u8>(EAX, (u8)port_in(p, 1)); return; } case 0xe5: { u8 p = fetch<u8>(); set<V>(EAX, (V)port_in(p, sizeof(V))); return; }
			case 0xe6: port_out(fetch<u8>(), get<u8>(EAX), 1); return; case 0xe7: port_out(fetch<u8>(), get<V>(EAX), sizeof(V)); return;
			case 0xe8: { u32 d = sx(fetch<V>()); push_v<V>(eip); jump(true, d); return; }
			case 0xe9: { u32 d = sx(fetch<V>()); jump(true, d); return; }
			case 0xea: { u32 o = fetch<V>(); load_seg(CS, fetch<u16>()); eip = o; return; }
			case 0xeb: { u32 d = sx(fetch<u8>()); jump(true, d); return; }
			case 0xec: set<u8>(EAX, (u8)port_in((u16)r[EDX], 1)); return; case 0xed: set<V>(EAX, (V)port_in((u16)r[EDX], sizeof(V))); return;
			case 0xee: port_out((u16)r[EDX], get<u8>(EAX), 1); return; case 0xef: port_out((u16)r[EDX], get<V>(EAX), sizeof(V)); return;
			case 0xf4: stop = true; return;
			case 0xf5: cf = !cf; return;
			case 0xf6: return group3<u8>(); case 0xf7: return group3<V>();
			case 0xf8: cf = false; return; case 0xf9: cf = true; return; case 0xfa: intf = false; return; case 0xfb: intf = true; return;
			case 0xfc: df = false; return; case 0xfd: df = true; return;
			case 0xfe: { modrm(); rm<u8>(reg_ == 0 ? inc<u8>(rm<u8>()) : dec<u8>(rm<u8>())); return; }
			case 0xff: return group5<V>();
			default: undefined(op);
		}
	}
	u32 moffs() { u32 a = addr16_ ? fetch<u16>() : fetch<u32>(); return a + base[seg_ >= 0 ? seg_ : DS]; }
	template <class V> void imul_to(int d, V a, V b) { using S = std::make_signed_t<V>; s64 v = (s64)(S)a * (S)b; set<V>(d, (V)v); szp<V>((V)v); cf = of = v != (S)v; }
	template <class V> void bit(int op, u32 i, bool reg_index) {
		constexpr int B = BITS<V>; u32 a = ea_; if (mod_ != 3 && reg_index) a += (s32)sx((V)i) >> (B == 32 ? 5 : 4) << (B == 32 ? 2 : 1);
		i &= B - 1; V v = mod_ == 3 ? get<V>(rm_) : rd<V>(a); cf = v >> i & 1; V m = (V)1 << i;
		if (!op) return; v = op == 1 ? v | m : op == 2 ? v & ~m : v ^ m;
		if (mod_ == 3) set<V>(rm_, v); else wr<V>(a, v);
	}
	template <class V> void exec0f() {
		constexpr int B = BITS<V>; int op = fetch<u8>();
		if (op >= 0x80 && op < 0x90) { u32 d = sx(fetch<V>()); jump(cond(op & 15), d); return; }
		if (op >= 0x90 && op < 0xa0) { modrm(); rm<u8>(cond(op & 15)); return; }
		if (op >= 0x40 && op < 0x50) { modrm(); V v = rm<V>(); if (cond(op & 15)) set<V>(reg_, v); return; }
		if (op >= 0xc8 && op < 0xd0) { u32 v = r[op & 7]; r[op & 7] = v >> 24 | v >> 8 & 0xff00 | v << 8 & 0xff0000 | v << 24; return; }
		switch (op) {
			case 0x00: modrm(); if (reg_ == 0 || reg_ == 1) { rm<u16>(0); return; } if (reg_ == 4 || reg_ == 5) { zr_ = 0; return; } break;
			case 0x02: case 0x03: { modrm(); u16 s = rm<u16>(); const u8 *d = &mem[GDT + (s & 0xfff8)]; if (op == 2) set<V>(reg_, (V)(d[5] << 8 | (u32)(d[6] & 0xf0) << 16)); else { u32 l = d[0] | d[1] << 8 | (d[6] & 15) << 16; set<V>(reg_, (V)(d[6] & 0x80 ? l << 12 | 0xfff : l)); } zr_ = 0; return; }
			case 0xa0: push_v<V>(sel[FS]); return; case 0xa1: load_seg(FS, (u16)pop_v<V>()); return;
			case 0xa8: push_v<V>(sel[GS]); return; case 0xa9: load_seg(GS, (u16)pop_v<V>()); return;
			case 0xa3: modrm(); bit<V>(0, r[reg_], true); return; case 0xab: modrm(); bit<V>(1, r[reg_], true); return;
			case 0xb3: modrm(); bit<V>(2, r[reg_], true); return; case 0xbb: modrm(); bit<V>(3, r[reg_], true); return;
			case 0xba: { modrm(); u8 i = fetch<u8>(); bit<V>(reg_ - 4, i, false); return; }
			case 0xa4: case 0xa5: case 0xac: case 0xad: {
				modrm(); V a = rm<V>(), b = get<V>(reg_); u32 n = (op & 1 ? r[ECX] : fetch<u8>()) & 31; if (!n) return;
				V old = a; u64 v; if (op < 0xa8) { v = (u64)a << B | b; cf = a >> (B - n) & 1; a = (V)(v << n >> B); } else { v = (u64)b << B | a; cf = a >> (n - 1) & 1; a = (V)(v >> n); }
				of = (a ^ old) >> (B - 1) & 1; szp<V>(a); rm<V>(a); return;
			}
			case 0xaf: { modrm(); imul_to<V>(reg_, get<V>(reg_), rm<V>()); return; }
			case 0xb2: case 0xb4: case 0xb5: { modrm(); V o = rd<V>(ea_); load_seg(op == 0xb2 ? SS : op == 0xb4 ? FS : GS, rd<u16>(ea_ + sizeof(V))); set<V>(reg_, o); return; }
			case 0xb6: modrm(); set<V>(reg_, rm<u8>()); return; case 0xb7: modrm(); set<V>(reg_, rm<u16>()); return;
			case 0xbe: modrm(); set<V>(reg_, (V)sx(rm<u8>())); return; case 0xbf: modrm(); set<V>(reg_, (V)sx(rm<u16>())); return;
			case 0xbc: case 0xbd: { modrm(); V v = rm<V>(); zr_ = v; if (v) set<V>(reg_, (V)(op == 0xbc ? __builtin_ctz(v) : 31 - __builtin_clz(v))); return; }
			case 0xc0: { modrm(); u8 a = rm<u8>(), b = get<u8>(reg_); set<u8>(reg_, a); rm<u8>(add<u8>(a, b)); return; }
			case 0xc1: { modrm(); V a = rm<V>(), b = get<V>(reg_); set<V>(reg_, a); rm<V>(add<V>(a, b)); return; }
			case 0xa2: r[EAX] = r[EAX] ? 0x480 : 1; r[EBX] = r[ECX] = 0; r[EDX] = 1; return;
		}
		undefined(0x0f00 | op);
	}

	// --- x87. Integers loaded from memory keep their exact 64-bit value until used.
	double &st(int i) { return st_[(top_ + i) & 7]; }
	void fpush(double v) { top_ = (top_ - 1) & 7; st(0) = v; isint_[top_] = false; }
	void fpush_int(s64 v) { fpush((double)v); isint_[top_] = true; sti_[top_] = v; }
	void fset(int i, double v) { st(i) = v; isint_[(top_ + i) & 7] = false; }
	void fpop() { top_ = (top_ + 1) & 7; }
	void fcmp(double b) { double a = st(0); fsw_ &= ~0x4500; if (std::isnan(a) || std::isnan(b)) fsw_ |= 0x4500; else if (a < b) fsw_ |= 0x100; else if (a == b) fsw_ |= 0x4000; }
	double fround(double v) const { switch (fcw_ >> 10 & 3) { case 0: return std::nearbyint(v); case 1: return std::floor(v); case 2: return std::ceil(v); default: return std::trunc(v); } }
	template <class T> T to_int(bool chop = false) {
		if (isint_[top_] && (s64)(T)sti_[top_] == sti_[top_]) return (T)sti_[top_];
		double v = chop ? std::trunc(st(0)) : fround(st(0)); constexpr double LIM = (double)((u64)1 << (BITS<T> - 1));
		return v >= -LIM && v < LIM ? (T)v : (T)((u64)1 << (BITS<T> - 1));
	}
	double arith(int op, double a, double b) {
		switch (op) { case 0: return a + b; case 1: return a * b; case 4: return a - b; case 5: return b - a; case 6: return a / b; default: return b / a; }
	}
	void farith(int op, double b) { if (op == 2 || op == 3) { fcmp(b); if (op == 3) fpop(); } else fset(0, arith(op, st(0), b)); }
	double ext_load(u32 a) {
		u64 m = rd<u64>(a); u16 e = rd<u16>(a + 8); double v = m ? std::ldexp((double)m, (e & 0x7fff) - 16383 - 63) : 0; return e & 0x8000 ? -v : v;
	}
	void ext_store(u32 a, double v) {
		int e; double f = std::frexp(std::fabs(v), &e); u64 m = v == 0 ? 0 : (u64)std::ldexp(f, 64); u16 x = v == 0 ? 0 : (u16)(e - 1 + 16383); wr<u64>(a, m); wr<u16>(a + 8, x | (std::signbit(v) ? 0x8000 : 0));
	}
	template <class F> double fload(u32 a) { F f; if constexpr (sizeof(F) == 4) { u32 v = rd<u32>(a); memcpy(&f, &v, 4); } else { u64 v = rd<u64>(a); memcpy(&f, &v, 8); } return f; }
	void store32(u32 a, double d) { float f = (float)d; u32 v; memcpy(&v, &f, 4); wr<u32>(a, v); }
	void store64(u32 a, double d) { u64 v; memcpy(&v, &d, 8); wr<u64>(a, v); }
	void x87(int op) {
		modrm();
		if (mod_ != 3) {
			switch (op << 3 | reg_) {
				case 0x00: case 0x01: case 0x02: case 0x03: case 0x04: case 0x05: case 0x06: case 0x07: return farith(reg_, fload<float>(ea_));
				case 0x20: case 0x21: case 0x22: case 0x23: case 0x24: case 0x25: case 0x26: case 0x27: return farith(reg_, fload<double>(ea_));
				case 0x10: case 0x11: case 0x12: case 0x13: case 0x14: case 0x15: case 0x16: case 0x17: return farith(reg_, (s32)rd<u32>(ea_));
				case 0x30: case 0x31: case 0x32: case 0x33: case 0x34: case 0x35: case 0x36: case 0x37: return farith(reg_, (s16)rd<u16>(ea_));
				case 0x08: return fpush(fload<float>(ea_)); case 0x0a: store32(ea_, st(0)); return; case 0x0b: store32(ea_, st(0)); return fpop();
				case 0x0c: fcw_ = rd<u16>(ea_); return; case 0x0d: fcw_ = rd<u16>(ea_); return;
				case 0x0e: for (int i = 0; i < 7; i++) wr<u32>(ea_ + 4 * i, 0); wr<u32>(ea_, fcw_); wr<u32>(ea_ + 4, status()); return; case 0x0f: wr<u16>(ea_, fcw_); return;
				case 0x18: return fpush_int((s32)rd<u32>(ea_)); case 0x19: wr<u32>(ea_, to_int<s32>(true)); return fpop(); case 0x1a: wr<u32>(ea_, to_int<s32>()); return; case 0x1b: wr<u32>(ea_, to_int<s32>()); return fpop();
				case 0x1d: return fpush(ext_load(ea_)); case 0x1f: ext_store(ea_, st(0)); return fpop();
				case 0x28: return fpush(fload<double>(ea_)); case 0x2a: store64(ea_, st(0)); return; case 0x2b: store64(ea_, st(0)); return fpop();
				case 0x2c: { fcw_ = rd<u16>(ea_); u16 s = rd<u16>(ea_ + 4); top_ = s >> 11 & 7; fsw_ = s & 0x4700; for (int i = 0; i < 8; i++) fset(i, ext_load(ea_ + 28 + 10 * i)); return; }
				case 0x2e: wr<u32>(ea_, fcw_); wr<u32>(ea_ + 4, status()); for (int i = 2; i < 7; i++) wr<u32>(ea_ + 4 * i, 0); for (int i = 0; i < 8; i++) ext_store(ea_ + 28 + 10 * i, st(i)); init(); return;
				case 0x2f: wr<u16>(ea_, status()); return;
				case 0x38: return fpush_int((s16)rd<u16>(ea_)); case 0x3a: wr<u16>(ea_, to_int<s16>()); return; case 0x3b: wr<u16>(ea_, to_int<s16>()); return fpop();
				case 0x3d: return fpush_int((s64)rd<u64>(ea_)); case 0x3f: wr<u64>(ea_, (u64)to_int<s64>()); return fpop();
			}
			undefined(0xd8 + op);
		}
		double a = st(0);
		switch (op) {
			case 0: return farith(reg_, st(rm_));
			case 1: switch (reg_ << 3 | rm_) {
				case 0x00: case 0x01: case 0x02: case 0x03: case 0x04: case 0x05: case 0x06: case 0x07: { int k = (top_ + rm_) & 7; bool n = isint_[k]; s64 v = sti_[k]; fpush(st_[k]); isint_[top_] = n; sti_[top_] = v; return; }
				case 0x08: case 0x09: case 0x0a: case 0x0b: case 0x0c: case 0x0d: case 0x0e: case 0x0f: { int k = (top_ + rm_) & 7; std::swap(st_[k], st_[top_]); std::swap(isint_[k], isint_[top_]); std::swap(sti_[k], sti_[top_]); return; }
				case 0x10: return;
				case 0x20: return fset(0, -a); case 0x21: return fset(0, std::fabs(a)); case 0x24: return fcmp(0);
				case 0x25: fsw_ = fsw_ & ~0x4700 | (std::signbit(a) ? 0x200 : 0) | (a == 0 ? 0x4000 : std::isnan(a) ? 0x100 : std::isinf(a) ? 0x500 : 0x400); return;
				case 0x28: return fpush(1); case 0x29: return fpush(3.321928094887362348); case 0x2a: return fpush(1.442695040888963407); case 0x2b: return fpush(M_PI); case 0x2c: return fpush(0.301029995663981195); case 0x2d: return fpush(0.693147180559945309); case 0x2e: return fpush(0);
				case 0x30: return fset(0, std::exp2(a) - 1); case 0x31: fset(1, st(1) * std::log2(a)); return fpop();
				case 0x32: fset(0, std::tan(a)); fpush(1); fsw_ &= ~0x400; return; case 0x33: fset(1, std::atan2(st(1), a)); return fpop();
				case 0x36: top_ = (top_ - 1) & 7; return; case 0x37: return fpop();
				case 0x35: case 0x38: { double b = st(1); int q; double m = (reg_ << 3 | rm_) == 0x38 ? std::fmod(a, b) : std::remainder(a, b); q = (int)std::fmod(std::fabs(std::trunc(a / b)), 8); fsw_ = fsw_ & ~0x4700 | (q & 1 ? 0x200 : 0) | (q & 2 ? 0x4000 : 0) | (q & 4 ? 0x100 : 0); return fset(0, m); }
				case 0x39: fset(1, st(1) * std::log2(a + 1)); return fpop();
				case 0x3a: return fset(0, std::sqrt(a)); case 0x3b: fset(0, std::sin(a)); fpush(std::cos(a)); fsw_ &= ~0x400; return;
				case 0x3c: return fset(0, fround(a)); case 0x3d: return fset(0, std::ldexp(a, (int)std::trunc(st(1)))); case 0x3e: fsw_ &= ~0x400; return fset(0, std::sin(a)); case 0x3f: fsw_ &= ~0x400; return fset(0, std::cos(a));
			} break;
			case 2: if (reg_ == 5 && rm_ == 1) { fcmp(st(1)); fpop(); return fpop(); } break;
			case 3: if (reg_ == 4) { if (rm_ == 2) fsw_ &= 0x7f00; else if (rm_ == 3) init(); return; } break;
			case 4: case 6: {
				if (op == 6 && reg_ == 3) { fcmp(st(1)); fpop(); return fpop(); }
				if (reg_ == 2 || reg_ == 3) { fcmp(st(rm_)); if (reg_ == 3) fpop(); return; }
				// With st(i) as the target, sub and subr (and div and divr) swap places.
				double b = st(rm_); int k = reg_ >= 4 ? reg_ ^ 1 : reg_; fset(rm_, arith(k, b, a)); if (op == 6) fpop(); return;
			}
			case 5: switch (reg_) { case 0: return; case 2: { bool n = isint_[top_]; s64 v = sti_[top_]; fset(rm_, a); isint_[(top_ + rm_) & 7] = n; sti_[(top_ + rm_) & 7] = v; return; } case 3: { bool n = isint_[top_]; s64 v = sti_[top_]; fset(rm_, a); isint_[(top_ + rm_) & 7] = n; sti_[(top_ + rm_) & 7] = v; return fpop(); } case 4: return fcmp(st(rm_)); case 5: fcmp(st(rm_)); return fpop(); } break;
			case 7: if (reg_ == 4 && rm_ == 0) { set<u16>(EAX, status()); return; } break;
		}
		undefined(0xd8 + op);
	}
	u16 status() const { return (u16)(fsw_ & 0x4700 | top_ << 11); }
	void init() { fcw_ = 0x37f; fsw_ = 0; top_ = 0; }
};

#include "blocks.h"
