// Runs one instruction at a time on given states; see tools/cpu_check.py.
#include "cpu.h"
struct T : Cpu {
	using Cpu::Cpu; int trap = -1;
	void interrupt(int n) override { trap = n; }
	u32 port_in(u16, int) override { return 0; } void port_out(u16, u32, int) override {}
	u8 vga_read(u32 o) override { return mem[VGA + o]; } void vga_write(u32 o, u8 v) override { mem[VGA + o] = v; }
};
int main() {
	T c(0x20000); struct In { u32 r[8], flags; u8 code[16]; u8 data[256]; } in; struct Out { u32 r[8], eip, flags; int trap; u8 data[256]; } out;
	while (fread(&in, sizeof in, 1, stdin) == 1) {
		std::fill(c.mem.begin(), c.mem.begin() + 0x20000, 0);
		memcpy(c.r, in.r, 32); int steps = in.flags >> 24 ? in.flags >> 24 : 1; c.set_flags(in.flags & 0xffffff); c.eip = 0x8000; memcpy(&c.mem[0x8000], in.code, 16); memcpy(&c.mem[0x9000], in.data, 256); c.trap = -1;
		try { c.run(steps); } catch (Fault &) { c.trap = -2; }
		memcpy(out.r, c.r, 32); out.eip = c.eip; out.flags = c.flags(); out.trap = c.trap; memcpy(out.data, &c.mem[0x9000], 256); fwrite(&out, sizeof out, 1, stdout);
	}
}
