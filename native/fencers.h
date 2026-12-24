// The two of a sword fight for "New graphics", after painter.gd has painted a picture of the player's own files at four times its size: small holes are closed, the blade
// is found and taken out (the port draws a new one), and the round forms are worked out, so that the light of the hour can fall on them. After soft() in the first tries.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <random>
#include <vector>

struct Fencer {
	using u8 = uint8_t;
	static constexpr int K = 4;  // pixels for each of the original
	static constexpr float TALL = 1.2f;  // a pixel of the original is so much higher than wide
	int w = 0, h = 0;
	std::vector<u8> rgba;  // the painting without its blade
	std::vector<u8> form;  // at half its size: where the surface looks (right, down; 128 is straight at us), how much of the light falls on it, 255
	float blade[4] = {}; bool found = false;  // hilt and point, in pixels of the original
	int left = 0, top = 0, right = 0, bottom = 0;  // where there is anything

	typedef std::vector<float> Map; typedef std::vector<u8> Mask;

	// How far each place with inside[i] is from the nearest one without; the outside of the picture counts for nothing.
	static Map distance(const Mask &inside, int w, int h) {
		const float FAR = 1e12f; Map d(inside.size()); for (size_t i = 0; i < d.size(); i++) d[i] = inside[i] ? FAR : 0;
		std::vector<float> f, z; std::vector<int> v;
		auto line = [&](float *p, int n, int step) {
			f.resize(n); z.resize(n + 1); v.resize(n); for (int i = 0; i < n; i++) f[i] = p[i * step]; int k = 0; v[0] = 0; z[0] = -FAR; z[1] = FAR;
			for (int q = 1; q < n; q++) {
				float s; for (;;) { s = ((f[q] + (float)q * q) - (f[v[k]] + (float)v[k] * v[k])) / (2.f * (q - v[k])); if (s > z[k] || !k) break; k--; }
				if (s <= z[k]) { v[0] = q; z[1] = FAR; continue; } k++; v[k] = q; z[k] = s; z[k + 1] = FAR;
			}
			k = 0; for (int q = 0; q < n; q++) { while (z[k + 1] < q) k++; p[q * step] = (float)(q - v[k]) * (q - v[k]) + f[v[k]]; }
		};
		for (int x = 0; x < w; x++) line(&d[x], h, w); for (int y = 0; y < h; y++) line(&d[(size_t)y * w], w, 1);
		for (float &x : d) x = std::sqrt(std::min(x, 1e8f)); return d;
	}
	static void blur(Map &a, int w, int h, float across, float down) {
		for (int way = 0; way < 2; way++) {
			const float s = way ? down : across; const int r = (int)(s * 3 + 0.5f); if (r < 1) continue; std::vector<float> g(2 * r + 1), t(way ? h : w); float sum = 0;
			for (int i = -r; i <= r; i++) sum += g[i + r] = std::exp(-0.5f * i * i / (s * s)); for (float &x : g) x /= sum;
			const int n = way ? h : w, step = way ? w : 1, lines = way ? w : h, next = way ? 1 : w;
			for (int l = 0; l < lines; l++) { float *p = &a[(size_t)l * next]; for (int i = 0; i < n; i++) { float v = 0; for (int k = -r; k <= r; k++) v += g[k + r] * p[(size_t)std::clamp(i + k, 0, n - 1) * step]; t[i] = v; } for (int i = 0; i < n; i++) p[(size_t)i * step] = t[i]; }
		}
	}
	// Numbers of the pieces of a mask, from 1; joined at the sides, and with corners at those too.
	static std::vector<int> pieces(const Mask &m, int w, int h, bool corners, std::vector<int> &sizes) {
		std::vector<int> l(m.size()), todo; sizes.assign(1, 0);
		for (int i = 0; i < w * h; i++) if (m[i] && !l[i]) {
			const int n = (int)sizes.size(); sizes.push_back(0); todo.assign(1, i); l[i] = n;
			while (!todo.empty()) {
				const int at = todo.back(), x = at % w, y = at / w; todo.pop_back(); sizes[n]++;
				for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) if ((corners || !dx || !dy) && x + dx >= 0 && x + dx < w && y + dy >= 0 && y + dy < h) { const int q = at + dy * w + dx; if (m[q] && !l[q]) l[q] = n, todo.push_back(q); }
			}
		}
		return l;
	}
	static Mask not_(const Mask &m) { Mask o(m.size()); for (size_t i = 0; i < m.size(); i++) o[i] = !m[i]; return o; }
	static Mask nearer(const Map &d, float r) { Mask o(d.size()); for (size_t i = 0; i < d.size(); i++) o[i] = d[i] <= r; return o; }
	static Mask farther(const Map &d, float r) { Mask o(d.size()); for (size_t i = 0; i < d.size(); i++) o[i] = d[i] > r; return o; }
	// Without what is thinner than twice r.
	static Mask opened(const Mask &m, int w, int h, float r) { return nearer(distance(not_(farther(distance(m, w, h), r)), w, h), r); }

	void close_holes(int most) {
		Mask empty(w * h); for (int i = 0; i < w * h; i++) empty[i] = rgba[4 * i + 3] < 128; std::vector<int> sizes; const auto l = pieces(empty, w, h, false, sizes); std::vector<std::vector<int>> spots(sizes.size());
		for (int i = 0; i < w * h; i++) if (l[i] && sizes[l[i]] < most) spots[l[i]].push_back(i);
		for (auto &spot : spots) if (!spot.empty()) {
			long sum[3] = {}, n = 0; std::vector<int> fill; for (int at : spot) for (int dy = -5; dy <= 5; dy++) for (int dx = -5; dx <= 5; dx++) {
				const int x = at % w + dx, y = at / w + dy, d = std::abs(dx) + std::abs(dy); if (x < 0 || y < 0 || x >= w || y >= h || d > 5) continue; const int q = y * w + x;
				if (d <= 2) fill.push_back(q); else if (l[q] != l[at] && rgba[4 * q + 3] > 200) { for (int c = 0; c < 3; c++) sum[c] += rgba[4 * q + c]; n++; }
			}
			if (n) for (int q : fill) if (rgba[4 * q + 3] < 250) { for (int c = 0; c < 3; c++) rgba[4 * q + c] = (u8)(sum[c] / n); rgba[4 * q + 3] = 255; }
		}
	}

	Mask body; // all but what is thin
	// The blade is the longest thin and straight thing in the picture.
	void find_blade(const Mask &a) {
		const Map d = distance(a, w, h); const Mask core = farther(d, 2.6f * K); body = nearer(distance(not_(core), w, h), 2.6f * K + 2);
		Mask thin(w * h); for (int i = 0; i < w * h; i++) thin[i] = a[i] && !body[i];
		std::vector<int> sizes; const auto l = pieces(nearer(distance(not_(thin), w, h), 6), w, h, true, sizes); std::vector<std::vector<std::pair<float, float>>> parts(sizes.size());
		for (int i = 0; i < w * h; i++) if (thin[i]) parts[l[i]].push_back({ (float)(i % w), (float)(i / w) * TALL });
		float best = 0, line[4] = {};
		for (auto &q : parts) {
			if (q.size() < 30 * K) continue;
			double cx = 0, cy = 0, xx = 0, xy = 0, yy = 0; for (auto &p : q) cx += p.first, cy += p.second; cx /= q.size(); cy /= q.size(); for (auto &p : q) xx += (p.first - cx) * (p.first - cx), xy += (p.first - cx) * (p.second - cy), yy += (p.second - cy) * (p.second - cy);
			double turn = 0.5 * std::atan2(2 * xy, xx - yy), ex = std::cos(turn), ey = std::sin(turn); std::vector<float> t(q.size()), o(q.size()), s;
			auto measure = [&] { for (size_t i = 0; i < q.size(); i++) { const double x = q[i].first - cx, y = q[i].second - cy; t[i] = (float)(x * ex + y * ey); o[i] = (float)(-x * ey + y * ex); } }; auto at = [&](std::vector<float> v, double part) { const size_t n = std::min(v.size() - 1, (size_t)(part * (v.size() - 1) + 0.5)); std::nth_element(v.begin(), v.begin() + n, v.end()); return v[n]; };
			measure(); if (at(t, 0.99) - at(t, 0.01) < 22 * K) continue;
			for (int round = 0; round < 4; round++) { // a straight line through most of it, without the parts of the hilt
				const float middle = at(o, 0.5); double n = 0, st = 0, so = 0, stt = 0, sto = 0; for (size_t i = 0; i < q.size(); i++) if (std::fabs(o[i] - middle) < 1.6f * K) n++, st += t[i], so += o[i], stt += (double)t[i] * t[i], sto += (double)t[i] * o[i];
				const double det = n * stt - st * st, slope = det ? (n * sto - st * so) / det : 0, up = n ? (so - slope * st) / n : 0; cx += -ey * up; cy += ex * up; const double nx = ex - ey * slope, ny = ey + ex * slope, len = std::hypot(nx, ny); ex = nx / len; ey = ny / len; measure();
			}
			s.clear(); for (size_t i = 0; i < q.size(); i++) if (std::fabs(o[i]) < 1.5f * K) s.push_back(t[i]); const float good = (float)s.size() / q.size(); if (good <= 0.7f) continue;
			const float lo = at(s, 0.005), hi = at(s, 0.995), length = (hi - lo) * good; if (length > best) best = length, line[0] = (float)(cx + ex * lo), line[1] = (float)(cy + ey * lo), line[2] = (float)(cx + ex * hi), line[3] = (float)(cy + ey * hi);
		}
		if (best <= 0) return; float far[2] = { 1e9f, 1e9f };
		for (int i = 0; i < w * h; i += 7) if (core[i]) for (int e = 0; e < 2; e++) far[e] = std::min(far[e], (float)std::hypot(i % w - line[2 * e], (float)(i / w) - line[2 * e + 1] / TALL));
		const int hilt = far[0] <= far[1] ? 0 : 1; for (int e = 0; e < 2; e++) { const int from = e ? 1 - hilt : hilt; blade[2 * e] = line[2 * from] / K; blade[2 * e + 1] = line[2 * from + 1] / TALL / K; } found = true;
	}
	void take_blade(bool in_front) {
		const float px = blade[0] * K, py = blade[1] * K, dx = blade[2] * K - px, dy = (blade[3] * K - py) * TALL, len = std::hypot(dx, dy); if (len < 1) return;
		for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
			const float X = x + 0.5f - px, Y = (y + 0.5f - py) * TALL, t = (X * dx + Y * dy) / len / len, s = (Y * dx - X * dy) / len; const size_t i = (size_t)y * w + x; if (t > 0.02f && t < 1.08f && std::fabs(s) < 3.4f * K && !body[i]) rgba[4 * i + 3] = 0;
		}
		if (in_front) { // over the man there comes what is at both sides of it
			const std::vector<u8> was = rgba; const float R = 2.4f * K, from = 3.f * K / len;
			for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
				const float X = x + 0.5f - px, Y = (y + 0.5f - py) * TALL, t = (X * dx + Y * dy) / len / len, s = (Y * dx - X * dy) / len; const size_t i = (size_t)y * w + x; if (t < from || t > 1.04f || std::fabs(s) > R || !body[i]) continue;
				float sum[3] = {}, all = 0;
				for (int side = -1; side <= 1; side += 2) for (int k = 0; k < 3; k++) {
					const float o = side * (R + 1.5f + k), xs = px + t * dx - o * dy / len, ys = py + (t * dy + o * dx / len) / TALL; const int q = (int)std::floor(xs), l = (int)std::floor(ys); if (q < 0 || l < 0 || q >= w || l >= h) continue;
					const size_t at = (size_t)l * w + q; if (was[4 * at + 3] < 200 || !body[at]) continue; const float g = 0.5f + side * s / R * 0.5f + 0.02f; for (int c = 0; c < 3; c++) sum[c] += g * was[4 * at + c]; all += g;
				}
				if (all > 0) for (int c = 0; c < 3; c++) rgba[4 * i + c] = (u8)std::lround(sum[c] / all); if (all <= 0) rgba[4 * i + 3] = 0;
			}
		}
		// what is left of it in small pieces
		Mask a(w * h); for (int i = 0; i < w * h; i++) a[i] = rgba[4 * i + 3] > 0; std::vector<int> sizes; const auto l = pieces(a, w, h, true, sizes); for (int i = 0; i < w * h; i++) if (l[i] && sizes[l[i]] < 60) rgba[4 * i + 3] = 0;
	}

	// Rough parts by colour: 1 black, 2 linen, 3 skin, 4 and more the hue of the cloth.
	static int part(float r, float g, float b) {
		const float mx = std::max({ r, g, b }), mn = std::min({ r, g, b }), sat = (mx - mn) / std::max(mx, 1e-3f), d = std::max(mx - mn, 1e-4f); float hue = mx == r ? (g - b) / d : mx == g ? (b - r) / d + 2 : (r - g) / d + 4; if (hue < 0) hue += 6;
		if (mx > 0.62f && sat >= 0.25f && sat < 0.75f && hue < 0.95f) return 3; if (mx < 0.20f) return 1; if (sat < 0.35f && mx > 0.55f) return 2; return 4 + (int)(hue * 2);
	}
	void make_form(const Mask &whole) {
		const int W = w / 2, H = h / 2; const float half = 0.5f; Mask a(W * H); std::vector<u8> small(3 * W * H), k(W * H);
		for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { const int i = y * W + x, q = 2 * y * w + 2 * x; a[i] = whole[q] + whole[q + 1] + whole[q + w] + whole[q + w + 1] > 1; for (int c = 0; c < 3; c++) small[3 * i + c] = (u8)((rgba[4 * q + c] + rgba[4 * (q + 1) + c] + rgba[4 * (q + w) + c] + rgba[4 * (q + w + 1) + c]) / 4); }
		for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { // the middle one of 3x3
			float m[3]; for (int c = 0; c < 3; c++) { u8 v[9]; int n = 0; for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) v[n++] = small[3 * (std::clamp(y + dy, 0, H - 1) * W + std::clamp(x + dx, 0, W - 1)) + c]; std::nth_element(v, v + 4, v + 9); m[c] = v[4] / 255.f; }
			k[y * W + x] = (u8)part(m[0], m[1], m[2]);
		}
		const Mask m = opened(a, W, H, 3.5f * half); Map high(W * H); const Map ds = distance(m, W, H); auto round_ = [](float d, float r) { const float t = 1 - std::min(d / r, 1.f); return r * std::sqrt(std::max(0.f, 1 - t * t)); };
		for (int i = 0; i < W * H; i++) high[i] = round_(ds[i], 52 * half);
		for (int q = 1; q < 16; q++) {
			Mask z(W * H); int n = 0; for (int i = 0; i < W * H; i++) n += z[i] = k[i] == q && m[i]; if (n < 375) continue; z = opened(z, W, H, 2 * half); const Map e = distance(z, W, H); for (int i = 0; i < W * H; i++) if (z[i]) high[i] += round_(e[i], 30 * half) * 0.5f;
		}
		std::mt19937 dice(0); std::normal_distribution<float> normal; Map folds(W * H), cloth(W * H), skin(W * H), on(W * H); for (float &x : folds) x = normal(dice); blur(folds, W, H, 12 * half, 30 * half); double sum = 0; for (float x : folds) sum += (double)x * x; const float by = (float)(1 / std::sqrt(sum / (W * H) + 1e-12));
		for (int i = 0; i < W * H; i++) cloth[i] = k[i] >= 4, skin[i] = k[i] == 3, on[i] = m[i]; blur(cloth, W, H, 4 * half, 4 * half); blur(skin, W, H, 3 * half, 3 * half); blur(on, W, H, 2 * half, 2 * half); blur(high, W, H, 6 * half, 6 * half); for (int i = 0; i < W * H; i++) high[i] += cloth[i] * folds[i] * by * 1.6f * half;
		form.resize(4 * W * H); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
			const int i = y * W + x; const float gx = (high[y * W + std::min(x + 1, W - 1)] - high[y * W + std::max(x - 1, 0)]) / 2, gy = (high[std::min(y + 1, H - 1) * W + x] - high[std::max(y - 1, 0) * W + x]) / 2, nz = 1 / std::sqrt(1 + gx * gx + gy * gy);
			form[4 * i] = (u8)std::lround(128 - gx * nz * 127); form[4 * i + 1] = (u8)std::lround(128 - gy * nz * 127); form[4 * i + 2] = (u8)std::lround(255 * std::clamp(on[i] * (1 - 0.75f * skin[i]), 0.f, 1.f)); form[4 * i + 3] = 255;
		}
	}

	// known: hilt and point in pixels of the original, instead of looking for them; how: 0 look for the blade, 1 it is known, 2 there is none, or it stays as it is painted, 3 it is known and in front of the man
	Fencer(const u8 *pixels, int w_, int h_, int how, const float *known) : w(w_ & ~1), h(h_ & ~1), rgba((size_t)w * h * 4) {
		for (int y = 0; y < h; y++) memcpy(&rgba[(size_t)y * w * 4], pixels + (size_t)y * w_ * 4, w * 4);
		if (w < 16 || h < 16) { w = h = 16; rgba.assign(1024, 0); } // an empty one
		close_holes(90); Mask a(w * h); for (int i = 0; i < w * h; i++) a[i] = rgba[4 * i + 3] >= 128;
		if (how != 2) { find_blade(a); if (how) memcpy(blade, known, sizeof blade), found = true; if (found) take_blade(how == 3); }
		make_form(a); left = w; top = h; for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (rgba[4 * ((size_t)y * w + x) + 3]) left = std::min(left, x), right = std::max(right, x + 1), top = std::min(top, y), bottom = std::max(bottom, y + 1);
		left = std::max(left - 8, 0) & ~7; top = std::max(top - 8, 0) & ~7; right = std::min((right + 15) & ~7, w); bottom = std::min((bottom + 15) & ~7, h); if (right <= left || bottom <= top) left = top = 0, right = bottom = 16;
	}
	// 4 numbers of 32 bits: left, top, width and height of the part with something in it; the blade as 4 fractions, 0 if there is none; its pixels, and those of the form, which has half the size.
	std::vector<u8> all() const {
		const int W = right - left, H = bottom - top; std::vector<u8> o(32 + (size_t)W * H * 5); const int n[4] = { left, top, W, H }; memcpy(&o[0], n, 16); if (found) memcpy(&o[16], blade, 16); u8 *p = &o[32];
		for (int y = top; y < bottom; y++, p += 4 * W) memcpy(p, &rgba[4 * ((size_t)y * w + left)], 4 * W); if (!form.empty()) for (int y = top / 2; y < bottom / 2; y++, p += 2 * W) memcpy(p, &form[4 * ((size_t)y * (w / 2) + left / 2)], 2 * W); return o;
	}
};
