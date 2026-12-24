class_name Files
extends RefCounted
## Large pictures and models that are read in the background, and are there for as long as somebody keeps this group of them. All groups wait in one row and
## are read one file after the other: for each that is read at the same time the engine keeps a buffer on the graphics card, as large as the largest file,
## for ever; with ten at once that was more than the pictures themselves. It is a thread of its own, because the engine (4.8) also keeps for ever what a
## task of its WorkerThreadPool has read with load().
## No shaders: for one that includes another file, load() waits until the main thread goes on, which may itself wait for a task that wants to use `upload`.

static var _row: Array[Array] = []  # group (weak) and path
static var _lock := Mutex.new()  # for everything here
static var _thread: Thread
static var _works := false
static var _one := Mutex.new()  # who has it may put something large on the graphics card

var _read: Dictionary[String, Resource] = {}
var _missing: Dictionary[String, bool] = {}


func _init(paths: Array = [], first := false) -> void:
	want(paths, first)


## first: before everything that waits already.
func want(paths: Array, first := false) -> void:
	_lock.lock()
	var new: Array[Array] = []
	for path: String in paths:
		assert(not path.ends_with(".gdshader"))
		if not _missing.has(path) and not _read.has(path):
			_missing[path] = true
			new.append([weakref(self), path])
	_row = new + _row if first else _row + new
	if new and not _works:
		_works = true
		if _thread:
			_thread.wait_to_finish()  # it has nothing to do any more
		_thread = Thread.new()
		_thread.start(_work)
	_lock.unlock()


func has(path: String) -> bool:
	_lock.lock()
	var there := _read.has(path)
	_lock.unlock()
	return there


func is_ready() -> bool:
	_lock.lock()
	var there := _missing.is_empty()
	_lock.unlock()
	return there


## Reads it at once if its turn has not come.
func take(path: String) -> Resource:
	if not has(path):
		_put(path, load(path))
	return _read[path]


func forget(path: String) -> void:
	_lock.lock()
	_missing.erase(path)
	_read.erase(path)
	_lock.unlock()


func _put(path: String, what: Resource) -> void:
	_lock.lock()
	_missing.erase(path)
	_read[path] = what
	_lock.unlock()


static func _work() -> void:
	while true:
		_lock.lock()
		var next: Array = []
		while _row and next.is_empty():
			next = _row.pop_front()
			var group: Files = next[0].get_ref()
			if group == null or not group._missing.has(next[1]):
				next = []
		_works = not next.is_empty()
		_lock.unlock()
		if next.is_empty():
			return
		var what := read(next[1])
		var whose: Files = next[0].get_ref()  # perhaps nobody wants it any more
		_lock.lock()
		if whose and whose._missing.has(next[1]):
			whose._put(next[1], what)
		_lock.unlock()


## For tasks of the WorkerThreadPool; what they read stays for ever, see above.
static func read(path: String) -> Resource:
	_one.lock()
	var what := load(path)
	_one.unlock()
	return what


## For large pictures that another thread has made.
static func upload(image: Image) -> ImageTexture:
	_one.lock()
	var made := ImageTexture.create_from_image(image)
	_one.unlock()
	return made


## Before the program ends.
static func stop() -> void:
	_lock.lock()
	_row.clear()
	_lock.unlock()
	if _thread:
		_thread.wait_to_finish()
		_thread = null
