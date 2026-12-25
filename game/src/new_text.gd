class_name NewText
## The original's text in a real font. The library reads it and takes it out of the picture (native/texts.h); new_icons.gd draws it here.

const ARCHIVE := "BATTLE.RES"
const FONTS: Array[String] = ["fnt08x16.fnt", "vad.fnt", "font0816.fnt", "vgathin.fnt", "gotic400.fnt", "vga@font.fnt", "big.fnt", "small.fnt"]
const LARGER := 1.15  # the small letters of Josefin Slab are lower than the original's
const MARGIN := 2  # around the pixels that say what is covered
const SIZE := 32  # the size the letters are measured in
const LEAVE_OUT := Vector2.INF

## For each font, how high its capitals are and where they stand.
var _capital: Array[float] = []
var _ground: Array[float] = []
var _font: Font = Style.font()
var _font_capital := 0.0
var _runs: Array[Dictionary] = []
var scrolls: Array[Rect2] = []  # on the new map of the sea, the text there has one colour, see new_papers.gd
var ink := Color.BLACK


## The fonts from the player's own files, as native/texts.h wants them. Empty if one is missing.
func description(archive: ResArchive) -> PackedByteArray:
	var out := PackedByteArray()
	if archive == null:
		return out
	var files := {}
	for entry in archive.entries:
		files[entry.name.to_lower()] = entry
	_capital.clear()
	_ground.clear()
	for file in FONTS:
		if not files.has(file):
			return PackedByteArray()
		var data := archive.read(files[file])
		var each := data.size() / 256
		var at := "H".unicode_at(0) * each
		var width := data.decode_u16(at)
		var rows: Array[int] = []
		for i in width * data.decode_u16(at + 2):
			if data[at + 4 + i]:
				rows.append(i / width)
		if rows.is_empty():
			return PackedByteArray()
		_capital.append(rows[-1] - rows[0] + 1.0)
		_ground.append(rows[-1] + 1.0)
		var start := out.size()
		out.resize(start + 4)
		out.encode_u32(start, data.size())
		out.append_array(data)
	return out


## Takes what picture_texts() of the library returns. Marks in `front` what the pointer covers; returns whether there is any.
func read(data: PackedByteArray, front: Image) -> bool:
	_runs.clear()
	var masks: Array[Array] = []
	var at := 0
	while at + 22 <= data.size():
		var n: Array[int] = []
		for i in 8:
			n.append(data.decode_u16(at + 2 * i))
		var colours := data.slice(at + 16, at + 22)
		var text := ""
		for c in data.slice(at + 22, at + 22 + n[5]):
			text += _letter(c, n[0])
		at += 22 + n[5]
		_runs.append({
			"font": n[0], "at": Vector2(n[1], n[2]), "width": n[3], "text": text, "shaded": n[6] == 1,
			"colour": Color8(colours[0], colours[1], colours[2]), "shade": Color8(colours[3], colours[4], colours[5]),
		})
		if n[7]:
			var size := Vector2i(n[3], n[4]) + Vector2i.ONE * 2 * MARGIN
			var mask := Image.create_from_data(size.x, size.y, false, Image.FORMAT_L8, data.slice(at, at + size.x * size.y))
			at += size.x * size.y
			masks.append([mask, Vector2i(n[1], n[2]) - Vector2i.ONE * MARGIN])
	# The margin above and below may belong to the next line, which knows better what is there.
	for margin in [0, MARGIN]:
		for one in masks:
			front.blit_rect(one[0], Rect2i(0, margin, one[0].get_width(), one[0].get_height() - 2 * margin), one[1] + Vector2i(0, margin))
	return not masks.is_empty()


func texts() -> Array:
	return _runs.map(func(run: Dictionary) -> String: return run.text)


## What is written in this part of the picture.
func words(within: Rect2) -> String:
	return " ".join(_runs.filter(func(run: Dictionary) -> bool: return within.has_point(run.at + Vector2(run.width, _ground[run.font]) / 2)).map(func(run: Dictionary) -> String: return run.text))


## `moved` can say for the place of each line how far it is moved, or LEAVE_OUT.
func draw(on: CanvasItem, moved := Callable()) -> void:
	if _font_capital == 0:
		_font_capital = _capital_of(_font)
	for run in _runs:
		var high: float = _capital[run.font] * LARGER
		var by: Vector2 = moved.call(Rect2(run.at, Vector2(run.width, _ground[run.font]))) if moved.is_valid() else Vector2.ZERO
		if by == LEAVE_OUT:
			continue
		var scale := high / _font_capital / SIZE
		var width := _font.get_string_size(run.text, HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE).x * scale
		var squeeze := minf(1, run.width / width)
		var at: Vector2 = run.at + by + Vector2(0, _ground[run.font] + (high - _capital[run.font]) / 2)
		var size := ceili(scale * SIZE)  # sizes are whole numbers, so it is made a little smaller
		var small := scale * SIZE / size
		var on_scroll := scrolls.any(func(scroll: Rect2) -> bool: return scroll.has_point(run.at))
		var lit := NewHover.at(Rect2(run.at, Vector2(run.width, _ground[run.font])))
		for layer in 2:
			if layer == 0 and (on_scroll or not run.shaded and lit == 0):
				continue
			on.draw_set_transform(at + (Vector2(0.75, 0.9) if layer == 0 else Vector2.ZERO), 0, Vector2(small * squeeze, small))
			on.draw_string(_font, Vector2.ZERO, run.text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(run.shade, 0.8 if run.shaded else 0.0).lerp(NewHover.BEHIND, lit) if layer == 0 else ink if on_scroll else run.colour.lerp(NewHover.LETTERS, lit))
	on.draw_set_transform(Vector2.ZERO)


## The height of the capitals for size 1.
static func _capital_of(font: Font) -> float:
	var server := TextServerManager.get_primary_interface()
	var rid := font.get_rids()[0]
	var glyph := server.font_get_glyph_index(rid, 256, "H".unicode_at(0), 0)
	server.font_render_glyph(rid, Vector2i(256, 0), glyph)
	return -server.font_get_glyph_offset(rid, Vector2i(256, 0), glyph).y / 256.0


## Code page 437, which the original writes in. Two of its fonts have other signs in some places.
static func _letter(code: int, font: int) -> String:
	if code == 35 and font != 1:
		return "…"
	if code == 36 and font == 0:
		return "„"
	return char(code) if code < 128 else "ÇüéâäàåçêëèïîìÄÅÉæÆôöòûùÿÖÜ¢£¥₧ƒáíóúñÑªº¿⌐¬½¼¡«»"[code - 128] if code < 176 else "ß" if code == 225 else "°" if code == 248 else "·"
