extends Node
## Locates the player's own copy of the original game and opens its archives.

const MANIFEST_PATH := "res://data/original_files.json"

static var SETTINGS_PATH := Home.file("settings.cfg")

## Folder holding the .RES files; empty until a valid copy is chosen.
var folder := ""
## CD image (.bin or .iso) or folder near the game; empty if there is none. The installed game runs without it.
var cd := ""
var _files := {}
var _archives := {}


func _ready() -> void:
	var given := locate(Home.argument("--game"))
	if given and check(given, false).is_empty():
		_use(given)
		return
	var config := ConfigFile.new()
	if config.load(SETTINGS_PATH) == OK:
		var saved: String = config.get_value("game", "folder", "")
		if saved and check(saved, false).is_empty():
			_use(saved)


## Checks a folder, or its SL subfolders, and remembers it if it is complete.
## Returns the problems found; empty means success.
func choose(picked: String) -> PackedStringArray:
	var problems := examine(picked)
	if problems.is_empty():
		_use(locate(picked))
		save_setting("folder", folder)
	return problems


## Compares every byte of a copy with the known original.
static func examine(picked: String, progress := Callable()) -> PackedStringArray:
	var found := locate(picked)
	return check(found, true, progress) if found else PackedStringArray(["No Sea Legends files (such as SCENE.RES) were found in this folder."])


## Finds the folder that holds SCENE.RES, looking at most three levels down.
static func locate(start: String, depth := 3) -> String:
	if start.is_empty():
		return ""
	if _list(start).has("SCENE.RES"):
		return start
	if depth > 0:
		for sub in DirAccess.get_directories_at(start):
			var found := locate(start.path_join(sub), depth - 1)
			if found:
				return found
	return ""


## Finds the CD image at most two levels below a folder: the first one with the files of the game, else the first one of any CD.
static func find_cd(start: String) -> String:
	var other := ""
	for path in _images(start, 2):
		var file := FileAccess.open(path, FileAccess.READ)
		for form: Vector2i in [Vector2i(2352, 16), Vector2i(2048, 0), Vector2i(2352, 24)] if file else []:  # as native/files.h reads them
			file.seek(16 * form.x + form.y)
			var begin := file.get_buffer(64 * 2352).hex_encode()  # what the CD is, and then the names of its files
			if begin.substr(2, 10) != "CD001".to_ascii_buffer().hex_encode():
				continue
			if "SCENE.RES".to_ascii_buffer().hex_encode() in begin:
				return path
			other = other if other else path
	return other


static func _images(start: String, depth: int) -> PackedStringArray:
	var found := PackedStringArray()
	for file_name in DirAccess.get_files_at(start):
		if file_name.get_extension().to_lower() in ["bin", "iso"]:
			found.append(start.path_join(file_name))
	if depth > 0:
		for sub in DirAccess.get_directories_at(start):
			found.append_array(_images(start.path_join(sub), depth - 1))
	return found


## A value from the settings file.
func setting(key: String, default: Variant) -> Variant:
	var config := ConfigFile.new()
	return config.get_value("game", key, default) if config.load(SETTINGS_PATH) == OK else default


func save_setting(key: String, value: Variant) -> void:
	var config := ConfigFile.new()
	config.load(SETTINGS_PATH)
	config.set_value("game", key, value)
	var err := config.save(SETTINGS_PATH)
	if err != OK:
		push_warning("Could not save settings: %s" % error_string(err))


## Compares a folder with the known original. Hashing is thorough but reads every file.
static func check(path: String, with_hashes: bool, progress := Callable()) -> PackedStringArray:
	var problems := PackedStringArray()
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MANIFEST_PATH))
	var present := _list(path)
	var done := 0
	for file_name: String in manifest:
		if progress.is_valid():
			progress.call(float(done) / manifest.size())
		done += 1
		if not present.has(file_name):
			problems.append("%s is missing" % file_name)
			continue
		var full := path.path_join(present[file_name])
		var file := FileAccess.open(full, FileAccess.READ)
		if file == null:
			problems.append("%s cannot be read" % file_name)
		elif file.get_length() != int(manifest[file_name].size):
			problems.append("%s has the wrong size" % file_name)
		elif with_hashes and FileAccess.get_sha256(full) != manifest[file_name].sha256:
			problems.append("%s differs from the known original" % file_name)
	return problems


## Opens an archive by its original name, e.g. "SKYS.RES". Null if unavailable.
func archive(archive_name: String) -> ResArchive:
	var key := archive_name.to_upper()
	if not _archives.has(key):
		if not _files.has(key):
			push_error("No archive named %s" % key)
			return null
		var opened := ResArchive.open(folder.path_join(_files[key]))
		if opened == null:
			return null
		_archives[key] = opened
	return _archives[key]


func archive_names() -> PackedStringArray:
	var names := PackedStringArray()
	for key: String in _files:
		if key.get_extension() in ["RES", "ANR"]:
			names.append(key)
	names.sort()
	return names


func _use(path: String) -> void:
	folder = path
	cd = find_cd(path.get_base_dir())
	_files = _list(path)
	_archives.clear()


## Upper-case name to actual name, since DOS copies vary in case.
static func _list(path: String) -> Dictionary:
	var result := {}
	for file_name in DirAccess.get_files_at(path):
		result[file_name.to_upper()] = file_name
	return result
