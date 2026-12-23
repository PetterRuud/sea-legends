// The sound card the player's setup names: a Sound Blaster 16 at port 220 with its OPL3 and mixer, plus the PC's DMA controllers.
// The game's own drivers (SB16.DIG, SBPRO2.MDI) talk to it.
#pragma once
#include "cpu.h"
#include "third_party/ymfm/ymfm_opl.h"
#include <deque>

class SoundCard : ymfm::ymfm_interface {
public:
	static constexpr double RATE = 49716; // the OPL3's own rate
	static constexpr int IRQ = 7, DMA8 = 1, DMA16 = 5;
	std::deque<s16> out; // stereo pairs at RATE
	bool irq = false;    // an interrupt waits to be delivered
	bool enabled = true;
	bool smooth = false; // speech and effects without the hiss above what was recorded
	std::vector<std::string> notes;

	explicit SoundCard(const std::vector<u8> &mem) : mem_(mem), opl_(*this) { opl_.reset(); reset_mixer(); }

	// Produces all sound up to a moment, in microseconds of the game's time.
	void advance(double us) {
		us_ = us; double want = us * RATE / 1e6;
		while (made_ < want) {
			made_ += 1; int l = 0, r = 0;
			if (dac_on_) { l = dac_l_; r = dac_r_; }
			else if (playing_ && !paused_) {
				phase_ += rate_ / RATE; while (phase_ >= 1 && playing_) { phase_ -= 1; next_sample(); }
				l = left_; r = right_;
			}
			double dl = l, dr = r; if (smooth) for (auto &f : filter_) { dl = f.run(dl, 0); dr = f.run(dr, 1); }
			ymfm::ymf262::output_data o; opl_.generate(&o);
			int fl = o.data[0], fr = o.data[1]; // the card leaves the other two outputs unconnected
			double L = (dl * gain(0x32) * dac_gain_ + fl * gain(0x34)) * gain(0x30), R = (dr * gain(0x33) * dac_gain_ + fr * gain(0x35)) * gain(0x31);
			if (enabled) { out.push_back(clip(L)); out.push_back(clip(R)); }
		}
		if (out.size() > (size_t)RATE * 2) out.erase(out.begin(), out.end() - (size_t)RATE * 2);
	}
	void state(State &s) {
		std::vector<u8> chip; if (s.saving) { ymfm::ymfm_saved_state c(chip, true); opl_.save_restore(c); } s(chip); if (!s.saving) { ymfm::ymfm_saved_state c(chip, false); opl_.save_restore(c); out.clear(); }
		s(irq, us_, made_, opl_reg_, t_, opl_status_, t_ctl_, t_end_, dma_, flip_, reply_, last_, test_, cmd_, reset_, irq8_, irq16_, playing_, paused_, auto_, wide_, signed_, stereo_, dac_on_, rate_, phase_, block_, left_in_block_, left_, right_, dac_l_, dac_r_, dac_gain_, next_block_, mix_i_, mix_);
	}
	bool handles(u16 p) const { return (p >= 0x220 && p <= 0x22f) || (p >= 0x388 && p <= 0x38b) || p < 0x10 || (p >= 0x81 && p <= 0x8f) || (p >= 0xc0 && p <= 0xdf); }

	u8 in(u16 p) {
		if (p >= 0x388 || p <= 0x223 && p >= 0x220 || p == 0x228 || p == 0x229) { timers(); return (p & 3) == 0 ? opl_status_ : 0xff; }
		switch (p) {
			case 0x224: return mix_i_; case 0x225: return mixer_in();
			case 0x22a: { if (reply_.empty()) return last_; last_ = reply_.front(); reply_.pop_front(); return last_; }
			case 0x22c: return 0x7f;                            // never busy
			case 0x22e: irq8_ = false; return reply_.empty() ? 0x7f : 0xff;
			case 0x22f: irq16_ = false; return 0xff;
		}
		if (p < 8 || (p >= 0xc0 && p < 0xd0)) {
			bool wide = p >= 0xc0; int c = wide ? 4 + (p - 0xc0) / 4 : p / 2; bool count = wide ? p & 2 : p & 1; bool &ff = flip_[wide]; u16 v = count ? dma_[c].left : dma_[c].at;
			ff = !ff; return ff ? (u8)v : v >> 8;
		}
		if (p == 8 || p == 0xd0) { int b = p == 8 ? 0 : 4; u8 v = 0; for (int i = 0; i < 4; i++) if (dma_[b + i].done) { v |= 1 << i; dma_[b + i].done = false; } return v; }
		if (p >= 0x81 && p <= 0x8f) { int c = page_channel(p); return c < 0 ? 0 : dma_[c].page; }
		return 0xff;
	}
	void write(u16 p, u8 v) {
		if (p >= 0x388 || p >= 0x220 && p <= 0x223 || p == 0x228 || p == 0x229) {
			int port = p & 3;
			if (!(port & 1)) opl_reg_ = v | port << 7; else if (opl_reg_ == 2) t_[0] = v; else if (opl_reg_ == 3) t_[1] = v; else if (opl_reg_ == 4) timer_control(v);
			opl_.write(port, v); return;
		}
		switch (p) {
			case 0x224: mix_i_ = v; return; case 0x225: mixer_out(v); return;
			case 0x226: if (v & 1) reset_ = true; else if (reset_) { reset_ = false; reset_dsp(); reply_.assign(1, 0xaa); } return;
			case 0x22c: dsp(v); return;
		}
		if (p < 8 || (p >= 0xc0 && p < 0xd0)) {
			bool wide = p >= 0xc0; int c = wide ? 4 + (p - 0xc0) / 4 : p / 2; bool count = wide ? p & 2 : p & 1; bool &ff = flip_[wide]; Dma &d = dma_[c]; u16 &b = count ? d.count : d.start;
			b = ff ? (b & 0xff) | v << 8 : (b & 0xff00) | v; ff = !ff; if (count) d.left = b; else d.at = b; return;
		}
		switch (p) {
			case 0x0a: dma_[v & 3].masked = v & 4; return; case 0xd4: dma_[4 + (v & 3)].masked = v & 4; return;
			case 0x0b: dma_[v & 3].mode = v; return; case 0xd6: dma_[4 + (v & 3)].mode = v; return;
			case 0x0c: flip_[0] = false; return; case 0xd8: flip_[1] = false; return;
			case 0x0f: for (int i = 0; i < 4; i++) dma_[i].masked = v >> i & 1; return; case 0xde: for (int i = 0; i < 4; i++) dma_[4 + i].masked = v >> i & 1; return;
		}
		if (p >= 0x81 && p <= 0x8f) { int c = page_channel(p); if (c >= 0) dma_[c].page = v; }
	}

private:
	// Nearly all speech and effects are recorded at 11 kHz, so nothing above 5.5 kHz belongs to them. Two of these make a Butterworth filter of order 4.
	struct LowPass {
		double b, a1, a2, x1[2] = {}, x2[2] = {}, y1[2] = {}, y2[2] = {};
		LowPass(double hz, double q) { double w = 2 * 3.14159265358979 * hz / RATE, al = std::sin(w) / (2 * q), a0 = 1 + al; b = (1 - std::cos(w)) / 2 / a0; a1 = -2 * std::cos(w) / a0; a2 = (1 - al) / a0; }
		double run(double x, int c) { double y = b * (x + 2 * x1[c] + x2[c]) - a1 * y1[c] - a2 * y2[c] + 1e-15; x2[c] = x1[c]; x1[c] = x; y2[c] = y1[c]; y1[c] = y; return y; }
	};
	LowPass filter_[2] = { { 5500, 0.5412 }, { 5500, 1.3066 } };
	const std::vector<u8> &mem_; ymfm::ymf262 opl_; double us_ = 0, made_ = 0;
	// --- OPL timers, used by drivers to detect the chip
	int opl_reg_ = 0; u8 t_[2] = {}, opl_status_ = 0, t_ctl_ = 0; double t_end_[2] = { -1, -1 };
	void timer_control(u8 v) {
		if (v & 0x80) { opl_status_ = 0; return; }
		for (int i = 0; i < 2; i++) if (v >> i & 1) { if (!(t_ctl_ >> i & 1)) t_end_[i] = us_ + (256 - t_[i]) * (i ? 320 : 80); } else t_end_[i] = -1;
		t_ctl_ = v;
	}
	void timers() { for (int i = 0; i < 2; i++) if (t_end_[i] >= 0 && us_ >= t_end_[i]) { if (!(t_ctl_ >> (6 - i) & 1)) opl_status_ |= 0x80 | (i ? 0x20 : 0x40); t_end_[i] += (256 - t_[i]) * (i ? 320 : 80); } }

	// --- DMA
	struct Dma { u16 start = 0, count = 0, at = 0, left = 0; u8 page = 0, mode = 0; bool masked = true, done = false; } dma_[8]; bool flip_[2] = {};
	static int page_channel(u16 p) { switch (p) { case 0x87: return 0; case 0x83: return 1; case 0x81: return 2; case 0x82: return 3; case 0x8b: return 5; case 0x89: return 6; case 0x8a: return 7; } return -1; }
	int dma_read(int c) {
		Dma &d = dma_[c]; if (d.masked) return -1; u32 a = c < 4 ? d.page << 16 | d.at : (d.page & 0xfe) << 16 | (u32)d.at << 1; int v = c < 4 ? mem_[a] : mem_[a] | mem_[a + 1] << 8;
		d.at++; if (d.left-- == 0) { d.done = true; if (d.mode & 0x10) { d.at = d.start; d.left = d.count; } else d.masked = true; } return v;
	}

	// --- DSP
	std::deque<u8> reply_; u8 last_ = 0xff, test_ = 0; std::vector<u8> cmd_; bool reset_ = false, irq8_ = false, irq16_ = false;
	bool playing_ = false, paused_ = false, auto_ = false, wide_ = false, signed_ = false, stereo_ = false, dac_on_ = false; double rate_ = 11025, phase_ = 0; u32 block_ = 0, left_in_block_ = 0;
	int left_ = 0, right_ = 0, dac_l_ = 0, dac_r_ = 0; double dac_gain_ = 1; u32 next_block_ = 0;
	void reset_dsp() { playing_ = paused_ = dac_on_ = irq8_ = irq16_ = irq = false; left_ = right_ = 0; cmd_.clear(); }
	void raise(bool wide) { (wide ? irq16_ : irq8_) = true; irq = true; }
	void start(bool wide, bool automatic, bool sign, bool stereo, u32 length) { wide_ = wide; auto_ = automatic; signed_ = sign; stereo_ = stereo; block_ = left_in_block_ = length; playing_ = true; paused_ = dac_on_ = false; phase_ = 1; }
	bool one(int &v) {
		int x = dma_read(wide_ ? DMA16 : DMA8); if (x < 0) return false;
		v = wide_ ? signed_ ? (s16)x : x - 32768 : signed_ ? (s8)x * 256 : (x - 128) * 256;
		if (left_in_block_-- == 1) { if (auto_) left_in_block_ = block_; else playing_ = false; raise(wide_); } return true;
	}
	void next_sample() { int l, r; if (!one(l)) return; left_ = right_ = l; if (stereo_ && playing_ && one(r)) right_ = r; }
	static int parameters(u8 c) {
		if (c >= 0xb0 && c <= 0xcf) return 3;
		switch (c) { case 0x10: case 0x40: case 0xe0: case 0xe4: case 0x0f: case 0x04: case 0x05: case 0x38: return 1; case 0x14: case 0x41: case 0x42: case 0x48: case 0x80: case 0x0e: return 2; } return 0;
	}
	void dsp(u8 v) {
		cmd_.push_back(v); u8 c = cmd_[0]; if ((int)cmd_.size() <= parameters(c)) return; auto a = [&](int i) { return (u32)cmd_[i]; };
		bool st = mix_[0x0e] & 2;
		if (c >= 0xb0 && c <= 0xcf) start(c < 0xc0, c & 4, a(1) & 0x10, a(1) & 0x20, (a(2) | a(3) << 8) + 1);
		else switch (c) {
			case 0x10: dac_on_ = true; dac_l_ = dac_r_ = ((int)a(1) - 128) * 256; break;
			case 0x14: start(false, false, false, st, (a(1) | a(2) << 8) + 1); break; case 0x91: start(false, false, false, st, next_block_); break;
			case 0x1c: case 0x90: start(false, true, false, st, next_block_); break; case 0x48: next_block_ = (a(1) | a(2) << 8) + 1; break;
			case 0x40: rate_ = 1e6 / (256 - a(1)) / (st ? 2 : 1); break; case 0x41: case 0x42: rate_ = a(1) << 8 | a(2); break;
			case 0x80: break; case 0xd0: case 0xd5: paused_ = true; break; case 0xd4: case 0xd6: paused_ = false; break; case 0xd1: case 0xd3: break;
			case 0xd8: reply_.push_back(0xff); break; case 0xd9: case 0xda: auto_ = false; break;
			case 0xe0: reply_.push_back((u8)~a(1)); break; case 0xe1: reply_.push_back(4); reply_.push_back(5); break; case 0xe4: test_ = (u8)a(1); break; case 0xe8: reply_.push_back(test_); break;
			case 0xf2: raise(false); break; case 0xf3: raise(true); break;
			default: { char b[40]; snprintf(b, sizeof b, "DSP command %02x", c); notes.push_back(b); }
		}
		cmd_.clear();
	}

	// --- mixer
	u8 mix_i_ = 0, mix_[256] = {};
	void reset_mixer() { memset(mix_, 0, 256); for (int i : { 0x30, 0x31, 0x32, 0x33, 0x34, 0x35 }) mix_[i] = 0xf8; }
	double gain(int i) const { return GAIN[mix_[i] >> 3]; }
	inline static const std::vector<double> GAIN = [] { std::vector<double> g(32); for (int i = 0; i < 32; i++) g[i] = i ? std::pow(10, (i - 31) * 2 / 20.0) : 0; return g; }(); // 2 dB steps
	static int pair_of(u8 i) { return i == 0x22 ? 0x30 : i == 0x04 ? 0x32 : i == 0x26 ? 0x34 : 0; }
	void mixer_out(u8 v) {
		if (mix_i_ == 0) { reset_mixer(); return; } if (mix_i_ == 0x80 || mix_i_ == 0x81) return; mix_[mix_i_] = v;
		if (int p = pair_of(mix_i_)) { mix_[p] = v & 0xf0 | (v >> 4 & 8); mix_[p + 1] = (u8)(v << 4) | (v & 8); }
	}
	u8 mixer_in() const {
		switch (mix_i_) { case 0x80: return 0x04; case 0x81: return 1 << DMA8 | 1 << DMA16; case 0x82: return (irq8_ ? 1 : 0) | (irq16_ ? 2 : 0) | 0x20; }
		if (int p = pair_of(mix_i_)) return mix_[p] & 0xf0 | mix_[p + 1] >> 4; return mix_[mix_i_];
	}
	static s16 clip(double v) { return (s16)std::max(-32768.0, std::min(32767.0, v)); }
};
