class_name Autosave
## Automatic saves: the last three, each a snapshot of the whole game like the quick save. Written without holding up the game.

static var FILES := [Home.file("auto1.save"), Home.file("auto2.save"), Home.file("auto3.save")]
## What the library reports, see native/moments.h.
enum Moment { NONE, TOWN, BATTLE, ROOM, BOOK }
const AGAIN := 30_000  # milliseconds between two of them at least
const ROOM_AGAIN := 300_000  # and before one is made just for entering a room

static var _task := -1

var playing := false  # not in the book at the start
var _last := Time.get_ticks_msec()


static func is_on() -> bool:
	return GameData.setting("autosave", false)


## The saves there are, newest first: file, what it says about itself, and when it was made.
static func all() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for path: String in FILES:
		var file := FileAccess.open_compressed(path, FileAccess.READ, FileAccess.COMPRESSION_ZSTD) if FileAccess.file_exists(path) else null
		if file:
			var made := file.get_double()
			found.append({path = path, made = made, text = file.get_pascal_string()})
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.made > b.made)
	return found


## For a button: "Bridgetown, today 21:14".
static func describe(save: Dictionary) -> String:
	var zone: int = Time.get_time_zone_from_system().bias * 60
	var at := Time.get_datetime_dict_from_unix_time(int(save.made) + zone)
	var today := Time.get_date_string_from_unix_time(int(Time.get_unix_time_from_system()) + zone)
	var day := "%04d-%02d-%02d" % [at.year, at.month, at.day]
	return "%s, %s %02d:%02d" % [save.text, "today" if day == today else day, at.hour, at.minute]


## The snapshot in a file, or nothing.
static func read(path: String) -> PackedByteArray:
	wait()
	var file := FileAccess.open_compressed(path, FileAccess.READ, FileAccess.COMPRESSION_ZSTD)
	if file == null:
		return PackedByteArray()
	file.get_double()
	file.get_pascal_string()
	return file.get_buffer(file.get_length() - file.get_position())


## Until the last one is on the disk.
static func wait() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


## Call often. Makes a save when something worth it has begun.
func update(game: Object) -> void:
	var news: String = game.take_moment()
	if news.is_empty():
		return
	var moment := news.get_slice(" ", 0).to_int()
	playing = moment != Moment.BOOK
	var pause := Time.get_ticks_msec() - _last
	if not playing or not is_on() or pause < (ROOM_AGAIN if moment == Moment.ROOM else AGAIN):
		return
	var place := news.substr(news.find(" ") + 1)
	save(game, "At sea" if moment == Moment.BATTLE or place.is_empty() else place)


## Something was loaded: nothing to save for a while.
func loaded() -> void:
	playing = true
	_last = Time.get_ticks_msec()


func save(game: Object, text: String) -> void:
	wait()
	_last = Time.get_ticks_msec()
	var data: PackedByteArray = game.save_state()
	if data.is_empty():
		return
	# An empty place first, otherwise the oldest.
	var path: String = FILES[0]
	var saves := all()
	if saves.size() == FILES.size():
		path = saves[-1].path
	else:
		for free: String in FILES:
			if not saves.any(func(s: Dictionary) -> bool: return s.path == free):
				path = free
				break
	_task = WorkerThreadPool.add_task(_write.bind(path, text, Time.get_unix_time_from_system(), data))


static func _write(path: String, text: String, made: float, data: PackedByteArray) -> void:
	var words := text.to_utf8_buffer()
	var all := PackedByteArray()
	all.resize(12)
	all.encode_double(0, made)
	all.encode_u32(8, words.size())
	all.append_array(words)
	all.append_array(data)
	replace(path, all)


## Writes a file, compressed. The old one stays until the new one is complete. That is only known when it is read again: a disk that is full makes no error here.
static func replace(path: String, data: PackedByteArray) -> bool:
	var file := FileAccess.open_compressed(path + ".new", FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD)
	if file == null:
		return false
	file.store_buffer(data)
	file.close()
	file = FileAccess.open_compressed(path + ".new", FileAccess.READ, FileAccess.COMPRESSION_ZSTD)
	var good := file != null and file.get_buffer(data.size()) == data
	file = null
	if good and DirAccess.rename_absolute(path + ".new", path) == OK:
		return true
	DirAccess.remove_absolute(path + ".new")
	return false
