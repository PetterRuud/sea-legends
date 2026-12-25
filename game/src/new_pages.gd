class_name NewPages
extends Control
## The wooden pages and boxes of the menus in new pictures. The library finds a page and its parts in the original's picture (native/pages.h) and says what lies in
## front of it; here is drawn, from back to front: the board (menu_page.gdshader), framed pictures, the table of relations and small flags, boxes, sunk fields, scroll
## bars and buttons (menu_wood.gdshader), their words, the glints on the chain, and what is left of the original's own pixels (menu_rest.gdshader). Icons, text and
## people lie over all this. What the library does not know stays the original's as a whole. Lies over the picture, with the same coordinates.
## The colours of the wood and all pictures are made by art/menu_wood.py.

const FOLDER := "res://data/menu/"
static var KEPT := Home.painted("panels")  # for those that are painted
const ARCHIVES: Array[String] = ["GBKG.RES", "BOXES.RES", "BATTLE.RES"]
const LARGE := 1200  # a window higher than this gets the boards in full size, 3840x2160
enum Part { PAGE, RIM, PIECE, PANEL, BOX, MARK }  # as in native/pages.h
enum Mark { OK, NO, CANCEL, PAY_ALL, NEXT_SHIP, LEFT, RIGHT, UP = 8, DOWN, STAR, FLAG, ARROW_UP, ARROW_DOWN, TABLE, SCALE, TOWN }
enum Wood { BOX, BUTTON, FIELD, WAY, KNOB, SHADOW, TABLE }  # as in menu_wood.gdshader
const PIECES := [["leframa", 0, 89], ["rigrama", 320, 89], ["pearls1", 317, 15], ["infobkg", 5, 45], ["infobkg1", 428, 45]]
const RIMS := [["selecw00", 0], ["selecw01", 0], ["selecw10", 321], ["selecw11", 321]]
## The pictures of the two halves, and what is drawn for them; "" for bare wood, "*" for the original's own.
const PANELS := [
	["stdbkg", ""], ["fleet", "pale_fleet"], ["shopbkg", "pale_shop"], ["verfbkg", "pale_yard"], ["orugbkg", "pale_arms"], ["crew", "*"], ["boatsw", "*"], ["sea", "*"],
]
const SEA := 7  # the only one without a line under its head
const PANEL_SIZE := Vector2i(305, 377)
const LIGHT_WOOD := 3  # from this box on
const FLAGS: Array[String] = ["hero", "eng", "sp", "du", "fr", "pir"]
## In English, German and French. On the CD they are all pictures, and only in English.
const WORDS := {
	Mark.OK: ["Ok", "Ok", "Ok"], Mark.NO: ["No", "Nein", "Non"], Mark.CANCEL: ["Cancel", "Abbrechen", "Annuler"],
	Mark.PAY_ALL: ["Pay all", "Alles zahlen", "Tout payer"], Mark.NEXT_SHIP: ["Next|ship", "Nächstes|Schiff", "Navire|suivant"],
}
const LETTERS := 12.2  # their size
const LETTER_LIGHT := Color8(255, 234, 222)
const LETTER_DARK := Color(70 / 255.0, 42 / 255.0, 18 / 255.0, 0.85)
const LETTER := Color8(12, 12, 12)
## Which part of the board the boxes are cut from, so that they do not look alike.
const CUT: Array[Vector2] = [Vector2(40, 190), Vector2(210, 60), Vector2(290, 230), Vector2(40, 20), Vector2(110, 160)]
const LIGHT := Color(1.0, 1.16, 0.80)  # what makes the light wood of the church from ours
const LIGHT_FIELD := Color8(208, 145, 90)
const ARROW := 16.0  # pixels of arrows.webp for one of the original's
## Of the stars that run over the chain: how long the rays are and how far they are turned.
const STARS: Array[Vector2] = [Vector2(1.8, 0), Vector2(2.8, 0), Vector2(4.6, 22), Vector2(5.8, 45), Vector2(6.2, 67), Vector2(6.0, 90), Vector2(3.8, 90)]


class Layer:
	extends Control
	## Whatever new_pages.gd wants to draw between its pieces of wood.
	var paint: Callable

	func _init(what: Callable) -> void:
		paint = what
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		paint.call(self)


class Piece:
	extends Control
	## A box, a button and so on, or the shadow of a box. It is moved about with the parameters of the shader.
	var _rect := Rect2()

	func _init(shared: ShaderMaterial) -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		material = shared

	func set_to(kind: Wood, part: Rect2, from: Vector2, tone := Color.WHITE, pressed := false, off := false) -> void:
		show()
		var values := {"part": Vector4(part.position.x, part.position.y, part.size.x, part.size.y), "kind": kind, "from": from, "tone": Vector4(tone.r, tone.g, tone.b, tone.a), "pressed": pressed, "off": off}
		for key: String in values:
			set_instance_shader_parameter(key, values[key])
		_rect = part.grow(9 if kind == Wood.SHADOW else 0)
		queue_redraw()

	func _draw() -> void:
		draw_rect(_rect, Color.WHITE)


static var _description: PackedByteArray  # what the library has to look for
static var _described_for := ""  # the game folder

var _game: Object
var _painter: Painter
var _made := {}  # pictures by name
var _read_now := {}  # those that the other thread is reading
var _task := -1
var _large := false
var _ready_to_show := false
var _last := PackedByteArray()
var _picture: Texture2D
var _page := -1
var _tint := Color.WHITE
var _language := 0  # of the game: a snapshot keeps the one it was made in
var _boxes: Array[Dictionary] = []  # id, part
var _marks: Array[Dictionary] = []  # id, state, part, inside; colours: of the table and its scale
var _ways: Array[Dictionary] = []  # part, from, to, upright, box
var _used := 0  # of the pieces of wood
var _pale := {}  # panel: texture
var _jobs: Array[Painter.Job] = []
var _painted := {}  # panel: the task that turns its painted picture into a pale one, and an array for that
var _wood := Control.new()  # everything new, as dark as the game makes it when it fades
var _board := Layer.new(_draw_board)
var _low := Layer.new(_draw_marks.bind(true))
var _pieces := Control.new()
var _top := Layer.new(_draw_marks.bind(false))
var _glints := Layer.new(_draw_glints)
var _rest := Layer.new(_draw_rest)
var _front_image := Image.create_empty(640, 480, false, Image.FORMAT_R8)
var _front := ImageTexture.create_from_image(_front_image)
var _page_material := ShaderMaterial.new()
var _wood_material := ShaderMaterial.new()
var _rest_material := ShaderMaterial.new()
var _glow := GradientTexture2D.new()
var _font: Font = Style.font()
var _capital := NewText._capital_of(Style.font())


## `painter` may be null; then the pale pictures of the original stay as coarse as they are.
func _init(game: Object, painter: Painter) -> void:
	_game = game
	_painter = painter
	NewFrames.painter = painter
	hide()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_page_material.shader = load("res://shaders/menu_page.gdshader")
	_wood_material.shader = load("res://shaders/menu_wood.gdshader")
	_rest_material.shader = load("res://shaders/menu_rest.gdshader")
	_rest_material.set_shader_parameter("front", _front)
	_board.material = _page_material
	_rest.material = _rest_material
	_rest.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_glow.fill = GradientTexture2D.FILL_RADIAL
	_glow.fill_from = Vector2(0.5, 0.5)
	_glow.fill_to = Vector2(1, 0.5)
	_glow.gradient = Gradient.new()
	_glow.gradient.colors = [Color.WHITE, Color(1, 1, 1, 0)]
	var adding := CanvasItemMaterial.new()
	adding.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_glints.material = adding
	for one: Control in [_wood, _pieces]:
		one.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_wood)
	for one: Control in [_board, _low, _pieces, _top, _glints]:
		_wood.add_child(one)
	add_child(_rest)


func _ready() -> void:
	get_window().size_changed.connect(_fit)
	_fit()


func _exit_tree() -> void:
	get_window().size_changed.disconnect(_fit)
	if _task != -1:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	for one: Array in _painted.values():
		WorkerThreadPool.wait_for_task_completion(one[0])
	for job in _jobs:
		job.cancelled = true
	NewFrames.forget()


## The boards are read again when the window becomes much larger or smaller. Until then the others do.
func _fit() -> void:
	_board.queue_redraw()
	if _task == -1 and (_made.is_empty() or _large != (get_window().size.y > LARGE)):
		_large = get_window().size.y > LARGE
		_task = WorkerThreadPool.add_task(_read.bind(_large, _made.is_empty(), GameData.folder, ARCHIVES.map(func(name_: String) -> String:
			var shared := GameData.archive(name_)
			return shared.path if shared else "")))


## In another thread, with files of its own.
func _read(large: bool, first: bool, folder: String, paths: Array) -> void:
	for name_: String in ["board", "town"]:
		var image := load(FOLDER + name_ + ".webp") as Image
		if not large:
			image.resize(image.get_width() / 2, image.get_height() / 2, Image.INTERPOLATE_BILINEAR)
		image.convert(Image.FORMAT_RGBA8)
		image.generate_mipmaps()
		_read_now[name_] = Files.upload(image)
	if not first:
		return
	for panel: Array in PANELS:
		if panel[1].length() > 1:
			_read_now[panel[0]] = _grey(load(FOLDER + panel[1] + ".webp") as Image)
	_read_now.tile = _grey(load(FOLDER + "pale_tile.webp") as Image)
	var archives := paths.map(func(path: String) -> ResArchive: return ResArchive.open(path) if path else null)
	if archives.has(null):
		return
	if _described_for != folder:
		_description = description(archives[0], archives[1], archives[2])
		_described_for = folder
	for panel: Array in PANELS:
		if panel[1] == "*":
			var own := _own_pale(archives[0], panel[0])
			var file := Kept.file_of(KEPT, 1, panel[0], own.get_data())
			var painted := Kept.read(file, own.get_size() * Painter.SCALE)
			_read_now["own_" + panel[0]] = [own, file, _as_pale(painted) if painted else null]
	_read_now.arrows = load(FOLDER + "arrows.webp")


static func _grey(image: Image) -> Texture2D:
	image.convert(Image.FORMAT_L8)
	image.generate_mipmaps()
	return Files.upload(image)


func _process(_delta: float) -> void:
	if _task != -1 and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		_made.merge(_read_now, true)
		_read_now.clear()
		if _description.is_empty() or not _made.has("arrows"):
			return
		_page_material.set_shader_parameter("tile", _made.tile)
		_wood_material.set_shader_parameter("board", _made.town)
		_page_material.set_shader_parameter("board", _made.town if _page else _made.board)
		if not _ready_to_show:
			_ready_to_show = true
			for i in PANELS.size():
				if PANELS[i][1] == "*":
					var own: Array = _made["own_" + PANELS[i][0]]
					if own[2]:
						_pale[i] = own[2]
					else:
						_paint_pale(i, own[0], own[1])
				elif PANELS[i][1]:
					_pale[i] = _made[PANELS[i][0]]
			if not _game.set_pages(_description):
				push_error("The library does not know these pages")
			Curtain.ask()
		_fit()
	for panel: int in _painted.keys():
		if WorkerThreadPool.is_task_completed(_painted[panel][0]):
			WorkerThreadPool.wait_for_task_completion(_painted[panel][0])
			_pale[panel] = _painted[panel][1][0]
			_painted.erase(panel)
			_last = PackedByteArray()  # so that it is shown
	if visible and _rest.visible and _picture != (get_parent() as TextureRect).texture:
		_picture = (get_parent() as TextureRect).texture
		_rest.queue_redraw()


# ---- what the library has to look for

## From the player's own files; the format is in native/pages.h. Empty if something is missing.
static func description(pages: ResArchive, boxes: ResArchive, battle: ResArchive) -> PackedByteArray:
	var from := {}
	for one in [["", pages], ["boxes/", boxes], ["battle/", battle]]:
		for entry: ResArchive.Entry in one[1].entries:
			if not from.has(one[0] + entry.name.to_lower()):
				from[one[0] + entry.name.to_lower()] = [one[1], entry]
	if not from.has("globmenu.pal"):
		return PackedByteArray()
	var missing: Array[String] = []
	var parts: Array[PackedByteArray] = [(from["globmenu.pal"][0] as ResArchive).read(from["globmenu.pal"][1]).slice(0, 768)]
	var read := func(name_: String) -> Array:  # width, height and pixels
		if not from.has(name_):
			return []
		var data: PackedByteArray = from[name_][0].read(from[name_][1])
		var sprite := SpriteImage.decode(data)
		return [sprite.width, sprite.height, sprite.pixels] if sprite else [data.decode_u16(0), data.decode_u16(2), data.slice(4, 4 + data.decode_u16(0) * data.decode_u16(2))]
	var add := func(kind: int, id: int, x: int, y: int, name_: String, optional := false) -> void:
		var one: Array = read.call(name_)
		if one.is_empty():
			if not optional:
				missing.append(name_)
			return
		parts.append(_numbers([kind, id, x, y, one[0], one[1]]))
		parts.append(one[2])
	add.call(Part.PAGE, 0, 0, 0, "globmenu.bkg")
	add.call(Part.PAGE, 1, 0, 0, "cityinf.bkg")
	var tile: Array = read.call("fontile.spr")
	if tile and tile[0] == 64 and tile[1] == 48:
		var whole := PackedByteArray()
		for y in 48:
			var row: PackedByteArray = tile[2].slice(y * 64, y * 64 + 64)
			for i in 10:
				whole.append_array(row)
		parts.append(_numbers([Part.PAGE, 2, 0, 0, 640, 480]))
		for i in 10:
			parts.append(whole)
	for i in RIMS.size():
		add.call(Part.RIM, i, RIMS[i][1], 91, RIMS[i][0] + ".spr")
	for piece: Array in PIECES:
		add.call(Part.PIECE, 0, piece[1], piece[2], piece[0] + ".spr")
	for i in PANELS.size():
		add.call(Part.PANEL, i, 8, 97, PANELS[i][0] + ".spr")
	for i in 5:
		add.call(Part.BOX, i, 0, 0, ["gchkbkg", "sndbkg", "savef", "boxes/slis", "boxes/selstr1"][i] + ".spr")
	# How many hundredths of the points of a mark have to be seen: words 95, as all buttons are alike.
	var words := [["okbut", "vokbut", "gokbut"], ["nobut", "vnobut", "gnobut"], ["canbut", "vcanbut"], ["payabut"], ["nexship"], ["leftbut"], ["rigbut"]]
	for id in words.size():
		for name_: String in words[id]:
			for state in 3:
				add.call(Part.MARK, id, state, 95, "%s%d.spr" % [name_, state], true)
				if state < 2:
					add.call(Part.MARK, id, state, 95, "boxes/%s%d.spr" % [name_, state], true)
	for state in 2:
		add.call(Part.MARK, Mark.UP, state, 95, "boxes/sbup%s.spr" % ["", "1"][state])
		add.call(Part.MARK, Mark.DOWN, state, 95, "boxes/sbdn%s.spr" % ["", "1"][state])
	for state in range(1, 8):
		add.call(Part.MARK, Mark.STAR, state, 100, "star%d.spr" % state)
	for i in FLAGS.size():  # only what is within the frame of the icon
		var icon: Array = read.call(FLAGS[i] + "flg0.ico")
		if icon.is_empty():
			missing.append(FLAGS[i])
			continue
		parts.append(_numbers([Part.MARK, Mark.FLAG, i, 90, icon[0] - 4, icon[1] - 4]))
		for y in range(2, icon[1] - 2):
			parts.append(icon[2].slice(y * icon[0] + 2, (y + 1) * icon[0] - 2))
	add.call(Part.MARK, Mark.ARROW_UP, 0, 90, "battle/arrup.cur")
	add.call(Part.MARK, Mark.ARROW_DOWN, 0, 90, "battle/arrdn.cur")
	add.call(Part.MARK, Mark.TABLE, 0, 30, "relcol.spr")
	add.call(Part.MARK, Mark.SCALE, 0, 30, "relcolc.spr")
	for i in 20:
		add.call(Part.MARK, Mark.TOWN, i, 70, "city%02d.spr" % i)
	if missing:
		push_warning("Not found for the new pages: ", missing)
		return PackedByteArray()
	var out := PackedByteArray()
	for one in parts:
		out.append_array(one)
	return out


static func _numbers(numbers: Array) -> PackedByteArray:
	var out := PackedByteArray()
	for n: int in numbers:
		out.append(n & 255)
		out.append(n >> 8)
	return out


# ---- pale pictures from the original

## Where a panel is darker than the bare one: brown on light, as something to paint. The one of the sea is on another piece of wood, whose grain is smoothed out.
static func _own_pale(archive: ResArchive, name_: String) -> Image:
	var found := {}
	for entry in archive.entries:
		if entry.name.to_lower() in ["globmenu.pal", "stdbkg.spr", name_ + ".spr"]:
			found[entry.name.to_lower()] = archive.read(entry)
	var bare := SpriteImage.decode(found["stdbkg.spr"])
	var one := SpriteImage.decode(found[name_ + ".spr"])
	var colours: PackedByteArray = found["globmenu.pal"]
	var bright := PackedFloat32Array()
	for c in 256:
		bright.append(maxf(0.01, colours[3 * c] * 0.3 + colours[3 * c + 1] * 0.59 + colours[3 * c + 2] * 0.11))
	var w := PANEL_SIZE.x
	var h := PANEL_SIZE.y
	var dark := PackedByteArray()
	dark.resize(w * h)
	for y in h:
		var a := mini(y, one.height - 1) * one.width
		var b := mini(y, bare.height - 1) * bare.width
		for x in w:
			dark[y * w + x] = clampi(int((1 - bright[one.pixels[a + mini(x, one.width - 1)]] / bright[bare.pixels[b + mini(x, bare.width - 1)]]) * 500 + 60), 0, 255)
	for y in range(28, 32):  # the line under the head
		for x in w:
			dark[y * w + x] = dark[(27 if y < 30 else 32) * w + x]
	var image := Image.create_from_data(w, h, false, Image.FORMAT_L8, dark)
	if name_ == PANELS[SEA][0]:
		image.resize(w / 5, h, Image.INTERPOLATE_TRILINEAR)
		image.resize(w, h, Image.INTERPOLATE_CUBIC)
	dark = image.get_data()
	var out := PackedByteArray()
	out.resize(w * h * 4)
	for i in w * h:
		var on := dark[i] > 88
		out[4 * i] = 120 if on else 226
		out[4 * i + 1] = 80 if on else 200
		out[4 * i + 2] = 50 if on else 170
		out[4 * i + 3] = 255
	return Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, out)


## 204 is once the stain, as in the other pale pictures.
static func _as_pale(image: Image) -> Texture2D:
	image.convert(Image.FORMAT_L8)
	var grey := image.get_data()
	for i in grey.size():
		grey[i] = clampi((206 - grey[i]) * 204 / 116, 0, 204)
	return _grey(Image.create_from_data(image.get_width(), image.get_height(), false, Image.FORMAT_L8, grey))


## The coarse one until the painted one is there. In the background, as soon as there is nothing else to paint.
func _paint_pale(panel: int, source: Image, file: String) -> void:
	_pale[panel] = _as_pale(source.duplicate())
	if not is_instance_valid(_painter):
		return
	var job := _painter.paint(source, -5)
	_jobs.append(job)
	job.finished.connect(func() -> void:
		_jobs.erase(job)
		var made: Array[Texture2D] = []
		_painted[panel] = [WorkerThreadPool.add_task(func() -> void:
			Kept.write(job.image, file)
			made.append(_as_pale(job.image))), made])


## Whether the original's page would be seen now, but not for long. See curtain.gd.
func waits() -> bool:
	return not _ready_to_show and _task != -1


# ---- the picture

## Takes what picture_page() of the library returns, and the picture it is from: RGBA, 640x480.
func show_page(data: PackedByteArray, pixels: PackedByteArray) -> void:
	if data == _last:
		return
	_last = data
	visible = not data.is_empty() and _ready_to_show
	if not visible:
		return
	var n := _numbers_at(data, 0, 12)
	_page = n[0]
	_tint = Color(n[5] / 256.0, n[6] / 256.0, n[7] / 256.0)
	_wood.modulate = _tint
	_language = clampi(n[11], 0, 2)
	var at := 24
	_boxes.clear()
	for i in n[8]:
		var q := _numbers_at(data, at, 5)
		at += 10
		_boxes.append({"id": q[0], "part": Rect2(q[1], q[2], q[3], q[4])})
	_marks.clear()
	for i in n[9]:
		var q := _numbers_at(data, at, 6)
		at += 12
		var part := Rect2(q[2], q[3], q[4], q[5])
		_marks.append({"id": q[0], "state": q[1], "part": part, "inside": _box_at(part.get_center()) >= 0})
	_marks.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.part.get_area() > b.part.get_area())  # flags lie on the table and on the picture of a town
	_ways.clear()
	for i in n[10]:
		var q := _numbers_at(data, at, 7)
		at += 14
		var part := Rect2(q[0], q[1], q[2], q[3])
		_ways.append({"part": part, "from": q[4], "to": q[5], "upright": q[6] == 1, "box": _box_at(part.get_center())})
	_front_image.set_data(640, 480, false, Image.FORMAT_R8, data.slice(at))
	_front.update(_front_image)
	_read_colours(pixels)
	_set_page(n)
	_set_pieces()
	_picture = (get_parent() as TextureRect).texture
	for one: Layer in [_board, _low, _top, _glints, _rest]:
		one.queue_redraw()


static func _numbers_at(data: PackedByteArray, at: int, count: int) -> Array[int]:
	var out: Array[int] = []
	for i in count:
		out.append(data.decode_s16(at + 2 * i))  # a star may begin outside of the picture
	return out


func _box_at(where: Vector2) -> int:
	for i in range(_boxes.size() - 1, -1, -1):
		if _boxes[i].part.has_point(where):
			return i
	return -1


func _set_page(n: Array[int]) -> void:
	_board.visible = _page >= 0
	_rest_material.set_shader_parameter("page", _page >= 0)
	var parts := PackedVector4Array()
	for i in 4:
		var part: Rect2 = _boxes[i].part if i < _boxes.size() else Rect2()
		parts.append(Vector4(part.position.x, part.position.y, part.size.x, part.size.y))
	_rest_material.set_shader_parameter("boxes", parts)
	if _page < 0:
		return
	_page_material.set_shader_parameter("board", _made.town if _page else _made.board)
	_page_material.set_shader_parameter("tiled", _page == 2)
	_page_material.set_shader_parameter("chosen", Vector2(n[1], n[2]) if _page == 0 else Vector2.ZERO)
	_page_material.set_shader_parameter("bare", Vector2(int(n[3] == SEA), int(n[4] == SEA)) if _page == 0 else Vector2.ZERO)
	_page_material.set_shader_parameter("left_picture", _pale.get(n[3]) if _page == 0 else null)
	_page_material.set_shader_parameter("right_picture", _pale.get(n[4]) if _page == 0 else null)


func _set_pieces() -> void:
	_used = 0
	for i in _boxes.size():
		var box := _boxes[i]
		var tone := LIGHT if box.id >= LIGHT_WOOD else Color.WHITE
		var from: Vector2 = CUT[box.id] - box.part.position
		_add(Wood.SHADOW, box.part, from)
		_add(Wood.BOX, box.part, from, tone)
		for way in _ways:
			if way.box != i:
				continue
			var part: Rect2 = way.part
			var knob: bool = way.to > way.from
			if box.id >= LIGHT_WOOD and not way.upright:
				_add(Wood.FIELD, part, from, Color(LIGHT_FIELD, 0))
			else:
				_add(Wood.WAY if knob or way.upright else Wood.FIELD, part, from, tone)
			if knob:
				_add(Wood.KNOB, Rect2(part.position.x, way.from, part.size.x, way.to - way.from) if way.upright else Rect2(way.from, part.position.y, way.to - way.from, part.size.y), from, tone)
		for mark in _marks:
			if (mark.id < Mark.LEFT or mark.id in [Mark.UP, Mark.DOWN]) and _box_at(mark.part.get_center()) == i:
				_add(Wood.BUTTON, mark.part, from, tone, mark.state == 1, mark.state == 2)
	for mark in _marks:
		if not mark.inside and mark.id < Mark.LEFT:
			_add(Wood.BUTTON, mark.part, Vector2.ZERO, Color.WHITE, mark.state == 1, mark.state == 2)
		elif mark.id == Mark.TABLE or mark.id == Mark.SCALE:
			_add_table(mark)
	for i in range(_used, _pieces.get_child_count()):
		(_pieces.get_child(i) as Piece).hide()


func _add(kind: Wood, part: Rect2, from: Vector2, tone := Color.WHITE, pressed := false, off := false) -> void:
	if _used == _pieces.get_child_count():
		_pieces.add_child(Piece.new(_wood_material))
	(_pieces.get_child(_used) as Piece).set_to(kind, part, from, tone, pressed, off)
	_used += 1


# The table of relations: a flag at the head of each column and row, and a colour for each pair of them. Beside it the scale of the colours.

const TABLE_FROM := Vector2(8, 7)
const FIELD := 27  # from one field of the table to the next
const STEP := 8  # of the scale, which has 20

## The coloured fields of the table, or the steps of the scale.
func _table_parts(mark: Dictionary) -> Array[Rect2]:
	var out: Array[Rect2] = []
	var from: Vector2 = mark.part.position + TABLE_FROM
	for i in (20 if mark.id == Mark.SCALE else 25):
		out.append(Rect2(from + Vector2(0, i * STEP), Vector2(24, STEP)) if mark.id == Mark.SCALE else Rect2(from + Vector2.ONE * FIELD + Vector2(i % 5, i / 5) * FIELD, Vector2(25, 25)))
	return out


func _read_colours(pixels: PackedByteArray) -> void:
	for mark in _marks:
		if mark.id == Mark.TABLE or mark.id == Mark.SCALE:
			mark.colours = _table_parts(mark).map(func(part: Rect2) -> Color:
				var i := (int(part.get_center().y) * 640 + int(part.get_center().x)) * 4
				return Color(pixels[i] / 255.0 / maxf(_tint.r, 0.01), pixels[i + 1] / 255.0 / maxf(_tint.g, 0.01), pixels[i + 2] / 255.0 / maxf(_tint.b, 0.01)) if i + 2 < pixels.size() else Color.BLACK)


func _add_table(mark: Dictionary) -> void:
	_add(Wood.TABLE, mark.part, Vector2.ZERO)
	var from: Vector2 = mark.part.position + TABLE_FROM
	if mark.id == Mark.SCALE:
		_add(Wood.FIELD, Rect2(from, Vector2(24, 20 * STEP)).grow(0.8), Vector2.ZERO)
		return
	for i in 11:  # the heads
		_add(Wood.FIELD, Rect2(from + (Vector2(i, 0) if i < 6 else Vector2(0, i - 5)) * FIELD, Vector2(25, 25)), Vector2.ZERO)
	var parts := _table_parts(mark)
	for i in parts.size():
		_add(Wood.FIELD, parts[i], Vector2.ZERO, Color(mark.colours[i], 0))


func _draw_scale(on: Layer, mark: Dictionary) -> void:
	var parts := _table_parts(mark)
	for i in parts.size():
		on.draw_rect(parts[i], mark.colours[i])


func _draw_board(on: Layer) -> void:
	# The wood goes on to the end of the window.
	var beside := maxf(0, (get_viewport_rect().size.x / maxf(get_global_transform().get_scale().x, 0.01) - 640) / 2) + 1
	on.draw_rect(Rect2(-beside, 0, 640 + 2 * beside, 480), Color.WHITE)


func _draw_rest(on: Layer) -> void:
	if _picture:
		on.draw_texture_rect(_picture, Rect2(0, 0, 640, 480), false)


## `low`: only what may lie below a box.
func _draw_marks(on: Layer, low: bool) -> void:
	for mark in _marks:
		if low != (mark.id == Mark.TOWN and not mark.inside):
			continue
		var part: Rect2 = mark.part
		match mark.id:
			Mark.LEFT, Mark.RIGHT:
				_cell(on, NewIcons.NAMES.size() * 2 + NewIcons.BUTTONS.find("left" if mark.id == Mark.LEFT else "rig") * 3 + mark.state, Rect2(part.position, Vector2(25, 25)), 0)
			Mark.UP, Mark.DOWN:
				_arrow(on, 32 if mark.id == Mark.UP else 48, Rect2(part.position + Vector2.ONE * int(mark.state == 1), part.size), Vector2(17, 19))
			Mark.ARROW_UP, Mark.ARROW_DOWN:
				_arrow(on, 0 if mark.id == Mark.ARROW_UP else 16, part, Vector2(12, 22))
			Mark.FLAG:
				_cell(on, NewIcons.NAMES.find(FLAGS[mark.state] + "flg") * 2, part, 2)
			Mark.SCALE:
				_draw_scale(on, mark)
			Mark.TOWN:
				NewFrames.draw(on, part.position, "city%02d" % mark.state)
			_:
				if mark.id < Mark.LEFT:
					_word(on, mark)


## One of the pictures of the icons, without so many pixels at its edge.
func _cell(on: Layer, cell: int, part: Rect2, edge: int) -> void:
	if cell < NewIcons._textures.size():
		var unit := NewIcons.CELL / 25.0
		on.draw_texture_rect_region(NewIcons._textures[cell], part, Rect2(edge * unit, edge * unit, (25 - 2 * edge) * unit, (25 - 2 * edge) * unit))


func _arrow(on: Layer, from: float, part: Rect2, size_: Vector2) -> void:
	on.draw_texture_rect_region(_made.arrows, Rect2(part.position + ((part.size - size_) / 2).floor(), size_), Rect2(Vector2(from, 0) * ARROW, size_ * ARROW))


## When the pointer comes over one or leaves it.
func redraw_words() -> void:
	_top.queue_redraw()


func _word(on: Layer, mark: Dictionary) -> void:
	var lines: PackedStringArray = WORDS[mark.id][_language].split("|")
	var part: Rect2 = mark.part
	var middle := part.get_center() + Vector2.ONE * int(mark.state == 1)
	var high := LETTERS * (0.66 if lines.size() > 1 else 1.0)
	var size_ := ceili(high)
	var faint := 0.55 if mark.state == 2 else 1.0
	var lit := NewHover.at(part) if mark.state != 2 else 0.0
	for i in lines.size():
		var width := _font.get_string_size(lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 64).x / 64 * high
		var squeeze := minf(1, (part.size.x - (3 if lines.size() > 1 else 7)) / width)
		var at := Vector2(middle.x - width * squeeze / 2, middle.y + (i - (lines.size() - 1) / 2.0) * 8.6 + _capital * high / 2)
		for layer: Array in [[0.62, LETTER_LIGHT.lerp(NewHover.BEHIND, lit)], [-0.42, LETTER_DARK], [0.0, LETTER.lerp(NewHover.LETTERS, lit)]]:
			on.draw_set_transform(at + Vector2.ONE * layer[0] * high / LETTERS, 0, Vector2(squeeze, 1) * high / size_)
			on.draw_string(_font, Vector2.ZERO, lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, size_, Color(layer[1], layer[1].a * faint))
	on.draw_set_transform(Vector2.ZERO)


## The star that runs over the gold and the stones: a glint with four thin rays.
func _draw_glints(on: Layer) -> void:
	for mark in _marks:
		if mark.id != Mark.STAR:
			continue
		var star := STARS[clampi(mark.state, 1, 7) - 1]
		var middle: Vector2 = mark.part.get_center()
		for ray in 4:
			var along := Vector2.from_angle(deg_to_rad(star.y + 90 * ray))
			var across := along.orthogonal() * (0.35 + star.x * 0.06)
			for part in [[1.0, 1.0, 1.0], [0.55, 2.2, 0.35]]:  # length, width and strength: a thin one in a broad one
				on.draw_polygon([middle - across * part[1], middle + along * star.x * part[0], middle + across * part[1]], [Color(1, 0.93, 0.75, part[2]), Color(1, 0.85, 0.5, 0), Color(1, 0.93, 0.75, part[2])])
		on.draw_texture_rect(_glow, Rect2(middle, Vector2.ZERO).grow(star.x * 0.7), false, Color(1, 0.9, 0.65, 0.8))
