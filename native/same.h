// Tells whether what goes with a picture is as it was the last time: each time it is written into the same row of bytes, field by field. A new field in one of these makes the compiler stop here.
#pragma once
#include "machine.h"

class Same {
	std::vector<u8> was_; size_t at_ = 0; bool same_ = true;
	void bytes(const void *p, size_t n) {
		if (!n) return; if (was_.size() < at_ + n) was_.resize(at_ + n), same_ = false;
		if (memcmp(&was_[at_], p, n)) same_ = false, memcpy(&was_[at_], p, n); at_ += n;
	}
	template <class T> void one(const T &v) { static_assert(std::is_trivially_copyable_v<T>); bytes(&v, sizeof v); }
	template <class T> void one(const std::vector<T> &v) { one(v.size()); if constexpr (std::is_trivially_copyable_v<T>) bytes(v.data(), v.size() * sizeof(T)); else for (auto &x : v) one(x); }
	template <class A, class B> void one(const std::pair<A, B> &v) { all(v.first, v.second); }
	void one(const std::string &v) { one(v.size()); bytes(v.data(), v.size()); }
	template <class... T> void all(const T &...v) { (one(v), ...); }
	void one(const Icons::Hit &v) { auto &[a, b, c, d, e, f, g, h] = v; all(a, b, c, d, e, f, g, h); }
	void one(const Written &v) { auto &[a, b, c, d, e, f, g, h, i, j, k] = v; all(a, b, c, d, e, f, g, h, i, j, k); }
	void one(const People::Layer &v) { auto &[a, b, c, d, e, f, g, h, i] = v; all(a, b, c, d, e, f, g, h, i); }
	void one(const People::Room &v) { auto &[a, b, c, d] = v; all(a, b, c, d); }
	void one(const Pages::View &v) { auto &[a, b, c, d, e, f, g, h, i] = v; all(a, b, c, d, e, f, g, h, i); }
	void one(const Places::View &v) { auto &[a, b, c, d, e, f, g, h, i, j] = v; all(a, b, c, d, e, f, g, h, i, j); }
	void one(const Machine::FilmView &v) { auto &[a, b, c] = v; all(a, b, c); }
	void one(const BattleMap<Machine>::View &v) { auto &[a, b, c, d, e, f, g, h, i, j, k, l, m, n, o, p, q, r, s, t, u, w, x, y, z, a1, b1, c1, d1, e1] = v; all(a, b, c, d, e, f, g, h, i, j, k, l, m, n, o, p, q, r, s, t, u, w, x, y, z, a1, b1, c1, d1, e1); }
	void one(const std::shared_ptr<const Papers<Machine>::Page> &v) { all(!v); if (v) { auto &[a, b, c, d, e, f, g, h] = *v; all(a, b, c, d, e, f, g, h); } }
public:
	// True if all of these are as in the last call.
	template <class... T> bool operator()(const T &...v) { at_ = 0; same_ = true; all(v...); return same_; }
};
