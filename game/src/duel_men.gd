class_name DuelMen
extends Node
## The pictures of the two of a sword fight: the hero's (HERO.RES) and those of the four opponents (ENEMY.RES). Each is painted once from the player's own files with painter.gd,
## a little at a time while nothing else is to do, those of a running fight first. Then the library takes out the blade and works out its forms (native/fencers.h), and the result
## stays in the player's folder. They are read when a fight begins and forgotten after it. A move is shown with the new pictures as soon as all of its own are there.

const HERO := 4  # after the four kinds of opponents
const ARCHIVES := {HERO: "HERO.RES", 0: "ENEMY.RES", 1: "ENEMY.RES", 2: "ENEMY.RES", 3: "ENEMY.RES"}
const FIRST := {HERO: 1, 0: 2, 1: 81, 2: 153, 3: 215}  # where they begin in the archive
const COUNT := {HERO: 85, 0: 78, 1: 71, 2: 61, 3: 87}
const COLOURS := ["BATTLE.RES", "fencing.pal"]
## Raise this when they have to be painted anew: with another network, or when native/fencers.h or the blades in men.json have changed.
const VERSION := 1
static var FOLDER := Home.painted("fencers")
const NUMBERS := "res://data/duel/men.json"  # moves, joints and blades of every picture, see art/duel_joints.py
const READERS := 4  # threads
const AT_ONCE := 6  # paintings, when a fight waits for them
const SCALE := 4.0  # of the painter
const QUALITY := 0.9
const NOW := -300  # for the painter; those of the running fight
const LATER := -1000
const LOOK_FOR_BLADE := 0
const KNOWN_BLADE := 1
const NO_BLADE := 2
const BLADE_IN_FRONT := 3
const BEFORE := [16, 17]  # the moves of the two while they wait; their pictures are painted first


class Picture:
	extends RefCounted
	var who := HERO
	var number := 0
	var size := Vector2i.ONE  # of the original's
	var old: Texture2D  # its colour numbers
	var colour: Texture2D
	var form: Texture2D
	var part := Rect2()  # where they are in the original's picture
	var blade := PackedVector2Array()  # hilt and point, if it is drawn apart
	var over := false  # the blade is in front of the man, not behind him
	var joints := PackedFloat32Array()
	var used := false  # its moves have all of theirs

	func is_painted() -> bool:
		return used and colour != null

	func path() -> String:
		return DuelMen.FOLDER.path_join("%d/%d_%02d.bin" % [VERSION, who, number])


## One that is being painted.
class Work:
	var picture: Picture
	var source: Image
	var job: Painter.Job
	var task := -1
	var done := false


var colours: ImageTexture
var row: Image  # the same
var numbers := {}
var _hard := {}
var resting := false  ## no painting now
var wanted: Array[int] = [HERO, 1, 0, 2, 3]  # in this order, after those of the running fight

var _painter: Painter
var _library: Object
var _files := {}  # name: ResArchive, for the threads
var _lock := Mutex.new()
var _palette := PackedInt32Array()
var _pictures := {}  # who: Array[Picture], of the running fight
var _tasks: Array[int] = []  # that read
var _reading := 0  # which time; the threads of an older one stop
var _works: Array[Work] = []  # one at the painter, one that is made ready or kept
var _left := {}  # who: numbers that are not painted yet
var _broken: Array[Picture] = []  # their files cannot be read
var _late: Array[Picture] = []  # made while the others were read
var _good := false


func _init(painter: Painter) -> void:
	_painter = painter
	_library = ClassDB.instantiate("OriginalGame")
	numbers = JSON.parse_string(FileAccess.get_file_as_string(NUMBERS))
	for who: String in numbers["hard"]:
		for two: Array in numbers["hard"][who]:
			_hard[_pair(int(who), int(two[0]), int(two[1]))] = true
	for name_: String in ["HERO.RES", "ENEMY.RES", COLOURS[0]]:
		var known := GameData.archive(name_)
		if known == null:
			return
		_files[name_] = ResArchive.open(known.path)
	var entry: ResArchive.Entry = _files[COLOURS[0]].find(COLOURS[1])
	var data: PackedByteArray = _files[COLOURS[0]].read(entry) if entry else PackedByteArray()
	if data.size() < 768:
		return
	data = data.slice(data.size() - 768)
	row = Image.create_empty(256, 1, false, Image.FORMAT_RGBA8)
	for i in 256:
		var c := Color(data[3 * i] / 63.0, data[3 * i + 1] / 63.0, data[3 * i + 2] / 63.0)
		row.set_pixel(i, 0, c)
		_palette.append(c.to_abgr32() if i else 0)
	colours = ImageTexture.create_from_image(row)
	_good = true
	DirAccess.make_dir_recursive_absolute(FOLDER.path_join(str(VERSION)))
	for old in DirAccess.get_directories_at(FOLDER):
		if old != str(VERSION):
			for file in DirAccess.get_files_at(FOLDER.path_join(old)):
				DirAccess.remove_absolute(FOLDER.path_join(old).path_join(file))
			DirAccess.remove_absolute(FOLDER.path_join(old))
	for who in wanted:
		_left[who] = _in_order(who).filter(func(i: int) -> bool: return not FileAccess.file_exists(_new(who, i).path()))


func _exit_tree() -> void:
	close()
	for work in _works:
		if work.job:
			work.job.cancelled = true
		if work.task >= 0:
			WorkerThreadPool.wait_for_task_completion(work.task)
	_works.clear()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _library:
		_library.free()
		_library = null


## The pictures of all moves, so that whole moves are ready early.
func _in_order(who: int) -> Array[int]:
	var out: Array[int] = [0]
	var moves: Array = numbers["moves"][str(who)]
	for move: Array in BEFORE.map(func(i: int) -> Array: return moves[i]) + moves:
		for i: int in move:
			if not out.has(i):
				out.append(i)
	return out


## Whether the files of the player are as they should be.
func is_good() -> bool:
	return _good


func is_open(kind: int) -> bool:
	return _pictures.has(kind)


## Whether all pictures of the hero and this kind of opponent are painted.
func has_all(kind: int) -> bool:
	return _good and _left[HERO].is_empty() and _left[kind].is_empty() and not _works.any(func(work: Work) -> bool: return work.picture.who in [HERO, kind])


## Whether there is nothing left to paint.
func is_done() -> bool:
	return not _good or wanted.all(func(who: int) -> bool: return _left[who].is_empty())


## Begins to read the pictures of the hero and this kind of opponent.
func open(kind: int) -> void:
	if is_open(kind):
		return
	close()
	var all: Array[Picture] = []
	for who: int in [HERO, kind]:
		_pictures[who] = []
		for i: int in COUNT[who]:
			_pictures[who].append(_new(who, i))
			all.append(_pictures[who][-1])
	for i in READERS:
		_tasks.append(WorkerThreadPool.add_task(_read_all.bind(all, i, _reading), true))


func close() -> void:
	_reading += 1
	for task in _tasks:
		WorkerThreadPool.wait_for_task_completion(task)
	_tasks.clear()
	_late.clear()
	_pictures.clear()


func get_picture(who: int, number: int) -> Picture:
	return _pictures[who][clampi(number, 0, COUNT[who] - 1)]


## Whether there may be steps between these two: they have joints, and men.json does not name it as one that looks wrong.
func bends(a: Picture, b: Picture) -> bool:
	return a.who == b.who and a.is_painted() and b.is_painted() and not a.joints.is_empty() and not b.joints.is_empty() and not _hard.has(_pair(a.who, a.number, b.number))


static func _pair(who: int, a: int, b: int) -> int:
	return (who * 100 + mini(a, b)) * 100 + maxi(a, b)


## Everything has been read.
func is_ready() -> bool:
	if _tasks.is_empty():
		return not _pictures.is_empty()
	for task in _tasks:
		if not WorkerThreadPool.is_task_completed(task):
			return false
	for task in _tasks:
		WorkerThreadPool.wait_for_task_completion(task)
	_tasks.clear()
	for one in _broken:
		DirAccess.remove_absolute(one.path())
		if not _left[one.who].has(one.number):
			_left[one.who].append(one.number)
	_broken.clear()
	for one in _late:
		_finish(one)
	_late.clear()
	_choose()
	return true


func _new(who: int, number: int) -> Picture:
	var made := Picture.new()
	made.who = who
	made.number = number
	var known: Array = numbers["joints"].get(str(who), [])
	if number < known.size():
		made.joints = PackedFloat32Array(known[number])
	var blade: Variant = numbers["blades"].get(str(who), {}).get(str(number))
	made.over = blade != null and blade.size() > 4
	return made


## Which moves have all of their pictures. Those that belong to no move are used at once.
func _choose() -> void:
	for who: int in _pictures:
		var pictures: Array = _pictures[who]
		for one: Picture in pictures:
			one.used = one.colour != null
		var ended := false
		while not ended:  # moves share pictures
			ended = true
			for move: Array in numbers["moves"][str(who)]:
				var missing := move.any(func(i: float) -> bool: return not pictures[int(i)].used)
				if missing:
					for i: float in move:
						if pictures[int(i)].used and i > 0:
							pictures[int(i)].used = false
							ended = false


# In a thread.
func _read_all(all: Array[Picture], first: int, reading: int) -> void:
	for i in range(first, all.size(), READERS):
		if reading != _reading:
			return
		if not _load(all[i]):
			if FileAccess.file_exists(all[i].path()):
				_lock.lock()
				_broken.append(all[i])
				_lock.unlock()
			var sprite := _sprite(all[i])
			if sprite:
				all[i].size = Vector2i(sprite.width, sprite.height)
				all[i].old = sprite.texture()


func _sprite(picture: Picture) -> SpriteImage:
	var file: ResArchive = _files[ARCHIVES[picture.who]]
	_lock.lock()
	var data := file.read(file.entries[FIRST[picture.who] + picture.number])
	_lock.unlock()
	return SpriteImage.decode(data)


## 8 numbers of 32 bits: left, top, width and height at the size of the painting, the blade as fractions, 0 if there is none; how long the first picture is; both as WebP, the
## colours multiplied with the alpha.
func _load(picture: Picture) -> bool:
	var data := FileAccess.get_file_as_bytes(picture.path())
	if data.size() < 36:
		return false
	var end := 36 + data.decode_s32(32)
	var colour := Image.new()
	var form := Image.new()
	if data.size() < end or colour.load_webp_from_buffer(data.slice(36, end)) != OK or form.load_webp_from_buffer(data.slice(end)) != OK:
		return false
	for image: Image in [colour, form]:
		image.convert(Image.FORMAT_RGBA8)
		image.generate_mipmaps()
	picture.part = Rect2(data.decode_s32(0), data.decode_s32(4), data.decode_s32(8), data.decode_s32(12))
	picture.part = Rect2(picture.part.position / SCALE, picture.part.size / SCALE)
	if data.decode_float(16) or data.decode_float(24):
		picture.blade = PackedVector2Array([Vector2(data.decode_float(16), data.decode_float(20)), Vector2(data.decode_float(24), data.decode_float(28))])
	picture.form = Files.upload(form)
	picture.colour = Files.upload(colour)
	return true


## Paints the next one, if there is time. While its forms are worked out in a thread, the one after it is painted.
func _process(_delta: float) -> void:
	if _painter == null or not _good:
		return
	var busy := false
	for work: Work in _works.duplicate():
		if work.task >= 0:
			if WorkerThreadPool.is_task_completed(work.task):
				WorkerThreadPool.wait_for_task_completion(work.task)
				work.task = -1
				if work.done or work.source == null:
					_works.erase(work)
					_finish(work.picture)
					continue
				work.job = _painter.paint(work.source, LATER, true)
		elif work.job.image:
			work.done = true
			work.task = WorkerThreadPool.add_task(_keep.bind(work))
		if work.job:
			work.job.priority = NOW if _pictures.has(work.picture.who) else LATER
		busy = busy or not work.done
	if Curtain.closed and _pictures:  # a fight waits for them
		if _works.size() >= AT_ONCE:
			return
	elif busy or resting or _works.size() > 1 or not _painter.is_idle():
		return
	var who := _next()
	if who >= 0 and (_pictures.has(who) or not Curtain.closed):
		var work := Work.new()
		work.picture = _new(who, _left[who].pop_front())
		work.task = WorkerThreadPool.add_task(_begin.bind(work))
		_works.append(work)


## Whose picture is painted next: the two of a running fight in turn, then the others. -1: all are there.
func _next() -> int:
	var out := -1
	for who: int in _pictures:
		if _left[who] and (out < 0 or _left[who].size() > _left[out].size()):
			out = who
	for who in wanted:
		if out < 0 and _left[who]:
			out = who
	return out


func _finish(made: Picture) -> void:
	if made.colour == null or not is_open(made.who):
		return
	if _tasks:
		_late.append(made)
		return
	var shown := get_picture(made.who, made.number)
	made.old = shown.old
	made.size = shown.size
	_pictures[made.who][made.number] = made
	_choose()


# In a thread, as the next one.
func _begin(work: Work) -> void:
	var sprite := _sprite(work.picture)
	if sprite == null:
		return
	var out := PackedInt32Array()
	out.resize(sprite.pixels.size())
	for i in out.size():
		out[i] = _palette[sprite.pixels[i]]
	work.source = Image.create_from_data(sprite.width, sprite.height, false, Image.FORMAT_RGBA8, out.to_byte_array())


func _keep(work: Work) -> void:
	var who := work.picture.who
	var known: Variant = numbers["blades"].get(str(who), {}).get(str(work.picture.number))
	var how := LOOK_FOR_BLADE if known == null else NO_BLADE if known.is_empty() else BLADE_IN_FRONT if known.size() > 4 else KNOWN_BLADE
	var image := work.job.image
	var blade := PackedFloat32Array(known.slice(0, 4) if known else []).to_byte_array()
	var data: PackedByteArray = _library.make_fencer(image.get_data(), image.get_width(), image.get_height(), how, blade)
	if data.size() < 32:
		return
	var size := Vector2i(data.decode_s32(8), data.decode_s32(12))
	var middle := 32 + size.x * size.y * 4
	var colour := Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, data.slice(32, middle))
	colour.premultiply_alpha()
	var form := Image.create_from_data(size.x / 2, size.y / 2, false, Image.FORMAT_RGBA8, data.slice(middle))
	var first := colour.save_webp_to_buffer(true, QUALITY)
	var file := FileAccess.open(work.picture.path() + ".new", FileAccess.WRITE)
	if file == null:
		return
	file.store_buffer(data.slice(0, 32))
	file.store_32(first.size())
	file.store_buffer(first)
	file.store_buffer(form.save_webp_to_buffer(true, QUALITY))
	var good := file.get_error() == OK
	file.close()
	if good and DirAccess.rename_absolute(work.picture.path() + ".new", work.picture.path()) == OK:
		_load(work.picture)
