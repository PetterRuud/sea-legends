// Ships that touch each other. The original halves the speed of a ship in every step of the game (8 a second) in which another one lies across its deck, and takes 4 off, wherever it is going; and when it drifts
// backwards the rudder does nothing and the wind turns the bow. With the bow in the side of a ship that was just taken one neither turned nor got away, and the ships of a fleet stuck together. With this rule
// - only what goes into the other ship is stopped, and never more than that: along its side and away from it a ship sails on, and the rudder works,
// - who touches turns faster by the rudder, and slides along the other one without it,
// - ships of one nation are pushed apart, also when they lie still (the original did that slowly, and only to those that sail forward).
// The computer's captains look half a second ahead, and hardly mind who is there. Now one who would run into a ship it is not at war with in the next seconds gives way.
// Boarding, and the damage of a bow that runs into a ship, stay. Boats, forts and what floats on the water too. Part of repairs.h.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

template <class M> class Contact {
	using u8 = uint8_t; using u32 = uint32_t; using s16 = int16_t; using s32 = int32_t;
	static constexpr u32 S = 0x400000; enum { A, C, D, B, SP, BP, SI, DI };
	static constexpr double APART = 40, STILL = 15, FASTER = 2, INTO = 0.2, RAM = 0.5, ROOM = 80; static constexpr int AHEAD = 64; // units in a step, for who sails and who lies still, or one would push a ship along; 1/1000 of a turn in a step; how much of the way goes into the other ship: 0 along its side, 1 straight at it; room between ships; how many steps a captain looks ahead
	M &m;
	u32 get(u32 at) const { return m.template rd<u32>(at); }
	int half(u32 at) const { return m.template rd<s16>(at); }
	float real(u32 at) const { return m.template rd<float>(at); }

	struct Hull { double x, y, east, north, length, width; }; // the middle, where the bow points
	static Hull hull(int x, int y, int heading, int length, int width) { const double a = heading * 6.283185307179586 / 1000; return { (double)x, (double)y, std::sin(a), std::cos(a), length / 2., width / 2. }; }
	// The shortest way for a out of b. False when they do not touch.
	static bool out(const Hull &a, const Hull &b, double &east, double &north) {
		double least = 1e9; const double x = a.x - b.x, y = a.y - b.y;
		for (int i = 0; i < 4; i++) {
			const Hull &h = i < 2 ? a : b; const double u = i & 1 ? h.north : h.east, v = i & 1 ? -h.east : h.north; auto reach = [&](const Hull &o) { return o.length * std::abs(o.east * u + o.north * v) + o.width * std::abs(o.north * u - o.east * v); };
			const double way = x * u + y * v, deep = reach(a) + reach(b) - std::abs(way); if (deep <= 0) return false;
			if (deep < least) least = deep, east = way < 0 ? -u : u, north = way < 0 ? -v : v;
		}
		return true;
	}
	bool aground(u32 ship, int x, int y) { return -(s32)m.invoke(get(S + 0xc1f6c) - S, x, y) <= half(ship + 0x402); } // as in 0x1dfe6

public:
	explicit Contact(M &machine) : m(machine) {}
	// In place of the question at 0x1f58c whether a ship goes forward that another one touches. esi: the ship; edi: the number of the other one; edx: where: 0 at the bow.
	void touch() {
		const u32 ship = m.r[SI], other = get(m.r[BP] - 0x10); const float speed = real(ship + 0x986); const int kind = m.template rd<u8>(other + 0x33);
		if (kind > 9 || m.template rd<u8>(ship + 0x135) > 9) { m.eip = S + (speed > 0 ? 0x1f59d : 0x1f7da); return; } // as it was
		m.eip = S + 0x1f7da;
		const Hull a = hull(get(ship + 0x4f), get(ship + 0x53), (s32)get(ship + 0xc7), half(ship + 0x3fa), half(ship + 0x3fc)), b = hull(get(other), get(other + 4), (s32)get(other + 0xc), get(other + 0x10), get(other + 0x14)); double east = 0, north = 0; if (!out(a, b, east, north)) return;
		const int own = m.template rd<u8>(ship + 0x136), its = m.template rd<u8>(other + 0x2c); const bool friends = own == its, player = !m.template rd<u8>(ship + 0x98a);
		const double into = std::max(0., -(a.east * east + a.north * north) * (speed < 0 ? -1 : 1)); // how much of the way it makes goes into the other one
		if (speed > 0 && m.r[D] == 0 && into > RAM) if (const u32 blow = m.invoke(0x6b180, 0x16)) { // as at 0x1f5d4: the other one is told how hard it is hit, and where
			const u32 it = get(m.r[BP] - 0x18); auto put = [&](u32 at, u32 v) { m.template wr<u32>(blow + at, v); }; put(0, get(it + 0x4f)), put(4, get(it + 0x53)), put(8, 0), put(12, 1); m.template wr<u8>(blow + 0x10, (u8)own); put(0x11, (u32)(s32)std::lround(half(ship + 0x3fa) * speed * into * 0.025)); m.template wr<u8>(blow + 0x15, 3);
			m.invoke(0x89e70, get(S + 0x1bc404), 0x105, m.r[DI], 0, { blow, 1 });
		}
		const double stop = into * into, now = std::abs(speed) * (1 - 0.5 * stop) - 4 * stop; m.template wr<float>(ship + 0x986, (float)(now <= 0 ? 0 : speed < 0 ? -now : now));
		double way = std::abs(speed) * into; if (friends) way += std::abs(speed) < 5 && !player ? STILL : APART; const int x = (int)std::lround(a.x + east * way), y = (int)std::lround(a.y + north * way);
		if (way >= 0.5 && (!aground(ship, x, y) || aground(ship, (int)a.x, (int)a.y))) m.invoke(0x87330, ship, x, y, get(ship + 0x57));
		const int rudder = (s32)get(ship + 0xa51); double turn = 0;
		if (player && rudder) turn = rudder < 0 ? -FASTER : FASTER;
		else if (into > INTO && (friends || !at_war(own, its))) { // the bow turns to where the other one ends first
			double side = a.north * east - a.east * north; if (std::abs(side) < 0.05) side = a.north * (a.x - b.x) - a.east * (a.y - b.y); turn = side < 0 ? -FASTER : FASTER; }
		if (turn) m.invoke(0x87480, ship, (u32)(s32)turn);
	}
	// In place of the first line after a captain of the computer chose its rudder and sails, 0x26043.
	void course() {
		const u32 ship = m.r[A] = get(m.r[SP] + 0xa8); m.eip = S + 0x2604a; const float speed = real(ship + 0x986); if (speed < 4 || m.template rd<u8>(ship + 0x135) > 9) return;
		const Hull a = hull(get(ship + 0x4f), get(ship + 0x53), (s32)get(ship + 0xc7), half(ship + 0x3fa) + 2 * ROOM, half(ship + 0x3fc) + 2 * ROOM); struct Other { Hull at; double speed; }; std::vector<Other> others;
		const u32 list = get(S + 0x1bc404), all = get(S + 0x14e408) ? m.invoke(0x86cd0) : 0; if (!list || !all) return; const u32 items = get(list), count = get(list + 16), find = get(get(all + 0x1b) + 4) - S; const int own = m.template rd<u8>(ship + 0x136);
		for (u32 i = 0; i < count && i < 2000; i++) {
			const u32 e = items + i * 0x11, it = get(e) == 0x104 ? get(e + 12) : 0; if (!it || get(e + 8) == get(ship + 1) || m.template rd<u8>(it + 0x33) > 9) continue; const int its = m.template rd<u8>(it + 0x2c); if (own != its && at_war(own, its)) continue;
			const u32 other = m.invoke(find, all, get(e + 8)); if (!other) continue; const double fast = real(other + 0x986); const Hull b = hull(get(it), get(it + 4), (s32)get(it + 0xc), get(it + 0x10), get(it + 0x14));
			double u, v; if (std::hypot(a.x - b.x, a.y - b.y) < (speed + std::abs(fast)) * AHEAD + a.length + b.length && !out(a, b, u, v)) others.push_back({ b, fast });
		}
		if (others.empty()) return;
		auto meets = [&](int rudder) { // after how many steps, when it is held like that for a while
			Hull now = a; double heading = (s32)get(ship + 0xc7), u, v;
			for (int k = 1; k <= AHEAD; k++) {
				if (rudder && k <= AHEAD / 2) heading += (rudder < 0 ? -1 : 1) * std::max(1., std::floor(std::abs(rudder) * 6. * speed / 256)); const Hull turned = hull(0, 0, (int)heading, 0, 0); now.east = turned.east, now.north = turned.north, now.x += now.east * speed, now.y += now.north * speed;
				for (auto &o : others) { Hull b = o.at; b.x += b.east * o.speed * k, b.y += b.north * o.speed * k; if (out(now, b, u, v)) return k; }
				if (rudder && k % 8 == 0 && k <= AHEAD / 2 && aground(ship, (int)now.x, (int)now.y)) return k;
			}
			return AHEAD + 1;
		};
		const int rudder = (s32)get(ship + 0xa51); if (meets(0) > AHEAD && meets(rudder) > AHEAD / 4) return;
		const int right = meets(3), left = meets(-3), now = meets(rudder); if (now >= std::max(right, left)) return; m.template wr<u32>(ship + 0xa51, (u32)(right >= left ? std::min(4, rudder + 2) : std::max(-4, rudder - 2)));
	}
private:
	bool at_war(int a, int b) { return !a || !b || m.invoke(0x1a260, a, b); }
};
