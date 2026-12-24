// The game's mouse pointer, for "New graphics": it is taken out of the finished picture, and whoever shows the picture draws a new one there.
// The game keeps its shape, its place and what it covers, see lift() in machine.h; the number of the shape is found by comparing it with the files.
#pragma once
#include "cpu.h"
#include <algorithm>
#include <cstring>
#include <vector>

struct Pointer { int shape = -1, x = 0, y = 0, w = 0, h = 0; float tint[3] = { 1, 1, 1 }; }; // shape: the number of its file, -1: none; place and size in the picture; tint: how bright its colours are now

class Pointers {
	struct Shape { std::vector<u8> px; int was[3]; }; // px: with its width and height in front, as the game keeps it; was: the sum of its colours
	std::vector<Shape> shapes_;
public:
	bool on() const { return !shapes_.empty(); }
	// The colours they are painted in (768 bytes, 0 to 63), then for each its size as a 32-bit number and its file. Nothing at all: the game's stay.
	bool set(const std::vector<u8> &d) {
		shapes_.clear(); if (d.empty()) return true; if (d.size() < 772) return false;
		for (size_t at = 768; at + 4 <= d.size();) {
			u32 size; memcpy(&size, &d[at], 4); at += 4; if (size < 8 || size > d.size() - at) { shapes_.clear(); return false; }
			const u32 n = 4 + (d[at] | d[at + 1] << 8) * (d[at + 2] | d[at + 3] << 8); if (n > size) { shapes_.clear(); return false; }
			Shape s{ { d.begin() + at, d.begin() + at + n }, {} }; for (u32 i = 4; i < n; i++) if (const u8 c = s.px[i]) for (int k = 0; k < 3; k++) s.was[k] += d[3 * c + k];
			shapes_.push_back(std::move(s)); at += size;
		}
		return true;
	}
	// px: a shape as the game keeps it, 2052 bytes; palette: the colours now, which are darker in a fade.
	bool find(const u8 *px, const u8 *palette, Pointer &p) const {
		for (size_t i = 0; i < shapes_.size(); i++) if (const Shape &s = shapes_[i]; s.px.size() <= 2052 && !memcmp(px, s.px.data(), s.px.size())) {
			p.shape = (int)i; p.w = px[0] | px[1] << 8; p.h = px[2] | px[3] << 8; int now[3] = {}; for (size_t j = 4; j < s.px.size(); j++) if (const u8 c = s.px[j]) for (int k = 0; k < 3; k++) now[k] += palette[3 * c + k];
			for (int k = 0; k < 3; k++) p.tint[k] = s.was[k] ? std::min(1.0f, (float)now[k] / s.was[k]) : 1; return true;
		}
		return false;
	}
};
