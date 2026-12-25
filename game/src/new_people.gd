class_name NewPeople
extends Control
## The people of the towns, rooms and the deck, painted anew: figures, portraits and the glass behind the words. The library takes the original's out of the
## picture (native/people.h) and says where they were. Each picture is made once from the player's own PERSON.RES on the graphics card (painter.gd) and kept; when there
## is time, also those that nobody has seen yet. If one is not ready when it should be seen, the curtain waits for it (curtain.gd); if that takes too long the original's
## stays where it is, and then the new one is blended over it. Lies over the picture, with the same coordinates.

const ARCHIVE := "PERSON.RES"
const SCENES := "SCENE.RES"
## A picture in this folder, named as in PERSON.RES (such as pers4521.webp), is used instead of the painted one: with the same proportions, in the colours of the day,
## and see-through where the original has nothing or the flat colour behind a head. Any size will do; four times that of the original is right.
const OWN := "res://data/people/%s.webp"
const FRAME := "res://data/people/frame.webp"
## In half of the places the original's palette makes the hero's face brown and dull. With this it is the same everywhere, the one of the scene below.
const HERO_ALWAYS_BRIGHT := true
const BRIGHT_HERO := "hero45"

const PORTRAIT := Vector2i(112, 142)
const WOOD := 6  # width of the frame
const PAD := 8  # added around a figure, for its soft edge
const BLEND := 0.3  # seconds
const KEEP := 40  # pictures, also of the places before
static var FOLDER := Home.painted("people")  # for those that are made
const MOST_COLOUR := 0.3  # how far red, green and blue of the light may be apart beside a new place, see calm()
const VERSION := 1  # another number, and all are made again
enum Kind { FIGURE, PORTRAIT, GLASS }


class Picture:
	extends RefCounted
	## One of PERSON.RES. `texture` is null until it is made.
	var size := Vector2i.ZERO  # of the original's
	var sprite := PackedByteArray()  # as add_person() of the library wants it
	var source: Image  # what is painted; null if there is no need
	var file := ""  # of the painting
	var backdrop := -1  # the colour behind a head
	var texture: Texture2D
	var pad := 0
	var job: Painter.Job
	var shown := 0.0  # how far it is blended in
	var told := false  # the library knows that it is ready
	var used := 0


class Layer:
	extends Control
	## One figure, portrait or glass.
	var kind := Kind.FIGURE
	var picture: Picture
	var part := Rect2()
	var tint := Color.WHITE
	var behind := Color.BLACK
	var _frame: Texture2D
	var _in_place := false  # with a light of its own

	func _init(frame: Texture2D, front: Texture2D) -> void:
		_frame = frame
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		var made := ShaderMaterial.new()
		made.shader = load("res://shaders/people.gdshader")
		made.set_shader_parameter("front", front)
		material = made
		set_notify_transform(true)

	func set_light(values: Dictionary) -> void:
		var made := material as ShaderMaterial
		for name_: String in values:
			made.set_shader_parameter(name_, values[name_])
		if values.is_empty():
			made.set_shader_parameter("in_place", false)
		if _in_place == values.is_empty():
			_in_place = not _in_place
			queue_redraw()

	func _notification(what: int) -> void:
		if what == NOTIFICATION_TRANSFORM_CHANGED or what == NOTIFICATION_ENTER_TREE:
			NewWords.place(self)

	func _draw() -> void:
		(material as ShaderMaterial).set_shader_parameter("figure", kind == Kind.FIGURE)  # also for the glass: another time a figure may have been in this layer
		if kind == Kind.GLASS:
			# Half the colour of the glass and half of what is behind it, and a line around it.
			draw_rect(part, Color(tint, 0.5))
			draw_rect(part.grow(-0.5), tint, false, 1.0)
			return
		if picture == null or picture.texture == null:
			return
		modulate.a = picture.shown
		var light := NewPeople.calm(tint) if _in_place else tint
		if kind == Kind.PORTRAIT:
			draw_rect(part.grow(-WOOD / 2.0), behind * Color(light.r / maxf(tint.r, 0.01), light.g / maxf(tint.g, 0.01), light.b / maxf(tint.b, 0.01)))
		draw_texture_rect(picture.texture, part.grow(picture.pad), false, light)
		if kind == Kind.PORTRAIT:
			draw_texture_rect(_frame, part, false, light)


## From three to six in the morning the original makes everything deep blue. The new places have no such hour, and beside them a face is not to be blue either.
static func calm(tint: Color) -> Color:
	var most := maxf(tint.r, maxf(tint.g, tint.b)) - minf(tint.r, minf(tint.g, tint.b))
	var grey := (tint.r + tint.g + tint.b) / 3
	return tint if most <= MOST_COLOUR else Color(grey, grey, grey).lerp(tint, MOST_COLOUR / most)


var _game: Object
var _painter: Painter
var _frame: Texture2D = load(FRAME)
var _front_image := Image.create_empty(640, 480, false, Image.FORMAT_RG8)
var _front := ImageTexture.create_from_image(_front_image)
var _covered := false
var _pictures := {}  # name in PERSON.RES: Picture
var _layers: Array[Layer] = []
var _last := PackedByteArray()
var _cast := PackedStringArray()
var _clock := 0
# The files are read by another thread, all that are wanted at once.
var _task := -1
var _reading: Dictionary[String, Picture] = {}
var _people: ResArchive  # its own, as a file cannot be used from two threads
var _scenes: ResArchive
var _bright: Array[Color] = []  # the colours of the hero's scene
var _light := {}  # of the place they are in, see new_places.gd
var resting := false  ## no time to paint ahead
var only_near := false  ## or only those who live here
var _left := Kept.Left.new()  # names of those that were not painted yet
var _ahead: Picture  # one of them, while it is painted
var _saving: Array[int] = []  # tasks


## `painter` may be null; then there are only the pictures of the folder above.
func _init(game: Object, painter: Painter) -> void:
	_game = game
	_painter = painter
	var people := GameData.archive(ARCHIVE)
	var scenes := GameData.archive(SCENES)
	if people and scenes:
		_people = ResArchive.open(people.path)
		_scenes = ResArchive.open(scenes.path)
	_bright = palette(scenes, BRIGHT_HERO)
	if _people and painter:
		_look_for_left()
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_game.set_people(true)


func _exit_tree() -> void:
	if _task != -1:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	for task in _saving:
		WorkerThreadPool.wait_for_task_completion(task)
	if _ahead and _ahead.job:
		_ahead.job.cancelled = true
	for name_: String in _pictures.keys():
		_forget(name_)


## Whether the original's picture of somebody would be seen now, but not for long. See curtain.gd.
func waits() -> bool:
	if _people == null:
		return false
	for name_ in _cast:
		if not _pictures.has(name_):
			return true
	return _layers.any(func(layer: Layer) -> bool: return layer.visible and layer.picture and not layer.picture.told and (layer.picture.texture or layer.picture.job))


## Takes what picture_people() of the library returns.
func show_people(data: PackedByteArray) -> void:
	if data == _last:
		return
	_last = data
	var count := 0
	var cast := PackedStringArray()
	if data.size() >= 780:
		var n: Array[int] = []
		for i in 6:
			n.append(data.decode_u16(2 * i))
		count = n[0]
		var at := 780
		for i in n[1]:
			cast.append(data.slice(at, at + 12).get_string_from_ascii())
			at += 12
		for i in count:
			_place(i, data, at)
			at += 32
		_cover(Rect2i(n[2], n[3], n[4], n[5]), data.slice(at))
	for i in range(count, _layers.size()):
		_layers[i].hide()
	if cast != _cast:
		_cast = cast
		_wish()


## The light in the new painting of a place falls on the figures too: uniforms of place_light.gdshaderinc. Without any they have that of the original's picture.
func set_light(values: Dictionary) -> void:
	_light = values
	for layer in _layers:
		layer.set_light(values)


## Whether this person belongs to the place that is shown. Their pictures have a digit after the name.
func has(person: String) -> bool:
	for name_ in _cast:
		if name_.begins_with(person):
			return true
	return false


func _place(i: int, data: PackedByteArray, at: int) -> void:
	if i == _layers.size():
		var made := Layer.new(_frame, _front)
		(made.material as ShaderMaterial).set_shader_parameter("layer", i)
		made.set_light(_light)
		_layers.append(made)
		add_child(made)
	var name_ := data.slice(at, at + 12).get_string_from_ascii()
	var n: Array[int] = []
	for k in 9:
		n.append(data.decode_u16(at + 12 + 2 * k))
	var layer := _layers[i]
	layer.kind = n[0] as Kind
	layer.part = Rect2(n[1], n[2], n[3], n[4])
	layer.picture = _pictures.get(name_)
	if layer.kind == Kind.GLASS:
		layer.tint = Color8(n[5], n[6], n[7])
		layer.modulate.a = 1
	else:
		layer.tint = Color(n[5] / 256.0, n[6] / 256.0, n[7] / 256.0)
		if layer.picture and layer.picture.backdrop >= 0:
			var c := 12 + 3 * layer.picture.backdrop
			layer.behind = Color8(data[c], data[c + 1], data[c + 2])
			if is_bright(name_):
				layer.behind = _bright[layer.picture.backdrop] * layer.tint
	layer.show()
	layer.queue_redraw()


func _cover(part: Rect2i, bits: PackedByteArray) -> void:
	if not part.has_area() and not _covered:
		return
	_front_image.fill(Color(0, 0, 0))
	_covered = part.has_area() and bits.size() == part.get_area() * 2
	if _covered:
		_front_image.blit_rect(Image.create_from_data(part.size.x, part.size.y, false, Image.FORMAT_RG8, bits), Rect2i(Vector2i.ZERO, part.size), part.position)
	_front.update(_front_image)


## The cast has changed: the pictures that can be seen first are made first, and the oldest are dropped.
func _wish() -> void:
	_clock += 1
	for i in _cast.size():
		var picture: Picture = _pictures.get(_cast[i])
		if picture:
			picture.used = _clock
			if picture.job:
				picture.job.priority = -i
	var names := _pictures.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return _pictures[a].used < _pictures[b].used)
	for name_: String in names:
		var picture: Picture = _pictures[name_]
		if picture.used < _clock and (_pictures.size() > KEEP or picture.job):
			_forget(name_)


func _forget(name_: String) -> void:
	var picture: Picture = _pictures[name_]
	if picture.job:
		picture.job.cancelled = true
		picture.job = null
		_left.add(_shown_for(name_), _place_of(name_))
	_pictures.erase(name_)
	_game.forget_person(name_)


func _process(delta: float) -> void:
	if _task != -1 and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		for name_ in _reading:
			_start(name_, _reading[name_])
	for task: int in _saving.duplicate():
		if WorkerThreadPool.is_task_completed(task):
			WorkerThreadPool.wait_for_task_completion(task)
			_saving.erase(task)
	if _task == -1:
		_fetch()
	if _task == -1:
		_paint_ahead()
	for name_: String in _pictures:
		var picture: Picture = _pictures[name_]
		if picture.texture == null or picture.told:
			continue
		var seen := false
		for layer in _layers:
			if layer.visible and layer.picture == picture:
				seen = true
				layer.queue_redraw()
		picture.shown = minf(1, picture.shown + delta / BLEND) if seen and not Curtain.closed else 1.0
		if picture.shown >= 1:
			picture.told = true
			_game.person_ready(name_, true)
			Curtain.ask()


func _fetch() -> void:
	if _people == null or _scenes == null:
		return
	_reading = {}
	for name_ in _cast:
		if not _pictures.has(name_):
			_reading[name_] = Picture.new()
			if ResourceLoader.exists(OWN % _shown_for(name_)):
				_reading[name_].texture = load(OWN % _shown_for(name_))
	if _reading:
		_task = WorkerThreadPool.add_task(func() -> void:
			for name_ in _reading:
				prepare(_reading[name_], name_, _shown_for(name_), _people, _scenes))


static func _shown_for(name_: String) -> String:
	return BRIGHT_HERO if is_bright(name_) else name_


## The one that is nearest to the place the player is in, when nobody else needs the painter. The first digits of a name are the number of the place.
func _paint_ahead() -> void:
	if _painter == null or resting or _ahead or _saving or not _painter.is_idle():
		return
	var name_: Variant = _left.next(_near(), only_near)
	if name_ == null:
		return
	_left.erase(name_)
	_ahead = Picture.new()
	_reading = {name_: _ahead}
	_task = WorkerThreadPool.add_task(prepare.bind(_ahead, name_, name_, _people, _scenes))


func _near() -> int:
	return _place_of(_cast[-1]) if _cast else NewPlaces.FIRST


## Whether somebody who lives near has no painting yet.
func has_near_left() -> bool:
	return _ahead != null or _left.next(_near(), true) != null


static func _place_of(name_: String) -> int:
	return name_.lstrip("abcdefghijklmnopqrstuvwxyz").left(2).to_int()


## The hero, who is the same everywhere, and all others.
func _look_for_left() -> void:
	var there := Kept.all(FOLDER, VERSION)
	for entry in _people.entries:
		var name_ := entry.name.to_lower()
		if name_.begins_with("pers") and name_.length() == 8 or name_ == BRIGHT_HERO:
			if not there.has(name_) and not ResourceLoader.exists(OWN % name_):
				_left.add(name_, NewPlaces.FIRST if name_ == BRIGHT_HERO else _place_of(name_))


func _paint(picture: Picture, priority: int) -> void:
	picture.job = _painter.paint(picture.source, priority, true)
	picture.job.finished.connect(func() -> void:
		_saving.append(WorkerThreadPool.add_task(Kept.write.bind(picture.job.image, picture.file)))
		picture.texture = picture.job.texture
		picture.job = null
		picture.source = null
		if picture == _ahead:
			_ahead = null
		_last = PackedByteArray())


func _start(name_: String, picture: Picture) -> void:
	if picture == _ahead:
		if picture.source:
			_paint(picture, Painter.AHEAD)
		else:
			_ahead = null
		return
	if not name_ in _cast:
		return
	picture.used = _clock
	_pictures[name_] = picture
	_last = PackedByteArray()  # its layer does not know it yet
	if picture.sprite.is_empty():
		return
	_left.erase(_shown_for(name_))
	_game.add_person(name_, picture.sprite)
	Curtain.ask()
	if picture.texture or _painter == null:
		return
	if is_bright(name_):  # made for another place already
		for other: String in _pictures:
			if is_bright(other) and _pictures[other].texture:
				picture.texture = _pictures[other].texture
				return
	if _ahead and _ahead.job and _ahead.file == picture.file:
		_ahead.job.cancelled = true
		_ahead = null
	_paint(picture, -_cast.find(name_))


## Reads the original's picture, and the painting, or makes the one to be painted. Called by another thread. shown: the name of the picture that takes its place.
static func prepare(picture: Picture, name_: String, shown: String, people: ResArchive, scenes: ResArchive, anew := false) -> void:
	var original := _sprite(people, name_)
	var from := original if shown == name_ else _sprite(people, shown)
	var colours := palette(scenes, shown)
	if original == null or from == null or colours.is_empty():
		return
	picture.size = Vector2i(original.width, original.height)
	picture.sprite.resize(4)
	picture.sprite.encode_u16(0, original.width)
	picture.sprite.encode_u16(2, original.height)
	picture.sprite.append_array(original.pixels)
	var size := Vector2i(from.width, from.height)
	var portrait := size == PORTRAIT and is_portrait(shown)
	picture.pad = 0 if portrait or picture.texture else PAD
	if picture.texture == null and not anew:
		picture.file = Kept.file_of(FOLDER, VERSION, shown, from.pixels + var_to_bytes(colours))
		var kept := Kept.read(picture.file, (size + Vector2i.ONE * 2 * picture.pad) * Painter.SCALE)
		if kept:
			kept.generate_mipmaps()
			picture.texture = Files.upload(kept)
	if portrait:
		var pixels := under_frame(from.pixels)
		picture.backdrop = most_common(pixels.slice(7 * size.x, 13 * size.x))
		if picture.texture:
			return
		picture.source = _coloured(cut_out(pixels, picture.backdrop), size, colours)
		return
	if picture.texture:
		return
	var one := _coloured(from.pixels, size, colours)
	picture.source = Image.create_empty(size.x + 2 * PAD, size.y + 2 * PAD, false, Image.FORMAT_RGBA8)
	picture.source.blit_rect(one, Rect2i(Vector2i.ZERO, size), Vector2i(PAD, PAD))


static func is_bright(name_: String) -> bool:
	return HERO_ALWAYS_BRIGHT and name_.begins_with("hero")


## heroSS, and persSSK1 for the person K of the scene SS; persSSK0 is the figure.
static func is_portrait(name_: String) -> bool:
	return name_.begins_with("hero") or name_.ends_with("1")


static func _sprite(people: ResArchive, name_: String) -> SpriteImage:
	var entry := people.find(name_) if people else null
	return SpriteImage.decode(people.read(entry)) if entry else null


## The colours of the scene a picture belongs to, by day.
static func palette(scenes: ResArchive, name_: String) -> Array[Color]:
	var out: Array[Color] = []
	var digits := name_.lstrip("abcdefghijklmnopqrstuvwxyz")
	var entry := scenes.find("scene%s.pal" % digits.left(2)) if scenes else null
	var data := scenes.read(entry) if entry else PackedByteArray()
	if data.size() < 768:
		return out
	data = data.slice(data.size() - 768)
	for i in 256:
		out.append(Color(data[3 * i] / 63.0, data[3 * i + 1] / 63.0, data[3 * i + 2] / 63.0))
	return out


static func _coloured(pixels: PackedByteArray, size: Vector2i, colours: Array[Color]) -> Image:
	var words := PackedInt32Array()
	for c in colours:
		words.append(c.to_abgr32())
	words[0] = 0
	var out := PackedInt32Array()
	out.resize(pixels.size())
	for i in pixels.size():
		out[i] = words[pixels[i]]
	return Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, out.to_byte_array())


## The painting goes on under the frame, so that the network does not see the wood. One pixel more, as the frame of pers6631 is wider.
static func under_frame(pixels: PackedByteArray) -> PackedByteArray:
	var w := PORTRAIT.x
	var h := PORTRAIT.y
	var edge := WOOD + 1
	var out := PackedByteArray()
	for y in h:
		var from := clampi(y, edge, h - edge - 1) * w
		var row := pixels.slice(from, from + w)
		for x in edge:
			row[x] = row[edge]
			row[w - 1 - x] = row[w - 1 - edge]
		out.append_array(row)
	return out


static func most_common(pixels: PackedByteArray) -> int:
	var best := 0
	for c in 256:
		if pixels.count(c) > pixels.count(best):
			best = c
	return best


## Takes the flat colour behind a person away: all that is joined to the edge, and other good-sized pieces of it, as between arm and body. The person
## may have a few dots of that colour too, and these stay.
static func cut_out(pixels: PackedByteArray, colour: int) -> PackedByteArray:
	var w := PORTRAIT.x
	var h := PORTRAIT.y
	var out := pixels.duplicate()
	var next: Array[int] = []
	for x in w:
		next.append(x)
	for y in h:
		next.append_array([y * w, y * w + w - 1])
	_flood(out, colour, next)
	# Where nearly all of the 5x5 pixels around are of it.
	var piece: Array[int] = []
	for y in range(2, h - 2):
		var row := y * w
		for x in range(2, w - 2):
			if out[row + x] != colour:
				continue
			var n := 0
			for j in range(-2, 3):
				for i in range(-2, 3):
					n += int(out[row + j * w + x + i] == colour)
			if n >= 23:
				piece.append(row + x)
	_flood(out, colour, piece)
	return out


static func _flood(pixels: PackedByteArray, colour: int, next: Array[int]) -> void:
	var w := PORTRAIT.x
	while next:
		var i: int = next.pop_back()
		if pixels[i] != colour:
			continue
		pixels[i] = 0
		var x := i % w
		if x > 0:
			next.append(i - 1)
		if x < w - 1:
			next.append(i + 1)
		if i >= w:
			next.append(i - w)
		if i + w < pixels.size():
			next.append(i + w)
