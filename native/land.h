// The land of "New graphics": makes the ground out of a map of the original (docs/formats.md, LAND.RES). A place of the map is 32.4 m wide in the world of the
// new ships and gets 4x4 points, and the ground between the original's heights gets ridges, gullies and small unevenness. The same map always gives the same
// ground.
#pragma once
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <functional>
#include <thread>
#include <vector>

class Ground {
	using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t;
public:
	static constexpr int PLACES = 800, FINE = 4, N = PLACES * FINE, COVER = N / 2; static constexpr float PLACE = 32.4f, STEP = PLACE / FINE; // metres
	// How it looks: how rough, hilly, high and steep at the sea it is; how much wood there is, from and up to which height in metres; where the beach ends.
	struct Look { float rough = 1, hills = 1, peaks = 1, cliffs = 0, wood = 0.5f, wood_from = 5, wood_to = 1e5f, beach = 2; };
	struct Spot { float x, z, radius; }; // a building, in places from the north-western corner; level ground around it, in metres
	std::vector<float> height; // N x N, metres above the sea, below 0 in it
	std::vector<u8> map; // PLACES x PLACES, the original's own heights; the land begins at 40
	std::vector<u8> slope; // N x N x 2: x and z of the normal, 128 is 0
	std::vector<u8> cover; // COVER x COVER x 3: wood, everything that grows, how far away buildings are

	bool make(const u8 *d, size_t size, const Look &look, const std::vector<Spot> &spots) {
		std::vector<float> h; if (!read(d, size, h)) return false; map.assign(h.begin(), h.end());
		// Steps of the heights are smoothed away, more where one step is a high one.
		std::vector<float> soft = blurred(h, 1.2f), softer = blurred(h, 3.0f); for (size_t i = 0; i < soft.size(); i++) soft[i] += (softer[i] - soft[i]) * clip((soft[i] - 135) / 30);
		std::vector<float> first((size_t)N * N); const std::vector<Stripes> stripes = all_stripes(); height.assign((size_t)N * N, 0);
		rows(N, [&](int y) { for (int x = 0; x < N; x++) first[(size_t)y * N + x] = rise(between(soft, (x + 0.5f) / FINE - 0.5f, (y + 0.5f) / FINE - 0.5f), x, y, look); });
		rows(N, [&](int y) { for (int x = 0; x < N; x++) height[(size_t)y * N + x] = carve(first, stripes, x, y, look); });
		std::vector<float>().swap(first); std::vector<u8> free((size_t)N * N, 255); for (const Spot &s : spots) level(s, free);
		slope.assign((size_t)N * N * 2, 128); cover.assign((size_t)COVER * COVER * 3, 0);
		rows(N, [&](int y) { for (int x = 0; x < N; x++) {
			const float gx = (at(height, x + 1, y) - at(height, x - 1, y)) / (2 * STEP), gy = (at(height, x, y + 1) - at(height, x, y - 1)) / (2 * STEP), l = 1 / std::sqrt(1 + gx * gx + gy * gy); u8 *n = &slope[((size_t)y * N + x) * 2];
			n[0] = byte(0.5f - gx * l * 0.5f); n[1] = byte(0.5f - gy * l * 0.5f); if (x & 1 || y & 1) continue; u8 *c = &cover[((size_t)y / 2 * COVER + x / 2) * 3]; const float z = height[(size_t)y * N + x]; c[2] = free[(size_t)y * N + x]; if (z <= 0) continue;
			const float big = sum(x, y, 52, 3, 61) * 0.5f + 0.5f, small = sum(x, y, 11, 3, 71) * 0.5f + 0.5f, steep = std::sqrt(gx * gx + gy * gy), q = (big * 0.7f + small * 0.3f - 0.5f) * 1.9f + 0.5f;
			c[0] = byte(clip((q - 1 + look.wood) / 0.14f) * clip((z + (small - 0.5f) * 3 - look.wood_from) / 3) * (1 - clip((z * (1 + (big - 0.5f) * 0.8f) - look.wood_to) / (look.wood_to * 0.35f))) * (1 - clip((steep - 0.75f) / 0.35f)) * c[2] / 255);
			c[1] = byte(clip((z + (small - 0.5f) * 2.4f + (big - 0.5f) * 1.6f - look.beach) / 1.2f));
		} });
		return true;
	}
	// What grows on a square of so many points at a time. For each plant 16 numbers, as a MultiMesh of Godot keeps them: where it stands, then its kind, the way
	// it faces, how light it is and its size.
	static constexpr int SQUARE = 64;
	struct Sowing {
		float apart = 10, wood = 1, palms_to = 6, bushes = 0.5f, scrub = 0.2f, beach = 0.1f, bush_size = 1; // apart: metres; how much of the wood, of the edge of it, of the open land and of the beach is planted
		float coast[20] = {}, inland[20] = {}, bush[20] = {}, sand[20] = {}; // kinds and shares, until a share of 0
	};
	std::vector<float> plants(int column, int row, const Sowing &how) const {
		std::vector<float> out; if (height.empty() || column < 0 || row < 0 || column >= N / SQUARE || row >= N / SQUARE) return out;
		const float wide = SQUARE * STEP; const int n = std::max((int)(wide / how.apart), 1); const float cell = wide / n;
		auto choose = [](const float *from, float c) { int i = 0; for (; i < 18 && from[i + 3] > 0; i += 2) if ((c -= from[i + 1]) <= 0) break; return from[i]; };
		for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) {
			const int a = column * n + i, b = row * n + j; auto c = [&](int k) { return chance(a, b, 200 + k); }; const float x = column * wide + (i + 0.1f + 0.8f * c(0)) * cell, z = row * wide + (j + 0.1f + 0.8f * c(1)) * cell;
			const int px = std::min((int)(x / STEP), N - 1), pz = std::min((int)(z / STEP), N - 1); const float y = height[(size_t)pz * N + px]; const u8 *on = &cover[((size_t)pz / 2 * COVER + px / 2) * 3]; if (y < 0.8f || on[2] < 128) continue;
			const float w = on[0] / 255.0f, g = on[1] / 255.0f, r = c(2), s = c(3); float kind = -1, size = 1;
			if (w * how.wood > r + 0.05f) kind = choose(y < how.palms_to + 5 * s ? how.coast : how.inland, c(4)), size = 0.65f + 0.5f * s;
			else if (g > 0.12f && r < (g < 0.8f ? how.bushes : how.scrub)) kind = choose(how.bush, c(4)), size = (0.5f + 0.75f * s) * how.bush_size;
			else if (g > 0.02f && g < 0.6f && r > 1 - how.beach) kind = choose(how.sand, c(4)), size = 0.55f + 0.4f * s;
			if (kind >= 0) for (float v : { 1.0f, 0.0f, 0.0f, x, 0.0f, 1.0f, 0.0f, y - 0.1f, 0.0f, 0.0f, 1.0f, z, kind, c(5), 0.8f + 0.4f * c(6), size }) out.push_back(v);
		}
		return out;
	}
	float height_at(float x, float z) const { // metres from the north-western corner
		if (height.empty()) return 0; const float u = std::clamp(x / STEP - 0.5f, 0.0f, N - 1.001f), v = std::clamp(z / STEP - 0.5f, 0.0f, N - 1.001f); const int i = (int)u, j = (int)v; const float a = u - i, b = v - j;
		return (at(height, i, j) * (1 - a) + at(height, i + 1, j) * a) * (1 - b) + (at(height, i, j + 1) * (1 - a) + at(height, i + 1, j + 1) * a) * b;
	}
	// The highest point of each square of SQUARE x SQUARE points and the squares around it, so that ground deep below the sea need not be drawn.
	std::vector<float> highest() const {
		constexpr int S = N / SQUARE; std::vector<float> own((size_t)S * S, -1e9f), out(own); if (height.empty()) return {};
		rows(S, [&](int y) { for (int x = 0; x < S; x++) for (int j = 0; j < SQUARE; j++) { const float *p = &height[(size_t)(y * SQUARE + j) * N + x * SQUARE]; own[(size_t)y * S + x] = std::max(own[(size_t)y * S + x], *std::max_element(p, p + SQUARE)); } });
		for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) for (int j = std::max(y - 1, 0); j < std::min(y + 2, S); j++) for (int i = std::max(x - 1, 0); i < std::min(x + 2, S); i++) out[(size_t)y * S + x] = std::max(out[(size_t)y * S + x], own[(size_t)j * S + i]);
		return out;
	}
	static u16 half(float v) { // for the picture of the heights
		u32 b; memcpy(&b, &v, 4); const u32 sign = b >> 16 & 0x8000; const int e = (int)(b >> 23 & 255) - 112; if (e <= 0) return (u16)sign; if (e > 30) return (u16)(sign | 0x7bff); return (u16)((sign | (u32)e << 10 | (b >> 13 & 1023)) + (b >> 12 & 1));
	}
private:
	static float clip(float v) { return std::min(std::max(v, 0.0f), 1.0f); }
	static u8 byte(float v) { return (u8)(clip(v) * 255 + 0.5f); }
	static float at(const std::vector<float> &v, int x, int y) { return v[(size_t)std::clamp(y, 0, N - 1) * N + std::clamp(x, 0, N - 1)]; }
	static void rows(int n, const std::function<void(int)> &one) {
		const int hands = std::clamp((int)std::thread::hardware_concurrency(), 1, 16); std::atomic<int> next{ 0 }; std::vector<std::thread> all;
		auto work = [&] { for (int from; (from = next.fetch_add(16)) < n;) for (int y = from; y < std::min(from + 16, n); y++) one(y); };
		for (int i = 1; i < hands; i++) all.emplace_back(work); work(); for (auto &t : all) t.join();
	}
	// The heights are in the entries 100 to 199, 10x10 pictures of 80x80, run-length coded as all pictures of the original.
	static bool read(const u8 *d, size_t size, std::vector<float> &out) {
		if (size < 251 * 4) return false; out.assign((size_t)PLACES * PLACES, 0); auto num = [&](size_t i) { u32 v; memcpy(&v, d + 4 * i, 4); return (size_t)v; };
		for (int tile = 0; tile < 100; tile++) {
			size_t o = num(100 + tile) + 10, i = 0; if (o < 10 || o > size) return false;
			while (i < 6400) {
				if (o >= size) return false; const u8 c = d[o++]; const int n = c & 63; if (!n || c >= 0x80 || i + n > 6400 || o + (c & 64 ? 1 : n) > size) return false;
				for (int k = 0; k < n; k++, i++) out[(size_t)(tile / 10 * 80 + i / 80) * PLACES + tile % 10 * 80 + i % 80] = d[c & 64 ? o : o + k]; o += c & 64 ? 1 : n;
			}
		}
		// The last two rows and columns are empty in all maps.
		for (int y = 0; y < PLACES; y++) for (int x = PLACES - 2; x < PLACES; x++) out[(size_t)y * PLACES + x] = out[(size_t)y * PLACES + PLACES - 3];
		for (int y = PLACES - 2; y < PLACES; y++) memcpy(&out[(size_t)y * PLACES], &out[(size_t)(PLACES - 3) * PLACES], PLACES * 4); return true;
	}
	static std::vector<float> blurred(const std::vector<float> &v, float much) {
		const int r = (int)std::ceil(much * 3); std::vector<float> w(r + 1), a(v.size()), b(v.size()); float all = 0; for (int i = 0; i <= r; i++) all += (w[i] = std::exp(-0.5f * i * i / much / much)) * (i ? 2 : 1); for (float &x : w) x /= all;
		auto near = [](int i) { return std::clamp(i, 0, PLACES - 1); };
		rows(PLACES, [&](int y) { for (int x = 0; x < PLACES; x++) { float s = v[(size_t)y * PLACES + x] * w[0]; for (int i = 1; i <= r; i++) s += w[i] * (v[(size_t)y * PLACES + near(x - i)] + v[(size_t)y * PLACES + near(x + i)]); a[(size_t)y * PLACES + x] = s; } });
		rows(PLACES, [&](int y) { for (int x = 0; x < PLACES; x++) { float s = a[(size_t)y * PLACES + x] * w[0]; for (int i = 1; i <= r; i++) s += w[i] * (a[(size_t)near(y - i) * PLACES + x] + a[(size_t)near(y + i) * PLACES + x]); b[(size_t)y * PLACES + x] = s; } });
		return b;
	}
	static float between(const std::vector<float> &v, float x, float y) { // smooth, through the values
		const int ix = (int)std::floor(x), iy = (int)std::floor(y); const float fx = x - ix, fy = y - iy;
		auto weights = [](float t, float *w) { w[0] = ((-0.5f * t + 1) * t - 0.5f) * t; w[1] = (1.5f * t - 2.5f) * t * t + 1; w[2] = ((-1.5f * t + 2) * t + 0.5f) * t; w[3] = (0.5f * t - 0.5f) * t * t; };
		float wx[4], wy[4], r = 0; weights(fx, wx); weights(fy, wy);
		for (int j = 0; j < 4; j++) { const float *row = &v[(size_t)std::clamp(iy + j - 1, 0, PLACES - 1) * PLACES]; for (int i = 0; i < 4; i++) r += wy[j] * wx[i] * row[std::clamp(ix + i - 1, 0, PLACES - 1)]; }
		return r;
	}
	static float chance(int x, int y, int s) { u32 n = (u32)x * 374761393u + (u32)y * 668265263u + (u32)s * 1274126177u; n = (n ^ (n >> 13)) * 1274126177u; return ((n ^ (n >> 16)) & 0xffff) / 65535.0f; }
	static const float *ways() { static const std::vector<float> made = [] { std::vector<float> w(512); for (int i = 0; i < 256; i++) w[2 * i] = std::cos(i * 6.2831853f / 256), w[2 * i + 1] = std::sin(i * 6.2831853f / 256); return w; }(); return made.data(); }
	// Gradient noise, about -1 to 1; cell: in points; every seed lies turned another way.
	static float noise(float x, float y, float cell, int seed) {
		const float *way = ways(), *turn = way + 2 * ((seed * 98) & 255), u = (turn[0] * x - turn[1] * y) / cell + seed * 7.3f + 4000, v = (turn[1] * x + turn[0] * y) / cell + seed * 3.1f + 4000;
		const int ix = (int)u, iy = (int)v; const float fx = u - ix, fy = v - iy, ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10), uy = fy * fy * fy * (fy * (fy * 6 - 15) + 10);
		auto one = [&](int i, int j) { const float *g = way + 2 * (int)(chance(ix + i, iy + j, seed) * 255); return g[0] * (fx - i) + g[1] * (fy - j); };
		const float a = one(0, 0), b = one(1, 0), c = one(0, 1), d = one(1, 1), e = a + (b - a) * ux; return (e + (c + (d - c) * ux - e) * uy) * 1.55f;
	}
	static float sum(float x, float y, float cell, int octaves, int seed) { float r = 0, a = 1, t = 0; for (int k = 0; k < octaves; k++, a *= 0.5f) r += a * noise(x, y, cell / (1 << k), seed + k), t += a; return r / t; }
	static float metres(float h) { // what the heights of the original's maps are: measured in its landscapes far away, where they grow ever faster
		static const float Z[] = { 0, 160, 440, 600, 1000, 1200, 1400, 1600, 1865, 2160, 2360, 2560, 2720, 3120, 3320, 3500, 3880, 4545, 5800, 7600, 9400, 11200, 14500, 22375, 31000, 40000, 49000, 57625, 65500, 76000, 84250, 93625, 103000, 110500, 121000, 128500, 136000 };
		if (h < 40) return (h - 40) * 0.42f; if (h < 45) return (h - 40) / 5 * Z[1] * 0.01582f; const float i = std::min((h - 45) / 6, 34.99f); const int k = (int)i; return (Z[1 + k] + (Z[2 + k] - Z[1 + k]) * (i - k)) * 0.01582f;
	}
	static float rise(float h, float x, float y, const Look &look) {
		if (h > 5 && h < 90) h += sum(x, y, 64, 5, 3) * 1.6f * std::exp(-(h - 40) * (h - 40) / 196);
		float z = metres(h); if (z <= 0) return z;
		z += sum(x, y, 110, 3, 21) * clip(z / 12) * (3 + 16 * clip(z / 90)) * look.hills; float tall = clip((z - 45) / 220); if (tall <= 0) return z; tall *= tall * (3 - 2 * tall);
		float r = 0, a = 1, t = 0, w = 1; for (int k = 0; k < 5; k++, a *= 0.5f) { float v = clip(1 - std::fabs(noise(x, y, 170.0f / (1 << k), 131 + k) * 1.6f)); v *= v; r += a * v * w; w = clip(v * 1.6f); t += a; }
		return z + (r / t - 0.36f) * (10 + 0.62f * z) * tall * look.peaks;
	}
	static float falls(float x) { // e to the power of -x, for x from 0 to 40: a power of two in the exponent of the number, and the rest of it
		x *= -1.44269504f; const int whole = (int)x; x = (x - whole) * 0.69314718f; const float rest = 1 + x * (1 + x * (0.5f + x * (1 / 6.0f + x * (1 / 24.0f + x * (1 / 120.0f + x / 720))))); u32 b; memcpy(&b, &rest, 4); b += (u32)whole << 23; float r; memcpy(&r, &b, 4); return r;
	}
	// Where the stripes of `carve` begin, one in every cell of each of its sizes.
	struct Stripes { int wide = 0; std::vector<float> x, y; };
	static std::vector<Stripes> all_stripes() {
		std::vector<Stripes> all(5); int cell = 80;
		for (int o = 0; o < 5; o++, cell /= 2) {
			Stripes &s = all[o]; s.wide = N / cell + 4; s.x.resize((size_t)s.wide * s.wide); s.y.resize(s.x.size());
			for (int j = 0; j < s.wide; j++) for (int i = 0; i < s.wide; i++) s.x[(size_t)j * s.wide + i] = (chance(i - 1, j - 1, o * 2 + 11) - 0.5f) * 0.9f, s.y[(size_t)j * s.wide + i] = (chance(i - 1, j - 1, o * 2 + 12) - 0.5f) * 0.9f;
		}
		return all;
	}
	// Stripes that run down the slopes, after the eroded noise of Clay John; then small unevenness, cliffs and beaches.
	static float carve(const std::vector<float> &v, const std::vector<Stripes> &stripes, int x, int y, const Look &look) {
		float z = v[(size_t)y * N + x]; if (z <= 0) return z;
		const float gx = (at(v, x + 2, y) - at(v, x - 2, y)) / (4 * STEP), gy = (at(v, x, y + 2) - at(v, x, y - 2)) / (4 * STEP), s = std::sqrt(gx * gx + gy * gy), low = clip(z / 12), high = clip(z / 90);
		if (s > 0.01f && z > 4) {
			float hx = 0, hy = 0, total = 0, a = 1, cell = 80;
			for (int o = 0; o < 5; o++, a *= 0.5f, cell *= 0.5f) {
				float wx = gy / s + hx, wy = -gx / s + hy; const float l = std::sqrt(wx * wx + wy * wy); if (l > 1) wx /= l, wy /= l;
				const float px = x / cell, py = y / cell; const int ix = (int)px, iy = (int)py; const float fx = px - ix, fy = py - iy; float wave[4] = {}, slant[4] = {}, weight[4] = {};
				for (int q = 0; q < 4; q++) { // four at a time, without calls or branches: this is most of the work for a map
					const float *jx = stripes[o].x.data() + (size_t)(iy + q) * stripes[o].wide + ix, *jy = stripes[o].y.data() + (size_t)(iy + q) * stripes[o].wide + ix;
					for (int p = 0; p < 4; p++) {
						const float ox = jx[p] + p - 1 - fx, oy = jy[p] + q - 1 - fy, w = falls(2 * (ox * ox + oy * oy)); float m = ox * wx + oy * wy; m = (m - (float)((int)(m + 64.5f) - 64)) * 3.14159265f;
						const float n = m * m, sine = m * (1 + n * (-1 / 6.0f + n * (1 / 120.0f + n * (-1 / 5040.0f + n / 362880)))), cosine = 1 + n * (-0.5f + n * (1 / 24.0f + n * (-1 / 720.0f + n * (1 / 40320.0f - n / 3628800))));
						wave[p] += (1 - 2 * sine * sine) * w; slant[p] += 2 * sine * cosine * w; weight[p] += w;
					}
				}
				const float all = weight[0] + weight[1] + weight[2] + weight[3], va = (wave[0] + wave[1] + wave[2] + wave[3]) / all, vb = (slant[0] + slant[1] + slant[2] + slant[3]) / all;
				total += a * va; hx += vb * wx * a * 1.2f; hy += vb * wy * a * 1.2f;
			}
			z += total * s / std::sqrt(1 + s * s / 0.49f) * 0.13f * look.rough * 80 * STEP * clip((z - 4) / 30);
		}
		z += sum((float)x, (float)y, 12, 4, 41) * low * (0.5f + 3 * high) * look.rough;
		if (look.cliffs > 0 && z > 0) if (const float m = clip((sum((float)x, (float)y, 150, 3, 91) * 0.5f + 0.1f) / 0.12f) * clip((z - 1.2f - 1.2f * (sum((float)x, (float)y, 20, 3, 95) * 0.5f + 0.5f)) / 2.2f) * (1 - clip((z - 60) / 200)); m > 0) z += m * look.cliffs * (9 + 9 * sum((float)x, (float)y, 60, 3, 97) + 5 * sum((float)x, (float)y, 9, 3, 99));
		return z > 0 && z < 6 ? z * (0.35f + 0.65f * z / 6) : z;
	}
	void level(const Spot &s, std::vector<u8> &free) {
		const float cx = s.x * FINE, cy = s.z * FINE; if (cx < 0 || cy < 0 || cx >= N || cy >= N) return; const int reach = (int)(s.radius / STEP * 4) + 2; const float z = std::max(height[(size_t)(int)cy * N + (int)cx], 1.6f);
		for (int y = std::max((int)cy - reach, 0); y < std::min((int)cy + reach, (int)N); y++) for (int x = std::max((int)cx - reach, 0); x < std::min((int)cx + reach, (int)N); x++) {
			const float away = std::sqrt((x - cx) * (x - cx) + (y - cy) * (y - cy)) * STEP; float t = clip((away - s.radius * 0.8f) / (s.radius * 1.1f)); t *= t * (3 - 2 * t); float &h = height[(size_t)y * N + x]; h = z + (h - z) * t;
			u8 &f = free[(size_t)y * N + x]; f = std::min(f, byte((away - s.radius * 1.2f) / (s.radius * 1.2f)));
		}
	}
};
