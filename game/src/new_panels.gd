class_name NewPanels
extends Control
## With "New graphics", the instruments of a battle (keys 1 to 4) and the messages with a face. The library leaves the original's out of the picture and says
## what is on them (struct Panel in native/wide.h); here they are drawn again, a little smaller, in the corners of the wide picture. The plates, scales, ships
## and forts are in data/panels (art/panels.py and art/panel_ships.py), the three faces are the original's own, painted anew by painter.gd.
## They are read when a battle comes near and dropped after it, those of the ships only when there is such a ship. Until all others are there, the
## original's are shown.
##
## All places are pixels of the original's plate of 146x74, from its upper left corner; sizes are units of the picture, of which 2x2.4 are such a pixel.

const ART := 256  # in set_deck_art() of the library
const FOLDER := "res://data/panels/%s.webp"
const PARTS: Array[String] = ["plate", "depth", "message", "ruler_hull", "ruler_sails", "ring", "card", "gauge", "slide", "arrow", "tag_wind", "tag_speed", "shot_0", "shot_1", "shot_2",
	"water", "waves", "deep", "sand", "rocks", "top", "stern", "fort_stone", "fort_tower", "fort_wood", "fort_town"]
## The ships in the order of the game's classes.
const CLASSES: Array[String] = ["warship", "hooker", "pinnace", "galleon", "fluyt", "pink", "batship", "brig", "frigate", "wargal"]
const FLAGS := "res://data/ships/flags.webp"  # 3x2 of them, in the order of the game's countries
const REST := 6.0  # seconds after a battle until the pictures are dropped

## The look: all of it can be changed here.
const SIZE := 0.72  # of a plate, compared with the original's
const EDGE := 5.33  # between a plate and the edge of the picture
const PIXEL := Vector2(2, 2.4)
const PER_UNIT := 20.0 / 72.0  # one pixel of the pictures of plates and ships
const PLATE := Vector2(146, 74)
const MARGIN := 0.4 * 20  # around the pictures of plates, for their shadow
const IVORY := Color8(244, 226, 190)
const DARK := Color8(40, 16, 8)
const INK := Color8(38, 20, 8)
const LINE := Color8(34, 18, 6)  # on the scales
const LETTERS := 17.8  # height of the font for names and numbers
const ROW := 8.2  # between two lines of them
const NAME := Vector2(6.5, 12.5)  # of a ship
const SHADE := 9  # around letters on wood or sails, for a font of 32
## The light at dawn, at night and at dusk; the original's get darker too.
const LIGHT: Dictionary[int, Color] = {2: Color(0.88, 0.76, 0.76), 3: Color(0.78, 0.78, 0.82), 4: Color(0.88, 0.76, 0.76)}
# Wind and speed
const COMPASS := Vector2(73, 37)
const GUNS: Array[Color] = [Color8(255, 252, 240), Color8(240, 52, 38), Color8(96, 100, 112)]  # ready, being loaded, nobody there
const GAUGES: Array[float] = [13.0, 133.0]
const WIND := Color(1.55, 1.75, 1.9)  # makes the steel of the arrow as light as the original's
# A ship
const WATERLINE := 60.5
const MIDDLE := 66.0  # of the ship and the scale below it
const GONE := 0.24  # how much is seen of the part of the hull that is lost
# The depth
const WINDOW := Rect2(8, 8, 113, 61)
const SURFACE := 23.6
const KEEL := 26.6
const DEEPER := 0.86  # pixels for each 100 units
const GROUND: Array[String] = ["sand", "rocks"]
const GROUND_EDGE: Array[float] = [20.0, 18.0]  # pixels of these pictures above the ground
# A message
const PAPER := Rect2(62, 8.5, 77.5, 57)
const PAPER_WIDE := 144.0  # for a line of text, in units
const FACE := Rect2(5.75, 17.25, 50.5, 39.5)
const WORDS := 18.7
const LINES := 8.4

enum Kind { WIND, OWN, TARGET, DEPTH, MESSAGE }
const MOVE := {Kind.WIND: [1, 2, 3, 4], Kind.DEPTH: [0]}  # the numbers that go smoothly


class Plate:
	extends RefCounted
	var kind := Kind.WIND
	var right := false
	var low := false
	var step := 0
	var v := PackedInt32Array()
	var moving := PackedFloat32Array()  # the same, on the way there, see _follow()
	var words := PackedStringArray()


var _game: Object
var _painter: Painter
var _panels: Array[Plate] = []
var _last := PackedByteArray()
var _pictures: Dictionary[String, Texture2D] = {}
var _files: Files
var _faces: Array[Texture2D] = []
var _jobs: Array[Painter.Job] = []
var _ships: Dictionary = {}  # where the parts are in the pictures of the ships
var _font: Font = Style.font()
var soon := false  ## there may be a battle or a voyage
var _told := false  # the library leaves the original's out
var _near := false
var _away := 0.0
var _clock := 0.0
var _base := Transform2D.IDENTITY
var _sharp := 1.0


## `painter` may be null; then the faces are only made smooth.
func _init(game: Object, painter: Painter) -> void:
	_game = game
	_painter = painter
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_ships = JSON.parse_string(FileAccess.get_file_as_string("res://data/panels/ships.json"))
	_make_faces()
	resized.connect(queue_redraw)
	hide()


func _exit_tree() -> void:
	for job in _jobs:
		job.cancelled = true
	_tell(false)


## data: what picture_panels() of the library returned with the newest picture. sky: whether there is a sea at all, its light and how far it is faded.
func show_panels(data: PackedByteArray, sky: NewSky) -> void:
	_near = sky != null and sky.visible
	if _near:
		var light: Color = LIGHT.get(sky.numbers[1], Color.WHITE)
		modulate = Color(light * sky.bright, 1)
	if data == _last:
		return
	_last = data
	var before := _panels
	_panels = read(data)
	for panel in _panels:
		panel.moving = PackedFloat32Array(Array(panel.v))
		for old in before:
			if old.kind == panel.kind and old.v.size() and panel.v.size() and (old.v[0] == panel.v[0] or panel.kind != Kind.WIND):  # not when one looks to another side
				for i: int in MOVE.get(panel.kind, []):
					panel.moving[i] = old.moving[i]
	visible = not _panels.is_empty()
	queue_redraw()


static func read(data: PackedByteArray) -> Array[Plate]:
	var out: Array[Plate] = []
	var at := 0
	while at + 24 <= data.size():
		var n := data.slice(at, at + 24).to_int32_array()
		at += 24
		var made := Plate.new()
		made.kind = n[0] as Kind
		made.right = n[1] > 174
		made.low = n[2] > 126
		made.step = n[3]
		if n[4]:
			made.v = data.slice(at, at + 4 * n[4]).to_int32_array()
		at += 4 * n[4]
		for i in n[5]:
			var long := data.decode_s32(at)
			made.words.append(_letters(data.slice(at + 4, at + 4 + long)))
			at += 4 + long
		out.append(made)
	return out


static func _letters(data: PackedByteArray) -> String:
	var out := ""
	for code in data:
		out += NewText._letter(code, 1)
	return out


## What is written on them now, for tests.
func texts() -> Array:
	var out := []
	for panel in _panels:
		match panel.kind:
			Kind.OWN, Kind.TARGET:
				out.append_array(names_of(panel))
				if panel.v and panel.v[0] == 0:
					out.append("%d/%d" % [panel.v[6], panel.v[4]])
				if panel.v and panel.v[0] < 2:
					out.append("%d%%" % panel.v[7])
			Kind.MESSAGE:
				out.append(panel.words[0])
	return out


## Whether the original's would be seen now, but not for long. See curtain.gd.
func waits() -> bool:
	return _near and not _told


# ---- the pictures ----

func _process(delta: float) -> void:
	_clock += delta
	if visible:
		_follow(delta)
		queue_redraw()  # the waves and the flag
	_away = 0.0 if _near or soon else _away + delta
	if (_near or soon) and not _told:
		if _files == null:
			_files = Files.new(_paths())
		if _files.is_ready() and _faces.size() == 3 and not null in _faces:
			for path in _paths():
				_pictures[path] = _files.take(path)
			_tell(true)
	elif _away > REST and _files:
		_tell(false)
		_pictures.clear()
		_files = null


## The game tells the course, wind, speed and depth about 8 times a second; the card, the slides and the ground go there smoothly.
func _follow(delta: float) -> void:
	for panel in _panels:
		if panel.v.is_empty():
			continue
		for i: int in MOVE.get(panel.kind, []):
			var goal := float(panel.v[i])
			if panel.kind == Kind.WIND and i < 3:
				goal += 1000 * roundf((panel.moving[i] - goal) / 1000)
			panel.moving[i] = lerpf(panel.moving[i], goal, 1 - exp(-delta / 0.12))


## All have to be there before the library leaves the first of the original's out.
static func _paths() -> Array[String]:
	var out: Array[String] = [FLAGS]
	for part in PARTS:
		out.append(FOLDER % part)
	return out


## Ships that may be looked at, as places in CLASSES.
func expect(ships: Array) -> void:
	if _files:
		_files.want(ships.map(func(ship: int) -> String: return FOLDER % ("ship_" + CLASSES[ship])))


func _tell(ready: bool) -> void:
	if ready != _told and is_instance_valid(_game):
		_told = ready
		_game.change_deck_art(ART, ready)
		if ready and (_near or _game.get_mode() == 1):
			Curtain.ask()


## Done once, long before the first battle. In the colours of the day.
func _make_faces() -> void:
	var archive: ResArchive = GameData.archive(NewText.ARCHIVE)
	var colours := archive.find("battle.pal") if archive else null
	if colours == null:
		return
	var palette := archive.read(colours).slice(-768)
	_faces.resize(3)
	for i in 3:
		var entry := archive.find("face.0%d" % i)
		var data := archive.read(entry) if entry else PackedByteArray()  # its size, then its pixels
		var wide := data.decode_u16(0) if data.size() > 4 else 0
		var high := data.decode_u16(2) if wide else 0
		if high == 0 or data.size() < 4 + wide * high:
			return
		var pixels := PackedByteArray()
		for p in data.slice(4, 4 + wide * high):
			for k in 3:
				pixels.append(mini(255, roundi(palette[3 * p + k] * 255 / 63.0)))
		var image := Image.create_from_data(wide, high, false, Image.FORMAT_RGB8, pixels)
		if _painter:
			var job := _painter.paint(image, -100)
			job.finished.connect(func() -> void: _faces[i] = job.texture)
			_jobs.append(job)
		else:
			image.resize(wide * 4, high * 4, Image.INTERPOLATE_LANCZOS)
			image.generate_mipmaps()
			_faces[i] = ImageTexture.create_from_image(image)


# ---- drawing ----

func _draw() -> void:
	if not _told:
		return
	# The picture may be a little wider than the window.
	var seen := get_global_transform_with_canvas().affine_inverse() * get_viewport_rect()
	var left := maxf(0, seen.position.x) + EDGE
	var right := minf(size.x, seen.end.x) - EDGE - PLATE.x * PIXEL.x * SIZE
	_sharp = get_global_transform_with_canvas().get_scale().y * get_viewport().get_screen_transform().get_scale().y * SIZE
	for panel in _panels:
		_base = Transform2D(0, Vector2.ONE * SIZE, 0, Vector2(right if panel.right else left, size.y - EDGE - PLATE.y * PIXEL.y * SIZE if panel.low else EDGE))
		match panel.kind:
			Kind.WIND: _draw_wind(panel)
			Kind.OWN, Kind.TARGET: _draw_ship(panel)
			Kind.DEPTH: _draw_depth(panel)
			Kind.MESSAGE: _draw_message(panel)
	draw_set_transform(Vector2.ZERO)


func _picture(part: String) -> Texture2D:
	return _pictures[FOLDER % part]


## From here on, places are units from this pixel of the plate.
func _move(at: Vector2, angle := 0.0, scale_now := 1.0) -> void:
	draw_set_transform_matrix(_base * Transform2D(angle, Vector2.ONE * scale_now, 0, at * PIXEL))


## A picture with its middle here. wide: in units; 0: as it was made.
func _put(what: Texture2D, at: Vector2, wide := 0.0, angle := 0.0, tint := Color.WHITE) -> void:
	_move(at, angle)
	var full := what.get_size() * (wide / what.get_width() if wide else PER_UNIT)
	draw_texture_rect(what, Rect2(-full / 2, full), false, tint)


## The same with a shadow on what is below it.
func _lay(what: Texture2D, at: Vector2, wide := 0.0, angle := 0.0, tint := Color.WHITE) -> void:
	for k in 2:
		_put(what, at + Vector2(0.5, 0.6) * (k + 1), wide, angle, Color(0, 0, 0, 0.24))
	_put(what, at, wide, angle, tint)


func _plate(part: String) -> void:
	_move(Vector2.ZERO)
	var what := _picture(part)
	draw_texture_rect(what, Rect2(Vector2.ONE * -MARGIN, what.get_size() * PER_UNIT), false)


## part: how much of the text is to the left of this place.
func _write(text: String, at: Vector2, high: float, colour: Color, part := 0.0, edge := Color.TRANSPARENT) -> void:
	const MADE := 32
	var by := high / MADE
	_move(at - Vector2(_width(text, high) * part / PIXEL.x, 0), 0, by)
	if edge.a:
		draw_string_outline(_font, Vector2.ZERO, text, HORIZONTAL_ALIGNMENT_LEFT, -1, MADE, SHADE, edge, 3, 0, 0, _sharp * by)
	draw_string(_font, Vector2.ZERO, text, HORIZONTAL_ALIGNMENT_LEFT, -1, MADE, colour, 3, 0, 0, _sharp * by)


func _width(text: String, high: float) -> float:
	return _font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 64).x * high / 64


## The sea from the side, with its left upper corner here. It has three moments, one after the other.
func _waves(at: Vector2, wide: float) -> void:
	var what := _picture("waves")
	var rest := fmod(_clock * 1.6, 3)
	var high := what.get_height() / 3.0
	_move(at)
	for k in 2:
		var moment := (int(rest) + k) % 3
		var long := wide / PER_UNIT
		draw_texture_rect_region(what, Rect2(0, 0, wide, high * PER_UNIT), Rect2(0, moment * high + 1, long, high - 2), Color(1, 1, 1, smoothstep(0.4, 1.0, fmod(rest, 1)) if k else 1.0))


func _draw_wind(panel: Plate) -> void:
	_put(_picture("water"), COMPASS, 137.8)
	var known := not panel.v.is_empty()
	var up := -(panel.moving[1] + 250 * panel.v[0]) * TAU / 1000 if known else 0.0  # where the north is, from the top clockwise
	_put(_picture("card"), COMPASS, 188 * 8.6 / 9.6, up)
	_put(_picture("ring"), COMPASS, 188)
	for i in 4:
		var at := COMPASS + Vector2.UP.rotated(up + i * PI / 2) * 67.1 / PIXEL
		_write("NESW"[i], at + Vector2(0, 2.7), 19.6, Color8(150, 20, 12) if i == 0 else Color8(24, 14, 8), 0.5)
	if known:
		var turn := (1 - panel.v[0]) * PI / 2  # the bow is to the left when you look over the right side
		_lay(_picture("top"), COMPASS + Vector2(-2.8, 0).rotated(turn) / PIXEL, 109, turn)
		for i in range(6, panel.v.size() - 2, 3):
			var at := Vector2(panel.v[i + 1], panel.v[i + 2]) * PIXEL * (Vector2(0.76, 1.08) if panel.v[0] % 2 else Vector2(1.08, 0.76)) + Vector2(-0.8, 0).rotated(turn)
			_move(COMPASS)
			draw_circle(at, 3.2, Color8(24, 8, 6), true, -1, true)
			draw_circle(at, 2.5, GUNS[panel.v[i]], true, -1, true)
		var from := up + panel.moving[2] * TAU / 1000
		_lay(_picture("arrow"), COMPASS + Vector2.UP.rotated(from) * 39.1 / PIXEL, 17, from + PI, WIND)
	for i in 2:
		var x := GAUGES[i]
		_put(_picture("gauge"), Vector2(x, 37), 52.2)
		_put(_picture(["tag_wind", "tag_speed"][i]), Vector2(x, 66.6), 42.8)
		var middle := Vector2(x, 37) + Vector2(0.32, -0.35) * 18 / PIXEL  # of the scale, which is 17.1 x 120.6
		_move(middle)
		var long := 114.8
		if i == 0:
			for k in 11:
				_line(long * (0.5 - k / 10.0), 0.55 if k % 5 == 0 else 0.3)
		else:
			for k in 12:  # from -96 to 256
				_line(long * (0.5 - k / 11.0), 1.0 if k == 3 else 0.55 if k == 7 or k == 11 else 0.3)
		if known:
			var value := panel.moving[3] / 1000.0 if i == 0 else (panel.moving[4] + 96) / 352.0
			_lay(_picture("slide"), middle + Vector2(-9.5, long * (0.5 - clampf(value, 0, 1))) / PIXEL, 26.2)


## On a scale that stands, from its right edge. wide: how much of it.
func _line(y: float, wide: float) -> void:
	draw_line(Vector2(7.6, y), Vector2(7.6 - 15.2 * wide, y), LINE, 1.3, true)


## The lines of text on the plate of a ship.
static func names_of(panel: Plate) -> PackedStringArray:
	var out := PackedStringArray()
	if panel.words.is_empty():
		return out
	var ours := panel.v.size() > 11 and panel.v[11] != 0
	if ours:
		out.append(panel.words[2])
	if panel.words[0]:
		out.append(panel.words[0])
	out.append("“%s”" % panel.words[1])
	if panel.v[8] >= 0:
		out.append("%d.%d%s" % [panel.v[10] / 18520, panel.v[10] % 18520 / 1852, panel.words[3]])
	return out


func _draw_ship(panel: Plate) -> void:
	_plate("plate")
	if panel.v.is_empty():
		return
	var v := panel.v
	var high := 0.0  # of what is shown, above the water, in pixels of the plate
	var left := 0.0
	var names := names_of(panel)
	if v[0] == 0:
		var ship: Dictionary = _ships[CLASSES[clampi(v[1], 0, 9)]]
		high = ship.water * PER_UNIT / PIXEL.y
		left = MIDDLE - ship.size[0] * PER_UNIT / PIXEL.x / 2
		_draw_vessel(v, ship, Vector2(left, WATERLINE - high))
		_draw_sails(v, WATERLINE - high + ship.free * PER_UNIT / PIXEL.y)
		_waves(Vector2(17, WATERLINE - 2.4), 101 * PIXEL.x)
		_draw_hull(v[7], left + ship.bow * PER_UNIT / PIXEL.x, left + ship.end * PER_UNIT / PIXEL.x)
	else:
		var name_of: String = "fort_town" if v[0] == 2 else "fort_" + ["stone", "tower", "wood"][clampi(v[1] - 10, 0, 2)]
		var what := _picture(name_of)
		var full := what.get_size() * PER_UNIT
		var foot: float = _ships[name_of].ground * PER_UNIT
		high = foot / PIXEL.y
		left = MIDDLE - full.x / PIXEL.x / 2
		var at := Vector2(left, WATERLINE + 4 - high)
		var lost := full.x * (1 - v[7] / 100.0) if v[0] == 1 else 0.0
		_move(at)
		for part: Rect2 in [Rect2(0, 0, lost, full.y), Rect2(lost, 0, full.x - lost, full.y)]:
			if part.has_area():
				draw_texture_rect_region(what, part, Rect2(part.position / PER_UNIT, part.size / PER_UNIT), Color(1, 1, 1, GONE if part.position.x < lost else 1.0))
		if v[0] == 1:
			_draw_hull(v[7], left, left + full.x / PIXEL.x)
		_flag(v[2], at + Vector2(_ships[name_of].flag[0], _ships[name_of].flag[1]) * PER_UNIT / PIXEL, true)
	if v[8] >= 0:
		var aim: float = WATERLINE - ([5.2, 4.0, 3.0, 2.0][clampi(v[9], 0, 3)] + [0.0, 0.1, 0.2, 0.5][clampi(v[9], 0, 3)] * high)
		aim = maxf(aim, NAME.y + ROW * (names.size() - 1) + 6)  # not on the text
		var x := left - 1.0
		_move(Vector2.ZERO)
		for k: float in [-7.6, -5.0, 3.4, 6.0]:
			draw_line(Vector2(x + k, aim) * PIXEL, Vector2(x + k + 1.5, aim) * PIXEL, IVORY, 1.6, true)
		_put(_picture("shot_%d" % clampi(v[8], 0, 2)), Vector2(x, aim), 15.5)
	var y := NAME.y
	for text in names:
		var hidden: bool = y == NAME.y and v[11] != 0 and fmod(_clock, 1.0) > 0.6  # "Our" blinks
		if not hidden:
			_write(text, Vector2(NAME.x, y), LETTERS, IVORY, 0, Color(DARK, 0.85))
		y += ROW


## Hull and masts with those sails that are left, set or rolled up. The hull is only a shade as far as it is lost, from the bow on.
func _draw_vessel(v: PackedInt32Array, ship: Dictionary, corner: Vector2) -> void:
	var what: Texture2D = _files.take(FOLDER % ("ship_" + CLASSES[clampi(v[1], 0, 9)]))
	_move(corner, 0, PER_UNIT)
	var rail: float = ship.rail
	var cut: float = ship.bow + (ship.end - ship.bow) * (1 - v[7] / 100.0) if v[7] < 100 else 0.0
	var s: Array = ship.ship
	for part: Rect2 in [Rect2(0, 0, 4000, rail), Rect2(cut, rail, 4000, 4000), Rect2(0, rail, cut, 4000)]:
		var here := part.intersection(Rect2(s[4], s[5], s[2], s[3]))
		if here.has_area():
			var tint := Color(1, 1, 1, GONE if part.position.y == rail and part.size.x < 4000 else 1.0)
			draw_texture_rect_region(what, here, Rect2(here.position + Vector2(s[0] - s[4], s[1] - s[5]), here.size), tint)
	for k in ship.draw:
		if k < v[4]:
			var r: Array = ship.sails[int(k)][0 if k < v[5] else 1]
			draw_texture_rect_region(what, Rect2(r[4], r[5], r[2], r[3]), Rect2(r[0], r[1], r[2], r[3]))
	_flag(v[2], corner + Vector2(ship.flag[0], ship.flag[1]) * PER_UNIT / PIXEL, false)


## How much of the hull is left; the scale goes from the bow to the stern.
func _draw_hull(percent: int, bow: float, end: float) -> void:
	_put(_picture("ruler_hull"), Vector2(68, 68.6))
	_move(Vector2(0, 68.6))
	for k in 11:
		var x := lerpf(bow, end, k / 10.0) * PIXEL.x
		draw_line(Vector2(x, 4.6), Vector2(x, -5.0 if k % 5 == 0 else 0.6), LINE, 1.3, true)
	_lay(_picture("slide"), Vector2(lerpf(end, bow, clampf(percent / 100.0, 0, 1)), 67.4), 22, -PI / 2)
	_write("%d%%" % percent, Vector2(120.5, 71.0), LETTERS * 0.85, IVORY, 0, Color(DARK, 0.85))


## How many sails are wished, of those that are left. below: where the sails and the flag of the stern begin; the numbers stay above.
func _draw_sails(v: PackedInt32Array, below: float) -> void:
	_put(_picture("ruler_sails"), Vector2(130.5, 34))
	_move(Vector2(129.7, 34))
	const LONG := 133.6
	for k in v[3] + 1:
		_line(LONG * (0.5 - float(k) / maxi(v[3], 1)), 0.55 if k % 5 == 0 else 0.3)
	var y := 34 + LONG * (0.5 - clampf(float(v[6]) / maxi(v[3], 1), 0, 1)) / PIXEL.y
	_lay(_picture("slide"), Vector2(123.6, y), 25, signi(v[5] - v[6]) * PI / 5)  # tilted while sails are set or taken in
	_write("%d/%d" % [v[6], v[4]], Vector2(117.6, clampf(y + 2.4, 10, clampf(below - 1.5, 10, 56))), LETTERS, IVORY, 1, Color(DARK, 0.85))


## It waves to the right of its staff. small: on a fort.
func _flag(country: int, at: Vector2, small: bool) -> void:
	const PARTS_OF := 10
	var full := Vector2(17, 11) * (0.9 if small else 1.0)
	var points := PackedVector2Array()
	var uvs := PackedVector2Array()
	var colours := PackedColorArray()
	points.resize(2 * PARTS_OF + 2)
	uvs.resize(2 * PARTS_OF + 2)
	colours.resize(2 * PARTS_OF + 2)
	var corner := Vector2(clampi(country, 0, 5) % 3, clampi(country, 0, 5) / 3)
	for i in PARTS_OF + 1:
		var t := float(i) / PARTS_OF
		var phase := t * 7.5 - _clock * 5.5
		var bend := sin(phase) * 1.5 * minf(1, t * 2)
		var shade := 0.88 + 0.14 * cos(phase) * minf(1, t * 2)
		for low in 2:
			var k := 2 * PARTS_OF + 1 - i if low else i
			points[k] = Vector2(t * full.x, bend + low * full.y - (full.y / 2 if not small else full.y))
			uvs[k] = (corner + Vector2(lerpf(0.02, 0.98, t), 0.98 if low else 0.02)) / Vector2(3, 2)
			colours[k] = Color(shade, shade, shade)
	_move(at)
	if small:
		draw_line(Vector2(0, 2), Vector2(0, -full.y - 1), DARK, 1.6, true)
	draw_polygon(points, colours, uvs, _pictures[FLAGS])


func _draw_depth(panel: Plate) -> void:
	if panel.v.is_empty():
		_plate("depth")
		return
	var top := WINDOW.position * PIXEL
	var full := WINDOW.size * PIXEL
	_move(Vector2.ZERO)
	var sky := PackedColorArray([Color8(110, 150, 195), Color8(110, 150, 195), Color8(200, 220, 238), Color8(200, 220, 238)])
	var water := (SURFACE - 1) * PIXEL.y
	draw_polygon([top, top + Vector2(full.x, 0), Vector2(top.x + full.x, water), Vector2(top.x, water)], sky)
	draw_texture_rect(_picture("deep"), Rect2(top.x, water, full.x, top.y + full.y - water), false)
	var stern := _picture("stern")
	var wide := 66.0
	var tall := wide * stern.get_height() / stern.get_width()
	var line := stern.get_height() * 16 / 22.0
	var from := Vector2(64.5 * PIXEL.x - wide / 2, SURFACE * PIXEL.y - tall * 16 / 22.0)
	draw_texture_rect_region(stern, Rect2(from, Vector2(wide, tall * 16 / 22.0)), Rect2(0, 0, stern.get_width(), line))
	draw_texture_rect_region(stern, Rect2(from + Vector2(0, tall * 16 / 22.0), Vector2(wide, tall * 6 / 22.0)), Rect2(0, line, stern.get_width(), stern.get_height() - line), Color(0.45, 0.6, 1.0))
	var kind := clampi(panel.v[1], 0, 1)
	var ground := _picture(GROUND[kind])
	var y := maxf(KEEL + DEEPER * panel.moving[0] / 100.0, 12) * PIXEL.y - GROUND_EDGE[kind] * PER_UNIT
	var seen := top.y + full.y - y
	if seen > 0:
		draw_texture_rect_region(ground, Rect2(top.x, y, full.x, seen), Rect2(0, 0, ground.get_width(), seen / PER_UNIT))
	_waves(Vector2(WINDOW.position.x, SURFACE - 2.8), full.x)
	_plate("depth")
	_move(Vector2(131.5, 0))
	for k in 9:  # 600 units each
		_line((KEEL + 6 * DEEPER * k) * PIXEL.y, 0.8 if k % 2 == 0 else 0.45)


func _draw_message(panel: Plate) -> void:
	if panel.v.is_empty():
		return
	_move(Vector2.ZERO)
	var face := Rect2(FACE.position * PIXEL, FACE.size * PIXEL)
	if panel.v[0] >= 0 and panel.v[0] < 3:
		draw_texture_rect(_faces[panel.v[0]], face, false)
	else:
		draw_rect(face, DARK)
	_plate("message")
	var high := WORDS
	var lines := _wrap(panel.words[0], high)
	while high > 8 and (lines.size() * high * LINES / WORDS > PAPER.size.y - 4 or _widest(lines, high) > PAPER_WIDE):
		high *= 0.97
		lines = _wrap(panel.words[0], high)
	var row := LINES * high / WORDS
	var middle := PAPER.get_center()
	for i in lines.size():
		_write(lines[i], Vector2(middle.x, middle.y + 2.6 * high / WORDS + row * (i - (lines.size() - 1) / 2.0)), high, INK, 0.5)


func _widest(lines: PackedStringArray, high: float) -> float:
	var out := 0.0
	for line in lines:
		out = maxf(out, _width(line, high))
	return out


## The original's German has line breaks of its own, some of them within a word. A line may also end after a hyphen.
func _wrap(text: String, high: float) -> PackedStringArray:
	var out := PackedStringArray([""])
	for word in text.replace("-\n", "-").replace("\n", " ").split(" ", false):
		var first := true
		for part in word.replace("-", "-\n").split("\n", false):
			var longer := out[-1] + (" " if first and out[-1] else "") + part
			first = false
			if out[-1] and _width(longer, high) > PAPER_WIDE:
				out.append(part)
			else:
				out[-1] = longer
	return out
