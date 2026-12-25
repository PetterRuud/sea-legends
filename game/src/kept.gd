class_name Kept
## What the painter (painter.gd) has made is kept on this computer, one small file for each picture, so that it is made only once. The name of a file says how it was made
## (a number), which picture it is, and by a hash what it was made from: when one of these is another, the picture is made again and the old file goes. For threads.

const QUALITY := 0.92
const NEAR := 4  # the places of a town have numbers that follow each other


class Left:
	extends RefCounted
	## Those that were not made yet. They are made for later, when there is time: first what is near the place the player is in.
	var _places := {}  # of each, the number of its place
	var _near := -1
	var _best: Variant

	func add(what: Variant, place: int) -> void:
		_places[what] = place
		_near = -1

	func erase(what: Variant) -> void:
		if _places.erase(what):
			_near = -1

	func size() -> int:
		return _places.size()

	## The nearest one; null if there is none, or none that is near and only those are wanted.
	func next(near: int, only_near := false) -> Variant:
		if near != _near:
			_near = near
			_best = null
			for what: Variant in _places:
				if _best == null or absi(_places[what] - near) < absi(_places[_best] - near):
					_best = what
		return null if _best == null or only_near and absi(_places[_best] - near) > NEAR else _best


## The files of all that were made in this way: name: file.
static func all(folder: String, version: int) -> Dictionary[String, String]:
	var out: Dictionary[String, String] = {}
	if DirAccess.dir_exists_absolute(folder):
		for file in DirAccess.get_files_at(folder):
			if file.get_extension() == "webp" and file.get_slice("_", 0) == str(version):
				out[file.get_slice("_", 1)] = folder.path_join(file)
	return out


static func find(folder: String, version: int, name: String) -> String:
	return all(folder, version).get(name, "")


static func file_of(folder: String, version: int, name: String, from: PackedByteArray) -> String:
	var hash_ := HashingContext.new()
	hash_.start(HashingContext.HASH_MD5)
	hash_.update(from)
	return folder.path_join("%d_%s_%s.webp" % [version, name, hash_.finish().hex_encode().left(8)])


## Null if it was not made yet.
static func read(file: String, size: Vector2i) -> Image:
	if not FileAccess.file_exists(file):
		return null
	var image := Image.load_from_file(file)
	if image == null or image.get_size() != size:
		return null
	image.convert(Image.FORMAT_RGBA8)
	return image


## The old ones go when the new one is complete. That is only known when it is read again: a disk that is full makes no error.
static func write(image: Image, file: String) -> void:
	var folder := file.get_base_dir()
	DirAccess.make_dir_recursive_absolute(folder)
	var part := "%s.%d.part" % [file, OS.get_process_id()]
	var data := image.save_webp_to_buffer(true, QUALITY)
	var to := FileAccess.open(part, FileAccess.WRITE)
	if to:
		to.store_buffer(data)
		to.close()
	if to == null or data.is_empty() or FileAccess.get_file_as_bytes(part) != data or DirAccess.rename_absolute(part, file) != OK:
		push_warning("A painting cannot be kept in " + folder)
		DirAccess.remove_absolute(part)
		return
	var this := file.get_file()
	for old in DirAccess.get_files_at(folder):
		if old != this and old.get_extension() in ["webp", "part"] and (old.get_slice("_", 0) != this.get_slice("_", 0) or old.get_slice("_", 1) == this.get_slice("_", 1)):
			DirAccess.remove_absolute(folder.path_join(old))
