// What a click at the pointer's place would hit, if there is text to be clicked: "New graphics" shows that the pointer is over it, which the original does only in a few places. Read from the
// game's own windows, menus and answers, with the same tests as its own (documented addresses: 0x93e50 buttons, 0x334c0 rows of the menu pages, 0xa3190 lists, 0x5a3a0 answers). Nothing of the
// game runs for it, and nothing of it is changed.
#pragma once
#include "cpu.h"
#include <algorithm>
#include <cstring>
#include <vector>

struct Target { int kind = 0, x = 0, y = 0, w = 0, h = 0; }; // a Hover::Kind and its part of the 640x480 picture

template <class M> class Hover {
	static constexpr u32 S = 0x400000;
	static constexpr u32 TOP = 0x1bc56a, WINDOWS = 0x1bc56e;                    // the windows that are open, the last one gets the mouse
	static constexpr u32 PAGE = 0x364c0, COLUMN = 0xcc54c, COLUMN_SIZE = 0x2e; // what a window with a menu page calls, and its two columns
	static constexpr u32 ONE_COLUMN = 0x1352ec, PRESSED = 0x13525e;             // whether there is only the left one; for each the row the mouse button went down on
	static constexpr u32 FONT = 0x1bbd88, ANSWERS = 0x14f808, TEXTS = 0x14f7e4; // the letters now; the answers of a conversation, how many and their texts
	static constexpr u32 SAVED = 0x14e918, WAITS = 0x5aa78, WAITS_END = 0x5ae62; // what the box with the answers covers; where the game waits for one
	static constexpr int ROWS = 12, HEAD = 100;
	static constexpr double CALM = 60; // ms without a change of the colours, else it is a fade
	M &m; int bright_ = -1; double changed_ = -1e9; std::vector<int> ends_; int box_[4] = {}; // the rows of the answers and the box they are in

	bool in(u32 at, u32 size) const { return at >= S && at < M::HEAP_END - size; }
	int s(u32 at) const { return (s16)m.template rd<u16>(at); }
	u32 u(u32 at) const { return m.template rd<u32>(at); }

	// A button lies on the part of the screen it covers, which the game keeps with its corners.
	Target button(u32 b, int x, int y) const {
		if (!in(b, 0x1f) || s(b + 9) == 2) return {}; const u32 under = u(b + 0xf); if (!in(under, 8)) return {};
		const int l = s(b + 5), t = s(b + 7), w = s(under + 4) - s(under), h = s(under + 6) - s(under + 2); return x >= l && y >= t && x < l + w && y < t + h ? Target{ BUTTON, l, t, w, h } : Target{};
	}
	// A list with a chosen row, as that of the saved games. The chosen one stays as it is.
	Target list(u32 b, int x, int y) const {
		if (!in(b, 0x1cf) || !s(b + 0xd) || !in(u(S + FONT), 4)) return {}; const int l = s(b + 5), t = s(b + 7), w = s(b + 9), h = s(b + 0xb), step = s(u(S + FONT) + 2) + 1, first = (int)u(b + 0x1f);
		if (step < 2 || x < l || x >= l + w || y < t + 3 || y >= t + h - 3) return {}; const int i = (y - t - 3) / step, row = i + first;
		return i < (int)u(b + 0x1b) && row < (int)u(b + 0x17) && row != (int)u(b + 0x23) ? Target{ ROW, l, t + 3 + i * step, w, step } : Target{};
	}
	// A row of a menu page or its head, which leads back. Neither the chosen row nor the head of the first page does anything.
	Target column(int c, int x, int y, bool held) const {
		const u32 q = S + COLUMN + c * COLUMN_SIZE; const int l = s(q), top = s(q + 0x1a), w = s(q + 4), high = s(q + 0x1e), step = high + s(q + 0x1c); if (step <= 0 || x < l || x > l + w || y < top || y > s(q + 2) + s(q + 6)) return {};
		const int i = (y - top) / step, first = s(q + 0x20), row = i ? first + i - 1 : HEAD; if (i > ROWS || (i && row >= s(q + 0x22)) || (held && row != s(S + PRESSED + 2 * c))) return {};
		if (i ? row == s(q + 0x24) : !in(u(q + 0x26), 2) || s(u(q + 0x26)) == 2) return {}; return { i ? ROW : HEADING, l, top + i * step, w, high };
	}
	// The game asks in a loop of its own and has the ends of the rows on its stack: they are found by where the functions it calls while it waits return to.
	Target answer(int x, int y) {
		const int n = s(S + ANSWERS), saved = s(S + SAVED + 0x80); const u32 under = n > 0 && n <= 8 && saved >= 0 && saved < 31 ? u(S + SAVED + 4 * saved) : 0; if (!in(under, 8)) { ends_.clear(); return {}; }
		int box[4]; for (int i = 0; i < 4; i++) box[i] = s(under + 2 * i); if (memcmp(box, box_, sizeof box)) ends_.clear(), memcpy(box_, box, sizeof box);
		const u32 sp = m.stack(); for (u32 at = sp; at < sp + 0x400 && in(at, 0x100); at += 4) if (const u32 v = u(at) - S; v >= WAITS && v < WAITS_END && (int)u(at + 0x4c) == box[1]) { ends_.resize(n + 1); for (int i = 0; i <= n; i++) ends_[i] = (int)u(at + 0x4c + 4 * i); break; }
		if ((int)ends_.size() != n + 1 || x < box[0] || x > box[2]) return {};
		for (int i = 0; i < n; i++) if (y >= ends_[i] && y <= ends_[i + 1] && u(S + TEXTS + 4 * i)) return { ANSWER, box[0], ends_[i], box[2] - box[0], ends_[i + 1] - ends_[i] }; return {};
	}

public:
	enum Kind { NONE, BUTTON, ROW, HEADING, ANSWER }; // a button that may have a word or a picture; a row of a list; the head of a menu page; an answer in a conversation, which the original marks with another colour
	explicit Hover(M &machine) : m(machine) {}
	// For a picture of 640x480 with the pointer at x, y. Nothing in a fade, and while a mouse button is held only what it went down on.
	Target look(int x, int y, bool held) {
		int sum = 0; for (int i = 0; i < 768; i++) sum += m.palette()[i]; if (sum != bright_) bright_ = sum, changed_ = m.ms(); if (m.ms() < changed_) changed_ = -1e9; if (m.ms() - changed_ < CALM) return {};
		if (const Target a = answer(x, y); a.kind || !ends_.empty()) return a;
		const int top = (int)u(S + TOP); if (top < 0 || top > 31) return {}; const u32 w = u(S + WINDOWS + 4 * top); if (!in(w, 0xee) || !s(w) || s(w + 0xd6) != -1) return {};
		const int pressed = s(w + 0x16); for (int i = 0, n = std::min((int)u(w + 2), 20); i < n; i++) if (const Target b = button(u(w + 0x18 + 4 * i), x, y); b.kind && (held ? i == pressed : pressed == -1)) return b;
		if (pressed != -1) return {}; if (!held) for (int i = 0, n = std::min((int)u(w + 0x12), 5); i < n; i++) if (const Target l = list(u(w + 0x90 + 4 * i), x, y); l.kind) return l;
		if (u(w + 0xde) == S + PAGE) for (int c = 0; c < (s(S + ONE_COLUMN) == 1 ? 1 : 2); c++) if (const Target r = column(c, x, y, held); r.kind) return r; return {};
	}
};
