class_name IconPeople
extends Node
## The ten icons with people. They are put together out of the player's own PERSON.RES (icon_kit.gd), in the background and only once: the result is kept in the player's
## folder. First the network of painter.gd paints the thirteen pictures they need, after all the people who can be seen; without it, they are only made larger.
## Until everything is there, the original's icons stay (new_icons.gd).

## Goes up with every change of the recipes, the things or the painter, so that nobody keeps the old icons.
const VERSION := 1
static var KEPT := Home.painted("icons_with_people.bin")
const STATES := 2  # normal and pressed
const PRIORITY := -10  # of the paintings; they are needed for the first menu

signal made

static var textures: Array[ImageTexture] = []  # in the order of IconKit.NAMES, in both states each; empty as long as there are none
static var painted := false  # by the network
static var _key := ""  # what they were made from

var _painter: Painter
var _kit: IconKit
var _task := -1
var _then: Callable
var _pictures := {}  # name: NewPeople.Picture
var _jobs := {}  # name: Painter.Job
var _images := {}  # name: Image, four times as large as the original's
var _done: Array[Image] = []
var _new: Array[ImageTexture] = []
var _own := {}  # name: Image, which take the place of the original's


## `painter` may be null.
static func is_wanted(painter: Painter) -> bool:
	return textures.is_empty() or (painter != null and not painted)


## Takes those of the last time, if they are from the same files. For the thread that prepares the other icons.
static func read(people: ResArchive) -> void:
	var key := _key_of(people)
	if key == _key and textures:
		return
	textures = []
	_key = key
	var file := FileAccess.open_compressed(KEPT, FileAccess.READ, FileAccess.COMPRESSION_ZSTD) if FileAccess.file_exists(KEPT) else null
	var size := IconKit.CELL * IconKit.CELL * 4
	var count := IconKit.NAMES.size() * STATES
	if key.is_empty() or file == null or file.get_length() != 65 + size * count or file.get_buffer(32).get_string_from_ascii() != key:
		return
	var with_network := file.get_8() == 1
	var sum := file.get_buffer(32).get_string_from_ascii()
	var data := file.get_buffer(size * count)
	if _sum_of(data) != sum:
		return  # damaged; the length alone does not tell, it is written at the beginning
	painted = with_network
	var images: Array[Image] = []
	for i in count:
		images.append(Image.create_from_data(IconKit.CELL, IconKit.CELL, false, Image.FORMAT_RGBA8, data.slice(size * i, size * (i + 1))))
	textures = _textures_of(images)


static func _sum_of(data: PackedByteArray) -> String:
	var sum := HashingContext.new()
	sum.start(HashingContext.HASH_MD5)
	sum.update(data)
	return sum.finish().hex_encode()


static func _textures_of(images: Array[Image]) -> Array[ImageTexture]:
	var out: Array[ImageTexture] = []
	for image in images:
		image.generate_mipmaps()
		out.append(ImageTexture.create_from_image(image))
	return out


## Changes with the player's files, with the version, and with the pictures that are used instead.
static func _key_of(people: ResArchive) -> String:
	var file := FileAccess.open(people.path, FileAccess.READ) if people else null
	if file == null:
		return ""
	var sum := HashingContext.new()
	sum.start(HashingContext.HASH_MD5)
	sum.update(PackedByteArray([VERSION]))
	for name_ in IconKit.PEOPLE:
		var entry := people.find(name_)
		if entry == null:
			return ""
		file.seek(entry.offset)
		sum.update(file.get_buffer(entry.size))
	for name_ in IconKit.PORTRAITS:
		var settings := ConfigFile.new()
		if settings.load(NewPeople.OWN % name_ + ".import") == OK:
			sum.update(FileAccess.get_md5(settings.get_value("remap", "path", "")).to_ascii_buffer())
	return sum.finish().hex_encode()


func _init(painter: Painter) -> void:
	_painter = painter


func _ready() -> void:
	for name_ in IconKit.PORTRAITS:
		if ResourceLoader.exists(NewPeople.OWN % name_):
			var own := (load(NewPeople.OWN % name_) as Texture2D).get_image()
			own.convert(Image.FORMAT_RGBA8)
			own.clear_mipmaps()
			_own[name_] = own
	var people := GameData.archive(NewPeople.ARCHIVE)
	var scenes := GameData.archive(NewPeople.SCENES)
	if people and scenes and _key:
		_work(_read_all.bind(people.path, scenes.path), _paint_all)


func _exit_tree() -> void:
	for job: Painter.Job in _jobs.values():
		job.cancelled = true
	if _kit:
		_kit.cancelled = true
	if _task != -1:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


func _process(_delta: float) -> void:
	if _task != -1 and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		_then.call()


## In the background; and what comes after it.
func _work(what: Callable, then: Callable) -> void:
	_then = then
	_task = WorkerThreadPool.add_task(what)


func _read_all(people_path: String, scenes_path: String) -> void:
	var people := ResArchive.open(people_path)
	var scenes := ResArchive.open(scenes_path)
	for name_ in IconKit.PEOPLE:
		if not _own.has(name_):
			_pictures[name_] = NewPeople.Picture.new()
			NewPeople.prepare(_pictures[name_], name_, name_, people, scenes, true)


func _paint_all() -> void:
	for name_: String in _pictures:
		if _pictures[name_].source == null:
			return  # something is missing in the player's files; the original's icons stay
	if _painter == null:
		return _work(_enlarge, _put_together)
	for name_: String in _pictures:
		var job := _painter.paint(_pictures[name_].source, PRIORITY, true)
		_jobs[name_] = job
		job.finished.connect(func() -> void:
			_images[name_] = job.image
			_jobs.erase(name_)
			if _jobs.is_empty():
				_put_together())


func _enlarge() -> void:
	for name_: String in _pictures:
		var image: Image = _pictures[name_].source
		image.fix_alpha_edges()
		image.resize(image.get_width() * Painter.SCALE, image.get_height() * Painter.SCALE, Image.INTERPOLATE_CUBIC)
		_images[name_] = image


func _put_together() -> void:
	for name_: String in _pictures:
		var size: Vector2i = _pictures[name_].size * Painter.SCALE
		_images[name_] = _images[name_].get_region(Rect2i(Vector2i.ONE * _pictures[name_].pad * Painter.SCALE, size))
	_images.merge(_own)
	_kit = IconKit.new(_images)
	_work(_make, _finish)


func _make() -> void:
	for name_ in IconKit.NAMES:
		_done.append_array(_kit.make(name_))
		if _kit.cancelled:
			return
	var file := FileAccess.open_compressed(KEPT + ".new", FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD)
	if file:
		var data := PackedByteArray()
		for image in _done:
			data.append_array(image.get_data())
		file.store_buffer(_key.to_ascii_buffer())
		file.store_8(int(_painter != null))
		file.store_buffer(_sum_of(data).to_ascii_buffer())
		var good := file.store_buffer(data)
		file.close()
		if good:
			DirAccess.rename_absolute(KEPT + ".new", KEPT)
	_new = _textures_of(_done)


func _finish() -> void:
	textures = _new  # not before, as the old ones may be on the screen; whoever draws them has to do it again now
	painted = _painter != null
	_pictures.clear()
	_images.clear()
	_done.clear()
	_kit = null
	made.emit()
