class_name NewBook
extends Control
## With "New graphics", the book of the introduction and at the end of some films: our own paper, cover, maps and small sea pictures, the player's own cartoons in it, made sharp
## by new_films.gd, and the words read from the player's own film. Which page is open, when it is turned and when each letter appears is all as in the original.
## 960x720 units are the whole picture; a pixel of the original is 3x1.8 of them.

const UNITS := Vector2(960, 720)
const PIXEL := Vector2(3, 1.8)
const MIDDLE := 476.0  # where the pages meet
const WIDE := 477.0  # a page
const WHOLE := Rect2i(0, 0, 320, 400)
const COLUMNS := 64  # a page that turns is drawn in so many strips
const LARGEST := Vector2i(2880, 2160)
const END := 1 << 30
const FILES := ["paper", "front", "front_way", "back", "back_way", "spine", "spine_way", "ends"]
const MAPS := ["map_0", "map_1", "map_ink", "marks"]

## The first and last picture of each page: empty, and with all words. In between two pages one is turned.
const PAGES := {
	"START0": [[60, 355], [368, 676], [690, 907], [922, 1300], [1315, 1643], [1657, 1987], [2000, 2224]],
	"START1": [[60, 422], [435, 817], [831, 1058], [1072, 1575], [1588, 1993], [2007, 2427], [2440, 2687]],
	"START2": [[60, 394], [407, 769], [783, 1015], [1029, 1433], [1447, 1773], [1787, 2143], [2156, 2396]],
	"DEATH10": [[40, 117]], "DEATH11": [[40, 113]], "DEATH12": [[40, 114]], "DEATH20": [[39, 118]], "DEATH21": [[39, 124]], "DEATH22": [[38, 115]],
	"DEATH30": [[81, 164]], "DEATH31": [[81, 211]], "DEATH32": [[81, 160]], "TRUM0": [[43, 180]], "TRUM1": [[43, 254]], "TRUM2": [[43, 211]],
	"TURMA0": [[43, 107]], "TURMA1": [[42, 133]], "TURMA2": [[43, 122]], "DWARF0": [[469, 621]], "DWARF1": [[469, 653]], "DWARF2": [[464, 624]],
}
## The last picture of the cartoon before it shrinks into the book.
const SHRINKS := {"DEATH1": 30, "DEATH2": 29, "DEATH3": 70, "TRUM": 33, "TURMA": 33, "DWARF": 459}
## Where it is then, step by step, in 240x180.
const SHRINKING: Array[Rect2] = [
	Rect2(0, 0, 240, 180), Rect2(5, 3, 234, 175), Rect2(23, 10, 216, 162), Rect2(46, 18, 191, 144), Rect2(71, 28, 164, 124), Rect2(92, 37, 142, 106), Rect2(107, 43, 127, 95),
	Rect2(117, 47, 116, 86), Rect2(123, 49, 110, 82), Rect2(125, 50, 108, 80),
]
## The player's own pictures on the pages 3 to 6, and the small one at the end of a film.
const PICTURES := {2: Rect2i(180, 54, 116, 291), 3: Rect2i(177, 90, 123, 228), 4: Rect2i(177, 90, 123, 228), 5: Rect2i(176, 99, 124, 203)}
const ENDING := Rect2i(170, 112, 138, 173)
## When the maps, the sea of the second and that of the last page begin to have colours.
const COLOURS := {"START0": [291, 570, 2136], "START1": [357, 710, 2597], "START2": [329, 662, 2307]}
const OPEN := 47.0  # the picture in which the cover of the introduction lies open and its first page begins to turn
const CLOSES := 11.0  # so many pictures after the last page the end of the book has been turned to

var _films: NewFilms
var _film := ""
var _pages: Array = []
var _shrinks := 0
var _model: BookModel
var _sea: BookSea
var _files: Array = []  # kept while the film runs
var _sides: Array[BookPage] = []  # one for the page that is open, one for the next
var _left: Texture2D  # what is drawn: the open page,
var _right: Texture2D  # the one that is turned to,
var _turn := 0.0  # how far,
var _small := Rect2()  # and the cartoon, in units, while it shrinks
var _cartoon: Texture2D
var _seen := {}  # the last picture of each page that was ready


static func pages(film: String) -> Array:
	return PAGES.get(film, [])


## What of the film's own pictures is needed: the first and last one and which part of them.
static func pictures(film: String) -> Array:
	var on: Array = pages(film)
	if on.is_empty():
		return [{"first": 1, "last": END, "at": WHOLE}]
	if film.begins_with("START"):
		return PICTURES.keys().map(func(page: int) -> Dictionary: return {"first": on[page][0], "last": on[page][1], "at": PICTURES[page]})
	return [{"first": 1, "last": _shrinking(film), "at": WHOLE}, {"first": on[0][0], "last": on[0][1], "at": ENDING}]


static func _shrinking(film: String) -> int:
	return SHRINKS.get(film.left(-1), 0)


func _init(films: NewFilms) -> void:
	_films = films
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)
	texture_filter = TEXTURE_FILTER_LINEAR
	clip_contents = true
	hide()


func _ready() -> void:
	resized.connect(_fit)


func open(film: String) -> void:
	close()
	_pages = pages(film)
	if _pages.is_empty():
		return
	_film = film
	_shrinks = _shrinking(film)
	for file: String in _wanted():
		ResourceLoader.load_threaded_request("res://data/book/%s.webp" % file)


func _wanted() -> Array:
	return FILES if _shrinks else FILES + MAPS


## Makes the book once its pictures have been read in the background. Waits for them if it must.
func _is_there(must: bool) -> bool:
	if _model:
		return true
	for file: String in _wanted():
		if not must and ResourceLoader.load_threaded_get_status("res://data/book/%s.webp" % file) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return false
	for file: String in _wanted():
		_files.append(ResourceLoader.load_threaded_get("res://data/book/%s.webp" % file))
	_model = BookModel.new(_shrinks > 0)
	add_child(_model)
	if _shrinks == 0:
		_sea = BookSea.new()
		add_child(_sea)
	for i in 1 if _shrinks else 2:
		_sides.append(BookPage.new(_sea))
		add_child(_sides[i])
		_sides[i].take(-1 if _shrinks else i)
	_fit()
	return true


func close() -> void:
	hide()
	_pages = []
	if _files.is_empty():
		for file: String in _wanted() if _film else []:
			ResourceLoader.load_threaded_get("res://data/book/%s.webp" % file)  # or it would be kept for ever
	_files.clear()
	_film = ""
	if _model:
		_model.queue_free()
		_model = null
	for side in _sides:
		side.queue_free()
	_sides.clear()
	if _sea:
		_sea.leave()
		_sea = null
	_seen.clear()
	_left = null
	_right = null
	_cartoon = null


## The words of the pages, see native/films.h.
func read(lines: Array) -> void:
	BookPage.words = []
	for page in _pages.size():
		BookPage.words.append([])
	for line: Array in lines:
		BookPage.words[int(line[0])].append(line)
	for side in _sides:
		side.write(0)


func uses(texture: Texture2D) -> bool:
	return texture == _cartoon or texture in _seen.values()


## As many pixels as the screen has for it.
func _fit() -> void:
	if _model == null or not is_inside_tree():
		return
	var pixels := Vector2i((size * get_global_transform_with_canvas().get_scale() * get_viewport().get_screen_transform().get_scale()).round())
	pixels = pixels.clamp(Vector2i(64, 48), LARGEST)
	for side in _sides:
		side.size = pixels
		side.changed()
	_model.size = pixels
	queue_redraw()


## Shows what belongs to this picture of the film. False if it is a cartoon without the book.
func show_picture(now: int) -> bool:
	if _pages.is_empty():
		return false
	var is_there := _is_there(_shrinks > 0 and now >= _shrinks)
	if now < _shrinks:
		hide()
		return false
	show()
	if not is_there:
		return true
	var length := maxf(_films.due(now + 1) - _films.due(now), 1)
	var at := now + clampf((_films.time - _films.due(now)) / length, 0, 1)
	var was := [_left, _right, _turn, _small]
	_right = null
	_turn = 0
	_small = Rect2()
	if _shrinks:
		_ending(now, at)
	else:
		_introduction(now, at)
	if was != [_left, _right, _turn, _small]:
		queue_redraw()
	return true


func _introduction(now: int, at: float) -> void:
	var first: int = _pages[0][0]
	if at < first:
		_model.opening(at - 1)
		_left = _model.get_texture()
		if now < first - 26:
			return
		_prepare(0, _pages[0][0])
		if at > OPEN:
			_turn_to(0, (at - OPEN) / (first - OPEN))
		return
	_model.rest()
	var page := 0
	while page < _pages.size() - 1 and now >= _pages[page + 1][0]:
		page += 1
	var last: int = _pages[page][1]
	_prepare(page, mini(now, last), at)
	_left = _side(page).get_texture()
	if page < _pages.size() - 1:
		if now > last - 24:
			_prepare(page + 1, _pages[page + 1][0])
		if at >= last + 1:
			_turn_to(page + 1, (at - last - 1) / (_pages[page + 1][0] - last - 1))


func _ending(now: int, at: float) -> void:
	var first: int = _pages[0][0]
	var last: int = _pages[0][1]
	var after := at - last - 1
	if now == _shrinks or _cartoon == null and now < first:
		var picture := _films.texture_of(_shrinks)
		_cartoon = picture if picture else _cartoon
	if now < last:
		_model.rest()
	else:
		_model.closing(after, _films.count() - last - 1)
	if after < CLOSES:
		_prepare(0, clampi(now, first, last), at)
		_left = _side(0).get_texture()
		if after > 0:
			_turn = after / CLOSES
			_right = _model.get_texture()
	else:
		_left = _model.get_texture()
	if now < first:
		# In steps, as in the original, but smoothly from one to the next.
		var step := clampf((at - _shrinks) / (first - _shrinks) * (SHRINKING.size() - 1), 0, SHRINKING.size() - 1)
		var from := SHRINKING[int(step)]
		var to := SHRINKING[mini(int(step) + 1, SHRINKING.size() - 1)]
		_small = Rect2(from.position.lerp(to.position, fmod(step, 1)) * 4, from.size.lerp(to.size, fmod(step, 1)) * 4)
	else:
		_cartoon = null


func _side(page: int) -> BookPage:
	return _sides[page % _sides.size()]


func _turn_to(page: int, much: float) -> void:
	_turn = clampf(much, 0, 1)
	_right = _side(page).get_texture()


## Brings a page to what it shows in a picture of the film.
func _prepare(page: int, now: int, at := 0.0) -> void:
	var side := _side(page)
	side.take(page if _shrinks == 0 else -1)
	side.write(now)
	var has_film := _shrinks > 0 or PICTURES.has(page)
	if has_film:
		var picture := _films.texture_of(now)
		if picture:
			_seen[side] = picture
		side.show_film(_seen.get(side) if picture or side.keeps() else null)
	elif _shrinks == 0:
		var from: int = COLOURS[_film][[0, 1, -1, -1, -1, -1, 2][page]]
		var last: int = _pages[page][1]
		side.play(at - from if at else -1.0, clampf((last - at) / 4.0, 0, 1), maxf(minf(_films.time, _films.due(last)) - _films.due(from), 0) / 1000)


func _draw() -> void:
	draw_set_transform(Vector2.ZERO, 0, size / UNITS)
	draw_rect(Rect2(Vector2.ZERO, UNITS), Color.BLACK)
	if _left == null:
		return
	if _right == null or _turn <= 0:
		draw_texture_rect(_left, Rect2(Vector2.ZERO, UNITS), false)
	else:
		_draw_turning()
	if _small.has_area() and _cartoon:
		draw_rect(_small.grow(1.6), Color(0.07, 0.065, 0.05))
		draw_texture_rect(_cartoon, _small, false, Color(1, 1, 1, 1))


## The page bends as real paper does: its edge goes ahead and the rest follows. From work of our own in Python; computed for each strip.
func _draw_turning() -> void:
	var e := _turn * _turn * (3 - 2 * _turn)
	var up := sin(PI * e)
	var far := UNITS.x * 2.4
	var step := WIDE / COLUMNS
	var x := 0.0
	var z := 0.0
	var highest := 0.0
	var least := MIDDLE
	var most := MIDDLE
	var places := PackedVector2Array()  # of the strips, from the back of the book to the edge: across, and how much nearer
	var steep := PackedFloat32Array()
	for i in COLUMNS + 1:
		var u := float(i) / COLUMNS
		var phi := PI * (clampf(e * 1.55 - 0.55 * pow(1 - u, 1.2), 0, 1) * 0.62 + e * 0.38)
		if i:
			x += cos(phi) * step
			z += sin(phi) * step
		var near := far / (far - z)
		places.append(Vector2(MIDDLE + (x + MIDDLE - UNITS.x / 2) * near - (MIDDLE - UNITS.x / 2), near))
		steep.append(phi)
		highest = maxf(highest, z)
		least = minf(least, places[i].x)
		most = maxf(most, places[i].x)
	draw_texture_rect_region(_left, Rect2(0, 0, MIDDLE, UNITS.y), Rect2(Vector2.ZERO, _left.get_size() * Vector2(MIDDLE / UNITS.x, 1)))
	draw_texture_rect_region(_right, Rect2(MIDDLE, 0, UNITS.x - MIDDLE, UNITS.y), Rect2(_right.get_size() * Vector2(MIDDLE / UNITS.x, 0), _right.get_size() * Vector2(1 - MIDDLE / UNITS.x, 1)))
	# The shadow it throws on the pages under it.
	var shadow := func(from: float, to: float, much: Callable) -> void:
		var points := PackedVector2Array()
		var colours := PackedColorArray()
		var triangles := PackedInt32Array()
		for i in 33:
			var across := lerpf(from, to, i / 32.0)
			points.append_array([Vector2(across, 0), Vector2(across, UNITS.y)])
			var dark := Color(0, 0, 0, clampf(much.call(across), 0, 1))
			colours.append_array([dark, dark])
			if i:
				triangles.append_array([2 * i - 2, 2 * i - 1, 2 * i, 2 * i - 1, 2 * i + 1, 2 * i])
		RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), triangles, points, colours)
	var edge := maxf(most, MIDDLE)
	shadow.call(edge, UNITS.x, func(across: float) -> float: return 0.55 * up * exp(-(across - edge) / (UNITS.x * 0.05 + highest * 0.22)))
	if edge > MIDDLE:
		shadow.call(MIDDLE, edge, func(_across: float) -> float: return 0.55 * up)
	if least < MIDDLE - 2:
		shadow.call(0, least, func(across: float) -> float: return 0.5 * up * exp(-(least - across) / (UNITS.x * 0.03 + highest * 0.14)))
	elif e > 0.2:
		shadow.call(0, MIDDLE, func(across: float) -> float: return 0.18 * (e - 0.2) * exp(-(MIDDLE - across) / (UNITS.x * 0.08)))
	# Its front, then its back, which lies over it where it is bent.
	for back: bool in [false, true]:
		var points := PackedVector2Array()
		var ways := PackedVector2Array()
		var colours := PackedColorArray()
		var triangles := PackedInt32Array()
		for i in COLUMNS + 1:
			if i and (steep[i] > PI / 2) == back:
				var k := 2 * i
				triangles.append_array([k - 2, k - 1, k, k - 1, k + 1, k])
			var u := float(i) / COLUMNS * WIDE
			var across := (MIDDLE + (-u if back else u)) / UNITS.x
			for foot: float in [0.0105, 0.9895]:
				points.append(Vector2(places[i].x, UNITS.y * (0.5 + (foot - 0.5) * places[i].y)))
				ways.append(Vector2(across, foot))
			# Light from the upper left: a page that leans to the left is bright, one that stands is dark.
			var s := sin(steep[i])
			var light := 0.52 + 0.48 * pow(clampf(-cos(steep[i]), 0, 1), 0.55) + 0.1 * pow(s, 4) if back else 1 - 0.52 * pow(maxf(s, 0), 1.6) + 0.12 * sin(2 * steep[i])
			colours.append_array([Color(light, light, light), Color(light, light, light)])
		if triangles:
			RenderingServer.canvas_item_add_triangle_array(get_canvas_item(), triangles, points, colours, ways, PackedInt32Array(), PackedFloat32Array(), (_right if back else _left).get_rid())
