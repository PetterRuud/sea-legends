// Corrects mistakes in the original's scripts (SCRIPTS in fixes.h) when the game runs one. The files stay as they are.
// Then deadline.h may change it too, and where the main story ends without a word the boatswain gets one. The first bytes of the function that runs a script are replaced by "int 0xfa", which calls hook().
#pragma once
#include <cstring>
#include <functional>
#include <string>
#include "fixes.h"

template <class M> class Scripts {
	using u8 = uint8_t; using u32 = uint32_t;
	static constexpr u32 AT = 0x400000 + 0x54210; static constexpr u8 WAS[2] = { 0x53, 0x51 }; // push ebx; push ecx
	enum { A, C, D, B };
	M &m; bool hooked_ = false;

	// What the boatswain says where the main story ends without a word (StoryEnds, see SCRIPTS): 1 Miguel got away: the original's own line, sh_136;
	// 2 Miguel is dead; 3 thrown out by the governor of Tortuga. In the three languages, known by the line they replace. Code page 437.
	struct OwnWords { const char *was, *dead, *tortuga; };
	static constexpr OwnWords WORDS[] = {
		{ "Boatswain:\x04" "It seems to me we are late!", "Boatswain:\x04" "Miguel is dead, Sir, and the Earring is lost with him! Now we can never return it to the Indians. We should have taken the dwarf alive.",
			"Boatswain:\x04" "The Governor of Tortuga wants nothing more to do with us, Sir! And who will bring us news from Sir Archibald now? It seems to me we are on our own from here." },
		{ "Bootsmann:\x04" "Ich f\x81rchte, wir werden zu sp\x84t kommen.", "Bootsmann:\x04" "Miguel ist tot, Sir, und der Ohrring ist mit ihm verloren! Jetzt k\x94nnen wir ihn den Indios nie mehr zur\x81" "ckgeben. Wir h\x84tten den Zwerg lebend fangen m\x81ssen.",
			"Bootsmann:\x04" "Der Gouverneur von Tortuga will nichts mehr mit uns zu tun haben, Sir! Und wer bringt uns jetzt Nachricht von Sir Archibald? Ich f\x81rchte, von nun an sind wir auf uns allein gestellt." },
		{ "Je crois que nous sommes en retard!", "Ma\x8ctre d'\x82quipage:\x04" "Miguel est mort, Monsieur, et la Boucle d'oreille est perdue avec lui! Nous ne pourrons plus jamais la rendre aux Indiens. Il fallait prendre le nain vivant.",
			"Ma\x8ctre d'\x82quipage:\x04" "Le Gouverneur de la Tortue ne veut plus entendre parler de nous, Monsieur! Et qui nous apportera maintenant des nouvelles de Sir Archibald? Je crains que nous ne soyons d\x82sormais livr\x82s \x85 nous-m\x88mes." },
	};
	static constexpr u32 ROOM_FOR_WORDS = 0x4000; // behind the texts of deadline.h
	u32 own_words(u32 at, const std::string &text) {
		if (text.size() > 400 || text.compare(0, 7, "boatsw:")) return at;
		for (auto &w : WORDS) if (text.find(w.was) != text.npos) if (int n = (int)m.invoke(0x52e90, m.scratch("StoryEnds")); n > 1)
			return m.scratch(std::string("boatsw:\r\n\t\"") + (n == 2 ? w.dead : w.tortuga) + "\"\r\ndialogue_return (0)\r\ndialogue_not_repeat ()\r\n", ROOM_FOR_WORDS);
		return at;
	}

	static u8 *find(u8 *from, u8 *end, const char *what, size_t n) { for (; end - from >= (ptrdiff_t)n && (from = (u8 *)memchr(from, what[0], end - from - n + 1)); from++) if (!memcmp(from, what, n)) return from; return nullptr; }

public:
	std::function<void(const std::string &)> heard; // told each script the game runs, as it is in the files
	explicit Scripts(M &machine) : m(machine) {}
	void insert() { if (!hooked_ && !memcmp(&m.mem[AT], WAS, 2)) m.mem[AT] = 0xcd, m.mem[AT + 1] = 0xfa, hooked_ = true; } // only the known code
	void remove() { if (hooked_) memcpy(&m.mem[AT], WAS, 2), hooked_ = false; }
	void reset() { hooked_ = false; insert(); } // after the memory was replaced
	void hook() {
		m.push(m.r[B]); m.push(m.r[C]); if (!m.r[A] || m.r[A] >= m.mem.size()) return;
		u8 *text = &m.mem[m.r[A]], *end = (u8 *)memchr(text, 0, &m.mem[0] + m.mem.size() - text); if (!end) return;
		if (heard) heard(std::string((const char *)text, end - text));
		for (auto &f : SCRIPTS) { size_t n = strlen(f.was), k = strlen(f.now); if (u8 *p = find(text, end, f.was, n)) memcpy(p, f.now, k), memset(p + k, ' ', n - k); }
		m.r[A] = own_words(m.deadline.script(m.r[A], std::string((const char *)text, end - text)), std::string((const char *)text, end - text));
	}
};
