# Sea Legends: initial findings (2026-12-22)

## Original files
- `original/` is treated as read-only. Hashes: `docs/original.sha256`.
- `run.bat` deletes and replaces `SL.COM`, so run the game from a copy.
- CD: one MODE1/2352 data track, no CD audio. All installed files that are also on the CD match it, including `SL.COD`.
- The install is language 0 (English). The CD also has German (1) and French (2) files (`*1.RES`, `*2.ANR`, ...).
  The language is a setting in `SL.COM`, see `formats.md`.

## Executable
- `SL.COM`: 3 KB launcher. `SL.COD`: DOS/4GW Professional + LE module, WATCOM C/C++32 (1994 runtime).
- Main LE header at file offset 0x37c3c. Code 0x10000..0xb5b4d, data/bss 0xc0000..0x1d66a0, entry 0x99b20.
- `tools/le2elf.py` writes a relocated ELF32: 20118 of 20121 fixups applied; 3 selector fixups are left alone.
- 2151 functions. At least 545 are library code (Watcom runtime, Miles AIL): everything reachable from the C startup and
  Miles without passing through `main` (0x79360). Another 162 are low-level routines next to those that could be either.
  About 1444 are the game itself, 529 of 678 KB.
- The 110 public Miles functions are in `symbols/library.csv` (`tools/library_syms.py`): each one prints its own name in
  debug mode.
- Script builtins are registered by `0x52d20(name=EAX, handler=EDX)`: 260 registrations, 256 distinct handlers,
  in `symbols/script_builtins.csv`. The scripts call no function outside this list. See `docs/scripts.md`.

## Resource archives (.RES and .ANR)
- `u16 n`, then `n` records of 28 bytes. Record 0 is the archive itself:
  `char[13] name, u8 packed, u16 kind, u16 descendants, u32 offset, u32 size, i16 -index`.
- Records are a tree in preorder; `descendants` counts entries at any depth. `kind` is unknown.
- Leaf data covers all 61 installed archives exactly, with no gaps at the end or overlaps.
- Packed leaf: `u16 5, u32 raw size, u32 packed size`, then a PKWARE DCL "implode" stream.
- `res_unpack.py --check` over installed + CD language files: 7916 packed leaves decode to the declared size, 0 failures.
  25352 are stored without this wrapper; some use other encodings (e.g. animation frames).
- Packing method 4 (same 10-byte header, 3 leaves: `small.fnt`, `gotic400.fnt`, `scene10.bk1`): each command byte is
  operation (2 bits), long-count flag (1), count (5, or 13 with the next byte). 0 = copy from absolute output offset (u16),
  2 = literals, 3 = repeated byte.
- What the entries contain: `formats.md`.

## Scenes
- `SCENE.RES/sceneNN` holds `.bkg`, `.pal`, `.xlt` and `.map`. `.map` is a 640x480 image of area numbers for clicking.
  `describe_VD_thing("barrel1", 9)` refers to area 9, which covers the barrel in scene00.
- `PERSON.RES/persNNN` has image 0, the full body, and image 1, the 112x142 portrait.
- `describe_person(name, ?, x, y, ?)`: x, y is the top-left corner of the body. `describe_face(image, x, y)`: top-left corner
  of the portrait. Colour 0 is transparent in bodies. Backgrounds have colour 0 where the sky shows.

## Scripts
- Scenes, dialogue and scenarios are stored as plain script source, interpreted at runtime.

## Behaviour seen while running the original code
- No copy protection prompt appears.
- The fencing duel advances once per 100 ms whatever the processor speed. The battle also has a frame limit.
- The game can only be saved in a church, for 50 coins.
- A town is captured when all its forts are destroyed (0x50760). No separate land battle mode was found.
- Dark water near shores is the seabed drawn with colour 0, not a fault in the port.

## Crew

- Every town has three groups of men (gunners, sailors, fighters; `crewvar`), which grow daily to at most 225-375 each (0x3b490). This goes on through the whole game.
- On arrival (0x3b5b0) the boatswain offers min(men in the town, leadership - men on all the hero's ships). If that is 0 or less, nobody is offered and the menu line is gone.
- Leadership is not spent by taking men. So this is a limit on the whole fleet, and nothing tells the player about it. The port's change (`native/fixes.h`) leaves out the men on the ships: each visit offers up to the leadership, and space, pay and food limit the fleet.
- Leadership is 1 to 2500. Per day at sea (0x397c0) it rises by 1 to 6 with food for two days or more; it falls by about 4 % with less, and by up to 6 % while pay is overdue. Paying gives some back; battles change it too.
- Seen in the code but not changed: 0x397c0 sets `money_displayed` to 1 when the pay is settled, so from then on overdue pay counts from the first of the month, not from when the boatswain asks. And he does not mention a debt below 10 coins, though it counts.
- Fencing: two arrow keys together do not reliably give a diagonal; the move depends on which key came first.

## Prices

- Goods: table at 0xcc71c, 22 bytes each: number, icon, seen, then the extreme prices so far with town and day. Shops sell at 1.04 and buy at
  0.96 times the price of the town.
- Bug: on the page of one kind of goods the original has the two prices the wrong way round. "Maximum price was" shows the lowest price a
  shop paid, "Minimum price was" the highest price a shop asked. The port shows them the right way (`PRICES` in `native/fixes.h`).
- "Trade Info" lists the towns visited, with what they produce and need, but no prices.

## Music

- `MUSIC.RES` has 55 tunes in four folders: `fm.res`, `gm.res`, `gus.res`, `sws.res`. The type of the music driver chooses one (0x5dd90); its name is
  then at 0x1bcfec. The notes in `fm.res` and `gm.res` are the same; 20 tunes have other instrument volumes in `gm.res`.
- The game hands MIDI messages to the music driver with function 0x502: CX messages at offset 0x370 of the driver, 3 bytes each, 2 for a program change.
- Playing them on sampled instruments was tried (TinySoundFont; GeneralUser GS and MuseScore General) and not kept: the FM music was preferred.
- Speech and effects are 8 bits at 11 kHz, nearly all of them. The game mixes them at 22 kHz without smoothing, which adds noise above 5.5 kHz.

## Compared with DOSBox-X
`tools/dosbox_capture.sh` records the original without anyone at the keyboard; `tools/compare_picture.py` finds a screenshot
of the port in the recording.

| Screen | Pixels that differ |
|---|---|
| Introduction, 19 pictures over 36 s (every 13th pixel) | 0 |
| Main menu | 0 |
| Difficulty dialog | 100, all at the mouse pointer |
| Ship's deck | 0 |
| Town scenes 00 and 19 | 0 |

- The town scenes were shown by pointing the deck's entries in copies of `SCENPRG.RES` and `SCENE.RES` at them, in both
  programs, because the recording cannot use the mouse.
- The introduction runs at the same pace in both, and is silent for its first 20 seconds in DOSBox too.
- At 20,000 instead of 60,000 cycles DOSBox plays the introduction at the same pace.
- Not compared: battle, fencing, dialogue, the map, and sound beyond its start.

## Decisions
- 2026-12-22: the port is a Godot (4.8, standard build) project. TODOs live in GitHub issues.
- 2026-12-22: the game's own code runs in an interpreter (`native/`), inside Godot. Fixes for original bugs will be patches on
  top of it. No original code is distributed.
- Original assets are loaded from the player's own copy and never committed.

## Godot project
- `game/`. Test: `python3 tools/leaf_hashes.py original/SeaLegen/SL/*.RES original/SeaLegen/SL/*.ANR > work/expected.tsv`, then
  `godot --headless --path game -s tests/run.gd -- <repo>/original <repo>/work/expected.tsv`.

## Decompiling
- `tools/ghidra/export.sh` (about 1 minute) builds a Ghidra project in `work/ghidra` and writes all pseudocode to
  `work/decomp/sl.c`. It adds a `__watcall` convention and the script builtin names and the Miles names. The Ghidra install is not changed.
- Result: 2151 functions, all decompiled. 147 of them are script handlers that Ghidra's own analysis had missed.
- REA opens the ELF with its own temporary project, so it does not see this convention. Use `sl.c` for arguments, and REA
  for cross-references and assembly.
- Reading the output: `unaff_EDX`, `unaff_EBX`, `unaff_ECX` in a parameter list are normal 2nd, 3rd and 4th arguments.
  Registers saved with `push` sometimes show up as extra arguments at the end of a call. Check the assembly when the
  argument count matters.
- This is derived from the original program: `work/` stays out of the repo.
