// Runs the machine in real time on its own thread.
#pragma once
#include "machine.h"
#include "motion.h"
#include "same.h"
#include <atomic>
#include <chrono>
#include <mutex>
#include <thread>

class Player {
public:
	std::unique_ptr<Machine> machine = std::make_unique<Machine>();
	std::atomic<bool> paused{ false }, running{ false };
	~Player() { stop(); }

	// Returns an error text, or nothing.
	std::string start(const std::string &game, const std::string &cd, const std::string &user, bool sound, int language = -1) {
		try {
			auto &d = machine->drives; d.game = fs::u8path(game); d.user = fs::u8path(user); fs::path c = fs::u8path(cd); std::error_code e; fs::create_directories(d.user, e); cd_place = c;
			if (fs::is_directory(c, e)) d.cd_folder = c; else if (!cd.empty() && !(d.has_image = d.cd.open(c))) return "The CD image cannot be read.";
			machine->sound.enabled = sound; machine->log = [this](const std::string &s) { std::lock_guard<std::mutex> l(lock_); log_ += "[" + std::to_string((s64)machine->ms()) + "] " + s + "\n"; if (log_.size() > 1 << 20) log_.erase(0, 1 << 19); };
			if (language >= 0) machine->set_language(language);
			machine->boot();
		} catch (std::exception &e) { return e.what(); }
		running = true; thread_ = std::thread([this] { loop(); }); return "";
	}
	void stop() { running = false; if (thread_.joinable()) thread_.join(); }
	void key(int code) { std::lock_guard<std::mutex> l(lock_); input_.push_back({ code, 0, 0, 0 }); }
	void mouse(int x, int y, int b) { std::lock_guard<std::mutex> l(lock_); input_.push_back({ -1, x, y, b }); }
	// The newest picture, if there is one since the last call.
	bool picture(std::vector<u8> &out, int &w, int &h) { std::lock_guard<std::mutex> l(lock_); if (!fresh_) return false; fresh_ = false; out.swap(rgba_); taken = icons_; written = texts_; room = room_; page = page_; place = place_; deck = deck_; front = front_; fight = fight_; fight_front.swap(fight_front_); sea.swap(sea_); film = film_; pointer = pointer_; target = target_; map = map_; paper = paper_; w = w_; h = h_; return true; }
	// Which parts of a picture differ from the one before: x, y, width, height of each, in steps of 16 pixels.
	static std::vector<int> changes(const std::vector<u8> &a, const std::vector<u8> &b, int w, int h) {
		std::vector<int> out; const int S = 16;
		for (int y = 0; y < h; y += S) for (int x = 0; x < w; x += S) {
			const int right = std::min(x + S, w), bottom = std::min(y + S, h); bool same = true;
			for (int j = y; j < bottom && same; j++) same = !memcmp(&a[4 * (w * j + x)], &b[4 * (w * j + x)], 4 * (right - x));
			if (same) continue;
			size_t i = 0; for (; i < out.size(); i += 4) if (x <= out[i + 2] && right >= out[i] && y <= out[i + 3]) break; // touches this part
			if (i == out.size()) { out.insert(out.end(), { x, y, right, bottom }); continue; }
			out[i] = std::min(out[i], x); out[i + 2] = std::max(out[i + 2], right); out[i + 3] = std::max(out[i + 3], bottom);
		}
		if (out.size() > 16) for (size_t i = 4; i < out.size(); i += 4) { out[0] = std::min(out[0], out[i]); out[1] = std::min(out[1], out[i + 1]); out[2] = std::max(out[2], out[i + 2]); out[3] = std::max(out[3], out[i + 3]); }
		if (out.size() > 16) out.resize(4); // many small ones: everything between them
		for (size_t i = 0; i < out.size(); i += 4) out[i + 2] -= out[i], out[i + 3] -= out[i + 1];
		return out;
	}
	void sound(std::vector<s16> &out) { std::lock_guard<std::mutex> l(lock_); out.swap(sound_); sound_.clear(); }
	std::string log() { std::lock_guard<std::mutex> l(lock_); std::string s; s.swap(log_); return s; }
	std::string error() { std::lock_guard<std::mutex> l(lock_); return error_; }
	std::atomic<double> game_ms{ 0 }, load{ 0 };
	std::atomic<bool> fast{ false }; // four times the speed, without sound
	std::atomic<int> playing{ 0 };   // Machine::Mode
	std::atomic<int> own_ship{ -1 }; // see machine.h
	void set_recruits(bool on) { std::lock_guard<std::mutex> l(machine_lock_); if (running) machine->set_recruits(on); else machine->recruits = on; }
	void set_smooth(bool on) { std::lock_guard<std::mutex> l(machine_lock_); machine->sound.smooth = on; }
	void set_notes(bool on) { std::lock_guard<std::mutex> l(machine_lock_); machine->set_notes(on); }
	void set_crew(bool on) { std::lock_guard<std::mutex> l(machine_lock_); machine->set_crew(on); }
	int corrections() { std::lock_guard<std::mutex> l(machine_lock_); auto c = machine->corrected(); return c.first == c.second ? c.first : -1; } // -1: some are not in place
	void set_battle_fixes(bool on) { std::lock_guard<Turns> l(machine_lock_); if (running) machine->set_battle_fixes(on); else machine->battle_fixes = on; }
	void set_trade_fix(bool on) { std::lock_guard<Turns> l(machine_lock_); if (running) machine->set_trade_fix(on); else machine->trade_fix = on; }
	void set_fight_ready(bool on) { std::lock_guard<Turns> l(machine_lock_); machine->set_fight_ready(on); }
	void set_deck_art(int views) { std::lock_guard<Turns> l(machine_lock_); machine->set_deck_art((u32)views); }
	void change_deck_art(int views, bool on) { std::lock_guard<Turns> l(machine_lock_); machine->change_deck_art((u32)views, on); }
	void set_contact(bool on) { std::lock_guard<Turns> l(machine_lock_); machine->set_contact(on); }
	void set_deadlines(bool on) { std::lock_guard<Turns> l(machine_lock_); machine->set_deadlines(on); }
	void set_battle_width(int w) { std::lock_guard<Turns> l(machine_lock_); machine->set_battle_width(w); }
	bool set_icons(const std::vector<u8> &d) { std::lock_guard<Turns> l(machine_lock_); return machine->icons.set(d); }
	bool set_fonts(const std::vector<u8> &d) { std::lock_guard<Turns> l(machine_lock_); return machine->texts.set(d); }
	bool set_papers(const std::vector<u8> &d) { std::lock_guard<Turns> l(machine_lock_); return machine->papers.set(d); }
	void set_voyages(bool on) { std::lock_guard<Turns> l(machine_lock_); machine->papers.set_voyages(on); }
	bool set_pointers(const std::vector<u8> &d) { std::lock_guard<Turns> l(machine_lock_); return machine->pointers.set(d); }
	void set_battle_map(int more) { std::lock_guard<Turns> l(machine_lock_); machine->battle_map.set(more); }
	void set_people(bool on) { std::lock_guard<Turns> l(machine_lock_); machine->people.set(on); }
	bool set_pages(const std::vector<u8> &d) { std::lock_guard<Turns> l(machine_lock_); return machine->pages.set(d); }
	bool add_person(const std::string &name, const std::vector<u8> &d) { std::lock_guard<Turns> l(machine_lock_); return machine->people.add(name, d); }
	void person_ready(const std::string &name, bool on) { std::lock_guard<Turns> l(machine_lock_); machine->people.ready(name, on); }
	void forget_person(const std::string &name) { std::lock_guard<Turns> l(machine_lock_); machine->people.forget(name); }
	void set_places(bool on) { std::lock_guard<Turns> l(machine_lock_); machine->places.set(on); }
	bool add_place(int number, const std::vector<u8> &d) { std::lock_guard<Turns> l(machine_lock_); return machine->places.add(number, d); }
	// What began since the last call, a Moments::Moment, and in which town.
	std::pair<int, std::string> moment() { std::lock_guard<std::mutex> l(lock_); return std::exchange(moment_, {}); }
	std::vector<Icons::Hit> taken; std::vector<Written> written; People::Room room; Pages::View page; Places::View place; // what the picture taken last had, see icons.h, texts.h, people.h, pages.h and places.h
	Machine::DeckView deck; std::vector<u8> front; // the deck it needs, see wide.h
	std::unique_ptr<Machine::Sea> sea; // and the sky and sea
	Machine::Fight fight; std::vector<u8> fight_front; // and the sword fight, see duel.h
	Machine::FilmView film; // and the film it is from
	Pointer pointer; // and the mouse pointer that was taken out of it, see pointers.h
	Target target; // and what this pointer is over, see hover.h
	BattleMap<Machine>::View map; // and the map of a battle, see battle_map.h
	std::shared_ptr<const Papers<Machine>::Page> paper; // and the paper or map, see papers.h
	// Where everything is delta ms after the last call, see motion.h.
	bool motion(double delta, std::vector<float> &out) { std::lock_guard<std::mutex> l(lock_); return motion_.at(delta, game_ms, fast, out); }
	fs::path cd_place; // where the CD is, for others that read it
	void set_light(float r, float g, float b) { std::lock_guard<std::mutex> l(lock_); light_[0] = r; light_[1] = g; light_[2] = b; } // comes with every picture of the screen, so it does not wait for the machine
	std::vector<u8> snapshot() { std::lock_guard<Turns> l(machine_lock_); return running ? machine->snapshot() : std::vector<u8>(); }
	// Makes the newest picture again, for what the library was told since then; also while the game is paused. One that nobody has taken yet is not right any more.
	void look_again() { std::lock_guard<Turns> l(machine_lock_); if (!running) return; next_picture_ = 0; handed_ = -1e9; more_ = 0; { std::lock_guard<std::mutex> n(lock_); fresh_ = false; } try { show(); } catch (std::exception &) { } }
	// Returns an error text, or nothing.
	std::string resume(std::vector<u8> d) {
		std::lock_guard<Turns> l(machine_lock_); if (!running) return "The game is not running.";
		try { machine->resume(std::move(d)); next_picture_ = 0; playing = machine->playing(); { std::lock_guard<std::mutex> q(lock_); input_.clear(); sound_.clear(); } show(); } catch (std::exception &e) { return e.what(); } return "";
	}

private:
	struct Input { int key, x, y, b; }; Motion<Machine::Sea> motion_; float light_[3] = { 1, 1, 1 };
	// Whoever else wants the machine comes before its own thread, which takes it again at once while it has time to make up for: they waited up to 100 ms.
	struct Turns : std::mutex { std::atomic<int> waiting{ 0 }; void lock() { waiting++; std::mutex::lock(); waiting--; } };
	Turns machine_lock_; std::mutex lock_; double next_picture_ = 0; std::vector<u8> px_; std::thread thread_; std::vector<Input> input_; std::vector<u8> rgba_; std::vector<Icons::Hit> icons_; std::vector<Written> texts_; People::Room room_; Pages::View page_; Places::View place_; Machine::DeckView deck_, next_deck_; std::vector<u8> front_, next_front_; Machine::Fight fight_; std::vector<u8> fight_front_, next_fight_front_; std::unique_ptr<Machine::Sea> sea_; Machine::FilmView film_; Pointer pointer_; Target target_; BattleMap<Machine>::View map_; std::shared_ptr<const Papers<Machine>::Page> paper_; int w_ = 0, h_ = 0; bool fresh_ = false; std::vector<s16> sound_; std::string log_, error_; std::pair<int, std::string> moment_;
	static constexpr double LOOK = 8; // ms of the game between two looks at the picture: the original moves its pointer 125 times a second
	// A picture is handed on when something of it is another one: the pixels or what goes with them. After that three times more, 14 ms apart, because some parts of the game's window count
	// pictures, and then now and then, for those that waited for something else.
	Same same_; int more_ = 0; double handed_ = -1e9; std::vector<u8> next_px_;
	bool wanted(bool other) { const double now = machine->ms(), since = now - handed_; if (other) more_ = 3; else if (since >= 0 && since < (more_ ? 14 : 250)) return false; else if (more_) more_--; handed_ = now; return true; }
	void show() { int w, h; bool other; own_ship = machine->own_ship(); next_picture_ = std::max(next_picture_, machine->ms() - LOOK / 2) + LOOK; machine->patient = machine->people.on; if (!machine->picture(px_, w, h, &other)) return; next_deck_ = machine->deck(next_front_); const auto fight = machine->fight(next_fight_front_); auto film = machine->film();
		if (!same_(w, h, machine->taken, machine->written, machine->room, machine->page, machine->place, next_deck_, next_front_, fight, next_fight_front_, film, machine->pointer, machine->target, machine->battle_map.view, machine->papers.page)) other = true; if (!wanted(other)) return; next_px_ = px_;
		auto sea = std::make_unique<Machine::Sea>(machine->sea); std::lock_guard<std::mutex> l(lock_); if (sea) motion_.take(*sea, next_deck_.view, machine->ms()); sea_.swap(sea); film_ = std::move(film); pointer_ = machine->pointer; target_ = machine->target; map_ = machine->battle_map.view; paper_ = machine->papers.page; rgba_.swap(next_px_); icons_.swap(machine->taken); texts_.swap(machine->written); std::swap(room_, machine->room); std::swap(page_, machine->page); std::swap(place_, machine->place); deck_ = next_deck_; front_.swap(next_front_); fight_ = fight; fight_front_.swap(next_fight_front_); w_ = w; h_ = h; fresh_ = true; }
	void loop() {
		using Clock = std::chrono::steady_clock; auto last = Clock::now(); double owed = 0;
		try {
			while (running && !machine->quit) {
				auto t = Clock::now(); owed += std::chrono::duration<double, std::milli>(t - last).count(); last = t; if (paused) owed = 0;
				if (owed < 2) { std::this_thread::sleep_for(std::chrono::duration<double, std::milli>(paused ? 4 : std::max(1.0, 2.02 - owed))); continue; }
				while (machine_lock_.waiting) std::this_thread::yield();
				std::lock_guard<std::mutex> m(machine_lock_); double n = std::min(owed, 8.0); owed = std::min(owed - n, 100.0); // too slow a computer: the game slows down instead of catching up
				std::vector<Input> in; { std::lock_guard<std::mutex> l(lock_); in.swap(input_); machine->set_light(light_[0], light_[1], light_[2]); }
				for (auto &i : in) if (i.key >= 0) machine->key((u8)i.key); else machine->mouse(i.x, i.y, i.b);
				const int FAST = 4; const bool f = fast; machine->run_ms(f ? n * FAST : n); playing = machine->playing(); game_ms = machine->ms(); load = load * 0.95 + 0.05 * std::chrono::duration<double, std::milli>(Clock::now() - t).count() / n;
				if (machine->ms() >= next_picture_) { show(); if (f) next_picture_ += LOOK * (FAST - 1); }
				int began = machine->moments.take(); std::string place = began ? machine->moments.place() : "";
				std::lock_guard<std::mutex> l(lock_); if (began) moment_ = { began, place }; auto &o = machine->sound.out; if (f) o.clear(); sound_.insert(sound_.end(), o.begin(), o.end()); o.clear(); if (sound_.size() > 40000) sound_.erase(sound_.begin(), sound_.end() - 20000);
			}
		} catch (std::exception &e) { std::lock_guard<std::mutex> l(lock_); error_ = e.what(); }
		running = false;
	}
};
