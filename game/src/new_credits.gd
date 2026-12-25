class_name NewCredits
extends Control
## With "New graphics", the credits: as in the original they roll up on black, but with sharp letters. The names are read from the player's own files, where they are painted.

const FILE := "BOXES.RES"
const PICTURES := 6  # credits1.vga and so on
const LETTERS := 69  # in units of new_book.gd, and so wide is the space between two people
const COLOUR := Color(0.98, 0.96, 0.91)
const SPEED := 40.0  # rows in a second
const FOOT := 399  # the row of the screen where they come in

static var _lines: Array = []  # row of the foot in the original, and the names
static var _task := -1

var _rolled := 0  # rows of the original
var _at := 0.0  # the same, but smoothly
var _paused := false


func _init(game: Object) -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)
	clip_contents = true
	hide()
	if _lines.is_empty() and _task < 0:
		var shared := GameData.archive(FILE)  # its name may be in small letters
		_task = WorkerThreadPool.add_task(_read.bind(game, shared.path if shared else ""))


## Before the library goes.
static func finish() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


static func _read(game: Object, path: String) -> void:
	var archive := ResArchive.open(path)
	if archive == null:
		return
	var pixels := PackedByteArray()
	var width := 0
	for i in PICTURES:
		var entry := archive.find("credits%d.vga" % (i + 1))
		var data := archive.read(entry) if entry else PackedByteArray()
		if data.size() < 4 or data.size() < 4 + data.decode_u16(0) * data.decode_u16(2) or width and width != data.decode_u16(0):
			return
		width = data.decode_u16(0)
		pixels.append_array(data.slice(4, 4 + width * data.decode_u16(2)))
	var said: Variant = JSON.parse_string(game.read_credits(pixels, width))
	if said is Array:
		_lines = said.map(_names)


## The names in a line: x, y of the foot, the text, and more. Four words are two people.
static func _names(line: Array) -> Array:
	var words: PackedStringArray = line[2].split(" ")
	return [line[1], [" ".join(words.slice(0, 2)), " ".join(words.slice(2))] if words.size() == 4 else [line[2]]]


## How many rows have rolled up; negative when there are no credits.
func show_rows(rolled: int) -> void:
	if rolled < 0 or _lines.is_empty():
		hide()
		_at = 0
	elif rolled != _rolled or not visible:
		if absi(rolled - _rolled) > 20 or not visible:
			_at = rolled
		show()
	_rolled = rolled


func pause(on: bool) -> void:
	_paused = on


func _process(delta: float) -> void:
	if visible and not _paused:
		_at = clampf(_at + delta * SPEED, _rolled - 1.0, _rolled + 1.0) if _rolled else 0.0
		queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color.BLACK)
	var scale_now := size.y / NewBook.UNITS.y
	var font := BookPage.font()
	var letters := roundi(LETTERS * scale_now)
	for line: Array in _lines:
		var row: float = line[0] - _at + FOOT
		if row < -20 or row > 440:
			continue
		var wide := func(text: String) -> float: return font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, letters).x
		var all: float = letters * (line[1].size() - 1.0)
		for name: String in line[1]:
			all += wide.call(name)
		var x: float = (size.x - all) / 2
		for name: String in line[1]:
			draw_string(font, Vector2(x, row * NewBook.PIXEL.y * scale_now), name, HORIZONTAL_ALIGNMENT_LEFT, -1, letters, COLOUR)
			x += wide.call(name) + letters
