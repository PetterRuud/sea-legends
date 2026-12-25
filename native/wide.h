// Wide sea battles. The original draws a battle 320 pixels wide. While it draws the world (sky, sea, land, ships) it is made to draw
// a wider picture instead, by changing numbers in its code; the middle of that is then copied to its own picture, on which it
// goes on with the deck, instruments and messages. So everything but the world works as before, and only the sides are new.
// The parts of the deck beside its picture are put together from the parts it has.
// Addresses are the documented ones. HOOKS are places where the code is replaced by "int 0xfd", which calls hook().
#pragma once
#include <algorithm>
#include <cmath>
#include <cstring>
#include <string>
#include <vector>

template <class M> class Wide {
	using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t;
	static constexpr u32 S = 0x400000;
	static constexpr u32 PICTURE = 0x200010, ABOVE = 0x238010, TABLES = 0x240000; // memory between the first megabyte and the program, which nothing uses
	enum : u32 { WORLD = 0x51339, WORLD_END = 0x5133c, SKY = 0x1634b, SKY_PANEL = 0x1625c, ROLL_DECK = 0x2ea46, DECK = 0x2eac0, GUN1_RIGHT = 0x2ebd0, GUN1_LEFT = 0x2ece3, GUN2_RIGHT = 0x2ec16, GUN2_LEFT = 0x2ed2c, GUN3 = 0x2ed72, DRAW = 0x8b05f, ROLL_MAST = 0x2df10, SHOW = 0x7de60, SHOWN = 0x516dc, DUEL = 0x71290, MENU = 0x5e030, SKY_END = 0x16594, STRIP = 0x4cfb4, THING = 0x8bba1, FLAG = 0x1d854, DRAW_THING = 0x7e360, MESSAGE = 0x2f5a7, FAR_LAND = 0x4b132, FAR_CUT = 0x4b49b, LAND_COLOURS = 0x11c56, LAND_HEIGHTS = 0x1190d };
	enum : u32 { PANEL_WIND = 0x478b5, PANEL_SHIP = 0x482e5, PANEL_DEPTH = 0x49305, PANEL_WORDS = 0x49ff5 }; // after the five pushes, so that it stays one instruction
	static constexpr u32 ROWS = 20, OWN_ABOVE = 0x1296e4; // ABOVE: the sky just above the picture, which comes into view when the ship rolls
	struct Hook { u32 at; std::vector<u8> was; };
	static std::vector<u8> call_to(u32 at, u32 to) { u32 d = to - at - 5; return { 0xe8, (u8)d, (u8)(d >> 8), (u8)(d >> 16), (u8)(d >> 24) }; }
	inline static const Hook HOOKS[] = {
		{ WORLD, { 0xff, 0x52, 0x10 } }, { WORLD_END, { 0xe8, 0xff, 0x81, 0xfc, 0xff } }, { SKY, { 0xe8, 0x20, 0xa5, 0x03, 0x00 } }, { ROLL_DECK, { 0xe8, 0x85, 0x35, 0xfe, 0xff } }, { DECK, call_to(DECK, DRAW) }, { GUN1_RIGHT, call_to(GUN1_RIGHT, DRAW) }, { GUN1_LEFT, call_to(GUN1_LEFT, DRAW) }, { GUN2_RIGHT, call_to(GUN2_RIGHT, DRAW) }, { GUN2_LEFT, call_to(GUN2_LEFT, DRAW) }, { GUN3, call_to(GUN3, DRAW) }, { ROLL_MAST, { 0xe8, 0xbb, 0x40, 0xfe, 0xff } },
		{ SHOW, { 0x53, 0x52 } }, { SHOWN, call_to(SHOWN, 0x85910) }, { DUEL, { 0x53, 0x51 } }, { MENU, { 0x53, 0x51 } },
		{ SKY_END, { 0x89, 0xec } }, { STRIP, { 0x55, 0x89, 0xe5 } }, { THING, call_to(THING, DRAW_THING) }, { FLAG, call_to(FLAG, DRAW_THING) }, { MESSAGE, { 0x83, 0xec, 0x3c } },
		{ FAR_LAND, { 0x83, 0xec, 0x3c } }, { FAR_CUT, call_to(FAR_CUT, 0x4af30) }, { LAND_COLOURS, { 0x55, 0x8b, 0xec } }, { LAND_HEIGHTS, { 0x55, 0x8b, 0xec } },
		{ PANEL_WIND, { 0x89, 0xe5 } }, { PANEL_SHIP, { 0x89, 0xe5 } }, { PANEL_DEPTH, { 0x89, 0xe5 } }, { PANEL_WORDS, { 0x89, 0xe5 } },
	};
	struct Change { u32 at, was, now; int size; };
	M &m; std::vector<Change> changes_; int w_ = 0, next_ = 0; bool hooked_ = false, active_ = false, drawn_ = false, deck_ = false; int since_ = 0; double replaced_ = 0; // since_: 1: the game has begun a picture since the memory was replaced (at replaced_, ms), 2: and finished it
	struct Kept { u32 at, value; }; std::vector<Kept> kept_;
	struct { bool on = false; u32 r[8], right, corner, at, x; } sky_;
	// A picture of the game: u16 0x400, u32 size, u16 width, height, then runs (0x40 | n, colour) and n colours (n, ...). 0 is transparent.
	struct Sprite { int w = 0, h = 0; std::vector<u8> px; u8 at(int x, int y) const { return x < 0 || y < 0 || x >= w || y >= h ? 0 : px[w * y + x]; } };
	std::vector<u8> shown_; Sprite gun_; int view_ = 0; const u8 *under_ = nullptr; // under_: a voyage without its chart, see papers.h
	// New art instead of the deck and its guns: they are left out here and painted by whoever shows the picture. What the game draws
	// after them (instruments, messages, smoke) has to lie on top, so it goes to an empty picture first.
	struct Deck { int view = -1, damage = 0, guns = 0; }; Deck deck_now_, deck_shown_; std::vector<u8> world_, front_, both_; u32 art_ = 0; bool copying_ = false; // art_: a bit for each view that has some; copying_: the new picture is on its way to the screen

	// A new sky and sea instead of the original's (SEA in art()): what the game draws of them becomes one colour of its sea, KEY, and whoever shows the
	// picture paints there. The sea is a map of heights, 80x80 places of 2048 units, repeated; it is drawn in strips from far to near, at the distances
	// 78 n^2, and ships in between. All that is needed to draw the same waves is kept from the first strip.
	// New ships too (SHIPS in art()): the game's are left out, and where they are is told instead. They are drawn from far to near like everything, so for
	// each pixel of land and smoke it is kept how many ships were drawn before it: those are behind it.
	// New smoke, shots, splashes, hits and fire (SMOKE in art()) are left out and told in the same way.
public:
	static constexpr u8 WORLD_PIXEL = 254; static bool is_world(u8 r) { return r > 100 && r < 255; }
	struct Ship {
		u32 id; int kind, country, damage, states, hull; // kind: 0 warship, 1 hooker, 2 pinnace, 3 galleon, 4 fluyt, 5 pink, 6 battleship, 7 brig, 8 frigate, 9 war galleon, 10 a rowing boat; damage: 0 to states - 1, for a boat its age in steps of the game; hull: it sinks below 100
		int right, ahead, down; float to_right, to_ahead; // from the eye in the game's units, and where its bow points
	};
	struct Effect {
		u32 id; int kind, age, frame; // kind: 0 smoke of a gun, 1 a little smoke, 2 ball, 3 splash, 4 hit, 5 fire on a ship, 6 its smoke, 7 explosion, 8 a piece on the water, see PIECES; age: in steps of the game, about 1/8 second; frame: 0 for a ball, 1 grapeshot, 2 bomb; the picture of a fire, which begins with 0 to 28, burns with 29 to 76 and goes out until 105
		int right, ahead, up, scale, step[3]; // from the eye; step: how far a ball flies in one step of the game, east, north and up
	};
	struct Thing { int kind, x, y, z, turn, state, country; }; // on the land: kind: 0-8 stones, 100-108 trees, 200-206 houses, 300-302 forts, in the order of their pictures; place in units from the middle of the map, east, north and up; turn: 1/1000 of a turn, 0: its front looks east; state: 0, or how whole a fort is, 100 to 200, below 100 it is destroyed; country: whose fort it is
	struct Panel { // instruments and messages (PANELS in art()), told instead of drawn. x and y: the left upper corner as the original has it, of 640x400; step: counts the steps of the game; v is empty when there is only the plate
		int kind, x, y, step; std::vector<int> v; std::vector<std::string> words; // the words in code page 437
		// kind 0, wind and speed: view (0 bow, 1 right, 2 stern, 3 left), heading of the ship and where the wind comes from (1/1000 of a turn), its force (300 to 1000), speed (-96 to 256), class of the ship,
		//   then for each gun on this side its state (0 ready, 1 being loaded, 2 nobody is there to use it) and its place on the original's picture from above, in its pixels from the middle.
		// kind 1, the own ship, and 2, the target: what it is (0 a ship, 1 a fort, 2 a town; the original draws anything else), class, country, all sails, those that are whole, set and wished, how whole the hull is in percent,
		//   and only for the target the shot (0 to 2, -1: none) and aim (0 to 3) of the own guns and how far it is in units; then 1 if it is one of the player's ships. Words: class, name, "ours", the unit of the distance.
		// kind 3, depth: water below the keel in units, kind of ground (0 sand, 1 rocks), class of the ship.
		// kind 4, a message: face (0 to 2, -1: none), steps left. Words: the text.
	};
	struct Sea {
		std::vector<Panel> panels;
		bool on = false; int width = 320, kind = 0, hour = 12, weather = 1, wave = 0; // kind: 0 day, 1 storm, 2 dawn, 3 night, 4 dusk; wave: how high, 0-1000
		int heading = 0, lightning = -1, roll = 0, strips = 0; // heading: 1/1000 of a turn from north over east; lightning: the quarter of the horizon it is in; roll: lines at the sides
		int ends[4] = {}, at[2] = {}, map[2] = {}, eye = 0, horizon = 0, focus = 0, bright = 256, wind[2] = {}; double when = 0; // when: the game began to draw it, in ms; wind: how far it blows in one step of the game, east and north; bright: less than 256 while the picture fades; ends: of a strip, from the eye, for n = 1; at: the eye in the heights below, both 1/65536 places; map: the place of the first of them in the world
		std::vector<u8> heights, rest; std::vector<Ship> ships; std::vector<Effect> effects; int map_of_land = -1; std::vector<Thing> things; // rest: for each pixel of the picture 0 where sky or sea is, WORLD_PIXEL less the number of ships behind it for land and smoke, 255 for what lies on top of the world
	};
private:
	static constexpr u32 SEA = 16, SHIPS = 32, SMOKE = 64, LAND = 128, HAZE = 0xccdc4; u32 haze_ = 0; // the colour of the sea at the horizon
	static constexpr u8 KEY = 171, OPEN = 59, BLUE = 220; Sea sea_now_, sea_shown_; u32 times_ = 1; std::vector<u8> sea_px_, colours_; u32 colours_at_ = 0; bool finished_ = false; // the colours of the sea, 80x80 places too, are KEY while the world is drawn. The game draws the colours between two neighbouring places too: between KEY and the sand of a beach, 172, there are none. Instruments and messages have some of KEY, so it becomes OPEN before they are drawn, a pink only a few portraits have. Where it still shows it becomes BLUE
	static bool is_key(u8 c) { return c == OPEN; }
	static bool is_land(u8 c) { return c <= 70 || (c >= 172 && c <= 196) || c >= 250; } // among the colours of the sea, where the land near by is too: those of VOXELSEA are 104-155 and 211-237
	static constexpr u8 ON_TOP = 255; std::vector<std::vector<u8>> before_; std::vector<u8> behind_, done_; // the world before each ship; how many ships are behind each pixel, or ON_TOP; the world before the first message on it
	const u8 *world() { return active_ ? m.ptr(PICTURE, 200 * w_) : m.ptr(surface(), 64000); }
	// Where a thing is in the world and how it is turned, by all it is fixed to. The game keeps where the eye sees it too (0x1f, 0x23, 0x27 and 0x83, 0x8f), but works that out before the eye has moved and turned
	// in a step, and the sea after it: ships jumped to the side against the sea when one began or stopped to turn. So it is worked out anew, from the eye the sea is seen from.
	struct Frame { double x = 0, y = 0, z = 0, r[4] = { 1, 0, 0, 1 }; bool on = false; }; Frame eye_;
	Frame frame(u32 o) {
		Frame f; f.on = true; auto num = [&](u32 at) { return (int)m.template rd<u32>(o + at); }; auto real = [&](u32 at) { return (double)m.template rd<float>(o + at); };
		for (int i = 0; i < 8 && num(0x13); i++, o = (u32)num(0x13)) { // the world itself has nothing above it
			const double a = real(0x5b), b = real(0x5f), c = real(0x67), d = real(0x6b), *r = f.r; f = { num(0x4f) + a * f.x + b * f.y, num(0x53) + c * f.x + d * f.y, num(0x57) + f.z, { a * r[0] + b * r[2], a * r[1] + b * r[3], c * r[0] + d * r[2], c * r[1] + d * r[3] }, true };
		}
		return f;
	}
	void see(u32 o, int &right, int &ahead, int &up, float *bow = nullptr) { // in the game's units from the eye; bow: how far that points to the right and ahead
		const Frame f = frame(o); const double *e = eye_.r, *r = f.r, x = f.x - eye_.x, y = f.y - eye_.y;
		if (!eye_.on || !(std::abs(x) < 1e6 && std::abs(y) < 1e6)) { right = (int)m.template rd<u32>(o + 0x1f), ahead = (int)m.template rd<u32>(o + 0x23), up = (int)m.template rd<u32>(o + 0x27); if (bow) bow[0] = m.template rd<float>(o + 0x83), bow[1] = m.template rd<float>(o + 0x8f); return; }
		right = (int)std::lround(e[0] * x + e[2] * y), ahead = (int)std::lround(e[1] * x + e[3] * y), up = (int)std::lround(f.z - eye_.z); if (bow) bow[0] = (float)(e[0] * r[1] + e[2] * r[3]), bow[1] = (float)(e[1] * r[1] + e[3] * r[3]);
	}
	bool ship(u32 o) { // true if it is left out
		const u32 made = m.template rd<u32>(o + 0x1b); if (!(art_ & SHIPS) || !sea_now_.on || (made != S + 0x24c20 && made != S + 0x29db0)) return false;
		auto small = [&](u32 at) { return (int)(short)m.template rd<u16>(o + at); };
		Ship s = { o, m.template rd<u8>(o + 0x135), m.template rd<u8>(o + 0x136), 0, m.template rd<u8>(o + 0x415), small(0x143) }; if (s.kind > 9 || s.states < 1) return false; float bow[2]; see(o, s.right, s.ahead, s.down, bow); s.to_right = bow[0], s.to_ahead = bow[1];
		const int strong = s.hull - 100, crew = small(0x412); s.damage = std::clamp(s.states - (crew < 1 ? strong : std::min(small(0x13b) * 80 / crew + 20, strong)) / (100 / s.states + 1), 1, s.states) - 1; // as in 0x1d334
		if (s.country == 6) s.country = variable("hero_flag"); const size_t size = 200 * (active_ ? w_ : 320); before_.emplace_back(world(), world() + size); sea_now_.ships.push_back(s); return true;
	}
	bool boat(u32 o) { // a rowing boat, the same
		if (!(art_ & SHIPS) || !sea_now_.on || m.template rd<u32>(o + 0x1b) != S + 0x19af0) return false; auto num = [&](u32 at) { return (int)m.template rd<u32>(o + at); };
		Ship s = { o, 10, m.template rd<u8>(o + 0x10d), num(6), 0, 100 }; float bow[2]; see(o, s.right, s.ahead, s.down, bow); s.to_right = bow[0], s.to_ahead = bow[1];
		before_.emplace_back(world(), world() + 200 * (active_ ? w_ : 320)); sea_now_.ships.push_back(s); return true;
	}
	bool effect(u32 o) {
		if (!(art_ & SMOKE) || !sea_now_.on) return false; static const u32 KINDS[] = { 0x17310, 0x172d0, 0x2cad0, 0x16e30, 0x16ac0, 0x19ab0, 0x19a70, 0x19a30 };
		const u32 made = m.template rd<u32>(o + 0x1b) - S, *k = std::find(KINDS, std::end(KINDS), made); if (k == std::end(KINDS)) return false; auto num = [&](u32 at) { return (int)m.template rd<u32>(o + at); };
		Effect e = { (u32)num(1), (int)(k - KINDS), num(6), 0, 0, 0, 0, num(0xe5), {} }; see(o, e.right, e.ahead, e.up);
		if (e.kind == 2) { e.frame = m.template rd<u8>(o + 0x112); for (u32 i = 0; i < 3; i++) e.step[i] = num(0x4f + 4 * i) - num(0xf9 + 4 * i); }
		if (e.kind == 5) if (const u32 ship = (u32)num(0x13)) { // as in 0x18660
			const int hull = (short)m.template rd<u16>(ship + 0x143), holed = m.template rd<u8>(ship + 0x148); e.frame = e.age; if (hull < 100) e.frame = 105 - hull / 3; else if (holed > 3) e.frame = holed + 73; else while (e.frame > 76) e.frame -= 48;
			e.frame = std::clamp(e.frame, 0, 105);
		}
		sea_now_.effects.push_back(e); return true;
	}
	// What floats on the water after a hit and where a ship sinks (PIECES in art()): one more kind of Effect, 8; frame: which of the ten pictures; step: how fast it moves: 20 when it swims, 0 on land, anything in the air, and up.
	static constexpr u32 PIECES = 512; static constexpr int PIECE_PICTURES = 419;
	bool piece(u32 o) {
		if (!(art_ & PIECES) || !sea_now_.on || m.template rd<u32>(o + 0x1b) != S + 0x19b90) return false; auto num = [&](u32 at) { return (int)m.template rd<u32>(o + at); };
		Effect e = { (u32)num(1), 8, num(6), std::clamp(num(0xa3) - PIECE_PICTURES, 0, 9), 0, 0, 0, num(0xe5), { num(0xf9), 0, num(0xfd) } }; see(o, e.right, e.ahead, e.up); sea_now_.effects.push_back(e); return true;
	}
	// The guns at the bow (view 0) and the stern (2), which the original never shows: 16 times the places it has for them, and a bit for each where one is left.
	int end_guns(u32 ship, int view) {
		const int first = m.template rd<u8>(ship + 0x447 + view), end = m.template rd<u8>(ship + 0x448 + view); int r = 0; if (end > 64) return 0;
		for (int i = first; i < std::min(end, first + 4); i++) if (m.template rd<u16>(ship + 0x45c + 18 * i)) r += 16 + ((m.template rd<u16>(ship + 0x16b + 2 * i) != 0) << (i - first)); return r;
	}
	bool land(u32 o) { // the same for stones, trees, houses and forts
		if (!(art_ & LAND) || !sea_now_.on) return false; static const u32 KINDS[] = { 0x199b0, 0x199f0, 0x19b40, 0x2bbc0 };
		return std::find(KINDS, std::end(KINDS), m.template rd<u32>(o + 0x1b) - S) != std::end(KINDS);
	}
	void land_things() { // all of the map, seen or not
		sea_now_.map_of_land = (int)m.template rd<u32>(S + 0xccda8); if (sea_now_.map_of_land < 0) return; sea_now_.map_of_land -= 7137; // the number in LAND.RES
		const u32 all = m.template rd<u32>(S + 0x1bc40c), n = m.template rd<u32>(S + 0x1bc420); if (!all || n > 65536) return;
		for (u32 i = 0; i < n; i++) if (const u32 o = m.template rd<u32>(all + 4 * i)) {
			const u32 made = m.template rd<u32>(o + 0x1b) - S; auto num = [&](u32 at) { return (int)m.template rd<u32>(o + at); }; int kind, state = 0, country = 0;
			if (made == 0x199b0) kind = num(0xa3) - 0x1d76; else if (made == 0x199f0) kind = 100 + num(0xa3) - 0x1d6c; else if (made == 0x19b40) kind = 200 + m.template rd<u8>(o + 0x10d);
			else if (made == 0x2bbc0) { kind = 290 + m.template rd<u8>(o + 0x135); state = (short)m.template rd<u16>(o + 0x143); country = m.template rd<u8>(o + 0x136); if (country == 6) country = variable("hero_flag"); } else continue;
			const float turn = std::atan2(m.template rd<float>(o + 0x5f), m.template rd<float>(o + 0x5b)); sea_now_.things.push_back({ kind, num(0x4f), num(0x53), num(0x57), (int)std::lround(turn * 1000 / 6.2831853f), state, country });
		}
	}
	void order() { // the world is finished
		const size_t size = 200 * (active_ ? w_ : 320); const u8 *p = world(); behind_.assign(size, 0); for (size_t k = before_.size(); k--;) if (before_[k].size() == size) for (size_t i = 0; i < size; i++) if (!behind_[i] && before_[k][i] != p[i]) behind_[i] = (u8)std::min<size_t>(k + 1, 100);
		if (before_.empty()) behind_.clear(); before_.clear();
	}
	// The same tilting as in roll() for that. x: 0-319 is the original's picture.
	static int lower(int x, int by) {
		const int n = std::abs(by), step = (318 / (2 * n + 1) + 1) & 0xfe, first = (320 - (2 * n - 1) * step) / 2, sign = by < 0 ? -1 : 1; if (x < 0 || x > 319) { const int k = x < 0 ? -1 - x : x - 320, d = std::max(n, n + (first + k) / step); return x < 0 ? sign * d : -sign * d; }
		return sign * (x < first ? n : x >= 320 - first ? -n : n - 1 - (x - first) / step);
	}
	void tilt(int by) {
		if (behind_.empty() || !by) return; const int w = (int)behind_.size() / 200, d = (w - 320) / 2; const std::vector<u8> was(behind_);
		for (int x = 0; x < w; x++) { const int down = lower(x - d, by); for (int y = 0; y < 200; y++) { const int from = y - down; behind_[w * y + x] = from < 0 || from > 199 ? 0 : was[w * from + x]; } }
	}
	void finish() { // the world is drawn, what comes now lies on top. Before the deck, or at the end when there is none
		if (finished_) return; finished_ = true; order(); if (!sea_now_.on) return; const int w = active_ ? w_ : 320; u8 *p = m.ptr(active_ ? PICTURE : surface(), 200 * w), *q = m.ptr(active_ ? ABOVE : S + OWN_ABOVE, ROWS * w);
		for (u8 *i = p; i < p + 200 * w; i++) *i = *i == KEY ? OPEN : *i == OPEN ? OPEN + 1 : *i; std::replace(q, q + ROWS * w, KEY, OPEN);
	}
	void message() { // one begins, from outside the ship; before them come the sky and the sea
		if (finished_ || !sea_now_.strips) return; finish(); done_.assign(world(), world() + 200 * (active_ ? w_ : 320));
	}
	void messages() { // all are drawn
		if (done_.size() == size_t(200 * (active_ ? w_ : 320))) { behind_.resize(done_.size()); const u8 *p = world(); for (size_t i = 0; i < done_.size(); i++) if (p[i] != done_[i]) behind_[i] = ON_TOP; } done_.clear();
	}
	void own_colours() { // the original's again
		if (haze_) m.template wr<u32>(S + HAZE, haze_), haze_ = 0;
		if (colours_at_) { u8 *p = m.ptr(colours_at_, 6400); for (int i = 0; i < 6400; i++) if (p[i] == KEY) p[i] = colours_[i]; colours_at_ = 0; }
	}
	int variable(const char *name) { // of the game's scripts
		const u32 list = m.template rd<u32>(S + 0x14e684); if (!list) return 0; const u32 data = m.template rd<u32>(list), n = m.template rd<u32>(list + 8); const size_t size = strlen(name) + 1; if (n > 5000) return 0;
		for (u32 i = 0; i < n; i++) if (!memcmp(m.ptr(data + 0x24 * i, 0x24), name, size)) return (int)m.template rd<u32>(data + 0x24 * i + 0x20);
		return 0;
	}
	void sea_begins(u32 sky) {
		const int w = active_ ? w_ : 320; Sea &s = sea_now_; s = {}; s.on = true; s.when = m.ms(); s.width = w; s.kind = (int)m.template rd<u32>(S + 0x14e454); s.wave = (int)m.template rd<u32>(S + 0x14e458); s.hour = variable("time_day"); s.weather = variable("weather");
		const double from = (250 - (int)m.template rd<u32>(S + 0x1296d0)) * 6.283185307 / 1000, strong = (int)m.template rd<u32>(S + 0x1296c8); s.wind[0] = (int)std::lround(-strong * std::cos(from)); s.wind[1] = (int)std::lround(-strong * std::sin(from));
		if ((int)m.template rd<u32>(sky + 0xd8) != -1) s.lightning = (int)m.template rd<u32>(sky + 0xdc);
		memset(m.ptr(active_ ? PICTURE : surface(), 200 * w), KEY, 200 * w); memset(m.ptr(active_ ? ABOVE : S + OWN_ABOVE, ROWS * w), KEY, ROWS * w);
	}
	void strip(u32 o, int n) {
		Sea &s = sea_now_; if (!s.on || s.strips) return; auto num = [&](u32 at) { return (int)m.template rd<u32>(o + at); };
		s.strips = n; s.heading = -num(0xd5); s.eye = num(0xf9); s.horizon = num(0xe5); s.focus = (int)m.template rd<u32>(S + 0xf24b0); const int l[4] = { num(0xfd), -num(0x101), num(0x105), -num(0x109) }; std::copy(l, l + 4, s.ends);
		eye_ = {}; if (const u32 all = m.invoke(0x86cd0)) if (const u32 eye = m.invoke(m.template rd<u32>(m.template rd<u32>(all + 0x1b) + 4) - S, all, m.template rd<u32>(all + 0xd5))) eye_ = frame(eye);
		s.map[0] = num(0xed); s.map[1] = num(0xe9); s.at[0] = num(0xf1) * 32 + (400 - s.map[0]) * 65536; s.at[1] = num(0xf5) * -32 + (400 - s.map[1]) * 65536;
		const u8 *p = m.ptr((u32)num(0xe1) + 4, 6400); s.heights.assign(p, p + 6400);
		if (haze_) { colours_at_ = (u32)num(0xdd) + 4; u8 *c = m.ptr(colours_at_, 6400); colours_.assign(c, c + 6400); for (int i = 0; i < 6400; i++) if (!is_land(c[i])) c[i] = KEY; }
	}
	u8 beyond(int i, int w) const { return (int)behind_.size() != 200 * w ? WORLD_PIXEL : behind_[i] == ON_TOP ? ON_TOP : WORLD_PIXEL - behind_[i]; }
	void sea_ends() { // the picture is finished
		if (!sea_now_.on) return; sea_shown_ = std::move(sea_now_); times_++; sea_now_ = {}; Sea &s = sea_shown_; const u8 *own = under_ ? under_ : m.ptr(surface(), 64000); s.rest.assign(200 * s.width, WORLD_PIXEL);
		if (s.width > 320) for (int i = 0; i < 200 * s.width; i++) s.rest[i] = is_key(m.mem[PICTURE + i]) ? 0 : beyond(i, s.width);
		const bool front = both_.size() == 64000 && deck_shown_.view >= 0; const int d = (s.width - 320) / 2;
		for (int i = 0; i < 64000; i++) { const int at = i / 320 * s.width + d + i % 320; s.rest[at] = front && front_[i] ? 255 : is_key(own[i]) ? 0 : beyond(at, s.width); }
		sea_px_.assign(own, own + 64000);
	}

	// The instruments and messages. The functions that draw them are left out whole, with the plate, but for the one thing 0x478b0 does besides. The conditions are theirs. o: the object that is drawn.
	static constexpr u32 PANELS = 256;
	std::string words(u32 at) { std::string t; if (at) for (u8 c; t.size() < 400 && (c = m.template rd<u8>(at)); at++) t += (char)c; return t; }
	bool panel(u32 at, u32 o) { // true if it is left out
		if (!(art_ & PANELS) || !sea_now_.on) return false; if (m.template rd<u8>(o + 0xc1)) return true; const u8 mode = m.template rd<u8>(S + 0x129024); // 0: from the ship
		auto num = [&](u32 a) { return (int)m.template rd<u32>(a); }; auto small = [&](u32 a) { return (int)(short)m.template rd<u16>(a); }; auto byte = [&](u32 a) { return (int)m.template rd<u8>(a); };
		Panel p = { 4, num(o + 0x1f), num(o + 0x23), num(o + 6), {}, {} };
		if (at == PANEL_WORDS) {
			const int also = byte(o + 0xe3); if (!num(o + 0xd7) || !(mode == 0 || (mode == 3 && also & 1) || (mode == 1 && also & 2))) return true;
			p.x = num(o + 0x4f); p.y = num(o + 0x53); p.v = { num(o + 0xdf), num(o + 0xdb) }; p.words = { words(num(o + 0xd7)) }; sea_now_.panels.push_back(std::move(p)); return true;
		}
		if (mode) return true; const u32 all = m.invoke(0x86cd0); if (!all) return false; auto find = [&](u32 id) { return m.invoke(m.template rd<u32>(m.template rd<u32>(all + 0x1b) + 4) - S, all, id); };
		const u32 eye = find(num(all + 0xd5)), own = eye ? num(eye + 0x13) : 0; auto is_ship = [&](u32 s) { return byte(s) == 0x10 || byte(s) == 0xe; };
		if (at == PANEL_WIND) {
			p.kind = 0; if (!own) { if (num(o + 0x13)) m.template wr<u8>(o + 5, 2); sea_now_.panels.push_back(std::move(p)); return true; } const int view = byte(eye + 0xd5) & 3; float speed = m.template rd<float>(own + 0x986);
			p.v = { view, num(own + 0xc7), num(S + 0x1296d0), num(S + 0x1296c8), std::clamp((int)std::clamp(speed, -1000.f, 1000.f), -96, 256), byte(own + 0x135) };
			for (int k = byte(own + 0x447 + view), n = byte(own + 0x448 + view); k < n; k++) if (const int x = small(own + 0x458 + 18 * k), y = small(own + 0x45a + 18 * k); small(own + 0x16b + 2 * k) > 0 && (x || y))
				for (int v : { small(own + 0x1ed + 6 * k) >= 1 ? 2 : small(own + 0x1eb + 6 * k) >= 1 ? 1 : 0, x, y }) p.v.push_back(v);
		} else if (at == PANEL_DEPTH) {
			p.kind = 3; if (!own) { sea_now_.panels.push_back(std::move(p)); return true; } auto ground = [&](u32 f) { return (int)m.invoke(num(S + f) - S, num(own + 0x4f), num(own + 0x53)); };
			const int free = -ground(0xc1f6c) - small(own + 0x402); p.v = { free, ground(0xc1f70), byte(own + 0x135) };
		} else {
			p.kind = m.template rd<u32>(o + 0x1b) == S + 0x4a870 ? 2 : 1; const u32 s = find(num(o + 0xd7)); if (!s) { sea_now_.panels.push_back(std::move(p)); return true; } const int is = byte(s); if (is != 0x16 && is != 0x12 && !is_ship(s)) return false; const bool far = own && own != s && is_ship(own); // as the original asks
			int country = byte(s + 0x136); const int mine = country == 6; if (mine) country = variable("hero_flag"); const double east = own ? num(own + 0x4f) - num(s + 0x4f) : 0, north = own ? num(own + 0x53) - num(s + 0x53) : 0;
			p.v = { is == 0x16 ? 2 : is == 0x12 ? 1 : 0, byte(s + 0x135), country, small(s + 0x412), small(s + 0x13b), small(s + 0x13d), small(s + 0x13f), std::max(small(s + 0x143) - 100, 0), far ? byte(own + 0x150) : -1, far ? byte(own + 0x36b) : 0, far ? (int)std::sqrt(east * east + north * north) : 0, mine && byte(s + 0x98a) };
			if (is == 0x16) for (int i = 1; i < 8; i++) p.v[i] = 0;
			const u32 language = num(S + 0x128f98), kind = p.v[1]; p.words = { is == 0x16 ? "" : words(s + 0x382 + 20 * language), words(is == 0x16 ? m.invoke(0x24a50, byte(s + 0x10d)) : s + 0x10d), words(S + (language == 1 && (kind < 2 || kind == 6) ? 0x16db2c : 0x16d938)), words(S + 0x16da00) };
		}
		sea_now_.panels.push_back(std::move(p)); return true;
	}

	void number(u32 a, u32 from, u32 to) { // in the instruction at a
		for (u32 i = 0; i < 12; i++) if (m.template rd<u32>(S + a + i) == from) { changes_.push_back({ a + i, from, to, 4 }); return; }
		throw std::runtime_error("not the known code");
	}
	void change(int w) {
		changes_.clear(); w_ = 0; if (w <= 320) return; const u32 W = (u32)w;
		try {
			for (int k = 1; k < 200; k++) number(0x110c5 - 12 * k, (u32)(-320 * k), (u32)(-w * k)); // the columns of the sea and land
			number(0x106ec, 320, W); number(0x104b2, 0x50, W / 4); number(0x104c6, 320, W); number(0x4d03b, 319, W - 1);
			for (u32 a : { 0x104adu, 0x10703u, 0x1070eu, 0x11113u }) number(a, S + 0xc06a2, TABLES);
			for (u32 a : { 0x104c1u, 0x106b9u, 0x106c0u }) number(a, S + 0xc07e2, TABLES + 0x1000);
			// The ends of each row of the sea: 45 degrees left and right of the view, in 1/1000 of a turn.
			const double half = std::atan(w / 320.0), pi = 3.14159265358979; const int a = (int)std::lround(half * 500 / pi);
			number(0x4c2dd, 0x177, 250 + a); number(0x4c307, 0x177, 250 + a);
			for (u32 at : { 0x4c331u, 0x4c359u }) { if (m.mem[S + at] != 0x83 || m.mem[S + at + 2] != 0x7d) throw std::runtime_error("not the known code"); changes_.push_back({ at + 2, 0x7d, (u32)(250 - a), 1 }); }
			float f = m.template rd<float>(S + 0x122140), g = (float)(f / std::cos(a * pi / 500) / std::sqrt(2.0)); u32 x, y; memcpy(&x, &f, 4); memcpy(&y, &g, 4); changes_.push_back({ 0x122140, x, y, 4 });
			number(0x1601c, (u32)-320, (u32)-w); number(0x1602b, 319, W - 1); number(0x160c4, (u32)-320, (u32)-w); number(0x160e4, 319, W - 1); // plain sky and sea
			for (u32 b : { 0x16252u, 0x16341u }) number(b, S + OWN_ABOVE - 4, ABOVE - 4);
			for (u32 b : { 0x154f1u, 0x155e6u, 0x158fcu, 0x1591fu, 0x15931u, 0x1598eu }) number(b, 320, W); // the middle of the view, in half pixels
			w_ = w;
		} catch (std::exception &) { changes_.clear(); }
	}
	void apply(bool on) { for (auto &c : changes_) { u32 v = on ? c.now : c.was; memcpy(&m.mem[S + c.at], &v, c.size); } }
	u32 surface() { return m.template rd<u32>(S + 0xf2558); } // where the game draws

	void begin() {
		if (next_ != w_) change(next_); if (!w_ || active_) return;
		m.template wr<u16>(PICTURE - 4, (u16)w_); m.template wr<u16>(PICTURE - 2, 200); m.template wr<u16>(ABOVE - 4, (u16)w_); m.template wr<u16>(ABOVE - 2, ROWS); kept_.clear();
		const Kept wide[] = { { 0xf2558, PICTURE }, { 0xf255c, (u32)w_ / 2 }, { 0xf2564, 0 }, { 0xf2568, (u32)w_ - 1 }, { 0xf2574, (u32)w_ }, { 0x1bbcb4, (u32)w_ } };
		for (auto &k : wide) { kept_.push_back({ k.at, m.template rd<u32>(S + k.at) }); m.template wr<u32>(S + k.at, k.value); }
		apply(true); active_ = true; deck_ = false;
	}
	void end() {
		if (!active_) return;
		apply(false); for (auto &k : kept_) m.template wr<u32>(S + k.at, k.value); active_ = false; drawn_ = true;
		u8 *to = m.ptr(surface(), 64000); for (int y = 0; y < 200; y++) memcpy(to + 320 * y, &m.mem[PICTURE + w_ * y + side()], 320);
		for (u32 y = 0; y < ROWS; y++) memcpy(&m.mem[S + OWN_ABOVE + 320 * y], &m.mem[ABOVE + w_ * y + side()], 320);
	}
	int side() const { return (w_ - 320) / 2; }
	// Before the deck, the game tilts the picture with the ship: it moves columns down on one side, up on the other (0x11fd0), in steps
	// of one line. This does the same to the sides, one step after the other.
	void roll() {
		finish(); messages(); sea_now_.roll = (short)m.r[2]; tilt((short)m.r[2]); if (!active_) return; end(); m.r[3] = surface();
		const int by = (short)m.r[2], n = by < 0 ? -by : by; if (!n) return;
		const int step = (318 / (2 * n + 1) + 1) & 0xfe, first = (320 - (2 * n - 1) * step) / 2; u8 column[200];
		for (int k = 0; k < side(); k++) {
			const int down = (by < 0 ? -1 : 1) * std::max(n, n + (first + k) / step);
			for (int right = 0; right < 2; right++) {
				const int x = right ? side() + 320 + k : side() - 1 - k; u8 *p = &m.mem[PICTURE + x]; for (int y = 0; y < 200; y++) column[y] = p[w_ * y];
				for (int y = 0; y < 200; y++) { const int from = right ? y + down : y - down; if (from < 200) p[w_ * y] = from >= 0 ? column[from] : m.mem[ABOVE + w_ * std::max(0, (int)ROWS + from) + x]; }
			}
		}
	}
	Sprite sprite(u32 a) {
		Sprite s; if (m.template rd<u16>(a) != 0x400) return s;
		s.w = m.template rd<u16>(a + 6); s.h = m.template rd<u16>(a + 8); const size_t size = (size_t)s.w * s.h; if (size > 64000) return {}; a += 10;
		while (s.px.size() < size) { const u8 c = m.template rd<u8>(a++), n = c & 63; if (!n) return {}; if (c & 64) s.px.insert(s.px.end(), n, m.template rd<u8>(a++)); else for (int i = 0; i < n; i++) s.px.push_back(m.template rd<u8>(a++)); }
		s.px.resize(size); return s;
	}
	static Sprite mirrored(Sprite s) { for (int y = 0; y < s.h; y++) std::reverse(s.px.begin() + s.w * y, s.px.begin() + s.w * (y + 1)); return s; }
	void dot(int x, int y, u8 colour) { // x as in the original: 0-319 is its own picture, the rest are the sides
		if (!colour || y < 0 || y > 199 || x < -side() || x >= 320 + side()) return;
		if (x >= 0 && x < 320) m.ptr(surface() + 320 * y, 320)[x] = colour; else m.mem[PICTURE + w_ * y + side() + x] = colour;
	}
	void draw(const Sprite &s, int x, int y) { for (int j = 0; j < s.h; j++) for (int i = 0; i < s.w; i++) dot(x + i, y + j, s.at(i, j)); }
	static int back_and_forth(int k, int n) { k %= 2 * n; return k < n ? k : 2 * n - 1 - k; }

	// The decks are painted 320 wide. What lies beside them is put together from their own parts, which repeat: gun ports and posts,
	// balusters, shrouds, planks. All numbers were measured in the pictures. FGROUND.RES has six of each view, more and more damaged.
	void deck_sides(const Sprite &a, int view) {
		if (a.w != 320 || a.h != 200) return;
		if (view == 0 || view == 2) { // bow, stern: the rail goes on at its slope
			const double slope = view ? 0.3 : 0.07; const int n = view ? 14 : 12;
			for (int y = 0; y < 200; y++) for (int k = 0; k < side(); k++) { const int from = back_and_forth(k, n), row = (int)std::lround(y - slope * (k + from)); dot(-1 - k, y, a.at(from, row)); dot(320 + k, y, a.at(319 - from, row)); }
			return;
		}
		// The gun decks. The left one is laid out as the mirror image of the right one, which has the raised deck on its right.
		const bool flip = view == 3; const Sprite s = flip ? mirrored(a) : a; auto put = [&](int x, int y, u8 c) { dot(flip ? 319 - x : x, y, c); };
		auto shrouds = [&](int x0, int x1, int rows) { int gap = 0, most = 0; for (int y = 0; y < rows; y++) { bool rope = false; for (int x = x0; x < x1; x++) rope |= s.at(x, y) != 0; gap = rope ? 0 : gap + 1; most = std::max(most, gap); } return most > 12 ? 2 : 5; }; // fewer when they are shot to pieces
		const int fore = shrouds(0, 11, 120), aft = shrouds(306, 320, 80);
		for (int y = 0; y < 200; y++) for (int k = 0; k < side(); k++) {
			int x = 320 + k, from = -1;
			if (y < 86) { const double gap = 14 + 0.05 * y; if (x <= 291 + 0.165 * y + aft * gap) from = (int)std::lround(x - std::ceil((x - 319) / gap) * gap); } // shrouds
			else if (y < 127) from = 305 + (x - 305) % 15; // two balusters
			else if (y < 147) from = 319;                  // the beam below them
			else if (y < 184) from = x - (x - 320 + 116) / 116 * 116; // a gun port and a post
			else from = 319 - back_and_forth(k, 60);       // the floor
			put(x, y, s.at(from, y));
			x = -1 - k; from = -1;
			if (y < 127) { const double gap = 11 + 0.07 * y; if (x >= 1 + 0.245 * y - fore * gap) from = (int)std::lround(x + std::ceil(-x / gap) * gap); }
			else if (y < 149) from = back_and_forth(k, 8); // the rail
			else if (y < 184) from = x + (-x + 113) / 114 * 114;
			else from = back_and_forth(k, 60);
			put(x, y, s.at(from, y));
		}
	}
	// The original cuts the third gun off at the edge of the picture. The second one is whole, and the same seen from the other side.
	// guns: how many are left on this side of the ship.
	void whole_guns(int view, int guns) {
		if (!gun_.w) return; const Sprite back = mirrored(gun_); const int w = gun_.w;
		auto fore = [&](int x) { view == 3 ? draw(gun_, 320 - x - w, 149) : draw(gun_, x, 149); }; auto aft = [&](int x) { view == 3 ? draw(back, 320 - x - w, 147) : draw(back, x, 147); };
		aft(271); if (guns > 3) fore(10 - 114); if (guns > 4) aft(271 + 116);
	}
	// The sky is four pictures, each a quarter of the horizon and 320 wide. The game draws the two around the middle; a wide view may
	// need a third. True if it has to be drawn now.
	bool third_sky() {
		if (!active_ || sky_.on) return false;
		const u32 right = m.template rd<u32>(m.r[5] - 8), corner = m.template rd<u32>(m.r[5] - 0xc), table = m.template rd<u32>(m.template rd<u32>(m.r[5] - 4) + 0xab);
		const int x = (int)m.template rd<u32>(table + corner) / 2 + w_ / 2; u32 panel; int at; // x: where the right one begins
		if (x > 320) panel = (right + 2) & 3, at = x - 640; else if (x + 320 < w_) panel = (right + 1) & 3, at = x + 320; else return false;
		sky_.on = true; memcpy(sky_.r, m.r, 32); sky_.right = right; sky_.corner = corner; sky_.at = table + panel * 12; sky_.x = m.template rd<u32>(sky_.at);
		m.template wr<u32>(m.r[5] - 8, panel); m.template wr<u32>(m.r[5] - 0xc, panel * 12); m.template wr<u32>(sky_.at, (u32)((at - w_ / 2) * 2));
		return true;
	}
	void sky_done() {
		if (!sky_.on) return; sky_.on = false; memcpy(m.r, sky_.r, 32);
		m.template wr<u32>(m.r[5] - 8, sky_.right); m.template wr<u32>(m.r[5] - 0xc, sky_.corner); m.template wr<u32>(sky_.at, sky_.x);
	}
	void push(u32 v) { m.r[4] -= 4; m.template wr<u32>(m.r[4], v); }
	void call(u32 to, u32 back) { push(S + back); m.eip = S + to; }
	bool leave_out() const { return deck_now_.view >= 0; }
	void begin_front() { const u8 *p = m.ptr(surface(), 64000); world_.assign(p, p + 64000); memset(m.ptr(surface(), 64000), 0, 64000); }
	void end_front() {
		deck_shown_ = deck_now_; if (!leave_out()) return; u8 *p = m.ptr(surface(), 64000); front_.assign(p, p + 64000);
		for (int i = 0; i < 64000; i++) if (!p[i]) p[i] = world_[i]; both_.assign(p, p + 64000); deck_now_ = {};
	}
	void show() {
		const bool battle = m.template rd<u32>(m.r[4]) == S + SHOWN || under_; shown_.clear(); if (!battle || !drawn_ || !w_) return;
		shown_.assign(&m.mem[PICTURE], &m.mem[PICTURE] + w_ * 200);
	}

public:
	explicit Wide(M &machine) : m(machine) {}
	bool active() const { return active_ || haze_ || leave_out(); } // between the world and the finished picture
	// The width from the next frame on; 320 is the original.
	void width(int w) { next_ = w; if (w <= 320) shown_.clear(); }
	void reset() { hooked_ = false; insert(); } // after the memory was replaced
	void insert() { active_ = drawn_ = false; since_ = 0; replaced_ = m.ms(); haze_ = colours_at_ = 0; sky_.on = false; deck_now_ = deck_shown_ = {}; sea_now_ = sea_shown_ = {}; copying_ = false; shown_.clear(); again(); }
	void again() { // the hooks: also after a snapshot, when the picture stays on the screen. Leaves the code alone when it is not the known one.
		if (hooked_) return; for (auto &h : HOOKS) if (memcmp(&m.mem[S + h.at], h.was.data(), h.was.size())) return;
		for (auto &h : HOOKS) { memset(&m.mem[S + h.at], 0x90, h.was.size()); m.mem[S + h.at] = 0xcd; m.mem[S + h.at + 1] = 0xfd; } hooked_ = true;
	}
	void remove() { if (!hooked_) return; for (auto &h : HOOKS) memcpy(&m.mem[S + h.at], h.was.data(), h.was.size()); hooked_ = false; }
	void stop() { if (!active()) return; own_colours(); end(); deck_now_ = {}; sea_now_ = {}; hide(); } // whatever is still changed for a picture that never was finished
	// A snapshot has the picture as it was drawn then, with the original's deck, sea and ships or with a hole there: whether nothing else is on the screen (own, 320x200) yet after it was loaded. Not for long: with a
	// question on the screen the game draws no other.
	bool waits(const u8 *own) const { return hooked_ && since_ < 2 && m.ms() - replaced_ < 1500 && (art_ || std::count(own, own + 64000, OPEN) > 8000); }
	void hide() { shown_.clear(); deck_shown_ = {}; sea_shown_ = {}; }
	// The picture on the screen with its sides, or nothing when it has none now. own: the 320x200 pixels of the screen.
	bool picture(const u8 *own, std::vector<u8> &px, int &w) {
		if (shown_.empty()) return false; w = (int)(shown_.size() / 200); // w_ may already be that of the picture being made now
		px = shown_; for (int y = 0; y < 200; y++) memcpy(&px[w * y + (w - 320) / 2], own + 320 * y, 320); return true;
	}
	void art(u32 views) { art_ = views; }
	void art(u32 views, bool on) { if (on && views & ~art_) since_ = 0, replaced_ = m.ms(); art_ = on ? art_ | views : art_ & ~views; } // the picture on the screen still has them
	// What is left of the sea in the picture as it is shown, for when no new one is painted there. own: the 320x200 pixels of the screen.
	void blue(const u8 *own, std::vector<u8> &px, int w) const {
		if (!sea_shown_.on || sea_px_.size() != 64000 || px.size() != (size_t)200 * w) return;
		for (int i = 0; i < 200 * w; i++) if (px[i] == OPEN) { const int x = i % w - (w - 320) / 2, at = i / w * 320 + x; if (x < 0 || x > 319 || (own[at] == OPEN && sea_px_[at] == OPEN)) px[i] = BLUE; }
	}
	// The deck to paint, or view -1. front: which of the 320x200 pixels of the screen lie on top of it.
	Deck deck(const u8 *own, std::vector<u8> &front) const {
		if (deck_shown_.view < 0) return {}; front.resize(64000); u8 *to = front.data(); const u8 *a = front_.data(), *b = both_.data(); const bool all = !copying_; for (int i = 0; i < 64000; i++) to[i] = (a[i] != 0) | (all & (own[i] != b[i])); return deck_shown_; // the pointer is drawn on the screen itself
	}
	u32 drawn() const { return sea_shown_.on ? 2 * times_ + copying_ : 0; } // another number for each picture that sea() is for, 0: none
	// The sky and sea to paint, or none. px: the picture as it is shown, w wide; own: the 320x200 pixels of the screen.
	Sea sea(const u8 *own, const std::vector<u8> &px, int w) const {
		if (!sea_shown_.on || sea_px_.size() != 64000) return {}; Sea s = sea_shown_; if (w != s.width) { // only the middle is shown
			std::vector<u8> r(64000); const int d = (s.width - 320) / 2; for (int i = 0; i < 64000; i++) r[i] = s.rest[i / 320 * s.width + d + i % 320]; s.rest.swap(r); s.width = 320;
		}
		if (px.size() != s.rest.size()) return {};
		// What was drawn since on the screen itself lies on top. When little is left of the picture, another one is there now.
		int free = 0, left = 0; const int d = (s.width - 320) / 2;
		const bool all = copying_;
		for (int y = 0; y < 200; y++) { u8 *r = &s.rest[y * s.width + d]; const u8 *a = own + 320 * y, *b = &sea_px_[320 * y]; for (int x = 0; x < 320; x++) { const u8 same = (a[x] == b[x]) | all, none = !r[x]; free += none; left += none & same; r[x] = same ? r[x] : 255; } }
		return left * 4 < free ? Sea{} : s;
	}
	void hook() {
		switch (m.eip - 2 - S) {
			case WORLD: since_ = std::max(since_, 1); finished_ = false; done_.clear(); deck_now_ = {}; sea_now_ = {}; before_.clear(); behind_.clear(); if (art_ & SEA && !haze_) { haze_ = m.template rd<u32>(S + HAZE); m.template wr<u32>(S + HAZE, KEY); } begin(); { u32 to = m.template rd<u32>(m.r[2] + 0x10); call(to - S, WORLD_END); } return;
			case WORLD_END: if (art_ & LAND && sea_now_.on) land_things(); own_colours(); finish(); messages(); end(); deck_ = false; call(0x19540, 0x51341); return;
			case SKY: if (third_sky()) { m.eip = S + SKY_PANEL; return; } sky_done(); call(0x50870, 0x16350); return;
			case ROLL_DECK: deck_ = active_; gun_ = {}; roll(); call(0x11fd0, 0x2ea4b); return;
			case ROLL_MAST: roll(); call(0x11fd0, 0x2df15); return;
			case DECK:
				view_ = m.template rd<u8>(m.r[7] + 0xd5);
				if (art_ >> view_ & 1) { deck_now_ = { view_, (int)m.template rd<u32>(m.r[7] + 0xa3), view_ & 1 ? 0 : end_guns(m.r[6], view_) }; begin_front(); m.eip = S + DECK + 5; return; }
				if (deck_) deck_sides(sprite(m.r[3]), view_); call(DRAW, DECK + 5); return;
			case GUN1_RIGHT: case GUN1_LEFT: if (leave_out()) { deck_now_.guns = (int)m.r[7]; m.eip += 3; return; } call(DRAW, m.eip - 2 - S + 5); return;
			case GUN2_RIGHT: case GUN2_LEFT: if (leave_out()) { m.eip += 3; return; } if (deck_) gun_ = sprite(m.r[3]); call(DRAW, m.eip - 2 - S + 5); return;
			case GUN3: if (leave_out()) { m.eip = S + GUN3 + 5; return; } if (!deck_ || !gun_.w) { call(DRAW, GUN3 + 5); return; } whole_guns(view_, (int)m.r[7]); m.eip = S + GUN3 + 5; return;
			case SHOW: if (since_) since_ = 2; end(); if (m.template rd<u32>(m.r[4]) == S + SHOWN) { end_front(); copying_ = true; } else if (sea_now_.on && !leave_out()) deck_shown_ = {}; /* a voyage, also straight after a battle */ under_ = m.papers.finished(m.template rd<u32>(m.r[4])); sea_ends(); show(); under_ = nullptr; push(m.r[3]); push(m.r[2]); return;
			case SKY_END: if (art_ & SEA) sea_begins(m.template rd<u32>(m.r[5] - 4)); m.r[4] = m.r[5]; return;
			case STRIP: strip(m.r[0], (int)m.r[2]); push(m.r[5]); m.r[5] = m.r[4]; m.eip++; return;
			case THING: if (ship(m.r[6]) || boat(m.r[6]) || effect(m.r[6]) || piece(m.r[6]) || land(m.r[6])) { m.r[4] += 4; m.eip += 3; return; } call(DRAW_THING, THING + 5); return;
			case FLAG: if ((art_ & SHIPS && !sea_now_.ships.empty()) || (art_ & LAND && sea_now_.on)) { m.r[4] += 4; m.eip += 3; return; } call(DRAW_THING, FLAG + 5); return;
			case MESSAGE: if (!m.template rd<u8>(m.r[0] + 0xc1)) message(); m.r[4] -= 0x3c; return;
			case FAR_LAND: if (art_ & LAND && sea_now_.on) { m.eip = S + 0x4b185; return; } m.r[4] -= 0x3c; return;
			case FAR_CUT: if (!(art_ & LAND) || !sea_now_.on) call(0x4af30, FAR_CUT + 5); return;
			case LAND_COLOURS: case LAND_HEIGHTS: if (art_ & LAND) { m.eip = m.template rd<u32>(m.r[4]); m.r[4] += 4; return; } push(m.r[5]); m.r[5] = m.r[4]; return;
			case PANEL_WIND: case PANEL_SHIP: case PANEL_DEPTH: case PANEL_WORDS: // the object is in eax; five registers and the place it was called from are on the stack
				if (panel(m.eip - 2 - S, m.r[0])) { m.eip = m.template rd<u32>(m.r[4] + 20); m.r[4] += 24; return; }
				m.r[5] = m.r[4]; return;
			case SHOWN: copying_ = false; call(0x85910, SHOWN + 5); return;
			case DUEL: case MENU: since_ = 2; own_colours(); finish(); end(); end_front(); sea_ends(); push(m.r[3]); push(m.r[1]); return;
		}
		throw Fault("int 0xfd");
	}
};
