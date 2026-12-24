// The battle and the voyage between two steps of the game. The game makes a new picture of the world only about 8 times a second. With new graphics the eye, the waves and
// the ships are drawn for every picture of the screen instead: on a smooth curve through the last three steps, which is where the game had them about 0.2 s before.
// Nothing of it goes back to the game.
#pragma once
#include <algorithm>
#include <cmath>
#include <deque>
#include <vector>

template <class Sea> class Motion {
	struct Step { double when; int view; Sea s; }; // without the pixels, effects, things and panels
	std::deque<Step> steps_; double clock_ = 0, late_ = 0, pace_ = 125; bool fresh_ = false, still_ = false;
	static constexpr double UNIT = 2048, FULL = 1000, TURN = 6.283185307179586; // units in a place of the map of the heights; parts of a turn
	static double nearest(double a, double to) { return a - FULL * std::round((a - to) / FULL); } // the same direction, less than half a turn away
	struct Vec { double x = 0, y = 0; }; // east and south, in units
	static Vec eye(const Sea &s) { return { (s.at[0] / 65536. + s.map[0]) * UNIT, (s.at[1] / 65536. + s.map[1]) * UNIT }; }
	static Vec place(const Sea &s, double right, double ahead) { const double a = s.heading / FULL * TURN, c = std::cos(a), n = std::sin(a); Vec e = eye(s); return { e.x + right * c + ahead * n, e.y + right * n - ahead * c }; }
	static bool cut(const Step &a, const Step &b) { // another view, another battle, another moment
		const Vec p = eye(a.s), q = eye(b.s); const double wait = b.when - a.when;
		return a.view != b.view || a.s.width != b.s.width || a.s.kind != b.s.kind || a.s.map_of_land != b.s.map_of_land || wait <= 0 || wait > 700 || std::abs(nearest(b.s.heading, a.s.heading) - a.s.heading) > 60 || std::hypot(p.x - q.x, p.y - q.y) > 2 * UNIT || std::abs(a.s.eye - b.s.eye) > 500;
	}
public:
	static constexpr int NUMBERS = 32, HEIGHTS = 6400, SHIP = 11;
	void clear() { steps_.clear(); }
	// A step the port gets now. view: from where, -1 to 3; now: the time of the game, in ms.
	void take(const Sea &s, int view, double now) {
		if (!s.on || s.heights.size() != HEIGHTS) return clear();
		fresh_ = true; if (!steps_.empty() && steps_.back().when == s.when) { steps_.back().s.bright = s.bright; return; } // the same once more
		Step b = { s.when, view, {} }; Sea &t = b.s; t.on = true; t.width = s.width; t.kind = s.kind; t.hour = s.hour; t.weather = s.weather; t.wave = s.wave; t.heading = s.heading; t.lightning = s.lightning; t.roll = s.roll; t.strips = s.strips; t.eye = s.eye; t.horizon = s.horizon; t.focus = s.focus; t.bright = s.bright; t.map_of_land = s.map_of_land; t.heights = s.heights; t.ships = s.ships;
		std::copy(s.ends, s.ends + 4, t.ends); for (int i : { 0, 1 }) t.at[i] = s.at[i], t.map[i] = s.map[i], t.wind[i] = s.wind[i];
		if (!steps_.empty() && cut(steps_.back(), b)) steps_.clear();
		if (!steps_.empty()) pace_ += (std::clamp(s.when - steps_.back().when, 60., 300.) - pace_) * 0.2;
		late_ = std::clamp(std::max(now - s.when, late_ - 0.5), 0., 150.); steps_.push_back(std::move(b)); if (steps_.size() > 6) steps_.pop_front();
	}
	// The world delta ms after the last time: NUMBERS as in picture_sea in godot.cpp, HEIGHTS, then SHIP numbers for each ship as in picture_ships, but with 24 bits of its number. Nothing when it is as before.
	// at once: the last step as it is.
	bool at(double delta, double now, bool at_once, std::vector<float> &out) {
		out.clear(); if (steps_.empty()) return false;
		const double goal = now - late_ - 8; clock_ += delta; if (std::abs(goal - clock_) > 150) clock_ = goal; else clock_ = std::min(clock_ + (goal - clock_) * std::min(1., delta / 400), goal + 40); // the game's time comes in lumps, and stands still in a pause
		int k = (int)steps_.size() - 1; while (k > 0 && steps_[k].when > clock_) k--;
		double u = std::max(0., (clock_ - steps_[k].when) / (k + 1 < (int)steps_.size() ? steps_[k + 1].when - steps_[k].when : pace_)); int of[3] = { k - 2, k - 1, k }; if (u > 1) u--, of[0]++, of[1]++; // no news: on to the last one
		if (u > 1 || at_once) u = 1, of[0] = of[1] = of[2] = at_once ? (int)steps_.size() - 1 : k;
		for (int &i : of) i = std::max(i, 0); const bool still = of[0] == of[2] && of[2] == (int)steps_.size() - 1; if (still && still_ && !fresh_) return false; still_ = still; fresh_ = false;
		const double w[3] = { (1 - u) * (1 - u) / 2, 0.5 + u * (1 - u), u * u / 2 }; const Step *p[3] = { &steps_[of[0]], &steps_[of[1]], &steps_[of[2]] }; const Sea &b = p[2]->s, &last = steps_.back().s;
		auto mixed = [&](auto f) { double r = 0; for (int i = 0; i < 3; i++) r += w[i] * f(p[i]->s); return r; };
		const double head = mixed([&](const Sea &s) { return nearest(s.heading, b.heading); }), a = head / FULL * TURN, c = std::cos(a), n = std::sin(a), d = (head - b.heading) / FULL * TURN; const Vec e = { mixed([](const Sea &s) { return eye(s).x; }), mixed([](const Sea &s) { return eye(s).y; }) };
		out.assign(NUMBERS + HEIGHTS, 0); float *o = out.data(); const int same[] = { last.width, last.kind, last.hour, last.weather }; std::copy(same, same + 4, o);
		o[4] = (float)mixed([](const Sea &s) { return s.wave; }); o[5] = (float)head; o[6] = (float)last.lightning; o[7] = (float)mixed([](const Sea &s) { return s.roll; }); o[8] = (float)b.strips;
		for (int i : { 0, 2 }) o[9 + i] = (float)(b.ends[i] * std::cos(d) - b.ends[i + 1] * std::sin(d)), o[10 + i] = (float)(b.ends[i] * std::sin(d) + b.ends[i + 1] * std::cos(d));
		o[13] = (float)((e.x / UNIT - b.map[0]) * 65536); o[14] = (float)((e.y / UNIT - b.map[1]) * 65536); o[15] = (float)b.map[0]; o[16] = (float)b.map[1]; o[17] = (float)mixed([](const Sea &s) { return s.eye; }); o[18] = (float)mixed([](const Sea &s) { return s.horizon; });
		o[19] = (float)b.focus; o[20] = (float)last.bright; o[21] = (float)last.wind[0]; o[22] = (float)last.wind[1];
		// The heights go on for ever, repeated; only where the map begins changes.
		for (int i = 0; i < 3; i++) if (w[i] > 0) { const Sea &s = p[i]->s; const int dx = ((b.map[0] - s.map[0]) % 80 + 80) % 80, dy = ((b.map[1] - s.map[1]) % 80 + 80) % 80; float *h = o + NUMBERS;
			for (int y = 0; y < 80; y++) { const u8 *row = &s.heights[(y + dy) % 80 * 80]; for (int x = 0; x < 80; x++) *h++ += (float)w[i] * row[x + dx < 80 ? x + dx : x + dx - 80]; } }
		struct Seen { double ahead; float v[SHIP]; }; std::vector<Seen> ships; auto find = [](const Sea &s, const auto &ship) -> decltype(&ship) { for (auto &x : s.ships) if (x.id == ship.id && x.kind == ship.kind) return &x; return nullptr; };
		auto add = [&](const auto &ship, const Sea &from) { // where it was not seen yet, or is no more, it is where it was seen first or last
			Vec at; double bow = 0, hull = 0, down = 0; const double looks = from.heading + std::atan2(ship.to_right, ship.to_ahead) / TURN * FULL;
			for (int i = 0; i < 3; i++) { const Sea *s = &p[i]->s; auto *x = find(*s, ship); for (int j = of[i] + 1; !x && j < (int)steps_.size(); j++) s = &steps_[j].s, x = find(*s, ship); if (!x) x = &ship, s = &from;
				const Vec v = place(*s, x->right, x->ahead); at.x += w[i] * v.x; at.y += w[i] * v.y; bow += w[i] * nearest(s->heading + std::atan2(x->to_right, x->to_ahead) / TURN * FULL, looks); hull += w[i] * x->hull; down += w[i] * x->down; }
			const double x = at.x - e.x, y = at.y - e.y, turn = (bow - head) / FULL * TURN; Seen t = { x * n - y * c, { (float)(ship.id & 0xffffff), (float)ship.kind, (float)ship.country, (float)ship.damage, (float)ship.states, (float)hull, (float)(x * c + y * n), 0, (float)down, (float)std::sin(turn), (float)std::cos(turn) } }; t.v[7] = (float)t.ahead; ships.push_back(t);
		};
		for (auto &x : last.ships) add(x, last);
		for (int j = (int)steps_.size() - 2; j >= of[1]; j--) for (auto &x : steps_[j].s.ships) { bool there = false; for (int q = j + 1; q < (int)steps_.size(); q++) there = there || find(steps_[q].s, x); if (!there) add(x, steps_[j].s); }
		std::stable_sort(ships.begin(), ships.end(), [](const Seen &a, const Seen &b) { return a.ahead > b.ahead; }); for (auto &x : ships) out.insert(out.end(), x.v, x.v + SHIP);
		return true;
	}
};
