// The Governor of Tortuga waits 15 days for the Indian treasure (dialogue to_026). The label of its flag on the sea map counts them, and
// the boatswain reminds you when three are left, with the original's own way of calling you back ("Sir! We must ...").
// The mark itself stays as it is; that you were reminded is a variable of the scripts, so it is in the saved games.
#pragma once
#include <algorithm>
#include <cstring>
#include <string>

template <class M> class Deadline {
	using u8 = uint8_t; using u32 = uint32_t; using s32 = int32_t;
	static constexpr u32 S = 0x400000, LABEL = S + 0x60f40; static constexpr u8 WAS[5] = { 0x83, 0xc6, 0x08, 0x31, 0xdb }; // add esi, 8 (from the mark to its text); xor ebx, ebx
	static constexpr u32 STORY = S + 0x167360, ROOM_FOR_TEXT = 0x2000; // behind the usual place for texts
	static constexpr int DAYS = 15, REMIND = 3, TREASURE = 9, FLAG = 17, TORTUGA = 5, GOVERNOR = 2;
	enum { A, C, D, B, SP, BP, SI, DI };
	M &m; bool hooked_ = false, perhaps_said_ = false; // perhaps_said_: PortRemindNow may be 1

	u32 get(u32 at) const { return m.template rd<u32>(at); }
	int variable(const char *name) { return (int)m.invoke(0x52e90, m.scratch(name)); }
	int left(int today) { int since = variable("Date9"); return since ? DAYS - (today - since) : 0; }
	bool reminded() { int since = variable("Date9"); return since && variable("PortRemindDay") == since; }
	// The governor expects you while his next dialogue waits in his room.
	bool promised() const {
		u32 list = get(get(get(get(STORY) + 4 * TORTUGA) + 4 * GOVERNOR) + 4), size = get(list + 12);
		for (u32 i = 0, n = std::min(get(list + 8), 200u); i < n; i++) if (!strcmp((const char *)m.ptr(get(list) + i * size, 20), "_mi_9_2")) return true;
		return false;
	}
	static std::string count(int n) { return std::to_string(n) + (n == 1 ? " day" : " days"); }
	static void blank(std::string &text, const std::string &what, const std::string &now = "") { if (size_t at = text.find(what); at != text.npos && now.size() <= what.size()) text.replace(at, what.size(), now + std::string(what.size() - now.size(), ' ')); }

public:
	bool on = false;
	explicit Deadline(M &machine) : m(machine) {}
	void insert() { if (!hooked_ && !memcmp(&m.mem[LABEL], WAS, 5)) memset(&m.mem[LABEL], 0x90, 5), m.mem[LABEL] = 0xcd, m.mem[LABEL + 1] = 0xf8, hooked_ = true; } // only the known code
	void remove() { if (hooked_) memcpy(&m.mem[LABEL], WAS, 5), hooked_ = false; }
	void reset() { hooked_ = false; perhaps_said_ = true; insert(); } // after the memory was replaced
	void hook() {
		const u32 mark = m.r[SI]; m.r[SI] += 8; m.r[B] = 0; if (!on || get(mark + 4) != FLAG || !variable("Date9")) return;
		const int x = (int)m.invoke(0x753d0, TREASURE) * 2, y = (int)m.invoke(0x753f0, TREASURE) * 12; // as mark_set does it
		if (m.template rd<int16_t>(mark) != x || m.template rd<int16_t>(mark + 2) != (y + 4) / 5) return;
		std::string text = (const char *)m.ptr(mark + 8, 128); while (!text.empty() && text.back() == '.') text.pop_back();
		int n = left(variable("date")); m.r[SI] = m.scratch(text + ": " + (n > 0 ? count(n) : "too late"));
	}
	// Called with each script before it runs. Returns the text to run, which may be another one.
	u32 script(u32 at, std::string text) {
		if (on) perhaps_said_ = true; else if (!perhaps_said_) return at; // off: not one instruction more than the original
		static const std::string HOUR = "time_day=time_day+1", CALL = "dispatch ()";
		if (!text.compare(0, HOUR.size(), HOUR) && text.find(CALL) != text.npos) { // each hour
			const bool said = variable("PortRemindNow"); if (!on) { perhaps_said_ = said; if (!said) return at; }
			std::string run = said ? "PortRemindNow = 0\r\n" + text : text; // he has said it; the next order is the story's own
			int n = on ? left(variable("date") + (variable("time_day") >= 23)) : 0;
			if ( n >= 1 && n <= REMIND && !reminded() && promised())
				run += "\r\nif ( ( is_city ( mapx, mapy ) == -1 ) && ( ( destx != city_x ( 5 ) ) || ( desty != city_y ( 5 ) ) ) )\r\nPortRemindDay = Date9\r\nPortRemindNow = 1\r\n"
					"strcpy ( \"PortRemind\", \"be back on Tortuga in " + count(n) + "\" )\r\ncall_scenario ( 120, 0, 0, 0 )\r\nend\r\n";
			return run.size() == text.size() ? at : m.scratch(run, ROOM_FOR_TEXT);
		}
		const bool visit = text.find("\"sh_112\"") != text.npos, line = text.find("We must \xfeReturnTown") != text.npos; if ((!visit && !line) || !variable("PortRemindNow")) return at;
		std::string was = text; blank(text, "timer_add ( 1, PromptTime2, 81 )"); blank(text, "event_delete ( 1 )"); blank(text, "\xfeReturnTown", "\xfePortRemind"); // not the orders of the first part of the story
		if (text.size() == was.size()) memcpy(m.ptr(at, text.size()), text.data(), text.size()); return at;
	}
};
