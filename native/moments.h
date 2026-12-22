// Tells the port when something begins that is worth an automatic save. The game itself is not changed.
// The first bytes of some functions of the original are replaced by "int 0xfb", which calls hook(). Addresses are the documented ones.
#pragma once
#include <cstring>
#include <string>
#include <utility>
#include <vector>

template <class M> class Moments {
	using u8 = uint8_t; using u32 = uint32_t;
	static constexpr u32 S = 0x400000;
	enum { A, C, D, B };
	struct Hook { u32 at; u8 was[2]; int first, second, moment; }; // what was there: two "push", of these registers
	inline static constexpr Hook HOOKS[] = {
		{ 0x73fd0, { 0x53, 0x51 }, B, C, 1 }, // town_process_enter
		{ 0x50890, { 0x56, 0x57 }, 6, 7, 2 }, // start_battle
		{ 0x5b970, { 0x53, 0x51 }, B, C, 3 }, // process_room
		{ 0x78410, { 0x53, 0x52 }, B, D, 4 }, // sl_start_screen: the book
	};
	M &m; bool hooked_ = false; int moment_ = 0, town_ = -1;

public:
	enum Moment { NONE, TOWN, BATTLE, ROOM, BOOK };
	explicit Moments(M &machine) : m(machine) {}
	void insert() { // Leaves the code alone when it is not the known one.
		if (hooked_) return; for (auto &h : HOOKS) if (memcmp(&m.mem[S + h.at], h.was, 2)) return;
		for (auto &h : HOOKS) m.mem[S + h.at] = 0xcd, m.mem[S + h.at + 1] = 0xfb; hooked_ = true;
	}
	void remove() { if (!hooked_) return; for (auto &h : HOOKS) memcpy(&m.mem[S + h.at], h.was, 2); hooked_ = false; }
	void reset() { hooked_ = false; moment_ = NONE; insert(); } // after the memory was replaced
	// The name of the town where it began, or nothing.
	std::string place() const { return town_ >= 0 && town_ < 20 ? (const char *)m.ptr(S + 0x15131c + 386 * town_, 32) : ""; }
	int take() { return std::exchange(moment_, NONE); } // what began since the last call
	void hook() {
		for (auto &h : HOOKS) if (m.eip - 2 - S == h.at) { m.push(m.r[h.first]); m.push(m.r[h.second]); if (moment_ != TOWN || h.moment != ROOM) moment_ = h.moment, town_ = (int)m.invoke(0x52e90, m.scratch("town")); return; } // a town begins with a room
		throw Fault("int 0xfb");
	}
};
