class_name NewPlaces
extends Control
## The towns and rooms with "New graphics": the original's own painting, made sharper and four times as large on the player's graphics card (painter.gd), with
## the new sky behind it, the light of the hour, a little haze on far hills, and by night lit windows and candles. The library says which place is seen and
## what lies on top of it (native/places.h). Each painting is made once and kept; when there is time, also those of places where the player was never. If one is not
## ready when it should be seen the curtain waits for it (curtain.gd); if that takes too long the original's is shown in the same light, and then it changes softly.
## Lies over the picture and under the people, with the same coordinates. What there is to know of each place is in places.json: it was written by hand.

const ARCHIVE := "SCENE.RES"
const THINGS := "THINGS.RES"
const TABLE := "res://data/places/places.json"
const SIZE := Vector2i(640, 480)
## The paintings that are made are kept here, one small file for each place. Another number, and all are made again.
static var FOLDER := Home.painted("places")
static var FOLDER_OF_THINGS := Home.painted("things")
const VERSION := 1
const PAINTED := 3  # kept in memory, 26 MB each
const KEEP := 8  # places known
const REST := 6.0  # seconds at sea until the paintings go
const BLEND := 0.4  # seconds
const HOUR := 1.0  # seconds, when the time changes while one looks
const PRIORITY := -100  # after the people, who take the painter much less time
const SEEN := 1  # everybody waits for this one
const FIRST := 0  # where a new game begins
const SCROLLS := "res://data/papers/marks.webp"
const PAD := 8  # pixels of the place that are painted around a thing

## How dark a closed room is by night: with candles, and without.
const DARK_ROOM := 1.0
const DARK_ROOM_WITHOUT := 0.62
const CANDLES := 1.05  # how strong their light is
const HAZE := 0.45


class Place:
	extends RefCounted
	var number := -1
	var about := {}  # its part of places.json
	var pixels := PackedByteArray()  # as add_place() of the library wants them
	var source: Image  # what is painted
	var original: ImageTexture
	var marks: ImageTexture  # see place.gdshader
	var glow: ImageTexture
	var file := ""  # of the painting
	var painted: Texture2D
	var looked := false  # for that file
	var ready := 0.0  # how far the painting is blended in
	var job: Painter.Job
	var used := 0
	var things: Array[Thing] = []  # that the game may lay there


class Thing:
	extends RefCounted
	## The flag on the deck, or the bottle at the shipyard, with what is around it.
	var part := Rect2i()
	var source: Image
	var original: ImageTexture
	var file := ""  # as above
	var painted: Texture2D
	var ready := 0.0
	var job: Painter.Job


signal light_changed(values: Dictionary)  ## for the people: uniforms of place_light.gdshaderinc, or nothing

var scroll := Rect2()  ## the one with a name, on the picture, and its light
var scroll_light := Color.WHITE
var at_sea := false
var resting := false  ## no time to paint ahead
var only_near := false  ## or only what is near
var _game: Object
var _painter: Painter
var _table := {}
var _scenes: ResArchive  # its own, as a file cannot be used from two threads
var _things: ResArchive
var _places := {}  # number: Place
var _now: Place  # that is seen
var _thing: Thing  # that lies there
var _wanted := -1
var _clock := 0
var _task := -1  # another thread reads
var _reading: Place
var _saving := {}  # task: true
var _left := Kept.Left.new()  # numbers of places
var _ahead: Place  # one of them, while it is painted
var _hour := 12.0  # as it is shown
var _true_hour := 12
var _weather := 0
var _bright := 1.0
var _clouds := {}  # part: texture, of the weather
var _clouds_of := ""
var _clouds_coming := ""
var _files: Files  # of those that come
var _away := 0.0  # seconds since the game went to sea
var _front_image := Image.create_empty(SIZE.x, SIZE.y, false, Image.FORMAT_L8)
var _front := ImageTexture.create_from_image(_front_image)
var _covered := true
var _last := PackedByteArray()
var _sky := MeshInstance2D.new()  # the shader puts the corners in their place, and works out much of the sky only there
var _painting := ColorRect.new()
var _flames := Control.new()
var _scroll := Control.new()
var _scrolls := Files.new([SCROLLS])
var _top := TextureRect.new()


## `painter` may be null; then the original's paintings stay.
func _init(game: Object, painter: Painter) -> void:
	_game = game
	_painter = painter
	_table = JSON.parse_string(FileAccess.get_file_as_string(TABLE))
	var scenes := GameData.archive(ARCHIVE)
	if scenes:
		_scenes = ResArchive.open(scenes.path)
	var things := GameData.archive(THINGS)
	if things:
		_things = ResArchive.open(things.path)
	var there := Kept.all(FOLDER, VERSION)
	for number: String in _table:
		if painter and not there.has("%02d" % number.to_int()):
			_left.add(number.to_int(), number.to_int())
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	clip_contents = true
	_sky.mesh = NewSky._grid(32, 64, 0, 64)
	for part: Array in [[_sky, "sky"], [_painting, "place"], [_flames, "flame"], [_top, "place_front"]]:
		var node: CanvasItem = part[0]
		var made := ShaderMaterial.new()
		made.shader = load("res://shaders/%s.gdshader" % part[1])
		node.material = made
		if node is Control:
			node.mouse_filter = MOUSE_FILTER_IGNORE
			node.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		add_child(node)
	_scroll.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_scroll.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_scroll)
	move_child(_scroll, _top.get_index())
	_scroll.draw.connect(func() -> void:
		if scroll.has_area() and _scrolls.is_ready():
			NewPapers.draw_scroll(_scroll, _scrolls.take(SCROLLS), scroll.position, scroll.size.y))
	_give(_sky, "goes_on", 0.0)
	_flames.draw.connect(_draw_flames)
	_top.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_top.texture_filter = TEXTURE_FILTER_LINEAR
	_give(_top, "front", _front)
	_give(_sky, "rest", ImageTexture.create_from_image(Image.create_empty(320, 240, false, Image.FORMAT_L8)))
	_game.set_places(true)
	hide()


func _exit_tree() -> void:
	for task: int in _saving.keys() + ([_task] if _task != -1 else []):
		WorkerThreadPool.wait_for_task_completion(task)
	_saving.clear()
	_task = -1
	for place: Place in _places.values() + ([_ahead] if _ahead else []):
		_stop(place)
	light_changed.emit({})


static func _give(node: CanvasItem, name_: String, value: Variant) -> void:
	(node.material as ShaderMaterial).set_shader_parameter(name_, value)


## Takes what picture_place() of the library returns, and the picture it belongs to.
func show_place(data: PackedByteArray, picture: Texture2D) -> void:
	_top.texture = picture
	if data == _last:
		return
	_last = data
	var n: Array[int] = [-1, -1, _true_hour, _weather, 256, _weather, -1, 0, 0, 0, 0, 0, 0, 0, 0, 256, 256, 256]
	if data.size() >= 36:
		for i in 18:
			n[i] = data.decode_s16(2 * i)
	_wanted = n[0]
	_take_clouds(NewSky.WEATHERS[n[5]])
	var place: Place = _places.get(n[1])
	if place != _now:
		_now = place
		if place:
			_hour = n[2]
			_enter(place)
	_true_hour = n[2]
	_weather = n[3]
	_bright = n[4] / 256.0
	var thing: Thing = place.things[n[6]] if place and n[6] >= 0 and n[6] < place.things.size() else null
	if thing != _thing:
		_thing = thing
		_show_thing()
	_cover(Rect2i(n[7], n[8], n[9], n[10]), data.slice(36))
	scroll = Rect2(n[11], n[12], n[13], n[14])
	scroll_light = Color(n[15] / 256.0, n[16] / 256.0, n[17] / 256.0)
	_scroll.self_modulate = scroll_light
	_scroll.queue_redraw()
	_update()


## In which the game is.
func weather() -> String:
	return NewSky.WEATHERS[_weather]


## Whether nothing can be seen of the picture itself.
func covers() -> bool:
	return visible


## Whether the original's painting would be seen now, but not for long. See curtain.gd.
func waits() -> bool:
	if _now == null:
		return _scenes != null and _table.has(str(_wanted)) and not _places.has(_wanted)
	return _clouds.is_empty() or scroll.has_area() and not _scrolls.is_ready() or _painter and (_now.ready < 1 or _thing and _thing.ready < 1)


func _cover(part: Rect2i, front: PackedByteArray) -> void:
	if not part.has_area() and not _covered:
		return
	_front_image.fill(Color.BLACK)
	_covered = part.has_area() and front.size() == part.get_area()
	if _covered:
		_front_image.blit_rect(Image.create_from_data(part.size.x, part.size.y, false, Image.FORMAT_L8, front), Rect2i(Vector2i.ZERO, part.size), part.position)
	_front.update(_front_image)
	_top.visible = _covered


func _show_thing() -> void:
	_give(_painting, "thing_at", Vector4(_thing.part.position.x, _thing.part.position.y, _thing.part.size.x, _thing.part.size.y) if _thing else Vector4.ZERO)
	if _thing:
		_give(_painting, "thing", _thing.original)
		_give(_painting, "thing_painted", _thing.painted)
		_give(_painting, "thing_ready", _thing.ready)


## Another place is seen.
func _enter(place: Place) -> void:
	_clock += 1
	place.used = _clock
	place.ready = 1.0 if place.painted else 0.0
	var about := place.about
	_give(_painting, "original", place.original)
	_give(_painting, "marks", place.marks)
	_give(_painting, "glow", place.glow)
	_give(_painting, "painted", place.painted)
	var colours := PackedVector4Array()
	for c: Array in about.get("hills_like", []):
		colours.append(Vector4(c[0], c[1], c[2], c[3]) / 255)
	_give(_painting, "hills_count", colours.size())
	colours.resize(3)
	_give(_painting, "hills_like", colours)
	# The sky's own measures are for 160 pixels a side of 45 degrees.
	var focal: float = about.get("focal", 560)
	var horizon: float = about.get("horizon", 262)
	var measures := Vector2(160.0, 133.33) / focal
	_give(_sky, "picture", Vector2(SIZE) * measures)
	_give(_sky, "pixel_size", Vector2.ONE / measures)
	_give(_sky, "horizon", horizon * measures.y)
	_give(_sky, "heading", about.get("to", 270) / 360.0)
	_sky.visible = has_sky(about)
	_flames.queue_redraw()
	_forget_some()


static func has_sky(about: Dictionary) -> bool:
	return about.get("sky", "out") != "none"


static func is_room(about: Dictionary) -> bool:
	return about.get("sky", "out") != "out"


## The oldest ones go.
func _forget_some() -> void:
	var all := _places.values()
	all.sort_custom(func(a: Place, b: Place) -> bool: return a.used > b.used)
	var painted := 0
	for i in all.size():
		var place: Place = all[i]
		if place.painted:
			painted += 1
			if painted > PAINTED:
				place.painted = null
				place.looked = false
				place.ready = 0.0
		if i >= KEEP and place.number != _wanted and place != _now:
			_stop(place)
			_places.erase(place.number)


func _stop(place: Place) -> void:
	if place.job:
		_left.add(place.number, place.number)
	for one: RefCounted in [place] + place.things:
		if one.job:
			one.job.cancelled = true
			one.job = null


## The clouds of one weather, read in the background.
func _take_clouds(weather: String) -> void:
	if weather != _clouds_of and _clouds_coming.is_empty():
		_clouds_coming = weather
		_files = Files.new(NewSky.clouds_of(weather), true)
	if _clouds_coming.is_empty() or not _files.is_ready():
		return
	for part in NewSky.PARTS:
		_clouds[part] = _files.take(NewSky.CLOUDS % [_clouds_coming, part])
	_give(_sky, "clouds", _clouds["shape"])
	_clouds_of = _clouds_coming
	_clouds_coming = ""
	_files = null
	_update()  # the light in them belongs to them


## At sea nobody needs the paintings and their clouds; they are read again on the way back.
func _rest() -> void:
	if _clouds:
		_clouds.clear()
		_clouds_of = ""
		for part: String in ["clouds", "sun_light_a", "sun_light_b"]:
			_give(_sky, part, null)
		for part: String in ["original", "marks", "glow", "painted", "thing", "thing_painted"]:
			_give(_painting, part, null)
		for place: Place in _places.values():
			place.painted = null
			place.looked = false


func _process(delta: float) -> void:
	for task: int in _saving.keys():
		if WorkerThreadPool.is_task_completed(task):
			WorkerThreadPool.wait_for_task_completion(task)
			_saving.erase(task)
	if _task != -1 and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		_was_read(_reading)
	if _task == -1:
		_read_next()
	_away = _away + delta if at_sea and _now == null else 0.0
	if _away > REST:
		_rest()
		return
	_take_clouds(_clouds_coming if _clouds_coming else _clouds_of if _clouds_of else NewSky.WEATHERS[_weather])
	if _now == null:
		if visible:
			hide()
			light_changed.emit({})
		return
	if _clouds.is_empty():
		return
	var changed := not visible or not is_equal_approx(_hour, _true_hour)
	show()
	if not is_equal_approx(_hour, _true_hour):  # forward, unless the clock was put back
		var left := fposmod(_true_hour - _hour, 24.0)
		_hour = float(_true_hour) if left > 12 else fposmod(_hour + minf(left, delta * maxf(left, 1) / HOUR), 24.0)
	var more := 1.0 if Curtain.closed else delta / BLEND
	if Curtain.closed:
		for one: RefCounted in [_now, _thing]:
			if one and one.job:
				one.job.priority = SEEN
	if _now.painted and _now.ready < 1:
		_now.ready = minf(1, _now.ready + more)
		changed = true
	if _thing and _thing.painted and _thing.ready < 1:
		_thing.ready = minf(1, _thing.ready + more)
		_give(_painting, "thing_ready", _thing.ready)
	if _thing and _thing.painted == null and _thing.job == null and (_now.looked or _now.painted) and _painter:
		_paint_thing(_thing)
	if changed:
		_update()


## First the original of the place the game is in or goes to, then its painting.
func _read_next() -> void:
	if _scenes == null:
		return
	if _wanted >= 0 and not _places.has(_wanted) and _table.has(str(_wanted)):
		if _ahead and _ahead.number == _wanted:
			_add(_ahead)
			_ahead = null
		else:
			_read(_wanted)
		return
	var next: Place = _places.get(_wanted, _now)  # for a moment on the way out it is in no place
	if next == null or (next.painted == null and next.job == null):
		for other: Place in _places.values():
			_stop(other)
	if next == null or next.painted or next.job:
		_paint_ahead()
		return
	if not next.looked:
		_reading = next
		_task = WorkerThreadPool.add_task(_look.bind(next))
	elif _painter:
		_paint(next)


func _read(number: int) -> Place:
	_reading = Place.new()
	_reading.number = number
	_reading.about = _table[str(number)]
	_task = WorkerThreadPool.add_task(prepare.bind(_reading, _scenes, _things))
	return _reading


## The nearest of those that were not painted yet, when nobody else needs the painter.
func _paint_ahead() -> void:
	if _painter == null or resting or _ahead or _saving or not _painter.is_idle():
		return
	var number: Variant = _left.next(_near(), only_near)
	if number != null:
		_left.erase(number)
		if not _places.has(number):
			_ahead = _read(number)


func _near() -> int:
	return _wanted if _wanted >= 0 else FIRST


## Whether a place that is near has no painting yet.
func has_near_left() -> bool:
	return _ahead != null or _left.next(_near(), true) != null


func _was_read(place: Place) -> void:
	if place.pixels.is_empty():
		_table.erase(str(place.number))  # it is not as it should be: the original's picture stays
		if place == _ahead:
			_ahead = null
	elif place == _ahead:
		_paint(place, Painter.AHEAD)
	elif not _places.has(place.number):
		_add(place)
	elif place == _now:
		_give(_painting, "painted", place.painted)
		_show_thing()


func _add(place: Place) -> void:
	_places[place.number] = place
	_clock += 1
	place.used = _clock
	if place.job:
		place.job.priority = PRIORITY
	_game.add_place(place.number, place.pixels)
	_last = PackedByteArray()  # the library may have known it all the time, and tells the same again
	if _now == null:
		Curtain.ask()


func _paint(place: Place, priority := PRIORITY) -> void:
	place.job = _painter.paint(place.source.duplicate(), priority, has_sky(place.about))
	_left.erase(place.number)
	place.job.finished.connect(func() -> void:  # must not hold the job itself, or neither would ever be freed
		var job := place.job
		place.job = null
		_saving[WorkerThreadPool.add_task(Kept.write.bind(job.image, place.file))] = true
		if place == _ahead:
			_ahead = null
			return
		place.painted = job.texture
		if place == _now:
			_give(_painting, "painted", place.painted))


func _paint_thing(thing: Thing) -> void:
	thing.job = _painter.paint(thing.source.duplicate(), PRIORITY + 1, true)
	thing.job.finished.connect(func() -> void:
		_saving[WorkerThreadPool.add_task(Kept.write.bind(thing.job.image, thing.file))] = true
		thing.painted = thing.job.texture
		thing.job = null
		if thing == _thing:
			_give(_painting, "thing_painted", thing.painted))


## Reads the original's painting. Called by another thread.
static func prepare(place: Place, scenes: ResArchive, things: ResArchive) -> void:
	var name_ := "scene%02d" % place.number
	var entry := scenes.find(name_ + ".bkg")
	var colours := NewPeople.palette(scenes, name_)
	var data := scenes.read(entry) if entry else PackedByteArray()
	if data.size() < 4 or colours.is_empty():
		return
	var pixels := SpriteImage.decode(data).pixels if SpriteImage.is_sprite(data) else data.slice(4)
	if pixels.size() < SIZE.x * SIZE.y:
		return
	pixels.resize(SIZE.x * SIZE.y)
	var words := PackedInt32Array()
	for c in colours:
		words.append(c.to_abgr32())
	if has_sky(place.about):
		words[0] = 0
	place.source = _coloured(pixels, SIZE, words)
	place.original = ImageTexture.create_from_image(place.source)
	place.marks = ImageTexture.create_from_image(marks_of(place.about))
	place.glow = ImageTexture.create_from_image(glow_of(place.about))
	place.file = Kept.file_of(FOLDER, VERSION, "%02d" % place.number, place.source.get_data())
	place.pixels = pixels.duplicate()
	for about: Array in place.about.get("things", []):  # name in THINGS.RES, and where the game draws it
		var found := things.find(about[0]) if things else null
		var sprite := SpriteImage.decode(things.read(found)) if found else null
		var here := Rect2i(about[1], about[2], sprite.width, sprite.height) if sprite else Rect2i()
		if not here.has_area() or not Rect2i(Vector2i.ZERO, SIZE).encloses(here):
			break
		var head := PackedByteArray()
		head.resize(8)
		for i in 4:
			head.encode_u16(2 * i, [here.position.x, here.position.y, here.size.x, here.size.y][i])
		place.pixels += head + sprite.pixels
		var thing := Thing.new()
		thing.part = here.grow(PAD).intersection(Rect2i(Vector2i.ZERO, SIZE))
		var with := PackedByteArray()
		for y in range(thing.part.position.y, thing.part.end.y):
			for x in range(thing.part.position.x, thing.part.end.x):
				var at := Vector2i(x, y) - here.position
				var c := sprite.pixels[at.y * here.size.x + at.x] if here.has_point(Vector2i(x, y)) else 0
				with.append(c if c else pixels[y * SIZE.x + x])
		thing.source = _coloured(with, thing.part.size, words)
		thing.original = ImageTexture.create_from_image(thing.source)
		thing.file = Kept.file_of(FOLDER_OF_THINGS, VERSION, "%02d-%d" % [place.number, place.things.size()], thing.source.get_data())
		place.things.append(thing)


static func _coloured(pixels: PackedByteArray, size_: Vector2i, words: PackedInt32Array) -> Image:
	var out := PackedInt32Array()
	out.resize(pixels.size())
	for i in pixels.size():
		out[i] = words[pixels[i]]
	return Image.create_from_data(size_.x, size_.y, false, Image.FORMAT_RGBA8, out.to_byte_array())


## The paintings, if they were made before. Called by another thread.
static func _look(place: Place) -> void:
	for thing in place.things:
		if thing.painted == null:
			thing.painted = _kept(thing.file, thing.source.get_size())
	place.painted = _kept(place.file, SIZE)
	place.looked = true


static func _kept(file: String, size_: Vector2i) -> Texture2D:
	var image := Kept.read(file, size_ * Painter.SCALE)
	if image == null:
		return null
	image.generate_mipmaps()
	return Files.upload(image)


## Red: far hills. Green: windows with a lamp behind them, most in the middle. Blue: how bright what is lit there is in the painting, see place.gdshader.
## Alpha: nothing on windows of a room that the day shines through.
static func marks_of(about: Dictionary) -> Image:
	var parts := [about.get("hills", []), about.get("windows", []), about.get("panes", [])]
	if parts.all(func(one: Array) -> bool: return one.is_empty()):
		var none := Image.create_empty(1, 1, false, Image.FORMAT_RGBA8)
		none.fill(Color.BLACK)
		return none
	var image := Image.create_empty(SIZE.x * 2, SIZE.y * 2, false, Image.FORMAT_RGBA8)
	image.fill(Color.BLACK)
	for area: Array in parts[0]:  # the first number says how much
		_fill(image, area.slice(1), 2, func(_y: float) -> Color: return Color(HAZE * area[0], 0, 0))
	for area: Array in parts[1]:
		var corners := area.slice(1)
		var middle := 0.0
		for i in range(1, corners.size(), 2):
			middle += corners[i] * 2.0 / corners.size()
		_fill(image, corners, 2, func(y: float) -> Color:
			var light := 0.45 + 0.55 * exp(-pow((y - middle - 4) / 26, 2))
			return Color(0, light, light * (0.5 + area[0] / 2)))
	for area: Array in parts[2]:
		_fill(image, area, 2, func(_y: float) -> Color: return Color(0, 0, 0, 0))
	image.resize(SIZE.x, SIZE.y, Image.INTERPOLATE_BILINEAR)
	return image


## The light around the windows.
static func glow_of(about: Dictionary) -> Image:
	var image := Image.create_empty(160, 120, false, Image.FORMAT_L8)
	for area: Array in about.get("windows", []):
		_fill(image, area.slice(1), 0.25, func(_y: float) -> Color: return Color.WHITE)
	if about.has("windows"):
		image.resize(40, 30, Image.INTERPOLATE_TRILINEAR)
		image.resize(160, 120, Image.INTERPOLATE_CUBIC)
	return image


## Fills a polygon x, y, x, y ... of the 640x480 pixels, row by row.
static func _fill(image: Image, area: Array, scale_: float, colour: Callable) -> void:
	for y in image.get_height():
		var line := (y + 0.5) / scale_
		var cuts := PackedFloat32Array()
		for i in range(0, area.size(), 2):
			var a := Vector2(area[i], area[i + 1])
			var b := Vector2(area[(i + 2) % area.size()], area[(i + 3) % area.size()])
			if (a.y <= line) != (b.y <= line):
				cuts.append(a.x + (line - a.y) / (b.y - a.y) * (b.x - a.x))
		cuts.sort()
		for i in range(0, cuts.size() - 1, 2):
			var from := roundi(cuts[i] * scale_)
			image.fill_rect(Rect2i(from, y, roundi(cuts[i + 1] * scale_) - from, 1), colour.call(line))


## From dusk till dawn, as the lanterns of the ships.
static func lamp_light(hour: float) -> float:
	return 1.0 - smoothstep(5.6, 6.0, hour) if hour < 12 else smoothstep(19.6, 20.0, hour)


## The light in a place: uniforms of place_light.gdshaderinc, and a few more for its painting.
static func light_of(about: Dictionary, look: Dictionary, hour: float, bright: float) -> Dictionary:
	var deck := _vector(look["deck"])
	var top := _vector(look["top"])
	var low := _vector(look["low"])
	var day := (deck.x + deck.y + deck.z) / 3
	var values := {fade = bright, horizon_light = low, lamp = lamp_light(hour), pane_light = deck * 0.89 + low * 0.15}
	var candles: Array = about.get("candles", [])
	var lamps := PackedVector4Array()
	if is_room(about):
		var grey := Vector3.ONE * (0.2126 * deck.x + 0.7152 * deck.y + 0.0722 * deck.z)
		var room := deck.lerp(grey, 0.5)
		room = Vector3.ONE * 0.1 + 0.9 * Vector3(pow(room.x, 0.9), pow(room.y, 0.9), pow(room.z, 0.9))
		room = Vector3.ONE.lerp(room, about.get("dark", DARK_ROOM if candles else DARK_ROOM_WITHOUT))
		values.bright_light = room
		values.dark_light = room
		day = (room.x + room.y + room.z) / 3
	else:
		var shade := deck * (1 - 0.35 * (1 - day)) + (top - Vector3.ONE * (top.x + top.y + top.z) / 3) * 0.55 * (1 - day)
		values.bright_light = Vector3.ONE.lerp(deck, about.get("dark", 1.0))
		values.dark_light = Vector3.ONE.lerp(shade, about.get("dark", 1.0))
	for group: Array in candles:
		lamps.append(Vector4(group[0], group[1], group[2], CANDLES * (1 - 0.6 * day) * values.lamp))
	values.lamp_count = lamps.size() if values.lamp > 0 else 0
	lamps.resize(6)
	values.lamps = lamps
	return values


static func _vector(c: Color) -> Vector3:
	return Vector3(c.r, c.g, c.b)


func _update() -> void:
	if _now == null or _clouds.is_empty():
		return
	var look := NewSky.colours_at(_hour, 1.0 if _weather >= 4 else 0.0)
	var values := light_of(_now.about, look, _hour, _bright)
	for name_: String in values:
		_give(_painting, name_, values[name_])
	_give(_painting, "ready", smoothstep(0, 1, _now.ready))
	_flames.visible = values.lamp_count > 0
	_give(_flames, "fade", _bright)
	_give(_flames, "burning", values.lamp)
	if _sky.visible:
		_light_sky(look)
	values.in_place = true
	light_changed.emit(values)


## As in new_sky.gd, for an hour that stands still.
func _light_sky(look: Dictionary) -> void:
	var night := _hour >= 21.5 or _hour < 4.7
	for part in NewSky.COLOURS:
		_give(_sky, part, _vector(look[part]))
	for part in NewSky.NUMBERS:
		_give(_sky, part, look[part])
	var disc: Color = look["disc"]
	disc = disc * (1.0 - smoothstep(4.3, 4.7, _hour) if _hour < 12 else smoothstep(21.5, 21.9, _hour)) if night else (Color.BLACK if _hour < 5.2 or _hour > 21 else disc)
	_give(_sky, "disc", _vector(disc))
	var hours := NewSky.SUN_HOURS
	var first := NewSky.MOON
	var second := 0
	var between := smoothstep(4.3, 5.2, _hour)
	if _hour > hours[-1]:
		second = hours.size() - 1
		between = 1.0 - smoothstep(21.0, 21.9, _hour)
	elif _hour >= hours[0]:
		first = maxi(hours.bsearch(_hour, false) - 1, 0)
		second = mini(first + 1, hours.size() - 1)
		between = clampf((_hour - hours[first]) / maxf(hours[second] - hours[first], 0.01), 0, 1)
	for side: Array in [["a", first], ["b", second]]:
		_give(_sky, "sun_light_" + side[0], _clouds["sun_%d" % (side[1] / 3)])
		_give(_sky, "channel_" + side[0], Vector3(1 if side[1] % 3 == 0 else 0, 1 if side[1] % 3 == 1 else 0, 1 if side[1] % 3 == 2 else 0))
	_give(_sky, "between", between)
	var moon := NewSky._way(NewSky.MOON_AT.x, NewSky.MOON_AT.y)
	_give(_sky, "sun", moon if night else moon.slerp(NewSky._sun_at(_hour), smoothstep(4.7, 5.2, _hour) * (1.0 - smoothstep(21.0, 21.5, _hour))))
	_give(_sky, "moon", 1.0 if night else 0.0)
	_give(_sky, "bright", _bright)


## The candles that burn by night. In the table are the middle and the reach of their light, how high the flames are, and where the wicks are.
func _draw_flames() -> void:
	if _now == null:
		return
	var number := 0
	for group: Array in _now.about.get("candles", []):
		for i in range(4, group.size() - 1, 2):
			var size_: float = group[3] * 2
			_flames.draw_texture_rect(_white(), Rect2(group[i] - size_ / 2, group[i + 1] - size_ * 0.75, size_, size_), false, Color(number / 255.0, 0, 0))
			number += 1


static func _white() -> Texture2D:
	if _dot == null:
		var image := Image.create_empty(1, 1, false, Image.FORMAT_L8)
		image.fill(Color.WHITE)
		_dot = ImageTexture.create_from_image(image)
	return _dot


static var _dot: Texture2D
