# Sea Legends: initial findings (2026-12-22)

## Original files
- `original/` is treated as read-only. Hashes: `docs/original.sha256`.
- `run.bat` deletes and replaces `SL.COM`, so run the game from a copy.
- CD: one MODE1/2352 data track, no CD audio. All installed files that are also on the CD match it, including `SL.COD`.
- The install is language 0 (English). The CD also has language 1 and 2 files (`*1.RES`, `*2.ANR`, ...). The executable
  contains German and French text; which number is which is not checked.

## Executable
- `SL.COM`: 3 KB launcher. `SL.COD`: DOS/4GW Professional + LE module, WATCOM C/C++32 (1994 runtime).
- Main LE header at file offset 0x37c3c. Code 0x10000..0xb5b4d, data/bss 0xc0000..0x1d66a0, entry 0x99b20.
- `tools/le2elf.py` writes a relocated ELF32: 20118 of 20121 fixups applied; 3 selector fixups are left alone.
- Ghidra (via REA) finds 1880 functions. This includes the Watcom runtime and Miles AIL.
- **Limitation:** Ghidra's default ELF/gcc convention hides Watcom register arguments (EAX, EDX, EBX, ECX), so call
  arguments are missing from pseudocode. Needs a Watcom compiler spec, or arguments read from the assembly.
- Script builtins are registered by `0x52d20(name=EAX, handler=EDX)`. 249 registrations named, 245 distinct handlers,
  in `symbols/script_builtins.csv`. 11 more byte matches were not decoded (some may not be real calls).

## Resource archives (.RES and .ANR)
- `u16 n`, then `n` records of 28 bytes. Record 0 is the archive itself:
  `char[13] name, u8 packed, u16 kind, u16 descendants, u32 offset, u32 size, i16 -index`.
- Records are a tree in preorder; `descendants` counts entries at any depth. `kind` is unknown.
- Leaf data covers all 61 installed archives exactly, with no gaps at the end or overlaps.
- Packed leaf: `u16 5, u32 raw size, u32 packed size`, then a PKWARE DCL "implode" stream.
- `res_unpack.py --check` over installed + CD language files: 7916 packed leaves decode to the declared size, 0 failures.
  25352 are stored without this wrapper; some use other encodings (e.g. animation frames).
- Packing method 4 (first u16) is used by 3 leaves and not decoded: `small.fnt` and `gotic400.fnt` in BATTLE.RES,
  `scene10.bk1` in SCENE.RES.
- Known: `.pal` = 768 bytes, 6-bit VGA. `.bkg` = u16 width, u16 height, 8-bit pixels (640x480; one is 640x336).
- Not decoded yet: `.kdr` (animation frames), `.spr`, `.vgp`, `.xlt`, `.map`, `.txp`, land and voxel data.
  `.voc` and `.hmp` look like standard sound/music formats by name; not checked.

## Scripts
- Scenes, dialogue and scenarios are stored as plain script source, interpreted at runtime.

## Not checked yet
- Copy protection, save format, timing, and any runtime behaviour (nothing has been run).

## Decisions
- 2026-12-22: the new engine is built in Godot (4.8, standard build), not C++/SDL. TODOs live in GitHub issues.
- Original assets are loaded from the player's own copy and never committed.

## Godot project
- `game/`. Test: `python3 tools/leaf_hashes.py original/SeaLegen/SL/*.RES original/SeaLegen/SL/*.ANR > work/expected.tsv`, then
  `godot --headless --path game -s tests/run.gd -- <repo>/original <repo>/work/expected.tsv`.

## Decompiling
- `tools/ghidra/export.sh` (about 1 minute) builds a Ghidra project in `work/ghidra` and writes all pseudocode to
  `work/decomp/sl.c`. It adds a `__watcall` convention and the script builtin names. The Ghidra install is not changed.
- Result: 2027 functions, all decompiled. 147 of them are script handlers that Ghidra's own analysis had missed.
- REA opens the ELF with its own temporary project, so it does not see this convention. Use `sl.c` for arguments, and REA
  for cross-references and assembly.
- Reading the output: `unaff_EDX`, `unaff_EBX`, `unaff_ECX` in a parameter list are normal 2nd, 3rd and 4th arguments.
  Registers saved with `push` sometimes show up as extra arguments at the end of a call. Check the assembly when the
  argument count matters.
- This is derived from the original program: `work/` stays out of the repo.
