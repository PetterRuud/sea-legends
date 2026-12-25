// Mistakes in the original's compiled code that take more than other bytes to correct (those are in fixes.h). See docs/bugs.md.
// At each place the code is replaced by "int 0xf7", which calls hook(). It does the work of the bytes in `was`, corrected, and goes on after them,
// so the processor never stands between them. Addresses are the documented ones.
#pragma once
#include <algorithm>
#include <cstring>
#include <vector>
#include "contact.h"

template <class M> class Repairs {
	using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t; using s16 = int16_t; using s32 = int32_t;
	static constexpr u32 S = 0x400000;
	enum { A, C, D, B, SP, BP, SI, DI };
	enum When { ALWAYS, FIGHT, TOUCH }; // FIGHT: changes how hard the battles are, only with battles(); TOUCH: only with contact()
	struct Place { u32 at; std::vector<u8> was; void (Repairs::*work)(); When when; };
	M &m; bool hooked_[32] = {}, on_[3] = { true }; Contact<M> contact_{ m };

	u32 &r(int i) { return m.r[i]; }
	u32 get(u32 at) const { return m.template rd<u32>(at); }
	int half(u32 at) const { return m.template rd<s16>(at); }
	void put(u32 at, u32 v) { m.template wr<u32>(at, v); }
	void put16(u32 at, int v) { m.template wr<u16>(at, (u16)v); }
	void go(u32 at) { m.eip = S + at; }

	// After a battle the crew learns a part of what it does not know yet. The original divided by 100 first, which left nothing.
	void learn(u32 getter, u32 on) { const u32 ship = r(B); int skill = (s16)m.invoke(getter, ship); r(D) = (s32)r(D) * std::max(0, 100 - skill) / 100; go(on); }
	void gunners_learn() { learn(0x39610, 0x3a3e8); }
	void sailors_learn() { learn(0x39620, 0x3a418); }
	void fighters_learn() { learn(0x39630, 0x3a376); }
	// Without battles it forgets, but not more than all. Below zero the guns were never loaded again.
	void forget(u32 skill, u32 on) { r(D) = (u32)(s32)(s16)r(SI); u32 at = S + skill + r(D) * 14; if (m.template rd<float>(at) < 0) put(at, 0); go(on); }
	void gunners_forget() { forget(0x14d2ce, 0x39c60); }
	void fighters_forget() { forget(0x14d2d2, 0x39d2d); }

	// The nearest town and the nearest friendly one need a distance each. `best`, `town`, `friendly`: where the page keeps them.
	int distance(int town, int x, int y) const { u32 at = S + 0x151318 + 0x182 * town; int dx = half(at) - x, dy = half(at + 2) - y; return dx * dx + dy * dy; }
	void nearest(int i, int far, int best, u32 town, u32 friendly, int x, int y) {
		if (far < best) put(town, i);
		int country = (int)m.invoke(0x62770, i); if ((s32)m.invoke(0x1a340, 6, country) <= 0 || (s32)m.invoke(0x19fe0, i) <= 0) return;
		int now = (s32)get(friendly); if (now < 0 || far < distance(now, x, y)) put(friendly, i);
	}
	bool visited(int town) { return (u16)m.invoke(0x378b0, town); }
	void nearest_on_page(int far, int thing, int best, int town, int friendly, int x, int y, u32 on) {
		const u32 p = r(BP); const int i = r(B);
		if (m.invoke(0x37890, i, thing) && visited(i)) { nearest(i, far, get(p + best), p + town, p + friendly, get(p + x), get(p + y)); put(p + best, std::min<s32>(far, get(p + best))); }
		go(on);
	}
	void nearest_goods() { nearest_on_page(r(DI), r(SI), 0x42, 0x52, 0x4a, 0x5e, 0x66, 0x40d60); }
	void nearest_ships() { nearest_on_page(r(SI), r(DI), 0x46, 0x5e, 0x6e, 0x6a, 0x66, 0x41420); }
	void nearest_yard() { const u32 p = r(BP); const int i = r(D), far = r(SI); if (visited(i)) { nearest(i, far, r(C), p - 0x2c, p - 0x1c, get(p - 0x14), get(p - 0x18)); r(C) = std::min<s32>(far, r(C)); } go(0x41a30); }

	// Men who are dismissed get their part of the pay that is owed (eax), as far as the money goes. Now it is no longer owed.
	void dismiss() {
		const int share = r(A), left = (s32)m.invoke(0x34040) - (s32)r(DI), paid = std::clamp(left, 0, share); m.invoke(0x3b430, (s32)m.invoke(0x3b460) - paid);
		r(DI) += share; go(0x458d6);
	}
	// 32 marks fit on the sea map. When it is full the oldest of a battle makes room, instead of the new one being left out.
	void full_map() {
		for (int i = 0; i < 32; i++) { u32 kind = get(S + 0x150160 + 0x89 * i + 4); if (kind == 0x12 || kind == 0x13) { m.invoke(0x61f70, i); return go(0x61ee6); } }
		r(A) = 0; go(0x61ef4);
	}
	// The food that is left is dealt out to the ships in turn. The ships after the last one that gets some have none; they kept what they had.
	void deal_out() { m.invoke(0x394d0, half(r(SI) + S + 0x14d2cc), S + 0x121bc7, (s16)r(B)); r(B) = 0; go(0x3a2a0); }
	// A boat takes a ship that nobody defends. The code after this reads what only a ship has. Half of the men in the boat go aboard.
	void boat_takes_ship() {
		const u32 ship = r(SI), boat = r(DI); if (m.mem[boat] != 0x16) { r(D) = half(ship + 0x406); return go(0x20963); }
		for (int i = 0; i < 3; i++) { // the boat counts fighters, gunners, sailors and then their skills; the ship the other way round, skills in another order
			static constexpr int SKILL[] = { 0x159, 0x157, 0x15b }; int men = std::max(0, half(boat + 0x10e + 2 * i)), go_aboard = men - men / 2;
			put16(ship + 0x155 - 2 * i, go_aboard); put16(boat + 0x10e + 2 * i, men - go_aboard); put16(ship + SKILL[i], half(boat + 0x114 + 2 * i));
		}
		r(A) = m.mem[boat + 0x10d]; r(B) = r(C) = 0; r(D) = ship; go(0x20a86);
	}
	// And its captain becomes your prisoner, as when a ship takes it.
	void boat_takes_captain() { const u32 boat = r(DI); int captain = half(r(SI) + 0x169); if (m.mem[boat] == 0x16 && m.mem[boat + 0x10d] == 6 && captain != -1) m.invoke(0x4db10, captain); r(A) = 0; go(0x208ed); }
	// A treasure ends the battle. Who could not escape earlier in it is not lost by that.
	void treasure_found() { put(S + 0x14e44c, 0); r(A) = 1; go(0x51560); }
	// All ships are lost and the player left the battle before it ended by itself: the game is over then too. The original went on without a ship,
	// and stopped with "No ships in create_fleet" at the next hour.
	void all_lost() { if (!get(S + 0x15013c)) put(S + 0x15013c, 1); r(A) = 0xe; go(0x51f98); }

	// What an opponent aims at: its strength as a part of both together, which was rounded down to 0.
	void part(int of, u32 on) { m.push_float((double)(s32)r(A) / std::max<s32>(1, r(of))); go(on); }
	void aim_crew() { part(C, 0x29810); }
	void aim_hull() { part(C, 0x29881); }
	void aim_guns() { part(B, 0x298c6); }
	void aim_sails() { part(C, 0x29965); }
	// The leader of a fleet: the distance from dx and dy, not twice from their sum.
	void leader_far() { double way[2] = { (double)((s32)get(r(C) + 0x4f) - (s32)get(r(DI) + 0x4f)), (double)((s32)get(r(C) + 0x53) - (s32)get(r(DI) + 0x53)) }; r(SP) -= 16; memcpy(m.ptr(r(SP), 16), way, 16); go(0x2a023); }
	// Whose ship surrenders to you becomes your prisoner, as when it is boarded.
	void surrender() {
		const u32 ship = r(D); m.mem[ship + 0x136] = (u8)r(A); const int captain = half(ship + 0x169);
		if ((u8)r(A) == 6 && captain != -1) { m.invoke(0x4db10, captain); put16(ship + 0x169, -1); } go(0x25590);
	}
	void touch() { contact_.touch(); }
	void course() { contact_.course(); }
	// You start a duel as strong as your health allows, like the opponent.
	void duel_strength() { put(r(D), r(A)); put(r(D) + 4, std::max(1, (s32)r(A) / 5)); go(0x71495); }

	// Who leaves a room loses its talks of kind 1. Most of those begin by themselves. Three that the main story needs wait for a click: the governor of
	// Tortuga, the chief's son in the prison of Belize and the captain on the square of Antigua. Walking past them ended the story. They stay now until
	// they are held: then the game calls the scenario with the number of the talk, and it gets kind 5, which goes like kind 1.
	// The story has towns, these have rooms (+4 the talks that wait), a list has where, -, how many, size of one. A talk: name, +0x11 its number, +0x25 its kind.
	struct Stay { const char *name; int town, room; u32 number; };
	static constexpr Stay STAY[] = { { "to_026", 5, 2, 169 }, { "be_042", 6, 6, 219 }, { "an_047", 3, 0, 225 } };
	u32 waiting(const Stay &s, u32 room) { // the address of its kind, or 0
		const u32 list = room ? get(room + 4) : 0;
		for (u32 i = 0; list && i < get(list + 8); i++) { const u32 talk = get(list) + i * get(list + 12); if (get(talk + 0x11) == s.number && !memcmp(m.ptr(talk, 7), s.name, 7)) return talk + 0x25; }
		return 0;
	}
	void scenario() { for (auto &s : STAY) if (r(A) == s.number) if (const u32 story = get(S + 0x167360)) if (const u32 kind = waiting(s, get(get(story + 4 * s.town) + 4 * s.room))) put(kind, 5); r(C) = ~0u; go(0x769e2); }
	// In a town just captured the story is left out, see 0x740d0: in Bridgetown and Port Royal everywhere, elsewhere at the governor's. What nobody could hear is not lost either.
	bool left_out() { auto v = [&](u32 name) { return (int)m.invoke(0x52e90, S + name); }; if (v(0x123cf9) != 1) return false; const int town = v(0x123cbc); return town == 0 || town == 2 || v(0x123cf1) == v(0x123cc1); }
	void leave_room() {
		if (left_out()) return go(0x747d1);
		for (auto &s : STAY) if (const u32 kind = waiting(s, r(D)); kind && get(kind) == 1) return go(0x747d1); // with the people of the talk
		r(A) = get(r(D)); r(D) = get(r(A) + 0x12); go(0x74791);
	}

	const std::vector<Place> places_ = {
		{ 0x3a3ce, { 0xbd, 0x64, 0, 0, 0 }, &Repairs::gunners_learn, FIGHT }, { 0x3a3fe, { 0xbd, 0x64, 0, 0, 0 }, &Repairs::sailors_learn, FIGHT }, { 0x3a35a, { 0xb9, 0x64, 0, 0, 0 }, &Repairs::fighters_learn, FIGHT },
		{ 0x39c5d, { 0x0f, 0xbf, 0xd6 }, &Repairs::gunners_forget }, { 0x39d2a, { 0x0f, 0xbf, 0xd6 }, &Repairs::fighters_forget },
		{ 0x40d88, { 0x3b, 0x7d, 0x42, 0x7d, 0xd3 }, &Repairs::nearest_goods }, { 0x41448, { 0x3b, 0x75, 0x46, 0x7d, 0xd3 }, &Repairs::nearest_ships }, { 0x41a6b, { 0x39, 0xce, 0x7d, 0xc1 }, &Repairs::nearest_yard },
		{ 0x458d4, { 0x01, 0xc7 }, &Repairs::dismiss }, { 0x61ef2, { 0x31, 0xc0 }, &Repairs::full_map }, { 0x3a179, { 0xba, 0xc7, 0x1b, 0x52, 0 }, &Repairs::deal_out },
		{ 0x208eb, { 0x31, 0xc0 }, &Repairs::boat_takes_captain }, { 0x2095c, { 0x0f, 0xbf, 0x96, 0x06, 0x04, 0, 0 }, &Repairs::boat_takes_ship }, { 0x5155b, { 0xb8, 1, 0, 0, 0 }, &Repairs::treasure_found },
		{ 0x51f93, { 0xb8, 0xe, 0, 0, 0 }, &Repairs::all_lost }, { 0x7478c, { 0x8b, 0x02, 0x8b, 0x50, 0x12 }, &Repairs::leave_room }, { 0x769dd, { 0xb9, 0xff, 0xff, 0xff, 0xff }, &Repairs::scenario },
		{ 0x29806, { 0xf7, 0xf9 }, &Repairs::aim_crew, FIGHT }, { 0x29877, { 0xf7, 0xf9 }, &Repairs::aim_hull, FIGHT }, { 0x298bc, { 0xf7, 0xfb }, &Repairs::aim_guns, FIGHT }, { 0x2995b, { 0xf7, 0xf9 }, &Repairs::aim_sails, FIGHT },
		{ 0x29ffa, { 0x8b, 0x41, 0x4f }, &Repairs::leader_far, FIGHT }, { 0x2558a, { 0x88, 0x82, 0x36, 1, 0, 0 }, &Repairs::surrender, FIGHT }, { 0x71493, { 0x89, 0x02 }, &Repairs::duel_strength, FIGHT },
		{ 0x1f58c, { 0xd9, 0xee, 0xd8, 0x9e, 0x86, 0x09, 0, 0 }, &Repairs::touch, TOUCH }, { 0x26043, { 0x8b, 0x84, 0x24, 0xa8, 0, 0, 0 }, &Repairs::course, TOUCH },
	};
	void change(When when, bool on) { on_[when] = on; if (on) insert(); else for (size_t i = 0; i < places_.size(); i++) if (places_[i].when == when) put_back(i); }
	void put_back(size_t i) { if (hooked_[i]) memcpy(&m.mem[S + places_[i].at], places_[i].was.data(), places_[i].was.size()); hooked_[i] = false; }

public:
	explicit Repairs(M &machine) : m(machine) {}
	void insert() {
		for (size_t i = 0; i < places_.size(); i++) {
			auto &p = places_[i]; u8 *code = &m.mem[S + p.at]; if (hooked_[i] || !on_[p.when] || memcmp(code, p.was.data(), p.was.size())) continue; // only the known code
			memset(code, 0x90, p.was.size()); code[0] = 0xcd; code[1] = 0xf7; hooked_[i] = true;
		}
	}
	void remove() { for (size_t i = 0; i < places_.size(); i++) put_back(i); }
	void reset() { std::fill(std::begin(hooked_), std::end(hooked_), false); insert(); } // after the memory was replaced
	void battles(bool on) { change(FIGHT, on); }
	void contact(bool on) { change(TOUCH, on); }
	int count() const { return (int)std::count(std::begin(hooked_), std::end(hooked_), true); }
	int total() const { return (int)std::count_if(places_.begin(), places_.end(), [&](const Place &p) { return on_[p.when]; }); }
	void hook() { u32 at = m.eip - 2 - S; for (size_t i = 0; i < places_.size(); i++) if (places_[i].at == at) return (this->*places_[i].work)(); }
};
