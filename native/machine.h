// The PC around the game: DOS, DPMI and VESA services, VGA, keyboard, mouse, timer and sound card.
// Ported from tools/original_vm.py; both must stay in step.
// The program is loaded 4 MB above its documented addresses, because video memory would overlap its code.
#pragma once
#include "files.h"
#include "fixes.h"
#include "hover.h"
#include "icons.h"
#include "texts.h"
#include "people.h"
#include "pages.h"
#include "pointers.h"
#include "places.h"
#include "papers.h"
#include "le.h"
#include "sound.h"
#include "moments.h"
#include "battle_map.h"
#include "scripts.h"
#include "crew.h"
#include "deadline.h"
#include "duel.h"
#include "notes.h"
#include "repairs.h"
#include "wide.h"
#include <functional>

struct Quit { int code; };

class Machine : public Cpu {
public:
	static constexpr u32 SHIFT = 0x400000, HEAP = 0x800000, HEAP_END = 0x3000000;
	Drives drives; SoundCard sound;
	double speed = 60e6;                      // instructions per second of game time
	int year = 1996, month = 1, day = 1; double day_ms = 12 * 3600e3; // the clock the game starts with
	std::function<void(const std::string &)> log = [](const std::string &) {};

	Machine() : Cpu(HEAP_END), sound(mem) {}

	// Reads SL.COD from the game drive and prepares the first instruction.
	void boot(const std::string &arguments = " C:\\SL\\") {
		auto f = drives.open("C:\\SL\\SL.COD"); if (!f) throw Fault("SL.COD not found");
		std::vector<u8> d((size_t)f->size); drives.read(*f, d.data(), (u32)d.size()); LeProgram p; p.load(d, mem, SHIFT, DATA_SEL); code(p.code, p.code_end);
		descriptor(CODE_SEL, 0, 0xfffff, 0x9b, 0xc); descriptor(DATA_SEL, 0, 0xfffff, 0x93, 0xc); descriptor(PSP_SEL, PSP, 0xffff, 0x93, 4); descriptor(ENV_SEL, ENV, 0xfff, 0x93, 4);
		descriptor(0x40, 0x400, 0xffff, 0x93, 4); wr<u16>(0x463, 0x3d4); // the BIOS data area, where the sound library looks up the display's port
		load_seg(CS, CODE_SEL); for (int s : { DS, SS, FS }) load_seg(s, DATA_SEL); load_seg(ES, PSP_SEL); load_seg(GS, 0);
		eip = p.entry; r[ESP] = p.stack; set_flags(0x202);
		mem[PSP + 0x80] = (u8)arguments.size(); memcpy(&mem[PSP + 0x81], (arguments + "\r").data(), arguments.size() + 1); wr<u16>(PSP + 0x2c, ENV_SEL);
		static const char E[] = "BLASTER=A220 I7 D1 H5 T6\0PATH=C:\\\0\0\1\0C:\\SL\\SL.COD"; memcpy(&mem[ENV], E, sizeof E);
		mem[IDLE] = 0xcf; memcpy(&mem[IDLE + 16], "\xcd\xfe\xeb\xfc", 4); // default handler: iretd. Then the return from the mouse callback.
		mem[REAL] = 0xcf; mem[REAL + 16] = 0xf4;                          // the same two for real mode
		for (int i = 0; i < 256; i++) { wr<u16>(i * 4, 0); wr<u16>(i * 4 + 2, REAL >> 4); vec_[i] = { CODE_SEL, IDLE }; }
		vram_.assign(0x100000, 0); window = vram_.data(); dta_ = PSP + 0x80; fix(RECRUITS, recruits); fix_bugs(); wide_.insert(); notes_.insert(); crew_.insert(); deadline.insert(); repairs.insert(); moments.insert(); scripts_.insert(); duel_.insert(); battle_map.insert();
	}
	// 0 English, 1 or 2 as on the CD. It is part of the settings the game keeps inside SL.COM; the changed copy goes to the user folder.
	// Call before boot(). The files of the other languages are read from the CD.
	void set_language(int n) {
		static constexpr u32 AT = 3 + 0x2de; auto f = drives.open("C:\\SL\\SL.COM"); if (!f || f->size < 3 + 0x3f1) throw Fault("SL.COM not found");
		u8 b[2], want[2] = { (u8)(n ^ 0xc5), 0xc5 }; f->pos = AT; if (drives.read(*f, b, 2) != 2 || !memcmp(b, want, 2)) return;
		if (n && !drives.exists("C:\\SL\\DIALOG" + std::to_string(n) + ".RES")) throw Fault("The CD is needed for this language");
		f->pos = AT; if (!drives.write(*f, want, 2)) throw Fault("The settings cannot be saved");
	}
	double ms() const { return us_ / 1000; }
	bool quit = false; int exit_code = 0; bool trace = false; // trace: log everything the sound drivers do

	// Runs the game for this much of its own time.
	void run_ms(double n) { double end = us_ + n * 1000; while (us_ < end && !quit) { try { slice(std::min(end, us_ + 250)); } catch (Quit &q) { quit = true; exit_code = q.code; } } catch_up(); }

	static constexpr char ID[] = "Sea Legends quick save 2"; // 1 is the same without the number at the end, see State::seal
	// Everything the game is doing at this moment. Only between calls of run_ms.
	std::vector<u8> snapshot() {
		for (int i = 0; wide_.active() && !quit && i < 20000; i++) run_ms(0.25); // not while the code is changed for a wide picture; that takes a moment
		wide_.stop(); const bool duel = duel_.save_begins(); duel_.remove();
		wide_.remove(); notes_.remove(); crew_.remove(); deadline.remove(); repairs.remove(); moments.remove(); scripts_.remove(); battle_map.remove(); papers.remove(); State s; state(s); s.seal(); wide_.again(); notes_.insert(); crew_.insert(); deadline.insert(); repairs.insert(); moments.insert(); scripts_.insert(); duel_.insert(); if (duel) duel_.save_ends(vram_.data()); battle_map.insert(); papers.again(); return std::move(s.data);
	}
	// Continues from a snapshot. When it cannot be used, this throws and nothing has changed.
	void resume(std::vector<u8> d) {
		std::vector<u8> before = snapshot(); auto files = std::move(open_); open_.clear();
		try { if (d.size() > sizeof ID && d[sizeof ID - 2] != '1' && !State::open(d)) throw std::runtime_error("The quick save is damaged."); State s(std::move(d)); state(s); if (!s.finished()) throw std::runtime_error("The quick save is damaged."); }
		catch (...) { State s(std::move(before)); state(s); open_ = std::move(files); wide_.reset(); notes_.reset(); crew_.reset(); deadline.reset(); repairs.reset(); moments.reset(); scripts_.reset(); duel_.reset(); battle_map.reset(); papers.reset(); throw; }
		for (int i = 0; i < 128; i++) if (down_[i]) key((u8)(i | 0x80)); // nobody holds these keys any more
		wide_.reset(); notes_.reset(); crew_.reset(); deadline.reset(); repairs.reset(); moments.reset(); scripts_.reset(); before_box_.clear(); duel_.reset(); battle_map.reset(); papers.reset(); fix(RECRUITS, recruits); fix_bugs(); // the snapshot has the code as it was then
	}
	enum Mode { SCENE, BATTLE, FENCING };
	Mode playing() const { u32 fence, battle; memcpy(&fence, &mem[SHIFT + 0x1561cc], 4); memcpy(&battle, &mem[SHIFT + 0x14e408], 4); return fence ? FENCING : battle ? BATTLE : SCENE; }
	bool battle_fixes = false, trade_fix = false;
	bool recruits = false;   // the change of that name in fixes.h. Change it with set_recruits once the game runs.
	void set_battle_width(int w) { wide_.width(std::clamp(w, 320, 576) & ~3); } // 320, or as wide as the screen: 240 lines high in these units
	void set_deck_art(u32 views) { wide_.art(views); duel_.art(views); } // which decks are left out, a bit for each view: bow, right, stern, left
	void change_deck_art(u32 views, bool on) { wide_.art(views, on); duel_.art(views, on); } // only these, the others stay as they are
	// The class of the hero's own ship, 0 to 9, or -1: the first of the 248 ships that is in use, belongs to the hero and has them as captain, as the game itself looks for it (0x76c70).
	int own_ship() const {
		auto number = [&](u32 at) { s16 v; memcpy(&v, &mem[SHIFT + at], 2); return v; };
		for (u32 at = 0x13c870; at < 0x13c870 + 208 * 248; at += 208) if (number(at + 196) == 1 && number(at + 200) == 6 && !number(at + 204)) return number(at + 180) >= 0 && number(at + 180) < 10 ? number(at + 180) : -1;
		return -1;
	}
	struct DeckView { int view = -1, damage = 0, guns = 0, ship = 0; };
	// The deck that was left out of the picture, and which pixels of the middle 320x200 lie on top of it.
	DeckView deck(std::vector<u8> &front) { if (mode_ != 0x13 || planar_) return {}; auto d = wide_.deck(vram_.data(), front); return { d.view, d.damage, d.guns, d.ship }; }
	// The sword fight that was left out of the picture (1024 in set_deck_art), and where something else is on the screen; see duel.h.
	using Fight = Duel<Machine>::View; Fight fight(std::vector<u8> &front) { front.clear(); return mode_ == 0x13 && !planar_ ? duel_.view(vram_.data(), pal_, front) : Fight(); }
	void set_fight_ready(bool on) { duel_.ready(on); }
	void set_notes(bool on) { notes_.on = on; } // the price notebook
	void set_crew(bool on) { crew_.on = on; } // the page "Crew and Pay"
	void set_deadlines(bool on) { deadline.on = on; } // the days left for the Indian treasure
	void set_battle_fixes(bool on) { battle_fixes = on; fix(FLEETS, on); repairs.battles(on); } // the mistakes whose correction changes how hard battles are
	void set_contact(bool on) { repairs.contact(on); } // ships that touch, see contact.h
	void set_trade_fix(bool on) { trade_fix = on; fix(TRADE, on); } // changes the prices, see fixes.h
	void set_recruits(bool on) { recruits = on; fix(RECRUITS, on); }
	void fix_bugs() { fix(DIVISION, true); for (auto &f : PRICES) fix(f, true); for (auto &f : BUGS) fix(f, true); set_battle_fixes(battle_fixes); set_trade_fix(trade_fix); }
	// Leaves the code alone when it is not what the fix was made for.
	void fix(const Fix &f, bool on) { auto &from = on ? f.was : f.now, &to = on ? f.now : f.was; u8 *p = &mem[SHIFT + f.at]; if (!memcmp(p, from.data(), from.size())) memcpy(p, to.data(), to.size()); }
	// How many corrections are in place, of how many. For tests.
	std::pair<int, int> corrected() const { int n = repairs.count(), all = repairs.total(); auto look = [&](const Fix &f) { all++; n += !memcmp(&mem[SHIFT + f.at], f.now.data(), f.now.size()); }; for (auto &f : BUGS) look(f); for (auto &f : PRICES) look(f); look(DIVISION); if (battle_fixes) look(FLEETS); if (trade_fix) look(TRADE); return { n, all }; }
	bool skip_intro = false; // presses Escape in each animation before the first menu

	void key(u8 scancode) { if (scancode != 0xe0) down_[scancode & 127] = !(scancode & 128); keys_.push_back(scancode); }
	void mouse(int x, int y, int buttons) {
		int by; x = battle_map.mouse(x, y, buttons, by); int ev = x != mx_ || y != my_ || by != (mouse_.empty() ? battle_map.by() : mouse_.back().ev >> 16); for (int i = 0; i < 2; i++) if ((buttons ^ mb_) >> i & 1) { bool down = buttons >> i & 1; ev |= (down ? 2 : 4) << 2 * i; (down ? press_ : release_)[i]++; }
		mx_ = x; my_ = y; mb_ = buttons; if (!ev) return;
		if (ev == 1 && !mouse_.empty() && (u16)mouse_.back().ev == 1) mouse_.pop_back(); mouse_.push_back({ ev | by * 65536, x, y, buttons });
	}
	int mouse_buttons() const { return mb_; }
	// Lets the game call one of its own functions (documented address) with a text and a number, between two instructions. For tests.
	void call(u32 address, const std::string &text, u32 value) {
		memcpy(ptr(SCRATCH, text.size() + 1), text.c_str(), text.size() + 1); saved_.push_back(save()); enter({ CODE_SEL, SHIFT + address }); intf = true; wr<u32>(r[ESP], IDLE + 16); r[EAX] = SCRATCH; r[EDX] = value;
	}

	// The same at once, for the hooks: returns what the function returns, and nothing else of the game goes on meanwhile. Up to four values in registers, the rest on the stack.
	u32 invoke(u32 address, u32 a = 0, u32 d = 0, u32 b = 0, u32 c = 0, const std::vector<u32> &more = {}) {
		static constexpr u32 BACK = IDLE + 24; Context before = save(); bool stopped = stop; mem[BACK] = 0xeb; mem[BACK + 1] = 0xfe; // waits there
		for (size_t i = more.size(); i--;) push(more[i]); push(BACK); r[EAX] = a; r[EDX] = d; r[EBX] = b; r[ECX] = c; intf = false; eip = SHIFT + address;
		for (int i = 0; eip != BACK; i++) { if (i > 1000000) throw Fault("a function of the game does not return"); run(200); }
		u32 result = r[EAX]; restore(before); stop = stopped; return result;
	}
	// A text where the game can read it.
	u32 scratch(const std::string &text, u32 offset = 0) { memcpy(ptr(SCRATCH + offset, text.size() + 1), text.c_str(), text.size() + 1); return SCRATCH + offset; }

	BattleMap<Machine> battle_map{ *this }; // see battle_map.h
	Moments<Machine> moments{ *this }; Deadline<Machine> deadline{ *this }; Repairs<Machine> repairs{ *this }; Scripts<Machine> scripts_{ *this };
	Icons icons; std::vector<Icons::Hit> taken; Texts texts; std::vector<Written> written; People people; People::Room room; Pages pages; Pages::View page; Places places; Places::View place; Papers<Machine> papers{ *this }; // what was taken out of the last picture
	bool patient = false; // whether a picture that the game is still at work on is not to be seen, see drawing()
	// Takes the icons, the text and the people out of a picture. Without the pointer, which the game draws over them, nothing is hidden, and nothing changes while it moves.
	void replace(std::vector<u8> &px, int w, int h) {
		taken.clear(); written.clear(); room = {}; page = {}; place = {}; const bool other = icons.on() || texts.on() || people.on || pages.on() || places.on; papers.page = nullptr; if (battle_map.view.on && (w != 640 || h != 480)) battle_map.take(px, w, h, std::vector<Covered>(), pal_); if (w != 640 || h != 480 || (!other && !battle_map.wanted())) return;
		std::vector<Covered> pointer = lift(px, w, h); battle_map.take(px, w, h, pointer, pal_);
		const u64 mark = people.on ? people.mark(mem, SHIFT) : 0;
		const bool told = icons.changed || texts.changed || people.changed || pages.changed || places.changed || papers.changed, coloured = memcmp(seen_pal_, pal_, 768), half = patient && drawing(px, coloured); held_ = half && told;
		if (!half && (px != seen_ || coloured || told || mark != seen_mark_)) {
			const bool all = icons.on() && texts.on(); papers.changed |= icons.changed; if (all) papers.find(px, icons); papers.changed = false; std::vector<Icons::Hit> icons_before; std::vector<Written> texts_before; if (seen_paper_) icons_before = seen_taken_, texts_before = seen_written_; papers.page = seen_paper_;
			struct { std::vector<u8> rest; std::vector<Icons::Hit> taken; std::vector<Written> written; People::Room room; Pages::View page; } last; const bool had_page = seen_page_.page >= 0; if (had_page) last = { rest_, seen_taken_, seen_written_, seen_room_, seen_page_ };
			seen_ = px; memcpy(seen_pal_, pal_, 768); icons.changed = texts.changed = false; seen_taken_ = icons.take(px, w, h, pal_); seen_written_ = texts.take(px, w, h, icons, pal_);
			seen_mark_ = mark; people.changed = false; people.take(px, seen_, texts.ink(), mem, SHIFT, pal_, seen_room_);
			if (all && !papers.take(px, pal_)) seen_.clear(), seen_taken_ = std::move(icons_before), seen_written_ = std::move(texts_before); // the picture before stays a moment
			else if (rest_ = px, pages.changed = false, seen_page_ = pages.take(px, seen_, seen_taken_, texts.ink(), pal_); pages.unfinished(seen_page_, had_page))
				seen_.clear(), rest_ = std::move(last.rest), seen_taken_ = std::move(last.taken), seen_written_ = std::move(last.written), seen_room_ = std::move(last.room), seen_page_ = std::move(last.page); // so does this one
			else {
				for (auto &m : seen_page_.marks) if (m.id < Pages::WORDS) seen_written_.erase(std::remove_if(seen_written_.begin(), seen_written_.end(), [&](const Written &t) { const int x = t.x + t.w / 2, y = t.y + t.h / 2; return x >= m.x && y >= m.y && x < m.x + m.w && y < m.y + m.h; }), seen_written_.end());
				for (auto &b : seen_page_.boxes) if (b.id >= Pages::LIGHT_WOOD) for (int c : { 17, 1 }) for (auto &t : texts.tight(px, w, b.x + 8, b.x + b.w - 12, b.y + 8, b.y + b.h - 8, c, pal_)) Pages::written(t.x, t.y, t.w, t.h, t.colour, t.shade, px, seen_page_), seen_written_.push_back(t);
				if (seen_page_.page >= 0 && seen_page_.boxes.empty()) before_box_ = seen_, before_taken_ = seen_taken_, before_written_ = seen_written_;
				else if (seen_page_.page >= 0 && !before_box_.empty() && Pages::beside(seen_, before_box_, seen_page_)) Pages::cut<0>(seen_, before_box_, seen_page_, before_taken_, seen_taken_), Pages::cut<Texts::M>(seen_, before_box_, seen_page_, before_written_, seen_written_);
				places.changed = false; places.look(px, texts.ink(), people.staying(seen_room_), seen_place_); papers.sign(px, texts.ink(), seen_place_.sign, seen_place_.front);
			}
			seen_paper_ = all ? papers.page : nullptr;
		}
		px = rest_; taken = seen_taken_; written = seen_written_; room = seen_room_; page = seen_page_; if (places.on) place = seen_place_, std::generate(place.paper, place.paper + 3, [&, k = 0]() mutable { return papers.paper(pal_, k++); }), place.wanted = Places::wanted(mem, SHIFT), place.bright = Places::bright(mem, SHIFT, pal_), places.clock(mem, SHIFT, place); page.language = std::clamp((int)rd<s16>(SHIFT + 0x128f98), 0, 2); if (page.on()) for (auto &c : pointer) page.front[c.y * w + c.x] = 1;
		auto cover = [&](std::vector<u8> &front, int x, int y, int pw, int ph) { for (auto &c : pointer) if (c.x >= x && c.y >= y && c.x < x + pw && c.y < y + ph) front[(c.y - y) * pw + c.x - x] = 1; };
		for (auto &t : taken) cover(t.front, t.x, t.y, t.w, t.h);
		for (auto &t : written) cover(t.front, t.x - Texts::M, t.y - Texts::M, t.w + 2 * Texts::M, t.h + 2 * Texts::M);
		for (size_t i = 0; i < room.layers.size(); i++) { const auto &l = room.layers[i]; for (auto &c : pointer) if (c.x >= l.x && c.y >= l.y && c.x < l.x + l.w && c.y < l.y + l.h) room.front[c.y * w + c.x] |= 1 << i; }
		papers.page = seen_paper_; papers.cover(pointer); for (auto &c : pointer) { px[c.y * w + c.x] = c.colour; if (!place.front.empty()) place.front[c.y * w + c.x] = 1; }
	}
	Pointers pointers; Pointer pointer; // the new ones, and the one that was taken out of the last picture
	void point(std::vector<u8> &px, int w, int h) {
		pointer = {}; Pointer p; const u32 at = SHIFT + 0x16f31c; if (!pointers.on() || !pointers.find(ptr(at + 8, 2052), pal_, p) || lift(px, w, h).empty()) return;
		p.x = rd<s32>(at); p.y = rd<s32>(at + 4); pointer = p;
	}
	Hover<Machine> hover{ *this }; Target target; // what the pointer of the last picture is over, see hover.h
	// The picture as RGBA. Returns false while the screen is in text mode. other: whether the pixels, the sky or the sea are not those of the last call; if they are, rgba and sea stay as they are,
	// and else only the rows that are not are done again, so rgba has to be the same each time.
	bool picture(std::vector<u8> &rgba, int &w, int &h, bool *other = nullptr) {
		const bool world = mode_ == 0x13 && !planar_; if (world && (duel_.fights() ? duel_.waits() : wide_.waits(vram_.data()) || papers.waits())) return false; std::vector<u8> px, own; if (!indices(px, w, h)) return false; const u32 drawn = world ? wide_.drawn() : 0; if (drawn) own = px;
		point(px, w, h); held_ = false; replace(px, w, h); if (held_) return false; target = texts.on() && w == 640 && h == 480 && (pointer.shape >= 0 || !pointers.on()) ? hover.look(mx_, my_, mb_ != 0) : Target(); if (battle_map.view.on) pointer.x += battle_map.by(); if (world) wide_.blue(screen(), px, w), papers.voyage(vram_.data(), pal_);
		const size_t row = w, size = row * h; Last &l = last_; const bool kept = other && rgba.size() == size * 4 && l.px.size() == size && l.w == w && !memcmp(l.pal, pal_, sizeof pal_);
		if (other) *other = !kept || drawn != l.drawn || (drawn && memcmp(l.light, light_, sizeof light_)) || own != l.own || px != l.px; if (other && !*other) return true;
		rgba.resize(size * 4); u32 pal[256]; for (int i = 0; i < 256; i++) { u8 c[4]; for (int k = 0; k < 3; k++) c[k] = (u8)(pal_[3 * i + k] * 255 / 63); c[3] = 255; memcpy(&pal[i], c, 4); }
		for (size_t y = 0; y < size; y += row) if (!kept || drawn || l.drawn || memcmp(&px[y], &l.px[y], row)) { const u8 *p = &px[y]; u8 *q = &rgba[4 * y]; for (size_t i = 0; i < row; i++) memcpy(q + 4 * i, &pal[p[i]], 4); }
		sea = world ? wide_.sea(screen(), px, w) : Sea();
		if (sea.on) { int sum = 0; for (int i = 72; i < 600; i++) sum += pal_[i]; const int full[] = { 15394, 15394, 8538, 9892, 8538 }; sea.bright = std::min(256, sum * 256 / full[std::clamp(sea.kind, 0, 4)] + 1); light(rgba, px, w); }
		if (other) { l.px.swap(px); l.own.swap(own); l.w = w; l.drawn = drawn; memcpy(l.pal, pal_, sizeof pal_); memcpy(l.light, light_, sizeof light_); } else l.px.clear(); return true;
	}
	// The film or the credits that are shown, for "New graphics", which draws them anew; see films.h. The game goes on as always.
	struct FilmView { std::string name; int picture = 0; bool credits = false; }; // as "START0"; the number of the picture from 1, 0 before the first; or how many rows the credits have rolled up
	FilmView film() {
		if (!planar_ || rd<u16>(SHIFT + 0xf36a6) != 320 || rd<u16>(SHIFT + 0xf36a8) != 400) { film_ = {}; old_picture_ = -1; return film_; }
		if (rd<u32>(SHIFT + 0x1bc858)) { // it is set while a film runs
			const int n = (int)rd<u32>(SHIFT + 0x1bc864); std::string name = upper(text(rd<u32>(SHIFT + 0x1bc64c))); name = name.substr(name.rfind('\\') + 1); name = name.substr(0, name.find('.'));
			if (name != film_.name) film_ = { name, 0, false }, old_picture_ = n; // one may follow another at once
			if (n < old_picture_) old_picture_ = -1; if (n != old_picture_) film_.picture = n, old_picture_ = -1; // at first it is still the number of the film before
		} else if (film_.name.empty() && rd<u32>(SHIFT + 0x12956c)) { // the credits: they roll over 401 rows of the screen again and again
			const int row = (crtc_[12] << 8 | crtc_[13]) / 80, from = (int)rd<u32>(SHIFT + 0x129574), r = std::max(film_.credits ? film_.picture : 0, from); film_ = { "", row || r ? r + ((row - 1 - r) % 401 + 401) % 401 : 0, true };
		}
		return film_; // after its end the last picture is still seen for a moment
	}
	// The sky and sea that were left out of the last picture, see wide.h; set_deck_art(16) for that, and the ships with 32 more.
	using Sea = Wide<Machine>::Sea; Sea sea;
	void set_light(float r, float g, float b) { light_[0] = r; light_[1] = g; light_[2] = b; } // on the ships, while the sky is left out: 1 for as they are
	// The same as colour numbers. The colours: red, green and blue of each, 0 to 63.
	const u8 *palette() const { return pal_; }
	bool indices(std::vector<u8> &px, int &w, int &h) {
		if (mode_ == 3) return false;
		if (mode_ == 0x13 && !planar_ && wide_.picture(screen(), px, w)) h = 200;
		else if (planar_) {
			w = rd<u16>(SHIFT + 0xf36a6); h = rd<u16>(SHIFT + 0xf36a8); u32 start = crtc_[12] << 8 | crtc_[13]; if (w < 1 || h < 1 || w > 640 || h > 480) return false; px.resize(w * h);
			for (int i = 0; i < w * h; i++) px[i] = planes_[i & 3][(start + i / 4) & 0xffff];
		} else { w = mode_ == 0x13 ? 320 : 640; h = mode_ == 0x13 ? 200 : mode_ == 0x100 ? 400 : 480; if (mode_ == 0x103) w = 800, h = 600; px.assign(vram_.begin(), vram_.begin() + w * h); if (h == 200) if (const u8 *own = screen(); own != vram_.data()) px.assign(own, own + 64000); }
		return true;
	}

private:
	static constexpr u32 PSP = 0x4000, ENV = 0x5000, VBE = 0x6000, IDLE = 0x7000, REAL = 0x7020, REAL_STACK = 0x8000, SCRATCH = 0xD000, LOWDOS = 0x20000;
	static constexpr u16 CODE_SEL = 8, DATA_SEL = 0x10, PSP_SEL = 0x18, ENV_SEL = 0x20;
	struct Vector { u16 sel; u32 off; } vec_[256] = {};
	double us_ = 0; u32 top_ = HEAP, low_ = LOWDOS; u16 next_sel_ = 0x80; u32 dta_ = 0; int depth_ = 0;
	std::map<int, std::unique_ptr<Drives::File>> open_; std::vector<Drives::Found> found_;
	struct Last { std::vector<u8> px, own; u8 pal[768]; float light[3]; int w; u32 drawn; } last_ = {}; // what the last picture was made of
	FilmView film_; int old_picture_ = -1; float light_[3] = { 1, 1, 1 }; std::vector<u8> day_; // the game's colours of the day, from its file
	// The ships in the colours of the day times the light: those of the game for dawn, dusk and night would be darkened twice, and are too violet for the new sky.
	void light(std::vector<u8> &rgba, const std::vector<u8> &px, int w) {
		if (day_.empty()) { // the palettes of battles lie one after the other, the day's first; 18 and 45 are grey
			day_.assign(768, 0); std::vector<u8> d(768); auto f = drives.open("C:\\BATTLE.RES"); if (f) { f->pos = 0x88135; if (drives.read(*f, d.data(), 768) == 768 && d[54] == 60 && d[56] == 60 && d[135] == 23 && d[137] == 23) day_ = d; }
		}
		const bool own = sea.kind < 2 || !day_[54]; const u8 *p = own ? pal_ : day_.data(); const float by = own ? 1 : sea.bright / 256.f;
		u8 lit[256][3]; for (int i = 0; i < 256; i++) for (int k = 0; k < 3; k++) lit[i][k] = (u8)std::min(255.f, p[3 * i + k] * 255 / 63 * by * light_[k] + 0.5f);
		std::vector<u8> &r = sea.rest; for (int i = 0; i < w * 200; i++) if (Wide<Machine>::is_world(r[i])) memcpy(&rgba[4 * i], lit[px[i]], 3);
		// Where the sky begins, the colours of the ships go on for two pixels, so that nothing of the original's shines through at their edges.
		std::vector<u8> done(r); for (int pass = 0; pass < 2; pass++) {
			const std::vector<u8> before(done); std::vector<u8> edge(w); for (int y = 0; y < 200; y++) {
				const u8 *b = &before[y * w], *up = y ? b - w : b, *down = y < 199 ? b + w : b; u8 *e = edge.data(); for (int x = 1; x < w - 1; x++) e[x] = !b[x] & ((b[x - 1] | b[x + 1] | up[x] | down[x]) != 0); e[0] = e[w - 1] = 1; // most of the sky is far from any
				for (int x = 0; x < w; x++) if (int i = y * w + x; e[x] && !before[i]) for (int d : { -1, 1, -w, w }) {
					const int j = i + d; if (j < 0 || j >= 200 * w || (d == -1 && !x) || (d == 1 && x == w - 1) || !before[j]) continue; memcpy(&rgba[4 * i], &rgba[4 * j], 4); done[i] = 1; break;
				}
			}
		}
	}
	const u8 *screen() { return papers.without(vram_.data()); } // in mode 13h, without the chart of a voyage
	Wide<Machine> wide_{ *this }; Notes<Machine> notes_{ *this }; Crew<Machine> crew_{ *this }; Duel<Machine> duel_{ *this };
	std::map<std::string, int> odd_; bool down_[128] = {}; double skip_at_ = 0;

	void state(State &s) {
		char id[sizeof ID]; memcpy(id, ID, sizeof ID); s(id); if (id[sizeof ID - 2] == '1') id[sizeof ID - 2] = '2'; if (memcmp(id, ID, sizeof ID)) throw std::runtime_error("The quick save is from another version.");
		u32 n = (u32)open_.size(); s(n);
		if (s.saving) for (auto &[h, f] : open_) { int number = h; s(number, f->dos, f->pos); }
		else for (u32 i = 0; i < n; i++) { int h; std::string dos; s64 pos; s(h, dos, pos); auto f = drives.open(dos); if (!f) throw std::runtime_error("A file the quick save needs is missing: " + dos); f->pos = pos; open_[h] = std::move(f); }
		n = (u32)found_.size(); s(n); if (!s.saving) found_.assign(std::min<u32>(n, 10000), {}); for (auto &f : found_) s(f.name, f.size);
		Cpu::state(s); sound.state(s);
		s(year, month, day, day_ms, vec_, us_, top_, low_, next_sel_, dta_, depth_, down_, skip_at_, tick_at_, pit_, pit_byte_, pit_low_, tick_, keys_, scan_, slice_us_, slice_start_, mouse_, saved_, in_mouse_, mx_, my_, mb_, press_, release_, range_, mouse_mask_, callback_, callback_regs_, pending_, serving_, pic_mask_);
		s(mode_, bank_, pal_, dac_, dac_read_, planar_, latch_copy_, latch_, mask_, read_plane_, crtc_, seq_, gc_, seq_i_, gc_i_, crtc_i_); s.memory(vram_.data(), vram_.size()); s.memory(planes_[0], sizeof planes_);
		if (!s.saving) { bank_ &= 15; window = planar_ ? nullptr : &vram_[bank_ << 16]; }
	}

	static std::string hex(u32 v) { char b[12]; snprintf(b, sizeof b, "%x", v); return b; }
	u32 where() const { return real ? base[CS] + eip : eip - SHIFT; }
	void odd(const std::string &what) { if (!odd_[what]++) log("not handled: " + what + " at " + hex(where())); }
	void lo(int i, u32 v) { r[i] = r[i] & 0xffff0000 | v & 0xffff; }
	u16 w(int i) const { return (u16)r[i]; }
	std::string text(u32 a, char end = 0) { std::string s; for (u8 c; s.size() < 300 && (c = rd<u8>(a++)) != (u8)end;) s += (char)c; return s; }
	void result(bool ok, u32 code = 0) { cf = !ok; if (!ok) lo(EAX, code); }

	// --- time
	double tick_at_ = 0; u32 pit_ = 65536; int pit_byte_ = 0; u8 pit_low_ = 0; bool tick_ = false; std::deque<u8> keys_; u8 scan_ = 0; u64 done_ = 0; double slice_us_ = 0; u64 slice_start_ = 0;
	// The exact time inside a slice, from the number of instructions done.
	double now() const { return slice_us_ + (double)(executed - slice_start_) * 1e6 / speed; }
	void slice(double until) {
		if (tick_at_ > us_ && tick_at_ < until) until = tick_at_;
		if (us_ >= tick_at_) { tick_ = true; tick_at_ = std::max(tick_at_ + pit_ * 1e6 / 1193182, us_); }
		if (skip_at_ && us_ >= skip_at_) { skip_at_ = 0; key(1); key(0x81); }
		deliver(); slice_us_ = us_; slice_start_ = executed; run(std::max<u64>(1, (u64)((until - us_) * speed / 1e6)), true);
		us_ = std::max(now(), us_); slice_us_ = us_; slice_start_ = executed; housekeeping();
	}
	void housekeeping() {
		sound.advance(us_); if (!sound.notes.empty()) { catch_up(); for (auto &n : sound.notes) odd(n); sound.notes.clear(); }
		const u32 clock = (u32)((day_ms + us_ / 1000) * 0.0182065); if (rd<u32>(0x46c) != clock) { catch_up(); wr<u32>(0x46c, clock); }
	}
	void enter(Vector v) {
		push(flags()); push(sel[CS]); push(eip); intf = false; load_seg(CS, v.sel); eip = v.off;
	}
	// Whether the game is still at work on this picture, as it draws a text or a glass from top to bottom: it is not that of the look before. Then the picture before stays, but not for long.
	// If something new was told meanwhile that one is not right either, and there is none (held_).
	bool drawing(const std::vector<u8> &px, bool coloured) {
		const bool same = px == looked_, again = same && ms() < looked_at_ + 1; if (!same) looked_ = px; if (!again) looked_at_ = ms();
		if (coloured || rest_.size() != px.size() || (same && !again) || (again && !patience_) || patience_ >= 6) { patience_ = 0; return false; } patience_++; return true;
	}
	std::vector<u8> looked_; double looked_at_ = 0; int patience_ = 0; bool held_ = false;
	std::vector<u8> seen_, rest_; u8 seen_pal_[768] = {}; std::vector<Icons::Hit> seen_taken_; std::vector<Written> seen_written_; People::Room seen_room_; Pages::View seen_page_; std::vector<u8> before_box_; std::vector<Icons::Hit> before_taken_; std::vector<Written> before_written_; Places::View seen_place_; std::shared_ptr<const Papers<Machine>::Page> seen_paper_; u64 seen_mark_ = 0; // the last picture without the pointer, and what came of it
	// Puts back what is behind the pointer. The game keeps its place, its picture and the part of the screen it covers. Nothing is done when they do not fit the picture.
	struct Covered { int x, y; u8 colour; };
	std::vector<Covered> lift(std::vector<u8> &px, int w, int h) {
		const u32 at = SHIFT + 0x16f31c, shape = SHIFT + 0x16f324, under = SHIFT + 0x16fb28; int l = rd<s32>(at), t = rd<s32>(at + 4), pw = rd<u16>(shape), ph = rd<u16>(shape + 2);
		if (!pw || !ph || pw * ph > 2048 || rd<u16>(under) != pw || rd<u16>(under + 2) != ph) return {};
		std::vector<Covered> out; for (int pass = 0; pass < 2; pass++) for (int y = 0; y < ph; y++) for (int x = 0; x < pw; x++) {
			int sx = l + x, sy = t + y; if (sx < 0 || sy < 0 || sx >= w || sy >= h) continue; u8 c = mem[shape + 4 + y * pw + x], b = mem[under + 4 + y * pw + x], &p = px[sy * w + sx];
			if (!pass) { if (p != (c ? c : b)) return {}; } else if (c) out.push_back({ sx, sy, c }), p = b;
		}
		return out;
	}
	struct MouseEvent { int ev, x, y, b; }; std::deque<MouseEvent> mouse_; std::vector<Context> saved_; bool in_mouse_ = false;
	int mx_ = 320, my_ = 240, mb_ = 0, press_[2] = {}, release_[2] = {}, range_[4] = { 0, 639, 0, 479 }; u16 mouse_mask_ = 0; u32 callback_ = 0, callback_regs_ = 0;
	// Gives one waiting interrupt to the game, if it accepts them now.
	void deliver() {
		if (!intf || !(sound.irq || tick_ || !keys_.empty() || !mouse_.empty())) return; catch_up();
		if (sound.irq) { sound.irq = false; irq(8 + SoundCard::IRQ); return; }
		if (real) return;
		if (tick_) { tick_ = false; irq(8); return; }
		if (!keys_.empty()) { scan_ = keys_.front(); keys_.pop_front(); irq(9); return; }
		if (mouse_.empty() || in_mouse_) return; MouseEvent m = mouse_.front(); mouse_.pop_front(); if (!(m.ev & mouse_mask_) || !callback_) return; battle_map.sent(m.x, m.y, m.ev >> 16);
		u32 v[8] = { 0, 0, 0, 0, (u32)m.b, (u32)m.y, (u32)m.x, (u32)(m.ev & mouse_mask_) }; memset(ptr(callback_regs_, 50), 0, 50); memcpy(ptr(callback_regs_, 32), v, 32);
		// The DOS extender keeps the interrupted program's registers safe around this call.
		in_mouse_ = true; saved_.push_back(save()); enter({ CODE_SEL, callback_ }); wr<u32>(r[ESP], IDLE + 16); r[ESI] = 0x7800; r[EDI] = callback_regs_;
	}
	void irq(int n) {
		serving_ |= 1 << (n - 8);
		u16 off = rd<u16>(n * 4), seg = rd<u16>(n * 4 + 2); bool own = seg != REAL >> 4;
		if (!real) { if (vec_[n].off != IDLE) enter(vec_[n]); else if (own) { u8 regs[50] = {}; call_real(regs, seg, off, true); } }
		else if (own) { push16((u16)flags()); push16(sel[CS]); push16((u16)eip); intf = false; load_seg(CS, seg); eip = off; }
		else if (vec_[n].off != IDLE) pending_ = n;
	}
	int pending_ = 0; u8 serving_ = 0; // interrupts begun and not ended; SB16.DIG checks this to tell a real IRQ 7 from noise

	// --- real mode: only the sound drivers run there
	void call_real(u8 *regs, u16 seg, u16 off, bool with_flags) {
		Context c = save(); bool stopped = stop; if (trace) { u32 q[8]; memcpy(q, regs, 32); log("driver " + hex(seg) + " ax=" + hex(q[7]) + " bx=" + hex(q[4]) + " cx=" + hex(q[6]) + " dx=" + hex(q[5])); }
		 u32 v[8]; u16 s[9]; memcpy(v, regs, 32); memcpy(s, regs + 32, 18);
		real = true; r[EDI] = v[0]; r[ESI] = v[1]; r[EBP] = v[2]; r[EBX] = v[4]; r[EDX] = v[5]; r[ECX] = v[6]; r[EAX] = v[7]; set_flags(s[0] & 0xdd5);
		load_seg(ES, s[1]); load_seg(DS, s[2]); load_seg(FS, s[3]); load_seg(GS, s[4]); bool own = s[7] || s[8]; load_seg(SS, own ? s[8] : REAL_STACK >> 4); r[ESP] = own ? s[7] : 0x4000 - 0x400 * depth_; depth_++;
		if (with_flags) push16(s[0]); push16(REAL >> 4); push16(16); load_seg(CS, seg); eip = off; double begin = now();
		auto returned = [&] { return sel[CS] == REAL >> 4 && eip == 17; };
		while (!returned()) {
			run(2000); double t = now(); sound.advance(t); if (intf && !returned()) deliver(); // an interrupt after the end would return past the end
			if (t - begin > 5e6) throw Fault("a sound driver does not return");
		}
		if (trace) log("  returns ax=" + hex(w(EAX)) + " dx=" + hex(w(EDX)) + " after " + std::to_string((int)(now() - begin)) + " us");
		depth_--; v[0] = r[EDI]; v[1] = r[ESI]; v[2] = r[EBP]; v[4] = r[EBX]; v[5] = r[EDX]; v[6] = r[ECX]; v[7] = r[EAX]; s[0] = (u16)flags(); s[1] = sel[ES]; s[2] = sel[DS]; s[3] = sel[FS]; s[4] = sel[GS];
		memcpy(regs, v, 32); memcpy(regs + 32, s, 10); restore(c); stop = stopped; if (pending_) { int n = pending_; pending_ = 0; if (intf) irq(n); }
	}

	// --- interrupts
	void interrupt(int n) override {
		if (real) {
			u16 off = rd<u16>(n * 4), seg = rd<u16>(n * 4 + 2);
			if (seg != REAL >> 4) { push16((u16)flags()); push16(sel[CS]); push16((u16)eip); intf = false; load_seg(CS, seg); eip = off; return; }
			u8 ah = (u8)(r[EAX] >> 8), al = (u8)r[EAX];
			if (n == 0x21 && ah >= 0x3d && ah <= 0x42) int21();
			else if (n == 0x21 && ah == 0x25) { wr<u16>(al * 4, w(EDX)); wr<u16>(al * 4 + 2, sel[DS]); }
			else if (n == 0x21 && ah == 0x35) { lo(EBX, rd<u16>(al * 4)); load_seg(ES, rd<u16>(al * 4 + 2)); }
			else odd("real mode int " + hex(n) + " ax=" + hex(w(EAX)));
			return;
		}
		switch (n) {
			case 0x10: return int10(); case 0x21: return int21(); case 0x2f: return int2f(); case 0x31: return int31(); case 0x33: return int33(); case 0xf4: return duel_.hook(); case 0xf1: return battle_map.hook(); case 0xf0: return papers.hook(); case 0xf7: return repairs.hook(); case 0xf8: return deadline.hook(); case 0xf9: return crew_.hook(); case 0xfa: return scripts_.hook(); case 0xfb: return moments.hook(); case 0xfc: return notes_.hook(); case 0xfd: return wide_.hook(); case 0xfe: in_mouse_ = false; restore(saved_.back()); saved_.pop_back(); stop = true; return;
			case 0x1a: { u32 t = rd<u32>(0x46c); lo(ECX, t >> 16); lo(EDX, t); lo(EAX, 0); return; }
		}
		if (vec_[n].off != IDLE) { enter(vec_[n]); return; }
		if (n < 0x20) throw Fault("processor exception " + hex(n) + " at " + hex(where()));
		odd("int " + hex(n) + " ax=" + hex(w(EAX)));
	}
	void handle(std::unique_ptr<Drives::File> f) { if (!f) return result(false, 2); int h = 5; while (open_.count(h)) h++; open_[h] = std::move(f); r[EAX] = h; result(true); }
	Drives::File *file() { auto it = open_.find(w(EBX)); if (it == open_.end()) { result(false, 6); return nullptr; } return it->second.get(); }
	void next_found() {
		if (found_.empty()) return result(false, 18); auto f = found_.front(); found_.erase(found_.begin());
		u8 b[43] = {}; b[21] = 0x20; b[24] = 0x21; b[25] = 0x20; memcpy(b + 26, &f.size, 4); memcpy(b + 30, f.name.c_str(), std::min<size_t>(12, f.name.size())); memcpy(ptr(dta_ + 21, 22), b + 21, 22); result(true);
	}
	void int21() {
		u8 ah = (u8)(r[EAX] >> 8), al = (u8)r[EAX]; u32 dx = r[EDX], n = r[ECX]; if (real) { dx &= 0xffff; n &= 0xffff; } u32 at = base[DS] + dx;
		if (w(EAX) == 0xff00) { if ((dx & 0xffff) == 0x78) r[EAX] = 0xffff3447; return; } // DOS/4G
		switch (ah) {
			case 0x30: r[EAX] = 6; r[EBX] = 0; return;
			case 0x25: vec_[al] = { sel[DS], dx }; return;
			case 0x35: load_seg(ES, vec_[al].sel & 0xfff8 ? vec_[al].sel : CODE_SEL); r[EBX] = vec_[al].off; return;
			case 0x3d: { std::string name = text(at); log("open " + name); return handle(drives.open(name)); }
			case 0x3c: { std::string name = text(at); log("create " + name); return handle(drives.create(name)); }
			case 0x3e: { bool ok = open_.erase(w(EBX)); return result(ok || w(EBX) < 5, 6); }
			case 0x3f: { auto f = file(); if (!f) return; n = at < HEAP_END ? std::min<u32>(n, HEAP_END - at) : 0; r[EAX] = n ? drives.read(*f, &mem[at], n) : 0; return result(true); }
			case 0x40: {
				if (w(EBX) < 5) { std::string s((char *)ptr(at, n), n); log("says: " + s); r[EAX] = n; return result(true); }
				auto f = file(); if (!f) return; bool ok = drives.write(*f, ptr(at, n), n); if (ok) r[EAX] = n; else log("cannot write " + f->name); return result(ok, 5);
			}
			case 0x42: { auto f = file(); if (!f) return; s64 p = (s32)((u32)w(ECX) << 16 | (dx & 0xffff)) + (al == 1 ? f->pos : al == 2 ? f->size : 0); f->pos = std::max<s64>(0, p); lo(EAX, (u32)f->pos); lo(EDX, (u32)(f->pos >> 16)); return result(true); }
			case 0x44: { u32 v = w(EBX) < 5 ? 0x80d3 : 2; lo(EDX, v); lo(EAX, v); return result(true); }
			case 0x41: { std::string name = text(at); log("delete " + name); return result(drives.remove(name), 2); }
			case 0x56: { std::string name = text(at), t = text(r[EDI]); log("rename " + name + " " + t); return result(drives.rename(name, t), 2); }
			case 0x43: { bool ok = drives.exists(text(at)); if (ok) lo(ECX, 0x20); return result(ok, 2); }
			case 0x4e: { std::string name = text(at); log("find " + name); found_ = drives.list(name); return next_found(); }
			case 0x4f: return next_found();
			case 0x1a: dta_ = at; return; case 0x2f: load_seg(ES, DATA_SEL); r[EBX] = dta_; return;
			case 0x2a: lo(ECX, year); lo(EDX, month << 8 | day); lo(EAX, 1); return;
			case 0x2c: { u64 t = (u64)((day_ms + now() / 1000) / 10); lo(ECX, (u32)(t / 360000 % 24 << 8 | t / 6000 % 60)); lo(EDX, (u32)(t / 100 % 60 << 8 | t % 100)); return; }
			case 0x19: lo(EAX, 0x1902); return; case 0x0e: lo(EAX, 0x0e1a); return;
			case 0x47: memcpy(ptr(r[ESI], 3), "SL", 3); return result(true); case 0x3b: return result(true);
			case 0x36: lo(EAX, 64); lo(EBX, 30000); lo(ECX, 512); lo(EDX, 60000); return;
			case 0x48: { u32 p = allocate(r[EAX] & 0x80000000 ? r[EBX] * 4096 : r[EBX] * 16); if (!p) return result(false, 8); r[EAX] = p; return result(true); }
			case 0x49: case 0x4a: case 0x67: case 0x0d: return result(true);
			case 0x62: lo(EBX, PSP_SEL); return; case 0x09: log("says: " + text(at, '$')); return;
			case 0x4c: throw Quit{ al };
		}
		odd("int 21 ax=" + hex(w(EAX)));
	}
	u32 allocate(u32 n) { n = (n + 0xfff) & ~0xfffu; if (n > HEAP_END - top_) return 0; u32 p = top_; top_ += n; return p; }
	u16 new_selector(u32 b, u32 limit) { u16 s = next_sel_; next_sel_ += 8; if (GDT + next_sel_ > PSP) throw Fault("out of selectors"); descriptor(s, b, limit, 0x93, 4); return s; }

	void int31() {
		u16 ax = w(EAX), bx = w(EBX), cx = w(ECX), dx = w(EDX); u8 *d = &mem[GDT + (bx & 0xfff8)]; cf = false;
		auto reload = [&] { for (int s = 0; s < 6; s++) if (s != CS && (sel[s] & 0xfff8) == (bx & 0xfff8)) load_seg(s, sel[s]); };
		switch (ax) {
			case 0x000: { u16 s = next_sel_; for (int i = 0; i < std::max<int>(1, cx); i++) new_selector(0, 0); lo(EAX, s); return; }
			case 0x001: case 0x004: case 0x005: case 0x101: case 0x102: case 0x304: case 0x600: case 0x601: case 0x702: case 0x703: case 0x800: return;
			case 0x002: lo(EAX, new_selector(bx << 4, 0xffff)); return; case 0x003: lo(EAX, 8); return;
			case 0x006: { u32 b = selector_base(bx); lo(ECX, b >> 16); lo(EDX, b); return; }
			case 0x007: d[2] = (u8)dx; d[3] = dx >> 8; d[4] = (u8)cx; d[7] = cx >> 8; reload(); return;
			case 0x008: { u32 n = cx << 16 | dx; bool g = n > 0xfffff; if (g) n >>= 12; d[0] = (u8)n; d[1] = (u8)(n >> 8); d[6] = d[6] & 0x70 | (g ? 0x80 : 0) | (u8)(n >> 16); return; }
			case 0x009: d[5] = cx & 0x9f | 0x10; d[6] = d[6] & 15 | (cx >> 8 & 0xf0); return;
			case 0x00a: { u16 s = new_selector(0, 0); memcpy(&mem[GDT + s], d, 8); lo(EAX, s); return; }
			case 0x100: { u32 p = low_; if (bx * 16u > VGA - p) { lo(EBX, (VGA - p) / 16); return result(false, 8); } low_ += bx * 16; lo(EAX, p >> 4); lo(EDX, new_selector(p, bx * 16)); return; }
			case 0x200: lo(ECX, rd<u16>((bx & 255) * 4 + 2)); lo(EDX, rd<u16>((bx & 255) * 4)); return;
			case 0x201: wr<u16>((bx & 255) * 4 + 2, cx); wr<u16>((bx & 255) * 4, dx); return;
			case 0x204: lo(ECX, vec_[bx & 255].sel); r[EDX] = vec_[bx & 255].off; return; case 0x205: vec_[bx & 255] = { cx, r[EDX] }; return;
			case 0x300: {
				u8 *p = ptr(base[ES] + r[EDI], 50); int n = bx & 255; u16 off = rd<u16>(n * 4), seg = rd<u16>(n * 4 + 2);
				if (seg == REAL >> 4) return real_service(n, p); { u8 b[50]; memcpy(b, p, 50); call_real(b, seg, off, true); memcpy(p, b, 42); } cf = false; return;
			}
			case 0x301: case 0x302: { u8 *p = ptr(base[ES] + r[EDI], 50), b[50]; memcpy(b, p, 50); u16 a[2]; memcpy(a, p + 42, 4); call_real(b, a[1], a[0], ax == 0x302); memcpy(p, b, 42); cf = false; return; }
			case 0x303: callback_ = r[ESI]; callback_regs_ = r[EDI]; lo(ECX, 0xf100); lo(EDX, 0); return;
			case 0x400: lo(EAX, 0x5a); lo(EBX, 5); lo(ECX, 4); lo(EDX, 0x870); return;
			case 0x500: { u32 v[12] = {}, n = HEAP_END - top_; v[0] = n; v[1] = v[2] = v[3] = v[4] = n / 4096; memcpy(ptr(base[ES] + r[EDI], 48), v, 48); return; }
			case 0x501: { u32 p = allocate((u32)bx << 16 | cx); if (!p) return result(false, 0x8013); lo(EBX, p >> 16); lo(ECX, p); lo(ESI, p >> 16); lo(EDI, p); return; }
			case 0x502: return; case 0x604: lo(EBX, 0); lo(ECX, 0x1000); return;
			case 0x900: case 0x901: case 0x902: lo(EAX, 0x900 | intf); if (ax != 0x902) intf = ax & 1; return;
		}
		odd("dpmi " + hex(ax) + " bx=" + hex(bx)); result(false, 0x8001);
	}
	// Real-mode interrupts the game calls that no driver has taken over.
	void real_service(int n, u8 *p) {
		u32 v[8]; u16 s[9]; memcpy(v, p, 32); memcpy(s, p + 32, 18); u32 &ebx = v[4], &edx = v[5], &ecx = v[6], &eax = v[7]; u16 ax = (u16)eax; u32 at = s[1] * 16 + (v[0] & 0xffff); s[0] &= ~1;
		static const struct { u16 mode, w, h; } MODES[] = { { 0x100, 640, 400 }, { 0x101, 640, 480 }, { 0x103, 800, 600 } };
		if (n == 0x10 && ax == 0x4f00) {
			u8 b[256] = { 'V', 'E', 'S', 'A', 2, 1, 0x80, 1, VBE >> 4 & 0xff, VBE >> 12, 0, 0, 0, 0, 0, 1, VBE >> 4 & 0xff, VBE >> 12, 16 }; memcpy(ptr(at, 256), b, 256);
			for (int i = 0; i < 3; i++) wr<u16>(VBE + 0x100 + 2 * i, MODES[i].mode); wr<u16>(VBE + 0x106, 0xffff); memcpy(&mem[VBE + 0x180], "Recomp", 7); ax = 0x4f;
		} else if (n == 0x10 && ax == 0x4f01) {
			u8 b[256] = {}; ax = 0x14f; for (auto &m : MODES) if (m.mode == (ecx & 0x3fff)) {
				u16 a[] = { 0x1f, 7, 64, 64, 0xa000, 0, 0, 0, m.w, m.w, m.h }; memcpy(b, a, 22); static const u8 T[] = { 8, 16, 1, 8, 1, 4, 0, 1, 1 }; memcpy(b + 22, T, 9); ax = 0x4f;
			}
			if (ax == 0x4f) memcpy(ptr(at, 256), b, 256);
		} else if (n == 0x10) { int k = video(ax, (u16)ebx, (u16)edx); if (k >= 0) ax = (u16)k; }
		else if (n == 0x33 && ax == 0xc) mouse_mask_ = (u16)ecx;
		else if (n == 0x2f && ax == 0x1500) { ebx = 1; ecx = 3; } else if (n == 0x2f && ax == 0x150b) { ax = 1; ebx = 0xadad; }
		else if (n == 0x2f && ax == 0x1510) wr<u16>(s[1] * 16 + (ebx & 0xffff) + 3, 0x100);
		else if (n == 0x21) { s[0] |= 1; if (ax >> 8 != 0x44 && ax >> 8 != 0x19 && ax >> 8 != 0x36 && ax >> 8 != 0x1c && ax >> 8 != 0x32 && ax >> 8 != 0x69) odd("real int 21 ax=" + hex(ax)); }
		else odd("real int " + hex(n) + " ax=" + hex(ax) + " bx=" + hex(ebx));
		eax = eax & 0xffff0000 | ax; memcpy(p, v, 32); memcpy(p + 32, s, 2);
	}
	void int2f() {
		switch (w(EAX)) { case 0x1600: lo(EAX, 0); return; case 0x150b: lo(EAX, 1); lo(EBX, 0xadad); return; case 0x1500: lo(EBX, 1); lo(ECX, 3); return; }
		odd("int 2f ax=" + hex(w(EAX)));
	}
	void int33() {
		u16 ax = w(EAX), cx = w(ECX), dx = w(EDX);
		switch (ax) {
			case 0: lo(EAX, 0xffff); lo(EBX, 2); return; case 7: range_[0] = cx; range_[1] = dx; return; case 8: range_[2] = cx; range_[3] = dx; return;
			case 1: case 2: case 0xf: case 0x10: case 0x13: case 0x1a: return;
			case 3: lo(EBX, mb_); lo(ECX, mx_); lo(EDX, my_); return; case 4: mx_ = cx; my_ = dx; return;
			case 5: case 6: { int *t = ax == 5 ? press_ : release_, i = r[EBX] & 1; lo(EAX, mb_); lo(EBX, t[i]); t[i] = 0; lo(ECX, mx_); lo(EDX, my_); return; }
			case 0xb: lo(ECX, 0); lo(EDX, 0); return; case 0xc: case 0x14: mouse_mask_ = cx; callback_ = r[EDX]; return;
			case 0x1b: lo(EBX, 8); lo(ECX, 8); lo(EDX, 0); return; case 0x24: lo(EBX, 0x820); lo(ECX, 0x400); return;
		}
		odd("int 33 ax=" + hex(ax));
	}

	// --- video
	int mode_ = 3; u32 bank_ = 0; std::vector<u8> vram_; u8 pal_[768] = {}; u32 dac_ = 0, dac_read_ = 0;
	bool planar_ = false, latch_copy_ = false; u8 planes_[4][65536], latch_[4] = {}, mask_ = 15, read_plane_ = 0, crtc_[256] = {}, seq_[256] = {}, gc_[256] = {}, seq_i_ = 0, gc_i_ = 0, crtc_i_ = 0;
	u8 vga_read(u32 o) override { if (!planar_) return vram_[(bank_ << 16 | o) & 0xfffff]; for (int i = 0; i < 4; i++) latch_[i] = planes_[i][o]; return latch_[read_plane_]; }
	void vga_write(u32 o, u8 v) override {
		if (!planar_) { vram_[(bank_ << 16 | o) & 0xfffff] = v; return; }
		for (int i = 0; i < 4; i++) if (mask_ >> i & 1) planes_[i][o] = latch_copy_ ? latch_[i] : v;
	}
	void set_planar(bool on) { if (on && !planar_) { memset(planes_, 0, sizeof planes_); mask_ = 15; read_plane_ = 0; latch_copy_ = false; } planar_ = on; window = on ? nullptr : &vram_[bank_ << 16]; }
	void sequencer(int i, u8 v) { seq_[i] = v; if (i == 4) set_planar(!(v & 8)); else if (i == 2) mask_ = v & 15; }
	void graphics(int i, u8 v) { gc_[i] = v; if (i == 4) read_plane_ = v & 3; else if (i == 5) { latch_copy_ = (v & 3) == 1; if (v & 2 && planar_) odd("vga write mode"); } else if (i == 8 && v != 255 && planar_) odd("vga bit mask"); }
	int video(u16 ax, u16 bx, u16 dx) {
		if (ax == 0x4f05) { if (!(bx >> 8)) { bank_ = dx & 15; if (!planar_) window = &vram_[bank_ << 16]; } return 0x4f; }
		if (ax == 0x4f02 || ax >> 8 == 0) { mode_ = ax == 0x4f02 ? bx & 0x3fff : ax & 0x7f; wide_.hide(); papers.hide(); log("video mode " + hex(mode_)); if (mode_ > 0x100) skip_intro = false, skip_at_ = 0; else if (skip_intro && mode_ == 0x13) skip_at_ = now() + 300e3; std::fill(vram_.begin(), vram_.end(), 0); bank_ = 0; crtc_[12] = crtc_[13] = 0; set_planar(false); return ax == 0x4f02 ? 0x4f : ax; }
		if (ax == 0x4f03 || ax == 0x4f07) return 0x4f;
		odd("int 10 ax=" + hex(ax) + " bx=" + hex(bx)); return -1;
	}
	void int10() {
		u16 ax = w(EAX); u32 n = (r[EBX] & 255) * 3, len = std::min<u32>(w(ECX) * 3, 768 - n);
		if (ax == 0x4f03) lo(EBX, mode_); if (ax >> 8 == 0x0f) { lo(EAX, 0x5000 | mode_ & 255); lo(EBX, 0); return; }
		if (ax == 0x1012) { memcpy(pal_ + n, ptr(base[ES] + r[EDX], len), len); return; } if (ax == 0x1017) { memcpy(ptr(base[ES] + r[EDX], len), pal_ + n, len); return; }
		int v = video(ax, w(EBX), w(EDX)); if (v >= 0) lo(EAX, v);
	}

	// --- ports
	u8 pic_mask_ = 0;
	// An access to a sound card takes about a microsecond, at any processor speed. Drivers count on it.
	void bus() { executed += (u64)(speed / 1e6); sound.advance(now()); }
	u32 port_in(u16 p, int size) override {
		if (sound.handles(p)) { bus(); u32 v = sound.in(p) | (size > 1 ? sound.in(p + 1) << 8 : 0); if (trace && p != 0x388) log("in " + hex(p) + " " + hex(v)); return v; }
		switch (p) {
			case 0x60: return scan_; case 0x20: return serving_; case 0xa0: return 0; case 0x21: case 0xa1: return pic_mask_; case 0x64: return 0x14;
			case 0x3da: { double f = std::fmod(now(), 1e6 / 70), line = std::fmod(now(), 31.8); return f < 1000 ? 9 : line < 6 ? 1 : 0; } // 70 pictures a second
			case 0x3c9: { u8 v = pal_[dac_read_ % 768]; dac_read_++; return v; }
			case 0x40: { u32 v = pit_ - 1 - (u32)std::fmod(now() * 1.193182, pit_); bool high = pit_byte_; pit_byte_ ^= 1; return high ? v >> 8 & 255 : v & 255; }
			case 0x61: return (u32)(now() / 15.085) & 1 ? 0x10 : 0; case 0x3cc: return 0x63;
			case 0x3c5: return seq_[seq_i_]; case 0x3cf: return gc_[gc_i_]; case 0x3d5: return crtc_[crtc_i_];
		}
		odd("in " + hex(p)); return 0xff;
	}
	u64 steady(u16 p) override { // see 0x3da above
		if (p != 0x3da) return 0; const double t = now(), f = std::fmod(t, 1e6 / 70), line = std::fmod(t, 31.8), left = f < 1000 ? 1000 - f : std::min(1e6 / 70 - f, line < 6 ? 6 - line : 31.8 - line);
		return left > 0.01 ? (u64)((left - 0.01) * speed / 1e6) : 0;
	}
	void port_out(u16 p, u32 value, int size) override {
		u8 v = (u8)value; if (sound.handles(p)) { bus(); if (trace) log("out " + hex(p) + " " + hex(value)); sound.write(p, v); if (size > 1) sound.write(p + 1, (u8)(value >> 8)); return; }
		switch (p) {
			case 0x3c4: seq_i_ = v; break; case 0x3ce: gc_i_ = v; break; case 0x3d4: crtc_i_ = v; break;
			case 0x3c5: sequencer(seq_i_, v); break; case 0x3cf: graphics(gc_i_, v); break; case 0x3d5: crtc_[crtc_i_] = v; break;
			case 0x3c8: dac_ = v * 3; break; case 0x3c7: dac_read_ = v * 3; break; case 0x3c9: pal_[dac_ % 768] = v & 63; dac_++; break;
			case 0x21: pic_mask_ = v; break; case 0x43: pit_byte_ = 0; break;
			case 0x40: if (!pit_byte_) { pit_low_ = v; pit_byte_ = 1; } else { pit_byte_ = 0; pit_ = pit_low_ | v << 8; if (!pit_) pit_ = 65536; log("timer " + std::to_string(1193182.0 / pit_) + " Hz"); } break;
			case 0x20: if (v == 0x20) serving_ &= serving_ - 1; break; case 0xa0: case 0xa1: case 0x61: case 0x3c6: case 0x42: case 0x3c2: break;
			default: odd("out " + hex(p));
		}
		if (size > 1 && (p == 0x3c4 || p == 0x3ce || p == 0x3d4)) port_out(p + 1, value >> 8, 1);
	}
};
