// Reads the text the original has written in its picture and takes it out, so that it can be drawn in a real font there. Like icons.h it
// only looks at the finished picture: every letter is an exact copy of the one in the font, in one colour, with nothing of that colour around it.
#pragma once
#include "icons.h"

// shade: the colour below on the right, light: above on the left, or -1. front: as for icons, for Texts::M pixels more on all sides.
struct Written { int font, x, y, w, h; std::vector<u8> text; int colour, shade, light; std::vector<u8> front; u8 rgb[9] = {}; }; // rgb: the three colours as they are now

class Texts {
public:
	using Run = Written;
	static constexpr int M = 2;

	// For each font its number of bytes (32 bits) and the file: 256 times width, height (16 bits) and the pixels. Nothing at all: no text is looked for.
	bool changed = false; // since somebody last put this back
	bool set(const std::vector<u8> &d) {
		changed = true;
		fonts_.clear(); known_.clear(); last_.clear(); starts_.assign(2048, {}); size_t at = 0;
		while (at + 4 <= d.size()) {
			u32 n; memcpy(&n, &d[at], 4); at += 4; if (n % 256 || n < 1280 || at + n > d.size()) { fonts_.clear(); return false; }
			Font f; const u8 *p = &d[at]; int each = n / 256; at += n; f.h = p[2] | p[3] << 8; f.space = p[32 * each] | p[32 * each + 1] << 8; if (f.h < 5 || f.h > 32) { fonts_.clear(); return false; }
			for (int c = 33; c < 256; c++) {
				if (c >= 176 && c < 224) continue; // lines and blocks: no text has them, but the edge of the scroll on the sea map looks like one
				const u8 *q = p + c * each; int w = q[0] | q[1] << 8, h = q[2] | q[3] << 8; if (w < 1 || w > 32 || h != f.h || w * h + 4 > each) continue;
				Glyph g; g.code = c; g.w = w; for (int x = 0; x < w; x++) { u32 m = 0; for (int y = 0; y < h; y++) if (q[4 + y * w + x]) m |= 1u << y, g.ink++; g.columns.push_back(m); }
				if (!g.ink) continue;
				while (!g.columns[g.first]) g.first++;
				while (!(g.columns[g.first] >> g.top & 1)) g.top++;
				// The font has some pictures twice, such as O and 0. The first is kept, see tidy().
				if (std::none_of(f.glyphs.begin(), f.glyphs.end(), [&](const Glyph &o) { return o.columns == g.columns; })) f.glyphs.push_back(g);
			}
			std::stable_sort(f.glyphs.begin(), f.glyphs.end(), [](const Glyph &a, const Glyph &b) { return a.ink > b.ink; });
			for (int i = 0; i < (int)f.glyphs.size(); i++) if (letter(f.glyphs[i].code) && f.glyphs[i].ink >= 6) starts_[start(f.glyphs[i])].push_back({ (int)fonts_.size(), i, f.glyphs[i].columns[f.glyphs[i].first] >> f.glyphs[i].top, f.h - f.glyphs[i].top, some(f.glyphs[i]) });
			fonts_.push_back(std::move(f));
		}
		return at == d.size();
	}
	bool on() const { return !fonts_.empty(); }
	// Text whose letters touch, as in the boxes of light wood: in the colour c, with nothing else of it in its rows between x and r. As many lines as there are.
	std::vector<Run> tight(const std::vector<u8> &px, int w, int l, int r, int t, int b, int c, const u8 *palette) const {
		std::vector<Run> out; std::vector<u32> column(w), all(w), below(w); if (fonts_.empty()) return out; // all: which of the 32 rows from y on have the colour, a bit for each
		for (int y = t, seen = t; y < b; y++) {
			Run best; size_t most = 1; // letters
			for (; seen < std::min(b, y + 32); seen++) for (int x = l; x < r; x++) if (px[seen * w + x] == c) below[x] |= 1u << (seen & 31);
			u32 any = 0; for (int x = l; x < r; x++) any |= below[x]; if (!any) continue;
			for (int x = l; x < r; x++) { const int s = y & 31; all[x] = s ? below[x] >> s | below[x] << (32 - s) : below[x]; }
			for (int f = 0; f < (int)fonts_.size(); f++) {
				const Font &font = fonts_[f]; if (y + font.h > b) continue; int first = r, last = l; const u32 rows = font.h > 31 ? ~0u : (1u << font.h) - 1;
				for (int x = l; x < r; x++) { u32 m = all[x] & rows; if (m && __builtin_popcount(m) > font.h - 3) m = 0; column[x] = m; if (m) first = std::min(first, x), last = x + 1; } // a line as high as that is the cursor
				if (first == r) continue;
				std::vector<Letter> letters; int x = first, end = first; bool ok = true;
				while (ok && x < last) {
					if (!column[x]) { x++; continue; } const Glyph *g = nullptr; int at = 0;
					for (auto &q : font.glyphs) { const int s = x - q.first; if (s < l || s + q.w > r || (g && q.ink <= g->ink) || s < end || column[x] != q.columns[q.first]) continue; bool same = true; for (int i = 0; i < q.w && same; i++) same = column[s + i] == q.columns[i]; if (same) g = &q, at = s; }
					if (!(ok = g)) break; letters.push_back({ (int)(g - font.glyphs.data()), at }); end = at + g->w; x = end;
				}
				if (!ok || letters.size() <= most) continue; most = letters.size();
				best = {}; best.font = f; best.x = letters[0].x; best.y = y; best.w = end - best.x; best.h = font.h; best.colour = c; best.shade = best.light = -1; end = best.x; int shades[256] = {}, n = 0;
				for (auto &q : letters) { const Glyph &g = font.glyphs[q.glyph]; if (q.x - end >= 4) best.text.push_back(' '); best.text.push_back((u8)g.code); end = q.x + g.w; for (int i = 0; i < g.w; i++) for (int j = 0; j < font.h; j++) if (const int o = (y + j + 1) * w + q.x + i + 1; g.columns[i] >> j & 1 && y + j + 1 < b && px[o] != c) shades[px[o]]++, n++; }
				if (const int m = (int)(std::max_element(shades, shades + 256) - shades); n && shades[m] * 10 >= n * 8) best.shade = m;
			}
			const int from = y; if (most > 1) y += best.h - 1;
			for (int q = from; q <= y; q++) for (int x = l; x < r; x++) below[x] &= ~(1u << (q & 31));
			if (most < 2) continue;
			tidy(best.text); for (int i = 0; i < 6; i++) if (const int q = i < 3 ? c : best.shade; q >= 0) best.rgb[i] = (u8)(palette[3 * q + i % 3] * 255 / 63);
			best.front.assign((best.w + 2 * M) * (best.h + 2 * M), 0); out.push_back(std::move(best));
		}
		return out;
	}
	const std::vector<u8> &ink() const { return ink_; } // 1 for each pixel of the last picture that was a letter, or its shade, and was taken out

	// Replaces the text in the picture by what is behind it, for which the icons know the backgrounds of the menus.
	std::vector<Run> take(std::vector<u8> &px, int w, int h, const Icons &icons, const u8 *palette) {
		std::vector<Run> out; if (fonts_.empty() || w != 640 || h != 480) { known_.clear(); last_.clear(); ink_.clear(); return out; }
		w_ = w; h_ = h; std::vector<Span> changed(h); bool any = false; // from where to where each row differs
		for (int y = 0; y < h; y++) {
			if (last_.empty()) { changed[y] = { 0, w }; any = true; continue; }
			const u8 *p = &last_[y * w], *q = &px[y * w]; if (!memcmp(p, q, w)) continue;
			int l = 0, r = w; while (p[l] == q[l]) l++; while (p[r - 1] == q[r - 1]) r--; changed[y] = { l, r }; any = true;
		}
		last_ = px; std::vector<Known> now, old;
		for (auto &k : known_) { // text that has room for another letter or space next to it counts as touched
			const int R = 24; bool same = true; for (int y = std::max(0, k.r.y - M); same && y < std::min(h, k.r.y + k.r.h + M); y++) same = changed[y].l >= k.r.x + k.r.w + R || changed[y].r <= k.r.x - R; (same ? now : old).push_back(std::move(k));
		}
		for (auto &k : old) for (int y = k.r.y; y < k.r.y + k.r.h; y++) { Span &c = changed[y]; c = c.l < c.r ? Span{ std::min(c.l, k.r.x), std::max(c.r, k.r.x + k.r.w) } : Span{ k.r.x, k.r.x + k.r.w }; }
		if (any) search(changed, old, now, icons);
		ink_.assign(px.size(), 0); known_ = std::move(now); for (auto &k : known_) { put(k, px); out.push_back(k.r); out.back().front = k.front; for (int i = 0; i < 9; i++) { int c = i < 3 ? k.r.colour : i < 6 ? k.r.shade : k.r.light; if (c >= 0) out.back().rgb[i] = (u8)(palette[3 * c + i % 3] * 255 / 63); } }
		return out;
	}

private:
	struct Glyph { int code = 0, w = 0, ink = 0, first = 0, top = 0; std::vector<u32> columns; };
	struct Font { int h = 0, space = 0; std::vector<Glyph> glyphs; }; struct Start { int font, glyph; u32 column; int h; std::vector<std::pair<int, int>> some; }; // some: a few more pixels to look at first
	struct Span { int l = 1 << 20, r = -1; }; struct Letter { int glyph, x; }; struct Known { Run r; std::vector<Letter> letters; std::vector<u8> ink, behind, front; }; // ink: 1 the letters, 2 their shade, 3 their light
	std::vector<Font> fonts_; std::vector<std::vector<Start>> starts_; std::vector<Known> known_; std::vector<u8> last_, ink_; int w_ = 0, h_ = 0;
	static constexpr int POINTER_W = 26, POINTER_H = 34;
	static bool letter(int c) { return (c >= '0' && c <= '9') || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || c >= 128; }
	static int start(const Glyph &g) { int k = g.columns[g.first] >> g.top & 255; for (int i = 1; i < 4; i++) if (g.first + i < g.w) k |= (g.columns[g.first + i] >> g.top & 1) << (7 + i); return k; }
	static std::vector<std::pair<int, int>> some(const Glyph &g) { std::vector<std::pair<int, int>> r; for (int x = g.w - 1; x > g.first && r.size() < 6; x -= std::max(1, g.w / 4)) for (int y = 0, n = 0; y < 32 && n < 2; y++) if (g.columns[x] >> y & 1) r.push_back({ x - g.first, y - g.top }), n++, y += 3; return r; }
	int at(int x, int y) const { return x < 0 || y < 0 || x >= w_ || y >= h_ ? -1 : last_[y * w_ + x]; }
	u32 column(int x, int y, int h, int c) const { u32 m = 0; for (int j = 0; j < h; j++) if (at(x, y + j) == c) m |= 1u << j; return m; }
	bool fits(const Glyph &g, int x, int y, int h, int c) const {
		if (x < 0 || x + g.w > w_ || y < 0 || y + h > h_) return false;
		for (int i = 0; i < g.w; i++) if (column(x + i, y, h, c) != g.columns[i]) return false;
		return !column(x - 1, y, h, c) && !column(x + g.w, y, h, c);
	}

	void search(const std::vector<Span> &changed, std::vector<Known> &old, std::vector<Known> &now, const Icons &icons) {
		std::vector<Known> found; std::vector<char> used(last_.size()); int tall = 0; for (auto &f : fonts_) tall = std::max(tall, f.h);
		for (auto &k : now) mark(k, used);
		for (int y = 0; y + 5 < h_; y++) {
			Span near; for (int i = std::max(0, y - tall); i < std::min(h_, y + tall); i++) near.l = std::min(near.l, changed[i].l), near.r = std::max(near.r, changed[i].r);
			const u8 *p = &last_[y * w_];
			for (int x = std::max(0, near.l - 32); x < std::min(w_ - 4, near.r + 1); x++) {
				int c = p[x]; if ((x && p[x - 1] == c) || (y && p[x - w_] == c) || used[y * w_ + x]) continue;
				int k = 1; for (int i = 1; i < 8 && y + i < h_; i++) k |= (p[x + i * w_] == c) << i;
				for (int i = 1; i < 4; i++) k |= (p[x + i] == c) << (7 + i);
				if (starts_[k].empty()) continue; int down = std::min(32, h_ - y); u32 m = k & 255; for (int i = 8; i < down; i++) m |= (u32)(p[x + i * w_] == c) << i;
				for (auto &s : starts_[k]) {
					if ((s.h < 32 ? m & ((1u << s.h) - 1) : m) != s.column || std::any_of(s.some.begin(), s.some.end(), [&](auto &q) { return at(x + q.first, y + q.second) != c; })) continue; int f = s.font, i = s.glyph;
					const Glyph &g = fonts_[f].glyphs[i]; if (!fits(g, x - g.first, y - g.top, fonts_[f].h, c)) continue;
					Known n = read(f, i, x - g.first, y - g.top, c); mark(n, used); found.push_back(std::move(n)); goto next;
				}
			next:;
			}
		}
		// Things in the picture may look like a letter or two by chance. Real text has several, or looks the same as other text.
		std::vector<const Run *> sure; auto same = [](const Run &a, const Run &b) { return a.font == b.font && a.colour == b.colour && a.shade == b.shade && a.light == b.light; };
		auto certain = [&](const Known &k) { std::vector<int> kinds; for (auto &l : k.letters) { auto &g = fonts_[k.r.font].glyphs[l.glyph]; if (letter(g.code) && g.ink >= 9) if (std::find(kinds.begin(), kinds.end(), g.code) == kinds.end()) kinds.push_back(g.code); } return kinds.size() >= 3 || (k.r.shade >= 0 && kinds.size() >= 2); };
		for (auto *l : { &now, &old, &found }) for (auto &k : *l) if (l != &found || certain(k)) sure.push_back(&k.r);
		std::vector<Known> good; for (auto &k : found) if (std::any_of(sure.begin(), sure.end(), [&](const Run *r) { return same(*r, k.r); })) good.push_back(k);
		// The pointer may hide a part of what was there before.
		for (auto &o : old) {
			auto within = [&](const Known &n) { return n.r.y == o.r.y && n.r.font == o.r.font && n.r.colour == o.r.colour && std::all_of(n.letters.begin(), n.letters.end(), [&](const Letter &l) { return std::any_of(o.letters.begin(), o.letters.end(), [&](const Letter &m) { return m.x == l.x && m.glyph == l.glyph; }); }); };
			auto touches = [&](const Known &n) { return n.r.x < o.r.x + o.r.w && o.r.x < n.r.x + n.r.w && n.r.y < o.r.y + o.r.h && o.r.y < n.r.y + n.r.h; };
			int parts = 0, letters = 0; bool other = false; for (auto &n : good) if (touches(n)) { if (within(n)) parts++, letters += (int)n.letters.size(); else other = true; }
			if (other || !small(o)) continue;
			if (parts == 1 && letters == (int)o.letters.size()) continue; // nothing is in front: what is behind it may be new
			if (!parts && !visible(o)) continue;
			good.erase(std::remove_if(good.begin(), good.end(), [&](const Known &n) { return touches(n); }), good.end()); cover(o); now.push_back(std::move(o)); o.letters.clear();
		}
		for (auto &k : good) { background(k, icons); now.push_back(std::move(k)); }
	}

	static void tidy(std::vector<u8> &t) {
		for (size_t j = 0; j < t.size(); j++) if (t[j] == '0' || t[j] == 'O') { // the same picture
			auto digit = [&](size_t q) { return q < t.size() && ((t[q] >= '1' && t[q] <= '9') || t[q] == '%' || (q < j && t[q] == '0')); }; auto mark = [&](size_t q) { return q < t.size() && (t[q] == '.' || t[q] == ',' || t[q] == ':' || t[q] == '0'); };
			bool number = digit(j - 1) || digit(j + 1) || (mark(j + 1) && digit(j + 2)) || (mark(j - 1) && digit(j - 2)) || ((j + 1 == t.size() || t[j + 1] == ' ') && (!j || t[j - 1] == ' ' || t[j - 1] == '0')); t[j] = number ? '0' : 'O';
		}
	}
	// All of the text in a row that has the letter i at x.
	Known read(int f, int i, int x, int y, int c) const {
		const Font &font = fonts_[f]; Known k; k.letters.push_back({ i, x });
		std::vector<long long> seen(w_ + 2, -1); auto col = [&](int q) { auto &v = seen[q + 1]; if (v < 0) v = column(q, y, font.h, c); return (u32)v; }; // the columns of this row, looked at once
		auto same = [&](const Glyph &g, int l) { if (l < 0 || l + g.w > w_ || col(l - 1) || col(l + g.w)) return false; for (int q = 0; q < g.w; q++) if (col(l + q) != g.columns[q]) return false; return true; };
		for (int side : { -1, 1 }) for (bool more = true; more;) {
			more = false; const Letter &e = side < 0 ? k.letters.front() : k.letters.back(); int edge = side < 0 ? e.x : e.x + font.glyphs[e.glyph].w;
			for (int gap = 0; gap <= font.space + 4 && !more; gap++) for (int g = 0; g < (int)font.glyphs.size() && !more; g++) {
				int l = side < 0 ? edge - gap - font.glyphs[g].w : edge + gap;
				if (!same(font.glyphs[g], l)) continue;
				// Empty columns belong to the letter: the one that has them is taken first.
				k.letters.insert(side < 0 ? k.letters.begin() : k.letters.end(), Letter{ g, l }); more = true;
			}
		}
		Run &r = k.r; r.font = f; r.colour = c; r.x = k.letters.front().x; r.y = y; r.h = font.h; r.w = k.letters.back().x + font.glyphs[k.letters.back().glyph].w - r.x;
		int end = r.x; for (auto &l : k.letters) { int gap = l.x - end; if (&l != &k.letters[0] && gap >= 4) r.text.push_back(' '); r.text.push_back((u8)font.glyphs[l.glyph].code); end = l.x + font.glyphs[l.glyph].w; }
		tidy(r.text);
		int w = r.w + 2 * M, h = r.h + 2 * M; k.ink.assign(w * h, 0); for (auto &l : k.letters) { auto &g = font.glyphs[l.glyph]; for (int a = 0; a < g.w; a++) for (int b = 0; b < font.h; b++) if (g.columns[a] >> b & 1) k.ink[(b + M) * w + l.x - r.x + a + M] = 1; }
		auto beside = [&](int d, int but) { int n[256] = {}, all = 0; for (int b = 1; b < h - 1; b++) for (int a = 1; a < w - 1; a++) if (k.ink[b * w + a] == 1 && k.ink[(b + d) * w + a + d] != 1) { int q = at(r.x - M + a + d, r.y - M + b + d); if (q >= 0 && q != but) n[q]++; if (q != but) all++; }
			int m = (int)(std::max_element(n, n + 256) - n); return all && n[m] * 10 >= all * 9 ? m : -1; };
		r.shade = beside(1, -1); r.light = r.shade < 0 ? -1 : beside(-1, r.shade);
		for (int kind : { 2, 3 }) if ((kind == 2 ? r.shade : r.light) >= 0) for (int b = 1; b < h - 1; b++) for (int a = 1; a < w - 1; a++) { int d = kind == 2 ? 1 : -1; if (k.ink[b * w + a] == 1 && !k.ink[(b + d) * w + a + d]) k.ink[(b + d) * w + a + d] = (u8)kind; }
		return k;
	}
	void mark(const Known &k, std::vector<char> &used) const { int w = k.r.w + 2 * M; for (int i = 0; i < (int)k.ink.size(); i++) if (k.ink[i] == 1) used[(k.r.y - M + i / w) * w_ + k.r.x - M + i % w] = 1; }
	int expected(const Known &k, int i) const { return k.ink[i] == 1 ? k.r.colour : k.ink[i] == 2 ? k.r.shade : k.ink[i] == 3 ? k.r.light : k.behind[i]; }

	// Whether no more than the pointer is in front of it.
	bool small(const Known &k) const {
		int w = k.r.w + 2 * M, x0 = 999, y0 = 999, x1 = -1, y1 = -1;
		for (int i = 0; i < (int)k.ink.size(); i++) if (k.ink[i] == 1 && at(k.r.x - M + i % w, k.r.y - M + i / w) != k.r.colour) x0 = std::min(x0, i % w), x1 = std::max(x1, i % w), y0 = std::min(y0, i / w), y1 = std::max(y1, i / w);
		if (x1 < 0) return true;
		if (x1 - x0 >= POINTER_W || y1 - y0 >= POINTER_H) return false;
		// With another page around the letters that are still there, they are only the same by chance.
		int other = 0, near = 0; for (int i = 0; i < (int)k.ink.size(); i++) if (!k.ink[i] && (i % w < x0 - 6 || i % w > x1 + 6)) near++, other += at(k.r.x - M + i % w, k.r.y - M + i / w) != k.behind[i];
		if (near >= 40 && other * 2 > near) return false;
		// Letters that were erased leave only the background.
		int n = 0, all = 0; for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) if (!k.ink[y * w + x]) all++, n += at(k.r.x - M + x, k.r.y - M + y) != k.behind[y * w + x];
		return n * 5 >= all;
	}
	bool visible(const Known &k) const { int n = 0, all = 0; for (int i = 0, w = k.r.w + 2 * M; i < (int)k.ink.size(); i++) if (k.ink[i] == 1) all++, n += at(k.r.x - M + i % w, k.r.y - M + i / w) == k.r.colour; return n * 4 >= all; }
	void cover(Known &k) const {
		int w = k.r.w + 2 * M, h = k.r.h + 2 * M; std::vector<u8> f(w * h); for (int i = 0; i < w * h; i++) { int q = at(k.r.x - M + i % w, k.r.y - M + i / w); f[i] = q >= 0 && q != expected(k, i); }
		k.front = f; for (int y = 1; y < h - 1; y++) for (int x = 1; x < w - 1; x++) { const u8 *q = &f[y * w + x]; if (!*q && q[-1] + q[1] + q[-w] + q[w] >= 3) k.front[y * w + x] = 1; }
	}

	// What is behind the letters: the background of the menu, or else something like what is next to them.
	void background(Known &k, const Icons &icons) const {
		int w = k.r.w + 2 * M, h = k.r.h + 2 * M; k.front.assign(w * h, 0); k.behind.assign(w * h, 0); std::vector<int> v(w * h); for (int i = 0; i < w * h; i++) v[i] = k.ink[i] ? -1 : at(k.r.x - M + i % w, k.r.y - M + i / w);
		if (auto g = icons.under(k.r.x - M, k.r.y - M, w, h, v)) { for (int i = 0; i < w * h; i++) k.behind[i] = k.ink[i] ? g(i % w, i / w) : (u8)std::max(0, v[i]); return; }
		u32 seed = 1;
		for (bool more = true; more;) {
			more = false; std::vector<int> next = v;
			for (int i = 0; i < w * h; i++) if (v[i] < 0 && k.ink[i]) {
				int near[4], n = 0, x = i % w, y = i / w; if (x && v[i - 1] >= 0) near[n++] = v[i - 1]; if (x < w - 1 && v[i + 1] >= 0) near[n++] = v[i + 1]; if (y && v[i - w] >= 0) near[n++] = v[i - w]; if (y < h - 1 && v[i + w] >= 0) near[n++] = v[i + w];
				if (n) seed = seed * 1103515245 + 12345, next[i] = near[(seed >> 16) % n], more = true;
			}
			v = next;
		}
		for (int i = 0; i < w * h; i++) k.behind[i] = (u8)std::max(0, v[i]);
	}
	void put(const Known &k, std::vector<u8> &px) { int w = k.r.w + 2 * M; for (int i = 0; i < (int)k.ink.size(); i++) if (k.ink[i] && !k.front[i]) { int x = k.r.x - M + i % w, y = k.r.y - M + i / w; if (x >= 0 && y >= 0 && x < w_ && y < h_) px[y * w_ + x] = k.behind[i], ink_[y * w_ + x] = 1; } }
};
