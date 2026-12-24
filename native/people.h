// Takes the people of a room out of the original's picture: the figures, the portrait of the speaker and the glass behind the words, so that new ones
// can be drawn there. Like icons.h it only looks at the finished picture and changes nothing in the game: that keeps by itself what each of them
// covers (0x8c7a0), for when it goes away again, and so everything can be put back from the top down. Leaving out the calls that draw them would
// put rooms without people into the saved games.
#pragma once
#include "texts.h"
#include <map>
#include <string>

class People {
public:
	enum Kind { FIGURE, PORTRAIT, GLASS };
	// From the back to the front. name: that of the picture in PERSON.RES. tint: how much of the scene's own colours is left, by night or in a fade. taken: no longer in
	// the picture; the others have no new picture yet.
	struct Layer { int kind; std::string name; int x, y, w, h; float tint[3]; bool taken; u8 colour[3]; };
	// cast: all pictures the room needs, those that can be seen first. front: 640x480 pixels with a bit for each layer that something else is in front of there.
	struct Room { std::vector<Layer> layers; std::vector<std::string> cast; std::vector<u16> front; u8 palette[768] = {}; };
	static constexpr size_t MOST = 16; // layers

	bool on = false, changed = false; // changed: since somebody last put this back
	void set(bool to) { on = to; changed = true; pictures_.clear(); last_ = {}; }
	// The original's picture of a name: width, height (16 bits each) and the colour numbers, 0 where nothing is. Without it that person is left alone.
	bool add(const std::string &name, const std::vector<u8> &d) {
		if (!on || d.size() < 5) return false; Picture p; p.w = d[0] | d[1] << 8; p.h = d[2] | d[3] << 8; if (d.size() != 4 + (size_t)p.w * p.h || p.w > 640 || p.h > 480) return false;
		p.px.assign(d.begin() + 4, d.end()); auto old = pictures_.find(name); p.ready = old != pictures_.end() && old->second.ready; pictures_[name] = std::move(p); return changed = true;
	}
	// Whether there is a new picture of it, so that this one can go.
	void ready(const std::string &name, bool is) { auto p = pictures_.find(name); if (p != pictures_.end()) p->second.ready = is, changed = true; }
	void forget(const std::string &name) { pictures_.erase(name); changed = true; }

	// Changes when the game does something with its lists.
	u64 mark(const std::vector<u8> &mem, u32 shift) const {
		u64 h = 1469598103934665603u; auto add = [&](u32 v) { h = (h ^ v) * 1099511628211u; }; for (u32 at : { FIGURES, FACES }) for (u32 i = 0; i < 0x84; i += 4) add(get<u32>(mem, shift + at + i));
		const u32 list = get<u32>(mem, shift + LIST), all = std::min<u32>(get<u32>(mem, list + 8), 200) * ITEM; for (u32 i = 0; list && i < all; i += 4) add(get<u32>(mem, get<u32>(mem, list) + i));
		add(get<u16>(mem, shift + SPEAKER)); add(get<u16>(mem, shift + ORDER_N)); return h;
	}
	// raw: the picture before the text was taken out of it; ink: 1 where that was.
	void take(std::vector<u8> &px, const std::vector<u8> &raw, const std::vector<u8> &ink, const std::vector<u8> &mem, u32 shift, const u8 *palette, Room &room) {
		room.layers.clear(); room.cast.clear(); room.front.clear(); if (!on || px.size() != W * H) return;
		// The game works on a picture of its own and copies it to the screen a little later. Until then, what was there before still fits better: also when it
		// has emptied its lists because somebody leaves the room.
		if (ink.size() != px.size()) { take(px, raw, std::vector<u8>(px.size()), mem, shift, palette, room); return; }
		State now = look(mem, shift); std::vector<u8> a = px; Room r; const int fits = peel(now, a, raw, ink, palette, r);
		if (!last_.things.empty()) { std::vector<u8> b = px; Room q; if (peel(last_, b, raw, ink, palette, q) > fits) { room = std::move(q); room.cast = last_.cast; px.swap(b); memcpy(room.palette, palette, 768); return; } }
		last_ = std::move(now); room = std::move(r); room.cast = last_.cast; px.swap(a); memcpy(room.palette, palette, 768);
	}

	// 1 for each pixel of the people that stay in the picture, as there is no new one of them yet.
	std::vector<u8> staying(const Room &room) const {
		std::vector<u8> is; for (size_t i = 0; i < room.layers.size(); i++) {
			const Layer &l = room.layers[i]; auto p = pictures_.find(l.name); if (l.taken || p == pictures_.end() || room.front.size() != W * H) continue; is.resize(W * H);
			for (int y = 0; y < l.h && l.y + y < H; y++) for (int x = 0; x < l.w && l.x + x < W; x++) if (const int at = (l.y + y) * W + l.x + x; p->second.px[y * l.w + x] && !(room.front[at] >> i & 1)) is[at] = 1;
		}
		return is;
	}

private:
	static constexpr int W = 640, H = 480; static constexpr u32 LIST = 0x14ede8, ORDER = 0x14edf0, ORDER_N = 0x14ee18, FIGURES = 0x14e810, FACES = 0x14e918, TABLE = 0x14e710, WAS = 0x14f11a, SPEAKER = 0x14f720, RESOURCES = 0x16f10c, ITEM = 82;
	struct Picture { int w = 0, h = 0; std::vector<u8> px; bool ready = false; };
	// behind: what the game has put away; one column and one row more than the picture.
	struct Thing { int kind; std::string name; int x, y, w, h, row; std::vector<u8> behind; };
	struct State { std::vector<Thing> things; std::vector<std::string> cast; u8 table[256] = {}, was[768] = {}; };
	std::map<std::string, Picture> pictures_; State last_;

	template <class T> static T get(const std::vector<u8> &m, u32 a) { T v{}; if ((size_t)a + sizeof(T) <= m.size()) memcpy(&v, &m[a], sizeof(T)); return v; }
	// The name of a resource, if it is that of a person: a number in the list of all, which has the files of an archive one after the other.
	static std::string name(const std::vector<u8> &m, u32 shift, s32 i) {
		const u32 list = get<u32>(m, shift + RESOURCES), data = get<u32>(m, list); if (!list || i < 0 || (u32)i >= get<u32>(m, list + 8) || get<u16>(m, list + 12) != 28) return "";
		std::string s; for (u32 k = 0; k < 12; k++) { u8 c = get<u8>(m, data + 28 * i + k); if (!c) break; s += (char)(c >= 'A' && c <= 'Z' ? c + 32 : c); }
		size_t letters = s.find_first_of("0123456789"); if (letters == std::string::npos || s.find_first_not_of("0123456789", letters) != std::string::npos) return "";
		const std::string word = s.substr(0, letters); return word == "pers" || word == "per" || word == "hero" ? s : "";
	}

	static State look(const std::vector<u8> &m, u32 shift) {
		State s; const u32 list = get<u32>(m, shift + LIST), data = get<u32>(m, list); const int all = (int)get<u32>(m, list + 8); if (!list || get<u16>(m, list + 12) != ITEM || all < 0 || all > 200 || data + (u64)all * ITEM > m.size()) return s;
		memcpy(s.table, &m[shift + TABLE], 256); memcpy(s.was, &m[shift + WAS], 768);
		auto area = [&](u32 stack, int i, Thing &t) { // what is put away there
			const u32 a = get<u32>(m, shift + stack + 4 * i); const int x0 = get<s16>(m, a), y0 = get<s16>(m, a + 2), x1 = get<s16>(m, a + 4), y1 = get<s16>(m, a + 6); if (!a || x0 < 0 || y0 < 0 || x1 < x0 || y1 < y0 || x1 > W || y1 > H) return false;
			t.x = x0; t.y = y0; t.w = x1 - x0 + 1; t.h = y1 - y0 + 1; t.row = t.w; const size_t n = (size_t)t.w * t.h; if (a + 8 + n > m.size()) return false; t.behind.assign(m.begin() + a + 8, m.begin() + a + 8 + n); return true;
		};
		auto top = [&](u32 stack) { return std::min<int>(get<s16>(m, shift + stack + 0x80), 31); };
		auto wanted = [&](const std::string &n) { if (!n.empty() && std::find(s.cast.begin(), s.cast.end(), n) == s.cast.end()) s.cast.push_back(n); };
		const int drawn = std::clamp<int>(get<s16>(m, shift + ORDER_N), 0, 20);
		for (int i = 0; i < drawn; i++) {
			const int n = get<s16>(m, shift + ORDER + 2 * i); if (n < 0 || n >= all) continue; const u32 p = data + n * ITEM; const s32 handle = get<s32>(m, p + 3); if (handle < 0) continue;
			Thing t{ FIGURE, name(m, shift, handle + 1 + get<s16>(m, p + 0x2f)), 0, 0, 0, 0, 0, {} }; wanted(t.name);
			if (i > top(FIGURES) || t.name.empty() || !area(FIGURES, i, t) || t.x != get<s16>(m, p + 0x27) || t.y != get<s16>(m, p + 0x29)) continue;
			t.w--; t.h--; s.things.push_back(std::move(t));
		}
		const int speaker = get<s16>(m, shift + SPEAKER); const u32 who = speaker >= 0 && speaker < all ? data + speaker * ITEM : 0;
		for (int i = 0; i <= top(FACES); i++) {
			Thing t{ GLASS, "", 0, 0, 0, 0, 0, {} }; if (!area(FACES, i, t)) continue; const std::string face = who ? name(m, shift, get<s32>(m, who + 0x35)) : "";
			if (!face.empty() && t.x == get<s16>(m, who + 0x31) && t.y == get<s16>(m, who + 0x33)) t.kind = PORTRAIT, t.name = face, t.w--, t.h--, wanted(face);
			s.things.push_back(std::move(t));
		}
		for (bool hero : { true, false }) for (int i = 0; i < all; i++) { const std::string n = name(m, shift, get<s32>(m, data + i * ITEM + 0x35)); if ((n.compare(0, 4, "hero") == 0) == hero) wanted(n); }
		return s;
	}

	// Takes the things out of px, the last one drawn first. Returns how many pixels of theirs were there.
	int peel(const State &s, std::vector<u8> &px, const std::vector<u8> &raw, const std::vector<u8> &ink, const u8 *palette, Room &room) const {
		enum : u8 { FITS, FOREIGN, OPEN }; int total = 0; std::vector<std::vector<u8>> found; std::vector<char> gone(px.size()); // gone: taken out here already, so that raw no longer counts
		for (size_t i = s.things.size(); i-- && room.layers.size() < MOST;) {
			const Thing &t = s.things[i]; const Picture *pic = nullptr; if (t.kind != GLASS) { auto p = pictures_.find(t.name); if (p == pictures_.end() || p->second.w != t.w || p->second.h != t.h) continue; pic = &p->second; }
			const int w = t.w, h = t.h; u8 rim = 0; if (!pic) { int n[256] = {}; for (int x = 0; x < w; x++) for (int y : { 0, h - 1 }) if (t.x + x < W && t.y + y < H) n[px[(t.y + y) * W + t.x + x]]++; rim = (u8)(std::max_element(n, n + 256) - n); }
			std::vector<u8> is(w * h); std::vector<int> open; int right = 0, solid = 0;
			for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
				const int at = (t.y + y) * W + t.x + x, k = y * w + x; if (t.x + x >= W || t.y + y >= H) { is[k] = FOREIGN; continue; }
				const u8 b = t.behind[y * t.row + x], own = pic ? pic->px[k] : x && y && x < w - 1 && y < h - 1 ? s.table[b] : rim; const bool counts = !pic || own, tells = counts && own != b;
				solid += tells; if (ink[at] && !gone[at]) { is[k] = OPEN; open.push_back(k); continue; }
				is[k] = px[at] == (counts ? own : b) ? FITS : FOREIGN; right += tells && is[k] == FITS;
			}
			// Behind the letters is what is around them.
			while (!open.empty()) {
				std::vector<int> left; std::vector<std::pair<int, u8>> now; for (int k : open) { int fits = 0, not_ = 0; const int x = k % w, y = k / w; auto ask = [&](int o) { fits += is[o] == FITS; not_ += is[o] == FOREIGN; }; if (x) ask(k - 1); if (x < w - 1) ask(k + 1); if (y) ask(k - w); if (y < h - 1) ask(k + w); if (fits + not_) now.push_back({ k, (u8)(fits >= not_ ? FITS : FOREIGN) }); else left.push_back(k); }
				if (now.empty()) { for (int k : left) is[k] = FITS; break; }
				for (auto &n : now) is[n.first] = n.second; open.swap(left);
			}
			if (right * 25 < solid || right < 12) continue; // cannot be seen, or not yet
			// A pixel of something in front may happen to have the right colour.
			std::vector<u8> front(w * h); for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { const int k = y * w + x; auto f = [&](int o) { return is[o] == FOREIGN; }; front[k] = f(k) || (x && y && x < w - 1 && y < h - 1 && f(k - 1) + f(k + 1) + f(k - w) + f(k + w) >= 3); }
			total += right; Layer l{ t.kind, t.name, t.x, t.y, w, h, { 1, 1, 1 }, !pic || pic->ready, {} };
			if (pic) { int now[3] = {}, was[3] = {}; for (u8 c : pic->px) if (c) for (int k = 0; k < 3; k++) now[k] += palette[3 * c + k], was[k] += s.was[3 * c + k]; for (int k = 0; k < 3; k++) l.tint[k] = was[k] ? std::min(2.0f, (float)now[k] / was[k]) : 1; }
			else for (int k = 0; k < 3; k++) l.colour[k] = (u8)(palette[3 * rim + k] * 255 / 63);
			if (l.taken) for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { const int at = (t.y + y) * W + t.x + x, k = y * w + x; if (!front[k] && (!pic || pic->px[k])) px[at] = t.behind[y * t.row + x], gone[at] = 1; }
			room.layers.push_back(std::move(l)); found.push_back(std::move(front));
		}
		std::reverse(room.layers.begin(), room.layers.end()); std::reverse(found.begin(), found.end()); if (room.layers.empty()) return total; room.front.assign(W * H, 0);
		for (size_t i = 0; i < found.size(); i++) { const Layer &l = room.layers[i]; for (int y = 0; y < l.h && l.y + y < H; y++) for (int x = 0; x < l.w && l.x + x < W; x++) if (found[i][y * l.w + x]) room.front[(l.y + y) * W + l.x + x] |= 1 << i; }
		return total;
	}
};
