extends SceneTree
## Usage: godot --headless --path game -s tests/recomp_launcher.gd
## Needs no original files: recomplauncher.json fits the port (programs, settings and what they are without a file), where things are kept, and what is said of a wrong copy.

var failures := 0


func _init() -> void:
	_run.call_deferred()  # the autoload is there then


func check(what: String, ok: bool, detail: Variant = "") -> void:
	print("ok   " if ok else "FAIL ", what, "  ", detail)
	failures += int(not ok)


func _run() -> void:
	var json: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ProjectSettings.globalize_path("res://").path_join("../recomplauncher.json")))
	check("the repository", json.repo == Updater.REPO)
	for part: String in ["start", "prepare"]:
		var programs: Array = json[part].program.duplicate()
		var released := Updater.PROGRAMS.values()
		programs.sort()
		released.sort()
		check("the programs of " + part, programs == released, programs)
	var source := FileAccess.get_file_as_string("res://src/settings.gd") + FileAccess.get_file_as_string("res://src/game.gd")
	for setting: Dictionary in json.settings:
		for key: String in setting.defaults:
			var name := key.trim_prefix("game/")
			var default: String = setting.defaults[key]
			var in_port := {"0": ["0", "Look.SHARP"]}.get(default, [default]) as Array
			check("the setting " + name, key != name and in_port.any(func(text: String) -> bool: return '"%s", %s)' % [name, text] in source or '"%s", %s,' % [name, text] in source), default)
			if setting.has("choices"):
				check("its first value is one of the choices", setting.choices.any(func(c: Dictionary) -> bool: return c.set.get(key) == default))

	check("without a launcher all is where it was", Home.file("settings.cfg") == "user://settings.cfg" and Home.painted("people") == "user://people")
	var dir := OS.get_user_data_dir().path_join("recomp_launcher_test")
	Home.folder = dir
	check("with one all is in its folder", Home.file("game") == dir + "/game" and Home.painted("people") == dir + "/cache/people" and DirAccess.dir_exists_absolute(dir + "/cache"))
	Home.folder = ""
	var lines := PackedStringArray()
	var code: int = load("res://src/recomp_launcher.gd").prepare(dir, func(line: String) -> void: lines.append(line))
	check("a folder without the game is refused", code == 1 and lines.size() == 1 and lines[0].begins_with("wrong-input game No Sea Legends files"), lines)
	FileAccess.open(dir.path_join("scene.res"), FileAccess.WRITE).store_string("x")
	lines.clear()
	code = load("res://src/recomp_launcher.gd").prepare(dir.get_base_dir(), func(line: String) -> void: lines.append(line))
	check("so is one that is not complete", code == 1 and lines[-1].begins_with("wrong-input game ") and lines[-1].ends_with(" more."), lines[-1])
	Updater.remove(dir)
	print("failed: ", failures)
	quit(mini(failures, 1))
