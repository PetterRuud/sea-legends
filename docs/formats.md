# File formats

All numbers are little-endian. "Checked" says what was actually run, not what is assumed.
Archives (`.RES`, `.ANR`) and the packing methods are described in `findings.md`.

## Animations (.ANR) — `tools/anr.py`

An archive with these entries in order: `.ctr` (control), `.plr` (first palette), then `.kdr` (picture data) and `.pal`
(palettes) in the order they are used, `.voc` sounds, and last a `.dat` with cues. Pictures are 320x400.

`.ctr`:

| Offset | Type | Meaning |
|---|---|---|
| 0 | u16 | 0xAA55 |
| 2 | u16 | 0x210 |
| 4 | u16 | number of events |
| 6 | u16 | number of `.kdr` entries |
| 8 | u8 | pages, 1 or 2 |
| 14 | 10 bytes each | events: u8 kind, u8 unused, u32 time in ms, u32 size |

Event kinds: 0 = next frame, 5 = next palette, used from the next frame, 6 = next palette, used at once. The game ignores 1-4.

A frame takes as many `.kdr` entries as needed to fill 128000 pixels. With 2 pages, frames alternate between two buffers, so
a frame is the difference from the frame before the previous one. Each `.kdr` is a list of commands; `n` is the low 5 bits, or
13 bits together with the next byte if bit 0x20 is set:

| Command byte | Meaning |
|---|---|
| `00xnnnnn` | leave n pixels |
| `01xnnnnn` c | n pixels of colour c |
| `10xnnnnn` ... | n pixels; stored as every 4th pixel from the first, then every 4th from the second, ... |
| `11nnnnnn` | copy (n+1)*4 pixels from the line above |

`.dat` has 94-byte records. The first is the subtitle window. The others: s8 kind, u8 colour, s32 first frame, s32 last frame,
s16 x or volume, s16 y or pan, 80 bytes of text or file name. Kinds: 0 and up = subtitle in that font, -1 = music,
-2 = sound effect once, -3 = sound effect during the frames, -4 = speech.

Checked: all 41 animations (installed files and the German and French ones on the CD) decode to exactly full frames with
nothing left over. 14 screenshots of the running intro match the decoded frames.

## Pictures

- **Raw**: u16 width, u16 height, 8-bit pixels. `.bkg`, `.vga`, `.cur` (with 4 more bytes), all of `VOXELSEA`, and the
  numbered ship and fort views (`name.<view><frame>`). 3047 entries.
- **Run-length** (`tools/sprite.py`): `.spr`, `.ico`, `.vgp`, `.map`, `.sns` and others. 1890 entries.
- **Palettes**: 768 bytes, 6 bits per colour. 111 entries.
- **`.xlt`**: 65536 bytes, a 256x256 table that blends two colours. `battle.xlt` is four of them. 86 entries.
- **`.map`**: area numbers of a scene, for clicking. Same coding as run-length pictures.

## Battle maps (LAND.RES) — `tools/land.py`

251 u32 offsets, 0xFFFFFFFF = absent; the last one is the end of the data.

| Entries | Contents |
|---|---|
| 0-99 | 10x10 colour tiles of 80x80, run-length coded |
| 100-199 | height tiles, same layout |
| 200-249 | 5x5 cells of the far landscape, two entries each: vertices, polygons |

Vertex: s32 x, y, z. Polygon, 26 bytes: u8 1, u8 colour, s32 8, s32 0x7FFFFFF8, u16, u16, then up to 6 s16 vertex
numbers, 0x7FFF = unused. The meaning of the constant fields is not known.

Checked: all 92 maps have 200 correct tiles, and every polygon points at existing vertices.

## Saved games (slNNNNN.sav) — `tools/save.py`

A 0x8F byte header (`SL`, name at 14), then one packed block (method 5) with these sections in order:

| Section | Size |
|---|---|
| script variables | u32 count, u32 size, names; u32 count, s32 values |
| script texts | u32 count, u32 size, names; u32 size, texts |
| ships | 248 x 208 |
| objects | 11024 |
| hero | 264 |
| captains | 303 x 70 |
| crew | 240 |
| trade | 0x370 + 0x28 |
| list | u16 count, 0x89 bytes each |
| cities | 20 x 386 |
| block | 0x66B*2 + 0x35*12 + 2 + 0x5D*2 |
| list | u16, u16 count, 15 bytes each |
| scenario | two u32; lists of 16, 20, 16, 34 and 29 byte records; 23 towns with 10 rooms, each with people (38) and dialogue (41); three tables of 1024 |
| battle | 0xC4 + 0x50 |
| block | 148 |
| animations seen | 17 x u32 |
| last | u8 |

The starting values of ships, objects, hero, captains and crew are the entries of the same names in `GLOBOBJ0`. Most fields
inside the records are not mapped.

Checked: a save made by the running game parses with no bytes left. The game loads it again, in all three languages. A save
written by the original in DOSBox-X also parses completely and loads in the port.

## Settings (SL.COM)

`SL.COM` starts the game and holds its settings: 0x3F1 bytes at file offset 3, each XOR 0xC5.

| Offset | Meaning |
|---|---|
| 0x03 | CD path |
| 0x53 | game path |
| 0xA3 | volumes |
| 0x12E | digital sound driver |
| 0x246 | music driver |
| 0x2DE | u16 language: 0 English, 1 German, 2 French; the digit is used in file names |
| 0x335 | per file, 2 bytes: read from the CD or the hard disk |

## Sound

- `.voc`: Creative Voice, 141 entries.
- `.hmp`: XMIDI (`FORM....XDIR`) despite the name, 220 entries. The Miles drivers of the game play it.

## Other files

- `.tmp`, 1540 bytes: a ship or fort class. Names of 20 bytes in each language, then numbers (not mapped).
- `.fnt`: fonts. `small.fnt` has 256 glyphs of 44 bytes: u16 width, u16 height, pixels.
- `.txp`: letter texts; byte 0xFC and a number is a placeholder.
- `wind0.dat`, `wind1.dat`: tables of number pairs.
- `packland.tbl`, `battle.grd`: colour tables.
- `GDISKS0` `.dat` and `.res`: menu items, a u16 count, then names and numbers.
- `.cmp`: text.
