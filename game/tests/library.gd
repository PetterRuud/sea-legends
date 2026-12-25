extends SceneTree
## Usage: godot --headless --path game -s tests/library.gd
## Needs no original files: checks that the game library loads, that a missing game is reported instead of crashing or closing the window, and which CD is taken.

var failures := 0


func check(what: String, ok: bool, detail: Variant = "") -> void:
	print("ok   " if ok else "FAIL ", what, "  ", detail)
	failures += int(not ok)


func _init() -> void:
	if not ClassDB.class_exists("OriginalGame"):
		printerr("FAIL the library was not loaded")
		quit(1)
		return
	var game: Object = ClassDB.instantiate("OriginalGame")
	var error: String = game.start("/nowhere", "", ProjectSettings.globalize_path("user://library_test"), false, 0)
	game.free()
	check("a missing game is reported", not error.is_empty(), error)
	_shell.call_deferred()


## Other .bin and .iso files lie near the game's own: a file of something else, and the CD of another program.
func _check_cd(data: Node) -> void:
	var dir := "user://library_test/cd"
	var made := {"a/a.bin": _cd(2048, 0, "").slice(0, 30000), "b/other.iso": _cd(2048, 0, "README.TXT"), "c/game.bin": _cd(2352, 16, "SCENE.RES")}
	for name_: String in made:
		DirAccess.make_dir_recursive_absolute(dir.path_join(name_).get_base_dir())
		FileAccess.open(dir.path_join(name_), FileAccess.WRITE).store_buffer(made[name_])
	check("the CD of the game is found among others", data.find_cd(dir) == dir.path_join("c/game.bin"), data.find_cd(dir))
	check("a file that is no CD is none", data.find_cd(dir.path_join("a")) == "" and data.find_cd(dir.path_join("b")) == dir.path_join("b/other.iso"))


## The beginning of a CD with one file.
func _cd(sector: int, skip: int, file_name: String) -> PackedByteArray:
	var all := PackedByteArray()
	all.resize(24 * sector)
	for part in [[16, 1, "CD001"], [20, 33, file_name + ";1"]]:
		var bytes: PackedByteArray = part[2].to_ascii_buffer()
		for i in bytes.size():
			all[part[0] * sector + skip + part[1] + i] = bytes[i]
	return all


func _shell() -> void:
	await process_frame
	var data := root.get_node("GameData")
	data.folder = ""
	data.cd = ""
	_check_cd(data)
	var scene: Node = load("res://src/game.tscn").instantiate()
	root.add_child(scene)
	check("the window says so and stays open", scene._game == null and scene.message.visible, scene.message.text)
	scene.free()
	quit(mini(failures, 1))
