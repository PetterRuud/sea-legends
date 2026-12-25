// Finds the papers and maps that fill the screen (letter, ship's log, treasure maps, the book at the start, the map of the sea) and what lies on top of them, so that new
// ones can be drawn there. Like icons.h it looks at the colour numbers of the finished picture, which stay the same while it fades, and changes nothing.
// What lies on the map of the sea is known from the game's memory, but only told when the screen shows it too: whatever is not explained stays in front as the original's.
// A voyage is drawn over a battle's world and has no page of its own: the world is kept from before the chart is drawn on it. HOOKS are "int 0xf0", which calls hook().
#pragma once
#include "texts.h"
#include <memory>
#include <string>

template <class M> class Papers {
	using s16 = int16_t; static constexpr u32 S = 0x400000; static constexpr int W = 640, H = 480;
public:
	// TOWN: what is its country (0 none, 1 pirates, 2 England, 3 Spain, 4 the Dutch, 5 France, 6 the hero's), x and y its middle. SHIP: the player's own, x and y its middle.
	// SIGN: own marks and those of battles, what is 0-5 for the flags, with x and y the foot of the pole, 6 a battle lost, 7 won, with the middle. BUTTON: what is 0 exit, 1 map,
	// 2 marks, and 4 more while it is pressed. SCROLL and FRAME (the framed picture beside a town or ship): what of a frame is the number of the town and 256 times its country, or 100 and the kind of ship.
	enum Kind { TOWN, SHIP, SIGN, BUTTON, SCROLL, FRAME };
	struct Mark { int kind, what, x, y, w, h; };
	static constexpr u8 ON_TOP = 255, FRAMED = 128;
	// front: for each pixel ON_TOP where something else is in front, FRAMED for the framed picture. text: the name of the town that is pointed at, or the date of a voyage.
	// A voyage is 320x200 and has the name "voyage"; way: its places, in pixels of that.
	struct Page { std::string name; int w = W, h = H; float tint[3] = { 1, 1, 1 }; std::vector<Mark> marks; std::vector<std::pair<int, int>> way; std::string text; std::vector<u8> front; };
	std::shared_ptr<const Page> page; bool changed = false; // what the last picture has, or nothing; since somebody last put this back

private:
	struct Paper { std::string name; std::vector<u8> px; u32 count[256] = {}; u8 colours[768] = {}; };
	struct Sprite { int w = 0, h = 0; std::vector<u8> px; };
	struct Area { int x0, y0, x1, y1; }; struct State { std::vector<Mark> marks; std::vector<Area> areas; int pointed = -1; std::string name; };
	M &m; std::vector<Paper> papers_; std::vector<std::pair<std::string, Sprite>> sprites_; State last_; int at_ = -1, held_ = 0;

	template <class T> T get(u32 at) const { T v{}; if ((size_t)S + at + sizeof(T) <= m.mem.size()) memcpy(&v, &m.mem[S + at], sizeof(T)); return v; }
	const Sprite *sprite(const std::string &name) const { for (auto &s : sprites_) if (s.first == name) return &s.second; return nullptr; }
	const Sprite *picture(const Mark &k) const {
		static const char *BUTTONS[] = { "exitbut", "mapbut", "infobut" };
		return k.kind == TOWN ? sprite("town" + std::to_string(k.what)) : k.kind == SHIP ? sprite("ship") : k.kind == SIGN ? sprite("sign" + std::to_string(k.what)) : k.kind == BUTTON ? sprite(BUTTONS[k.what & 3] + std::to_string(k.what >> 2)) : nullptr;
	}
	static int same(const std::vector<u8> &a, const std::vector<u8> &b, int step = 1) { int n = 0; for (int y = 0; y < H; y += step) { const u8 *p = &a[y * W], *q = &b[y * W]; int row = 0; for (int x = 0; x < W; x++) row += p[x] == q[x]; n += row; } return n; }
	static int least(const Paper &p) { return p.name.compare(0, 5, "trmap") ? W * H / 2 : W * H * 9 / 10; } // some treasure maps are like others, and nothing lies on them
	static bool is_map(const std::string &name) { return name == "map0" || name == "map1"; }

	// The marks from the bottom to the top, as in 0x5f8a0, and what the game has put away behind the scrolls and the framed picture (0x8c7a0).
	State look() const {
		State s; s.marks.push_back({ SHIP, 0, get<s16>(0xcd6a0), get<s16>(0xcd6a2), 0, 0 }); const int n = std::clamp<int>(get<s16>(0x151280), 0, 32);
		for (int i = 0; i < n; i++) { const u32 at = 0x150160 + 137 * i; s.marks.push_back({ SIGN, (int)get<u32>(at + 4) - 12, get<s16>(at), get<s16>(at + 2), 0, 0 }); }
		for (int i = 0; i < 20; i++) { const u32 at = 0x151318 + 386 * i; s.marks.push_back({ TOWN, (int)get<u32>(at + 0x17a), get<s16>(at), get<s16>(at + 2), 0, 0 }); }
		for (int i = 0; i < 3; i++) s.marks.push_back({ BUTTON, i, 520 + 34 * i, 437, 0, 0 });
		for (int i = 0, top = get<s16>(0x151304); i <= top && i < 32; i++) { const u32 at = get<u32>(0x151284 + 4 * i) - S; Area a = { get<s16>(at), get<s16>(at + 2), get<s16>(at + 4), get<s16>(at + 6) }; if (a.x0 >= 0 && a.y0 >= 0 && a.x1 > a.x0 && a.y1 > a.y0 && a.x1 <= W && a.y1 <= H) s.areas.push_back(a); }
		const int kind = get<s16>(0x15130a), one = get<s16>(0x151308);
		if (kind == 0 && one >= 0 && one < 20) { s.pointed = one + 256 * (int)get<u8>(0x151318 + 386 * one + 0x17a); for (u32 i = 0; i < 40; i++) { const u8 c = get<u8>(0x151318 + 386 * one + 4 + i); if (!c) break; s.name += (char)c; } } else if (kind == 1) s.pointed = 100 + get<s16>(0xcd6ae);
		return s;
	}
	static void draw(std::vector<u8> &to, const Sprite &s, int l, int t, std::vector<u8> *who = nullptr, u8 number = 0) {
		for (int y = std::max(0, -t); y < s.h && t + y < H; y++) for (int x = std::max(0, -l); x < s.w && l + x < W; x++) if (const u8 c = s.px[y * s.w + x]) { to[(t + y) * W + l + x] = c; if (who) (*who)[(t + y) * W + l + x] = number; }
	}
	static std::pair<int, int> corner(const Mark &k, const Sprite &s) { return k.kind == BUTTON ? std::pair{ k.x, k.y } : k.kind == SIGN && k.what < 6 ? std::pair{ k.x, k.y - s.h } : std::pair{ k.x - s.w / 2, k.y - s.h / 2 }; }
	void scroll(std::vector<u8> &to, const Area &a, const Sprite &up, const Sprite &down) const { // as in 0x62a40, without the words
		draw(to, up, a.x0, a.y0); draw(to, down, a.x0 + 9, a.y1 - down.h); for (int y = a.y0 + 12; y < a.y1 - 13; y++) for (int x = a.x0 + 9; x < a.x1 - 9; x++) to[y * W + x] = 0x30;
		for (int y = a.y0 + 13; y < a.y1 - 11; y++) to[y * W + a.x0 + 9] = 0x31;
	}
	// A dialog has some pixels with the same numbers as the page behind it: small holes in what is in front are filled.
	static void fill(std::vector<u8> &front) {
		int x0 = W, y0 = H, x1 = 0, y1 = 0; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) if (front[y * W + x] == ON_TOP) x0 = std::min(x0, x), x1 = std::max(x1, x), y0 = std::min(y0, y), y1 = std::max(y1, y);
		std::vector<u8> seen(W * H); std::vector<int> part;
		for (int y = y0 + 1; y < y1; y++) for (int x = x0 + 1; x < x1; x++) if (const int from = y * W + x; !front[from] && !seen[from]) {
			bool open = false; part.assign(1, from); seen[from] = 1;
			for (size_t i = 0; i < part.size(); i++) { const int at = part[i], px = at % W, py = at / W; if (px <= x0 || px >= x1 || py <= y0 || py >= y1) { open = true; continue; } for (int to : { at - 1, at + 1, at - W, at + W }) if (front[to] == FRAMED) open = true; else if (!front[to] && !seen[to]) seen[to] = 1, part.push_back(to); }
			if (!open && part.size() < 400) for (int at : part) front[at] = ON_TOP;
		}
	}
	// Puts the map together as the game would, with what is in s, and compares. Returns how many pixels are something else.
	int explain(const State &s, const Paper &paper, const std::vector<u8> &px, Page &out) const {
		const Sprite *up = sprite("scup"), *down = sprite("scdown"); std::vector<u8> over(W * H), e; // over: the number of the area on top, from 1
		std::vector<Mark> covers; for (size_t i = 0; i < s.areas.size(); i++) { const Area &a = s.areas[i]; for (int y = a.y0; y < std::min(H, a.y1 + 1); y++) memset(&over[y * W + a.x0], (int)i + 1, std::min(W, a.x1 + 1) - a.x0); }
		std::vector<Mark> marks; for (auto k : s.marks) { if (k.kind == BUTTON) { int most = -1, best = 0; for (int state : { 0, 4 }) { Mark o = k; o.what += state; const Sprite *p = picture(o); int n = 0; if (p) for (int y = 0; y < p->h && k.y + y < H; y++) for (int x = 0; x < p->w && k.x + x < W; x++) n += px[(k.y + y) * W + k.x + x] == p->px[y * p->w + x]; if (n > most) most = n, best = state; } k.what += best; } if (picture(k)) marks.push_back(k); }
		for (bool again = true; again;) { // a mark that is not to be seen is left out
			e = paper.px; std::vector<u8> who(W * H); for (size_t i = 0; i < marks.size(); i++) { const Sprite &p = *picture(marks[i]); auto [l, t] = corner(marks[i], p); draw(e, p, l, t, &who, (u8)(i + 1)); }
			std::vector<int> all(marks.size() + 1), right(marks.size() + 1); for (int i = 0; i < W * H; i++) if (who[i] && !over[i]) all[who[i]]++, right[who[i]] += px[i] == e[i];
			again = false; for (size_t i = marks.size(); i--;) if (right[i + 1] * 2 < all[i + 1]) marks.erase(marks.begin() + i), again = true;
		}
		out.front.assign(W * H, 0);
		for (size_t i = 0; i < s.areas.size(); i++) {
			const Area &a = s.areas[i]; const u8 number = (u8)(i + 1); std::vector<u8> with = e; int seen = 0, fits = 0, plain = 0; const bool wide = up && down && a.x1 - a.x0 == up->w + 9; if (wide) scroll(with, a, *up, *down);
			for (int y = a.y0; y < std::min(H, a.y1 + 1); y++) for (int x = a.x0; x < std::min(W, a.x1 + 1); x++) if (const int at = y * W + x; over[at] == number) seen++, fits += px[at] == with[at], plain += px[at] == e[at];
			if (wide && fits * 2 >= seen && fits > plain) { e.swap(with); covers.push_back({ SCROLL, 0, a.x0, a.y0, a.x1 - a.x0, a.y1 - a.y0 }); for (int y = a.y0; y < std::min(H, a.y1 + 1); y++) for (int x = a.x0; x < std::min(W, a.x1 + 1); x++) if (out.front[y * W + x] == FRAMED) out.front[y * W + x] = 0; }
			else if (!wide && plain * 4 < seen) { // the frame and, below and to the right of it, 5 pixels of its shadow
				covers.push_back({ FRAME, s.pointed, a.x0, a.y0, a.x1 - a.x0 - 4, a.y1 - a.y0 - 4 }); for (int y = a.y0; y < std::min(H, a.y1 + 1); y++) for (int x = a.x0; x < std::min(W, a.x1 + 1); x++) { const int at = y * W + x; if (x < a.x1 - 4 && y < a.y1 - 4) out.front[at] = FRAMED; else if (over[at] == number) e[at] = px[at]; }
			}
		}
		int left = 0; for (int i = 0; i < W * H; i++) if (out.front[i] != FRAMED && px[i] != e[i]) out.front[i] = ON_TOP, left++;
		out.marks = std::move(marks); out.marks.insert(out.marks.end(), covers.begin(), covers.end()); out.text = s.name; return left;
	}

public:
	explicit Papers(M &machine) : m(machine) {}
	bool on() const { return !papers_.empty(); }
	// For each a name (12 bytes), the number of bytes (32 bits) and those. A page that there is a new one for: its 256 colours (768 bytes) and 640x480 colour numbers. Or what the game draws
	// on the map of the sea: width, height (16 bits each) and the colour numbers of town0-6, ship, sign0-7, exitbut0-1, mapbut0-1, infobut0-1, scup, scdown. Nothing at all: no page is looked for.
	bool set(const std::vector<u8> &d) {
		papers_.clear(); sprites_.clear(); page = nullptr; last_ = {}; at_ = -1; changed = true;
		for (size_t at = 0; at < d.size();) {
			u32 n; bool ok = at + 16 <= d.size(); if (ok) memcpy(&n, &d[at + 12], 4), ok = at + 16 + n <= d.size() && n > 4; if (!ok) { papers_.clear(); return false; }
			const std::string name((const char *)&d[at], strnlen((const char *)&d[at], 12)); const u8 *p = &d[at + 16]; at += 16 + n;
			if (n == 768 + W * H) { papers_.emplace_back(); Paper &o = papers_.back(); o.name = name; memcpy(o.colours, p, 768); o.px.assign(p + 768, p + n); for (u8 c : o.px) o.count[c]++; continue; }
			Sprite s; s.w = p[0] | p[1] << 8; s.h = p[2] | p[3] << 8; if (n != 4 + (u32)s.w * s.h || s.w > W || s.h > H) { papers_.clear(); return false; } s.px.assign(p + 4, p + n); sprites_.push_back({ name, std::move(s) });
		}
		return true;
	}
	// Which page it is. px: the picture without the pointer, but still with its icons and text, for which the icons may need to know the page.
	void find(const std::vector<u8> &px, Icons &icons) {
		const int before = at_; if (at_ >= 0 && same(px, papers_[at_].px) < W * H * 9 / 10) at_ = -1;
		if (at_ < 0) { int most = 0; for (int i = 0; i < (int)papers_.size(); i++) if (same(px, papers_[i].px, 16) * 40 >= W * H) if (const int n = same(px, papers_[i].px); n >= least(papers_[i]) && n > most) most = n, at_ = i; } // a sixteenth of the rows first
		if (at_ != before || changed) icons.ground(at_ >= 0 && !least_known(papers_[at_].name) ? &papers_[at_].px : nullptr);
	}
	// Then what lies on it. px: without icons and text. False: the game has just changed something, and only a part of it has come to the screen: the picture before is better.
	bool take(const std::vector<u8> &px, const u8 *palette) {
		if (at_ < 0) { page = nullptr; last_ = {}; held_ = 0; return true; }
		const Paper &paper = papers_[at_]; auto p = std::make_shared<Page>(); p->name = paper.name; int left = 0;
		if (is_map(paper.name)) { State now = look(); left = explain(now, paper, px, *p); if (!last_.marks.empty() && left) { Page q = *p; if (const int n = explain(last_, paper, px, q); n < left) *p = std::move(q), left = n; else last_ = std::move(now); } else last_ = std::move(now); }
		else { p->front.resize(W * H); for (int i = 0; i < W * H; i++) if (px[i] != paper.px[i]) p->front[i] = ON_TOP, left++; }
		if (left > 1000) fill(p->front);
		if (left > 300 && held_ < 8 && page && page->w == W) { held_++; return false; } held_ = 0;
		u64 now[3] = {}, was[3] = {}; for (int c = 0; c < 256; c++) for (int k = 0; k < 3; k++) now[k] += (u64)paper.count[c] * palette[3 * c + k], was[k] += (u64)paper.count[c] * paper.colours[3 * c + k];
		for (int k = 0; k < 3; k++) p->tint[k] = was[k] ? std::min(2.f, (float)now[k] / was[k]) : 1; page = std::move(p); return true;
	}
	// The scroll with the hour and the name of the way out that is pointed at, in a town. The game uses the same as on the map of the sea, and remembers where the last one was. What covers it stays in front.
	void sign(const std::vector<u8> &px, const std::vector<u8> &ink, int (&at)[4], std::vector<u8> &front) const {
		const Sprite *up = sprite("scup"), *down = sprite("scdown"); const Area a = { get<s16>(0xce238), get<s16>(0xce23a), get<s16>(0xce23c), get<s16>(0xce23e) };
		if (!up || !down || a.x1 - a.x0 != up->w + 9 || a.y1 - a.y0 < up->h + down->h || a.x0 < 0 || a.y0 < 0 || a.x1 >= W || a.y1 >= H || front.size() != W * H) return;
		std::vector<u8> own(W * H); scroll(own, a, *up, *down); int seen = 0, fits = 0; const bool text = ink.size() == px.size();
		auto each = [&](auto f) { for (int y = a.y0; y <= a.y1; y++) for (int x = a.x0; x <= a.x1; x++) if (const int i = y * W + x; own[i]) f(i, text && ink[i]); };
		each([&](int i, bool letter) { if (!letter) seen++, fits += px[i] == own[i]; }); if (fits * 2 < seen) return;
		each([&](int i, bool letter) { front[i] = !letter && px[i] != own[i]; }); at[0] = a.x0; at[1] = a.y0; at[2] = a.x1 - a.x0; at[3] = a.y1 - a.y0;
	}
	static int paper(const u8 *palette, int k) { static constexpr int DAY[] = { 54, 54, 63 }; return palette[3 * 0x30 + k] * 256 / DAY[k]; } // how bright it is
	// The pointer is in front of everything.
	template <class C> void cover(const std::vector<C> &pointer) { if (!page || pointer.empty() || page->w != W) return; auto p = std::make_shared<Page>(*page); for (auto &c : pointer) p->front[c.y * W + c.x] = ON_TOP; page = std::move(p); }

	// --- voyages
private:
	static bool least_known(const std::string &name) { return name.compare(0, 5, "trmap") != 0; } // the icons know the others, or need not
	enum : u32 { WORLD = 0x5e45a, WAY = 0x5e480, DATE = 0x5e4fa, SHOWN = 0x5e528 };
	struct Hook { u32 at; u8 was[5]; }; static constexpr Hook HOOKS[] = { { WORLD, { 0xe8, 0x71, 0x29, 0xff, 0xff } }, { WAY, { 0xe8, 0x9b, 0xe4, 0xff, 0xff } }, { DATE, { 0xe8, 0xb1, 0x12, 0x02, 0x00 } }, { SHOWN, { 0xb8, 0x01, 0x00, 0x00, 0x00 } } };
	bool wanted_ = false, hooked_ = false, fresh_ = false, copying_ = false, sails_ = false; double since_ = 0; std::vector<u8> world_, whole_, screen_; Page now_, shown_; // world_: the picture without the chart; whole_: with it, as it went to the screen; copying_: it is on its way there
	void call(u32 to, u32 back) { m.r[4] -= 4; m.template wr<u32>(m.r[4], S + back); m.eip = S + to; }
	int variable(const char *name) const { // of the game's scripts
		const u32 list = get<u32>(0x14e684); if (!list) return 0; const u32 data = get<u32>(list - S) - S, n = get<u32>(list - S + 8); const size_t size = strlen(name) + 1; if (n > 5000) return 0;
		for (u32 i = 0; i < n; i++) if (!memcmp(m.ptr(S + data + 0x24 * i, 0x24), name, size)) return get<s32>(data + 0x24 * i + 0x20); return 0;
	}
	const u8 *surface() const { return m.ptr(get<u32>(0xf2558), 64000); }
	void way() { // as in 0x5c920
		now_ = {}; now_.name = "voyage"; now_.w = 320; now_.h = 200; int x = variable("startx"), y = variable("starty"); const int to_x = variable("mapx"), to_y = variable("mapy"), n = std::clamp<int>(get<s32>(0x14ff54), 0, 4000); const u32 list = get<u32>(0x14ff50) - S;
		now_.way.push_back({ x, y }); for (int i = 0; i < n && (x != to_x || y != to_y); i++) { const u8 step = get<u8>(list + i); x -= (step & 15) - 1; y -= (step >> 4) - 1; now_.way.push_back({ x, y }); }
	}

public:
	void insert() { since_ = m.ms(); hooked_ = copying_ = fresh_ = sails_ = false; world_.clear(); again(); }
	void again() { if (!wanted_ || hooked_) return; for (auto &h : HOOKS) if (memcmp(&m.mem[S + h.at], h.was, 5)) return; for (auto &h : HOOKS) { u8 *p = &m.mem[S + h.at]; memset(p, 0x90, 5); p[0] = 0xcd; p[1] = 0xf0; } hooked_ = true; }
	void remove() { if (hooked_) for (auto &h : HOOKS) memcpy(&m.mem[S + h.at], h.was, 5); hooked_ = false; }
	void reset() { insert(); hide(); } // after the memory was replaced
	void hide() { sails_ = copying_ = false; if (page && page->w != W) page = nullptr; } // the screen is another one
	void set_voyages(bool on) { if (on == wanted_) return; remove(); wanted_ = on; insert(); hide(); }
	// The game is about to copy a finished picture to the screen, back: where it goes on after that. Returns the world without the chart, or null if there is none.
	const u8 *finished(u32 back) {
		if (back != S + SHOWN) { sails_ = false; since_ = -1e9; return nullptr; } if (!hooked_) return nullptr; if (world_.size() != 64000) { since_ = m.ms(); return nullptr; } // it was drawn before we were there
		whole_.assign(surface(), surface() + 64000); shown_ = now_; sails_ = copying_ = true; return world_.data();
	}
	// Whether the original's chart may still be on the screen, after a snapshot was loaded at sea or when ours has just come. The game draws the next picture soon, of the voyage or of a battle.
	bool waits() const { return hooked_ && !sails_ && m.ms() - since_ < 600 && variable("town") == -1; }
	// The 320x200 pixels of the screen without the chart of a voyage.
	const u8 *without(const u8 *own) {
		if (!sails_) return own; screen_.resize(64000); int left = 0; u8 *to = screen_.data(); const u8 *a = whole_.data(), *b = world_.data(); const bool all = copying_; for (int i = 0; i < 64000; i++) { const u8 out = (own[i] == a[i]) | all; to[i] = out ? b[i] : own[i]; left += out; }
		if (left * 4 < 64000) { sails_ = false; return own; } return screen_.data(); // another picture is there now
	}
	// What a voyage has to be drawn with. The land of the chart is grey, so its colours are those of the light, compared with those of the day.
	void voyage(const u8 *own, const u8 *palette) {
		if (!sails_) { if (page && page->w != W) page = nullptr; return; } auto p = std::make_shared<Page>(shown_); p->front.resize(64000); if (!copying_) { u8 *to = p->front.data(); const u8 *a = whole_.data(); for (int i = 0; i < 64000; i++) to[i] = own[i] != a[i] ? ON_TOP : 0; }
		int sum[3] = {}; for (int c = 16; c < 63; c++) for (int k = 0; k < 3; k++) sum[k] += palette[3 * c + k]; for (int k = 0; k < 3; k++) p->tint[k] = sum[k] / 1478.f; page = std::move(p);
	}
	void hook() {
		switch (m.eip - 2 - S) {
			case WORLD: fresh_ = true; call(0x50dd0, WORLD + 5); return;
			case WAY: if (fresh_ || world_.size() != 64000) world_.assign(surface(), surface() + 64000); fresh_ = false; way(); call(0x5c920, WAY + 5); return;
			case DATE: for (u32 i = 0; i < 100; i++) { const u8 c = m.template rd<u8>(m.r[0] + i); if (!c) break; now_.text += (char)c; } call(0x7f7b0, DATE + 5); return;
			case SHOWN: copying_ = false; m.r[0] = 1; m.eip = S + SHOWN + 5; return;
		}
		throw Fault("int 0xf0");
	}
};
