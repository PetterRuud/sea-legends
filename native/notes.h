// The price notebook: remembers the last prices of each town the player has seen in a shop, with the date.
// - In the shop the original compares each price with the highest and lowest so far. At that place the notes are taken.
// - They are one text variable of the game's scripts, so the original's own saves (and quick saves) carry them.
// - The list of towns for one good gets the prices; "Trade Info" gets a line that opens a page with the best prices of all goods.
//   Everything is drawn by the original's own functions.
// Addresses are the documented ones. HOOKS are places where the code is replaced by "int 0xfc", which calls hook().
#pragma once
#include <algorithm>
#include <cstring>
#include <string>
#include <vector>

template <class M> class Notes {
	using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t; using s16 = int16_t; using s32 = int32_t;
	static constexpr u32 S = 0x400000;
	enum Reg { A, C, D, B, SP, BP, SI, DI };
	enum : u32 { SEEN = 0x43e7c, TOWNS = 0x410c0, TOWNS_LOOP = 0x41150, TOWNS_END = 0x41229, ROW_MADE = 0x32fe5, ROW = 0x4483b, ROW_SHOWN = 0x44885, ROW_HIDDEN = 0x4481f, PAGE = 0x40280, PAGE_BUTTONS = 0x40292, PAGE_TEXT = 0x402b2, PAGE_WAIT = 0x40af7, PAGE_END = 0x40b35, PAGE_AGAIN = 0x401e7, EVENT = 0x3c5a0, EVENT_LEAVE = 0x3c5bc };
	struct Hook { u32 at; std::vector<u8> was; };
	inline static const Hook HOOKS[] = {
		{ SEEN, { 0x89, 0xc6 } }, { TOWNS, { 0xe9, 0x8b, 0x00, 0x00, 0x00 } }, { ROW_MADE, { 0x8b, 0x4d, 0xf8 } }, { ROW, { 0x8d, 0x56, 0x34 } },
		{ PAGE, { 0x6a, 0x01 } }, { PAGE_TEXT, { 0x6a, 0xff } }, { PAGE_END, { 0x8d, 0xa5, 0x82, 0x00, 0x00, 0x00 } }, { EVENT, { 0x51, 0x89, 0xc1 } },
	};
	static constexpr int TOWN_COUNT = 20, GOODS = 31, ENTRY = 7, SIZE = TOWN_COUNT * GOODS * ENTRY, ROWS = 15, DAYS = 1461; // the calendar repeats after four years
	static constexpr u32 ALL = TOWN_COUNT; // the number of the page with all goods, after the towns
	static constexpr const char *VARIABLE = "port_price_notes", *KEY = "prices";
	struct Note { int buy = 0, sell = 0, day = 0; };
	M &m; bool hooked_ = false; int page_ = 0, pages_ = 0; bool open_ = false, leave_ = false;

	u32 get(u32 at) const { return m.template rd<u32>(at); }
	int number(u32 at) const { return m.template rd<s16>(S + at); } // 16 bits, at a documented address
	bool is(u32 at, const char *text) { return !strcmp((const char *)m.ptr(at, 20), text); }
	int today() { return (int)m.invoke(0x52e90, m.scratch("date")); }
	u32 variable() { u32 at = m.invoke(0x52e90, m.scratch(VARIABLE)); return at && at + SIZE < m.mem.size() && !memchr(&m.mem[at], 0, SIZE) && !m.mem[at + SIZE] ? at : 0; }

	// Numbers in the text: digits to the base of 90, from '#' on.
	static int digits(const u8 *p, int n) { int v = 0; while (n--) v = v * 90 + (*p++ - '#'); return v; }
	static void digits(u8 *p, int n, int v) { while (n--) p[n] = (u8)('#' + v % 90), v /= 90; }
	static Note read(const u8 *p) { return { digits(p, 2), digits(p + 2, 2), digits(p + 4, 3) }; }
	std::vector<Note> all() { std::vector<Note> v(TOWN_COUNT * GOODS); if (u32 at = variable()) for (int i = 0; i < (int)v.size(); i++) v[i] = read(&m.mem[at + ENTRY * i]); return v; }

	void seen() {
		int good = m.mem[S + 0xcc71c + 22 * get(m.r[SP] + 8)], buy = (int)m.r[B], sell = (int)m.r[BP], day = (int)m.r[SI];
		int town = (int)get(m.r[SP] + 0x10); if (town < 0 || town >= TOWN_COUNT || good < 1 || good >= GOODS || buy <= 0 || sell <= 0) return;
		u32 at = variable(); if (!at) { m.invoke(0x52ad0, m.scratch(VARIABLE), m.scratch(std::string(SIZE, '#'), 64)); if (!(at = variable())) return; }
		u8 *p = &m.mem[at + ENTRY * (town * GOODS + good)]; digits(p, 2, std::min(buy, 8099)); digits(p + 2, 2, std::min(sell, 8099)); digits(p + 4, 3, std::clamp(day, 0, 728999));
	}

	// --- drawing, with the original's functions
	int language() const { return std::clamp(number(0x128f98), 0, 2); }
	const char *word(int n) const {
		static const char *const W[][3] = { { "Buy", "Kauf", "Achat" }, { "Sell", "Verk.", "Vente" }, { "Seen", "Am", "Vu" }, { "All prices", "Alle Preise", "Tous les prix" }, { "Buy cheapest", "Billigster Kauf", "Achat au mieux" }, { "Sell best", "Bester Verkauf", "Vente au mieux" }, { "Price", "Preis", "Prix" }, { "Town", "Stadt", "Ville" }, { "Goods", "Waren", "Biens" } };
		return W[n][language()];
	}
	std::string date(int day) const {
		static const char *const MONTHS[] = { "JanFebMarAprMayJunJulAugSepOctNovDec", "JanFebM\x84rAprMaiJunJulAugSepOktNovDez", "JanF\x82vMarAvrMaiJunJulAo\x96SepOctNovD\x82" "c" };
		static const int LENGTH[] = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 };
		int d = day % DAYS, leap = 0; for (int y = 0; y < 4; y++) { int n = y == 1 ? 366 : 365; leap = y == 1; if (d < n) break; d -= n; }
		int month = 0; for (; month < 11; month++) { int n = LENGTH[month] + (leap && month == 1); if (d < n) break; d -= n; }
		std::string name = std::string(MONTHS[language()] + 3 * month, 3), n = std::to_string(d + 1); return language() ? n + " " + name : name + " " + n;
	}
	std::string when(int day, int now) const { return now - day < 365 ? date(day) : ">1" + std::string(language() == 1 ? " J." : language() ? " an" : " yr"); }
	void colour() { m.invoke(0x2f8d0, 0xe); }
	static bool inside(int x, int y) { return x >= 0 && y >= 0 && x < 600 && y < 460; } // the original crashes on text that is off the screen
	void write(int x, int y, const std::string &text) { if (inside(x, y) && !text.empty()) m.invoke(0x318c0, m.scratch(text), x, y); }
	u32 picture(u32 file, int a, int b, int c = -1) { const u32 N = ~0u; u32 id = m.invoke(0x7baeb, S + file, a, b, c, { N, N, N, N, N, N, N }); return id == N ? 0 : m.invoke(0x80920, id, N, N, N, { N, N, N, N, N, N }); }
	void show(int x, int y, u32 sprite) { if (sprite && inside(x, y)) m.invoke(0x934a0, x, y, sprite, m.invoke(0x7dcf0)); }
	std::string town(int t) { return (const char *)m.ptr(S + 0x15131c + 386 * t, 32); }
	std::string good(int g) { return (const char *)m.ptr(S + 0x135380 + 52 * g, 40); }

	// The towns that trade in one good, best price for selling first. The original's list has only those that were visited, without prices.
	void towns() {
		const int x = (s16)m.r[DI], top = m.template rd<s16>(m.r[BP] + 0x72), line = (int)get(m.r[BP] + 0x62), g = m.mem[S + 0xcc71c + 22 * line], now = today(); auto notes = all();
		struct Row { int town, trade; Note n; }; std::vector<Row> rows;
		for (int t = 0; t < TOWN_COUNT; t++) { int trade = number(0x14cc60 + 80 * t + 2 * line); bool passed = number(0x14d2a0 + 2 * t); Note n = notes[t * GOODS + g]; if (n.buy || (passed && trade)) rows.push_back({ t, trade, n }); }
		std::stable_sort(rows.begin(), rows.end(), [](const Row &a, const Row &b) { return a.n.sell > b.n.sell; });
		const int step = std::min(28, (468 - top) / std::max(1, (int)rows.size())); colour();
		for (int i = 0; i < 3; i++) write(COLUMNS[i], top - 38, word(i));
		for (int i = 0; i < (int)rows.size(); i++) {
			auto &r = rows[i]; int y = top + i * step; show(x, y, picture(0x15604d, (int)get(S + 0x151492 + 386 * r.town), 1)); if (u32 arrow = r.trade ? picture(0x155d00, 11, r.trade > 0 ? 14 : 15) : 0; arrow && inside(x + 21, y)) m.invoke(0x93510, x + 21, y, arrow); write(x + 36, y + 3, town(r.town));
			if (r.n.buy) write(COLUMNS[0], y + 3, std::to_string(r.n.buy)), write(COLUMNS[1], y + 3, std::to_string(r.n.sell)), write(COLUMNS[2], y + 3, when(r.n.day, now));
		}
	}
	static constexpr int COLUMNS[] = { 492, 534, 578 };

	// Where each good was cheapest and where it brought most.
	void goods() {
		auto notes = all(); const int now = today(); struct Best { int icon, good, low, high; }; std::vector<Best> rows;
		for (int i = 0; i < 30; i++) {
			int g = m.mem[S + 0xcc71c + 22 * i], low = -1, high = -1; if (g < 1 || g >= GOODS) continue;
			for (int t = 0; t < TOWN_COUNT; t++) { auto &n = notes[t * GOODS + g]; if (!n.buy) continue; if (low < 0 || n.buy < notes[low * GOODS + g].buy) low = t; if (high < 0 || n.sell > notes[high * GOODS + g].sell) high = t; }
			if (low >= 0) rows.push_back({ m.mem[S + 0xcc71d + 22 * i], g, low, high });
		}
		pages_ = ((int)rows.size() + ROWS - 1) / ROWS; colour(); write(44, 16, word(3)); write(152, 16, word(4)); write(388, 16, word(5)); write(44, 38, word(8)); for (int x : { 152, 388 }) write(x, 38, word(6)), write(x + 48, 38, word(7)), write(x + (x > 200 ? 178 : 170), 38, word(2));
		for (int i = page_ * ROWS; i < std::min((int)rows.size(), (page_ + 1) * ROWS); i++) {
			auto &r = rows[i]; int y = 60 + (i - page_ * ROWS) * 27; show(12, y, picture(0x155d0d, 5, r.icon, 0)); write(44, y + 5, good(r.good));
			for (int k = 0; k < 2; k++) { int t = k ? r.high : r.low, x = k ? 388 : 152; auto &n = notes[t * GOODS + r.good]; write(x, y + 5, std::to_string(k ? n.sell : n.buy)); write(x + 48, y + 5, town(t)); write(x + (k ? 178 : 170), y + 5, when(n.day, now)); }
		}
	}

	bool row_made() { // the first town of the list "Trade Info": this row becomes the new one, and the town is made once more
		u32 row = m.r[SI], parent = get(row + 0x7a); if (get(row + 0x7e) || !parent || !is(row + 0x34, "bridg") || !is(parent + 0x34, "cityinfo")) return false;
		strcpy((char *)m.ptr(row + 0x34, 20), KEY); m.template wr<u16>(row + 0x48, m.template rd<u16>(parent + 0x48)); m.invoke(0x322f0, row, 0); return true;
	}
	void row() {
		u32 row = m.r[SI]; m.r[D] = row + 0x34; if (!is(row + 0x34, KEY)) return;
		auto notes = on ? all() : std::vector<Note>(); bool any = std::any_of(notes.begin(), notes.end(), [](const Note &n) { return n.buy; });
		strcpy((char *)m.ptr(row + 2, 40), word(3)); m.mem[row + 0x6b] = 1; m.template wr<u32>(row + 0x53, ALL); m.r[A] = 0; m.eip = S + (any ? ROW_SHOWN : ROW_HIDDEN);
	}
	bool ours() const { return get(get(m.r[BP] + 0x4e) + 0x53) == ALL; }

public:
	bool on = false;
	explicit Notes(M &machine) : m(machine) {}
	void reset() { hooked_ = open_ = leave_ = false; page_ = pages_ = 0; insert(); } // after the memory was replaced
	void insert() { // Leaves the code alone when it is not the known one.
		if (hooked_) return; for (auto &h : HOOKS) if (memcmp(&m.mem[S + h.at], h.was.data(), h.was.size())) return;
		for (auto &h : HOOKS) { memset(&m.mem[S + h.at], 0x90, h.was.size()); m.mem[S + h.at] = 0xcd; m.mem[S + h.at + 1] = 0xfc; } hooked_ = true;
	}
	void remove() { if (!hooked_) return; for (auto &h : HOOKS) memcpy(&m.mem[S + h.at], h.was.data(), h.was.size()); hooked_ = false; }
	void hook() {
		switch (m.eip - 2 - S) {
			case SEEN: m.r[SI] = m.r[A]; if (on) seen(); return;
			case TOWNS: if (on) towns(); m.eip = S + (on ? TOWNS_END : TOWNS_LOOP); return;
			case ROW_MADE: m.r[C] = get(m.r[BP] - 8); if (row_made()) m.r[C]--; return;
			case ROW: row(); return;
			case PAGE: m.push(1); if (!ours()) return; m.push(0); m.r[A] = S + EVENT; m.r[B] = S + 0x3c590; m.r[C] = 0; m.r[D] = 1; m.eip = S + PAGE_BUTTONS; return; // any click goes on, as on the page of a good
			case PAGE_TEXT: if (!ours()) { m.push(~0u); return; } goods(); open_ = true; leave_ = false; m.eip = S + PAGE_WAIT; return;
			case EVENT: { // what happened on a page that any click closes: a button (4) or a key (2). The button with the hand and Esc leave the page with all goods, also when there is one more.
				u16 what = (u16)m.r[A]; m.push(m.r[C]); m.r[C] = m.r[A]; if (open_ && (what == 4 || (what == 2 && m.r[D] == 0x11b))) leave_ = true, m.eip = S + EVENT_LEAVE; return;
			}
			case PAGE_END: open_ = false; if (ours() && ++page_ < pages_ && !leave_) { m.eip = S + PAGE_AGAIN; return; } page_ = 0; m.r[SP] = m.r[BP] + 0x82; return;
		}
		throw Fault("int 0xfc");
	}
};
