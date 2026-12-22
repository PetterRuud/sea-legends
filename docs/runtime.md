# How the port works

The player's own `SL.COD` is loaded and run by an x86 interpreter. Around it is just enough of a DOS PC.

| File in `native/` | Part |
|---|---|
| `cpu.h` | 32-bit and 16-bit x86 with x87 |
| `le.h` | loads the DOS/4GW program (at its own address + 0x400000) |
| `machine.h` | DOS, DPMI, VGA and VESA, keyboard, mouse, timer |
| `files.h` | drives: C: is the install with a writable folder on top, D: is the CD image or folder |
| `sound.h` | Sound Blaster 16 and OPL3 (chip emulation: ymfm, BSD licence). The game's own drivers run on it |
| `state.h` | reads and writes the state of the whole machine |
| `player.h` | runs the machine in a thread; fast-forward |
| `godot.cpp` | the Godot class |
| `headless.cpp` | runs without a window from a list of steps, for tests |

The install and the CD are only read. Saves and the changed `SL.COM` go to a folder of their own.

## Quick saves
A quick save is a snapshot of the whole machine: memory, processor, screen, sound card and open files. It works in the middle of
a battle or a sentence. Continuing from one gives exactly the same picture and sound as never having stopped; tested in the
introduction, a church and a sea battle. A snapshot only fits the version of the port that made it when the list in `state()`
is unchanged: change the number in its `ID` whenever that list changes. The game's own saves are not affected.

## Building

- `native/build.sh` makes the library for Godot on the current system. Windows needs MinGW.
- Then open `game/` in Godot 4.8, or run `godot --path game`. On a fresh checkout Godot 4.8 crashes on exit after the first
  `--import`, because it discovers the library during that run. The import itself is complete. To avoid it, first write
  `res://sealegends.gdextension` to `game/.godot/extension_list.cfg`.
- Export presets for macOS, Windows and Linux are in `game/export_presets.cfg`. GitHub Actions builds all three.
- `native/build_headless.sh` makes `work/headless`. The steps are listed at the top of `headless.cpp`.

## Tests

- `tools/cpu_check.py`: the interpreter against Unicorn, one random instruction at a time (usage at the top of the file).
- `game/tests/library.gd`: the library loads; needs no original files.
- `game/tests/features.gd`: everything the port adds.
- The other files in `game/tests/`: loaders and the script interpreter against the original files, and a run of the game in Godot.
- `tools/anr.py`, `tools/land.py`, `tools/save.py`: check whole files.
- `tools/dosbox_capture.sh` and `tools/compare_picture.py`: compare the port with the original in DOSBox-X.
