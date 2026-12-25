// Finds the wooden pages of the menus and the wooden boxes in the finished picture, so that new ones can be drawn there. Like icons.h it only looks at the colour
// numbers. A page is laid together out of the game's own parts, as the game does it: board, rim of the chosen half, borders, bars and the pictures of both halves, then
// the boxes in front. What is not equal to that lies in front of it. A page or box with something unknown behind it is not found and stays as it is.
#pragma once
#include "icons.h"

class Pages {
public:
	enum Kind { PAGE, RIM, PIECE, PANEL, BOX, MARK };
	struct Box { int id, x, y, w, h; }; // of the parts of that kind
	struct Mark { int id, state, x, y, w, h; }; // buttons, flags and so on: small pictures at any place
	static constexpr int WORDS = 8; // marks with a smaller id are buttons with words of their own
	static constexpr int LIGHT_WOOD = 3; // and boxes from this id on lie over any scene; the letters in them touch each other
	struct Way { int x, y, w, h, from, to; bool upright; }; // a sunk field, or the way of a scroll bar with its knob from .. to, both 0 if it has none
	struct View {
		int page = -1, chosen[2] = {}, panel[2] = { -1, -1 }; float tint[3] = { 1, 1, 1 }; // in a fade all is darker than it was painted
		int language = 0; // of the game now: English, German, French. The pictures of the buttons have English words in all of them
		std::vector<Box> boxes; std::vector<Mark> marks; std::vector<Way> ways;
		std::vector<u8> front; // 1 for each pixel of the original that still has to be seen; without a page all outside the boxes
		bool on() const { return page >= 0 || !boxes.empty(); }
	};

	// The 768 bytes of the colours, then for each part 6 numbers of 16 bits (kind, id, x, y, width, height) and its pixels. In the order of the kinds. Of a rim the
	// id is 2 for the right half and 1 for the chosen one; of a panel, a bit for each half it can be on is not needed: both are tried, x is that of the left.
	// Of a mark x is its state and y how many of its points must be seen, in hundredths. Nothing at all: no pages are looked for.
	bool changed = false; // since somebody last put this back
	bool on() const { return !parts_.empty(); }
	bool set(const std::vector<u8> &d) {
		changed = true; parts_.clear(); anchors_.clear(); small_.clear(); filter_.clear(); if (d.empty()) return true;
		if (d.size() < 768) return false;
		memcpy(colours_, d.data(), 768); size_t at = 768;
		while (at + 12 <= d.size()) {
			int n[6]; for (int &v : n) v = d[at] | d[at + 1] << 8, at += 2;
			Part p{ n[0], n[1], n[2], n[3], n[4], n[5], {}, {} }; const size_t size = (size_t)p.w * p.h; if (!size || p.kind > MARK || p.w > 640 || p.h > 480 || at + size > d.size() || (p.kind < BOX && (p.x > 639 || p.y > 479)) || (p.kind == PAGE && size != 640 * 480) || (p.kind == BOX && p.w < 64)) { parts_.clear(); return false; }
			p.px.assign(d.begin() + at, d.begin() + at + size); at += size; parts_.push_back(std::move(p));
		}
		if (at != d.size()) { parts_.clear(); return false; }
		prepare(); return true;
	}

	// px: the picture without icons and text, was: as it was with them. What was taken out of px: hits, and 1 in ink for letters.
	View take(const std::vector<u8> &px, const std::vector<u8> &was, const std::vector<Icons::Hit> &hits, const std::vector<u8> &ink, const u8 *palette) const {
		View v; if (parts_.empty() || px.size() != 640 * 480 || was.size() != px.size()) return v;
		std::vector<u8> page; lay(px, v, page); if (v.page < 0) page = px;
		find_boxes(was, v, page); if (!v.on()) return v;
		if (!faded(page, v, palette)) return {};
		// What was taken out counts as the page, if what is around it does.
		std::vector<u8> &f = v.front, out(px.size()); f.assign(px.size(), 0); if (ink.size() == px.size()) out = ink;
		for (auto &h : hits) for (int y = 0; y < h.h; y++) for (int x = 0; x < h.w; x++) if (!h.front[y * h.w + x]) out[(h.y + y) * 640 + h.x + x] = 1;
		if (v.page >= 0) { for (size_t i = 0; i < f.size(); i++) f[i] = px[i] != page[i]; }
		else { std::fill(f.begin(), f.end(), 1); for (auto &b : v.boxes) for (int y = b.y; y < b.y + b.h; y++) for (int i = y * 640 + b.x, e = i + b.w; i < e; i++) f[i] = px[i] != page[i]; }
		if (v.page >= 0) { int n = 0, all = 0; for (int y = 0; y < 480; y += 2) for (int x = 0; x < 640; x += 2) { const int i = y * 640 + x; if (inside(v, x, y) || out[i]) continue; all++; n += !f[i]; } if (n * 2 < all) return {}; } // something else on the same wood
		auto look = [&](int y) { for (int x = 0; x < 640; x++) { const int i = y * 640 + x; if (!f[i] || !out[i]) continue; int n = 0, all = 0; for (int b = std::max(0, y - 3); b < std::min(480, y + 4); b++) for (int a = std::max(0, x - 3); a < std::min(640, x + 4); a++) if (!out[b * 640 + a]) all++, n += f[b * 640 + a]; if (n * 2 <= all) f[i] = 0; } };
		for (int y = 0; y < 480; y++) look(y);
		find_ways(was, out, v); find_marks(was, v); find_upright(was, v); return v;
	}

	// The game draws a page on the screen itself, line by line. Whether it is just doing that: more squares of it than before are nothing that is known. Not for long, as there may be something that nobody knows.
	bool unfinished(const View &v, bool before) {
		int n = 0; if (v.page >= 0) for (int y = 0; y < 480; y += 8) for (int x = 0; x < 640; x += 8) { int in = 0; for (int i = 0; i < 64; i++) in += v.front[(y + i / 8) * 640 + x + i % 8]; n += in >= 48; } // wood is like wood here and there
		if (before && n > unknown_ && held_ < 8) { held_++; return true; } unknown_ = n; held_ = 0; return false;
	}

	// Icons and text that a box covers partly: what they are is known from the picture before it was opened (then), if the rest of them is the same now. M: how many
	// pixels more their front has on all sides.
	template <int M, class T> static void cut(const std::vector<u8> &now, const std::vector<u8> &then, View &v, const std::vector<T> &from, std::vector<T> &to) {
		for (auto &t : from) {
			const int l = t.x - M, y0 = t.y - M, w = t.w + 2 * M, h = t.h + 2 * M; int hidden = 0, out = 0, same = 0, own = 0; std::vector<u8> front(w * h);
			for (int i = 0; i < w * h; i++) { const int x = l + i % w, y = y0 + i / w; if (x < 0 || y < 0 || x > 639 || y > 479) continue; if (inside(v, x, y)) hidden++, front[i] = 1; else out++, same += now[y * 640 + x] == then[y * 640 + x], own += x >= t.x && y >= t.y && x < t.x + t.w && y < t.y + t.h; }
			if (!hidden || !own || same * 10 < out * 9) continue;
			to.erase(std::remove_if(to.begin(), to.end(), [&](const T &o) { return o.x < t.x + t.w && t.x < o.x + o.w && o.y < t.y + t.h && t.y < o.y + o.h && !inside(v, o.x + o.w / 2, o.y + o.h / 2); }), to.end());
			for (int i = 0; i < w * h; i++) if (const int x = l + i % w, y = y0 + i / w; !front[i] && x >= 0 && y >= 0 && x < 640 && y < 480) v.front[y * 640 + x] = 0;
			to.push_back(t); to.back().front = std::move(front);
		}
	}
	// Whether two pictures are the same page beside the boxes, but for the stars.
	static bool beside(const std::vector<u8> &a, const std::vector<u8> &b, const View &v) { int n = 0; for (int y = 0; y < 480; y += 3) for (int x = 0; x < 640; x++) n += a[y * 640 + x] != b[y * 640 + x] && !inside(v, x, y); return n < 800; }
	// Text of the boxes of light wood that is written anew.
	static void written(int x, int y, int w, int h, int colour, int shade, const std::vector<u8> &px, View &v) { for (int i = x; i <= std::min(639, x + w); i++) { int n = 0; for (int j = y; j < y + h; j++) n += px[j * 640 + i] == colour; if (n > h - 3) continue; for (int j = y; j <= std::min(479, y + h); j++) if (const int o = j * 640 + i; px[o] == colour || px[o] == shade) v.front[o] = 0; } } // not the cursor

private:
	int unknown_ = 0, held_ = 0;
	struct Part { int kind, id, x, y, w, h; std::vector<u8> px; std::vector<std::pair<int, u8>> edge; }; struct Anchor { u32 key; int part, x, y; bool operator<(const Anchor &o) const { return key < o.key; } };
	std::vector<Part> parts_; std::vector<Anchor> anchors_; std::vector<std::pair<int, int>> small_; std::vector<u8> filter_; u8 colours_[768] = {};
	static u32 hash(u32 k) { return k * 2654435761u >> 16; }
	static bool inside(const View &v, int x, int y) { return std::any_of(v.boxes.begin(), v.boxes.end(), [&](const Box &b) { return x >= b.x && y >= b.y && x < b.x + b.w && y < b.y + b.h; }); }

	static int same(const std::vector<u8> &a, const Part &s, int x, int y, int step, int *seen = nullptr) {
		int hits = 0, all = 0; for (int j = 0; j < s.h && y + j < 480; j += step) for (int i = 0; i < s.w && x + i < 640; i += step) if (u8 c = s.px[j * s.w + i]) all++, hits += a[(y + j) * 640 + x + i] == c;
		if (seen) *seen = all; return hits;
	}
	static void put(std::vector<u8> &b, const Part &s, int x, int y) { for (int j = 0; j < s.h && y + j < 480; j++) for (int i = 0; i < s.w && x + i < 640; i++) if (u8 c = s.px[j * s.w + i]) b[(y + j) * 640 + x + i] = c; }

	// The page without the boxes. Page 0 has two halves, the others are one picture.
	void lay(const std::vector<u8> &a, View &v, std::vector<u8> &b) const {
		int most = 0, all; const Part *best = nullptr;
		for (auto &p : parts_) if (p.kind == PAGE) { int n = same(a, p, 0, 0, 5, &all); if (n > most && n * 8 > all) most = n, best = &p; } // an eighth is enough: the pictures of both halves cover three quarters, and much may lie in front
		if (!best) return;
		v.page = best->id; b = best->px; if (v.page) return;
		for (int half = 0; half < 2; half++) { const Part *rim = nullptr; most = -1; for (auto &p : parts_) if (p.kind == RIM && p.id >> 1 == half) { int n = 0; for (auto &e : p.edge) n += a[e.first] == e.second; if (n > most) most = n, rim = &p; } if (rim) v.chosen[half] = rim->id & 1, put(b, *rim, rim->x, rim->y); }
		for (auto &p : parts_) if (p.kind == PIECE) put(b, p, p.x, p.y);
		for (int half = 0; half < 2; half++) { const Part *panel = nullptr; most = -1; for (auto &p : parts_) if (p.kind == PANEL) if (int n = same(a, p, p.x + 320 * half, p.y, 3); n > most) most = n, panel = &p; if (panel) v.panel[half] = panel->id, put(b, *panel, panel->x + 320 * half, panel->y); }
		// Rims, borders and panels are not equally wide: a line of another one may stay when it was there before.
		for (auto &p : parts_) for (auto &e : p.edge) if (a[e.first] == e.second) b[e.first] = e.second;
	}

	// Boxes are searched for by their first line, which nothing covers but the pointer, and that is not in the picture.
	void find_boxes(const std::vector<u8> &a, View &v, std::vector<u8> &page) const {
		struct Found { const Part *p; int x, y, part; }; std::vector<Found> found;
		for (auto &s : parts_) if (s.kind == BOX) for (int y = 0; y + s.h <= 480; y++) for (int x = 0; x + s.w <= 640; x++) {
			const u8 *r = &a[y * 640 + x]; if (r[9] != s.px[9] || r[s.w - 5] != s.px[s.w - 5] || memcmp(r + 4, &s.px[4], s.w - 8)) continue;
			int all, n = same(a, s, x, y, 3, &all); if (n * 5 > all * 2) found.push_back({ &s, x, y, n * 100 / all }), x += s.w;
		}
		std::stable_sort(found.begin(), found.end(), [](const Found &p, const Found &q) { return p.part < q.part; }); // the one that is seen best is in front
		for (auto &f : found) v.boxes.push_back({ f.p->id, f.x, f.y, f.p->w, f.p->h }), put(page, *f.p, f.x, f.y);
	}

	// How dark the colours are now. With other colours than its own this is not our wood.
	bool faded(const std::vector<u8> &page, View &v, const u8 *palette) const {
		int count[256] = {}; if (v.page >= 0) for (size_t i = 0; i < page.size(); i += 7) count[page[i]]++; else for (auto &b : v.boxes) for (int y = b.y; y < b.y + b.h; y += 2) for (int x = b.x; x < b.x + b.w; x += 3) count[page[y * 640 + x]]++;
		double now[3] = {}, was[3] = {}, off = 0, all = 0; for (int c = 0; c < 256; c++) for (int k = 0; k < 3; k++) now[k] += (double)count[c] * palette[3 * c + k], was[k] += (double)count[c] * colours_[3 * c + k];
		for (int k = 0; k < 3; k++) v.tint[k] = was[k] > 0 ? std::min(2.0f, (float)(now[k] / was[k])) : 1;
		for (int c = 0; c < 256; c++) for (int k = 0; k < 3; k++) all += count[c], off += count[c] * std::abs(palette[3 * c + k] - v.tint[k] * colours_[3 * c + k]);
		return off <= 3 * all;
	}

	// Sunk fields have a dark line above and a light one below, scroll bars both with the colours changed over where the knob is. Wood has no such lines.
	static constexpr u8 DARK = 14, LIGHT = 20;
	void find_ways(const std::vector<u8> &a, const std::vector<u8> &out, View &v) const {
		auto edge = [](u8 c) { return c == DARK || c == LIGHT; }; auto at = [&](int x, int y) { return a[y * 640 + x]; };
		for (auto &b : v.boxes) for (int y = b.y + 8; y < b.y + b.h - 16; y++) for (int x = b.x + 8; x < b.x + b.w - 60; x++) {
			if (!edge(at(x, y)) || at(x, y) == at(x - 1, y)) continue; int r = x, dark = 0; while (r < b.x + b.w - 8 && edge(at(r, y))) dark += at(r++, y) == DARK; if (r - x < 60 || dark < 30) { x = r; continue; }
			int bottom = 0; for (int q = y + 12; q < b.y + b.h - 8 && !bottom; q++) { int n = 0; for (int i = x + 2; i < r - 2; i++) n += edge(at(i, q)); if (n >= r - x - 4) bottom = q; }
			if (!bottom) { x = r; continue; }
			Way w{ x, y, r - x, bottom + 1 - y, 0, 0, false }; int l = x; while (l < r && at(l, y) == DARK) l++; int e = l; while (e < r && at(e, y) == LIGHT) e++; if (e - l >= 5) w.from = l, w.to = std::min(e + 1, r);
			v.ways.push_back(w); x = r;
		}
		for (auto &w : v.ways) { // its own pixels: the lines, the knob, and the one colour a field is filled with
			int n[256] = {}; for (int y = w.y + 1; y < w.y + w.h - 1; y++) for (int x = w.x + 1; x < w.x + w.w - 1; x++) n[at(x, y)]++; const int fill = (int)(std::max_element(n, n + 256) - n);
			for (int y = w.y; y < w.y + w.h; y++) for (int x = w.x; x < w.x + w.w; x++) { const bool rim = y == w.y || y == w.y + w.h - 1 || x == w.x || x == w.x + w.w - 1, knob = w.to && x >= w.from && x < w.to; if (rim || knob || out[y * 640 + x] || at(x, y) == fill) v.front[y * 640 + x] = 0; }
		}
	}

	// The way between the arrows up and down beside a list.
	static constexpr int UP = 8, DOWN = 9, TABLE = 14;
	void find_upright(const std::vector<u8> &a, View &v) const {
		for (auto &u : v.marks) if (u.id == UP) for (auto &d : v.marks) if (d.id == DOWN && d.x == u.x && d.y > u.y + u.h + 8) {
			Way w{ u.x, u.y + u.h, u.w, d.y - u.y - u.h, 0, 0, true }; int l = w.y; while (l < d.y && a[l * 640 + w.x] == DARK) l++; int e = l; while (e < d.y && a[e * 640 + w.x] == LIGHT) e++; if (e - l >= 5) w.from = l, w.to = std::min(e + 1, d.y);
			for (int y = w.y; y < d.y; y++) std::fill_n(&v.front[y * 640 + w.x], w.w, 0); v.ways.push_back(w); break;
		}
	}

	// Marks are looked for as in icons.h, by a few places that are rare in all of them.
	void prepare() {
		// edge: the pixels of rims and borders, and those at the right and lower end of panels, for both halves
		for (auto &p : parts_) if (p.kind == RIM || p.kind == PIECE || p.kind == PANEL) for (int half = 0; half < (p.kind == PANEL ? 2 : 1); half++) for (int j = 0; j < p.h && p.y + j < 480; j++) for (int i = 0; i < p.w && p.x + 320 * half + i < 640; i++) if (u8 c = p.px[j * p.w + i]; c && (p.kind != PANEL || j > p.h - 4 || i > p.w - 4)) p.edge.push_back({ (p.y + j) * 640 + p.x + 320 * half + i, c });
		std::vector<u32> all; auto each = [&](const Part &p, auto f) { for (int y = 0; y < p.h; y++) for (int x = 0; x + 4 <= p.w; x++) { const u8 *q = &p.px[y * p.w + x]; if (q[0] && q[1] && q[2] && q[3]) { u32 k; memcpy(&k, q, 4); f(k, x, y); } } };
		for (auto &p : parts_) if (p.kind == MARK) each(p, [&](u32 k, int, int) { all.push_back(k); });
		std::sort(all.begin(), all.end()); filter_.assign(65536 / 8, 0);
		for (int i = 0; i < (int)parts_.size(); i++) if (parts_[i].kind == MARK) {
			struct Place { int score; u32 key; int x, y; }; std::vector<Place> places, used;
			each(parts_[i], [&](u32 k, int x, int y) { auto r = std::equal_range(all.begin(), all.end(), k); u8 b[4]; memcpy(b, &k, 4); const int kinds = 1 + (b[1] != b[0]) + (b[2] != b[1]) + (b[3] != b[2]); places.push_back({ (int)(r.second - r.first) + (3 - std::min(3, kinds)) * 40, k, x, y }); });
			std::stable_sort(places.begin(), places.end(), [](const Place &p, const Place &q) { return p.score < q.score; });
			for (int apart : { 9, 4, 2 }) for (auto &q : places) if (used.size() < 8 && std::none_of(used.begin(), used.end(), [&](const Place &u) { return std::abs(u.x - q.x) < apart && std::abs(u.y - q.y) < apart; })) used.push_back(q);
			if (used.empty()) { // the star has nothing as wide as that: three points around its middle, which is always on the screen
				const Part &p = parts_[i]; std::vector<std::pair<int, int>> near; for (int k = 0; k < p.w * p.h; k++) if (p.px[k]) { const int a = 2 * (k % p.w) - p.w + 1, b = 2 * (k / p.w) - p.h + 1; near.push_back({ a * a + b * b, k }); }
				std::sort(near.begin(), near.end()); for (size_t k = 0; k < near.size() && k < 3; k++) small_.push_back({ i, near[k].second });
			}
			for (auto &q : used) anchors_.push_back({ q.key, i, q.x, q.y }), filter_[hash(q.key) >> 3] |= 1 << (hash(q.key) & 7);
		}
		std::stable_sort(anchors_.begin(), anchors_.end());
	}
	void find_marks(const std::vector<u8> &a, View &v) const {
		struct Found { int part, x, y, fit; }; std::vector<Found> found, kept; std::vector<u8> &f = v.front;
		for (int y = 0; y < 480; y++) for (int x = 0; x + 4 <= 640; x++) {
			if (!f[y * 640 + x]) continue; u32 key; memcpy(&key, &a[y * 640 + x], 4); if (!(filter_[hash(key) >> 3] >> (hash(key) & 7) & 1)) continue; if (v.page < 0 && !inside(v, x, y)) continue;
			for (auto q = std::lower_bound(anchors_.begin(), anchors_.end(), Anchor{ key, 0, 0, 0 }); q != anchors_.end() && q->key == key; ++q) {
				const Part &p = parts_[q->part]; const int l = x - q->x, t = y - q->y; if (l < 0 || t < 0 || l + p.w > 640 || t + p.h > 480 || std::any_of(found.begin(), found.end(), [&](const Found &o) { return o.part == q->part && o.x == l && o.y == t; })) continue;
				int all, n = same(a, p, l, t, 1, &all); if (n * 100 < all * p.y) continue;
				int seen = 0; for (int j = 0; j < p.h; j++) for (int i = 0; i < p.w; i++) if (p.px[j * p.w + i]) seen += f[(t + j) * 640 + l + i]; // not in an icon or in the wood itself
				if (seen * 2 > all) found.push_back({ q->part, l, t, 2 * n - all });
			}
		}
		if (!small_.empty() && !v.page) for (int y = 0; y < 480; y++) for (int x = 0; x < 640; x++) if (f[y * 640 + x]) for (auto &[i, at] : small_) {
			const Part &p = parts_[i]; if (p.px[at] != a[y * 640 + x]) continue;
			const int l = x - at % p.w, t = y - at / p.w; int n = 0, right = 0, seen = 0; for (int k = 0; k < p.w * p.h; k++) if (p.px[k]) { const int b = l + k % p.w, c = t + k / p.w; if (b < 0 || c < 0 || b >= 640 || c >= 480) continue; n++; right += a[c * 640 + b] == p.px[k]; seen += f[c * 640 + b]; if (right < n) break; }
			if (right == n && n > 2 && seen * 2 > n) found.push_back({ i, l, t, n });
		}
		std::stable_sort(found.begin(), found.end(), [](const Found &p, const Found &q) { return p.fit > q.fit; });
		for (auto &q : found) {
			const Part &p = parts_[q.part]; auto big = [&](const Part &o) { return o.w * o.h > 4000; }; // flags lie on the table and on the picture of a town
			if (std::any_of(kept.begin(), kept.end(), [&](const Found &o) { const Part &s = parts_[o.part]; return big(s) == big(p) && q.x < o.x + s.w && o.x < q.x + p.w && q.y < o.y + s.h && o.y < q.y + p.h; })) continue;
			kept.push_back(q); v.marks.push_back({ p.id, p.x, q.x, q.y, p.w, p.h });
			if (p.id < WORDS || p.id == TABLE || p.id == TABLE + 1) { for (int y = q.y; y < std::min(480, q.y + p.h + 1); y++) std::fill_n(&f[y * 640 + q.x], std::min(p.w + 1, 640 - q.x), 0); continue; } // new as a whole: also what is seen through its holes, and a line beside it
			for (int y = 0; y < p.h; y++) for (int x = 0; x < p.w; x++) { const int b = q.x + x, d = q.y + y; if (u8 c = p.px[y * p.w + x]; c && b >= 0 && d >= 0 && b < 640 && d < 480 && a[d * 640 + b] == c) f[d * 640 + b] = 0; }
		}
	}
};
