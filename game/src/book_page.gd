class_name BookPage
extends SubViewport
## Two open pages of the book: the paper, a picture or two maps, and the words as far as they are written.

const LETTERS := 30
const FOOT := 21.0  # the letters stand so far below the place the library says
const INK := Color(0.085, 0.08, 0.062, 0.95)
const FRAME := Color(0.07, 0.065, 0.05)
const LINE := 1.6
## The sea pictures of the pages 2 and 7, in units.
const SEAS := {1: Rect2(522, 201.6, 390, 320.4), 6: Rect2(513, 199.8, 408, 322.2)}

static var _font: FontVariation
static var words: Array = []  # of each page the lines, see native/films.h

var _page := -2
var _written := 0
var _count := -1
var _lines: Array[Dictionary] = []
var _paper := TextureRect.new()
var _on := Control.new()  # draws the frames and the words
var _film := TextureRect.new()
var _maps: Array[BookMap] = []
var _sea: BookSea  # of the introduction, for both pages that show it


func _init(sea: BookSea = null) -> void:
	_sea = sea
	size_2d_override = Vector2i(NewBook.UNITS)
	size_2d_override_stretch = true
	render_target_update_mode = SubViewport.UPDATE_DISABLED
	disable_3d = true
	transparent_bg = false
	_paper.texture = load("res://data/book/paper.webp")
	for part: TextureRect in [_paper, _film]:
		part.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		part.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if part == _paper else CanvasItem.TEXTURE_FILTER_LINEAR
		add_child(part)
	_paper.size = NewBook.UNITS
	_on.size = NewBook.UNITS
	_on.draw.connect(_draw_on)
	add_child(_on)


## The script of the book and the credits. Letters that are written together would change while they appear.
static func font() -> Font:
	if _font == null:
		_font = FontVariation.new()
		_font.base_font = load("res://data/book/felipa.ttf")
		var server := TextServerManager.get_primary_interface()
		_font.opentype_features = {server.name_to_tag("liga"): 0, server.name_to_tag("clig"): 0, server.name_to_tag("dlig"): 0, server.name_to_tag("calt"): 0}
	return _font


## Which page it is; -1 is the last one of a film other than the introduction.
func take(page: int) -> void:
	if page == _page:
		return
	_page = page
	_count = -1
	_film.texture = null
	_film.hide()
	for map in _maps:
		map.queue_free()
	_maps.clear()
	_film.material = null
	if page == 0:
		for side in 2:
			_maps.append(BookMap.new(side))
			add_child(_maps[side])
			move_child(_maps[side], 1)
	elif SEAS.has(page):
		_place(_film, SEAS[page])
		var look := ShaderMaterial.new()
		look.shader = load("res://shaders/book_sea.gdshader")
		look.set_shader_parameter("size", SEAS[page].size)
		look.set_shader_parameter("much", 0.0)
		_film.material = look
		_film.texture = _sea.picture()
		_film.show()
	else:
		var at: Rect2i = NewBook.PICTURES.get(page, NewBook.ENDING)
		_place(_film, Rect2(Vector2(at.position) * NewBook.PIXEL, Vector2(at.size) * NewBook.PIXEL))
	changed()


static func _place(what: Control, at: Rect2) -> void:
	what.position = at.position
	what.size = at.size


func changed() -> void:
	_on.queue_redraw()
	if render_target_update_mode != SubViewport.UPDATE_ALWAYS:
		render_target_update_mode = SubViewport.UPDATE_ONCE


## Whether the picture of this page has been shown before.
func keeps() -> bool:
	return _film.texture != null


func show_film(picture: Texture2D) -> void:
	if picture != _film.texture or picture is ImageTexture:  # those get new pixels
		_film.texture = picture
		_film.visible = picture != null
		changed()


## Maps and sea: the pictures since they got their colours (negative before), how much is left of the colours at the end of the page, and the seconds since.
func play(since: float, left: float, seconds: float) -> void:
	var much := clampf(since / 5, 0, 1) * left
	var moves := false
	for map in _maps:
		moves = map.show_time(since, much) or moves
	if SEAS.has(_page):
		var look := _film.material as ShaderMaterial
		if much != look.get_shader_parameter("much"):
			look.set_shader_parameter("much", much)
			moves = true
		_sea.set_size(Vector2i(SEAS[_page].size * Vector2(size) / NewBook.UNITS))
		moves = _sea.show_time(_page == 6, seconds, much > 0) or moves
	var mode := SubViewport.UPDATE_ALWAYS if moves else SubViewport.UPDATE_ONCE
	if mode != render_target_update_mode and (moves or render_target_update_mode == SubViewport.UPDATE_ALWAYS):
		render_target_update_mode = mode


## The words as they are in this picture of the film.
func write(now: int) -> void:
	_written = now if now else _written
	if _count < 0 or now == 0:
		_read()
	var count := 0
	for line in _lines:
		while line.shown < line.numbers.size() and line.numbers[line.shown] <= _written:
			line.shown += 1
		while line.shown > 0 and line.numbers[line.shown - 1] > _written:
			line.shown -= 1
		count += line.shown
	if count != _count:
		_count = count
		changed()


func _read() -> void:
	_lines.clear()
	var page := maxi(_page, 0)
	if page >= words.size():
		return
	for line: Array in words[page]:
		var right := Spelling.correct_line(line[3], line[4])
		_lines.append({"at": Vector2(line[1], line[2]) * NewBook.PIXEL + Vector2(0, FOOT), "text": right[0], "numbers": right[1], "shown": 0})


func _draw_on() -> void:
	var frames: Array[Rect2] = []
	for map in _maps:
		frames.append(Rect2(map.position, map.size))
	if _film.visible:
		frames.append(Rect2(_film.position, _film.size))
	for at in frames:
		_on.draw_rect(at.grow(LINE / 2), FRAME, false, LINE)
	for line in _lines:
		if line.shown:
			_on.draw_string(font(), line.at, line.text.left(line.shown), HORIZONTAL_ALIGNMENT_LEFT, -1, LETTERS, INK)
