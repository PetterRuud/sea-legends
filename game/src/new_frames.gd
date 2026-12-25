class_name NewFrames
## The pictures of the ten ships and the twenty towns in their wooden frame, 142x105 pixels of the original: on the page of a town, in the box for saving, and on the sea
## map. The ships are pictures of our own models (art/ship_pictures.py). A town is made from the player's own SCENE.RES: the painted place of that town, painted anew
## by painter.gd and made small, under a sky of our own; it is kept.
##
##     func _draw() -> void:
##         if not NewFrames.draw(self, Vector2(8, 40), "city03"):
##             ...  # not read yet: leave the original's, the curtain waits for this; it is drawn again as soon as it is there

const SIZE := Vector2(142, 105)
const WOOD := 7.0  # width of the frame
const PICTURE := Vector2i(640, 455)  # what is within it
## As the original calls them in MAP.RES.
const SHIPS: Array[String] = ["warship", "hooker", "pinnace", "galleon", "fluyt", "pink", "batship", "brig", "frigate", "wargal"]
## The scene that city00 to city19 of the original are made from.
const TOWNS: Array[int] = [19, 6, 14, 0, 21, 22, 23, 25, 26, 27, 28, 29, 30, 31, 34, 35, 36, 37, 38, 48]
const SCENES := "SCENE.RES"
const PART := Rect2i(10, 10, 630, 446)  # of a scene, which is 640x480
const FOLDER := "res://data/menu/"
const BLEND := 0.3  # seconds from the original's pixels to the painted ones, when that took too long
static var KEPT := Home.painted("towns")
const VERSION := 1  # another number, and all are made again
const KEEP := 12  # pictures

static var painter: Painter  # null: towns stay as they are painted in the original
static var _pictures := {}  # name: Picture
static var _frame: Texture2D
static var _shadow: StyleBoxFlat
static var _clock := 0


class Picture:
	extends RefCounted
	var texture: Texture2D
	var before: Texture2D  # until the painted one is there
	var since := 0  # when that was, in milliseconds
	var used := 0
	var task := -1
	var job: Painter.Job
	var file := ""  # where it is kept
	var waiting: Array[WeakRef] = []  # what has to be drawn again

	func show(on: CanvasItem) -> void:
		for one in waiting:
			if one.get_ref() == on:
				return
		waiting.append(weakref(on))

	func again() -> void:
		var items := waiting
		waiting = []
		for one in items:
			var on: CanvasItem = one.get_ref()
			if on:
				on.queue_redraw()


## For use inside of _draw(). `at` is the upper left corner of the frame. False if there is nothing to draw yet.
static func draw(on: CanvasItem, at: Vector2, name: String, shadow := true) -> bool:
	want(name)
	var picture: Picture = _pictures.get(name)
	if picture == null:
		return false
	if picture.task != -1 or picture.job:
		picture.show(on)
	if picture.texture == null:
		return false
	if _frame == null:
		_frame = load(FOLDER + "frame.webp")
		_shadow = StyleBoxFlat.new()
		_shadow.bg_color = Color(0, 0, 0, 0.45)
		_shadow.shadow_color = Color(0, 0, 0, 0.45)
		_shadow.shadow_size = 4
		_shadow.set_corner_radius_all(1)
	if shadow:
		on.draw_style_box(_shadow, Rect2(at + Vector2(2.5, 2.5), SIZE).grow(-1))
	var inside := Rect2(at, SIZE).grow(-WOOD + 0.3)
	var shown := (Time.get_ticks_msec() - picture.since) / 1000.0 / BLEND
	if picture.before and shown < 1 and not Curtain.closed:
		on.draw_texture_rect(picture.before, inside, false)
		on.queue_redraw.call_deferred()
	else:
		picture.before = null
		shown = 1
	on.draw_texture_rect(picture.texture, inside, false, Color(1, 1, 1, shown))
	on.draw_texture_rect(_frame, Rect2(at, SIZE), false)
	return true


## Reads it now, for a picture that will be needed soon. Returns whether it is there.
static func want(name: String) -> bool:
	_clock += 1
	if not _pictures.has(name):
		var town := name.trim_prefix("city").to_int() if name.begins_with("city") else -1
		if town >= TOWNS.size() or (town < 0 and name not in SHIPS):
			return false
		_make_room()
		var picture := Picture.new()
		_pictures[name] = picture
		if town < 0:
			picture.task = WorkerThreadPool.add_task(func() -> void:
				var texture: Texture2D = Files.read(FOLDER + "ship_%s.webp" % name)
				_got.call_deferred(picture, texture, null))
		else:
			var shared := GameData.archive(SCENES)
			var path := shared.path if shared else ""
			picture.task = WorkerThreadPool.add_task(func() -> void:
				var place := _place(path, TOWNS[town])
				if place:
					picture.file = Kept.file_of(KEPT, VERSION, name, place.get_data())
				var painted := Kept.read(picture.file, PICTURE) if place else null
				if painted == null and place:
					painted = _from_place(TOWNS[town])
					if painted:
						Kept.write(painted, picture.file)
				if painted:
					painted.generate_mipmaps()
					_got.call_deferred(picture, Files.upload(painted), null)
				else:
					_got.call_deferred(picture, Files.upload(_under_sky(place)) if place else null, place))
	_pictures[name].used = _clock
	return _pictures[name].texture != null


## Whether the original's would be seen somewhere now, but not for long. See curtain.gd.
static func waits() -> bool:
	for picture: Picture in _pictures.values():
		if picture.task != -1 or picture.job:
			for one in picture.waiting:
				var on: CanvasItem = one.get_ref()
				if on and on.is_visible_in_tree():
					return true
	return false


## Lets go of everything, for example when "New graphics" is switched off.
static func forget() -> void:
	for name: String in _pictures.keys():
		_forget(name)
	_frame = null
	painter = null


static func _forget(name: String) -> void:
	var picture: Picture = _pictures[name]
	if picture.task != -1:
		WorkerThreadPool.wait_for_task_completion(picture.task)
		picture.task = -1
	if picture.job:
		picture.job.cancelled = true
		picture.job = null
	_pictures.erase(name)


static func _make_room() -> void:
	while _pictures.size() >= KEEP:
		var oldest := ""
		for name: String in _pictures:
			if oldest.is_empty() or _pictures[name].used < _pictures[oldest].used:
				oldest = name
		_forget(oldest)


## A picture has been read; `place` still has to be painted.
static func _got(picture: Picture, texture: Texture2D, place: Image) -> void:
	if picture.task == -1:
		return  # forgotten in between
	WorkerThreadPool.wait_for_task_completion(picture.task)
	picture.task = -1
	if texture:
		picture.before = picture.texture
		picture.since = Time.get_ticks_msec()
		picture.texture = texture
	if place and is_instance_valid(painter):
		picture.job = painter.paint(place, -1, true)
		picture.job.finished.connect(func() -> void:
			var painted := picture.job.image
			picture.job = null
			picture.task = WorkerThreadPool.add_task(func() -> void:
				var small := _under_sky(painted)
				Kept.write(small, picture.file)
				_got.call_deferred(picture, Files.upload(small), null)))
	picture.again()


## The part of a painted place that is in the frame, by day; see-through where the sky is.
static func _place(path: String, scene: int) -> Image:
	var archive := ResArchive.open(path) if path else null
	if archive == null:
		return null
	var pixels := PackedByteArray()
	var colours := PackedByteArray()
	for entry in archive.entries:
		if entry.name.to_lower() == "scene%02d.bkg" % scene:
			pixels = archive.read(entry)
		elif entry.name.to_lower() == "scene%02d.pal" % scene:
			colours = archive.read(entry)
	if pixels.size() < 4 + 640 * 480 or colours.size() < 768:
		return null
	colours = colours.slice(colours.size() - 768)  # the last one is that of the day
	var out := PackedByteArray()
	out.resize(PART.get_area() * 4)
	var at := 0
	for y in range(PART.position.y, PART.end.y):
		var row := 4 + y * 640
		for x in range(row + PART.position.x, row + PART.end.x):
			var c := pixels[x]
			if c:
				out[at] = colours[3 * c] * 255 / 63
				out[at + 1] = colours[3 * c + 1] * 255 / 63
				out[at + 2] = colours[3 * c + 2] * 255 / 63
				out[at + 3] = 255
			at += 4
	var place := Image.create_from_data(PART.size.x, PART.size.y, false, Image.FORMAT_RGBA8, out)
	place.fix_alpha_edges()
	return place


## The same from its large painting (new_places.gd), if that was made already.
static func _from_place(scene: int) -> Image:
	var file := Kept.find(NewPlaces.FOLDER, NewPlaces.VERSION, "%02d" % scene)
	var whole := Kept.read(file, NewPlaces.SIZE * Painter.SCALE) if file else null
	return _under_sky(whole.get_region(Rect2i(PART.position * Painter.SCALE, PART.size * Painter.SCALE))) if whole else null


static func _under_sky(place: Image) -> Image:
	var sky: Image = (load(FOLDER + "town_sky.webp") as Image).duplicate()
	sky.convert(Image.FORMAT_RGBA8)
	var small: Image = place.duplicate()
	small.resize(PICTURE.x, PICTURE.y, Image.INTERPOLATE_LANCZOS if place.get_width() > PICTURE.x else Image.INTERPOLATE_CUBIC)
	sky.blend_rect(small, Rect2i(Vector2i.ZERO, PICTURE), Vector2i.ZERO)
	sky.generate_mipmaps()
	return sky
