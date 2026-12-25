// Runs the game without a window, following a steps file. For tests and reference pictures.
// usage: headless <game folder> <cd image or folder> <user folder> <out folder> <steps file, or - for standard input> [speed in million instructions/s] [language 0-2]
// Steps: wait <ms>, shot <name>, raw <name> (colours, width, height and colour numbers), move x y, click x y, rclick x y, drag x y x2 y2, key <scancode>, log <text>, call <hex address> <eax> <edx> <ebx> <ecx> <stack ...> (runs a function of the game, prints eax), bytes <hex address> <hex bytes>, sound on|off, set <script variable> <number>, script <line | line ...>, save <name>, load <name>, trace on|off,
// smooth on|off, recruits on|off, notes on|off, crew on|off, deadlines on|off, battles on|off (their corrections), corrected (how many are in place), moment (what began since the last time, see moments.h), width <pixels of a battle picture>, sea <name> (the sky, sea, ships, smoke and shots left out after `art 112`: their numbers, and heights and mask as a file), light r g b (on the ships then), duel (the numbers of the sword fight left out after `art 1024`, see View in duel.h), icons <file as for icons.h>, taken (which icons are seen; * partly covered), pages <file as for pages.h>, pages [<name>.front] (which page and box is there and what is on it; writes 1 for each pixel of the original that lies in front), fonts <files as for texts.h>, texts (what can be read), people off | <folder with pictures as for people.h, name.person> (new people are on, all of them ready), people (who is there; * partly covered; writes <out>/people.raw, the picture without them, and people.front), places off | <folder with number.place, 640x480 colour numbers each> (places are looked for), places (which one is seen; writes <out>/place.front), papers <file as for papers.h>, paper (which one is there, what lies on it; writes <out>/paper.front), peek <hex address> <count> and poke <hex address> <number> (16-bit numbers at documented addresses), put <hex address of a pointer> <number> [<hex offset>] (where it points: 32 bits, or a byte at the offset), where (code addresses on the stack), story <script variables ...>, spots <pixels between the points tried> and ships (see story.h), ship <number> <hex place> <number> (changes a 16-bit number of a ship in battle), film (which film and picture is shown), panels (the instruments and messages left out after `art 272`), targets (every place where a click hits text or a button, see hover.h: kind, place and size), pointers <file as for pointers.h> and pointer (which one is shown and where), letters <file>, read <film> <parts, see films.h> (what is told about it) and clean <picture> <file> (without dots, RGBA), take <number> (a ship and its captain are yours, as after boarding), scripts on|off (a number for each script the game runs), map (what the map of a battle shows, see battle_map.h) and map <pixels it is wider at each side; -1 without the new one>, hold x y <buttons that stay down>. The sound goes to <out>/sound.raw.
#include "films.h"
#include "story.h"
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
int main(int n, char **a) {
	if (n < 6) { fprintf(stderr, "usage: headless <game> <cd> <user> <out> <steps> [speed]\n"); return 2; }
	auto mp = std::make_unique<Machine>(); Machine &m = *mp; m.drives.game = a[1]; m.drives.user = a[3]; fs::create_directories(a[3]); fs::create_directories(a[4]); fs::path out = a[4];
	if (fs::is_directory(a[2])) m.drives.cd_folder = a[2]; else if (!(m.drives.has_image = m.drives.cd.open(a[2]))) { fprintf(stderr, "cannot read the CD image\n"); return 2; }
	if (n > 6) m.speed = atof(a[6]) * 1e6; m.log = [&](const std::string &s) { printf("[%.0f] %s\n", m.ms(), s.c_str()); };
	FilePtr raw(open_file(out / "sound.raw", "wb")); auto t0 = std::chrono::steady_clock::now(); int code = 0; Films films; std::map<int, std::vector<u8>> places;
	auto run = [&](double ms) { for (; ms > 0 && !m.quit; ms -= 20) { m.run_ms(std::min(ms, 20.0)); std::vector<s16> s(m.sound.out.begin(), m.sound.out.end()); m.sound.out.clear(); fwrite(s.data(), 2, s.size(), raw.get()); } };
	auto shot = [&](const std::string &name) { std::vector<u8> p; int w, h; if (!m.picture(p, w, h)) { printf("no picture for %s\n", name.c_str()); return; } std::ofstream f(out / (name + ".ppm"), std::ios::binary); f << "P6\n" << w << " " << h << "\n255\n"; for (int i = 0; i < w * h; i++) f.write((char *)&p[4 * i], 3); };
	auto click = [&](int x, int y, int b) { m.mouse(x, y, 0); run(60); m.mouse(x, y, b); run(80); m.mouse(x, y, 0); run(60); };
	try {
		if (n > 7) m.set_language(atoi(a[7])); m.boot(); std::ifstream file(a[5]); std::istream &f = std::string(a[5]) == "-" ? std::cin : file; std::string line;
		while (std::getline(f, line) && !m.quit) {
			std::istringstream s(line); std::string c, name; int x = 0, y = 0; if (!(s >> c) || c[0] == '#') continue;
			if (c == "story" || c == "spots" || c == "ships" || c == "call" || c == "take" || c == "set") { // not while the game is within its library or a driver: memory is being given out there
				auto within = [&] { if (m.real || m.sel[CS] != 8 || m.eip >= Machine::SHIFT + 0x99000) return true; for (int i = 0; i < 12; i++) { u32 v = m.rd<u32>(m.r[ESP] + 4 * i) - Machine::SHIFT; if (v >= 0xa3000 && v < 0xa4000) return true; } return false; };
				for (int i = 0; i < 2000 && within(); i++) m.run_ms(0.001);
			}
			if (c == "wait") { s >> x; run(x); } else if (c == "shot") { s >> name; shot(name); } else if (c == "move") { s >> x >> y; m.mouse(x, y, 0); run(60); }
			else if (c == "click" || c == "rclick") { s >> x >> y; click(x, y, c == "click" ? 1 : 2); } else if (c == "key") { s >> name; x = std::stoi(name, nullptr, 0); m.key((u8)x); run(60); m.key((u8)(x | 0x80)); run(60); }
			else if (c == "down" || c == "up") { s >> name; m.key((u8)(std::stoi(name, nullptr, 0) | (c == "up" ? 0x80 : 0))); run(20); }
			else if (c == "raw") { s >> name; std::vector<u8> p; int w, h; if (m.indices(p, w, h)) { std::ofstream f(out / (name + ".raw"), std::ios::binary); f.write((char *)m.palette(), 768); f.write((char *)&w, 4); f.write((char *)&h, 4); f.write((char *)p.data(), w * h); } }
			else if (c == "icons") { s >> name; std::ifstream in(out / name, std::ios::binary); if (!m.icons.set(std::vector<u8>(std::istreambuf_iterator<char>(in), {}))) printf("bad icons\n"); }
			else if (c == "fonts") { std::vector<u8> d; while (s >> name) { std::ifstream in(out / name, std::ios::binary); std::vector<u8> f(std::istreambuf_iterator<char>(in), {}); u32 z = (u32)f.size(); d.insert(d.end(), (u8 *)&z, (u8 *)&z + 4); d.insert(d.end(), f.begin(), f.end()); } if (!m.texts.set(d)) printf("bad fonts\n"); }
			else if (c == "texts") { std::vector<u8> q; int w, h; m.indices(q, w, h); auto t = std::chrono::steady_clock::now(); m.replace(q, w, h); auto &runs = m.written; double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t).count(); printf("%d texts in %.0f us:\n", (int)runs.size(), us); for (auto &r : runs) printf("  %d @%d,%d+%d %d/%d/%d%s %s\n", r.font, r.x, r.y, r.w, r.colour, r.shade, r.light, std::count(r.front.begin(), r.front.end(), 1) ? "*" : "", std::string(r.text.begin(), r.text.end()).c_str()); }
			else if (c == "people") {
				if (s >> name) { m.people.set(name != "off"); if (name != "off") for (auto &e : fs::directory_iterator(fs::path(a[4]) / name)) if (e.path().extension() == ".person") { std::ifstream in(e.path(), std::ios::binary); if (!m.people.add(e.path().stem().string(), std::vector<u8>(std::istreambuf_iterator<char>(in), {}))) printf("bad person %s\n", e.path().stem().string().c_str()); m.people.ready(e.path().stem().string(), true); } continue; }
				std::vector<u8> q; int w, h; if (!m.indices(q, w, h)) continue; auto t = std::chrono::steady_clock::now(); m.replace(q, w, h); double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t).count(); auto &r = m.room; printf("%d layers in %.0f us:", (int)r.layers.size(), us);
				for (size_t i = 0; i < r.layers.size(); i++) { auto &l = r.layers[i]; int covered = 0; for (u16 f : r.front) covered += f >> i & 1; printf(" %s%s@%d,%d+%dx%d(%d %.2f %.2f %.2f)", l.kind == People::GLASS ? "glass" : l.name.c_str(), l.taken ? "" : "?", l.x, l.y, l.w, l.h, covered, l.tint[0], l.tint[1], l.tint[2]); } printf("; cast:"); for (auto &n : r.cast) printf(" %s", n.c_str()); printf("\n");
				std::ofstream f(out / "people.raw", std::ios::binary); f.write((char *)m.palette(), 768); f.write((char *)&w, 4); f.write((char *)&h, 4); f.write((char *)q.data(), q.size()); std::ofstream(out / "people.front", std::ios::binary).write((char *)r.front.data(), r.front.size() * 2);
			}
			else if (c == "papers") { s >> name; std::ifstream in(out / name, std::ios::binary); if (!m.papers.set(std::vector<u8>(std::istreambuf_iterator<char>(in), {}))) printf("bad papers\n"); m.papers.set_voyages(m.papers.on()); }
			else if (c == "paper") {
				std::vector<u8> rgba; int w, h; auto t = std::chrono::steady_clock::now(); m.picture(rgba, w, h); double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t).count(); const auto *p = m.papers.page.get(); if (!p) { printf("no paper, %.0f us\n", us); continue; }
				printf("%s %.2f %.2f %.2f, %d in front, %d framed, %.0f us, \"%s\"%s", p->name.c_str(), p->tint[0], p->tint[1], p->tint[2], (int)std::count(p->front.begin(), p->front.end(), 255), (int)std::count(p->front.begin(), p->front.end(), 128), us, p->text.c_str(), p->way.empty() ? "" : " way"); for (auto &q : p->way) printf(" %d,%d", q.first, q.second); printf("\n"); for (auto &k : p->marks) printf("  %d.%d@%d,%d %dx%d\n", k.kind, k.what, k.x, k.y, k.w, k.h);
				std::ofstream f(out / "paper.front", std::ios::binary); f.write((const char *)p->front.data(), p->front.size());
			}
			else if (c == "places") {
				if (s >> name) { m.places.set(name != "off"); if (name != "off") for (auto &e : fs::directory_iterator(fs::path(a[4]) / name)) if (e.path().extension() == ".place") { std::ifstream in(e.path(), std::ios::binary); places[atoi(e.path().stem().string().c_str())] = std::vector<u8>(std::istreambuf_iterator<char>(in), {}); } continue; }
				std::vector<u8> q, p; int w, h; if (!m.indices(p, w, h)) continue; double us = 0; for (int i = 0; i < 2; i++) { q = p; auto t = std::chrono::steady_clock::now(); m.replace(q, w, h); us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t).count(); if (auto k = places.find(m.place.wanted); i || k == places.end() || !m.places.add(k->first, k->second)) break; }
				auto &v = m.place; printf("place %d seen %d hour %d weather %d bright %d thing %d in front %d in %.0f us\n", v.wanted, v.number, v.hour, v.weather, v.bright, v.thing, (int)std::count(v.front.begin(), v.front.end(), 1), us); std::ofstream(out / "place.front", std::ios::binary).write((char *)v.front.data(), v.front.size());
			}
			else if (c == "taken") { std::vector<u8> p, q; int w, h; m.indices(q, w, h); auto t = std::chrono::steady_clock::now(); m.replace(q, w, h); auto &hits = m.taken; double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t).count(); printf("%d icons in %.0f us:", (int)hits.size(), us); for (auto &i : hits) printf(" %d.%d@%d,%d%s", i.icon, i.state, i.x, i.y, std::count(i.front.begin(), i.front.end(), 1) ? "*" : ""); printf("\n"); }
			else if (c == "pages") {
				if (s >> name && fs::path(name).extension() != ".front") { std::ifstream in(out / name, std::ios::binary); if (!m.pages.set(std::vector<u8>(std::istreambuf_iterator<char>(in), {}))) printf("bad pages\n"); continue; }
				std::vector<u8> q; int w, h; if (!m.indices(q, w, h)) continue; auto time = [&] { double least = 1e9; for (int i = 0; i < 5; i++) { auto p = q; auto t = std::chrono::steady_clock::now(); m.pages.changed = true; m.replace(p, w, h); least = std::min(least, std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t).count()); } return least; };
				double us = -1e9; { Pages keep = m.pages, none; m.pages = none; us = -time(); m.pages = keep; } us += time(); auto &v = m.page; // how much longer it takes with pages
				printf("PAGE %d chosen %d%d panels %d %d tint %.2f %.2f %.2f, %d in front, %.0f us; boxes", v.page, v.chosen[0], v.chosen[1], v.panel[0], v.panel[1], v.tint[0], v.tint[1], v.tint[2], (int)std::count(v.front.begin(), v.front.end(), 1), us); for (auto &b : v.boxes) printf(" %d@%d,%d", b.id, b.x, b.y);
				printf("; marks"); for (auto &i : v.marks) printf(" %d.%d@%d,%d", i.id, i.state, i.x, i.y); printf("; ways"); for (auto &i : v.ways) printf(" %d,%d+%dx%d(%d-%d)%s", i.x, i.y, i.w, i.h, i.from, i.to, i.upright ? "^" : ""); printf("\n"); if (!name.empty()) std::ofstream(out / name, std::ios::binary).write((char *)v.front.data(), v.front.size());
			}
			else if (c == "save") { s >> name; auto d = m.snapshot(); fwrite(d.data(), 1, d.size(), FilePtr(open_file(out / name, "wb")).get()); }
			else if (c == "load") { s >> name; std::ifstream in(out / name, std::ios::binary); m.resume(std::vector<u8>(std::istreambuf_iterator<char>(in), {})); m.set_fight_ready(true); }
			else if (c == "set") { s >> name >> x; m.call(0x52960, name, (u32)x); run(5); }
			else if (c == "script") { std::getline(s, name); std::replace(name.begin(), name.end(), '|', '\n'); m.call(0x54210, name + "\n", 0); run(5); }
			else if (c == "recruits") { s >> name; m.set_recruits(name == "on"); }
			else if (c == "notes") { s >> name; m.set_notes(name == "on"); }
			else if (c == "crew") { s >> name; m.set_crew(name == "on"); }
			else if (c == "corrected") { auto q = m.corrected(); printf("%d of %d corrections in place\n", q.first, q.second); }
			else if (c == "battles") { s >> name; m.set_battle_fixes(name == "on"); }
			else if (c == "trade") { s >> name; m.set_trade_fix(name == "on"); }
			else if (c == "deadlines") { s >> name; m.set_deadlines(name == "on"); }
			else if (c == "smooth") { s >> name; m.sound.smooth = name == "on"; }
			else if (c == "moment") printf("moment %d %s at %.0f\n", m.moments.take(), m.moments.place().c_str(), m.ms());
			else if (c == "art") { m.set_fight_ready(true); s >> x; m.set_deck_art((u32)x); }
			else if (c == "front") { s >> name; std::vector<u8> f; auto d = m.deck(f); printf("DECK view %d damage %d guns %d\n", d.view, d.damage, d.guns); std::ofstream(out / (name + ".front"), std::ios::binary).write((char *)f.data(), f.size()); }
			else if (c == "duel") { std::vector<u8> f; const auto d = m.fight(f); int v[sizeof d / 4]; memcpy(v, &d, sizeof d); printf("DUEL"); for (int i : v) printf(" %d", i); printf(" front %d\n", (int)std::count(f.begin(), f.end(), 1)); }
			else if (c == "light") { float r, g, b; s >> r >> g >> b; m.set_light(r, g, b); }
			else if (c == "sea") { s >> name; std::vector<u8> p; int w, h; m.picture(p, w, h); auto &q = m.sea; printf("SEA %d width %d kind %d hour %d weather %d wave %d heading %d lightning %d roll %d strips %d ends %d %d %d %d at %d %d map %d %d eye %d horizon %d focus %d bright %d\n", q.on, q.width, q.kind, q.hour, q.weather, q.wave, q.heading, q.lightning, q.roll, q.strips, q.ends[0], q.ends[1], q.ends[2], q.ends[3], q.at[0], q.at[1], q.map[0], q.map[1], q.eye, q.horizon, q.focus, q.bright); std::ofstream f(out / (name + ".sea"), std::ios::binary); f.write((char *)q.heights.data(), q.heights.size()); f.write((char *)q.rest.data(), q.rest.size()); if (q.map_of_land >= 0) printf("LAND %d things %zu\n", q.map_of_land, q.things.size()); for (auto &i : q.things) printf("THING kind %d at %d %d %d turn %d state %d country %d\n", i.kind, i.x, i.y, i.z, i.turn, i.state, i.country); for (auto &i : q.ships) printf("SHIP %x kind %d country %d damage %d of %d hull %d at %d %d %d to %.3f %.3f\n", i.id, i.kind, i.country, i.damage, i.states, i.hull, i.right, i.ahead, i.down, i.to_right, i.to_ahead);
				printf("WIND %d %d\n", q.wind[0], q.wind[1]); for (auto &i : q.effects) printf("EFFECT %u kind %d age %d frame %d at %d %d %d scale %d step %d %d %d\n", i.id, i.kind, i.age, i.frame, i.right, i.ahead, i.up, i.scale, i.step[0], i.step[1], i.step[2]); }
			else if (c == "panels") { std::vector<u8> p; int w, h; m.picture(p, w, h); static const char *KINDS[] = { "wind", "ship", "target", "depth", "words" }; for (auto &q : m.sea.panels) { printf("PANEL %s at %d %d step %d:", KINDS[q.kind], q.x, q.y, q.step); for (int v : q.v) printf(" %d", v); for (auto &t : q.words) printf(" |%s|", t.c_str()); printf("\n"); } printf("PANELS %zu\n", m.sea.panels.size()); }
			else if (c == "pointers") { s >> name; std::ifstream in(out / name, std::ios::binary); if (!m.pointers.set(std::vector<u8>(std::istreambuf_iterator<char>(in), {}))) printf("bad pointers\n"); }
			else if (c == "pointer") { std::vector<u8> p; int w, h; if (!m.picture(p, w, h)) continue; auto &q = m.pointer; printf("POINTER %d at %d %d size %d %d tint %.2f %.2f %.2f; the game's %d at %d %d, of %dx%d\n", q.shape, q.x, q.y, q.w, q.h, q.tint[0], q.tint[1], q.tint[2], (int)m.rd<u32>(Machine::SHIFT + 0x16f318), (int)m.rd<u32>(Machine::SHIFT + 0x16f31c), (int)m.rd<u32>(Machine::SHIFT + 0x16f320), w, h); }
			else if (c == "targets") { std::map<std::vector<int>, int> found; m.hover.look(0, 0, false); run(80); auto t = std::chrono::steady_clock::now(); for (y = 0; y < 480; y++) for (x = 0; x < 640; x += 2) if (const Target v = m.hover.look(x, y, false); v.kind) found[{ v.y, v.x, v.w, v.h, v.kind }]++; double us = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t).count() / (320 * 480); printf("TARGETS %zu, %.2f us for each place:", found.size(), us); for (auto &f : found) printf(" %d@%d,%d+%dx%d", f.first[4], f.first[1], f.first[0], f.first[2], f.first[3]); printf("\n"); }
			else if (c == "letters") { s >> name; std::ifstream in(out / name, std::ios::binary); if (!films.letters.read(std::vector<u8>(std::istreambuf_iterator<char>(in), {}))) printf("bad letters\n"); }
			else if (c == "read") { s >> name; std::vector<Films::Part> p; for (Films::Part q; s >> q.words >> q.first >> q.last >> q.x >> q.y >> q.w >> q.h;) p.push_back(q); auto t = std::chrono::steady_clock::now(); films.open(m.drives, a[2], name, p); std::string f; while ((f = films.facts()).empty()) std::this_thread::sleep_for(std::chrono::milliseconds(1)); printf("FACTS %s\nread in %.0f ms\n", f.c_str(), std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t).count()); }
			else if (c == "clean") { int i; s >> i >> name; auto t = std::chrono::steady_clock::now(); std::vector<u8> p; films.now(i); while ((p = films.picture(i)).empty()) std::this_thread::sleep_for(std::chrono::milliseconds(1)); double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t).count(); printf("CLEAN %d after %.0f ms, changes", i, ms); for (int v : films.changes(i)) printf(" %d", v); printf("\n"); std::ofstream(out / name, std::ios::binary).write((char *)p.data(), p.size()); }
			else if (c == "film") { auto q = m.film(); printf("FILM %s %d%s at %.0f\n", q.name.c_str(), q.picture, q.credits ? " credits" : "", m.ms()); }
			else if (c == "width") { s >> x; m.set_battle_width(x); }
			else if (c == "peek") { u32 at; int n; s >> std::hex >> at >> std::dec >> n; printf("%x:", at); for (int i = 0; i < n; i++) printf(" %d", (short)m.rd<u16>(at + Machine::SHIFT + 2 * i)); printf("\n"); }
			else if (c == "poke") { u32 at; int v; s >> std::hex >> at >> std::dec >> v; m.wr<u16>(at + Machine::SHIFT, (u16)v); }
			else if (c == "put") { u32 at; int v; s >> std::hex >> at >> std::dec >> v; u32 o = 0; bool byte = (bool)(s >> std::hex >> o); if (u32 p = m.rd<u32>(at + Machine::SHIFT)) byte ? m.wr<u8>(p + o, (u8)v) : m.wr<u32>(p, (u32)v); }
			else if (c == "call") { u32 at; s >> std::hex >> at >> std::dec; std::vector<u32> v; for (long long q; s >> q;) v.push_back((u32)q); v.resize(std::max<size_t>(v.size(), 4)); u32 r = m.invoke(at, v[0], v[1], v[2], v[3], { v.begin() + 4, v.end() }); printf("%x -> %d\n", at, (int)r); }
			else if (c == "bytes") { u32 at; int v; s >> std::hex >> at; while (s >> v) m.mem[Machine::SHIFT + at++] = (u8)v; }
			else if (c == "story") { std::vector<std::string> v; while (s >> name) v.push_back(name); printf("STORY %s\n", story::dump(m, v).c_str()); }
			else if (c == "ships") printf("SHIPS %s\n", story::ships(m).c_str());
			else if (c == "ship") { u32 id; int at, v; s >> id >> std::hex >> at >> std::dec >> v; story::battle(m, [&](u32 i, u32, u32 q) { if (i == id && q) m.wr<u8>(q + at, (u8)v), m.wr<u8>(q + at + 1, (u8)(v >> 8)); }); }
			else if (c == "take") { u32 id; s >> id; story::battle(m, [&](u32 i, u32, u32 q) { if (i != id || !q) return; int captain = (s16)m.rd<u16>(q + 0x169); if (captain != -1) m.invoke(0x4db10, captain); // what 0x208bc-0x20aa7 does when a ship is boarded
				m.wr<u16>(q + 0x169, 0xffff); for (int at : { 0x151, 0x153, 0x155 }) m.wr<u16>(q + at, 10); m.wr<u8>(q + 0x136, 6); m.wr<u8>(q + 0xa74, 0); m.wr<u32>(q + 0xa75, 0); }); }
			else if (c == "scripts") { s >> name; m.scripts_.heard = name != "on" ? std::function<void(const std::string &)>() : [&](const std::string &t) { u32 h = 2166136261u; for (u8 q : t) h = (h ^ q) * 16777619u; printf("SCRIPT %08x %d\n", h, (int)t.size()); }; }
			else if (c == "spots") { x = 16; s >> x; printf("SPOTS %s\n", story::spots(m, std::max(2, x)).c_str()); }
			else if (c == "trace") { s >> name; m.trace = name == "on"; }
			else if (c == "where") { printf("eip %x", m.eip - Machine::SHIFT); for (int i = 0; i < 400; i++) { u32 v = 0; try { v = m.rd<u32>(m.r[ESP] + 4 * i) - Machine::SHIFT; } catch (Fault &) { break; } if (v >= 0x10000 && v < 0xb5b4d) printf(" %x", v); } printf("\n"); }
			else if (c == "map") { // of a battle
				std::vector<u8> q; int w, h; const auto &v = m.battle_map.view; if (int more; s >> more) { m.battle_map.set(more); continue; } if (m.indices(q, w, h)) m.replace(q, w, h); if (!v.on) { printf("no map\n"); continue; }
				printf("map %d at %d,%d 1:%d home %d,%d light %d wind %d mark %d,%d hover %d chosen %d blink %d square %d,%d %d,%d label %d,%d %d,%d menu %d,%d %d,%d by %d pointer %d,%d %dx%d flag %d buttons %d%d%d%d%d%d\n", v.land, v.x, v.y, v.scale, v.home_x, v.home_y, v.light, v.wind, v.mark_x, v.mark_y, v.hover, v.chosen, v.blink,
					v.square.x, v.square.y, v.square.right, v.square.bottom, v.label.x, v.label.y, v.label.right, v.label.bottom, v.menu.x, v.menu.y, v.menu.right, v.menu.bottom, v.menu_by, v.pointer_x, v.pointer_y, v.pointer_w, v.pointer_h, v.flag, v.buttons[0], v.buttons[1], v.buttons[2], v.buttons[3], v.buttons[4], v.buttons[5]);
				for (auto &t : v.things) printf("  %d,%d -> %d,%d kind %d turn %d size %d big %d country %d captain %d house %d\n", t.x, t.y, (t.x - v.x) / v.scale + 239, -(t.y - v.y) / v.scale + 239, t.kind, t.turn, t.size, t.big, t.country, t.captain, t.house);
			}
			else if (c == "hold") { int b; s >> x >> y >> b; m.mouse(x, y, b); run(60); } // buttons that stay down
			else if (c == "sound") { s >> name; m.sound.enabled = name == "on"; } else if (c == "drag") { int x2, y2; s >> x >> y >> x2 >> y2; m.mouse(x, y, 0); run(60); m.mouse(x, y, 1); run(80); m.mouse(x2, y2, 1); run(80); m.mouse(x2, y2, 0); run(60); }
			else if (c == "log") m.log(line); else { fprintf(stderr, "bad step: %s\n", line.c_str()); return 2; }
			fflush(stdout);
		}
	} catch (Quit &) {
	} catch (std::exception &e) { printf("STOPPED at %.0f ms: %s\n", m.ms(), e.what()); shot("stopped"); code = 1;
#ifdef CPU_TRACE
		m.print_jumps();
#endif
	}
	double t = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count(); printf("%.0f ms of game time in %.1f s, %.0f million instructions/s%s\n", m.ms(), t, m.executed / t / 1e6, m.quit ? ", the game quit" : ""); return code;
}
