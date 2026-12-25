class_name NewPapers
extends Control
## With "New graphics", the papers and maps that fill the screen: the letter, the ship's log, the book at the start, the treasure maps, the map of the sea and the chart of a voyage.
## The library finds them (native/papers.h) and says what lies on them; everything is drawn new here. Lies over the picture, under the people, the icons and the text, and goes on
## to both sides in a wide window. Places are those of the original's 640x480. As long as a picture is not there, or there is none, the original's is shown.

enum Kind { TOWN, SHIP, SIGN, BUTTON, SCROLL, FRAME }  # as in native/papers.h

const FOLDER := "res://data/papers/%s.webp"
const SCALE := 1 / 4.5  # of the pictures, made for a screen of 3840x2160
const WIDE := Rect2(-320 * SCALE * 1.5, 0, 3840 * SCALE, 480)  # what a picture for 16:9 shows
const SIDE := 672 * SCALE  # and how much more there is on each side
const TREASURE := Rect2(0, 0, 640, 480)
const TREASURE_SIDE := 1152 * SCALE
const KEEP := 30.0  # seconds that a picture stays after it was last needed
const CHART := 3.0  # and that the chart of a voyage is needed after a moment at sea was loaded
## The page of the library, and the file of its picture.
const PICTURES := {"letter": "letter", "shipslg": "log", "startscr": "start", "map0": "sea", "map1": "sea_plain", "voyage": "voyage"}
## Icons that lead to a page: while one is on the screen, the picture is read already.
const NEAR := {"shipslg": "log", "letter": "letter"}
const BOATSWAIN := "per5010"  # on the own ship's deck, where voyages begin
const ARCHIVES: Array[String] = ["GBKG.RES", "BOXES.RES", "MAP.RES", "CITIES0.RES"]
## The original's files the library needs: name for the library, archive, file, and for pages their colours.
const PAGES: Array[Array] = [
	["startscr", 1, "startscr.bkg", "startscr.pal"], ["letter", 0, "letter.bkg", "globmenu.pal"], ["shipslg", 0, "shipslg.bkg", "globmenu.pal"],
	["map0", 2, "map0.bkg", "map.pal"], ["map1", 2, "map1.bkg", "map.pal"],
]
const SPRITES: Array[Array] = [
	["town0", 3, "neutral.spr"], ["town1", 3, "pirates.spr"], ["town2", 3, "england.spr"], ["town3", 3, "spain.spr"], ["town4", 3, "dutch.spr"], ["town5", 3, "france.spr"], ["town6", 3, "hero.spr"],
	["ship", 2, "ship.spr"], ["sign0", 2, "user0.spr"], ["sign1", 2, "user1.spr"], ["sign2", 2, "user2.spr"], ["sign3", 2, "user3.spr"], ["sign4", 2, "user4.spr"], ["sign5", 2, "user5.spr"],
	["sign6", 2, "lose.spr"], ["sign7", 2, "win.spr"], ["exitbut0", 2, "exitbut0.spr"], ["exitbut1", 2, "exitbut1.spr"], ["mapbut0", 2, "mapbut0.spr"], ["mapbut1", 2, "mapbut1.spr"],
	["infobut0", 2, "infobut0.spr"], ["infobut1", 2, "infobut1.spr"], ["scup", 2, "scup.spr"], ["scdown", 2, "scdown.spr"],
]
## The frame around the map with names: its line is so far from the edges of the window, and the numbers of the degrees stand outside it. The lines of the degrees are in the picture;
## art/sea_map.py prints where they meet the frame: for each longitude above and below, for each latitude the numbers for x, x * x ... from 320 on.
const EDGE := Vector2(20, 26)
const LOW := 443.5
const WEST := {100: Vector2(-132.9, -172.7), 95: Vector2(-42.5, -74), 90: Vector2(48, 24), 85: Vector2(139, 121), 80: Vector2(228, 221), 75: Vector2(317, 317), 70: Vector2(408, 413), 65: Vector2(497, 515), 60: Vector2(586, 613), 55: Vector2(676.6, 710.8), 50: Vector2(767.6, 809.3), 45: Vector2(859, 908.4)}
const NORTH := {
	10: [358.8, 0.002325, -8.916e-05, -1.557e-08, -1.883e-11, 2.221e-14], 15: [256.1, 0.004516, -0.0001077, -3.351e-08, 2.27e-11, 6.035e-14],
	20: [152.9, 0.001277, -0.000115, 5.869e-09, 3.966e-11, -3.053e-14], 25: [48.86, 0.005446, -8.033e-05, -3.825e-08, -6.738e-11, 6.379e-14],
}
const NAMES_FROM := 5.0  # the names on the map reach from here ...
const NAMES_TO := 626.0
const BOX := Rect2(497.5, 427, 135.5, 44.5)  # the wooden box with the three buttons, which is in the picture
const LINE := Color("2a241cbf")
const NUMBER := Color("15110deb")
const BUTTONS: Array[String] = ["exit", "map", "info"]
const WAY := Color("c4141c")
const WAY_EDGE := Color("fff6e68c")
const FLAGS := "signs"  # the first seven, in the order of the countries
const FLAG := Vector2(144, 168)
const FLAG_SCALE := 1.25 / 8
const FLAG_AT := Vector2(-0.7, -3)  # its pole is a pixel from the corner of the frame
const DATE := Color("ffe9c8")
const DATE_SHADOW := Color("2a1408")
const DATE_AT := Vector2(22, 29)  # in its box
const DATE_BOX := Vector2(225.5, 50)
const DATE_ROOM := 10.0  # around the box in date.webp, for its shadow
const DATE_FROM_CORNER := Vector2(1.5, 2)  # as far as in the original
const DATE_WIDTH := 184.0
const INK := Color("1c1c84")  # of the text on the scrolls

## What the library needs to find the papers.
static var _data: PackedByteArray
static var _prepared_for := ""  # the game folder
static var _task := -1
static var _first: Files  # the page that is needed first, until the game has begun

var page := ""  # of the library; also when it is not shown
var marks: Array[Dictionary] = []

var _game: Object
var _icons: NewIcons  # which writes on the scrolls
var _sky: NewSky  # whose light falls on the chart of a voyage
var _people: NewPeople
var _places: NewPlaces
var _given := false
var _last: PackedByteArray
var _way := PackedVector2Array()
var _text := ""
var _front: ImageTexture
var _seen := Rect2()  # the part of the window that is to be filled
var _textures := {}  # file -> texture, or null while it is read
var _reader := Files.new()
var _until := {}  # file -> when it may go
var _chart_till := 0.0
var _voyages := false  # whether the library leaves the original's chart out


func _init(game: Object) -> void:
	_game = game
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/papers.gdshader")
	material = made
	hide()
	prepare()
	_read_picture("start")
	_until["start"] = Time.get_ticks_msec() / 1000.0 + KEEP
	_first = null


## Reads the original's papers in the background, which takes about a second.
static func prepare() -> void:
	if _prepared_for == GameData.folder:
		return
	if _task != -1:
		WorkerThreadPool.wait_for_task_completion(_task)
	_prepared_for = GameData.folder
	_first = Files.new([FOLDER % "start"], true)
	# Files of its own, as these cannot be used from two threads.
	var archives: Array[ResArchive] = []
	for file in ARCHIVES:
		var shared := GameData.archive(file)
		archives.append(ResArchive.open(shared.path) if shared else null)
	var pages := PAGES.filter(func(one: Array) -> bool: return ResourceLoader.exists(FOLDER % PICTURES[one[0]]))
	for i in range(1, 19):  # the original shows 1 for 15 and 17 too
		if ResourceLoader.exists(FOLDER % _treasure("trmap%02d" % i)):
			pages.append(["trmap%02d" % i, 0, "trmap%02d.bkg" % i, "globmenu.pal"])
	_task = WorkerThreadPool.add_task(func() -> void: _data = description(archives, pages))


static func _path(file: String) -> String:
	return "res://data/map/%s.webp" % file if file == FLAGS else FOLDER % file


static func _treasure(name_of: String) -> String:
	return "treasure_" + name_of.trim_prefix("trmap")


## From the player's own files; the format is in native/papers.h. A page that they do not have is left out; empty if anything else is missing.
static func description(archives: Array[ResArchive], pages: Array) -> PackedByteArray:
	var files: Array[Dictionary] = []
	for archive in archives:
		if archive == null:
			return PackedByteArray()
		var names := {}
		for entry in archive.entries:
			names[entry.name.to_lower()] = entry
		files.append(names)
	var out := PackedByteArray()
	var add := func(name_of: String, data: PackedByteArray) -> void:
		var head := name_of.to_ascii_buffer()
		head.resize(16)
		head.encode_u32(12, data.size())
		out.append_array(head)
		out.append_array(data)
	for one: Array in SPRITES + pages:
		var archive := archives[one[1]]
		var names := files[one[1]]
		var data := archive.read(names[one[2]]) if names.has(one[2]) else PackedByteArray()
		if one.size() > 3:
			if data.size() < 4 + 640 * 480 or not names.has(one[3]):
				continue
			add.call(one[0], archive.read(names[one[3]]).slice(0, 768) + data.slice(4, 4 + 640 * 480))
			continue
		var sprite := SpriteImage.decode(data) if data else null
		if sprite == null:
			return PackedByteArray()
		var size := PackedByteArray([sprite.width & 255, sprite.width >> 8, sprite.height & 255, sprite.height >> 8])
		add.call(one[0], size + sprite.pixels)
	return out


func _exit_tree() -> void:
	if is_queued_for_deletion() and is_instance_valid(_game):
		_game.set_papers(PackedByteArray())
		_game.set_voyages(false)


## The text on the scrolls is dark and without a shade.
func _tell_scrolls() -> void:
	if not is_instance_valid(_icons):
		return
	var scrolls: Array[Rect2] = []
	var ink := INK * self_modulate
	if is_instance_valid(_places) and _places.scroll.has_area():
		scrolls.append(_places.scroll)
		ink = INK * _places.scroll_light
	elif visible:
		for mark in marks:
			if mark.kind == Kind.SCROLL:
				scrolls.append(mark.part)
	if _icons.text.scrolls != scrolls or scrolls and _icons.text.ink != ink:
		_icons.text.scrolls = scrolls
		_icons.text.ink = ink
		_icons.queue_redraw()


## Takes what picture_paper() of the library returns.
func show_paper(data: PackedByteArray, sky: NewSky, icons: NewIcons, people: NewPeople, places: NewPlaces) -> void:
	_sky = sky
	_icons = icons
	_people = people
	_places = places
	if data == _last:
		_tell_scrolls()
		return
	_last = data
	page = ""
	marks.clear()
	if data.size() >= 28:
		_read(data)
	_update()


func _read(data: PackedByteArray) -> void:
	page = data.slice(0, 12).get_string_from_ascii()
	var n: Array[int] = []
	for i in 8:
		n.append(data.decode_u16(12 + 2 * i))
	self_modulate = Color(minf(n[2] / 256.0, 1), minf(n[3] / 256.0, 1), minf(n[4] / 256.0, 1))
	var at := 28
	for i in n[5]:
		marks.append({"kind": data.decode_s16(at), "what": data.decode_s16(at + 2), "part": Rect2(data.decode_s16(at + 4), data.decode_s16(at + 6), data.decode_s16(at + 8), data.decode_s16(at + 10))})
		at += 12
	_way.clear()
	for i in n[6]:
		_way.append(Vector2(data.decode_s16(at) + 0.5, data.decode_s16(at + 2) + 0.5) * Vector2(640.0 / n[0], 480.0 / n[1]))
		at += 4
	_text = ""
	for i in n[7]:
		_text += NewText._letter(data[at + i], 0)
	var front := Image.create_from_data(n[0], n[1], false, Image.FORMAT_L8, data.slice(at + n[7]))
	if _front and _front.get_size() == Vector2(n[0], n[1]):
		_front.update(front)
	else:
		_front = ImageTexture.create_from_image(front)
		(material as ShaderMaterial).set_shader_parameter("front", _front)


func _process(_delta: float) -> void:
	if not _given and _task != -1 and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	if not _given and _task == -1:
		_given = true
		if _data.is_empty() or not _game.set_papers(_data):
			push_error("The papers and maps could not be prepared.")
		Curtain.ask()
	if page == "voyage" and is_instance_valid(_sky) and _sky.visible:  # there the days go by, and in the original's colours they do not
		self_modulate = _sky.ship_light() * _sky.bright
		self_modulate.a = 1
	var to_here := get_global_transform().affine_inverse()
	var seen := Rect2(to_here * Vector2.ZERO, to_here.basis_xform(get_viewport_rect().size))
	seen.position.x -= _middle()
	if seen != _seen:
		_seen = seen
		_update()
	_look_after()


## The original's 640 are in the middle of a wide picture.
func _middle() -> float:
	return (size.x - 640) / 2


## The files for the page, as many as the window shows.
func _needed() -> Array[String]:
	var main := _treasure(page) if page.begins_with("trmap") else str(PICTURES.get(page, ""))
	return _files(main) if main else ([] as Array[String])


func _files(main: String) -> Array[String]:
	var files: Array[String] = [main]
	if main.begins_with("treasure"):
		if _seen.position.x < TREASURE.position.x - 0.5:
			files.append("board_sides")
		return files
	if main == "voyage":
		files.append("date")
	if main.begins_with("sea"):
		files.append_array(["sea_plain" if main == "sea" else "sea", "marks", FLAGS])  # one can change between the two at any time
	if main != "start" and _seen.position.x < WIDE.position.x - 0.5:
		for file: String in files.duplicate():
			if file not in ["marks", "date", FLAGS]:
				files.append(file + "_sides")
	return files


func _update() -> void:
	var ready_now := page != "" and _seen.has_area()
	for file in _needed():
		_read_picture(file)
		ready_now = ready_now and _textures[file] != null
	visible = ready_now
	clip_contents = page == "voyage"  # which is as wide as the sea behind it, and that is only so with "Wide sea battles"
	if ready_now:
		(material as ShaderMaterial).set_shader_parameter("middle", _middle())
		queue_redraw()
	_tell_scrolls()


func _read_picture(file: String) -> void:
	if not _textures.has(file):
		_textures[file] = null
		_reader.want([_path(file)], true)


## Whether the original's paper would be seen now, but not for long. See curtain.gd.
func waits() -> bool:
	return not visible and (page != "" or not _given)


## Whether the chart of a voyage is there. After a moment at sea was loaded: it may be one of a voyage, or one goes on in a moment.
func has_chart() -> bool:
	_chart_till = Time.get_ticks_msec() / 1000.0 + CHART
	return _voyages


## Whether a voyage may begin.
func leads_to_sea() -> bool:
	return page.begins_with("map") or is_instance_valid(_people) and _people.has(BOATSWAIN)


func _look_after() -> void:
	var now := Time.get_ticks_msec() / 1000.0
	var needed := _needed()
	if is_instance_valid(_icons):
		for icon: String in _icons.names():
			var near: String = NEAR.get(icon, "")
			if near:
				needed.append_array(_files(near))
	if is_instance_valid(_people) and _people.has(BOATSWAIN):
		needed.append_array(_files("sea"))  # he shows the map
	if NewBook.PAGES.has(str(_game.picture_film()).get_slice(" ", 0)):
		needed.append_array(_files("start"))  # these films end at the book
	# A voyage begins from the map or the deck, or goes on when a battle has faded out. The original's chart is only left out when there is ours.
	var chart := _files("voyage")
	if now < _chart_till or leads_to_sea() or is_instance_valid(_sky) and _sky.visible and (_sky.is_outside() or _sky.bright < 1):
		needed.append_array(chart)
	for file in needed:
		_until[file] = now + KEEP
		_read_picture(file)
	var here := chart.all(func(file: String) -> bool: return _textures.get(file) != null)
	if here != _voyages:
		_voyages = here
		_game.set_voyages(here)
		if here and now < _chart_till:
			Curtain.ask()
	for file: String in _textures.keys():
		if _textures[file] == null:
			if _reader.has(_path(file)):
				_textures[file] = _reader.take(_path(file))
				_reader.forget(_path(file))
				_update()
		elif _until.get(file, 0.0) < now or is_instance_valid(_sky) and _sky.visible and not _sky.is_outside() and not file in needed:
			_textures.erase(file)


func _draw() -> void:
	var from := Vector2(_middle(), 0)
	var main := _treasure(page) if page.begins_with("trmap") else str(PICTURES.get(page, ""))
	if main.begins_with("treasure"):
		draw_texture_rect(_textures[main], Rect2(TREASURE.position + from, TREASURE.size), false)
		_draw_sides("board_sides", TREASURE, TREASURE_SIDE, from)
		return
	draw_texture_rect(_textures[main], Rect2(WIDE.position + from, WIDE.size), false)
	_draw_sides(main + "_sides", WIDE, SIDE, from)
	if main == "voyage":
		_draw_voyage(from)
	elif main.begins_with("sea"):
		if main == "sea":
			_draw_frame(from)
		_draw_marks(from)


## A picture of its own has the right side of the page and then the left one. Without it there may still be a line of the window to fill, as the original's picture lies at whole numbers.
func _draw_sides(file: String, middle: Rect2, wide: float, from: Vector2) -> void:
	if not _textures.get(file):
		var main: Texture2D = _textures[file.replace("board_sides", _treasure(page)).trim_suffix("_sides")]
		draw_texture_rect_region(main, Rect2(Vector2(middle.end.x, 0) + from, Vector2(1, 480)), Rect2(main.get_width() - 1, 0, 1, 2160))
		draw_texture_rect_region(main, Rect2(Vector2(middle.position.x - 1, 0) + from, Vector2(1, 480)), Rect2(0, 0, 1, 2160))
	else:
		var part := Vector2(wide / SCALE, 2160)
		draw_texture_rect_region(_textures[file], Rect2(Vector2(middle.end.x, 0) + from, Vector2(wide, 480)), Rect2(Vector2.ZERO, part))
		draw_texture_rect_region(_textures[file], Rect2(Vector2(middle.position.x - wide, 0) + from, Vector2(wide, 480)), Rect2(Vector2(part.x, 0), part))


## A part of marks.webp, in its pixels, with its upper left corner at a place.
func _put(part: Rect2, at: Vector2, colour := Color.WHITE) -> void:
	draw_texture_rect_region(_textures["marks"], Rect2(at, part.size * SCALE), part, colour)


func _number(degrees: int, at: Vector2) -> void:
	var i := degrees / 5 - 1
	_put(Rect2(i % 10 * 64, 280 + i / 10 * 48, 64, 48), at - Vector2(32, 24) * SCALE, NUMBER)


func _draw_frame(from: Vector2) -> void:
	var left := maxf(_seen.position.x, WIDE.position.x - SIDE) + EDGE.x
	var right := minf(_seen.end.x, WIDE.end.x + SIDE) - EDGE.x
	# Outside the frame there are no lines, so it shows the map without them; but not where a name goes over the edge.
	for side: Array in [[left - EDGE.x, left, left < NAMES_FROM], [right, right + EDGE.x, right > NAMES_TO]]:
		if side[2]:
			_draw_plain(Rect2(side[0], EDGE.y - 1, EDGE.x, LOW - EDGE.y + 2), from)
		else:
			for north: int in NORTH:
				_draw_plain(Rect2(side[0], _north(north, side[0] + EDGE.x / 2) - 3, EDGE.x, 6), from)
	for x: float in [left, right]:
		_line(Vector2(x, EDGE.y), Vector2(x, BOX.position.y if x > BOX.position.x and x < BOX.end.x else LOW), from)
	_line(Vector2(left, EDGE.y), Vector2(right, EDGE.y), from)
	_line(Vector2(left, LOW), Vector2(minf(right, BOX.position.x), LOW), from)
	if right > BOX.end.x:
		_line(Vector2(BOX.end.x, LOW), Vector2(right, LOW), from)
	for west: int in WEST:
		var at: Vector2 = WEST[west]
		if at.x > left + 7 and at.x < right - 7:
			_number(west, Vector2(at.x, EDGE.y - 9) + from)
		if at.y > left + 7 and at.y < right - 7 and (at.y < BOX.position.x - 7 or at.y > BOX.end.x + 7):
			_number(west, Vector2(at.y, LOW + 10) + from)
	for north: int in NORTH:
		for x: float in [left - 10, right + 10]:
			_number(north, Vector2(x, _north(north, x)) + from)


static func _north(degrees: int, x: float) -> float:
	var y := 0.0
	var power := 1.0
	for n: float in NORTH[degrees]:
		y += n * power
		power *= x - 320
	return y


func _line(a: Vector2, b: Vector2, from: Vector2) -> void:
	draw_line(a + from, b + from, LINE, 0.5, true)


## A part of the map without names.
func _draw_plain(part: Rect2, from: Vector2) -> void:
	var middle := part.intersection(WIDE)
	if middle.has_area():
		draw_texture_rect_region(_textures["sea_plain"], Rect2(middle.position + from, middle.size), Rect2((middle.position - WIDE.position) / SCALE, middle.size / SCALE))
	if _textures.get("sea_plain_sides"):
		for side: Vector2 in [Vector2(WIDE.end.x, 0), Vector2(WIDE.position.x - SIDE, SIDE)]:  # where it is, and where in its picture
			var there := part.intersection(Rect2(side.x, 0, SIDE, 480))
			if there.has_area():
				draw_texture_rect_region(_textures["sea_plain_sides"], Rect2(there.position + from, there.size), Rect2((there.position - Vector2(side.x - side.y, 0)) / SCALE, there.size / SCALE))


func _draw_marks(from: Vector2) -> void:
	var has_picture := false
	for mark in marks:
		var at: Vector2 = mark.part.position + from
		var what: int = mark.what
		match mark.kind:
			Kind.TOWN:
				_put(Rect2(72 * what, 0, 72, 72), at + Vector2(0.5, 0.5) - Vector2(36, 36) * SCALE)
			Kind.SHIP:
				_put(Rect2(504, 0, 160, 160), at + Vector2(0.5, 0.5) - Vector2(80, 86) * SCALE)
			Kind.SIGN when what < 6:
				_put(Rect2(88 * what, 160, 88, 120), at + Vector2(1.5, 0) - Vector2(21, 102) * SCALE)
			Kind.SIGN:
				_put(Rect2(88 * what, 160, 88, 88), at - Vector2(44, 44) * SCALE)
			Kind.BUTTON:
				draw_texture_rect(NewIcons.picture(BUTTONS[what & 3], what >> 2), Rect2(at - Vector2(0.5, 0.5), Vector2(26, 26)), false)
			Kind.SCROLL:
				draw_scroll(self, _textures["marks"], at, mark.part.size.y)
			Kind.FRAME:
				_draw_shadow(Rect2(at, NewFrames.SIZE))
				var number := what & 255
				has_picture = NewFrames.draw(self, at, NewFrames.SHIPS[clampi(number - 101, 0, NewFrames.SHIPS.size() - 1)] if number >= 100 else "city%02d" % number, false)  # until it is read, the original's
				if has_picture and number < 100:  # its flag hangs on the frame, the same as on the map of a battle
					draw_texture_rect_region(_textures[FLAGS], Rect2(at + FLAG_AT, FLAG * FLAG_SCALE), Rect2(Vector2((what >> 8) * (FLAG.x + 2), 0), FLAG))
	(material as ShaderMaterial).set_shader_parameter("framed", has_picture)


## Soft, a little below and to the right as in the original.
func _draw_shadow(part: Rect2) -> void:
	for i in 5:
		draw_rect(Rect2(part.position + Vector2(3, 3), part.size).grow(2 - i * 0.7), Color(0, 0, 0, 0.09))


## The rolled sheet for the text about a place, also for its name in a town. The upper and the lower part of its picture keep their size.
static func draw_scroll(on: CanvasItem, marks_: Texture2D, at: Vector2, high: float) -> void:
	var corner := at - Vector2(4.5, 4.5)
	var middle := high - 40.5
	for part: Array in [[0.0, 22.0, 0.0, 22.0], [22.0, middle, maxf(22, 86 - middle), minf(64, middle)], [22 + middle, 32.0, 86.0, 32.0]]:  # where it goes and how high, and from where
		on.draw_texture_rect_region(marks_, Rect2(corner.x, corner.y + part[0], 1021 * SCALE, part[1]), Rect2(0, 376 + part[2] / SCALE, 1021, part[3] / SCALE))


func _draw_voyage(from: Vector2) -> void:
	if _way.size() > 1:
		# The original's goes from pixel to pixel.
		var way := PackedVector2Array()
		for i in _way.size():
			var sum := Vector2.ZERO
			var reach := mini(4, mini(i, _way.size() - 1 - i))
			for j in range(i - reach, i + reach + 1):
				sum += _way[j]
			way.append(sum / (2 * reach + 1) + from)
		draw_polyline(way, WAY_EDGE, 20 * SCALE, true)
		draw_polyline(way, WAY, 12 * SCALE, true)
		draw_circle(way[-1], 13 * SCALE, WAY, true, -1, true)
	var font := Style.font()
	var high := 19
	while high > 10 and font.get_string_size(_text, HORIZONTAL_ALIGNMENT_LEFT, -1, high).x > DATE_WIDTH:
		high -= 1
	# In the lower right corner of what one sees, however wide that is.
	var corner := Vector2(minf(_seen.end.x + from.x, size.x), 480) - DATE_FROM_CORNER - DATE_BOX
	draw_texture_rect(_textures["date"], Rect2(corner - Vector2.ONE * DATE_ROOM, DATE_BOX + 2 * Vector2.ONE * DATE_ROOM), false)
	draw_string(font, corner + DATE_AT + Vector2(0.6, 0.44), _text, HORIZONTAL_ALIGNMENT_LEFT, -1, high, DATE_SHADOW)
	draw_string(font, corner + DATE_AT, _text, HORIZONTAL_ALIGNMENT_LEFT, -1, high, DATE)
