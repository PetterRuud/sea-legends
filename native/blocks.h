// The fast way through the program. A run of instructions (a block) is decoded once: each gets the function that does exactly it, for its size and its kinds of operands, and
// that function calls the next one. What is rare is left to Cpu::step(). The result is the same to the last bit, also the number of instructions and the flags:
// - Flags that the next instructions overwrite anyway are not worked out, the others when somebody asks for them (Cpu::settle).
// - Code may change: hooks and corrections write into it, only between runs or within an interrupt, so the bytes are compared after each of those (epoch_).
//   When the program itself writes into the block that is running, the block ends there (Cpu::changed). Flags left out until then stay so; the original never does this.
// - Only with all segments at 0, never in real mode, and never for what asks for the time: ports, interrupts, and what allows or forbids those are done one by one.
#pragma once
#include "cpu.h"

struct Blocks {
	using Run = Op::Run; template <int N> using Int = std::integral_constant<int, N>;
	static constexpr int MOST = 32; static constexpr size_t FULL = 400000; // instructions in a block, and kept in all

	// --- where an operand is
	template <class T> struct RegA { using Type = T; static u32 at(Cpu &, const Op *o) { return o->a; } static T get(Cpu &c, u32 p) { return c.get<T>(p); } static void set(Cpu &c, u32 p, T v) { c.set<T>(p, v); } };
	template <class T> struct RegB : RegA<T> { static u32 at(Cpu &, const Op *o) { return o->b; } };
	template <class T> struct Num { using Type = T; static u32 at(Cpu &, const Op *o) { return o->imm; } static T get(Cpu &, u32 p) { return (T)p; } };
	template <class T, int E> struct Mem {
		using Type = T; static T get(Cpu &c, u32 p) { return c.rd<T>(p); } static void set(Cpu &c, u32 p, T v) { c.wr<T>(p, v); }
		static u32 at(Cpu &c, const Op *o) { return E == 0 ? o->disp : E == 1 ? c.r[o->base] + o->disp : (E == 2 ? c.r[o->base] : 0) + (c.r[o->index] << o->scale) + o->disp; }
	};
	template <class X> static typename X::Type value(Cpu &c, const Op *o) { return X::get(c, X::at(c, o)); }

	// --- the instructions. FLAGS: somebody needs them.
	static int next(Cpu &c, const Op *o) { return o[1].run(c, o + 1); }
	static int end(Cpu &c, const Op *o) { c.eip = o->at; return o->n - 1; } // stands after the last one
	static int go(Cpu &c, const Op *o, u32 to) { c.eip = to; return o->n; }
	template <bool ENDS> static int slow(Cpu &c, const Op *o) { c.settle(); c.eip = o->at; c.step(); return ENDS ? o->n : next(c, o); }
	template <class D, class S> static int mov(Cpu &c, const Op *o) { const auto v = (typename D::Type)value<S>(c, o); D::set(c, D::at(c, o), v); return next(c, o); }
	template <class D, class S> static int movsx(Cpu &c, const Op *o) { D::set(c, D::at(c, o), (typename D::Type)Cpu::sx(value<S>(c, o))); return next(c, o); }
	template <class X, class Y> static int xchg(Cpu &c, const Op *o) { const u32 p = X::at(c, o), q = Y::at(c, o); const auto a = X::get(c, p), b = Y::get(c, q); X::set(c, p, b); Y::set(c, q, a); return next(c, o); }
	template <int E> static int lea(Cpu &c, const Op *o) { c.r[o->a] = Mem<u32, E>::at(c, o); return next(c, o); }
	template <class T> static void later(Cpu &c, int kind, T a, T b) { c.fa_ = a; c.fb_ = b; c.fk_ = (u8)(kind * 4 + sizeof(T) / 2); }
	static constexpr int CMP = 7, TEST = 8;
	static constexpr int kind(int k) { return k == 0 ? Cpu::ADD : k == 5 || k == CMP ? Cpu::SUB : Cpu::LOGIC; }
	template <int K, class T> static T work(T a, T b) { return (T)(K == 0 ? a + b : K == 1 ? a | b : K == 4 || K == TEST ? a & b : K == 6 ? a ^ b : a - b); }
	template <int K, bool FLAGS, class D, class S> static int alu(Cpu &c, const Op *o) {
		using T = typename D::Type; const u32 p = D::at(c, o); const T a = D::get(c, p), b = value<S>(c, o); T v;
		if constexpr (K == 2 || K == 3) { c.settle(); v = c.alu<T>(K, a, b); }
		else { v = work<K, T>(a, b); if (FLAGS) later<T>(c, kind(K), kind(K) == Cpu::LOGIC ? v : a, b); }
		if constexpr (K != CMP && K != TEST) D::set(c, p, v);
		return next(c, o);
	}
	template <bool UP, bool FLAGS, class D> static int inc(Cpu &c, const Op *o) {
		using T = typename D::Type; const u32 p = D::at(c, o); const T a = D::get(c, p); if (FLAGS) { c.settle(); later<T>(c, UP ? Cpu::INC : Cpu::DEC, a, 0); } // the carry stays
		D::set(c, p, (T)(UP ? a + 1 : a - 1)); return next(c, o);
	}
	template <bool FLAGS, class D> static int neg(Cpu &c, const Op *o) { using T = typename D::Type; const u32 p = D::at(c, o); const T a = D::get(c, p); if (FLAGS) later<T>(c, Cpu::SUB, 0, a); D::set(c, p, (T)(0 - a)); return next(c, o); }
	template <class D> static int inv(Cpu &c, const Op *o) { using T = typename D::Type; const u32 p = D::at(c, o); D::set(c, p, (T)~D::get(c, p)); return next(c, o); }
	template <int K, bool FLAGS, class D, bool CL> static int shift(Cpu &c, const Op *o) {
		using T = typename D::Type; constexpr int B = sizeof(T) * 8; const u32 p = D::at(c, o), n = CL ? c.r[ECX] & 31 : o->imm; const T a = D::get(c, p); T v;
		if (FLAGS || K == 2 || K == 3) { c.settle(); v = c.shift<T>(K, a, n); }
		else if (K == 5) v = (T)((u32)a >> n); else if (K == 7) v = (T)((s32)Cpu::sx(a) >> n); else if (K > 3) v = (T)((u32)a << n);
		else { const u32 k = n % B; v = !k ? a : K == 0 ? (T)(a << k | a >> (B - k)) : (T)(a >> k | a << (B - k)); }
		D::set(c, p, v); return next(c, o);
	}
	template <bool FLAGS, class D, class S, class S2> static int imul(Cpu &c, const Op *o) {
		using T = typename D::Type; const T a = value<S>(c, o), b = value<S2>(c, o); if (FLAGS) { c.settle(); c.imul_to<T>(o->a, a, b); } else D::set(c, o->a, (T)((u32)a * b)); return next(c, o);
	}
	template <bool SIGNED, bool FLAGS, class S> static int mul(Cpu &c, const Op *o) { // of 32 bits, into edx:eax
		const u32 a = value<S>(c, o); const u64 v = SIGNED ? (u64)((s64)(s32)c.r[EAX] * (s32)a) : (u64)c.r[EAX] * a; c.r[EAX] = (u32)v; c.r[EDX] = (u32)(v >> 32);
		if (FLAGS) { c.settle(); c.szp<u32>((u32)v); c.cf = c.of = SIGNED ? (s64)v != (s32)v : v >> 32 != 0; } return next(c, o);
	}
	template <bool SIGNED, class S> static int div(Cpu &c, const Op *o) {
		const u32 a = value<S>(c, o); const u64 n = (u64)c.r[EDX] << 32 | c.r[EAX]; u64 q, m; if (!a || (SIGNED && a == ~0u)) return slow<true>(c, o);
		if (SIGNED) { q = (u64)((s64)n / (s32)a); m = (u64)((s64)n % (s32)a); if ((s64)q != (s32)q) return slow<true>(c, o); } else if (c.r[EDX] >= a) return slow<true>(c, o); else { q = n / a; m = n % a; }
		c.r[EAX] = (u32)q; c.r[EDX] = (u32)m; return next(c, o);
	}
	static int cdq(Cpu &c, const Op *o) { c.r[EDX] = (u32)((s32)c.r[EAX] >> 31); return next(c, o); }
	template <class T> static void put(Cpu &c, u32 v) { const u32 p = c.r[ESP] - sizeof(T); c.r[ESP] = p; c.wr<T>(p, (T)v); }
	template <class S> static int push(Cpu &c, const Op *o) { put<typename S::Type>(c, value<S>(c, o)); return next(c, o); }
	template <class T> static int pop(Cpu &c, const Op *o) { const T v = c.rd<T>(c.r[ESP]); c.r[ESP] += sizeof(T); c.set<T>(o->b, v); return next(c, o); }
	static int push_seg(Cpu &c, const Op *o) { put<u32>(c, c.sel[o->a]); return next(c, o); }
	static int pop_seg(Cpu &c, const Op *o) { const u32 v = c.rd<u32>(c.r[ESP]); c.r[ESP] += 4; c.load_seg(o->a, (u16)v); return c.flat_ ? next(c, o) : end(c, o + 1); }
	static int leave(Cpu &c, const Op *o) { const u32 p = c.r[EBP]; c.r[ESP] = p + 4; c.r[EBP] = c.rd<u32>(p); return next(c, o); }
	static int jmp(Cpu &c, const Op *o) { return go(c, o, o->to); }
	static int call(Cpu &c, const Op *o) { put<u32>(c, o->imm); return go(c, o, o->to); }
	template <class S> static int jmp_to(Cpu &c, const Op *o) { return go(c, o, value<S>(c, o)); }
	template <class S> static int call_to(Cpu &c, const Op *o) { const u32 to = value<S>(c, o); put<u32>(c, o->to); return go(c, o, to); }
	static int ret(Cpu &c, const Op *o) { const u32 to = c.rd<u32>(c.r[ESP]); c.r[ESP] += 4 + o->imm; return go(c, o, to); }
	template <int K, class T> static int string(Cpu &c, const Op *o) { if (K == 3 || K == 7) c.settle(); c.seg_ = -1; c.rep_ = o->a; c.addr16_ = false; c.string<T>(K); return next(c, o); }
	static int x87(Cpu &c, const Op *o) { c.seg_ = -1; c.addr16_ = false; c.eip = o->disp; c.x87(o->a); return next(c, o); }
	template <bool SHORT> static int jcxz(Cpu &c, const Op *o) { return (SHORT ? c.r[ECX] & 0xffff : c.r[ECX]) ? next(c, o) : go(c, o, o->to); }
	static int loop(Cpu &c, const Op *o) { return --c.r[ECX] ? go(c, o, o->to) : next(c, o); }

	// --- conditions, straight from the numbers of the last operation when that is known
	template <int CC, int KIND, class T> static bool holds(Cpu &c, T a, T b) {
		using S = std::make_signed_t<T>; constexpr int K = CC >> 1; constexpr bool ADD = KIND == Cpu::ADD, SUB = KIND == Cpu::SUB, INC = KIND == Cpu::INC, DEC = KIND == Cpu::DEC; bool v;
		if (SUB && K == 3) v = a <= b; else if (SUB && K == 6) v = (S)a < (S)b; else if (SUB && K == 7) v = (S)a <= (S)b;
		else {
			const T r = (T)(ADD ? a + b : SUB ? a - b : INC ? a + 1 : DEC ? a - 1 : a); const bool z = !r, s = (S)r < 0, cf = ADD ? r < a : SUB ? a < b : INC || DEC ? c.cf : false;
			const bool of = ADD ? (S)((a ^ r) & (b ^ r)) < 0 : SUB ? (S)((a ^ b) & (a ^ r)) < 0 : INC ? s && !((S)a < 0) : DEC ? !s && (S)a < 0 : false; const u8 p = (u8)r ^ (u8)r >> 4;
			v = K == 0 ? of : K == 1 ? cf : K == 2 ? z : K == 3 ? cf || z : K == 4 ? s : K == 5 ? !((p ^ p >> 1 ^ p >> 2 ^ p >> 3) & 1) : K == 6 ? s != of : z || s != of;
		}
		return v != (CC & 1);
	}
	template <int CC, int KIND, class T> static bool now(Cpu &c) { if constexpr (KIND == Cpu::SETTLED) { c.settle(); return c.cond(CC); } else return holds<CC, KIND, T>(c, (T)c.fa_, (T)c.fb_); }
	template <int CC, int KIND, class T> static int jcc(Cpu &c, const Op *o) { return now<CC, KIND, T>(c) ? go(c, o, o->to) : next(c, o); }
	template <int CC, int KIND, class T> static int setcc(Cpu &c, const Op *o) { c.set<u8>(o->b, now<CC, KIND, T>(c)); return next(c, o); }
	// Two at once: cmp or test, and the jump after it.
	template <int CC, int K, class D, class S> static int cmp_jcc(Cpu &c, const Op *o) {
		using T = typename D::Type; T a = value<D>(c, o); const T b = value<S>(c, o); if (K == TEST) a = a & b; later<T>(c, kind(K), a, b);
		if (!holds<CC, kind(K), T>(c, a, b)) return next(c, o); c.eip = o->to; return o->n + 1;
	}

	// --- from a number to the function made for it
	template <int N, class F> static Run pick(int i, F f) { if constexpr (N == 1) return f(Int<0>()); else return i == N - 1 ? f(Int<N - 1>()) : pick<N - 1>(i, f); }
	template <class F> static Run sized(int size, F f) { return size == 0 ? f(u8()) : size == 1 ? f(u16()) : f(u32()); }
	#define V(x) decltype(x)::value

	// What an instruction does with the flags: nothing; writes all of them without a look at them; needs them. Those that change only some say nothing.
	enum Flags { NONE, ALL, NEEDS };
	// run: without and with flags, null when there is nothing to do. count: instructions. kind and size: which operation the flags are from, for a jump after it; -1 when it leaves them.
	struct Draft { Op o = {}; Run run[2] = {}; Flags flags = NONE; bool ends = false; int count = 1, length = 0, kind = -1, size = 0; };

	struct Place { int mod = 3, form = 0; }; // the operand that the byte after the instruction names
	template <class F> static Run place(const Place &m, int size, F f) { return sized(size, [&](auto t) { using T = decltype(t); return m.mod == 3 ? f(RegB<T>()) : pick<4>(m.form, [&](auto e) { return f(Mem<T, V(e)>()); }); }); }
	template <class F> static Run place32(const Place &m, F f) { return m.mod == 3 ? f(RegB<u32>()) : pick<4>(m.form, [&](auto e) { return f(Mem<u32, V(e)>()); }); }
	template <class A, class B> struct Two { using To = A; using From = B; };
	template <class F> static void both(Draft &d, F f) { d.run[0] = f(Int<0>()); d.run[1] = f(Int<1>()); }
	static void only(Draft &d, Run r, Flags f = NONE, bool ends = false) { d.run[0] = d.run[1] = r; d.flags = f; d.ends = ends; }

	// Decodes one instruction. False when it must be done alone. `before` is the kind of operation the flags are from.
	static bool decode(Cpu &c, u32 at, Draft &d, int before, int before_size) {
		const u8 *const from = &c.mem[at], *p = from; Op &o = d.o; o.at = at; bool op16 = false, ad16 = false, far = false; int rep = 0, op; Place m;
		for (;; p++) {
			op = *p; if (p - from > 8) return false;
			if (op == 0x66) op16 = true; else if (op == 0x67) ad16 = true; else if (op == 0xf2 || op == 0xf3) rep = op == 0xf3 ? 1 : 2; else if (op == 0x64 || op == 0x65) far = true;
			else if (op != 0x26 && op != 0x2e && op != 0x36 && op != 0x3e && op != 0xf0) break; // the others name segments that are at 0
		}
		if (far || (ad16 && op != 0xe3)) return false;
		p++; const int wide = op16 ? 1 : 2, size = op & 1 ? wide : 0; // 0 for 8 bits, 1 for 16, 2 for 32
		auto num = [&](int s) { u32 v = 0; const int n = 1 << s; memcpy(&v, p, n); p += n; return v; }; auto tiny = [&] { return (u32)(s32)(s8)*p++; };
		auto modrm = [&] {
			const int b = *p++; m.mod = b >> 6; o.a = b >> 3 & 7; int rm = b & 7, x = 4; if (m.mod == 3) { o.b = (u8)rm; return; }
			if (rm == 4) { const int s = *p++; rm = s & 7; x = s >> 3 & 7; o.scale = (u8)(s >> 6); }
			const bool base = rm != 5 || m.mod; o.base = (u8)rm; o.index = (u8)x; o.disp = !base || m.mod == 2 ? num(2) : m.mod == 1 ? tiny() : 0; m.form = base ? x == 4 ? 1 : 2 : x == 4 ? 0 : 3;
		};
		auto jump = [&](u32 by) { o.to = at + (u32)(p - from) + by; };
		auto condition = [&](int cc) { only(d, sized(before_size, [&](auto t) { return pick<6>(before, [&](auto k) { return pick<16>(cc, [&](auto n) { return &jcc<V(n), V(k), decltype(t)>; }); }); }), NEEDS); };
		auto all = [&](int kind, int s) { d.flags = ALL; d.kind = kind; d.size = s; }; auto settled = [&] { d.kind = Cpu::SETTLED; d.size = 2; };
		auto done = [&] { d.length = (int)(p - from); return true; }; auto slowly = [&](bool ends = false) { only(d, ends ? &slow<true> : &slow<false>, NEEDS, ends); settled(); return done(); };
		// Which operand goes where: into what modrm names, from there, or a number into it.
		auto into = [](auto x) { using X = decltype(x); return Two<X, RegA<typename X::Type>>(); }; auto out_of = [](auto x) { using X = decltype(x); return Two<RegA<typename X::Type>, X>(); }; auto number = [](auto x) { using X = decltype(x); return Two<X, Num<typename X::Type>>(); };
		auto compare = [&](auto k, int s, auto way) { // cmp and test, with the jump that follows if there is one
			int cc = -1, n = 0; if (*p >> 4 == 7) cc = *p & 15, n = 2; else if (*p == 0x0f && p[1] >> 4 == 8) cc = p[1] & 15, n = 6; all(kind(V(k)), s);
			if (cc < 0) { both(d, [&](auto f) { return place(m, s, [&](auto x) { using W = decltype(way(x)); return &alu<V(k), V(f), typename W::To, typename W::From>; }); }); return; }
			p += n == 2 ? 1 : 2; const u32 by = n == 2 ? tiny() : num(2); jump(by); d.count = 2;
			only(d, place(m, s, [&](auto x) { using W = decltype(way(x)); return pick<16>(cc, [&](auto c) { return &cmp_jcc<V(c), V(k), typename W::To, typename W::From>; }); }), ALL);
		};
		auto work = [&](int k, int s, auto way) {
			if (k == CMP) return compare(Int<CMP>(), s, way); if (k == 2 || k == 3) d.flags = NEEDS, settled(); else all(kind(k), s);
			both(d, [&](auto f) { return place(m, s, [&](auto x) { using W = decltype(way(x)); return pick<7>(k, [&](auto n) { return &alu<V(n), V(f), typename W::To, typename W::From>; }); }); });
		};

		if (op < 0x40 && (op & 7) < 6) {
			const int k = op >> 3; if ((op & 7) > 3) { o.b = EAX; o.imm = num(size); work(k, size, number); } else { modrm(); if (op & 2) work(k, size, out_of); else work(k, size, into); } return done();
		}
		switch (op) {
			case 0x06: case 0x0e: case 0x16: case 0x1e: if (op16) return false; o.a = (u8)(op >> 3); only(d, &push_seg); break;
			case 0x07: case 0x1f: if (op16) return false; o.a = (u8)(op >> 3); only(d, &pop_seg, NEEDS); break;
			case 0x0f: {
				op = *p++; if (op >= 0x80 && op < 0x90) { if (op16) return false; const u32 by = num(2); jump(by); condition(op & 15); break; }
				if (op >= 0x90 && op < 0xa0) {
					modrm(); if (m.mod != 3) return slowly();
					only(d, sized(before_size, [&](auto t) { return pick<6>(before, [&](auto k) { return pick<16>(op & 15, [&](auto n) { return &setcc<V(n), V(k), decltype(t)>; }); }); }), NEEDS); break;
				}
				switch (op) {
					case 0xaf: modrm(); settled(); both(d, [&](auto f) { return place(m, wide, [&](auto x) { using S = decltype(x); using D = RegA<typename S::Type>; return &imul<V(f), D, D, S>; }); }); break;
					case 0xb6: case 0xb7: modrm(); only(d, place(m, op & 1, [&](auto x) { using S = decltype(x); return op16 ? &mov<RegA<u16>, S> : &mov<RegA<u32>, S>; })); break;
					case 0xbe: case 0xbf: modrm(); only(d, place(m, op & 1, [&](auto x) { using S = decltype(x); return op16 ? &movsx<RegA<u16>, S> : &movsx<RegA<u32>, S>; })); break;
					case 0xa4: case 0xac: case 0xba: modrm(); p++; return slowly();
					case 0xa3: case 0xa5: case 0xab: case 0xad: case 0xb3: case 0xbb: case 0xbc: case 0xbd: case 0xc0: case 0xc1: modrm(); return slowly();
					default: return false;
				} break;
			}
			case 0x40: case 0x41: case 0x42: case 0x43: case 0x44: case 0x45: case 0x46: case 0x47: case 0x48: case 0x49: case 0x4a: case 0x4b: case 0x4c: case 0x4d: case 0x4e: case 0x4f:
				o.a = op & 7; d.kind = op < 0x48 ? Cpu::INC : Cpu::DEC; d.size = wide; both(d, [&](auto f) { return sized(wide, [&](auto t) { using D = RegA<decltype(t)>; return op < 0x48 ? &inc<true, V(f), D> : &inc<false, V(f), D>; }); }); break;
			case 0x50: case 0x51: case 0x52: case 0x53: case 0x54: case 0x55: case 0x56: case 0x57: o.b = op & 7; only(d, op16 ? &push<RegB<u16>> : &push<RegB<u32>>); break;
			case 0x58: case 0x59: case 0x5a: case 0x5b: case 0x5c: case 0x5d: case 0x5e: case 0x5f: o.b = op & 7; only(d, op16 ? &pop<u16> : &pop<u32>); break;
			case 0x68: o.imm = num(wide); only(d, op16 ? &push<Num<u16>> : &push<Num<u32>>); break; case 0x6a: o.imm = tiny(); only(d, op16 ? &push<Num<u16>> : &push<Num<u32>>); break;
			case 0x69: case 0x6b: modrm(); o.imm = op == 0x69 ? num(wide) : tiny(); settled(); both(d, [&](auto f) { return place(m, wide, [&](auto x) { using S = decltype(x); using T = typename S::Type; return &imul<V(f), RegA<T>, S, Num<T>>; }); }); break;
			case 0x70: case 0x71: case 0x72: case 0x73: case 0x74: case 0x75: case 0x76: case 0x77: case 0x78: case 0x79: case 0x7a: case 0x7b: case 0x7c: case 0x7d: case 0x7e: case 0x7f: { if (op16) return false; const u32 by = tiny(); jump(by); condition(op & 15); break; }
			case 0x80: case 0x81: case 0x83: modrm(); o.imm = op == 0x83 ? tiny() : num(size); work(o.a, size, number); break;
			case 0x84: case 0x85: modrm(); compare(Int<TEST>(), size, into); break; case 0xa8: case 0xa9: o.b = EAX; o.imm = num(size); compare(Int<TEST>(), size, number); break;
			case 0x86: case 0x87: modrm(); only(d, place(m, size, [&](auto x) { using X = decltype(x); return &xchg<X, RegA<typename X::Type>>; })); break;
			case 0x88: case 0x89: modrm(); only(d, place(m, size, [&](auto x) { using D = decltype(x); return &mov<D, RegA<typename D::Type>>; })); break;
			case 0x8a: case 0x8b: modrm(); if (m.mod == 3 && o.a == o.b && size == 2) { only(d, nullptr); break; } only(d, place(m, size, [&](auto x) { using S = decltype(x); return &mov<RegA<typename S::Type>, S>; })); break;
			case 0x8d: modrm(); if (op16 || m.mod == 3) return slowly(); if (m.form == 1 && !o.disp && o.base == o.a) { only(d, nullptr); break; } only(d, pick<4>(m.form, [&](auto e) { return &lea<V(e)>; })); break;
			case 0x8c: case 0x8f: modrm(); return slowly(); case 0x27: case 0x2f: case 0x60: case 0x61: case 0x9c: case 0x9e: case 0x9f: case 0xf5: case 0xf8: case 0xf9: case 0xfc: case 0xfd: case 0xd7: return slowly();
			case 0x90: case 0x9b: only(d, nullptr); break;
			case 0x91: case 0x92: case 0x93: case 0x94: case 0x95: case 0x96: case 0x97: o.a = EAX; o.b = op & 7; only(d, op16 ? &xchg<RegB<u16>, RegA<u16>> : &xchg<RegB<u32>, RegA<u32>>); break;
			case 0x98: o.a = o.b = EAX; only(d, op16 ? &movsx<RegA<u16>, RegB<u8>> : &movsx<RegA<u32>, RegB<u16>>); break; case 0x99: if (op16) return slowly(); only(d, &cdq); break;
			case 0xa0: case 0xa1: o.disp = num(2); o.a = EAX; only(d, sized(size, [&](auto t) { using T = decltype(t); return &mov<RegA<T>, Mem<T, 0>>; })); break;
			case 0xa2: case 0xa3: o.disp = num(2); o.a = EAX; only(d, sized(size, [&](auto t) { using T = decltype(t); return &mov<Mem<T, 0>, RegA<T>>; })); break;
			case 0xa4: case 0xa5: o.a = (u8)rep; only(d, sized(size, [&](auto t) { return &string<2, decltype(t)>; })); break; case 0xa6: case 0xa7: o.a = (u8)rep; only(d, sized(size, [&](auto t) { return &string<3, decltype(t)>; }), NEEDS); settled(); break;
			case 0xaa: case 0xab: o.a = (u8)rep; only(d, sized(size, [&](auto t) { return &string<5, decltype(t)>; })); break; case 0xac: case 0xad: o.a = (u8)rep; only(d, sized(size, [&](auto t) { return &string<6, decltype(t)>; })); break;
			case 0xae: case 0xaf: o.a = (u8)rep; only(d, sized(size, [&](auto t) { return &string<7, decltype(t)>; }), NEEDS); settled(); break;
			case 0xb0: case 0xb1: case 0xb2: case 0xb3: case 0xb4: case 0xb5: case 0xb6: case 0xb7: o.a = op & 7; o.imm = num(0); only(d, &mov<RegA<u8>, Num<u8>>); break;
			case 0xb8: case 0xb9: case 0xba: case 0xbb: case 0xbc: case 0xbd: case 0xbe: case 0xbf: o.a = op & 7; o.imm = num(wide); only(d, op16 ? &mov<RegA<u16>, Num<u16>> : &mov<RegA<u32>, Num<u32>>); break;
			case 0xc0: case 0xc1: case 0xd0: case 0xd1: case 0xd2: case 0xd3: {
				modrm(); const bool cl = op == 0xd2 || op == 0xd3; const int k = o.a; o.imm = op < 0xd0 ? *p++ & 31 : 1; settled(); if (!cl && !o.imm) return slowly(); if (cl || k == 2 || k == 3) d.flags = NEEDS;
				both(d, [&](auto f) { return place(m, size, [&](auto x) { using D = decltype(x); return pick<8>(k, [&](auto n) { return cl ? &shift<V(n), V(f), D, true> : &shift<V(n), V(f), D, false>; }); }); }); break;
			}
			case 0xc2: case 0xc3: if (op16) return false; o.imm = op == 0xc2 ? num(1) : 0; only(d, &ret, NEEDS, true); break;
			case 0xc6: case 0xc7: modrm(); o.imm = num(size); only(d, place(m, size, [&](auto x) { using D = decltype(x); return &mov<D, Num<typename D::Type>>; })); break;
			case 0xc8: p += 3; return slowly(); case 0xc9: if (op16) return slowly(); only(d, &leave); break;
			case 0xcd: return *p++ == Cpu::CLOCK && slowly(); // it only reads the clock in memory
			case 0xd8: case 0xd9: case 0xda: case 0xdb: case 0xdc: case 0xdd: case 0xde: case 0xdf: { const u32 rest = at + (u32)(p - from); modrm(); o.disp = rest; o.a = op & 7; only(d, &x87); break; }
			case 0xe0: case 0xe1: p++; return slowly(true);
			case 0xe2: { const u32 by = tiny(); if (op16) return slowly(true); jump(by); only(d, &loop, NEEDS); break; }
			case 0xe3: { const u32 by = tiny(); if (op16) return false; jump(by); only(d, ad16 ? &jcxz<true> : &jcxz<false>, NEEDS); break; }
			case 0xe8: { if (op16) return false; const u32 by = num(2); jump(by); o.imm = at + (u32)(p - from); only(d, &call, NEEDS, true); break; }
			case 0xe9: case 0xeb: { if (op16) return false; const u32 by = op == 0xe9 ? num(2) : tiny(); jump(by); only(d, &jmp, NEEDS, true); break; }
			case 0xf6: case 0xf7: {
				modrm(); const int k = o.a; if (k < 2) { o.imm = num(size); compare(Int<TEST>(), size, number); break; }
				if (k == 2) { only(d, place(m, size, [&](auto x) { return &inv<decltype(x)>; })); break; }
				if (k == 3) { all(Cpu::SUB, size); both(d, [&](auto f) { return place(m, size, [&](auto x) { return &neg<V(f), decltype(x)>; }); }); break; }
				if (size != 2) return slowly(k > 5); if (k < 6) { settled(); both(d, [&](auto f) { return place32(m, [&](auto x) { using S = decltype(x); return k == 5 ? &mul<true, V(f), S> : &mul<false, V(f), S>; }); }); break; }
				only(d, place32(m, [&](auto x) { using S = decltype(x); return k == 7 ? &div<true, S> : &div<false, S>; }), NEEDS); break;
			}
			case 0xfe: case 0xff: {
				modrm(); const int k = o.a; if (k < 2) { d.kind = k ? Cpu::DEC : Cpu::INC; d.size = size; both(d, [&](auto f) { return place(m, size, [&](auto x) { using D = decltype(x); return k ? &inc<false, V(f), D> : &inc<true, V(f), D>; }); }); break; }
				if (op == 0xfe || k == 3 || k == 5 || k == 7) return false; if (k == 6) { only(d, place(m, wide, [&](auto x) { return &push<decltype(x)>; })); break; } if (op16) return false;
				o.to = at + (u32)(p - from); only(d, place32(m, [&](auto x) { using S = decltype(x); return k == 2 ? &call_to<S> : &jmp_to<S>; }), NEEDS, true); break;
			}
			default: return false; // ports, interrupts, segments
		}
		return done();
	}
	#undef V

	// --- the blocks that were decoded
	static u32 build(Cpu &c, u32 at) {
		if (c.ops_.size() > FULL) c.forget();
		Draft d[MOST]; int n = 0, count = 0, before = Cpu::SETTLED, size = 2; u32 p = at; const u32 last = std::min(at + 200, c.code_ + c.code_n_);
		while (n < MOST && p < last) {
			Draft &x = d[n] = Draft(); if (!decode(c, p, x, before, size) || p + x.length > last) break;
			x.o.n = (u8)(count + 1); count += x.count; p += x.length; if (x.kind >= 0) before = x.kind, size = x.size; if (x.run[0]) n++; if (x.ends) break;
		}
		Block b; b.at = at; b.first = (u32)c.ops_.size(); b.raw = (u32)c.raw_.size(); b.count = (u8)count; b.size = (u8)(count ? p - at : 15); b.epoch = c.epoch_; const u32 i = b.other = (u32)c.blocks_.size();
		bool flags = true; for (int k = n; k--;) { d[k].o.run = d[k].run[flags]; if (d[k].flags != NONE) flags = d[k].flags == NEEDS; } // seen from the end: does anybody need them?
		for (int k = 0; k < n; k++) c.ops_.push_back(d[k].o); Op e = {}; e.run = &end; e.at = p; e.n = (u8)(count + 1); c.ops_.push_back(e);
		c.raw_.insert(c.raw_.end(), &c.mem[at], &c.mem[at] + b.size); c.blocks_.push_back(b); return i;
	}
	// The block that begins here, or 0 when the next instruction must be done alone.
	static u32 find(Cpu &c, u32 at) {
		const u32 k = at - c.code_; if (k >= c.code_n_) return 0; u32 i = c.at_[k]; const Block *b = &c.blocks_[i];
		if (!i || b->epoch != c.epoch_) {
			const u32 first = i; while (i && memcmp(&c.raw_[b->raw], &c.mem[at], b->size)) { i = b->other == first ? 0 : b->other; b = &c.blocks_[i]; } // hooks change code there and back, so each version is kept
			if (!i) { i = build(c, at); if (first && c.blocks_.size() > first) std::swap(c.blocks_[i].other, c.blocks_[first].other); }
			c.at_[k] = i; b = &c.blocks_[i]; c.blocks_[i].epoch = c.epoch_;
		}
		return b->count ? i : 0;
	}
};

// The program writes into its own code. What is left of the running block may be old now: all of it becomes "the block ends here".
inline void Cpu::changed(u32 a, u32 n) {
	epoch_++; const Block &b = blocks_[running_]; if (!running_ || a >= b.at + b.size || a + n <= b.at) return;
	for (Op *o = &ops_[b.first];; o++) { const bool last = o->run == &Blocks::end; o->run = &Blocks::end; if (last) break; } at_[b.at - code_] = 0;
}

// Waiting for the display: in al,dx; test or and al,n; jz or jnz back to the first. How many instructions are done at once, because the port says the same for so long.
inline u64 Cpu::poll(u64 count) {
	const u8 *p = &mem[eip]; if (p[0] != 0xec || (p[1] != 0xa8 && p[1] != 0x24) || (p[3] & 0xfe) != 0x74 || p[4] != 0xfb) return 0;
	const u16 port = (u16)r[EDX]; const u64 n = std::min(count, steady(port)) / 3; if (!n) return 0; const u8 is = (u8)port_in(port, 1), v = is & p[2]; if (!v != (p[3] == 0x74)) return 0;
	set<u8>(EAX, p[1] == 0x24 ? v : is); logic<u8>(v); return 3 * n;
}

inline void Cpu::run(u64 count, bool rest) {
	if (rest && round_) { executed += count; owed_ += count; return; }
	stop = false; epoch_++; look_flat(); fk_ = 0; if (noting_) noting(false); constexpr u32 NOWHERE = ~0u; // both only after a fault
	u32 mark = rest ? eip : NOWHERE, was[8]; memcpy(was, r, 32); u64 begin = executed, window = 1000; std::vector<u8> all;
	while (count) {
#ifdef CPU_TRACE
		u32 a = eip; bool was_real = real; step(); ++executed; --count; if (stop) break;
		if (was_real || eip - a > 32) { ring_[ring_n_++ & 255] = { a, was_real ? (u32)sel[CS] << 16 | eip : eip, r[ESP], r[EAX] }; if (!was_real && !real && eip < 0x400000 && (eip < 0x7000 || eip >= 0x8000) && a > 0x400000) throw Fault("jump into nothing"); }
		continue;
#endif
		if (const u32 i = flat_ ? Blocks::find(*this, eip) : 0) {
			const Block &b = blocks_[i]; if (b.count > count) { settle(); while (count && !stop) step(), ++executed, --count; break; } // the last few
			running_ = i; op_eip_ = eip; const Op *o = &ops_[b.first]; const int n = o->run(*this, o); executed += n; count -= n;
		} else {
			settle(); still_ = false; const bool port = flat_ && eip - code_ + 8 < code_n_ && (mem[eip] & 0xf4) == 0xe4; if (const u64 n = port ? poll(count) : 0) { executed += n; count -= n; continue; }
			step(); ++executed; --count; if (stop) break;
		}
		// Is the program waiting? When it comes back to a place with the same registers, the round after that is watched: if it leaves everything as it was, so will all others.
		if (eip == mark && !memcmp(was, r, 32)) {
			if (!noting_) { all = registers(); noting(true); begin = executed; continue; }
			const bool same = still_ && registers() == all && as_before(); noting(false); mark = NOWHERE;
			if (same) { round_ = executed - begin; owed_ = count; executed += count; return; }
		} else if (executed - begin > window && mark != NOWHERE) { if (noting_) noting(false); mark = eip; memcpy(was, r, 32); begin = executed; window *= 2; }
	}
	settle(); if (noting_) noting(false);
}
