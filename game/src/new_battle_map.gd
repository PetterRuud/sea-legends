class_name NewBattleMap
extends Control
## With "New graphics", the map of a battle (F8): the ground of new_land.gd from above in the colours the original has for each height, ships, forts and houses, and the
## panel with the small map, on the whole of a wide window. The original goes on drawing its own underneath; the library reads from the game what is on it, and moves
## the mouse to where the original has the same thing (native/battle_map.h). Lies over everything else in the picture, with the same coordinates.

const FOLDER := "res://data/map/"
const FILES: Array[String] = ["things.webp", "things_way.webp", "grain.webp", "wood.webp", "frame.webp", "paper.webp", "signs.webp"]  # made by art/battle_map.py
## The numbers the library tells: View in native/battle_map.h, how many things there are, and EACH for one of them (Thing).
enum N {
	ON, LIGHT, LAND, X, Y, SCALE, HOME_X, HOME_Y, WEST, EAST, SOUTH, NORTH, WIND, MARK_X, MARK_Y, HOVER, CHOSEN, BLINK,
	SQUARE, LABEL = 22, MENU = 26, MENU_BY = 30, POINTER_X, POINTER_Y, POINTER_W, POINTER_H, FLAG, BUTTONS, COUNT = 42, ALL,
}
const EACH := 9
## The original's map is the square from 27 to 454. Its middle; the world is 800 places of 2048 across, each with four heights.
const MIDDLE := 240.0
const SQUARE := Rect2(27, 27, 427, 427)
const POINT := 512.0
const HALF := 819200.0
const SMALL := Rect2(492, 27, 120, 120)
const PANEL := 454  # what is right of here belongs to the panel
const SPEED := 13.0  # how fast the map moves to a new place
const SMALLEST := 20  # the scale that is too large for a square

## The colours for the original's heights, which go up to 255; the land begins at 40. Measured in its pictures. On the small map each height has one of these colours,
## and the strip beside it shows them all, each three pixels high: from where, and which.
const BANDS: Array[Array] = [
	[0, "1c596d"], [10, "286d89"], [21, "34819d"], [31, "3c8dae"], [41, "f6ba75"], [52, "eea148"], [65, "e68920"], [78, "de7500"], [94, "c66900"], [109, "ae5904"], [128, "995004"], [143, "4c8924"],
	[148, "407d1c"], [153, "347114"], [158, "2c650c"], [162, "245908"], [167, "1c4c04"], [171, "144000"], [172, "503c18"], [173, "61441c"], [174, "6d5024"], [177, "7d5d28"], [178, "8d652c"], [180, "9d6d34"],
	[182, "ae753c"], [184, "be8140"], [186, "ce8948"], [188, "d29159"], [191, "da9d6d"], [193, "e2ae81"], [195, "e6ba95"], [196, "eec6ae"], [199, "f6d6c2"], [201, "ffeade"], [204, "eaeaea"], [207, "dadada"],
	[210, "c6c6c6"], [213, "b2b2b2"], [216, "a1a1a1"],
]
const DEEP_STEPS := 5  # so often the strip has the first
## The large map has patterns of two colours in between. These are its mean colours.
const LARGE: Array[Array] = [
	[40, "f5b974"], [49, "f5b974"], [52, "f4b46b"], [56, "f3b266"], [61, "ed9f47"], [65, "e99434"], [91, "e99434"], [95, "df841d"], [98, "dd8018"], [110, "da7e16"], [114, "cd6f0a"], [128, "cb6e08"], [131, "bc6201"],
	[142, "b96102"], [144, "98650a"], [147, "92660c"], [149, "736b12"], [152, "706c12"], [154, "5c7015"], [157, "597015"], [159, "3d7718"], [162, "3b7718"], [164, "316b10"], [167, "306910"], [169, "285e0b"],
	[171, "215306"], [172, "274a08"], [174, "3a430e"], [176, "4c4415"], [178, "664a1f"], [180, "765525"], [183, "936730"], [185, "a47136"], [187, "b3793c"], [189, "c18246"], [191, "ca8a4e"], [193, "d4965f"],
	[195, "dba272"], [197, "e2b088"], [199, "e8bc9b"], [201, "eec8ac"], [203, "f3d6c3"], [205, "f0ddd2"], [207, "e6ded9"], [210, "dadada"], [216, "b2b2b2"],
]

## The cells of things.webp, in the order of art/battle_map.py, and how many pixels of the original a cell is wide at 100 percent, so that all are as large as there.
const BOAT := 0
const FORT := 1
const HOUSE := 4
const SPANS: Array[float] = [9, 27.8, 27.8, 27.8, 23, 22, 33, 30, 38]
const ROOM := 0.25  # around a cell, for the shadow and the lines
## How wide the dark edge is, in pixels of the original. There all have one of a whole pixel, which makes small things easy to see. The ships' pictures have a quarter of it themselves.
const EDGE := 0.42
const BOAT_EDGE := 1.0
const SHIP_EDGE := 0.6

## The ships are the original's own, of which it has three, seen from above and four times as large as it shows them: without guns, with some and with many. Which of
## them each kind of ship is, as 0x63620 has it. What one can click on are the very same pictures (0x64950).
const SHIPS: Array[String] = ["ship1-00.spr", "ship2-00.spr", "ship3-00.spr"]
const SHIP_OF: Array[int] = [2, 1, 0, 0, 0, 1, 2, 1, 2, 1]
const SHIP_CELL := 128
const SHIP_SPAN := 32.0

## In signs.webp, in its pixels: 6 for one of the original's.
const FINE := 6.0
const FLAG := Vector2(144, 168)  # each two further than the one before
const FOOT := Vector2(18, 156)  # of its pole
const OURS := 6
const BUTTON_AT := Vector2(0, 172)
const ARROW := Rect2(448, 172, 264, 264)
## How large the original's arrow is in each of its directions, from north to east.
const ARROW_ROOM: Array[Vector2] = [Vector2(17, 40), Vector2(23, 40), Vector2(34, 33), Vector2(40, 23), Vector2(40, 17), Vector2(40, 23), Vector2(34, 33), Vector2(23, 40)]

## In frame.webp, in pixels of the original.
const RUN := 72.0
const WIDE := 12.0
const ALONG: Array[Vector2] = [Vector2(0, 0), Vector2(80, 0)]  # the plain one, and that with the blue stone
const DOWN: Array[Vector2] = [Vector2(0, 80), Vector2(20, 80)]
const CORNER := Rect2(40, 20, 20, 20)
const STONE := Rect2(70, 20, 60, 30)  # the one below is 40 further down
const CHAIN_AT := 477.0

const PAPER := Vector3(19, 12, 14)  # the nine pieces of paper.webp: how wide the columns are
const PAPER_DOWN := Vector3(13, 12, 13)
const SCROLL := Rect2(480, 168, 154, 168)

const LIGHT := Color(1.0, 0.89, 0.79, 0.8)  # the edges in the wood
const DARK := Color(0.28, 0.13, 0.03, 0.85)
const WOOD_FINE := 4.5
## The buttons in the order of the library: exit, left, right, up, down, back to our ship.
const BUTTONS: Array[String] = ["exit", "left", "rig", "arup", "ardn", ""]
const BUTTON_PLACES: Array[Vector2] = [Vector2(542, 435), Vector2(512, 375), Vector2(572, 375), Vector2(542, 345), Vector2(542, 405), Vector2(542, 375)]

var more := 0  # how many pixels wider than the original at each side

var _game: Object
var _painter: Painter  # null if this computer cannot
var _ships: Texture2D
var _ships_job: Painter.Job
var _saving := -1  # the task that keeps them
var _coming: Files
var _files: Dictionary[String, Texture2D] = {}
var _told := PackedInt32Array()  # what the library said last
var _anew := true  # nothing was shown before, or it was for another window
var _more_told := -1
var _coming_soon := false  # what is missing for the map that is open
var _place := Vector2.ZERO  # what is shown now, which moves to what the original shows
var _scale := 200.0
var _sizes := PackedFloat32Array()
var _things := PackedInt32Array()

var _ground := ColorRect.new()
var _small := ColorRect.new()
var _panel := Control.new()
var _signs := Control.new()  # the wind and the marks on the small map
var _field := Control.new()  # the large map; nothing is seen beside it
var _on_ground := Control.new()
var _at_sea := Control.new()
var _flags := Control.new()
var _front := Control.new()
var _dark := ColorRect.new()  # while the original fades
var _pointer := TextureRect.new()
var _pointer_seen := PackedByteArray()
var _text: NewText
var _lines := []  # of the text, as they were drawn


## `painter` may be null.
func _init(game: Object, painter: Painter) -> void:
	_game = game
	_painter = painter
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for node: Control in [_panel, _ground, _small, _signs, _field, _front, _dark, _pointer]:
		node.mouse_filter = MOUSE_FILTER_IGNORE
		add_child(node)
	for node: Control in [_on_ground, _at_sea, _flags]:
		node.mouse_filter = MOUSE_FILTER_IGNORE
		_field.add_child(node)
	_field.clip_contents = true
	for node: ColorRect in [_ground, _small]:
		var made := ShaderMaterial.new()
		made.shader = load("res://shaders/battle_map.gdshader")
		made.set_shader_parameter("ramp", _make_ramp(node == _ground))
		node.material = made
	for node: Control in [_on_ground, _at_sea]:
		node.material = ShaderMaterial.new()
		(node.material as ShaderMaterial).shader = load("res://shaders/battle_map_things.gdshader")
	(_at_sea.material as ShaderMaterial).set_shader_parameter("grid", Vector2(SHIPS.size(), 1))
	(_at_sea.material as ShaderMaterial).set_shader_parameter("light", false)
	(_ground.material as ShaderMaterial).set_shader_parameter("large", true)
	_pointer.material = ShaderMaterial.new()
	(_pointer.material as ShaderMaterial).shader = load("res://shaders/battle_map_pointer.gdshader")
	_pointer.texture_filter = TEXTURE_FILTER_LINEAR
	_pointer.stretch_mode = TextureRect.STRETCH_SCALE
	_pointer.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_dark.color = Color.BLACK
	_panel.draw.connect(_draw_panel)
	_signs.draw.connect(_draw_signs)
	_on_ground.draw.connect(_draw_things)
	_at_sea.draw.connect(_draw_ships)
	_flags.draw.connect(_draw_flags)
	_front.draw.connect(_draw_front)
	hide()


func _exit_tree() -> void:
	if _saving != -1:
		WorkerThreadPool.wait_for_task_completion(_saving)
		_saving = -1
	if _ships_job:
		_ships_job.cancelled = true
	_game.set_battle_map(-1)


## How wide the map is; `across` is the window's width when its height is 480.
func set_width(across: float) -> void:
	var wider := maxi(ceili((across - 640) / 2 - 0.01), 0)
	if wider != more:
		more = wider
		_anew = true


## The pictures are loaded when a battle begins and let go when it is over.
func _near(on: bool) -> bool:
	if not on:
		if _coming:
			_coming = null
			_files.clear()
			_give_pictures(null, null)
		return false
	if _coming == null:
		_coming = Files.new(FILES.map(func(file: String) -> String: return FOLDER + file))
	if _files.is_empty() and _coming.is_ready():
		for file in FILES:
			_files[file] = _coming.take(FOLDER + file)
		if _ships == null:
			_make_ships()
		_give_pictures(_files["grain.webp"], _files["things_way.webp"])
	return not _files.is_empty()


## Takes the ships from the player's files. They are larger there than on the original's map, but not large enough for this one, so painter.gd paints them once more.
func _make_ships() -> void:
	var archive: ResArchive = GameData.archive("MENUMAP.RES")
	var found := {}
	if archive:
		for entry in archive.entries:
			found[entry.name.to_lower()] = entry
	var sheet := Image.create_empty(SHIPS.size() * SHIP_CELL, SHIP_CELL, false, Image.FORMAT_RGBA8)
	var palette: PackedByteArray = archive.read(found["menumap.pal"]) if found.has("menumap.pal") else PackedByteArray()
	for i in SHIPS.size():
		var sprite := SpriteImage.decode(archive.read(found[SHIPS[i]])) if found.has(SHIPS[i]) else null
		if sprite == null or palette.size() < 768:
			continue
		var colours := PackedByteArray()
		colours.resize(4 * sprite.pixels.size())
		for k in sprite.pixels.size():
			var colour := sprite.pixels[k]
			if colour:
				for part in 3:
					colours[4 * k + part] = palette[3 * colour + part] * 255 / 63
				colours[4 * k + 3] = 255
		var one := Image.create_from_data(sprite.width, sprite.height, false, Image.FORMAT_RGBA8, colours)
		sheet.blit_rect(one, Rect2i(Vector2i.ZERO, one.get_size()), Vector2i(i * SHIP_CELL, 0) + (Vector2i.ONE * SHIP_CELL - one.get_size()) / 2)
	var file := Kept.file_of(NewPages.KEPT, 1, "ships", sheet.get_data())
	var kept := Kept.read(file, sheet.get_size() * Painter.SCALE)
	if kept:
		kept.generate_mipmaps()
		_use_painted(ImageTexture.create_from_image(kept))
		return
	if is_instance_valid(_painter):
		_ships_job = _painter.paint(sheet, 0, true)
		_ships_job.finished.connect(func() -> void:
			_use_painted(_ships_job.texture)
			_saving = WorkerThreadPool.add_task(Kept.write.bind(_ships_job.image, file))
			_ships_job = null
			_at_sea.queue_redraw())
	var larger := sheet.duplicate() as Image
	larger.resize(sheet.get_width() * Painter.SCALE, sheet.get_height() * Painter.SCALE, Image.INTERPOLATE_CUBIC)
	larger.generate_mipmaps()
	_ships = ImageTexture.create_from_image(larger)


func _use_painted(ships: Texture2D) -> void:
	_ships = ships
	# The painter makes wood a little lighter and more orange.
	(_at_sea.material as ShaderMaterial).set_shader_parameter("tone", Vector3(0.88, 0.85, 0.91))
	(_at_sea.material as ShaderMaterial).set_shader_parameter("tone_more", Vector3(0.039, 0.055, 0.029))


func _give_pictures(grain: Texture2D, way: Texture2D) -> void:
	for node: ColorRect in [_ground, _small]:
		(node.material as ShaderMaterial).set_shader_parameter("grain", grain)
	(_on_ground.material as ShaderMaterial).set_shader_parameter("way", way)


## Whether the original's map would be seen now, but not for long. See curtain.gd.
func waits() -> bool:
	return _coming_soon or visible and _ships_job != null


## Takes what `picture_battle_map` of the library returned with the newest picture. Shows nothing, and so leaves the original's whole, until everything is ready.
func show_map(data: PackedByteArray, in_battle: bool, icons: NewIcons, land: NewLand) -> void:
	var loaded := _near(in_battle or not data.is_empty())
	var numbers := PackedInt32Array()
	var ready_now := false
	var ground := {}
	_coming_soon = false
	if data:
		numbers = data.slice(0, 4 * N.ALL).to_int32_array()
		var things := data.slice(4 * N.ALL, 4 * (N.ALL + EACH * numbers[N.COUNT])).to_int32_array()
		if numbers[N.LAND] >= 0 and land:
			ground = land.ground_of(numbers[N.LAND], _on_land(things))
		_coming_soon = not loaded or numbers[N.LAND] >= 0 and ground.is_empty()
		ready_now = loaded and icons != null and (numbers[N.LAND] < 0 or ground) and _can_read(numbers, icons)
		if ready_now:
			_show(numbers, things, ground, icons, data)
	if ready_now != visible:
		visible = ready_now
		if icons:
			icons.visible = not ready_now
		if not ready_now:
			_anew = true
			for node: ColorRect in [_ground, _small]:
				(node.material as ShaderMaterial).set_shader_parameter("map", null)
	var wider := more if data.is_empty() or ready_now else 0
	if wider != _more_told:
		_more_told = wider
		_game.set_battle_map(wider)


## The text comes from the picture. If there is none, the original has to show it.
func _can_read(numbers: PackedInt32Array, icons: NewIcons) -> bool:
	return icons.text != null and not icons.text.texts().is_empty()


## As new_land.gd wants the houses and forts, under which the ground is flat.
static func _on_land(things: PackedInt32Array) -> PackedInt32Array:
	var out := PackedInt32Array()
	for at in range(0, things.size(), EACH):
		var kind := things[at + 2]
		if kind == 14:
			out.append_array([NewLand.HOUSE + things[at + 8], things[at], things[at + 1], 0, 0, 0, 0])
		elif kind >= 10 and kind <= 12:
			out.append_array([NewLand.FORT + kind - 10, things[at], things[at + 1], 0, 0, 0, 0])
	return out


func _show(numbers: PackedInt32Array, things: PackedInt32Array, ground: Dictionary, icons: NewIcons, data: PackedByteArray) -> void:
	_show_pointer(numbers, data)
	_text = icons.text
	_dark.color.a = 1 - numbers[N.LIGHT] / 256.0
	_dark.visible = numbers[N.LIGHT] < 256
	var first := _anew
	_anew = false
	var same_text := _text._runs == _lines
	if not same_text:
		_lines = _text._runs.duplicate()
	if first or not same_text or numbers.slice(N.LABEL, N.MENU_BY + 1) != _told.slice(N.LABEL, N.MENU_BY + 1) or numbers.slice(N.FLAG) != _told.slice(N.FLAG):
		_panel.queue_redraw()
	if not first and numbers == _told and things == _things:
		return
	var moved := first or numbers.slice(N.X, N.SCALE + 1) != _told.slice(N.X, N.SCALE + 1)
	_told = numbers
	_things = things
	if first or _sizes.size() * EACH != things.size():
		_sizes.resize(things.size() / EACH)
		for i in _sizes.size():
			_sizes[i] = things[i * EACH + 4]
	if first:
		_place = Vector2(numbers[N.X], numbers[N.Y])
		_scale = numbers[N.SCALE]
		_lay_out(ground)
	if moved:
		_move()
	_signs.queue_redraw()
	_on_ground.queue_redraw()
	_at_sea.queue_redraw()
	_flags.queue_redraw()


func _lay_out(ground: Dictionary) -> void:
	for node: ColorRect in [_ground, _small]:
		var m := node.material as ShaderMaterial
		m.set_shader_parameter("land", not ground.is_empty())
		m.set_shader_parameter("map", ground.get("map"))
	var field := _large()
	_ground.position = field.position
	_ground.size = field.size
	_field.position = field.position
	_field.size = field.size
	for node: Control in [_on_ground, _at_sea, _flags]:
		node.position = -field.position
	_small.position = SMALL.position + Vector2(more, 0)
	_small.size = SMALL.size
	_dark.position = Vector2(-more, 0)
	_dark.size = Vector2(640 + 2 * more, 480)
	var m := _small.material as ShaderMaterial
	m.set_shader_parameter("middle", Vector2.ONE * HALF / POINT)
	m.set_shader_parameter("area", Vector4(-HALF, -HALF, 2 * HALF, 2 * HALF) / POINT)
	m.set_shader_parameter("detail", 0.0)
	# Where the battle can be.
	var corner := _point(Vector2(_told[N.WEST], _told[N.NORTH]))
	var other := _point(Vector2(_told[N.EAST], _told[N.SOUTH]))
	m.set_shader_parameter("limits", Vector4(corner.x, corner.y, other.x, other.y) if other.x > corner.x else Vector4(-1, -1, 1e6, 1e6))


func _large() -> Rect2:
	return SQUARE.grow_individual(more, 0, more, 0)


## A place of the world in points of the heights, from the upper left.
static func _point(place: Vector2) -> Vector2:
	return Vector2(place.x + HALF, HALF - place.y) / POINT


func _on_screen(at: int) -> Vector2:
	return Vector2(MIDDLE + (_things[at] - _place.x) / _scale, MIDDLE - (_things[at + 1] - _place.y) / _scale)


func _move() -> void:
	var m := _ground.material as ShaderMaterial
	var field := _large()
	m.set_shader_parameter("middle", _point(_place))
	var size_now := field.size * _scale / POINT
	var corner := (field.position - Vector2.ONE * MIDDLE) * _scale / POINT
	m.set_shader_parameter("area", Vector4(corner.x, corner.y, size_now.x, size_now.y))
	m.set_shader_parameter("zoom", _scale / 200)


func _process(delta: float) -> void:
	if not visible:
		return
	_front.queue_redraw()  # something blinks there
	var goal := Vector2(_told[N.X], _told[N.Y])
	var near := 1 - exp(-delta * SPEED)
	if _place.distance_to(goal) < 0.05 * _scale and absf(_scale / _told[N.SCALE] - 1) < 0.0005:
		if _place == goal and _scale == _told[N.SCALE]:
			return
		near = 1
	_place = _place.lerp(goal, near)
	_scale = _scale * pow(_told[N.SCALE] / _scale, near) if near < 1 else float(_told[N.SCALE])
	for i in _sizes.size():
		_sizes[i] *= pow(maxf(_things[i * EACH + 4], 1) / _sizes[i], near)
	_move()
	_on_ground.queue_redraw()
	_at_sea.queue_redraw()
	_flags.queue_redraw()


# --- things on the map

## Houses and forts first, then what sails.
func _draw_things() -> void:
	var sheet := _files["things.webp"]
	for i in _sizes.size():
		var kind := _things[i * EACH + 2]
		if kind == 14:
			_draw_thing(_on_ground, sheet, i, HOUSE + clampi(_things[i * EACH + 8], 0, 4), EDGE, true)
		elif kind >= 10 and kind <= 12:
			_draw_thing(_on_ground, sheet, i, FORT + kind - 10, EDGE, false)  # as in the original
	for i in _sizes.size():
		if _things[i * EACH + 2] == 13:
			_draw_thing(_on_ground, sheet, i, BOAT, BOAT_EDGE, true)


func _draw_ships() -> void:
	for i in _sizes.size():
		var kind := _things[i * EACH + 2]
		if kind >= 0 and kind < SHIP_OF.size():
			_draw_thing(_at_sea, _ships, i, SHIP_OF[kind], SHIP_EDGE, true)


func _draw_thing(on: Control, sheet: Texture2D, i: int, cell: int, edge: float, turns: bool) -> void:
	var wide := (SHIP_SPAN if on == _at_sea else SPANS[cell]) * _sizes[i] / 100
	var here := _on_screen(i * EACH)
	if not _large().grow(wide).has_point(here):
		return
	var whole := sheet.get_size()
	var chosen := i == _told[N.CHOSEN] and _told[N.BLINK] != 0
	on.draw_set_transform(here, _things[i * EACH + 3] * TAU / 16 if turns else 0.0)
	on.draw_texture_rect_region(sheet, Rect2(-Vector2.ONE * wide * (0.5 + ROOM), Vector2.ONE * wide * (1 + 2 * ROOM)), Rect2(-ROOM * whole, (1 + 2 * ROOM) * whole),
			Color(1 / wide, cell / 32.0, 1.0 if chosen else 0.0, edge / 4), false, false)
	on.draw_set_transform(Vector2.ZERO)


## They are as large on every map.
func _draw_flags() -> void:
	for i in _sizes.size():
		var at := i * EACH
		if _things[at + 2] > 12:
			continue
		_draw_flag(_flags, _things[at + 6], _on_screen(at) + Vector2(0.8, 0))


func _draw_flag(on: Control, country: int, foot: Vector2) -> void:
	if country < 0 or country > OURS:
		return
	var part := Rect2(Vector2(country * (FLAG.x + 2), 0), FLAG)
	var place := Rect2(foot - FOOT / FINE, FLAG / FINE)
	on.draw_texture_rect_region(_files["signs.webp"], Rect2(place.position + Vector2(0.9, 0.7), place.size), part, Color(0, 0, 0, 0.3), false, true)
	on.draw_texture_rect_region(_files["signs.webp"], place, part, Color.WHITE, false, true)


# --- the panel

func _draw_panel() -> void:
	var on := _panel
	var left := -float(more)
	var right := 640.0 + more
	on.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE / WOOD_FINE)
	on.draw_texture_rect(_files["wood.webp"], Rect2(Vector2(left - 2, -2) * WOOD_FINE, Vector2(right - left + 4, 484) * WOOD_FINE), true)
	on.draw_set_transform(Vector2.ZERO)
	# The large map, the small one and the strip lie in raised frames.
	var field := _large()
	_edge(on, field.grow_individual(7, 6, 6, 5), true)
	_edge(on, field, false)
	var small := Rect2(SMALL.position + Vector2(more, 0), SMALL.size)
	_edge(on, small.grow_individual(7, 6, 6, 6), true)
	_edge(on, small, false)
	var strip := Rect2(624 + more, 22, 6, 129)
	_edge(on, strip, true)
	for i in 43:
		on.draw_rect(Rect2(strip.position.x, 148 - 3 * i, 6, 3), Color(BANDS[maxi(i - DEEP_STEPS + 1, 0)][1] as String))
	# The golden chain: first the pieces, then the stones where they meet.
	var middle := CHAIN_AT + more
	for y: float in [1.9, 478.1]:
		_chain(on, Vector2(left + 4, y), middle - left - 4, false)
		_chain(on, Vector2(middle, y), right - 4 - middle, false)
	for x: float in [left + 1.9, middle, right - 1.9]:
		_chain(on, Vector2(x, 4), 472, true)
	for x: float in [left + 4, right - 4]:
		for y: float in [4.0, 476.0]:
			_frame_part(on, Rect2(Vector2(x, y) - CORNER.size / 2, CORNER.size), CORNER)
	_frame_part(on, Rect2(Vector2(middle, 6.3) - STONE.size / 2, STONE.size), STONE)
	_frame_part(on, Rect2(Vector2(middle, 473.7) - STONE.size / 2, STONE.size), Rect2(STONE.position + Vector2(0, 40), STONE.size))
	var scroll := Rect2(SCROLL.position + Vector2(more, 0), SCROLL.size)
	_scroll(on, scroll)
	_draw_flag(on, _told[N.FLAG], Vector2(603.5 + more, 319))
	for i in BUTTONS.size():
		var state := clampi(_told[N.BUTTONS + i], 0, 2)
		var place := Rect2(BUTTON_PLACES[i] + Vector2(more, 0), Vector2(25, 25))
		if BUTTONS[i]:
			on.draw_texture_rect(NewIcons.picture_of(BUTTONS[i], state), place, false, Color(1, 1, 1, 0.4) if state == 2 and BUTTONS[i] == "exit" else Color.WHITE)
		else:
			on.draw_texture_rect_region(_files["signs.webp"], place, Rect2(BUTTON_AT + Vector2(148 * state, 0), Vector2(144, 144)), Color.WHITE, false, true)
	_text.draw(on, _text_in_panel)


## The edge of something that stands out of the wood, or lies in it: one of the original's pixels round it.
static func _edge(on: Control, r: Rect2, out: bool) -> void:
	var a := r.position
	var b := r.end
	var one := 0.9
	var above := LIGHT if out else DARK
	var below := DARK if out else LIGHT
	on.draw_colored_polygon([a - Vector2(one, one), Vector2(b.x + one, a.y - one), Vector2(b.x, a.y), a, Vector2(a.x, b.y), Vector2(a.x - one, b.y + one)], above)
	on.draw_colored_polygon([b + Vector2(one, one), Vector2(a.x - one, b.y + one), Vector2(a.x, b.y), b, Vector2(b.x, a.y), Vector2(b.x + one, a.y - one)], below)


## Whole pieces, a little longer or shorter than they are, with the blue stone in the middle.
func _chain(on: Control, from: Vector2, long: float, down: bool) -> void:
	var count := 2 * maxi(roundi((long / RUN - 1) / 2), 0) + 1
	var each := long / count
	for i in count:
		var kind := int(2 * i + 1 == count)
		if down:
			_frame_part(on, Rect2(from.x - WIDE / 2, from.y + each * i, WIDE, each), Rect2(DOWN[kind], Vector2(WIDE, RUN)))
		else:
			_frame_part(on, Rect2(from.x + each * i, from.y - WIDE / 2, each, WIDE), Rect2(ALONG[kind], Vector2(RUN, WIDE)))


func _frame_part(on: Control, place: Rect2, part: Rect2) -> void:
	on.draw_texture_rect_region(_files["frame.webp"], place, Rect2(part.position * FINE, part.size * FINE), Color.WHITE, false, true)


func _scroll(on: Control, r: Rect2) -> void:
	var sheet := _files["paper.webp"]
	var x: Array[float] = [r.position.x, r.position.x + PAPER.x, r.end.x - PAPER.z, r.end.x]
	var y: Array[float] = [r.position.y, r.position.y + PAPER_DOWN.x, r.end.y - PAPER_DOWN.z, r.end.y]
	var u: Array[float] = [0.0, PAPER.x, PAPER.x + PAPER.y, PAPER.x + PAPER.y + PAPER.z]
	var v: Array[float] = [0.0, PAPER_DOWN.x, PAPER_DOWN.x + PAPER_DOWN.y, PAPER_DOWN.x + PAPER_DOWN.y + PAPER_DOWN.z]
	for i in 3:
		for k in 3:
			on.draw_texture_rect_region(sheet, Rect2(x[i], y[k], x[i + 1] - x[i], y[k + 1] - y[k]), Rect2(Vector2(u[i], v[k]) * FINE, Vector2(u[i + 1] - u[i], v[k + 1] - v[k]) * FINE), Color.WHITE, false, true)


func _box(at: int) -> Rect2:
	return Rect2(_told[at], _told[at + 1], _told[at + 2] - _told[at] + 1, _told[at + 3] - _told[at + 1] + 1) if _told[at + 2] > _told[at] else Rect2()


## How far a line of text is moved; those of a scroll that lies over the panel are drawn with that.
func _text_in_panel(line: Rect2) -> Vector2:
	return NewText.LEAVE_OUT if _box(N.LABEL).intersects(line) or _box(N.MENU).encloses(line) else Vector2(more, 0)


func _text_in_front(line: Rect2) -> Vector2:
	if _box(N.MENU).encloses(line):
		return Vector2(_told[N.MENU_BY], 0)
	return Vector2(more, 0) if _box(N.LABEL).encloses(line) else NewText.LEAVE_OUT


# --- over the map

func _draw_signs() -> void:
	# Where the wind comes from, at the edge of the map.
	var from := _told[N.WIND] / 1000.0 * TAU
	var way := Vector2(sin(from), -cos(from))
	var half := Vector2(213 + more, 213)
	var to_edge := minf(half.x / maxf(absf(way.x), 1e-4), half.y / maxf(absf(way.y), 1e-4))
	var turn := posmod(roundi(_told[N.WIND] / 62.5), 16)
	var room := ARROW_ROOM[turn % 8]
	var at := Vector2.ONE * MIDDLE + way * to_edge
	var inside := half + Vector2(4, 4) - room / 2
	at = at.clamp(Vector2.ONE * MIDDLE - inside, Vector2.ONE * MIDDLE + inside)
	_signs.draw_set_transform(at, turn * TAU / 16 + PI)
	_signs.draw_texture_rect_region(_files["signs.webp"], Rect2(-ARROW.size / FINE / 2, ARROW.size / FINE), ARROW, Color.WHITE, false, true)
	_signs.draw_set_transform(Vector2.ZERO)
	# On the small map: ships white, forts and houses red; the place of our ship in a square, as large as the largest map; crosses where the large map is, and at the nearest fort.
	var one := SMALL.size.x / (2 * HALF)
	var corner := SMALL.position + Vector2(more, 0)
	var small := func(x: float, y: float) -> Vector2: return corner + Vector2(x + HALF, HALF - y) * one
	for i in _sizes.size():
		var kind := _things[i * EACH + 2]
		_dot(small.call(_things[i * EACH], _things[i * EACH + 1]), Color("a81800") if kind >= 10 and kind != 13 else Color.WHITE)
	var home: Vector2 = small.call(_told[N.HOME_X], _told[N.HOME_Y])
	_signs.draw_rect(Rect2(home - Vector2.ONE * 42700 * one, 2 * Vector2.ONE * 42700 * one).grow(0.5), Color.WHITE, false, 1.0)
	_dot(home, Color.WHITE)


func _dot(at: Vector2, colour: Color) -> void:
	_signs.draw_circle(at, 0.95, Color(0, 0, 0, 0.45), true, -1, true)
	_signs.draw_circle(at, 0.65, colour, true, -1, true)


func _draw_front() -> void:
	var one := SMALL.size.x / (2 * HALF)
	var corner := SMALL.position + Vector2(more, 0)
	var on := Time.get_ticks_msec() % 960 < 480
	if _told[N.MARK_X] != -1:
		_cross(corner + Vector2(_told[N.MARK_X] + HALF, HALF - _told[N.MARK_Y]) * one, Color("a81800") if on else Color("fcbcb0"))
	if on:
		_cross(corner + Vector2(_told[N.X] + HALF, HALF - _told[N.Y]) * one, Color.BLACK)
	var square := _box(N.SQUARE)
	if square.has_area():
		square.size -= Vector2.ONE
		var too_small := absf(_told[N.SQUARE + 2] - _told[N.SQUARE]) * _told[N.SCALE] / 426 < SMALLEST
		_front.draw_rect(square, Color.WHITE if too_small else Color.BLACK, false, 1.0)
	var label := _box(N.LABEL)
	if label.has_area():
		_scroll(_front, Rect2(label.position + Vector2(more, 0), label.size))
	var menu := _box(N.MENU)
	if menu.has_area():
		_scroll(_front, Rect2(menu.position + Vector2(_told[N.MENU_BY], 0), menu.size))
	if label.has_area() or menu.has_area():
		_text.draw(_front, _text_in_front)


func _cross(at: Vector2, colour: Color) -> void:
	at = at.floor() + Vector2.ONE * 0.5
	_front.draw_rect(Rect2(at - Vector2(1.5, 0.45), Vector2(3, 0.9)), colour)
	_front.draw_rect(Rect2(at - Vector2(0.45, 1.5), Vector2(0.9, 3)), colour)


func _show_pointer(numbers: PackedInt32Array, data: PackedByteArray) -> void:
	var size_now := Vector2i(numbers[N.POINTER_W], numbers[N.POINTER_H])
	_pointer.visible = size_now.x > 0 and size_now.y > 0
	if not _pointer.visible:
		return
	_pointer.position = Vector2(numbers[N.POINTER_X], numbers[N.POINTER_Y])
	_pointer.size = size_now
	var picture := data.slice(4 * (N.ALL + EACH * numbers[N.COUNT]))
	if picture == _pointer_seen and Vector2i(_pointer.texture.get_size()) == size_now:
		return
	_pointer_seen = picture
	_pointer.texture = ImageTexture.create_from_image(Image.create_from_data(size_now.x, size_now.y, false, Image.FORMAT_RGBA8, picture))


# --- colours

## A colour for each height, as of_height() of the shader reads it: the four depths and then the land.
static func _make_ramp(large: bool) -> ImageTexture:
	var steps: Array[Array] = []
	for i in 4:  # with a quick change from one to the next
		steps.append_array([[BANDS[i][0] + 0.5, BANDS[i][1]], [BANDS[i + 1][0] - 1.0, BANDS[i][1]]])
	steps[-1] = [38.0, BANDS[3][1]]
	steps.append_array([[39.6, "4a9ab6"], [40.0, BANDS[4][1]]])  # lighter at the coast
	if large:
		steps.append_array(LARGE)
	else:
		for i in range(4, BANDS.size()):
			steps.append([(BANDS[i][0] + (BANDS[i + 1][0] if i + 1 < BANDS.size() else 220)) / 2.0, BANDS[i][1]])
	var image := Image.create_empty(2048, 1, false, Image.FORMAT_RGB8)
	var at := 1
	for x in 2048:
		var h := (x + 0.5) / 2048 * 255
		while at < steps.size() - 1 and h > steps[at][0]:
			at += 1
		image.set_pixel(x, 0, Color(steps[at - 1][1] as String).lerp(Color(steps[at][1] as String), clampf(inverse_lerp(steps[at - 1][0], steps[at][0], h), 0, 1)))
	return ImageTexture.create_from_image(image)
