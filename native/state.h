// Reads or writes the state of the machine as one block of bytes. The same code does both, so they cannot get out of step.
#pragma once
#include <cstdint>
#include <cstring>
#include <deque>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

class State {
public:
	std::vector<uint8_t> data;
	State() : saving(true) {}
	explicit State(std::vector<uint8_t> d) : data(std::move(d)), saving(false) {}
	const bool saving;

	void bytes(void *p, size_t n) {
		if (saving) { auto b = (const uint8_t *)p; data.insert(data.end(), b, b + n); return; }
		if (n > data.size() - at_) throw std::runtime_error("The quick save is damaged."); memcpy(p, &data[at_], n); at_ += n;
	}
	template <class... T> void operator()(T &...v) { (one(v), ...); }
	// Memory, without the 4 KB pages that are empty.
	void memory(uint8_t *p, size_t n) {
		static const uint8_t EMPTY[4096] = {};
		for (size_t i = 0; i < n; i += 4096) {
			size_t k = n - i < 4096 ? n - i : 4096; uint8_t used = saving && memcmp(p + i, EMPTY, k) != 0; one(used);
			if (used) bytes(p + i, k); else if (!saving) memset(p + i, 0, k);
		}
	}
	bool finished() const { return at_ == data.size(); }
	// A number for all of it at the end, so that a damaged file is known before anything of it is used.
	void seal() { uint64_t v = sum(data.data(), data.size()); one(v); }
	static bool open(std::vector<uint8_t> &d) { uint64_t v; if (d.size() < 8) return false; memcpy(&v, &d[d.size() - 8], 8); d.resize(d.size() - 8); return v == sum(d.data(), d.size()); }

private:
	size_t at_ = 0;
	static uint64_t sum(const uint8_t *p, size_t n) { uint64_t h = n, v; for (; n; p += 8, n -= n < 8 ? n : 8) v = 0, memcpy(&v, p, n < 8 ? n : 8), h = (h ^ v) * 0x9e3779b97f4a7c15u, h ^= h >> 32; return h; }
	template <class T> void one(T &v) { static_assert(std::is_trivially_copyable_v<T>); bytes(&v, sizeof v); }
	uint32_t count(size_t n) { uint32_t c = (uint32_t)n; one(c); if (!saving && c > data.size() - at_) throw std::runtime_error("The quick save is damaged."); return c; }
	template <class C> void list(C &c) { uint32_t n = count(c.size()); if (!saving) c.resize(n); for (auto &x : c) one(x); }
	template <class T> void one(std::deque<T> &c) { list(c); }
	template <class T> void one(std::vector<T> &c) { list(c); }
	void one(std::string &c) { list(c); }
};
