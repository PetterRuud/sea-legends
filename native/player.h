// Runs the machine in real time on its own thread.
#pragma once
#include "machine.h"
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
			auto &d = machine->drives; d.game = fs::u8path(game); d.user = fs::u8path(user); fs::path c = fs::u8path(cd); std::error_code e; fs::create_directories(d.user, e);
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
	bool picture(std::vector<u8> &out, int &w, int &h) { std::lock_guard<std::mutex> l(lock_); if (!fresh_) return false; fresh_ = false; out.swap(rgba_); w = w_; h = h_; return true; }
	void sound(std::vector<s16> &out) { std::lock_guard<std::mutex> l(lock_); out.swap(sound_); sound_.clear(); }
	std::string log() { std::lock_guard<std::mutex> l(lock_); std::string s; s.swap(log_); return s; }
	std::string error() { std::lock_guard<std::mutex> l(lock_); return error_; }
	std::atomic<double> game_ms{ 0 }, load{ 0 };

private:
	struct Input { int key, x, y, b; };
	std::mutex lock_; std::thread thread_; std::vector<Input> input_; std::vector<u8> rgba_; int w_ = 0, h_ = 0; bool fresh_ = false; std::vector<s16> sound_; std::string log_, error_;
	void loop() {
		using Clock = std::chrono::steady_clock; auto last = Clock::now(); double owed = 0, next_picture = 0; std::vector<u8> px;
		try {
			while (running && !machine->quit) {
				auto t = Clock::now(); owed += std::chrono::duration<double, std::milli>(t - last).count(); last = t; if (paused) owed = 0;
				if (owed < 2) { std::this_thread::sleep_for(std::chrono::milliseconds(1)); continue; }
				double n = std::min(owed, 8.0); owed = std::min(owed - n, 100.0); // too slow a computer: the game slows down instead of catching up
				std::vector<Input> in; { std::lock_guard<std::mutex> l(lock_); in.swap(input_); }
				for (auto &i : in) if (i.key >= 0) machine->key((u8)i.key); else machine->mouse(i.x, i.y, i.b);
				machine->run_ms(n); game_ms = machine->ms(); load = load * 0.95 + 0.05 * std::chrono::duration<double, std::milli>(Clock::now() - t).count() / n;
				int w, h; bool shown = false; if (machine->ms() >= next_picture) { next_picture = machine->ms() + 14; shown = machine->picture(px, w, h); }
				std::lock_guard<std::mutex> l(lock_); auto &o = machine->sound.out; sound_.insert(sound_.end(), o.begin(), o.end()); o.clear(); if (sound_.size() > 40000) sound_.erase(sound_.begin(), sound_.end() - 20000);
				if (shown) { rgba_.swap(px); w_ = w; h_ = h; fresh_ = true; }
			}
		} catch (std::exception &e) { std::lock_guard<std::mutex> l(lock_); error_ = e.what(); }
		running = false;
	}
};
