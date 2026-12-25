// Recognises the towns and rooms, the still pictures of SCENE.RES, in the original's finished picture, so that new ones can be drawn there. Like icons.h and
// people.h it only looks and changes nothing: each pixel that is not the place's own (a sign with a name, a person without a new picture, a page of a
// shop, the pointer) stays as it is, in front of the new one. A place that nothing can be seen of is none.
#pragma once
#include "people.h"
#include <deque>
#include <numeric>

class Places {
public:
	// wanted: the place the game is in, -1 at sea; its colour numbers are needed. number: the one that is seen, or -1. bright: 256, less while the picture fades.
	// front: for each of the 640x480 pixels 1 where something is in front of it. coming: the weather of the next place, once it is known.
	// thing: which of the things that may lie there is seen, or -1; it is not in front. sign: x, y, width and height of the scroll with a name, if there is one, and paper: its colour, 256 by day; it
	// is not in front either, see papers.h.
	struct View { int wanted = -1, number = -1, hour = 0, weather = 0, bright = 256, coming = 0, thing = -1, sign[4] = {}, paper[3] = { 256, 256, 256 }; std::vector<u8> front; };
	static constexpr size_t MOST = 12; // places that are kept: those seen last, and more than new_places.gd keeps, as it only adds a place again that it has let go

	bool on = false, changed = false; // changed: since somebody last put this back
	void set(bool to) { on = to; changed = true; kept_.clear(); }
	// The colour numbers of a place, 640x480 of them. 0 is where the game draws a sky, or one colour for the hour. After them the things of which the game may draw
	// one there: x, y, width and height in 16 bits each, and the colour numbers, 0 where there is nothing.
	bool add(int number, const std::vector<u8> &d) {
		if (!on || number < 0 || number > 99 || d.size() < W * H) return false; Place p{ number, { d.begin(), d.begin() + W * H }, {}, {} };
		for (size_t at = W * H; at < d.size();) { Thing t; t.x = get<u16>(d, (u32)at); t.y = get<u16>(d, (u32)at + 2); t.w = get<u16>(d, (u32)at + 4); t.h = get<u16>(d, (u32)at + 6); at += 8; const size_t n = (size_t)t.w * t.h; if (!n || t.x + t.w > W || t.y + t.h > H || at + n > d.size()) return false; t.px.assign(d.begin() + at, d.begin() + at + n); at += n; p.things.push_back(std::move(t)); }
		for (int i = 0; i < ACROSS * DOWN; i++) { std::vector<u8> seen; each(i, [&](int at) { if (d[at] && std::find(seen.begin(), seen.end(), d[at]) == seen.end()) seen.push_back(d[at]); }); p.tells.push_back(seen.size() >= 4); }
		kept_.erase(std::remove_if(kept_.begin(), kept_.end(), [&](const Place &k) { return k.number == number; }), kept_.end()); kept_.push_front(std::move(p)); if (kept_.size() > MOST) kept_.pop_back(); return changed = true;
	}

	// The place the game is in: the number of its pictures in the list of all resources, which has a name for each.
	static int wanted(const std::vector<u8> &m, u32 shift) {
		const s32 i = get<s32>(m, shift + SHOWN); const u32 list = get<u32>(m, shift + RESOURCES), data = get<u32>(m, list); if (!list || i < 0 || (u32)i >= get<u32>(m, list + 8) || get<u16>(m, list + 12) != 28) return -1;
		const u64 at = data + 28ull * i; if (at + 12 > m.size()) return -1; std::string s; for (int k = 0; k < 12 && m[at + k]; k++) s += (char)(m[at + k] | 32);
		return s.size() == 7 && !s.compare(0, 5, "scene") && isdigit(s[5]) && isdigit(s[6]) ? (s[5] - '0') * 10 + s[6] - '0' : -1;
	}
	// px: the picture without the text and the people with new pictures; ink: 1 where text was; stays: 1 for a person who is still there.
	void look(const std::vector<u8> &px, const std::vector<u8> &ink, const std::vector<u8> &stays, View &v) {
		v = {}; if (!on || px.size() != W * H) return; size_t best_at = kept_.size(); int most = LEAST - 1;
		for (size_t k = 0; k < kept_.size(); k++) { const Place &p = kept_[k]; int fits = 0; for (int i = 0; i < ACROSS * DOWN; i++) if (p.tells[i]) { int wrong = 0; each(i, [&](int at) { wrong += p.px[at] && px[at] != p.px[at]; }); fits += wrong <= S * S / 20; } if (fits > most) most = fits, best_at = k; }
		if (best_at == kept_.size()) return; std::rotate(kept_.begin(), kept_.begin() + best_at, kept_.begin() + best_at + 1); const Place *best = &kept_.front(); std::vector<u8> own = best->px; const bool text = ink.size() == px.size(), people = stays.size() == px.size();
		int whole = 0; for (size_t i = 0; i < best->things.size(); i++) { const Thing &t = best->things[i]; int fits = 0, not_ = 0; t.each([&](int at, u8 c) { if (!(text && ink[at])) (px[at] == c ? fits : not_)++; }); if (fits > not_ && fits > whole) whole = fits, v.thing = (int)i; }
		if (v.thing >= 0) best->things[v.thing].each([&](int at, u8 c) { own[at] = c; });
		// The sky of some windows is one colour. The most common one of what lies in front (a sign that hangs before the window too) is not it.
		int n[256] = {}, beside[256] = {}; for (int i = 0; i < W * H; i++) if (people && stays[i]) continue; else if (!own[i]) n[px[i]]++; else if (px[i] != own[i]) beside[px[i]]++;
		const int face = (int)(std::max_element(beside, beside + 256) - beside); if (beside[face] > n[face]) n[face] = 0;
		const int flat = (int)(std::max_element(n, n + 256) - n); const bool one = n[flat] * 2 > std::accumulate(n, n + 256, 0);
		enum : u8 { FITS, FOREIGN, OPEN }; std::vector<u8> &is = v.front; is.resize(W * H); std::vector<int> open;
		for (int i = 0; i < W * H; i++) {
			const u8 c = px[i]; const bool fits = own[i] ? c == own[i] : c >= SKY || !c || (one && c == flat);
			is[i] = fits && !(people && stays[i]) ? FITS : text && ink[i] ? (open.push_back(i), OPEN) : FOREIGN;
		}
		// Behind the letters is what is around them.
		while (!open.empty()) {
			std::vector<int> left; std::vector<std::pair<int, u8>> now;
			for (int k : open) { int fits = 0, not_ = 0; around(k, [&](int o) { fits += is[o] == FITS; not_ += is[o] == FOREIGN; }); if (fits + not_) now.push_back({ k, (u8)(fits >= not_ ? FITS : FOREIGN) }); else left.push_back(k); }
			if (now.empty()) { for (int k : left) is[k] = FITS; break; } for (auto &q : now) is[q.first] = q.second; open.swap(left);
		}
		// A few pixels of something in front may happen to have the right colour.
		std::vector<u8> done(W * H); std::vector<int> part; for (int i = 0; i < W * H; i++) {
			if (is[i] != FITS || done[i]) continue; bool edge = false; around(i, [&](int o) { edge |= is[o] == FOREIGN; }); if (!edge) continue;
			part.assign(1, i); done[i] = 1; bool large = false; for (size_t k = 0; k < part.size() && !large; k++) around(part[k], [&](int o) { if (is[o] != FITS) return; if (done[o] == 2 || part.size() >= FEW) large = true; else if (!done[o]) done[o] = 1, part.push_back(o); });
			for (int k : part) if (large) done[k] = 2; else is[k] = FOREIGN;
		}
		v.number = best->number;
	}
	// How much of its light the picture has: the game never colours 1 and 2 for the hour, but they fade like the others.
	static int bright(const std::vector<u8> &m, u32 shift, const u8 *palette) {
		int now = 0, full = 0; for (int i = 3; i < 9; i++) now += palette[i], full += std::min<int>(63, get<u8>(m, shift + COLOURS + i)); return full ? std::min(256, (now * 256 + full / 2) / full) : 256;
	}
	// A variable of the game's scripts.
	int variable(const std::vector<u8> &m, u32 shift, const char *name, u32 &at) const {
		const u32 list = get<u32>(m, shift + VARIABLES), data = get<u32>(m, list), n = get<u32>(m, list + 8); const size_t size = strlen(name) + 1; if (!list || n > 5000 || data + 36ull * n > m.size()) return 0;
		auto is = [&](u32 i) { return i < n && !memcmp(&m[data + 36 * i], name, size); }; if (!is(at)) for (at = 0; at < n && !is(at);) at++; return at < n ? get<s32>(m, data + 36 * at + 32) : 0;
	}
	// The hour and the weather. On the way out it is already later, but not yet in the picture.
	void clock(const std::vector<u8> &m, u32 shift, View &v) {
		v.coming = std::clamp(variable(m, shift, "weather", weather_at_), 0, 4); if (v.wanted == v.number || v.number < 0) hour_ = std::clamp(variable(m, shift, "time_day", hour_at_), 0, 23), weather_ = v.coming;
		v.hour = hour_; v.weather = weather_;
	}

private:
	static constexpr int W = 640, H = 480, S = 16, ACROSS = W / S, DOWN = H / S, SKY = 224; // the pictures of skies have the colours from 224
	static constexpr int LEAST = 20; // squares of 16x16 pixels that have to be seen
	static constexpr size_t FEW = 48; // pixels
	static constexpr u32 SHOWN = 0x14ed20, RESOURCES = 0x16f10c, COLOURS = 0x14ee1a, VARIABLES = 0x14e684;
	struct Thing { int x, y, w, h; std::vector<u8> px; template <class F> void each(F f) const { for (int i = 0; i < w * h; i++) if (px[i]) f((y + i / w) * W + x + i % w, px[i]); } };
	struct Place { int number; std::vector<u8> px; std::vector<char> tells; std::vector<Thing> things; }; // tells: the squares with enough in them to know it by
	std::deque<Place> kept_; u32 hour_at_ = 0, weather_at_ = 0; int hour_ = 12, weather_ = 0;

	template <class T> static T get(const std::vector<u8> &m, u32 a) { T v{}; if ((size_t)a + sizeof(T) <= m.size()) memcpy(&v, &m[a], sizeof(T)); return v; }
	template <class F> static void each(int square, F f) { const int l = square % ACROSS * S, t = square / ACROSS * S; for (int y = t; y < t + S; y++) for (int x = l; x < l + S; x++) f(y * W + x); }
	template <class F> static void around(int i, F f) { const int x = i % W; if (x) f(i - 1); if (x < W - 1) f(i + 1); if (i >= W) f(i - W); if (i < W * (H - 1)) f(i + W); }
};
