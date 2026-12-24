// Finds the original's menu icons in its picture and takes them out, so that new ones can be drawn there. The game itself is not changed:
// only the finished picture is looked at, as colour numbers, and an icon is exactly the same in every menu.
#pragma once
#include "cpu.h"
#include <algorithm>
#include <climits>
#include <cstring>
#include <functional>
#include <vector>

class Icons {
public:
	static constexpr int LEAVE = 0xffff; // as the icon of a picture that stays: some have parts of others in them
	struct Hit { int icon, state, x, y, w, h; float tint[3]; std::vector<u8> front; }; // front: 1 for each pixel that something else covers, such as the pointer

	// All numbers have 16 bits. The colours the icons are painted in: 768 bytes. Count of pictures; for each its icon, state, width, height and pixels.
	// Count of backgrounds, the likeliest last; for each its x, y, width, height and pixels.
	// A page with painted words: its colours (768 bytes) and 640x480 pixels, then the count of words; for each its icon, state, x, y, width, height and pixels.
	// Nothing at all: no icons are looked for.
	bool changed = false; // since somebody last put this back
	bool on() const { return !pictures_.empty(); }
	bool set(const std::vector<u8> &d) {
		changed = true; extra_ = false;
		pictures_.clear(); grounds_.clear(); anchors_.clear(); words_.clear(); if (d.empty()) return true;
		size_t at = 768; bool ok = d.size() > at; auto num = [&] { if (at + 2 > d.size()) { ok = false; return 0; } at += 2; return d[at - 2] | d[at - 1] << 8; };
		auto pixels = [&](int w, int h) { std::vector<u8> p; if (!ok || !w || !h || at + (size_t)w * h > d.size()) { ok = false; return p; } p.assign(d.begin() + at, d.begin() + at + w * h); at += w * h; return p; };
		if (ok) memcpy(colours_, d.data(), 768);
		for (int n = num(); ok && n--;) { Picture p; p.icon = num(); p.state = num(); p.w = num(); p.h = num(); p.px = pixels(p.w, p.h); p.solid = (int)(p.px.size() - std::count(p.px.begin(), p.px.end(), 0)); pictures_.push_back(std::move(p)); }
		for (int n = num(); ok && n--;) { Ground g; g.x = num(); g.y = num(); g.w = num(); g.h = num(); g.px = pixels(g.w, g.h); grounds_.push_back(std::move(g)); }
		if (ok && at + 768 <= d.size()) memcpy(page_colours_, &d[at], 768), at += 768; else ok = false;
		page_ = pixels(640, 480);
		for (int n = num(); ok && n--;) { Word o; o.icon = num(); o.state = num(); o.x = num(); o.y = num(); o.w = num(); o.h = num(); if (o.x + o.w > 640 || o.y + o.h > 480) ok = false; o.px = pixels(o.w, o.h); words_.push_back(std::move(o)); }
		if (!ok) { pictures_.clear(); grounds_.clear(); words_.clear(); return false; }
		prepare(); return true;
	}

	// One more background, the paper that is on the screen now, or null; see papers.h.
	void ground(const std::vector<u8> *px) { if (extra_) grounds_.pop_back(); extra_ = px != nullptr; if (px) grounds_.push_back({ 0, 0, 640, 480, *px }); }

	// Replaces the icons in the picture by what is behind them.
	std::vector<Hit> take(std::vector<u8> &px, int w, int h, const u8 *palette) const {
		std::vector<Hit> out; if (anchors_.empty() || w != 640 || h != 480) return out;
		struct Found { int picture, x, y, fit; }; std::vector<Found> found;
		for (int y = 0; y < h; y++) for (int x = 0; x + 4 <= w; x++) {
			u32 key; memcpy(&key, &px[y * w + x], 4); if (!(filter_[hash(key) >> 3] >> (hash(key) & 7) & 1)) continue;
			for (auto a = std::lower_bound(anchors_.begin(), anchors_.end(), Anchor{ key, 0, 0, 0 }); a != anchors_.end() && a->key == key; ++a) {
				int l = x - a->x, t = y - a->y; const Picture &p = pictures_[a->picture]; if (l < 0 || t < 0 || l + p.w > w || t + p.h > h) continue;
				if (std::any_of(found.begin(), found.end(), [&](const Found &f) { return f.picture == a->picture && f.x == l && f.y == t; })) continue;
				int fit = compare(p, px, w, l, t); if (fit != INT_MIN) found.push_back({ a->picture, l, t, fit });
			}
		}
		// Similar icons, such as those for loading and saving: the one that fits best.
		std::stable_sort(found.begin(), found.end(), [](const Found &a, const Found &b) { return a.fit > b.fit; });
		std::vector<Found> kept;
		for (auto &f : found) {
			const Picture &p = pictures_[f.picture];
			if (std::any_of(kept.begin(), kept.end(), [&](const Found &o) { const Picture &q = pictures_[o.picture]; return f.x < o.x + q.w && o.x < f.x + p.w && f.y < o.y + q.h && o.y < f.y + p.h; })) continue;
			kept.push_back(f); if (p.icon == LEAVE) continue;
			Hit hit{ p.icon, p.state, f.x, f.y, p.w, p.h, {}, {} }; if (!clear(p, px, w, h, hit)) continue;
			// In a fade the colours are darker than those the icon was painted in.
			int now[3] = {}, was[3] = {}; for (u8 c : p.px) if (c) for (int k = 0; k < 3; k++) now[k] += palette[3 * c + k], was[k] += colours_[3 * c + k];
			for (int k = 0; k < 3; k++) hit.tint[k] = was[k] ? std::min(2.0f, (float)now[k] / was[k]) : 1; out.push_back(std::move(hit));
		}
		take_words(px, w, palette, out); return out;
	}

	// The menu background behind a part of the picture, given as colours or -1 for what is in front; nothing if it is another one.
	std::function<u8(int, int)> under(int l, int t, int w, int h, const std::vector<int> &px) const {
		const Ground *best = nullptr; int most = -1, all = 0;
		for (auto &g : grounds_) {
			if (l < g.x || t < g.y || l + w > g.x + g.w || t + h > g.y + g.h) continue;
			int same = 0, n = 0; for (int i = 0; i < w * h; i++) if (px[i] >= 0) n++, same += px[i] == g.px[(t + i / w - g.y) * g.w + l + i % w - g.x];
			if (same >= most) most = same, best = &g, all = n;
		}
		if (!best || most * 3 < all * 2) return {};
		return [=](int x, int y) { return best->px[(t + y - best->y) * best->w + l + x - best->x]; };
	}

private:
	struct Picture { int icon, state, w, h; std::vector<u8> px; int solid = 0; }; struct Ground { int x, y, w, h; std::vector<u8> px; };
	struct Anchor { u32 key; int picture, x, y; bool operator<(const Anchor &o) const { return key < o.key; } }; // four pixels in a row
	std::vector<Picture> pictures_; std::vector<Ground> grounds_; std::vector<Anchor> anchors_; std::vector<u8> filter_; u8 colours_[768] = {};
	struct Word { int icon, state, x, y, w, h; std::vector<u8> px; }; std::vector<Word> words_; std::vector<u8> page_; u8 page_colours_[768] = {}; bool extra_ = false;
	static constexpr int RIM = 2, POINTER_W = 26, POINTER_H = 34, WORD_MARGIN = 12;
	static u32 hash(u32 k) { return k * 2654435761u >> 16; }

	// Looks for each picture by a few places that are rare in all of them, far enough apart that the pointer does not hide them all.
	void prepare() {
		std::vector<u32> all; auto each = [&](const Picture &p, auto f) { for (int y = RIM; y < p.h - RIM; y++) for (int x = RIM; x + 4 <= p.w - RIM; x++) { const u8 *q = &p.px[y * p.w + x]; if (q[0] && q[1] && q[2] && q[3]) { u32 k; memcpy(&k, q, 4); f(k, x, y); } } };
		for (auto &p : pictures_) each(p, [&](u32 k, int, int) { all.push_back(k); });
		std::sort(all.begin(), all.end()); filter_.assign(65536 / 8, 0);
		for (int i = 0; i < (int)pictures_.size(); i++) {
			struct Place { int score; u32 key; int x, y; }; std::vector<Place> places, used;
			each(pictures_[i], [&](u32 k, int x, int y) { auto r = std::equal_range(all.begin(), all.end(), k); u8 b[4]; memcpy(b, &k, 4); int kinds = 1 + (b[1] != b[0]) + (b[2] != b[1]) + (b[3] != b[2]); places.push_back({ (int)(r.second - r.first) + (kinds < 3 ? 50 : 0), k, x, y }); });
			std::stable_sort(places.begin(), places.end(), [](const Place &a, const Place &b) { return a.score < b.score; });
			for (int apart : { 7, 4, 2 }) for (auto &q : places) if (used.size() < 8 && std::none_of(used.begin(), used.end(), [&](const Place &u) { return std::abs(u.x - q.x) < apart && std::abs(u.y - q.y) < apart; })) used.push_back(q);
			for (auto &q : used) { anchors_.push_back({ q.key, i, q.x, q.y }); filter_[hash(q.key) >> 3] |= 1 << (hash(q.key) & 7); }
		}
		std::stable_sort(anchors_.begin(), anchors_.end());
	}

	// How well it fits: the pixels that are the same less those that differ; or INT_MIN if this is not the picture. What differs may only be something as small as the pointer.
	static int compare(const Picture &p, const std::vector<u8> &px, int w, int l, int t) {
		int wrong = 0, inside = 0, right = 0, rim = 0, edge = 0, x0 = 999, y0 = 999, x1 = -1, y1 = -1;
		for (int y = 0; y < p.h; y++) for (int x = 0; x < p.w; x++) {
			u8 c = p.px[y * p.w + x]; if (!c) continue; bool same = px[(t + y) * w + l + x] == c, in = x >= RIM && y >= RIM && x < p.w - RIM && y < p.h - RIM; (in ? inside : edge)++; (in ? right : rim) += same;
			if (same) continue;
			if (++wrong * 2 > p.solid) return INT_MIN;
			x0 = std::min(x0, x), x1 = std::max(x1, x), y0 = std::min(y0, y), y1 = std::max(y1, y);
		}
		// The rim too: one of the pointers looks like an icon without it.
		return wrong && (x1 - x0 >= POINTER_W || y1 - y0 >= POINTER_H || right * 5 < inside * 2 || rim * 4 < edge) ? INT_MIN : p.solid - 2 * wrong;
	}

	// Puts the background back. Which one it is can be seen around the icon and through it.
	bool clear(const Picture &p, std::vector<u8> &px, int w, int h, Hit &hit) const {
		const int M = 4; const Ground *best = nullptr; int most = -1, all = 0;
		for (auto &g : grounds_) {
			if (hit.x < g.x || hit.y < g.y || hit.x + p.w > g.x + g.w || hit.y + p.h > g.y + g.h) continue;
			int same = 0, n = 0;
			for (int y = std::max(hit.y - M, 0); y < std::min(hit.y + p.h + M, h); y++) for (int x = std::max(hit.x - M, 0); x < std::min(hit.x + p.w + M, w); x++) {
				int i = x - hit.x, j = y - hit.y; if (i >= 0 && j >= 0 && i < p.w && j < p.h && p.px[j * p.w + i]) continue; n++;
				if (x >= g.x && y >= g.y && x < g.x + g.w && y < g.y + g.h) same += px[y * w + x] == g.px[(y - g.y) * g.w + x - g.x];
			}
			if (same >= most) most = same, best = &g, all = n;
		}
		if (!best || most * 3 < all) return false; // an unknown menu: the icon stays as it is
		auto behind = [&](int x, int y) { return best->px[(hit.y + y - best->y) * best->w + hit.x + x - best->x]; };
		std::vector<u8> front(p.w * p.h);
		// A button that is not possible now is a net, and through its holes one may see the wood of another page than the one around it.
		auto wood = [&](int x, int y, u8 c) { return std::any_of(grounds_.begin(), grounds_.end(), [&](const Ground &g) { const int a = hit.x + x - g.x, b = hit.y + y - g.y; return a >= 0 && b >= 0 && a < g.w && b < g.h && g.px[b * g.w + a] == c; }); };
		for (int y = 0; y < p.h; y++) for (int x = 0; x < p.w; x++) { const u8 c = p.px[y * p.w + x], now = px[(hit.y + y) * w + hit.x + x]; front[y * p.w + x] = now != (c ? c : behind(x, y)) && (c || p.state != 2 || !wood(x, y, now)); }
		hit.front = front; // a pixel of the pointer may happen to have the colour of what is behind it
		for (int y = 1; y < p.h - 1; y++) for (int x = 1; x < p.w - 1; x++) { const u8 *f = &front[y * p.w + x]; if (!*f && f[-1] + f[1] + f[-p.w] + f[p.w] >= 3) hit.front[y * p.w + x] = 1; }
		for (int y = 0; y < p.h; y++) for (int x = 0; x < p.w; x++) if (!hit.front[y * p.w + x]) px[(hit.y + y) * w + hit.x + x] = behind(x, y);
		return true;
	}

	// The words painted on a page are always at the same place. A dialog may be in front of most of them.
	void take_words(std::vector<u8> &px, int w, const u8 *palette, std::vector<Hit> &out) const {
		// Whether the book is there at all: boxes never hide its upper edge.
		if (words_.empty()) return; int seen = 0; for (int i = 0; i < 24 * w; i++) seen += px[i] == page_[i]; if (seen < 12 * w) return;
		struct Found { const Word *o; int fit; }; std::vector<Found> found;
		for (auto &o : words_) {
			int word = 0, page = 0, all = 0;
			for (int y = 0; y < o.h; y++) for (int x = 0; x < o.w; x++) { int i = (o.y + y) * w + o.x + x; u8 c = o.px[y * o.w + x], b = page_[i]; bool same = px[i] == c; all += same; if (c != b) word += same, page += px[i] == b; }
			if (word >= 20 && word > 2 * page && all * 20 >= o.w * o.h) found.push_back({ &o, all });
		}
		std::stable_sort(found.begin(), found.end(), [](const Found &a, const Found &b) { return a.fit > b.fit; }); std::vector<const Word *> kept;
		for (auto &f : found) {
			const Word &o = *f.o; if (std::any_of(kept.begin(), kept.end(), [&](const Word *k) { return o.x < k->x + k->w && k->x < o.x + o.w && o.y < k->y + k->h && k->y < o.y + o.h; })) continue;
			// With a margin, as the new letters may be a little larger. The page is there.
			kept.push_back(&o); const int m = WORD_MARGIN, W = o.w + 2 * m, H = o.h + 2 * m; Hit hit{ o.icon, o.state, o.x - m, o.y - m, W, H, {}, std::vector<u8>(W * H) }; int now[3] = {}, was[3] = {};
			auto place = [&](int x, int y) { return (o.y + y - m) * w + o.x + x - m; };
			auto differs = [&](int x, int y) { int i = place(x, y), a = x - m, b = y - m; return px[i] != (a >= 0 && b >= 0 && a < o.w && b < o.h ? o.px[b * o.w + a] : page_[i]); };
			// A letter of a dialog may happen to have the colour of the word: what is mostly surrounded by something else belongs to that.
			std::vector<int> sum((W + 1) * (H + 1)); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) sum[(y + 1) * (W + 1) + x + 1] = differs(x, y) + sum[y * (W + 1) + x + 1] + sum[(y + 1) * (W + 1) + x] - sum[y * (W + 1) + x];
			for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
				int l = std::max(x - 4, 0), r = std::min(x + 5, W), t = std::max(y - 4, 0), b = std::min(y + 5, H), n = sum[b * (W + 1) + r] - sum[t * (W + 1) + r] - sum[b * (W + 1) + l] + sum[t * (W + 1) + l];
				hit.front[y * W + x] = differs(x, y) || n * 5 > (r - l) * (b - t) * 3;
			}
			for (u8 c : o.px) for (int k = 0; k < 3; k++) now[k] += palette[3 * c + k], was[k] += page_colours_[3 * c + k];
			for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) if (!hit.front[y * W + x]) px[place(x, y)] = page_[place(x, y)];
			for (int k = 0; k < 3; k++) hit.tint[k] = was[k] ? std::min(2.0f, (float)now[k] / was[k]) : 1; out.push_back(std::move(hit));
		}
	}
};
