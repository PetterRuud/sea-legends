// For "New graphics": reads the films of the original (.ANR, see docs/formats.md) from the player's own files while the game plays them, always a little ahead.
// Takes out the dots of the 256 colours, says when each picture is shown and where it differs from the one before, and gives the subtitles. It also reads the
// words that are painted in the book and in the credits, letter by letter: a letter is known by the hash of its shape. The game is not changed.
#pragma once
#include "player.h"
#include <condition_variable>
#include <cmath>

class Anr {
public:
	static constexpr int W = 320, H = 400, SIZE = W * H;
	struct Cue { int first, last, y; std::string text; }; // numbers of pictures from 1, as the game counts them; the text in code page 437
	std::vector<Cue> cues; std::vector<int> times; // ms of each picture
	int number = 0; const u8 *pixels = nullptr; u8 colours[768] = {}; // of the picture read last; 0 to 63

	bool open(std::vector<u8> d) {
		d_ = std::move(d); entries_.clear(); if (d_.size() < 2) return false; const u32 n = u16_(0); if (n < 4 || d_.size() < 2 + 28 * (size_t)n) return false;
		for (u32 i = 1; i < n; i++) { const u32 at = 2 + 28 * i, from = u32_(at + 18), size = u32_(at + 22); if ((u64)from + size > d_.size()) return false; std::string name((const char *)&d_[at], strnlen((const char *)&d_[at], 13)); entries_.push_back({ upper(name.size() > 4 ? name.substr(name.size() - 4) : name), from, size }); }
		const Entry &c = entries_[0]; if (c.size < 14 || u16_(c.at) != 0xaa55 || u16_(c.at + 2) != 0x210 || entries_[1].size < 768) return false; const u32 events = u16_(c.at + 4); pages_ = d_[c.at + 8]; if (c.size < 14 + 10 * events) return false;
		events_.clear(); times.clear(); for (u32 i = 0; i < events; i++) { const int kind = d_[c.at + 14 + 10 * i], ms = (int)u32_(c.at + 16 + 10 * i); if (kind == 0 || kind == 5 || kind == 6) events_.push_back(kind); if (!kind) times.push_back(ms); }
		cues.clear(); const Entry &q = entries_.back(); if (q.kind == ".DAT") for (u32 at = q.at + 94; at + 94 <= q.at + q.size; at += 94) if ((s8)d_[at] >= 0) cues.push_back({ (int)u32_(at + 2), (int)u32_(at + 6), (short)u16_(at + 12), std::string((const char *)&d_[at + 14], strnlen((const char *)&d_[at + 14], 80)) });
		rewind(); return !times.empty();
	}
	void rewind() { number = 0; event_ = 0; entry_ = 2; shown_ = 0; memcpy(colours, &d_[entries_[1].at], 768); for (auto &p : page_) p.assign(SIZE, 0); pixels = page_[0].data(); }
	// The next picture; false at the end of the film.
	bool next() {
		while (event_ < events_.size()) {
			if (events_[event_++]) { const Entry *e = piece(".PAL"); if (!e || e->size < 768) return false; memcpy(colours, &d_[e->at], 768); continue; }
			u8 *page = page_[shown_].data(); int at = 0; while (at < SIZE) { const Entry *e = piece(".KDR"); if (!e || !draw(&d_[e->at], &d_[e->at] + e->size, page, at)) return false; }
			pixels = page; if (pages_ == 2) shown_ ^= 1; number++; return true;
		}
		return false;
	}

private:
	struct Entry { std::string kind; u32 at, size; }; std::vector<u8> d_; std::vector<Entry> entries_; std::vector<int> events_; std::vector<u8> page_[2]; size_t event_ = 0, entry_ = 0; int pages_ = 1, shown_ = 0;
	u16 u16_(u32 at) const { return d_[at] | d_[at + 1] << 8; } u32 u32_(u32 at) const { return u16_(at) | (u32)u16_(at + 2) << 16; }
	const Entry *piece(const char *kind) { while (entry_ < entries_.size()) { const Entry &e = entries_[entry_++]; if (e.kind == kind) return e.size ? &e : piece(kind); if (e.kind == ".KDR" || e.kind == ".PAL") return nullptr; } return nullptr; }
	static bool draw(const u8 *p, const u8 *end, u8 *page, int &at) {
		const int from = at;
		while (p < end) {
			const int c = *p++; int n = (c & 0x3f) + 1;
			if (c >> 6 == 3) { n *= 4; if (at + n > SIZE || at < W) return false; for (int k = at; k < at + n; k++) page[k] = page[k - W]; at += n; continue; }
			n = c & 0x1f; if (c & 0x20) { if (p == end) return false; n = n << 8 | *p++; } if (at + n > SIZE) return false;
			if (c >> 6 == 1) { if (p == end) return false; memset(page + at, *p++, n); }
			else if (c >> 6 == 2) { if (end - p < n) return false; for (int k = 0; k < 4; k++) for (int j = k; j < n; j += 4) page[at + j] = *p++; }
			at += n;
		}
		return at > from;
	}
};

// Letters painted in a picture, found by the hash of a small part of it. The table is made by tools/film_letters.py; there are no words in it.
class Letters {
public:
	struct Set { float width[256] = {}; std::vector<u64> small, wide; }; // hash << 16 | letter, in order. wide: what a look at a wider part adds
	Set book, credits;
	struct Line { int x, y; std::string text; std::vector<int> places, ends; }; // in Latin 1; where each letter begins, and where its word ends
	static constexpr char MORE = 1; // a letter that only the wider part tells

	bool read(const std::vector<u8> &d) {
		size_t at = 0; bool ok = true; auto num = [&] { if (at + 4 > d.size()) { ok = false; return 0u; } u32 v; memcpy(&v, &d[at], 4); at += 4; return v; };
		for (Set *s : { &book, &credits }) {
			*s = Set(); for (u32 n = num(); ok && n--; at += 2) if (at + 2 > d.size()) ok = false; else s->width[d[at]] = d[at + 1] / 8.f;
			for (auto *v : { &s->small, &s->wide }) { const u32 n = num(); if (!ok || at + 8 * (u64)n > d.size()) return ok = false; v->resize(n); if (n) memcpy(v->data(), &d[at], 8 * (size_t)n); at += 8 * (size_t)n; }
		}
		return ok && at == d.size();
	}

	// ink: 0 paper, 1 half, 2 black. size: rows of a letter's part and how far it begins above y.
	std::vector<Line> lines(const std::vector<u8> &ink, int w, int h, const Set &s, bool names) const {
		const int SW = 6, SH = names ? 28 : 17, WW = names ? 12 : 16, WH = names ? 28 : 20, UP = names ? 22 : 2, M = 32; struct Hit { int x, last; u8 letter; std::string marks; };
		const int pw = w + 2 * M, ph = h + 2 * M; std::vector<u8> q(pw * ph); for (int y = 0; y < h; y++) memcpy(&q[(y + M) * pw + M], &ink[y * w], w);
		auto hash = [&](int x, int y, int hw, int hh) { u64 v = 0; int n = 0; for (int j = 0; j < hh; j++) { const u8 *p = &q[(y + j) * pw + x]; for (int i = 0; i < hw; i++) v = v * 0x100000001b3ull + p[i] + 1, n += p[i] > 0; } v ^= v >> 29; v *= 0xbf58476d1ce4e5b9ull; return n < 3 ? 0 : v >> 16; };
		auto find = [](const std::vector<u64> &v, u64 key) { auto i = std::lower_bound(v.begin(), v.end(), key << 16); return i != v.end() && *i >> 16 == key ? (int)(*i & 0xffff) : -1; };
		std::map<std::pair<int, int>, std::vector<Hit>> found; // by row and side
		std::vector<int> above(pw * (ph + 1)); for (int y = 0; y < ph; y++) for (int x = 0; x < pw; x++) above[(y + 1) * pw + x] = above[y * pw + x] + (q[y * pw + x] > 0);
		for (int y = 0; y < ph - WH; y++) for (int x = M - 4; x < M + w; x++) {
			int n = 0; for (int i = 0; i < SW; i++) n += above[(y + SH) * pw + x + i] - above[y * pw + x + i]; if (n < 3) continue; // nothing there
			const u64 key = hash(x, y, SW, SH); int c = find(s.small, key); if (c < 0) continue; const int more = find(s.wide, hash(x, y, WW, WH)); std::string marks;
			if (c == MORE) { if (more < 0) continue; c = more; } else if (more >= 0) { marks += (char)more; if (more >> 8) marks += (char)(more >> 8); }
			found[{ y - M + UP, names ? 0 : x - M >= 158 }].push_back({ x - M, x - M, (u8)c, marks });
		}
		std::vector<Line> out;
		for (auto &[place, hits] : found) {
			std::vector<Hit> v; // one letter may be found twice, a pixel apart
			for (auto &a : hits) {
				if (!v.empty() && a.x - v.back().x < (a.letter == v.back().letter ? .72f : .45f) * s.width[v.back().letter]) { Hit &b = v.back(); if (b.marks.empty()) b.marks = a.marks; if (a.letter == b.letter) b.last = a.x; continue; }
				v.push_back(a);
			}
			if (v.size() < 3) continue; Line l{ v[0].x, place.first, "", {}, {} }; std::vector<float> gaps(v.size()); 
			for (size_t i = 0; i + 1 < v.size(); i++) { gaps[i] = v[i + 1].x - v[i].last - s.width[v[i].letter]; for (char m : v[i].marks) gaps[i] -= s.width[(u8)m]; }
			float usual = 0; if (names) { std::vector<float> g(gaps.begin(), gaps.end() - 1); std::nth_element(g.begin(), g.begin() + g.size() / 2, g.end()); usual = g[g.size() / 2]; }
			for (size_t i = 0; i < v.size(); i++) {
				auto add = [&](u8 c) { l.text += (char)c; l.places.push_back(v[i].x); }; add(v[i].letter); for (char m : v[i].marks) add((u8)m);
				auto big = [](u8 c) { return (c >= 'A' && c <= 'Z') || c == '&'; }; auto low = [](u8 c) { return c >= 'a' && c <= 'z'; };
				const bool space = i + 1 < v.size() && (names ? gaps[i] - usual > 4.2f || (low(v[i].letter) && big(v[i + 1].letter)) : gaps[i] > 2.2f);
				if (space || i + 1 == v.size()) { l.ends.resize(l.text.size(), (int)(v[i].x + s.width[v[i].letter])); if (space) l.text += ' ', l.places.push_back(v[i + 1].x), l.ends.push_back(v[i + 1].x); }
			}
			out.push_back(std::move(l));
		}
		// Of two lines on top of each other, the longer one.
		std::vector<Line> kept; for (auto &a : out) if (std::none_of(out.begin(), out.end(), [&](const Line &b) { return std::abs(a.y - b.y) < 9 && (names || (a.x >= 158) == (b.x >= 158)) && b.text.size() > a.text.size(); })) kept.push_back(a); return kept;
	}
};

class Films {
public:
	// What is wanted of a film: the pictures first to last with this part of them, or (words) what is written on a page: first is the empty page, last the full one.
	struct Part { int words, first, last, x, y, w, h; };
	Letters letters; // set before open()
	~Films() { close(); }
	void open(const Drives &like, const fs::path &cd, const std::string &name, std::vector<Part> parts) {
		close(); name_ = name; parts_ = std::move(parts); game_ = like.game; user_ = like.user; cd_ = cd; stop_ = false; want_ = 1; facts_.clear(); kept_.clear(); thread_ = std::thread([this] { work(); });
	}
	void close() { { std::lock_guard<std::mutex> l(lock_); stop_ = true; } wake_.notify_all(); if (thread_.joinable()) thread_.join(); }
	// As JSON: "times" of the pictures in ms, "cues" [first, last, y, text in code page 437], "lines" of the pages [page, x, y, text, the picture in which each letter
	// appears]. Nothing until it is known, "{}" when the film cannot be read.
	std::string facts() { std::lock_guard<std::mutex> l(lock_); return facts_; }
	// The picture that is shown now: this one and those behind it are prepared.
	void now(int n) { std::lock_guard<std::mutex> l(lock_); if (n != want_) { want_ = n; wake_.notify_all(); } }
	std::vector<u8> picture(int n) { std::lock_guard<std::mutex> l(lock_); auto i = kept_.find(n); return i == kept_.end() ? std::vector<u8>() : i->second.px; } // without dots, if it is ready
	bool ready(int n) { return have(n); }
	std::vector<int> changes(int n) { std::lock_guard<std::mutex> l(lock_); auto i = kept_.find(n); return i == kept_.end() ? std::vector<int>() : i->second.changes; } // from the picture before it
	static constexpr int AHEAD = 24;

	// Each pixel becomes the mean of those around it whose own surroundings look alike. in, out: RGBA; only the part x, y, pw, ph is done.
	static void undot(const std::vector<u8> &in, std::vector<u8> &out, int w, int h, int x, int y, int pw, int ph) {
		const int DX = 2, DY = 3, B = 3, MX = DX + B, MY = DY + B, sw = pw + 2 * MX, sh = ph + 2 * MY; std::vector<float> c[3], s[3], t(sw * sh);
		auto kernel = [](float sigma, float *k) { float sum = 0; for (int i = -B; i <= B; i++) sum += k[i + B] = std::exp(-i * i / (2 * sigma * sigma)); for (int i = 0; i <= 2 * B; i++) k[i] /= sum; }; float kx[2 * B + 1], ky[2 * B + 1]; kernel(.75f, kx); kernel(1.1f, ky);
		for (int k = 0; k < 3; k++) {
			c[k].resize(sw * sh); s[k].assign(sw * sh, 0); for (int j = 0; j < sh; j++) { const u8 *row = &in[4 * (size_t)w * std::clamp(y - MY + j, 0, h - 1) + k]; for (int i = 0; i < sw; i++) c[k][j * sw + i] = row[4 * std::clamp(x - MX + i, 0, w - 1)]; }
			std::fill(t.begin(), t.end(), 0.f); for (int j = 0; j < sh; j++) for (int b = 0; b <= 2 * B; b++) { const float *f = &c[k][j * sw + b]; float *o = &t[j * sw + B]; const float g = kx[b]; for (int i = 0; i < sw - 2 * B; i++) o[i] += g * f[i]; }
			for (int j = B; j < sh - B; j++) for (int b = 0; b <= 2 * B; b++) { const float *f = &t[(j - B + b) * sw]; float *o = &s[k][j * sw]; const float g = ky[b]; for (int i = B; i < sw - B; i++) o[i] += g * f[i]; }
		}
		std::vector<float> sum[4]; for (auto &v : sum) v.resize(pw); const float A = 1 / (121.f * 16);
		for (int j = 0; j < ph; j++) {
			const int o = (j + MY) * sw + MX; for (auto &v : sum) std::fill(v.begin(), v.end(), 0.f); float *r = sum[0].data(), *g = sum[1].data(), *b = sum[2].data(), *all = sum[3].data();
			const float *c0 = &c[0][o], *c1 = &c[1][o], *c2 = &c[2][o], *s0 = &s[0][o], *s1 = &s[1][o], *s2 = &s[2][o];
			for (int dy = -DY; dy <= DY; dy++) for (int dx = -DX; dx <= DX; dx++) {
				const int d = dy * sw + dx; const float far = (dy * dy / 2.8f + dx * dx) / 6;
				for (int i = 0; i < pw; i++) {
					const float a0 = s0[i] - s0[i + d], a1 = s1[i] - s1[i + d], a2 = s2[i] - s2[i + d], b0 = c0[i] - c0[i + d], b1 = c1[i] - c1[i + d], b2 = c2[i] - c2[i + d];
					float q = 1 - far / 16 - (a0 * a0 + a1 * a1 + a2 * a2 + .12f * (b0 * b0 + b1 * b1 + b2 * b2)) * A; q = q > 0 ? q : 0; q *= q; q *= q; q *= q; q *= q; // nearly exp(-16 (1 - q))
					r[i] += q * c0[i + d]; g[i] += q * c1[i + d]; b[i] += q * c2[i + d]; all[i] += q;
				}
			}
			u8 *p = &out[4 * ((size_t)w * (y + j) + x)]; for (int i = 0; i < pw; i++) { const float k = 1 / all[i]; p[4 * i] = (u8)(r[i] * k + .5f); p[4 * i + 1] = (u8)(g[i] * k + .5f); p[4 * i + 2] = (u8)(b[i] * k + .5f); p[4 * i + 3] = 255; }
		}
	}

	// Text for JSON, one letter a byte; painted letters are Latin 1 with 0x85 for three dots.
	static std::string quoted(const std::string &s, bool painted) { std::string o = "\""; char b[8]; for (u8 c : s) { snprintf(b, sizeof b, "\\u%04x", painted && c == 0x85 ? 0x2026 : c); o += b; } return o + "\""; }

private:
	struct Picture { std::vector<u8> px; std::vector<int> changes; };
	std::string name_, facts_; std::vector<Part> parts_; fs::path game_, user_, cd_; std::map<int, Picture> kept_; int want_ = 1; bool stop_ = true; std::mutex lock_; std::condition_variable wake_; std::thread thread_;

	bool stopped() { std::lock_guard<std::mutex> l(lock_); return stop_; }
	static int grey(const u8 *colours, u8 c) { const u8 *p = &colours[3 * c]; return 77 * p[0] + 151 * p[1] + 28 * p[2]; }

	void work() {
		Anr film; bool ok = false;
		try {
			Drives d; d.game = game_; d.user = user_; std::error_code e; if (fs::is_directory(cd_, e)) d.cd_folder = cd_; else if (!cd_.empty()) d.has_image = d.cd.open(cd_);
			auto f = d.open("C:\\SL\\" + name_ + ".ANR"); if (f) { std::vector<u8> b((size_t)f->size); d.read(*f, b.data(), (u32)b.size()); ok = film.open(std::move(b)); }
		} catch (std::exception &) { ok = false; }
		std::string s = ok ? read_all(film) : "{}"; { std::lock_guard<std::mutex> l(lock_); facts_ = s; } if (!ok || s.empty()) return;
		film.rewind(); prepare(film);
	}

	// Goes through the whole film once, for the words of its pages.
	std::string read_all(Anr &film) {
		std::string s = "{\"times\":["; for (int t : film.times) s += std::to_string(t) + ","; if (s.back() == ',') s.pop_back(); s += "],\"cues\":["; bool first = true;
		for (auto &c : film.cues) { s += (first ? "[" : ",[") + std::to_string(c.first) + "," + std::to_string(c.last) + "," + std::to_string(c.y) + "," + quoted(c.text, false) + "]"; first = false; } s += "],\"lines\":["; first = true;
		int page = 0; std::vector<int> empty(Anr::SIZE), since(Anr::SIZE); std::vector<u8> dark(Anr::SIZE);
		for (auto &p : parts_) {
			if (!p.words) continue; while (film.number < p.first) if (!film.next()) break; if (film.number != p.first) break;
			for (int i = 0; i < Anr::SIZE; i++) empty[i] = grey(film.colours, film.pixels[i]); std::fill(dark.begin(), dark.end(), 0);
			while (film.number < p.last && film.next()) {
				int g[256]; for (int c = 0; c < 256; c++) g[c] = grey(film.colours, (u8)c) * 20;
				for (int i = 0; i < Anr::SIZE; i++) { const u8 d = g[film.pixels[i]] < 11 * empty[i]; if (d && !dark[i]) since[i] = film.number; dark[i] = d; } if (film.number % 32 == 0 && stopped()) return "";
			}
			std::vector<u8> ink(Anr::SIZE); for (int i = 0; i < Anr::SIZE; i++) { const int now = grey(film.colours, film.pixels[i]); ink[i] = (now * 10 < empty[i] * 7) + (now * 20 < empty[i] * 7); }
			for (auto &l : letters.lines(ink, Anr::W, Anr::H, letters.book, false)) {
				s += (first ? "[" : ",[") + std::to_string(page) + "," + std::to_string(l.x) + "," + std::to_string(l.y) + "," + quoted(l.text, true) + ",["; first = false; int before = p.first;
				for (size_t k = 0; k < l.text.size(); k++) {
					std::vector<int> when; const int wide = std::max(3, (int)letters.book.width[(u8)l.text[k]]); if (l.text[k] != ' ') for (int y = std::max(l.y - 2, 0); y < std::min(l.y + 13, Anr::H); y++) for (int x = std::max(l.places[k], 0); x < std::min(l.places[k] + wide, Anr::W); x++) if (ink[y * Anr::W + x] == 2) when.push_back(since[y * Anr::W + x]);
					if (when.size()) { std::nth_element(when.begin(), when.begin() + when.size() / 2, when.end()); before = std::max(before, when[when.size() / 2]); } s += (k ? "," : "") + std::to_string(before);
				}
				s += "]]";
			}
			page++;
		}
		return s + "]}";
	}

	void prepare(Anr &film) {
		std::vector<u8> raw, last, clean; const Part *in = nullptr; int done = -1; // the picture before
		for (;;) {
			int n; { // the next one that is needed
				std::unique_lock<std::mutex> l(lock_); auto due = [&] { for (int i = std::max(want_, 1); i < want_ + AHEAD && i <= (int)film.times.size(); i++) if (!kept_.count(i) && part(i)) return i; return 0; };
				wake_.wait(l, [&] { return stop_ || due(); }); if (stop_) return; n = due(); for (auto i = kept_.begin(); i != kept_.end();) i = i->first < want_ - 1 || i->first >= want_ + AHEAD ? kept_.erase(i) : std::next(i);
			}
			if (n <= film.number) film.rewind(); const Part *p = part(n); bool ok = true; while (ok && film.number < n) ok = film.next(); if (!ok) return;
			raw.resize((size_t)p->w * p->h * 4); u8 rgb[256][4]; for (int c = 0; c < 256; c++) { for (int k = 0; k < 3; k++) rgb[c][k] = (u8)(film.colours[3 * c + k] * 255 / 63); rgb[c][3] = 255; }
			for (int y = 0; y < p->h; y++) for (int x = 0; x < p->w; x++) memcpy(&raw[4 * ((size_t)y * p->w + x)], rgb[film.pixels[(p->y + y) * Anr::W + p->x + x]], 4);
			std::vector<int> what{ 0, 0, p->w, p->h }; Picture made; const bool follows = p == in && done == n - 1; if (follows) what = Player::changes(last, raw, p->w, p->h); std::vector<u8> before = clean; clean.resize(raw.size());
			for (size_t i = 0; i < what.size(); i += 4) { const int x0 = std::max(what[i] - 5, 0), y0 = std::max(what[i + 1] - 6, 0), x1 = std::min(what[i] + what[i + 2] + 5, p->w), y1 = std::min(what[i + 1] + what[i + 3] + 6, p->h); undot(raw, clean, p->w, p->h, x0, y0, x1 - x0, y1 - y0); }
			made.changes = follows && have(n - 1) ? Player::changes(before, clean, p->w, p->h) : std::vector<int>{ 0, 0, p->w, p->h }; made.px = clean; last.swap(raw); in = p; done = n;
			std::lock_guard<std::mutex> l(lock_); kept_[n] = std::move(made);
		}
	}
	bool have(int n) { std::lock_guard<std::mutex> l(lock_); return kept_.count(n) > 0; }
	const Part *part(int n) const { for (auto &p : parts_) if (!p.words && n >= p.first && n <= p.last && p.w > 0 && p.h > 0 && p.x >= 0 && p.y >= 0 && p.x + p.w <= Anr::W && p.y + p.h <= Anr::H) return &p; return nullptr; }
};
