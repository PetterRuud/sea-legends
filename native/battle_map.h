// The map of a battle (F8), for "New graphics", which draws it anew: what it shows now, read from the lists of the game. The original goes on drawing its own
// underneath, so that saved games, fades and turning the new graphics off need nothing. On a wide screen the new map shows more of the world at both sides, and
// its panel stands further to the right. Then the mouse is moved to where the original has the same thing. What only the new map shows the original has no place
// for: there HOOKS tell the game the real one. They are replaced by "int 0xf1", which calls hook(). Addresses are the documented ones.
#pragma once
#include <algorithm>
#include <cstring>
#include <vector>

template <class M> class BattleMap {
	using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t; using s16 = int16_t; using s32 = int32_t;
	static constexpr u32 S = 0x400000; enum { A, C, D, B, SP, BP, SI, DI };
	struct Hook { u32 at; std::vector<u8> was; };
	inline static const Hook HOOKS[] = {
		{ 0x64950, { 0x53, 0x51 } },                   // what lies at a point
		{ 0x64830, { 0x56, 0x83, 0xec, 0x1c } },       // which way it is from a ship to a point
		{ 0x66b70, { 0x53, 0x51 } },                   // the mouse has moved
		{ 0x67f3b, { 0xbf, 0x01, 0x00, 0x00, 0x00 } }, // the right button begins a square
		{ 0x67fb2, { 0x31, 0xff } },                   // and ends it
		{ 0x671a0, { 0x53, 0x51 } },                   // the map is made as large as the square
		{ 0x66fc0, { 0x53, 0x51 } },                   // the chosen ship blinks
		{ 0x64720, { 0x53, 0x51 } },                   // the menu of orders beside it
	};

public:
	enum { W = 640, H = 480, LEFT = 27, RIGHT = 453, MIDDLE = 239, PANEL = 454 }; // the square of the map, the pixel its centre is at, and where the panel begins
	// Ships, forts, boats and houses. x, y: in the world, 2048 to one place of the land; kind as in the lists of the game: up to 9 ships, 10 to 12 forts, 13 a boat, 14 a house; turn: 0
	// to 15, from north to the right; size: percent; country: 6 is ours; captain: 0 is the player; house: its kind.
	struct Thing { s32 x, y, kind, turn, size, big, country, captain, house; };
	struct Box { s32 x, y, right, bottom; };
	// Places on the screen are those of the original, but the square being drawn has those of the new map. hover, chosen: numbers of things, or -1. light: 256 when the picture is not faded.
	// flag: the one on the scroll; buttons: 1 is pressed, 2 not possible now; in the order of BUTTONS.
	struct View {
		s32 on = 0, light = 256, land = -1, x = 0, y = 0, scale = 200, home_x = 0, home_y = 0, west = 0, east = 0, south = 0, north = 0, wind = 0, mark_x = -1, mark_y = -1, hover = -1, chosen = -1, blink = 0;
		Box square = {}, label = {}, menu = {}; s32 menu_by = 0, pointer_x = 0, pointer_y = 0, pointer_w = 0, pointer_h = 0, flag = 0, buttons[6] = {}; std::vector<Thing> things; std::vector<u8> pointer;
	};
	View view;

	explicit BattleMap(M &machine) : m(machine) {}
	bool wanted() const { return more_ >= 0; }
	// more: how many pixels of the original wider the new map is at each side, or -1 when there is none.
	void set(int more) { remove(); more_ = std::min(more, 1000); if (more_ < 0) view = {}; insert(); }
	void insert() { // Leaves the code alone when it is not the known one, or when the game is just in the middle of one of the places.
		if (hooked_ || more_ <= 0) return; for (auto &h : HOOKS) if (m.eip > S + h.at && m.eip < S + h.at + h.was.size() || memcmp(&m.mem[S + h.at], h.was.data(), h.was.size())) return;
		for (auto &h : HOOKS) { memset(&m.mem[S + h.at], 0x90, h.was.size()); m.mem[S + h.at] = 0xcd; m.mem[S + h.at + 1] = 0xf1; } hooked_ = true;
	}
	void remove() { if (!hooked_) return; for (auto &h : HOOKS) memcpy(&m.mem[S + h.at], h.was.data(), h.was.size()); hooked_ = false; }
	void reset() { hooked_ = false; view = {}; sent_ = {}; for (auto &q : sent_all_) q = {}; from_ = to_ = {}; held_ = NONE; insert(); } // after the memory was replaced

	// Looks at a picture without the pointer; that is given apart: its place, its picture and the colours.
	template <class P> void take(const std::vector<u8> &px, int w, int h, const P &pointer, const u8 *palette) {
		if (more_ < 0) return; insert(); const int is = w == W && h == H && hooked_ == more_ > 0 && border(px) ? open() : -1;
		if (is == 1) read(); else if (is || !view.on) { if (view.on) view = {}; return; } // once it is closed, its picture stays for a moment
		int sum = 0; for (int i = 0; i < 768; i++) sum += palette[i]; view.light = std::min(256, sum * 256 / 23060); view.pointer.clear(); view.pointer_w = view.pointer_h = 0; if (pointer.empty()) return;
		int l = W, t = H, r = 0, b = 0; for (auto &c : pointer) l = std::min(l, c.x), r = std::max(r, c.x + 1), t = std::min(t, c.y), b = std::max(b, c.y + 1);
		view.pointer_x = l + sent_.by; view.pointer_y = t; view.pointer_w = r - l; view.pointer_h = b - t; view.pointer.assign((size_t)4 * (r - l) * (b - t), 0);
		for (auto &c : pointer) { u8 *p = &view.pointer[4 * ((c.y - t) * (r - l) + c.x - l)]; for (int k = 0; k < 3; k++) p[k] = (u8)(palette[3 * c.colour + k] * 255 / 63); p[3] = 255; }
	}

	// Where the original has what the new map shows at this place, and how far that is to the left of it.
	int mouse(int x, int y, bool down, int &by) {
		by = 0; if (!view.on || more_ <= 0) { held_ = NONE; return x; }
		// The menu of orders is drawn beside its ship, which is not where the original has it. It may open while the button is down.
		const Box &b = view.menu; const int left = b.x + view.menu_by, right = b.right + view.menu_by; const bool beside = b.right > b.x && y >= b.y - 10 && y <= b.bottom + 10;
		int at = beside && x >= left - 10 && x <= right + 10 ? MENU : held_; if (at == NONE) at = x >= PANEL + more_ ? ASIDE : MAP; held_ = down ? at : NONE;
		if (at == MENU) by = view.menu_by; else if (at == ASIDE) by = more_; else if (x < LEFT - more_) by = -more_; else if (x < LEFT) by = x - LEFT; else if (x > RIGHT) by = std::min(x - RIGHT, more_);
		int to = std::clamp(x - by, 0, W - 1); by = std::min(by, x - to);
		if (at != MENU && beside && view.menu_by && to >= b.x - 10 && to <= b.right + 10) to = x < left ? b.x - 12 : b.right + 12, by = x - to; // the original has the menu there, but one does not see it there
		return to;
	}
	int by() const { return sent_.by; }
	// The mouse driver of the game is called now. It puts this in its list.
	void sent(int x, int y, int by) { sent_ = { x, y, by }; const u32 i = get<u32>(0xd0d4c); if (i < 80) sent_all_[i] = sent_; }

	void hook() {
		const u32 at = m.eip - 2 - S; auto both = [&] { m.push(m.r[B]); m.push(m.r[C]); }; auto go = [&](u32 to) { m.eip = S + to; };
		if (at == 0x64950) { m.r[A] += offset((s32)m.r[A], (s32)m.r[D]); return both(); }
		if (at == 0x64830) { m.r[B] += offset((s32)m.r[B], (s32)m.r[C]); m.push(m.r[SI]); m.r[SP] -= 0x1c; return go(at + 4); }
		if (at == 0x66b70) { if (get<u32>(0x1532ac)) draw((s16)m.r[A] + offset((s16)m.r[A], (s16)m.r[D]), (s16)m.r[D]); return both(); }
		if (at == 0x67f3b) { from_ = to_ = { (s32)m.r[A] + offset((s32)m.r[A], (s32)m.r[SI]), (s32)m.r[SI] }; m.r[DI] = 1; return go(at + 5); }
		if (at == 0x67fb2) { if (outside()) put<s32>(0x15329c, from_.x), put<s32>(0x1532a4, from_.y), put<s32>(0x1532a0, to_.x), put<s32>(0x1532a8, to_.y); m.r[DI] = 0; return; }
		if (at == 0x671a0) { // the original shows how the square grows; it cannot when part of that is not in its picture
			both(); if (!outside()) return; m.push(m.r[D]); m.push(m.r[SI]); m.push(m.r[DI]); m.push(m.r[BP]); m.r[SP] -= 0x14; for (u32 a : { 0x15329c, 0x1532a0, 0x1532a4, 0x1532a8 }) put<s32>(a, MIDDLE);
			const int old = get<s16>(0xce2d8), scale = old * std::abs(to_.x - from_.x) / (RIGHT - LEFT); if (scale < 20) return go(0x6737b);
			const s32 most = 0xc7060 - scale * 427 / 2; auto within = [&](s32 v) { return std::clamp(v, -most, most); };
			put<s32>(0x153270, within(get<s32>(0x153270) + ((from_.x + to_.x) / 2 - MIDDLE) * old)); put<s32>(0x153274, within(get<s32>(0x153274) + (MIDDLE - (from_.y + to_.y) / 2) * old)); put<s16>(0xce2d8, (s16)scale); put<s16>(0xce2da, (s16)scale); return go(0x67376);
		}
		if (at == 0x66fc0) { if (chosen_by() && !get<u32>(0x153280)) { blink_ = !blink_; m.eip = m.pop(); return; } return both(); }
		if (at == 0x64720) { // far to the right the original has no room for long lines, so its own menu is further to the left, and not over the buttons
			const int x = (s16)m.r[A], by = chosen_by(), to = by < 0 ? x - by : x > 400 ? 230 : x; menu_by_ = by < 0 ? by : std::min(x + by, 440 + more_) - to; m.r[A] = (u32)to; return both();
		}
		throw Fault("int 0xf1");
	}

private:
	static constexpr s32 BUTTONS[] = { 0, 5, 6, 7, 8, 9 }; // as the game numbers them: exit, left, right, up, down, back to our ship
	enum { NONE, MAP, ASIDE, MENU }; struct Sent { int x = 0, y = 0, by = 0; }; struct Point { s32 x = 0, y = 0; };
	M &m; int more_ = -1, held_ = NONE, menu_by_ = 0; bool hooked_ = false, blink_ = false; Sent sent_, sent_all_[80]; Point from_, to_;
	template <class T> T at(u32 a) const { T v{}; if ((size_t)a + sizeof(T) <= m.mem.size()) memcpy(&v, &m.mem[a], sizeof(T)); return v; }
	template <class T> T get(u32 a) const { return at<T>(S + a); }
	template <class T> void put(u32 a, T v) { memcpy(&m.mem[S + a], &v, sizeof(T)); }

	// Parts of the frame round the map, which are always the same: something may lie on some of them.
	static bool border(const std::vector<u8> &px) {
		static constexpr struct { int x, y; u32 sum; } PARTS[] = { { 40, 464, 0x006d9b43 }, { 140, 464, 0x56dfcc65 }, { 240, 464, 0xc52e688f }, { 340, 464, 0xcf658fea }, { 500, 464, 0xae852e9c }, { 600, 464, 0xc7300067 }, { 3, 100, 0x5d4dca24 }, { 3, 330, 0xe8747659 } };
		int n = 0; for (auto &p : PARTS) { u32 h = 2166136261u; for (int y = 0; y < 8; y++) for (int x = 0; x < 16; x++) h = (h ^ px[(p.y + y) * W + p.x + x]) * 16777619u; n += h == p.sum; } return n >= 5;
	}
	// 1 while the function of the map gets the keys and the mouse; 2 when something else lies over it, which has to be seen; 0 when it is closed.
	int open() const {
		const int top = get<s16>(0x1bc56a); if (top > 4 || !get<u32>(0x15326c)) return 0;
		for (int i = top; i >= 0; i--) { const u32 a = get<u32>(0x1bc56e + 4 * i); if (a && at<u32>(a + 0xde) == S + 0x673f0) return i == top ? 1 : 2; } return 0;
	}
	void read() {
		View &v = view; v.on = 1; v.land = (int)get<u32>(0xccda8) - 7137; v.x = get<s32>(0x153270); v.y = get<s32>(0x153274); v.scale = std::max<int>(get<s16>(0xce2d8), 1); v.home_x = get<s32>(0x153278); v.home_y = get<s32>(0x15327c);
		v.west = get<s32>(0x14e41c); v.east = get<s32>(0x14e414); v.south = get<s32>(0x14e418); v.north = get<s32>(0x14e410); v.wind = get<s32>(0x1296d0); v.mark_x = get<s32>(0x153670); v.mark_y = get<s32>(0x153674);
		v.hover = get<s32>(0xce2c8); v.chosen = get<s32>(0xce2cc); v.blink = chosen_by() ? blink_ : get<s32>(0x153280) != 0; v.label = v.menu = v.square = {};
		if (get<u32>(0x1532ac)) v.square = outside() ? Box{ from_.x, from_.y, to_.x, to_.y } : Box{ get<s32>(0x15329c), get<s32>(0x1532a4), get<s32>(0x1532a0), get<s32>(0x1532a8) };
		if (const int n = get<s16>(0x153164 + 0x80); v.hover >= 0 && n >= 0 && n < 32) { const u32 a = get<u32>(0x153164 + 4 * n); if (a) v.label = { at<s16>(a), at<s16>(a + 2), at<s16>(a + 4), at<s16>(a + 6) }; }
		if (const u32 a = get<u32>(0x153298); a && get<u32>(0x153288)) v.menu = { at<s16>(a + 5), at<s16>(a + 7), at<s16>(a + 9), at<s16>(a + 11) }; v.menu_by = more_ > 0 ? menu_by_ : 0;
		const u32 level = get<u32>(0x1bc56e + 4 * std::clamp<int>(get<s16>(0x1bc56a), 0, 4)); for (int i = 0, n = std::clamp<int>(at<s16>(level + 2), 0, 16); i < n; i++) { const u32 a = at<u32>(level + 0x18 + 4 * i); for (int k = 0; k < 6; k++) if (at<u8>(a + 11) == BUTTONS[k]) v.buttons[k] = at<s16>(a + 9); }
		v.flag = variable("hero_flag");
		v.things.clear(); const u32 list = get<u32>(0x15326c), data = at<u32>(list), all = std::min<u32>(at<u32>(list + 8), 200);
		for (u32 i = 0; i < all; i++) {
			const u32 a = data + 45 * i, info = at<u32>(a + 0x1c); v.things.push_back({ at<s32>(a + 8), at<s32>(a + 12), at<u8>(info + 0x33), at<s32>(a + 0x10), at<s32>(a + 0x14), at<s32>(a + 0x18), at<u8>(info + 0x2c), at<s16>(info + 0x2d), at<s16>(info + 0x36) });
		}
	}

	// A variable of the scripts.
	s32 variable(const char *name) const {
		const u32 list = get<u32>(0x14e684), data = at<u32>(list), all = std::min<u32>(at<u32>(list + 8), 20000); const size_t n = strlen(name) + 1; if (!list || !data) return 0;
		for (u32 i = 0, a = data; i < all && (size_t)a + 0x24 <= m.mem.size(); i++, a += 0x24) if (!memcmp(&m.mem[a], name, n)) return at<s32>(a + 0x20); return 0;
	}
	// How far the mouse really was from the place an event of the game has.
	int offset(int x, int y) const {
		if (const u32 i = get<u32>(0xd0d50) - 1; i < 80 && sent_all_[i].x == x && sent_all_[i].y == y) return sent_all_[i].by; return sent_.x == x && sent_.y == y ? sent_.by : 0;
	}
	// How far the chosen ship is outside the original's map.
	int chosen_by() const {
		const u32 list = get<u32>(0x15326c); const s32 i = get<s32>(0xce2cc); if (more_ <= 0 || !list || i < 0 || (u32)i >= at<u32>(list + 8)) return 0; const s32 x = at<s32>(at<u32>(list) + 45 * i); return x - std::clamp<s32>(x, LEFT, RIGHT);
	}
	bool outside() const { return more_ > 0 && (std::min(from_.x, to_.x) < LEFT || std::max(from_.x, to_.x) > RIGHT); }
	void draw(int x, int y) { // as 0x66b70 does, but on the whole of the new map
		y = std::clamp<int>(y, LEFT, RIGHT); const int right = x >= from_.x, down = y >= from_.y; int side = std::max(std::abs(x - from_.x), std::abs(y - from_.y)); if (!side) return;
		side = std::min({ side, right ? RIGHT + more_ - from_.x : from_.x - LEFT + more_, down ? RIGHT - from_.y : from_.y - LEFT }); to_ = { from_.x + (right ? side : -side), from_.y + (down ? side : -side) };
	}
};
