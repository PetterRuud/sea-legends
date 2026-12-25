extends SceneTree
## Usage: godot --headless --path game -s tests/library.gd
## Needs no original files: checks that the game library loads, and that a missing game is reported instead of crashing or closing the window.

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


func _shell() -> void:
	await process_frame
	var data := root.get_node("GameData")
	data.folder = ""
	data.cd = ""
	var scene: Node = load("res://src/game.tscn").instantiate()
	root.add_child(scene)
	check("the window says so and stays open", scene._game == null and scene.message.visible, scene.message.text)
	scene.free()
	quit(mini(failures, 1))
