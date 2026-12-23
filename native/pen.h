// Text and icons on a page of the original's menus, drawn by its own functions. For notes.h and crew.h.
#pragma once
#include <algorithm>
#include <cstdint>
#include <string>

template <class M> struct Pen {
	using u32 = uint32_t; using s16 = int16_t;
	static constexpr u32 S = 0x400000;
	static constexpr u32 ICONS = 0x155d0d;
	M &m;
	explicit Pen(M &machine) : m(machine) {}

	int language() const { return std::clamp((int)m.template rd<s16>(S + 0x128f98), 0, 2); } // English, German, French
	void colour() { m.invoke(0x2f8d0, 0xe); }
	static bool inside(int x, int y) { return x >= 0 && y >= 0 && x < 600 && y < 460; } // the original crashes on text that is off the screen
	void write(int x, int y, const std::string &text) { if (inside(x, y) && !text.empty()) m.invoke(0x318c0, m.scratch(text), x, y); }
	u32 picture(u32 file, int a, int b, int c = -1) { const u32 N = ~0u; u32 id = m.invoke(0x7baeb, S + file, a, b, c, { N, N, N, N, N, N, N }); return id == N ? 0 : m.invoke(0x80920, id, N, N, N, { N, N, N, N, N, N }); }
	void show(int x, int y, u32 sprite) { if (sprite && inside(x, y)) m.invoke(0x934a0, x, y, sprite, m.invoke(0x7dcf0)); }
	void icon(int x, int y, int number) { show(x, y, picture(ICONS, 5, number, 0)); }
};
