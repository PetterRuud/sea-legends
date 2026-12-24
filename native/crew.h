// "Crew and Pay": one more line in the captain's list, with a page that says how long the food lasts, what the crew is owed and why
// the leadership falls. The original has all of it, but tells it in pieces or not at all. Nothing is changed or saved.
// Addresses are the documented ones. HOOKS are places where the code is replaced by "int 0xf9", which calls hook().
#pragma once
#include <cmath>
#include <cstring>
#include <vector>
#include "pen.h"

template <class M> class Crew : Pen<M> {
	using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t; using s16 = int16_t; using s32 = int32_t; using P = Pen<M>;
	using P::m; using P::S; using P::language; using P::colour; using P::write; using P::icon;
	enum Reg { A, C, D, B, SP, BP, SI, DI };
	enum : u32 { LIST = 0x34c90, ROOT = 0x13532c, ROW = 0x44890, ROW_END = 0x44892, PAGE = 0x41f30, PAGE_WAIT = 0x42021 };
	struct Hook { u32 at; std::vector<u8> was; };
	inline static const Hook HOOKS[] = { { LIST, { 0x53, 0x52 } }, { ROW, { 0x31, 0xc0 } }, { PAGE, { 0x8b, 0x55, 0xf8 } } };
	static constexpr int ROW_TYPE = 28, PAGE_OF_GOODS = 23; // a type of row whose function does nothing, and the page that lists the towns of one good
	enum Icon { MONEY = 1, CAPTAIN = 6, INFO = 14, FOOD = 43, BOATSWAIN = 60, PEOPLE = 5 };
	static constexpr const char *KEY = "crewpay";
	bool hooked_ = false;

	u32 get(u32 at) const { return m.template rd<u32>(at); }
	int number(u32 at) const { return m.template rd<s16>(S + at); } // 16 bits, at a documented address
	int variable(const char *name) { return (int)m.invoke(0x52e90, m.scratch(name)); }
	bool is(u32 at, const char *text) { return !strcmp((const char *)m.ptr(at, 20), text); }

	enum Word { TITLE, FOOD_FOR, OWED, LATE, MONTH, CREW, CAPTAINS, LEADERSHIP, DAY, DAYS, COIN, COINS, RISES, FALLS, SAME, WHY_FALL, WHY_SAME, WHY_SLOW, PORT_FALL, PORT_SAME, PORT_SLOW, PAY_LATE, NO_FOOD, NO_FOOD_2 };
	const char *word(int n) const {
		static const char *const W[][3] = {
			{ "Crew and Pay", "Mannschaft und Sold", "Equipage et solde" }, { "Food for", "Nahrung f\x81r", "Vivres pour" }, { "Pay owed", "Sold f\x84llig", "Solde due" },
			{ "late for", "seit", "depuis" }, { "This month so far", "Bisher im Monat", "Ce mois-ci" }, { "Crew", "Mannschaft", "Equipage" }, { "Captains", "Kapit\x84ne", "Capitaines" },
			{ "Leadership", "F\x81hrung", "Autorit\x82" }, { "day", "Tag", "jour" }, { "days", "Tage", "jours" }, { "coin", "M\x81nze", "pi\x8a" "ce" }, { "coins", "M\x81nzen", "pi\x8a" "ces" },
			{ "rising", "steigt", "monte" }, { "falling", "sinkt", "baisse" }, { "steady", "gleich", "stable" },
			{ "Leadership falls because", "Die F\x81hrung sinkt, denn", "L'autorit\x82 baisse, car" }, { "It does not rise because", "Sie steigt nicht, denn", "Elle ne monte pas, car" }, { "It rises more slowly because", "Sie steigt langsamer, denn", "Elle monte moins vite, car" },
			{ "At sea it will fall because", "Auf See sinkt sie, denn", "En mer elle baissera, car" }, { "At sea it will not rise because", "Auf See steigt sie nicht, denn", "En mer elle ne montera pas, car" }, { "At sea it will rise slowly because", "Auf See steigt sie langsam, denn", "En mer elle montera peu, car" },
			{ "- the pay is # days late", "- der Sold ist # Tage \x81" "berf\x84llig", "- la solde a # jours de retard" }, { "- there is food for less than", "- die Nahrung reicht keine", "- il y a moins de deux jours" }, { "  two days", "  zwei Tage", "  de vivres" },
		};
		return W[n][language()];
	}
	std::string count(int n, int one) const { return std::to_string(n) + " " + word(one + (n != 1)); }

	struct State { int men = 0, captains = 0, food = 0, debt = 0, late = 0, month = 0, leadership = 0; double days = 0, change = 0; bool pay_late = false, hungry = false, port = false; };
	// The same rules as the original's daily update (0x397c0).
	State state() {
		State s; const int food = number(0x155c28);
		for (int i = 0; i < 248; i++) { u32 ship = 0x13c870 + 208 * i; if (number(ship + 200) != 6 || number(ship + 196) != 1) continue; s.food += number(ship + 4 * food); for (int k = 0x1f; k < 0x22; k++) s.men += number(ship + 4 * k); }
		for (int i = 1; i < 303; i++) { u32 person = 0x135e10 + 70 * i; int is = number(person + 0x44); s.captains += is == 1 || (is == 2 && number(person + 0x42) == 6); }
		s.debt = (s32)get(S + 0x1491f0 + 208 * variable("gboatsw")); s.month = variable("day_money") / 100; s.port = variable("town") != -1; s.leadership = number(0x135e10 + 0x40);
		const int level = (int8_t)m.invoke(0x12430);
		double need = s.men * 0.003, stock = s.food + m.template rd<float>(S + 0x14d358); s.days = need > 0 ? stock / need : 0; s.hungry = need > 0 && s.days < 2;
		if (s.men && s.debt > 0 && variable("money_displayed")) {
			s.late = number(0x14d2ca); int each = s.debt / s.men; u32 table = each < 8 * level + 4 ? 0xccae4 : each < 16 * level + 8 ? 0xccadc : 0xccad4;
			int lost = 100 - m.mem[S + table + std::clamp(s.late / 3, 0, 7)]; s.pay_late = lost > 0; s.change -= std::round(s.leadership * lost / 100.0);
		}
		if (s.hungry) s.change -= std::round(s.leadership * (s.food ? 0.04 : 0.13)); else s.change += level == 0 ? 4 : level == 1 ? 3 : 2; // on average
		return s;
	}

	void page(int dx) {
		const State s = state(); int y = 133; colour();
		auto line = [&](int picture, int label, const std::string &value) { if (picture >= 0) icon(12 + dx, y - 4, picture); write((picture < 0 ? 56 : 38) + dx, y, word(label)); write(190 + dx, y, value); y += 28; };
		line(FOOD, FOOD_FOR, s.men ? count((int)std::min(s.days, 9999.0), DAY) : "-");
		line(MONEY, OWED, count(s.debt, COIN)); if (s.debt > 0 && s.late > 0) line(-1, LATE, count(s.late, DAY));
		line(MONEY, MONTH, count(s.month, COIN)); line(PEOPLE, CREW, std::to_string(s.men)); line(CAPTAIN, CAPTAINS, std::to_string(s.captains));
		const double now = s.port ? 0 : s.men ? s.change : 1; line(INFO, LEADERSHIP, std::to_string(s.leadership) + ", " + word(now > 0 ? RISES : now < 0 ? FALLS : SAME));
		if (!s.pay_late && !s.hungry) return;
		y += 12; const int sign = (s.change > 0) - (s.change < 0); for (int w : { (s.port ? PORT_SAME : WHY_SAME) + sign, s.pay_late ? (int)PAY_LATE : -1, s.hungry ? (int)NO_FOOD : -1, s.hungry ? (int)NO_FOOD_2 : -1 }) if (w >= 0) { std::string text = word(w); if (size_t at = text.find('#'); at != text.npos) text.replace(at, 1, std::to_string(s.late)); write(38 + dx, y, text); y += 20; }
	}

	// Each time a list is about to be shown, so that a game that was going on before there was this page has it too.
	void add_row() {
		u32 captain = get(S + ROOT); if (!captain || !is(captain + 0x34, "hero")) return;
		for (u32 row = get(captain + 0x76); row; row = get(row + 0x82)) if (is(row + 0x34, KEY)) return;
		std::string record(0x4d, 0); auto put = [&](int at, int v) { record[at] = (char)v; record[at + 1] = (char)(v >> 8); };
		record.replace(0x16, strlen(KEY), KEY); put(0x2a, BOATSWAIN); put(0x2c, ROW_TYPE); put(0x47, PAGE_OF_GOODS);
		u32 row = m.invoke(0x6b180, 0x86); if (!row) return; memset(m.ptr(row, 0x86), 0, 0x86);
		m.invoke(0x32070, row, m.scratch(record), captain); m.invoke(0x32250, captain, row);
	}

public:
	bool on = false;
	explicit Crew(M &machine) : P(machine) {}
	void reset() { hooked_ = false; insert(); } // after the memory was replaced
	void insert() { // Leaves the code alone when it is not the known one.
		if (hooked_) return; for (auto &h : HOOKS) if (memcmp(&m.mem[S + h.at], h.was.data(), h.was.size())) return;
		for (auto &h : HOOKS) { memset(&m.mem[S + h.at], 0x90, h.was.size()); m.mem[S + h.at] = 0xcd; m.mem[S + h.at + 1] = 0xf9; } hooked_ = true;
	}
	void remove() { if (!hooked_) return; for (auto &h : HOOKS) memcpy(&m.mem[S + h.at], h.was.data(), h.was.size()); hooked_ = false; }
	void hook() {
		switch (m.eip - 2 - S) {
			case LIST: if (on) add_row(); m.push(m.r[B]); m.push(m.r[D]); return;
			case ROW: { u32 row = m.r[A]; m.r[A] = 0; if (!row || !is(row + 0x34, KEY)) return; strcpy((char *)m.ptr(row + 2, 40), word(TITLE)); memset(m.ptr(row + 0x53, 16), 0, 16); memset(m.ptr(row + 0x6b, 10), 0, 10); m.r[A] = on; return; }
			case PAGE: m.r[D] = get(m.r[BP] - 8); if (!is(m.r[SI] + 0x34, KEY)) return; page(m.template rd<s16>(get(m.r[BP] - 0x1c) + 0x12) - 38); m.eip = S + PAGE_WAIT; return;
		}
		throw Fault("int 0xf9");
	}
};
