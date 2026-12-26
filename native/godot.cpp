// Makes the player available to Godot as the class OriginalGame. Uses Godot's plain C interface, so nothing else is needed to build.
#include "fencers.h"
#include "films.h"
#include "land.h"
#include "third_party/gdextension_interface.h"

namespace {
GDExtensionClassLibraryPtr library; GDExtensionInterfaceGetProcAddress proc;
template <class F> F api(const char *name) { return (F)proc(name); }
#define API(type, name) static const auto name = api<type>(#name)

struct Name { // StringName
	alignas(8) u8 d[8] = {}; explicit Name(const char *s) { API(GDExtensionInterfaceStringNameNewWithLatin1Chars, string_name_new_with_latin1_chars); string_name_new_with_latin1_chars(d, s, false); }
	~Name() { static const auto f = api<GDExtensionInterfaceVariantGetPtrDestructor>("variant_get_ptr_destructor")(GDEXTENSION_VARIANT_TYPE_STRING_NAME); f(d); }
	Name(const Name &) = delete;
};
void destroy_string(void *s) { static const auto f = api<GDExtensionInterfaceVariantGetPtrDestructor>("variant_get_ptr_destructor")(GDEXTENSION_VARIANT_TYPE_STRING); f(s); }
template <int TYPE> void give(GDExtensionUninitializedVariantPtr r, void *v) { static const auto f = api<GDExtensionInterfaceGetVariantFromTypeConstructor>("get_variant_from_type_constructor")((GDExtensionVariantType)TYPE); f(r, v); }
template <int TYPE> void take(void *r, GDExtensionConstVariantPtr v) { static const auto f = api<GDExtensionInterfaceGetVariantToTypeConstructor>("get_variant_to_type_constructor")((GDExtensionVariantType)TYPE); f(r, (GDExtensionVariantPtr)v); }
void give_int(GDExtensionVariantPtr r, s64 v) { give<GDEXTENSION_VARIANT_TYPE_INT>(r, &v); }
void give_text(GDExtensionVariantPtr r, const std::string &s) {
	API(GDExtensionInterfaceStringNewWithUtf8CharsAndLen, string_new_with_utf8_chars_and_len); alignas(8) u8 t[8]; string_new_with_utf8_chars_and_len(t, s.data(), (GDExtensionInt)s.size()); give<GDEXTENSION_VARIANT_TYPE_STRING>(r, t); destroy_string(t);
}
s64 as_int(GDExtensionConstVariantPtr v) { s64 i = 0; take<GDEXTENSION_VARIANT_TYPE_INT>(&i, v); return i; }
double as_double(GDExtensionConstVariantPtr v) { double i = 0; take<GDEXTENSION_VARIANT_TYPE_FLOAT>(&i, v); return i; }
std::string as_text(GDExtensionConstVariantPtr v) {
	API(GDExtensionInterfaceStringToUtf8Chars, string_to_utf8_chars); alignas(8) u8 t[8]; take<GDEXTENSION_VARIANT_TYPE_STRING>(t, v);
	std::string s((size_t)string_to_utf8_chars(t, nullptr, 0), 0); string_to_utf8_chars(t, s.data(), (GDExtensionInt)s.size()); destroy_string(t); return s;
}
std::vector<u8> as_bytes(GDExtensionConstVariantPtr v) {
	API(GDExtensionInterfaceVariantCall, variant_call); API(GDExtensionInterfaceVariantDestroy, variant_destroy); API(GDExtensionInterfacePackedByteArrayOperatorIndexConst, packed_byte_array_operator_index_const);
	static const auto inside = api<GDExtensionInterfaceGetVariantGetInternalPtrFunc>("variant_get_ptr_internal_getter")(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY);
	alignas(8) u8 n[40]; GDExtensionCallError e; Name size("size"); variant_call((GDExtensionVariantPtr)v, size.d, nullptr, 0, n, &e); s64 count = as_int(n); variant_destroy(n); if (count <= 0) return {};
	const u8 *p = packed_byte_array_operator_index_const(inside((GDExtensionVariantPtr)v), 0); return std::vector<u8>(p, p + count);
}
// A new packed array in r; returns its data.
template <int TYPE> void *give_array(GDExtensionVariantPtr r, s64 size) {
	API(GDExtensionInterfaceVariantCall, variant_call); API(GDExtensionInterfaceVariantDestroy, variant_destroy);
	static const auto make = api<GDExtensionInterfaceVariantGetPtrConstructor>("variant_get_ptr_constructor")((GDExtensionVariantType)TYPE, 0); static const auto drop = api<GDExtensionInterfaceVariantGetPtrDestructor>("variant_get_ptr_destructor")((GDExtensionVariantType)TYPE);
	static const auto inside = api<GDExtensionInterfaceGetVariantGetInternalPtrFunc>("variant_get_ptr_internal_getter")((GDExtensionVariantType)TYPE);
	alignas(8) u8 a[16] = {}, n[40], ret[40]; make(a, nullptr); give<TYPE>(r, a); drop(a); give_int(n, size); GDExtensionConstVariantPtr args[] = { n }; GDExtensionCallError e; Name resize("resize"); variant_call(r, resize.d, args, 1, ret, &e); variant_destroy(ret); variant_destroy(n);
	if (!size) return nullptr; void *p = inside(r);
	if constexpr (TYPE == GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY) { API(GDExtensionInterfacePackedByteArrayOperatorIndex, packed_byte_array_operator_index); return packed_byte_array_operator_index(p, 0); }
	else if constexpr (TYPE == GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY) { API(GDExtensionInterfacePackedFloat32ArrayOperatorIndex, packed_float32_array_operator_index); return packed_float32_array_operator_index(p, 0); }
	else { API(GDExtensionInterfacePackedVector2ArrayOperatorIndex, packed_vector2_array_operator_index); return packed_vector2_array_operator_index(p, 0); }
}

struct Game { std::unique_ptr<Player> p = std::make_unique<Player>(); std::vector<u8> px, before; std::vector<s16> pcm; std::vector<float> moved; Ground land; Films films; int w = 0, h = 0, old_w = 0, old_h = 0; };
using Args = const GDExtensionConstVariantPtr *; using Ret = GDExtensionVariantPtr;
struct Method { const char *name; std::vector<int> args; int result; void (*call)(Game &, Args, Ret); };
enum { NIL = GDEXTENSION_VARIANT_TYPE_NIL, BOOL = GDEXTENSION_VARIANT_TYPE_BOOL, INT = GDEXTENSION_VARIANT_TYPE_INT, FLOAT = GDEXTENSION_VARIANT_TYPE_FLOAT, STRING = GDEXTENSION_VARIANT_TYPE_STRING, BYTES = GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, VECTORS = GDEXTENSION_VARIANT_TYPE_PACKED_VECTOR2_ARRAY, FLOATS = GDEXTENSION_VARIANT_TYPE_PACKED_FLOAT32_ARRAY };
const Method METHODS[] = {
	{ "start", { STRING, STRING, STRING, BOOL, INT }, STRING, [](Game &g, Args a, Ret r) { bool on = as_int(a[3]); give_text(r, g.p->start(as_text(a[0]), as_text(a[1]), as_text(a[2]), on, (int)as_int(a[4]))); } },
	{ "stop", {}, NIL, [](Game &g, Args, Ret) { g.films.close(); g.p->stop(); } },
	{ "is_running", {}, INT, [](Game &g, Args, Ret r) { give_int(r, g.p->running); } },
	{ "set_paused", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->paused = as_int(a[0]) != 0; } },
	{ "set_speed", { FLOAT }, NIL, [](Game &g, Args a, Ret) { if (!g.p->running) g.p->machine->speed = std::max(1.0, as_double(a[0])) * 1e6; } },
	{ "set_clock", { INT, INT, INT, FLOAT }, NIL, [](Game &g, Args a, Ret) { if (g.p->running) return; auto &m = *g.p->machine; m.year = (int)as_int(a[0]); m.month = (int)as_int(a[1]); m.day = (int)as_int(a[2]); m.day_ms = as_double(a[3]) * 1000; } },
	{ "set_skip_intro", { BOOL }, NIL, [](Game &g, Args a, Ret) { if (!g.p->running) g.p->machine->skip_intro = as_int(a[0]) != 0; } },
	{ "set_recruits", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_recruits(as_int(a[0]) != 0); } }, // see fixes.h
	{ "set_smooth", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_smooth(as_int(a[0]) != 0); } }, // speech and effects without hiss
	{ "set_notes", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_notes(as_int(a[0]) != 0); } }, // the price notebook
	{ "set_crew", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_crew(as_int(a[0]) != 0); } }, // the page "Crew and Pay"
	{ "set_battle_fixes", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_battle_fixes(as_int(a[0]) != 0); } }, // see repairs.h
	{ "set_contact", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_contact(as_int(a[0]) != 0); } }, // ships that touch, see contact.h
	{ "set_trade_fix", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_trade_fix(as_int(a[0]) != 0); } }, // see fixes.h
	{ "set_light", { INT, INT, INT }, NIL, [](Game &g, Args a, Ret) { g.p->set_light(as_int(a[0]) / 256.f, as_int(a[1]) / 256.f, as_int(a[2]) / 256.f); } }, // on the ships of battles without the original sky, 256 for as they are
	{ "set_deck_art", { INT }, NIL, [](Game &g, Args a, Ret) { g.p->set_deck_art((int)as_int(a[0])); } }, // which decks are left out in battles: 1 bow, 2 right, 4 stern, 8 left; 16 sky and sea; 32 ships, 64 smoke, shots and fire, 512 pieces on the water, these only together with 16
	{ "set_deadlines", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_deadlines(as_int(a[0]) != 0); } }, // the days left for the Indian treasure
	{ "set_battle_width", { INT }, NIL, [](Game &g, Args a, Ret) { g.p->set_battle_width((int)as_int(a[0])); } }, // see wide.h
	{ "set_fast", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->fast = as_int(a[0]) != 0; } },
	{ "get_corrections", {}, INT, [](Game &g, Args, Ret r) { give_int(r, g.p->corrections()); } }, // how many are in place, -1 when some are not. For tests
	{ "get_mode", {}, INT, [](Game &g, Args, Ret r) { give_int(r, g.p->playing); } }, // 0 scenes, 1 battle, 2 fencing
	{ "get_own_ship", {}, INT, [](Game &g, Args, Ret r) { give_int(r, g.p->own_ship); } }, // the class of the hero's own ship, 0 to 9 in the order of picture_deck; -1 when there is none yet
	// The whole state of the game, for saving anywhere. load_state returns an error text, or nothing.
	{ "save_state", {}, BYTES, [](Game &g, Args, Ret r) { auto d = g.p->snapshot(); void *p = give_array<BYTES>(r, (s64)d.size()); if (!d.empty()) memcpy(p, d.data(), d.size()); } },
	{ "load_state", { BYTES }, STRING, [](Game &g, Args a, Ret r) { give_text(r, g.p->resume(as_bytes(a[0]))); } },
	{ "take_moment", {}, STRING, [](Game &g, Args, Ret r) { auto [began, place] = g.p->moment(); give_text(r, began ? std::to_string(began) + " " + place : ""); } }, // the number is a Moments::Moment
	{ "key", { INT }, NIL, [](Game &g, Args a, Ret) { g.p->key((int)as_int(a[0]) & 255); } },
	{ "mouse", { INT, INT, INT }, NIL, [](Game &g, Args a, Ret) { g.p->mouse((int)as_int(a[0]), (int)as_int(a[1]), (int)as_int(a[2])); } },
	// RGBA pixels of the newest picture; empty when nothing changed since the last call.
	{ "take_picture", {}, BYTES, [](Game &g, Args, Ret r) { if (!g.px.empty()) g.before = g.px, g.old_w = g.w, g.old_h = g.h; bool ok = g.p->picture(g.px, g.w, g.h); size_t n = ok ? g.px.size() : 0; void *d = give_array<BYTES>(r, (s64)n); if (n) memcpy(d, g.px.data(), n); } },
	// Makes that picture again at once, for example because there is a new person now who is to be left out; also while the game is paused.
	{ "look_again", {}, NIL, [](Game &g, Args, Ret) { g.p->look_again(); } },
	{ "picture_width", {}, INT, [](Game &g, Args, Ret r) { give_int(r, g.w); } }, { "picture_height", {}, INT, [](Game &g, Args, Ret r) { give_int(r, g.h); } },
	// Where it differs from the picture taken before it: position and size of each part. Everything when the size is another.
	{ "picture_changes", {}, VECTORS, [](Game &g, Args, Ret r) {
		std::vector<int> c{ 0, 0, g.w, g.h }; if (g.w == g.old_w && g.h == g.old_h && g.before.size() == g.px.size()) c = Player::changes(g.before, g.px, g.w, g.h);
		float *d = (float *)give_array<VECTORS>(r, (s64)c.size() / 2); for (size_t i = 0; i < c.size(); i++) d[i] = (float)c[i];
	} },
	// The menu icons to take out of the picture, as in icons.h; nothing to leave them. Returns whether the data was right.
	{ "set_icons", { BYTES }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.p->set_icons(as_bytes(a[0]))); } },
	// The fonts of the text to take out of the picture, as in texts.h; nothing to leave it. Returns whether the data was right.
	{ "set_fonts", { BYTES }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.p->set_fonts(as_bytes(a[0]))); } },
	// The text taken out of the newest picture. For each 8 numbers of 16 bits: font, x, y, width, height, number of letters, whether there is a shade and
	// whether something covers it; then the colours of the letters and of the shade (3 bytes each), the letters in code page 437, and if it is covered
	// 255 for each covered pixel, with 2 pixels more on all sides.
	{ "picture_texts", {}, BYTES, [](Game &g, Args, Ret r) {
		std::vector<u8> d; for (auto &t : g.p->written) {
			bool covered = std::count(t.front.begin(), t.front.end(), 1); for (int v : { t.font, t.x, t.y, t.w, t.h, (int)t.text.size(), (int)(t.shade >= 0), (int)covered }) d.push_back((u8)v), d.push_back((u8)(v >> 8));
			d.insert(d.end(), t.rgb, t.rgb + 6); d.insert(d.end(), t.text.begin(), t.text.end()); if (covered) for (u8 f : t.front) d.push_back(f ? 255 : 0);
		}
		void *p = give_array<BYTES>(r, (s64)d.size()); if (!d.empty()) memcpy(p, d.data(), d.size());
	} },
	// The icons taken out of the newest picture. For each 9 numbers of 16 bits: icon, state, x, y, width, height and red, green and blue in 1/256;
	// then a byte for each pixel, 255 where something is in front of the icon.
	{ "picture_icons", {}, BYTES, [](Game &g, Args, Ret r) {
		std::vector<u8> d; for (auto &i : g.p->taken) { auto num = [&](int v) { d.push_back((u8)v); d.push_back((u8)(v >> 8)); }; for (int v : { i.icon, i.state, i.x, i.y, i.w, i.h }) num(v); for (float t : i.tint) num((int)(t * 256)); for (u8 f : i.front) d.push_back(f ? 255 : 0); }
		void *p = give_array<BYTES>(r, (s64)d.size()); if (!d.empty()) memcpy(p, d.data(), d.size());
	} },
	// New people, see people.h: whether they are taken out of the picture at all; the original's picture of a name (width and height as 16-bit numbers, then its
	// colour numbers); whether there is a new one of it, without which that person stays in the picture; and that a name is not needed any more.
	{ "set_people", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_people(as_int(a[0]) != 0); } },
	{ "add_person", { STRING, BYTES }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.p->add_person(as_text(a[0]), as_bytes(a[1]))); } },
	{ "person_ready", { STRING, BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->person_ready(as_text(a[0]), as_int(a[1]) != 0); } },
	{ "forget_person", { STRING }, NIL, [](Game &g, Args a, Ret) { g.p->forget_person(as_text(a[0])); } },
	// The people of the newest picture; empty when nobody is there. 6 numbers of 16 bits: how many layers, how many names of the cast, and position and size of the part that
	// something else is in front of; the 256 colours as they are now (3 bytes each); the names of the cast, 12 bytes each; for each layer, from the back to the front, its
	// name (12 bytes) and 10 numbers: kind (0 figure, 1 portrait, 2 glass), x, y, width, height, red, green and blue in 1/256 (of the glass: its colour), whether it was taken out, 0;
	// then for each pixel of the covered part 16 bits, one for each layer.
	{ "picture_people", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto &q = g.p->room; std::vector<u8> d; auto num = [&](int v) { d.push_back((u8)v); d.push_back((u8)(v >> 8)); }; auto name = [&](const std::string &s) { for (size_t i = 0; i < 12; i++) d.push_back(i < s.size() ? (u8)s[i] : 0); };
		if (!q.layers.empty() || !q.cast.empty()) {
			int l = 640, t = 480, right = 0, bottom = 0; if (!q.front.empty()) for (int y = 0; y < 480; y++) for (int x = 0; x < 640; x++) if (q.front[y * 640 + x]) l = std::min(l, x), right = std::max(right, x + 1), t = std::min(t, y), bottom = y + 1;
			if (right <= l) l = t = right = bottom = 0;
			for (int v : { (int)q.layers.size(), (int)q.cast.size(), l, t, right - l, bottom - t }) num(v); for (u8 c : q.palette) d.push_back((u8)(c * 255 / 63)); for (auto &c : q.cast) name(c);
			for (auto &i : q.layers) { name(i.name); for (int v : { i.kind, i.x, i.y, i.w, i.h }) num(v); for (int k = 0; k < 3; k++) num(i.kind == People::GLASS ? i.colour[k] : (int)(i.tint[k] * 256)); num(i.taken); num(0); }
			for (int y = t; y < bottom; y++) for (int x = l; x < right; x++) num(q.front[y * 640 + x]);
		}
		void *p = give_array<BYTES>(r, (s64)d.size()); if (!d.empty()) memcpy(p, d.data(), d.size());
	} },
	// New papers and maps, see papers.h: the original's, to find them; nothing for none. Returns whether the data was right. And whether the chart of a voyage is left out of the picture.
	{ "set_papers", { BYTES }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.p->set_papers(as_bytes(a[0]))); } },
	{ "set_voyages", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_voyages(as_int(a[0]) != 0); } },
	// The paper or map of the newest picture; empty when there is none. Its name (12 bytes); 8 numbers of 16 bits: width, height, red, green and blue in 1/256, how many marks and places of the
	// way, how long the text is; for each mark 6 numbers: Papers::Kind, what, x, y, width, height; for each place x and y; the text in code page 437; then a byte for each pixel, see Papers::Page.
	{ "picture_paper", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto *q = g.p->paper.get(); std::vector<u8> d; auto num = [&](int v) { d.push_back((u8)v); d.push_back((u8)(v >> 8)); };
		if (q) {
			for (size_t i = 0; i < 12; i++) d.push_back(i < q->name.size() ? (u8)q->name[i] : 0); for (int v : { q->w, q->h, (int)(q->tint[0] * 256), (int)(q->tint[1] * 256), (int)(q->tint[2] * 256), (int)q->marks.size(), (int)q->way.size(), (int)q->text.size() }) num(v);
			for (auto &k : q->marks) for (int v : { k.kind, k.what, k.x, k.y, k.w, k.h }) num(v); for (auto &[x, y] : q->way) num(x), num(y); d.insert(d.end(), q->text.begin(), q->text.end()); d.insert(d.end(), q->front.begin(), q->front.end());
		}
		void *p = give_array<BYTES>(r, (s64)d.size()); if (!d.empty()) memcpy(p, d.data(), d.size());
	} },
	// New towns and rooms, see places.h: whether they are looked for at all, and the original's picture of one: the number in its name and its 640x480 colour numbers, and after them the things that may lie there.
	{ "set_places", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_places(as_int(a[0]) != 0); } },
	{ "add_place", { INT, BYTES }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.p->add_place((int)as_int(a[0]), as_bytes(a[1]))); } },
	// The place of the newest picture; empty when it is off. 18 numbers of 16 bits: the place the game is in (-1 at sea), that which is seen or -1, hour, weather, how bright the
	// picture is while it fades, of 256, the weather that comes next, which thing lies there or -1, position and size of the part that something is in front of, the same of the scroll with a name, and its red, green and blue, of 256; then for each pixel of that part 255 where it is so.
	{ "picture_place", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto &q = g.p->place; int l = 640, t = 480, right = 0, bottom = 0; std::vector<u8> d; if (q.wanted >= 0 || q.number >= 0) {
			for (size_t i = 0; i < q.front.size(); i++) if (q.front[i]) { const int x = (int)(i % 640), y = (int)(i / 640); l = std::min(l, x); right = std::max(right, x + 1); t = std::min(t, y); bottom = y + 1; }
			if (right <= l) l = t = right = bottom = 0;
			for (int v : { q.wanted, q.number, q.hour, q.weather, q.bright, q.coming, q.thing, l, t, right - l, bottom - t, q.sign[0], q.sign[1], q.sign[2], q.sign[3], q.paper[0], q.paper[1], q.paper[2] }) d.push_back((u8)v), d.push_back((u8)(v >> 8)); for (int y = t; y < bottom; y++) for (int x = l; x < right; x++) d.push_back(q.front[y * 640 + x] ? 255 : 0);
		}
		void *p = give_array<BYTES>(r, (s64)d.size()); if (!d.empty()) memcpy(p, d.data(), d.size());
	} },
	// The parts of the menu pages and boxes to look for, as in pages.h; nothing to leave them. Returns whether the data was right.
	{ "set_pages", { BYTES }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.p->set_pages(as_bytes(a[0]))); } },
	// The page and the boxes of the newest picture; empty when there is none. 12 numbers of 16 bits: page (65535 for none), whether the left and the right half are
	// the chosen one, the panel of each, red, green and blue in 1/256, how many boxes, marks and ways, the language of the game (0 to 2); 5 for each box (id, x, y,
	// width, height), 6 for each mark (id, state, x, y, width, height), 7 for each way (x, y, width, height, knob from and to, whether it is upright); then for each
	// pixel 255 where the original still has to be seen.
	{ "picture_page", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto &v = g.p->page; std::vector<u8> d; auto num = [&](int n) { d.push_back((u8)n); d.push_back((u8)(n >> 8)); };
		if (v.on()) { for (int n : { v.page, v.chosen[0], v.chosen[1], v.panel[0], v.panel[1], (int)(v.tint[0] * 256), (int)(v.tint[1] * 256), (int)(v.tint[2] * 256), (int)v.boxes.size(), (int)v.marks.size(), (int)v.ways.size(), v.language }) num(n);
			for (auto &b : v.boxes) for (int n : { b.id, b.x, b.y, b.w, b.h }) num(n); for (auto &m : v.marks) for (int n : { m.id, m.state, m.x, m.y, m.w, m.h }) num(n); for (auto &w : v.ways) for (int n : { w.x, w.y, w.w, w.h, w.from, w.to, (int)w.upright }) num(n); }
		const size_t head = d.size(), n = v.on() ? head + v.front.size() : 0; u8 *p = (u8 *)give_array<BYTES>(r, (s64)n); if (!n) return; memcpy(p, d.data(), head); for (size_t i = 0; i < v.front.size(); i++) p[head + i] = v.front[i] ? 255 : 0;
	} },
	// The deck left out of the newest picture: view (0 bow, 1 right, 2 stern, 3 left), damage (0 to 5), guns on this side (none at bow and stern: the original does not show those), class of the ship; then 255
	// for each of the middle 320x200 pixels that lies on top of it. Empty when there is none.
	{ "picture_deck", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto &d = g.p->deck; const bool on = d.view >= 0 && g.p->front.size() == 64000; u8 *p = (u8 *)give_array<BYTES>(r, on ? 64004 : 0); if (!on) return;
		p[0] = (u8)d.view; p[1] = (u8)d.damage; p[2] = (u8)d.guns; p[3] = (u8)d.ship; for (int i = 0; i < 64000; i++) p[4 + i] = g.p->front[i] ? 255 : 0;
	} },
	// The sword fight left out of the newest picture (1024 in set_deck_art): the numbers of View in duel.h, 32 bits each, and if something else is on the screen 255 for each
	// of the 320x200 pixels where it is. Empty when there is none.
	{ "picture_duel", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto &d = g.p->fight; const auto &f = g.p->fight_front; static_assert(sizeof d == 4 * 38); u8 *p = (u8 *)give_array<BYTES>(r, d.on ? (s64)(sizeof d + f.size()) : 0); if (!d.on) return;
		memcpy(p, &d, sizeof d); for (size_t i = 0; i < f.size(); i++) p[sizeof d + i] = f[i] ? 255 : 0;
	} },
	{ "duel_ready", { BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->set_fight_ready(as_int(a[0]) != 0); } }, // whether the new picture of a sword fight can be shown; until then the original's stays
	// The sky and sea left out of the newest picture, see Sea in wide.h. Empty when there is none. 32 numbers of 32 bits: width of the picture, kind, hour,
	// weather, wave, heading, lightning, roll, strips, ends (4), at (2), map (2), eye, horizon, focus, how bright the colours are now, 1/256, and the wind (2); the 80x80
	// heights; then for each pixel 0 where the new sky or sea has to be.
	{ "picture_sea", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto *s = g.p->sea.get(); const bool on = s && s->on; u8 *p = (u8 *)give_array<BYTES>(r, on ? 128 + 6400 + (s64)s->rest.size() : 0); if (!on) return; memset(p, 0, 128 + 6400);
		const int n[] = { s->width, s->kind, s->hour, s->weather, s->wave, s->heading, s->lightning, s->roll, s->strips, s->ends[0], s->ends[1], s->ends[2], s->ends[3], s->at[0], s->at[1], s->map[0], s->map[1], s->eye, s->horizon, s->focus, s->bright, s->wind[0], s->wind[1] }; memcpy(p, n, sizeof n);
		if (s->heights.size() == 6400) memcpy(p + 128, s->heights.data(), 6400); memcpy(p + 128 + 6400, s->rest.data(), s->rest.size());
	} },
	// The ships left out of the same picture, from far to near, see Ship in wide.h: for each 11 numbers of 32 bits.
	{ "picture_ships", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto *s = g.p->sea.get(); const size_t n = s && s->on ? s->ships.size() : 0; u8 *p = (u8 *)give_array<BYTES>(r, (s64)n * 44);
		for (size_t i = 0; i < n; i++, p += 44) { const auto &a = s->ships[i]; const int v[] = { (int)a.id, a.kind, a.country, a.damage, a.states, a.hull, a.right, a.ahead, a.down }; memcpy(p, v, 36); memcpy(p + 36, &a.to_right, 4); memcpy(p + 40, &a.to_ahead, 4); }
	} },
	// The same between two steps of the game, delta seconds after the last call, see motion.h: the 32 numbers of picture_sea, the 80x80 heights and the 11 numbers of each ship, of its own number the
	// last 24 bits. Empty when nothing has moved.
	{ "picture_motion", { FLOAT }, FLOATS, [](Game &g, Args a, Ret r) { auto &m = g.moved; const bool on = g.p->motion(as_double(a[0]) * 1000, m); void *p = give_array<FLOATS>(r, on ? (s64)m.size() : 0); if (on) memcpy(p, m.data(), m.size() * 4); } },
	// Smoke, shots, splashes, hits and fire left out of the same picture, see Effect in wide.h: for each 11 numbers of 32 bits.
	{ "picture_effects", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto *s = g.p->sea.get(); const size_t n = s && s->on ? s->effects.size() : 0; static_assert(sizeof(decltype(s->effects)::value_type) == 44); void *p = give_array<BYTES>(r, (s64)n * 44); if (n) memcpy(p, s->effects.data(), n * 44);
	} },
	// The land of the same picture, see Thing in wide.h: the number of its map in LAND.RES, then 7 numbers of 32 bits for each thing on it. Empty when there is none.
	{ "picture_land", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto *s = g.p->sea.get(); const size_t n = s && s->on && s->map_of_land >= 0 ? s->things.size() : 0; static_assert(sizeof(decltype(s->things)::value_type) == 28); const bool on = s && s->on && s->map_of_land >= 0;
		u8 *p = (u8 *)give_array<BYTES>(r, on ? 4 + (s64)n * 28 : 0); if (!on) return; memcpy(p, &s->map_of_land, 4); if (n) memcpy(p + 4, s->things.data(), n * 28);
	} },
	{ "change_deck_art", { INT, BOOL }, NIL, [](Game &g, Args a, Ret) { g.p->change_deck_art((int)as_int(a[0]), as_int(a[1]) != 0); } }, // sets or clears some of the bits of set_deck_art
	// The instruments and messages left out of the same picture, see Panel in wide.h: for each its kind, x, y (of 640x400), step, how many numbers and how many words, then the numbers, all
	// of 32 bits, then for each word its length as 32 bits and its letters in code page 437.
	{ "picture_panels", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto *s = g.p->sea.get(); std::vector<u8> d; auto num = [&](int v) { for (int k = 0; k < 32; k += 8) d.push_back((u8)(v >> k)); };
		if (s && s->on) for (auto &p : s->panels) { for (int v : { p.kind, p.x, p.y, p.step, (int)p.v.size(), (int)p.words.size() }) num(v); for (int v : p.v) num(v); for (auto &t : p.words) { num((int)t.size()); d.insert(d.end(), t.begin(), t.end()); } }
		void *p = give_array<BYTES>(r, (s64)d.size()); if (!d.empty()) memcpy(p, d.data(), d.size());
	} },
	// New mouse pointers, see pointers.h: the original's, which are then left out of the picture (nothing: they stay), and which one the newest picture had:
	// its number, x, y, width, height and red, green and blue in 1/256. Empty when there is none.
	{ "set_pointers", { BYTES }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.p->set_pointers(as_bytes(a[0]))); } },
	{ "picture_pointer", {}, VECTORS, [](Game &g, Args, Ret r) {
		const auto &p = g.p->pointer; float *d = (float *)give_array<VECTORS>(r, p.shape >= 0 ? 4 : 0); if (p.shape < 0) return;
		int i = 0; for (int v : { p.shape, p.x, p.y, p.w, p.h }) d[i++] = (float)v; for (float t : p.tint) d[i++] = t * 256;
	} },
	// What this pointer is over, if a click there hits text, see hover.h: a Hover::Kind, x, y, width, height, 0. Empty when nothing.
	{ "picture_target", {}, VECTORS, [](Game &g, Args, Ret r) { const auto &t = g.p->target; float *d = (float *)give_array<VECTORS>(r, t.kind ? 3 : 0); if (t.kind) for (int v : { t.kind, t.x, t.y, t.w, t.h, 0 }) *d++ = (float)v; } },
	// The map of a battle, see battle_map.h: how many pixels of the original wider the new one is at each side, or -1 when there is none.
	{ "set_battle_map", { INT }, NIL, [](Game &g, Args a, Ret) { g.p->set_battle_map((int)as_int(a[0])); } },
	// What it shows in the newest picture; empty while it is closed. 43 numbers of 32 bits: those of View in their order and how many things; 9 for each thing; then the
	// picture of the pointer, RGBA.
	{ "picture_battle_map", {}, BYTES, [](Game &g, Args, Ret r) {
		const auto &v = g.p->map; const size_t n = v.things.size(); static_assert(sizeof v.things[0] == 36); u8 *p = (u8 *)give_array<BYTES>(r, v.on ? (s64)(172 + n * 36 + v.pointer.size()) : 0); if (!v.on) return; const int all = (int)n;
		memcpy(p, &v.on, 168); memcpy(p + 168, &all, 4); if (n) memcpy(p + 172, v.things.data(), n * 36); if (!v.pointer.empty()) memcpy(p + 172 + n * 36, v.pointer.data(), v.pointer.size());
	} },
	// The film the newest picture is from, as "START0 12" with the number of its picture from 1 (0 before the first), or "credits 533" with the rows they have rolled; or nothing.
	{ "picture_film", {}, STRING, [](Game &g, Args, Ret r) { const auto &f = g.p->film; give_text(r, f.credits ? "credits " + std::to_string(f.picture) : f.name.empty() ? "" : f.name + " " + std::to_string(f.picture)); } },
	// Reading films ahead of the game, see films.h. set_letters: the table of the shapes of the letters; returns whether the data was right. open_film: the name of a
	// film and Films::Part in 32-bit numbers. film_facts: JSON, nothing until it is read. film_now: the picture that is shown; it and those behind it are prepared.
	// film_has: whether a picture is ready. film_picture: RGBA. film_changes: like picture_changes, from the picture before it.
	{ "set_letters", { BYTES }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.films.letters.read(as_bytes(a[0]))); } },
	{ "open_film", { STRING, BYTES }, NIL, [](Game &g, Args a, Ret) { const auto d = as_bytes(a[1]); std::vector<Films::Part> parts(d.size() / sizeof(Films::Part)); if (!parts.empty()) memcpy(parts.data(), d.data(), parts.size() * sizeof(Films::Part)); g.films.open(g.p->machine->drives, g.p->cd_place, as_text(a[0]), std::move(parts)); } },
	{ "close_film", {}, NIL, [](Game &g, Args, Ret) { g.films.close(); } },
	{ "film_facts", {}, STRING, [](Game &g, Args, Ret r) { give_text(r, g.films.facts()); } },
	{ "film_now", { INT }, NIL, [](Game &g, Args a, Ret) { g.films.now((int)as_int(a[0])); } },
	{ "film_has", { INT }, INT, [](Game &g, Args a, Ret r) { give_int(r, g.films.ready((int)as_int(a[0]))); } },
	{ "film_picture", { INT }, BYTES, [](Game &g, Args a, Ret r) { const auto d = g.films.picture((int)as_int(a[0])); void *p = give_array<BYTES>(r, (s64)d.size()); if (!d.empty()) memcpy(p, d.data(), d.size()); } },
	{ "film_changes", { INT }, VECTORS, [](Game &g, Args a, Ret r) { const auto c = g.films.changes((int)as_int(a[0])); float *d = (float *)give_array<VECTORS>(r, (s64)c.size() / 2); for (size_t i = 0; i < c.size(); i++) d[i] = (float)c[i]; } },
	// The words of the credits: their six pictures under each other, as colour numbers 0 to 4 with this width. JSON: for each line x, y of the foot, the text, and where each
	// letter begins and its word ends.
	{ "read_credits", { BYTES, INT }, STRING, [](Game &g, Args a, Ret r) {
		auto d = as_bytes(a[0]); const int w = (int)as_int(a[1]); std::string s = "["; if (w > 0) { for (u8 &c : d) c = (c >= 2) + (c >= 4);
			for (auto &l : g.films.letters.lines(d, w, (int)(d.size() / w), g.films.letters.credits, true)) { s += (s.size() > 1 ? ",[" : "[") + std::to_string(l.x) + "," + std::to_string(l.y) + "," + Films::quoted(l.text, true); for (auto *v : { &l.places, &l.ends }) { s += ",["; for (size_t i = 0; i < v->size(); i++) s += (i ? "," : "") + std::to_string((*v)[i]); s += "]"; } s += "]"; } }
		give_text(r, s + "]");
	} },
	// The new ground, see land.h; these may be called by another thread than the rest. make_land: an entry of LAND.RES, a Ground::Look and any number of Ground::Spot
	// as 32-bit numbers; land_part: 0 the heights as 16-bit numbers, 1 the slopes, 2 the cover, 3 the original's heights, 4 how high each square is as 32-bit numbers; land_plants: column, row and a Ground::Sowing.
	{ "make_land", { BYTES, BYTES, BYTES }, INT, [](Game &g, Args a, Ret r) {
		const auto map = as_bytes(a[0]), look = as_bytes(a[1]), spots = as_bytes(a[2]); Ground::Look l; std::vector<Ground::Spot> s(spots.size() / sizeof(Ground::Spot)); if (look.size() == sizeof l) memcpy(&l, look.data(), sizeof l); if (!s.empty()) memcpy(s.data(), spots.data(), s.size() * sizeof(Ground::Spot));
		give_int(r, look.size() == sizeof l && g.land.make(map.data(), map.size(), l, s));
	} },
	{ "land_part", { INT }, BYTES, [](Game &g, Args a, Ret r) {
		if (as_int(a[0]) == 0) { const auto &h = g.land.height; auto *p = (u16 *)give_array<BYTES>(r, (s64)h.size() * 2); for (size_t i = 0; i < h.size(); i++) p[i] = Ground::half(h[i]); return; }
		if (as_int(a[0]) == 4) { const auto h = g.land.highest(); void *p = give_array<BYTES>(r, (s64)h.size() * 4); if (!h.empty()) memcpy(p, h.data(), h.size() * 4); return; }
		const auto &v = as_int(a[0]) == 1 ? g.land.slope : as_int(a[0]) == 3 ? g.land.map : g.land.cover; void *p = give_array<BYTES>(r, (s64)v.size()); if (!v.empty()) memcpy(p, v.data(), v.size());
	} },
	{ "land_plants", { INT, INT, BYTES }, BYTES, [](Game &g, Args a, Ret r) {
		Ground::Sowing how; const auto given = as_bytes(a[2]); if (given.size() == sizeof how) memcpy(&how, given.data(), sizeof how); const auto v = g.land.plants((int)as_int(a[0]), (int)as_int(a[1]), how); void *p = give_array<BYTES>(r, (s64)v.size() * 4); if (!v.empty()) memcpy(p, v.data(), v.size() * 4);
	} },
	{ "land_height", { FLOAT, FLOAT }, FLOAT, [](Game &g, Args a, Ret r) { double v = g.land.height_at((float)as_double(a[0]), (float)as_double(a[1])); give<FLOAT>(r, &v); } },
	// A painted picture of a fencer, see fencers.h; this may be called by another thread. RGBA pixels, width, height, 0 to look for the blade, 1 when it is known, 2 to leave it;
	// where it is, as 4 fractions of 32 bits.
	{ "make_fencer", { BYTES, INT, INT, INT, BYTES }, BYTES, [](Game &, Args a, Ret r) {
		const auto d = as_bytes(a[0]), b = as_bytes(a[4]); const s64 w = as_int(a[1]), h = as_int(a[2]); float blade[4] = {}; if (b.size() == 16) memcpy(blade, b.data(), 16); std::vector<u8> o; if (w > 0 && h > 0 && (s64)d.size() == w * h * 4) o = Fencer(d.data(), (int)w, (int)h, (int)as_int(a[3]), blade).all();
		void *p = give_array<BYTES>(r, (s64)o.size()); if (!o.empty()) memcpy(p, o.data(), o.size());
	} },
	// Stereo sound made since the last call, at 49716 samples a second.
	{ "take_sound", {}, VECTORS, [](Game &g, Args, Ret r) { g.p->sound(g.pcm); s64 n = (s64)g.pcm.size() / 2; float *d = (float *)give_array<VECTORS>(r, n); for (s64 i = 0; i < 2 * n; i++) d[i] = g.pcm[i] / 32768.0f; } },
	{ "take_log", {}, STRING, [](Game &g, Args, Ret r) { give_text(r, g.p->log()); } }, { "get_error", {}, STRING, [](Game &g, Args, Ret r) { give_text(r, g.p->error()); } },
	{ "get_time", {}, FLOAT, [](Game &g, Args, Ret r) { double v = g.p->game_ms; give<FLOAT>(r, &v); } }, { "get_load", {}, FLOAT, [](Game &g, Args, Ret r) { double v = g.p->load; give<FLOAT>(r, &v); } },
};

void call(void *data, GDExtensionClassInstancePtr self, Args a, GDExtensionInt n, Ret r, GDExtensionCallError *e) {
	const Method &m = *(const Method *)data;
	if (n != (GDExtensionInt)m.args.size()) { e->error = n < (GDExtensionInt)m.args.size() ? GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS : GDEXTENSION_CALL_ERROR_TOO_MANY_ARGUMENTS; e->expected = (int32_t)m.args.size(); return; }
	// Some of them run the game for a moment. When that ends with an error, or did before, the thread of the game is the one that says so.
	try { m.call(*(Game *)self, a, r); } catch (std::exception &) {} e->error = GDEXTENSION_CALL_OK;
}
GDExtensionObjectPtr create(void *, GDExtensionBool) {
	API(GDExtensionInterfaceClassdbConstructObject2, classdb_construct_object2); API(GDExtensionInterfaceObjectSetInstance, object_set_instance);
	Name parent("Object"), self("OriginalGame"); GDExtensionObjectPtr o = classdb_construct_object2(parent.d); object_set_instance(o, self.d, new Game); return o;
}
void destroy(void *, GDExtensionClassInstancePtr p) { delete (Game *)p; }

void initialize(void *, GDExtensionInitializationLevel level) {
	if (level != GDEXTENSION_INITIALIZATION_SCENE) return;
	API(GDExtensionInterfaceClassdbRegisterExtensionClass4, classdb_register_extension_class4); API(GDExtensionInterfaceClassdbRegisterExtensionClassMethod, classdb_register_extension_class_method); API(GDExtensionInterfaceStringNewWithLatin1Chars, string_new_with_latin1_chars);
	Name self("OriginalGame"), parent("Object"), none(""); GDExtensionClassCreationInfo4 info = {}; info.is_exposed = true; info.create_instance_func = create; info.free_instance_func = destroy; classdb_register_extension_class4(library, self.d, parent.d, &info);
	alignas(8) u8 empty[8]; string_new_with_latin1_chars(empty, "");
	auto property = [&](int type, Name &name) { return GDExtensionPropertyInfo{ (GDExtensionVariantType)type, name.d, none.d, 0, empty, 6 }; };
	for (const Method &m : METHODS) {
		Name name(m.name); std::vector<std::unique_ptr<Name>> names; std::vector<GDExtensionPropertyInfo> args; std::vector<GDExtensionClassMethodArgumentMetadata> meta(m.args.size(), GDEXTENSION_METHOD_ARGUMENT_METADATA_NONE);
		for (int t : m.args) { names.push_back(std::make_unique<Name>(("a" + std::to_string(names.size())).c_str())); args.push_back(property(t, *names.back())); }
		GDExtensionPropertyInfo ret = property(m.result, none); GDExtensionClassMethodInfo i = {}; i.name = name.d; i.method_userdata = (void *)&m; i.call_func = call; i.method_flags = GDEXTENSION_METHOD_FLAGS_DEFAULT | GDEXTENSION_METHOD_FLAG_VARARG; i.has_return_value = m.result != NIL; i.return_value_info = &ret;
		i.argument_count = (u32)args.size(); i.arguments_info = args.data(); i.arguments_metadata = meta.data(); classdb_register_extension_class_method(library, self.d, &i);
	}
	destroy_string(empty);
}
void deinitialize(void *, GDExtensionInitializationLevel level) {
	if (level != GDEXTENSION_INITIALIZATION_SCENE) return; API(GDExtensionInterfaceClassdbUnregisterExtensionClass, classdb_unregister_extension_class); Name self("OriginalGame"); classdb_unregister_extension_class(library, self.d);
}
}

extern "C"
#ifdef _WIN32
__declspec(dllexport)
#else
__attribute__((visibility("default")))
#endif
GDExtensionBool sealegends_init(GDExtensionInterfaceGetProcAddress get, GDExtensionClassLibraryPtr lib, GDExtensionInitialization *r) {
#ifdef __APPLE__
	// Before the engine opens the graphics card. By default its driver for Metal (4.8) takes the memory in blocks of 128 MB and gives one back only when nothing at
	// all is left in it, so after a battle hundreds of MB stayed for ever. This way every picture has its own. "barriers" is the engine's own way, to compare.
	setenv("GODOT_MTL_SYNC_MODE", "none", 0);
	// And by default it has the system compile every variant of every shader at once, also the many that are never used. The first time ever that took 20 seconds and more.
	setenv("GODOT_MTL_SHADER_LOAD_STRATEGY", "lazy", 0);
#endif
	proc = get; library = lib; r->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE; r->userdata = nullptr; r->initialize = initialize; r->deinitialize = deinitialize; return true;
}
