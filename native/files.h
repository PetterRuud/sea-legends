// The game's drives. C: is the player's own copy, never written to: changed and new files go to a second folder.
// D: is the CD, as a raw image (.bin/.iso) or a folder.
#pragma once
#include "cpu.h"
#include <algorithm>
#include <filesystem>
#include <map>
#include <memory>
#include <set>

namespace fs = std::filesystem;

inline std::string upper(std::string s) { for (char &c : s) c = (char)toupper((u8)c); return s; }
inline FILE *open_file(const fs::path &p, const char *mode) {
#ifdef _WIN32
	std::wstring m(mode, mode + strlen(mode)); return _wfopen(p.c_str(), m.c_str());
#else
	return fopen(p.c_str(), mode);
#endif
}
inline s64 seek_end(FILE *f) {
#ifdef _WIN32
	_fseeki64(f, 0, SEEK_END); return _ftelli64(f);
#else
	fseeko(f, 0, SEEK_END); return ftello(f);
#endif
}
inline void seek_to(FILE *f, s64 p) {
#ifdef _WIN32
	_fseeki64(f, p, SEEK_SET);
#else
	fseeko(f, p, SEEK_SET);
#endif
}
struct FileCloser { void operator()(FILE *f) const { if (f) fclose(f); } };
using FilePtr = std::unique_ptr<FILE, FileCloser>;

// ISO 9660 tree of a CD image with 2048 or 2352 byte sectors.
class CdImage {
public:
	struct Entry { u32 sector, size; };
	std::map<std::string, Entry> files; // upper case, "DIR\\NAME.EXT"
	bool open(const fs::path &p) {
		f_.reset(open_file(p, "rb")); if (!f_) return false;
		u8 b[2048];
		for (auto [size, skip] : { std::pair<int, int>{ 2352, 16 }, { 2048, 0 }, { 2352, 24 } }) {
			size_ = size; skip_ = skip; if (!sector(16, b) || memcmp(b + 1, "CD001", 5)) continue;
			walk(le(b + 158), le(b + 166), "", 0); return true;
		}
		f_.reset(); return false;
	}
	size_t read(const Entry &e, u32 pos, u8 *out, u32 n) {
		if (pos >= e.size) return 0; n = std::min(n, e.size - pos); u32 done = 0; u8 b[2048];
		while (done < n) { u32 at = pos + done, k = std::min(2048 - at % 2048, n - done); if (!sector(e.sector + at / 2048, b)) break; memcpy(out + done, b + at % 2048, k); done += k; }
		return done;
	}
private:
	FilePtr f_; int size_ = 0, skip_ = 0;
	static u32 le(const u8 *p) { return p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24; }
	bool sector(u32 n, u8 *b) { seek_to(f_.get(), (s64)n * size_ + skip_); return fread(b, 2048, 1, f_.get()) == 1; }
	void walk(u32 at, u32 size, const std::string &path, int depth) {
		if (depth > 8 || size > 1 << 22) return; std::vector<u8> d((size + 2047) & ~2047u);
		for (u32 i = 0; i < d.size() / 2048; i++) if (!sector(at + i, &d[i * 2048])) return;
		for (u32 i = 0; i + 34 < size;) {
			u8 n = d[i]; if (!n) { i = (i / 2048 + 1) * 2048; continue; } if (i + n > d.size() || 33 + d[i + 32] > n) return;
			std::string name((char *)&d[i + 33], d[i + 32]);
			if (name.size() > 1 || (u8)name[0] > 1) {
				name = upper(name.substr(0, name.find(';')));
				if (d[i + 25] & 2) walk(le(&d[i + 2]), le(&d[i + 10]), path + name + "\\", depth + 1); else files[path + name] = { le(&d[i + 2]), le(&d[i + 10]) };
			}
			i += n;
		}
	}
};

class Drives {
public:
	fs::path game, user, cd_folder; CdImage cd; bool has_image = false;
	struct File {
		FilePtr f; const CdImage::Entry *entry = nullptr; std::string name, dos; // dos: as the game asked for it
		bool own = false; s64 pos = 0, size = 0;
	};
	struct Found { std::string name; u32 size; };

	std::unique_ptr<File> open(const std::string &dos) { auto f = find_file(dos); if (f) f->dos = dos; return f; }
	std::unique_ptr<File> create(const std::string &dos) {
		auto [drive, name] = split(dos); if (drive != 'C') return nullptr;
		auto r = std::make_unique<File>(); r->name = name; r->dos = dos; r->own = true; fs::path p = target(name);
		if (!(r->f = FilePtr(open_file(p, "w+b")))) return nullptr;
		gone_.erase(name); return r;
	}
	u32 read(File &f, u8 *out, u32 n) {
		size_t k; if (f.entry) k = cd.read(*f.entry, (u32)f.pos, out, n); else { seek_to(f.f.get(), f.pos); k = fread(out, 1, n, f.f.get()); }
		f.pos += k; return (u32)k;
	}
	bool write(File &f, const u8 *in, u32 n) {
		if (f.entry) return false;
		if (!f.own) { // first change to one of the player's files: continue on a copy
			fs::path to = target(f.name); FilePtr out(open_file(to, "w+b")); if (!out) return false; std::vector<u8> b(1 << 16); seek_to(f.f.get(), 0); bool whole = true;
			while (size_t k = whole ? fread(b.data(), 1, b.size(), f.f.get()) : 0) whole = fwrite(b.data(), 1, k, out.get()) == k;
			if (!whole || fflush(out.get())) { out.reset(); std::error_code e; fs::remove(to, e); return false; } // the disk is full: a part of it would take the place of the player's own for ever
			f.f = std::move(out); f.own = true;
		}
		if (!n) { fflush(f.f.get()); std::error_code e; fs::resize_file(target(f.name), (u64)f.pos, e); f.size = f.pos; return !e; }
		seek_to(f.f.get(), f.pos); size_t k = fwrite(in, 1, n, f.f.get()); const bool kept = !fflush(f.f.get()); f.pos += k; f.size = std::max(f.size, f.pos); return k == n && kept;
	}
	bool remove(const std::string &dos) {
		auto [drive, name] = split(dos); if (drive != 'C') return false; fs::path p = find(user, name), q = gone_.count(name) ? fs::path() : find(game, name);
		if (p.empty() && q.empty()) return false; std::error_code e; if (!p.empty()) fs::remove(p, e); if (!q.empty()) gone_.insert(name); return !e;
	}
	bool rename(const std::string &from, const std::string &to) {
		auto a = open(from); auto [drive, name] = split(to); if (!a || drive != 'C') return false; auto b = create(to); if (!b) return false;
		std::vector<u8> d((size_t)a->size); read(*a, d.data(), (u32)d.size()); if (!write(*b, d.data(), (u32)d.size()) && !d.empty()) return false;
		a.reset(); return remove(from);
	}
	bool exists(const std::string &dos) { return open(dos) != nullptr; }
	std::vector<Found> list(const std::string &pattern) {
		auto [drive, name] = split(pattern); size_t cut = name.rfind('\\'); std::string dir = cut == std::string::npos ? "" : name.substr(0, cut + 1), pat = name.substr(dir.size());
		if (pat == "*.*") pat = "*"; std::map<std::string, u32> r;
		if (drive == 'D' && has_image) {
			for (auto &[k, e] : cd.files) if (k.compare(0, dir.size(), dir) == 0 && k.find('\\', dir.size()) == std::string::npos && match(pat.c_str(), k.c_str() + dir.size())) r[k.substr(dir.size())] = e.size;
		} else for (const fs::path &root : drive == 'C' ? std::vector<fs::path>{ game, user } : std::vector<fs::path>{ cd_folder }) {
			fs::path d = dir.empty() ? root : find(root, dir.substr(0, dir.size() - 1)); std::error_code e; if (root.empty() || d.empty()) continue;
			for (auto &x : fs::directory_iterator(d, e)) {
				std::string n = upper(x.path().filename().string()); if (n.size() > 12 || !x.is_regular_file(e) || !match(pat.c_str(), n.c_str()) || (root == game && gone_.count(dir + n))) continue;
				r[n] = (u32)x.file_size(e);
			}
		}
		std::vector<Found> v; for (auto &[k, s] : r) v.push_back({ k, s }); return v;
	}
private:
	std::unique_ptr<File> find_file(const std::string &dos) {
		auto [drive, name] = split(dos); auto r = std::make_unique<File>(); r->name = name;
		if (drive == 'D' && has_image) { auto it = cd.files.find(name); if (it == cd.files.end()) return nullptr; r->entry = &it->second; r->size = it->second.size; return r; }
		fs::path p; if (drive == 'C') { p = find(user, name); r->own = !p.empty(); if (p.empty() && !gone_.count(name)) p = find(game, name); } else if (drive == 'D') p = find(cd_folder, name);
		if (p.empty() && drive == 'C' && !gone_.count(name)) return on_cd(name); // e.g. the other languages, which are not installed
		if (p.empty() || !(r->f = FilePtr(open_file(p, r->own ? "r+b" : "rb")))) return nullptr;
		r->size = seek_end(r->f.get()); return r;
	}
	std::unique_ptr<File> on_cd(const std::string &name) {
		if (has_image) for (auto &[k, e] : cd.files) if (k == name || (k.size() > name.size() && k.find('\\') == k.size() - name.size() - 1 && k.compare(k.size() - name.size(), name.size(), name) == 0)) { auto r = std::make_unique<File>(); r->name = name; r->entry = &e; r->size = e.size; return r; }
		for (const char *dir : { "", "SL\\" }) { fs::path p = find(cd_folder, dir + name); if (p.empty()) continue; auto r = std::make_unique<File>(); r->name = name; if (!(r->f = FilePtr(open_file(p, "rb")))) return nullptr; r->size = seek_end(r->f.get()); return r; }
		return nullptr;
	}
	std::set<std::string> gone_; // files of the player's copy that the game deleted
	// "C:\SL\NAME" -> drive and path below the game folder.
	static std::pair<char, std::string> split(std::string s) {
		s = upper(s); std::replace(s.begin(), s.end(), '/', '\\'); char drive = 'C'; if (s.size() > 1 && s[1] == ':') { drive = s[0]; s = s.substr(2); }
		std::string r; size_t i = 0; bool first = true;
		while (i < s.size()) {
			size_t e = s.find('\\', i); if (e == std::string::npos) e = s.size(); std::string part = s.substr(i, e - i); i = e + 1;
			if (part.empty() || part == "." || part == "..") continue; // never leaves the folder
			if (first && drive == 'C' && part == "SL" && i <= s.size()) { first = false; continue; }
			first = false; if (!r.empty()) r += '\\'; r += part;
		}
		return { drive, r };
	}
	static bool match(const char *p, const char *s) {
		if (!*p) return !*s; if (*p == '*') return match(p + 1, s) || (*s && match(p, s + 1)); return *s && (*p == '?' || *p == *s) && match(p + 1, s + 1);
	}
	static fs::path find(const fs::path &root, const std::string &name) {
		if (root.empty()) return {}; fs::path p = root; std::error_code e; size_t i = 0;
		while (i < name.size()) {
			size_t c = name.find('\\', i); if (c == std::string::npos) c = name.size(); std::string part = name.substr(i, c - i); i = c + 1; bool hit = false;
			for (auto &x : fs::directory_iterator(p, e)) if (upper(x.path().filename().string()) == part) { p = x.path(); hit = true; break; }
			if (!hit) return {};
		}
		return p;
	}
	fs::path target(const std::string &name) {
		std::string s = name; std::replace(s.begin(), s.end(), '\\', '/'); fs::path p = find(user, name); if (!p.empty()) return p; p = user / s; std::error_code e; fs::create_directories(p.parent_path(), e); return p;
	}
};
