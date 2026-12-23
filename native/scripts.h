// Corrects mistakes in the original's scripts (SCRIPTS in fixes.h) when the game runs one. The files stay as they are.
// Then deadline.h may change it too. The first bytes of the function that runs a script are replaced by "int 0xfa", which calls hook().
#pragma once
#include <cstring>
#include <functional>
#include <string>
#include "fixes.h"

template <class M> class Scripts {
	using u8 = uint8_t; using u32 = uint32_t;
	static constexpr u32 AT = 0x400000 + 0x54210; static constexpr u8 WAS[2] = { 0x53, 0x51 }; // push ebx; push ecx
	enum { A, C, D, B };
	M &m; bool hooked_ = false;

	static u8 *find(u8 *from, u8 *end, const char *what, size_t n) { for (; end - from >= (ptrdiff_t)n && (from = (u8 *)memchr(from, what[0], end - from - n + 1)); from++) if (!memcmp(from, what, n)) return from; return nullptr; }

public:
	std::function<void(const std::string &)> heard; // told each script the game runs, as it is in the files
	explicit Scripts(M &machine) : m(machine) {}
	void insert() { if (!hooked_ && !memcmp(&m.mem[AT], WAS, 2)) m.mem[AT] = 0xcd, m.mem[AT + 1] = 0xfa, hooked_ = true; } // only the known code
	void remove() { if (hooked_) memcpy(&m.mem[AT], WAS, 2), hooked_ = false; }
	void reset() { hooked_ = false; insert(); } // after the memory was replaced
	void hook() {
		m.push(m.r[B]); m.push(m.r[C]); if (!m.r[A] || m.r[A] >= m.mem.size()) return;
		u8 *text = &m.mem[m.r[A]], *end = (u8 *)memchr(text, 0, &m.mem[0] + m.mem.size() - text); if (!end) return;
		if (heard) heard(std::string((const char *)text, end - text));
		for (auto &f : SCRIPTS) { size_t n = strlen(f.was), k = strlen(f.now); if (u8 *p = find(text, end, f.was, n)) memcpy(p, f.now, k), memset(p + k, ' ', n - k); }
		m.r[A] = m.deadline.script(m.r[A], std::string((const char *)text, end - text));
	}
};
