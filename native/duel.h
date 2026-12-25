// The sword fight for "New graphics" (FIGHT in art()). The original draws the whole picture of a duel in one function (0x6fff0), once in each step of 1/10 s. With
// new pictures that function is left out, and what it would have drawn is told instead: where, by which light, which picture of each of the two and how strong they
// are. The fight itself, its clock and its keys stay as they are.
// HOOKS are places where the code is replaced by "int 0xf4", which calls hook(). Addresses are the documented ones.
#pragma once
#include <algorithm>
#include <cstring>
#include <vector>

template <class M> class Duel {
	using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t;
	static constexpr u32 S = 0x400000;
	enum : u32 { DRAW = 0x6fff0, SHOW = 0x7de60, OVER = 0x71082, WAIT = 0x71060, WAIT_END = 0x71067, SURFACE = 0xf2558, HERO = 0x1561cc, ENEMY = 0x1561d0, MOST = 0x1561c8, CAMERA = 0xcef4c, STEP = 0x1561dc, WAY = 0x1561e0, HERO_MOVES = 0xcea6b, ENEMY_MOVES = 0xceb4f, LAST = 0xceebf };
	struct Hook { u32 at; std::vector<u8> was; };
	inline static const Hook HOOKS[] = { { DRAW, { 0x53, 0x51 } }, { OVER, { 0xa1, 0xcc, 0x61, 0x55, 0x00 } } };
public:
	static constexpr u32 FIGHT = 1024;
	// strength, stamina: 0 to 100; move: 0 none, 1-4 the start of the four attacks, 5-8 they hit, 9-12 they are parried, 13 and 14 parries, 15 back, 16 forward, 17 and 18 change of guard, 19 death,
	// 20 gives up; at: its step, from 1; way: 1 it goes on, 0 it is held, 255 it goes back; far: how far from their own end of the ground, 0 to 60; picture: the number in the player's
	// file, for the opponent from the first of their own; next: the picture of the next step if nothing happens, or -1; kind: 0 soldier, 1 the man in the red coat, 2 pirate, 3 old captain
	struct Man { int strength = 0, stamina = 0, move = 0, at = 0, way = 0, far = 0, picture = 0, next = -1, kind = 0; };
	struct View {
		int on = 0, out = 0, count = 0, when = 0; // out: whether the original's picture was left out, which is so as soon as the new one is ready; count: of the steps drawn since the game began; when: at which ms of the game's time this one was
		int place = 0, sky = 0, hour = 12, weather = 0, battle = 0; // place: 0 town, 1 jungle, 2 ship; sky: 0 day, 1 storm, 2 morning, 3 night
		int camera = 0, slide = 0, way = 0; // camera: 0 to 60; slide: 0 to 5, its way to the next place; way: 1 or 254, where it goes
		int bright = 256; // less than 256 while the picture fades
		int men[6] = {}, most = 1; // in battles, beside the bars: at the right and at the left below, in the middle and above; most: what a full bar is
		Man hero, enemy;
	};
private:
	static constexpr u8 KEY = 171; M &m; bool hooked_ = false, left_out_ = false, drawing_ = false, drawn_ = false, ready_ = false, old_ = false; u32 art_ = 0, block_ = 0; int full_ = 0, full_at_ = 0; double replaced_ = 0; View view_; std::vector<u8> shown_;
	template <class T> T get(u32 at) const { return m.template rd<T>(at); }
	int pick(u32 table, const Man &a, int move, int at) const { return move < 1 || move > 20 || at < 0 || at > 10 ? -1 : get<u8>(S + table + (move - 1) * 11 + at); }
	int variable(const char *name) { return (int)m.invoke(0x52e90, m.scratch(name)); } // of the scripts
	Man man(u32 o, bool enemy) const {
		Man a; a.strength = get<int>(o); a.stamina = get<int>(o + 4); a.move = get<u8>(o + 0xc); a.at = get<u8>(o + 0xe); a.far = get<int>(o + 0xf); a.way = get<u8>(o + 0x14); a.kind = enemy ? get<u8>(o + 0x29) : 0;
		const u32 table = enemy ? ENEMY_MOVES + 220 * (a.kind & 3) : HERO_MOVES; const int stand = get<u8>(o + 0x18); a.picture = a.move ? pick(table, a, a.move, a.at) : stand;
		if (a.move && a.move <= 20) { // as in 0x6f790
			if (a.way == 255) a.next = a.at > 1 ? pick(table, a, a.move, a.at - 1) : stand; else if (!a.way) a.next = a.picture;
			else if (a.at < get<u8>(S + LAST + a.move)) a.next = pick(table, a, a.move, a.at + 1);
		}
		return a;
	}
	bool known(u32 b) const { // whether everything is as it should be
		const u32 h = get<u32>(S + HERO), e = get<u32>(S + ENEMY); if (!b || !h || !e || get<u8>(b + 0x3d) > 2 || get<u8>(b + 0x3e) > 3 || get<u8>(e + 0x29) > 3) return false;
		for (u32 o : { h, e }) if (get<u8>(o + 0xc) > 20 || get<u8>(o + 0xe) > 11) return false;
		return get<int>(S + CAMERA) >= 0 && get<int>(S + CAMERA) <= 60 && get<u32>(S + STEP) <= 5;
	}
	void look(u32 b) {
		View v; v.on = 1; v.count = view_.count + 1; v.when = (int)m.ms(); v.place = get<u8>(b + 0x3d); v.sky = get<u8>(b + 0x3e); v.hour = variable("time_day"); v.weather = variable("weather"); v.battle = !get<u8>(b);
		v.camera = get<int>(S + CAMERA); v.slide = get<int>(S + STEP); v.way = get<int>(S + WAY); for (int i = 0; i < 6; i++) v.men[i] = (short)get<u16>(b + 1 + 2 * i); v.most = std::max(1, get<int>(S + MOST));
		v.hero = man(get<u32>(S + HERO), false); v.enemy = man(get<u32>(S + ENEMY), true); view_ = v;
	}
	u8 *surface() { return m.ptr(get<u32>(S + SURFACE), 64000); }
	void leave_out() { drawn_ = false; memset(surface(), KEY, 64000); shown_.assign(64000, KEY); left_out_ = true; }
	void draw() { drawing_ = true; m.invoke(DRAW, block_); drawing_ = left_out_ = false; drawn_ = true; shown_.assign(surface(), surface() + 64000); } // the original's picture, now
	// The original's picture where it was left out. Only while the game waits for the next step: at other times it may be in the middle of anything.
	bool settle() {
		if (!left_out_) return true; const int end = (int)m.ms() + 250; while ((int)m.ms() < end && !m.quit) { if (drawn_) return true; if (!m.real && m.eip >= S + WAIT && m.eip <= S + WAIT_END) { if (left_out_) draw(); return true; } m.run_ms(0.002); } return false;
	}

public:
	explicit Duel(M &machine) : m(machine) {}
	void insert() { // Leaves the code alone when it is not the known one.
		if (hooked_) return; for (auto &h : HOOKS) if (memcmp(&m.mem[S + h.at], h.was.data(), h.was.size())) return;
		for (auto &h : HOOKS) memset(&m.mem[S + h.at], 0x90, h.was.size()), m.mem[S + h.at] = 0xcd, m.mem[S + h.at + 1] = 0xf4; hooked_ = true;
	}
	void remove() { if (!hooked_) return; for (auto &h : HOOKS) memcpy(&m.mem[S + h.at], h.was.data(), h.was.size()); hooked_ = false; }
	void reset() { hooked_ = left_out_ = ready_ = false; view_.on = 0; old_ = true; replaced_ = m.ms(); insert(); } // after the memory was replaced
	bool fights() const { return get<u32>(S + HERO) != 0; }
	bool waits() const { return old_ && hooked_ && art_ & FIGHT && m.ms() - replaced_ < 500 && get<u32>(S + HERO); } // a snapshot has the original's picture, which is not to be seen: the next one comes soon
	void ready(bool on) { if (ready_ && !on) settle(), view_.out = 0; ready_ = on; } // whether there is a new picture of this fight; without it the original's is drawn, but told all the same
	void art(u32 views) { const bool off = art_ & FIGHT && !(views & FIGHT); art_ = views; if (off) settle(), view_.on = 0; }
	void art(u32 views, bool on) { art(on ? art_ | views : art_ & ~views); }
	// A snapshot has the original's picture, so that it fits every setting. Returns whether save_ends has to be called, which takes it away again. screen: its 320x200 pixels.
	bool save_begins() { return left_out_ && settle(); }
	void save_ends(u8 *screen) { memset(screen, KEY, 64000); leave_out(); }
	void hook() {
		switch (m.eip - 2 - S) {
			case DRAW:
				if (!drawing_) {
					left_out_ = old_ = false; if (art_ & FIGHT && known(m.r[0])) look(m.r[0]); else view_.on = 0;
					// all of it becomes one colour, which is copied to the screen as always: so it can be seen what else is drawn there
					if (view_.on && ready_) { block_ = m.r[0]; view_.out = 1; leave_out(); m.r[0] = 0; m.eip = S + SHOW; return; }
				}
				m.push(m.r[3]); m.push(m.r[1]); return; // what was here
			case OVER: if (left_out_) draw(); else view_.on = 0; ready_ = old_ = false; m.r[0] = get<u32>(S + HERO); m.eip = S + OVER + 5; return; // from here on the picture stays until something else is shown
		}
		throw Fault("int 0xf4");
	}
	// What to draw, or nothing. colours: the 256 now, as red, green and blue from 0 to 63; front: 1 for each of the 320x200 pixels where something else is on the screen; empty if there is none.
	View view(const u8 *screen, const u8 *colours, std::vector<u8> &front) {
		int sum = 0; for (int i = 0; i < 768; i++) sum += colours[i]; if (full_at_ != view_.count) full_ = sum, full_at_ = view_.count; view_.bright = full_ ? std::min(256, sum * 256 / full_) : 256; // it never fades while they fight
		front.clear(); if (!view_.on) return {}; if (!view_.out) return view_; if (shown_.size() != 64000) return {}; int same = 0; for (int i = 0; i < 64000; i++) same += screen[i] == shown_[i];
		if (same < 48000) return {}; if (same < 64000) { front.resize(64000); for (int i = 0; i < 64000; i++) front[i] = screen[i] != shown_[i]; } return view_;
	}
};
