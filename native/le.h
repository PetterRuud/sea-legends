// Loads the LE program inside a DOS/4GW executable. Same steps as tools/le2elf.py.
#pragma once
#include "cpu.h"

struct LeProgram {
	u32 entry = 0, stack = 0, code = 0, code_end = 0; // and the object the program begins in
	// Places every object at its own address + shift. Selector fixups get data_selector.
	void load(const std::vector<u8> &d, std::vector<u8> &mem, u32 shift, u16 data_selector) {
		auto u32at = [&](size_t o) { if (o + 4 > d.size()) throw Fault("damaged program file"); u32 v; memcpy(&v, &d[o], 4); return v; };
		auto u16at = [&](size_t o) { if (o + 2 > d.size()) throw Fault("damaged program file"); u16 v; memcpy(&v, &d[o], 2); return v; };
		size_t h = 0, mz = 0; static const u8 SIG[8] = { 'L', 'E', 0, 0, 0, 0, 0, 0 };
		for (size_t i = 0; i + 0xb0 < d.size() && !h; i++) if (d[i] == 'L' && !memcmp(&d[i], SIG, 8) && u16at(i + 8) == 2) h = i;
		if (!h) throw Fault("no LE program in this file");
		for (size_t i = 0; i < h; i++) if (d[i] == 'M' && d[i + 1] == 'Z' && u32at(i + 0x3c) == h - i) { mz = i; break; }
		auto f = [&](int i) { return u32at(h + 4 * i); };
		u32 pages = f(5), page = f(10), last = f(11), objects = f(17); size_t data = mz + f(32);
		struct Obj { u32 size, base, first, count; }; std::vector<Obj> o(objects);
		for (u32 i = 0; i < objects; i++) { size_t p = h + f(16) + 24 * i; o[i] = { u32at(p), u32at(p + 4) + shift, u32at(p + 12), u32at(p + 16) }; }
		for (auto &b : o) for (u32 k = 0; k < b.count; k++) {
			size_t e = h + f(18) + 4 * (b.first + k - 1); u32 num = d.at(e) << 16 | d.at(e + 1) << 8 | d.at(e + 2);
			u32 n = num == pages ? last : page; size_t from = data + (size_t)(num - 1) * page;
			if (from + n > d.size() || b.base + (k + 1) * page > mem.size()) throw Fault("damaged program file");
			memcpy(&mem[b.base + k * page], &d[from], n);
		}
		for (auto &b : o) for (u32 k = 0; k < b.count; k++) {
			u32 pg = b.first + k; size_t p = h + f(27) + u32at(h + f(26) + 4 * (pg - 1)), e = h + f(27) + u32at(h + f(26) + 4 * pg);
			while (p < e) {
				u8 src = d.at(p), flags = d.at(p + 1); p += 2; std::vector<s16> at; int n = 0;
				if (src & 0x20) n = d.at(p++); else { at.push_back((s16)u16at(p)); p += 2; }
				u32 target; if (flags & 0x40) { target = u16at(p); p += 2; } else target = d.at(p++);
				u32 to = 0; int type = src & 15;
				if (type != 2) { if (flags & 0x10) { to = u32at(p); p += 4; } else { to = u16at(p); p += 2; } }
				for (int i = 0; i < n; i++, p += 2) at.push_back((s16)u16at(p));
				u32 value = o.at(target - 1).base + to;
				for (s16 a : at) {
					u32 where = b.base + k * page + a;
					if (type == 7) memcpy(&mem[where], &value, 4);
					else if (type == 8) { u32 v = value - (where + 4); memcpy(&mem[where], &v, 4); }
					else if (type == 5) memcpy(&mem[where], &value, 2);
					else if (type == 2) memcpy(&mem[where], &data_selector, 2);
					else throw Fault("unknown fixup in the program file");
				}
			}
		}
		const Obj &first = o.at(f(6) - 1); code = first.base; code_end = first.base + first.size; entry = first.base + f(7); stack = o.at(f(8) - 1).base + f(9);
	}
};
