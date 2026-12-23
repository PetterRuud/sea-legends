// What the game's story holds, for the program that plays it by itself (headless steps `story` and `spots`).
#pragma once
#include "machine.h"
#include <cstdarg>
namespace story {
// A list of the game: where its items are, how many, and the size of one.
struct List { u32 data = 0, count = 0, size = 0; };
inline u32 at(Machine &m, u32 a) { return m.rd<u32>(a + Machine::SHIFT); }
// Pointers kept in the game's memory are addresses there, not documented ones.
inline List list(Machine &m, u32 p) { return p ? List{ m.rd<u32>(p), m.rd<u32>(p + 8), m.rd<u32>(p + 12) } : List(); }
inline std::string name(Machine &m, u32 p, int n) { std::string s; for (int i = 0; i < n; i++) { u8 c = m.rd<u8>(p + i); if (!c) break; s += c < 32 || c > 126 || c == '"' || c == '\\' ? '?' : (char)c; } return s; }
inline std::string text(const char *f, ...) { char b[512]; va_list v; va_start(v, f); vsnprintf(b, sizeof b, f, v); va_end(v); return b; }
inline int var(Machine &m, const char *n) { return at(m, 0x14e684) ? (int)m.invoke(0x52e90, m.scratch(n)) : 0; } // none between two games

// One line of JSON: variables asked for, functions running (innermost first), the scene, and what waits in every town and room.
inline std::string dump(Machine &m, const std::vector<std::string> &vars) {
	std::string o = text("{\"ms\":%.0f,\"stack\":[%d", m.ms(), (int)(m.eip - Machine::SHIFT));
	for (int i = 0; i < 600; i++) { u32 v; try { v = m.rd<u32>(m.r[ESP] + 4 * i) - Machine::SHIFT; } catch (Fault &) { break; } if (v >= 0x10000 && v < 0xb5b4d) o += text(",%d", (int)v); }
	o += "],\"vars\":{";
	for (size_t i = 0; i < vars.size(); i++) o += text("%s\"%s\":%d", i ? "," : "", vars[i].c_str(), var(m, vars[i].c_str()));
	o += text("},\"sea\":%d,\"over\":%d,\"exits\":[", (int)m.rd<u8>(0x129024 + Machine::SHIFT), (int)m.rd<u8>(0x129025 + Machine::SHIFT));
	for (int i = 0; i < 16; i++) { u32 to = at(m, 0x14ed28 + 4 * i); o += text("%s[%d,%d]", i ? "," : "", (int)to, (int)at(m, 0x14ed68 + 4 * i)); }
	o += "],\"persons\":["; List p = list(m, at(m, 0x14ede8));
	for (u32 i = 0; i < p.count; i++) { u32 e = p.data + i * p.size; o += text("%s{\"kind\":%d,\"name\":\"%s\",\"alias\":\"%s\",\"x\":%d,\"y\":%d,\"w\":%d,\"on\":%d}", i ? "," : "", m.rd<s16>(e), name(m, e + 7, 16).c_str(), name(m, e + 0x17, 16).c_str(), m.rd<s16>(e + 0x27), m.rd<s16>(e + 0x29), m.rd<s16>(e + 0x2d), (int)m.rd<u32>(e + 0x4e)); }
	o += "],\"answers\":["; int n = (int)at(m, 0x14f808); // the last ones offered
	for (int i = 0; i < n && i < 8; i++) { u32 t = at(m, 0x14f7e4 + 4 * i); o += text("%s[\"%s\",\"%s\"]", i ? "," : "", name(m, 0x14f744 + Machine::SHIFT + 20 * i, 20).c_str(), t && t < m.mem.size() - 200 ? name(m, t, 90).c_str() : ""); }
	o += "],\"dialogues\":["; p = list(m, at(m, 0x14edec));
	for (u32 i = 0; i < p.count; i++) { u32 e = p.data + i * p.size; o += text("%s[%d,%d,%d]", i ? "," : "", (int)m.rd<u32>(e + 4), (int)m.rd<u32>(e + 8), (int)m.rd<u32>(e + 12)); }
	o += "],\"waiting\":["; u32 s = at(m, 0x167360); bool first = true;
	for (int t = 0; s && t < 23; t++) { u32 town = m.rd<u32>(s + 4 * t); if (!town) continue;
		for (int r = 0; r < 10; r++) { u32 room = m.rd<u32>(town + 4 * r); if (!room || room < Machine::SHIFT) continue;
			List d = list(m, m.rd<u32>(room + 4)); if (d.size != 0x29) continue;
			for (u32 i = 0; i < d.count; i++) { u32 e = d.data + i * d.size; o += text("%s{\"town\":%d,\"room\":%d,\"name\":\"%s\",\"type\":%d,\"proc\":%d,\"proc2\":%d,\"added\":%d,\"from\":%d,\"until\":%d,\"state\":%d}", first ? "" : ",", t, r, name(m, e, 9).c_str(), (int)m.rd<u32>(e + 9), (int)m.rd<u32>(e + 0x11), (int)m.rd<u32>(e + 0x15), (int)m.rd<u32>(e + 0x19), (int)m.rd<u32>(e + 0x1d), (int)m.rd<u32>(e + 0x21), (int)m.rd<u32>(e + 0x25)); first = false; } } }
	auto rows = [&](const char *title, u32 where, int n) { o += text("],\"%s\":[", title); if (!s) return; List l = list(m, m.rd<u32>(s + where)); for (u32 i = 0; i < l.count; i++) { o += i ? ",[" : "["; for (int k = 0; k < n; k++) o += text("%s%d", k ? "," : "", (int)m.rd<u32>(l.data + i * l.size + 4 * k)); o += "]"; } };
	rows("groups", 0x5c, 4); rows("timers", 0x60, 5); rows("events", 0x64, 4); rows("captives", 0x68, 4); rows("missions", 0x6c, 5);
	o += "],\"places\":["; first = true; for (int i = 0; s && i < 24; i++) if (u32 p = m.rd<u32>(s + 0x8c + 4 * i)) { o += text("%s[%d,%d]", first ? "" : ",", i, (int)p); first = false; }
	return o + "]}";
}

// The ships and forts of a battle. visit(number, thing, ship or 0) gets addresses.
template <class F> void battle(Machine &m, F visit) {
	u32 l = at(m, 0x1bc404), world = at(m, 0x14e408) ? m.invoke(0x86cd0) : 0; if (!l || !world) return;
	u32 items = m.rd<u32>(l), n = m.rd<u32>(l + 16);
	for (u32 i = 0; i < n && i < 2000; i++) { u32 e = items + i * 0x11; if (m.rd<u32>(e) != 0x104) continue; u32 thing = m.rd<u32>(e + 12), id = m.rd<u32>(e + 8); if (!thing) continue;
		u8 kind = m.rd<u8>(thing + 0x33); u32 find = m.rd<u32>(m.rd<u32>(world + 0x1b) + 4) - Machine::SHIFT;
		visit(id, thing, kind < 13 ? m.invoke(find, world, id) : 0); }
}
inline std::string ships(Machine &m) {
	std::string o = "["; battle(m, [&](u32 id, u32 t, u32 s) {
		o += text("%s{\"id\":%u,\"x\":%d,\"y\":%d,\"country\":%d,\"kind\":%d,\"number\":%d", o.size() > 1 ? "," : "", id, (int)m.rd<u32>(t), (int)m.rd<u32>(t + 4), m.rd<u8>(t + 0x2c), m.rd<u8>(t + 0x33), m.rd<s16>(t + 0x2d));
		if (s) o += text(",\"flag\":%d,\"hull\":%d,\"taken\":%d,\"holed\":%d,\"men\":[%d,%d,%d]", m.rd<u8>(s + 0x136), m.rd<s16>(s + 0x143), m.rd<u8>(s + 0x147), m.rd<u8>(s + 0x148), m.rd<s16>(s + 0x151), m.rd<s16>(s + 0x153), m.rd<s16>(s + 0x155));
		o += "}"; });
	return o + "]";
}

// Where to click in the scene: for each exit and person the middlemost of the points that hit it, as the game itself decides.
inline std::string spots(Machine &m, int step = 16) {
	std::map<int, std::vector<std::pair<int, int>>> hit;
	for (int y = step / 2; y < 480; y += step) for (int x = step / 2; x < 640; x += step) {
		int p = (s16)m.invoke(0x55ad0, x, y, 0, 0); if (p >= 0) { hit[100 + p].push_back({ x, y }); continue; }
		int e = (u8)m.invoke(0x55a60, x, y, 0, 0); if (e > 0 && e < 16) hit[e].push_back({ x, y }); }
	std::string o = "{";
	for (auto &[k, v] : hit) { double ax = 0, ay = 0; for (auto &q : v) { ax += q.first; ay += q.second; } ax /= v.size(); ay /= v.size();
		auto best = *std::min_element(v.begin(), v.end(), [&](auto &a, auto &b) { return std::hypot(a.first - ax, a.second - ay) < std::hypot(b.first - ax, b.second - ay); });
		o += text("%s\"%d\":[%d,%d,%d]", o.size() > 1 ? "," : "", k, best.first, best.second, (int)v.size()); }
	return o + "}";
}
}
