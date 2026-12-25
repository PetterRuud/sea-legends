class_name NewFilms
extends Control
## The films of the original while they are played: their words, and with "New graphics" the pictures made sharp on this computer. The game goes on as always, with its clock,
## sound and keys, and says which picture it shows. The library reads the same film from the player's files a little ahead and takes out the dots of the 256 colours
## (native/films.h); then the network of repaint.gd redraws what changed, a few layers of it for each picture of the screen, so that nothing stutters. A picture that is not
## ready in time is shown without the network.

const AHEAD := 8  # pictures that are redrawn before they are shown
const SOON := 23  # the first picture of the next part, such as the next page of the book, is wanted so many pictures before
const SHARE := 0.5  # of the time between two pictures of the screen is for the network
const LEAD := 4  # after one that came too late, the network goes on this many pictures later
const LATE := 4  # so many in one film, and it only does those that stay
const STAYS := 400.0  # milliseconds
const WHOLE := Rect2i(0, 0, 320, 400)
## Where the camera of a cartoon moves and nothing goes in front of it, there are pictures in between: the first picture, how many steps, and the first one of them in moves.bin,
## see art/film_moves.py. -1: the zoom of UNCLE, which is the same everywhere.
const MOVES := {"TEMPLE0": [11, 24, 0], "TEMPLE1": [11, 24, 0], "TEMPLE2": [11, 24, 0], "DWARF0": [20, 16, 0], "DWARF1": [11, 24, 0], "DWARF2": [11, 24, 0],
	"UNCLE0": [362, 24, -1], "UNCLE1": [362, 24, -1], "UNCLE2": [362, 24, -1]}
const WAYS := Vector2i(80, 100)  # places of a step in moves.bin

## A redrawn picture on the graphics card.
class Slot:
	var size: Vector2i
	var texture := Texture2DRD.new()

var facts := {}  # of this film: times, cues and lines, see native/films.h
var film := ""  # its name, as START0
var number := 0  # of the picture that is shown, from 1; 0 before the first
var time := 0.0  # milliseconds since the film began
var paused := false:
	set(on):
		paused = on
		if _credits:
			_credits.pause(on)
var made := {}  # for the tests: how many pictures were shown "sharp", "soft" and not at all ("none")

var _game: Object
var _draw_new := false
var _titles: Subtitles
var _book: NewBook
var _credits: NewCredits
var _parts: Array[Dictionary] = []  # what is needed of the film: first and last picture and the rectangle
var _picture := TextureRect.new()
var _speed := INF  # milliseconds of the network for 1000 pixels
var _repaint: Repaint
var _rd: RenderingDevice
var _ready_slots := {}  # number of a picture -> its Slot; pictures that are the same share one
var _slots: Array[Slot] = []
var _soft := {}  # for each part of the film the number and texture of the picture without the network that was needed last
var _counted := 0
var _job := {}  # the picture the network works on: number, steps, and how many of them are done
var _in_result := 0  # the picture that is in the network's result
var _from := 0  # the network does nothing before this picture
var _late := 0
var _ways := PackedByteArray()  # moves.bin
var _way := ImageTexture.new()  # one step of it
var _way_of := -1
var _moving := ShaderMaterial.new()


## `draw_new`: with new pictures. Without, only the subtitles are shown.
func _init(game: Object, draw_new: bool, titles: bool) -> void:
	_game = game
	_draw_new = draw_new
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_preset(PRESET_FULL_RECT)
	_picture.set_anchors_preset(PRESET_FULL_RECT)
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	_picture.mouse_filter = MOUSE_FILTER_IGNORE
	_picture.hide()
	add_child(_picture)
	_moving.shader = load("res://shaders/film_move.gdshader")
	if draw_new:
		_book = NewBook.new(self)
		add_child(_book)
		_game.set_letters(FileAccess.get_file_as_bytes("res://data/book/letters.bin"))
		_credits = NewCredits.new(_game)
		add_child(_credits)
		_rd = RenderingServer.get_rendering_device()
		if _rd:
			_speed = Repaint.measure()
	if titles:
		_titles = Subtitles.new()
		add_child(_titles)


## Whether it does just this.
func is_for(draw_new: bool, titles: bool) -> bool:
	return draw_new == _draw_new and titles == (_titles != null)


## Gives back what it has from the library and the graphics card.
func close() -> void:
	_close()
	NewCredits.finish()
	if _repaint:
		_repaint.free_all()
		_repaint = null


## Whether the original's picture is hidden.
func covers() -> bool:
	return _picture.visible or _draw_new and (_book.visible or _credits.visible)


## Whether the original's picture would be seen now, but not for long. See curtain.gd.
func waits() -> bool:
	return _draw_new and film != "" and not covers() and (facts.is_empty() or count() > 0)


## Takes what picture_film() of the library says about the newest picture.
func show_film(said: String) -> void:
	var words := said.split(" ")
	if _credits:
		_credits.show_rows(words[1].to_int() if words[0] == "credits" else -1)
	var name := words[0] if words.size() == 2 and words[0] != "credits" else ""
	if name != film:
		_close()
		if name:
			_open(name)
	if film == "":
		return
	var now := words[1].to_int()
	if now == number:
		return
	if now < number:
		_forget()  # it began again
	number = now
	time = due(number)
	if _draw_new:
		_game.film_now(maxi(number, 1))


func _open(name: String) -> void:
	film = name
	facts = {}
	number = 0
	time = 0
	made = {"sharp": 0, "soft": 0, "none": 0}
	_late = 0
	_from = 0
	_parts.clear()
	var numbers := PackedInt32Array()
	if _draw_new:
		for page: Array in NewBook.pages(name):
			numbers.append_array([1, page[0], page[1], 0, 0, 320, 400])
		for part: Dictionary in NewBook.pictures(name):
			var at: Rect2i = part.at
			_parts.append(part)
			numbers.append_array([0, part.first, part.last, at.position.x, at.position.y, at.size.x, at.size.y])
	_game.open_film(name, numbers.to_byte_array())
	if _book:
		_book.open(name)
	if _draw_new and MOVES.has(name):
		_picture.material = _moving  # from the beginning, because it takes a moment when it is first used
		_stand()
		if MOVES[name][2] >= 0 and _ways.is_empty():
			_ways = FileAccess.get_file_as_bytes("res://data/book/moves.bin").decompress_dynamic(-1, FileAccess.COMPRESSION_GZIP)


func _close() -> void:
	if film == "":
		return
	film = ""
	_game.close_film()
	_forget()
	if _book:
		_book.close()
	for slot in _slots:
		_drop(slot)
	_slots.clear()
	if _repaint:
		_repaint.free_pictures()
	_picture.texture = null
	_picture.material = null
	_moving.set_shader_parameter("next", null)
	_picture.hide()
	if _titles:
		_titles.say("")


func _forget() -> void:
	_ready_slots.clear()
	_soft.clear()
	_counted = 0
	_job.clear()
	_in_result = 0
	_from = 0


## When a picture comes, in milliseconds from the start of the film.
func due(which: int) -> float:
	var times: Array = facts.get("times", [])
	if times.is_empty() or which < 1:
		return 0
	return times[which - 1] if which <= times.size() else times[-1] + 100.0 * (which - times.size())


func count() -> int:
	return facts.get("times", []).size()


func _process(delta: float) -> void:
	if film == "":
		return
	if facts.is_empty():
		var said: String = _game.film_facts()
		if said:
			facts = JSON.parse_string(said)
			facts.known = true  # even if there is nothing
			time = due(number)
			if _titles:
				_titles.prepare(facts.get("cues", []))
			if _book:
				_book.read(facts.get("lines", []))
	if not paused:
		time = clampf(time + delta * 1000, due(number), maxf(due(number + 1), due(number)))
	if _draw_new and count():
		_repaint_some(delta)
		_show()
	if _titles:
		_titles.say(_titles.at(number))


## A picture of the film, as good as it is by now; null if it is not known yet.
func texture_of(which: int) -> Texture2D:
	if _ready_slots.has(which):
		return _ready_slots[which].texture
	var at := _part(which)
	if not at.has_area():
		return null
	var soft: Dictionary = _soft.get_or_add(at, {"number": 0, "texture": null})
	if soft.number != which:
		var pixels: PackedByteArray = _game.film_picture(which)
		if pixels.is_empty():
			return null
		var image := Image.create_from_data(at.size.x, at.size.y, false, Image.FORMAT_RGBA8, pixels)
		if soft.texture:
			soft.texture.update(image)
		else:
			soft.texture = ImageTexture.create_from_image(image)
		soft.number = which
	return soft.texture


func _show() -> void:
	var now := maxi(number, 1)
	var on_page: bool = _book.show_picture(now)
	if on_page:
		_picture.hide()
		return
	var texture := texture_of(now) if _part(now).size == WHOLE.size else null
	if texture != _picture.texture or not _picture.visible:
		_picture.texture = texture
		_picture.visible = texture != null
	_move(now)
	if now != _counted:
		_counted = now
		var kind := "none" if texture == null else "sharp" if _ready_slots.has(now) else "soft"
		made[kind] += 1


## What lies between this picture and the next one, if the camera moves and both are ready.
func _move(now: int) -> void:
	if not MOVES.has(film):
		return
	var move: Array = MOVES[film]
	var step: int = now - move[0]
	if step < 0 or step >= move[1] or not _ready_slots.has(now) or not _ready_slots.has(now + 1):
		_stand()
		return
	_moving.set_shader_parameter("next", _ready_slots[now + 1].texture)
	_moving.set_shader_parameter("part", clampf((time - due(now)) / maxf(due(now + 1) - due(now), 1), 0, 1))
	_moving.set_shader_parameter("zoom", Vector3(353.5, 145.5, 1 / (62.2 - 1.013 * step)) if move[2] < 0 else Vector3.ZERO)
	if move[2] >= 0 and _way_of != move[2] + step:
		_way_of = move[2] + step
		var long := WAYS.x * WAYS.y * 4
		var image := Image.create_from_data(WAYS.x, WAYS.y, false, Image.FORMAT_RGH, _ways.slice(_way_of * long, (_way_of + 1) * long))
		if _way.get_size() == Vector2(WAYS):
			_way.update(image)
		else:
			_way.set_image(image)
		_moving.set_shader_parameter("ways", _way)


func _stand() -> void:
	_moving.set_shader_parameter("next", null)
	_moving.set_shader_parameter("part", 0.0)
	_moving.set_shader_parameter("zoom", Vector3.ZERO)


func _part(which: int) -> Rect2i:
	if which <= count():
		for part in _parts:
			if which >= part.first and which <= part.last:
				return part.at
	return Rect2i()


## As many steps of the network as fit between two pictures of the screen.
func _repaint_some(delta: float) -> void:
	if _speed == INF or _speed * WHOLE.get_area() / 1000.0 > 500:
		return
	var rate := DisplayServer.screen_get_refresh_rate()
	var left := (1000.0 / rate if rate > 1 else minf(delta * 1000, 16.7)) * SHARE / _speed * 1000 * Repaint.LAYERS  # pixels, for one layer
	for i in AHEAD:
		if _job.is_empty() and not _begin():
			return
		if _job.done < _job.steps.size():
			var list := _rd.compute_list_begin()
			while left > 0 and _job.done < _job.steps.size():
				var step: Array = _job.steps[_job.done]
				_repaint._layer(list, step[0], step[1])
				left -= step[1].get_area()
				_job.done += 1
			_rd.compute_list_end()
		if _job.done < _job.steps.size():
			return
		_in_result = _job.number
		_keep(_job.number)
		_job.clear()


## Looks for the next picture the network should do.
func _begin() -> bool:
	var now := maxi(number, 1)
	if now > 1 and not _ready_slots.has(now) and now >= _from and _part(now).has_area():
		_late += 1
		_from = now + LEAD
	var wanted := range(now, mini(now + AHEAD, count()) + 1)
	for part in _parts:  # the next page of the book is seen early
		if part.first > now + AHEAD and part.first <= now + SOON:
			wanted.append(part.first)
	for which: int in wanted:
		if _ready_slots.has(which) or not _part(which).has_area():
			continue
		if not _game.film_has(which):
			return false
		var steps := _steps(which)
		if steps.is_empty() and _in_result > 0 and _ready_slots.has(_in_result) and _part(_in_result) == _part(which):
			_ready_slots[which] = _ready_slots[_in_result]  # nothing changed
			_in_result = which
			continue
		var stays := _stays_until(which) - maxf(due(which), time)
		var pixels := 0.0
		for step: Array in steps:
			pixels += step[1].get_area()
		var needs := pixels / Repaint.LAYERS * _speed / 1000 / SHARE
		var in_time := maxf(due(which) - time, 0) + stays * 0.5 > needs
		if (which < _from or _late >= LATE) and stays < maxf(STAYS, needs * 2) or not in_time:
			continue
		if _repaint == null:
			_repaint = Repaint.create(_rd)
			if _repaint == null:
				_speed = INF
				return false
		var size_now := _part(which).size
		if _repaint.size != size_now:
			_repaint._resize(size_now)
		_rd.texture_update(_repaint._picture, 0, _game.film_picture(which))
		_job = {"number": which, "steps": steps, "done": 0}
		return true
	return false


## The layers and areas that turn what the network has made last into this picture.
func _steps(which: int) -> Array:
	var at := _part(which)
	var whole := Rect2i(Vector2i.ZERO, at.size)
	var areas: Array[Rect2i] = []
	if _in_result == 0 or _in_result > which or _in_result < maxi(number, 1) - 2 or _part(_in_result) != at or _repaint == null or _repaint.size != at.size:
		areas = [whole]
	else:
		var all := Rect2i()
		var sum := 0
		for i in range(_in_result + 1, which + 1):
			var changes: PackedVector2Array = _game.film_changes(i)
			for k in range(0, changes.size(), 2):
				var area := Rect2i(changes[k], changes[k + 1])
				if areas.any(func(other: Rect2i) -> bool: return other.encloses(area)):
					continue
				areas.append(area)
				all = all.merge(area) if all.has_area() else area
				sum += area.grow(Repaint.MARGIN).get_area()
		if sum > all.grow(Repaint.MARGIN).intersection(whole).get_area():
			areas = [all]
	var steps := []
	for area in areas:
		# As in Repaint.draw().
		var even := Vector2i(area.position.x & ~1, area.position.y & ~1)
		area = Rect2i(even, Vector2i((area.end.x + 1) & ~1, (area.end.y + 1) & ~1) - even)
		var band := mini(Repaint.BAND, ceili(at.size.y / 2.0)) * 2
		for layer in Repaint.LAYERS:
			var wide := area.grow((Repaint.MARGIN + Repaint.LAYERS - layer) & ~1).intersection(whole)
			for y in range(0, wide.size.y, band):
				steps.append([layer, Rect2i(wide.position.x, wide.position.y + y, wide.size.x, mini(wide.size.y - y, band))])
	return steps


func _stays_until(which: int) -> float:
	var next := which + 1
	while next < mini(which + 20, count()) and next < number + 22 and _part(next) == _part(which) and _game.film_has(next) and _game.film_changes(next).is_empty():
		next += 1
	return due(next)


## Copies the result into a slot that is not needed any more.
func _keep(which: int) -> void:
	var size_now := _repaint.size * 4
	for old: int in _ready_slots.keys():
		if old < number - 1 or old > number + SOON + 1:
			_ready_slots.erase(old)
	var free: Slot
	for slot in _slots:
		if slot not in _ready_slots.values() and slot.texture != _picture.texture and not (_book and _book.uses(slot.texture)):
			free = slot
			if slot.size == size_now:
				break
	if free and free.size != size_now:
		_drop(free)
		_slots.erase(free)
		free = null
	if free == null:
		free = Slot.new()
		free.size = size_now
		free.texture.texture_rd_rid = _repaint._make(size_now, RenderingDevice.DATA_FORMAT_R8G8B8A8_UNORM, 1, RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT)
		_slots.append(free)
	_rd.texture_copy(_repaint._result, free.texture.texture_rd_rid, Vector3.ZERO, Vector3.ZERO, Vector3(size_now.x, size_now.y, 1), 0, 0, 0, 0)
	_ready_slots[which] = free


func _drop(slot: Slot) -> void:
	var rid := slot.texture.texture_rd_rid
	slot.texture.texture_rd_rid = RID()
	_rd.free_rid(rid)
