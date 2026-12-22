extends SceneTree
## Usage: godot --headless --path game -s tests/library.gd
## Needs no original files: checks that the game library loads and reports a missing game instead of crashing.


func _init() -> void:
	if not ClassDB.class_exists("OriginalGame"):
		printerr("FAIL the library was not loaded")
		quit(1)
		return
	var game: Object = ClassDB.instantiate("OriginalGame")
	var error: String = game.start("/nowhere", "", ProjectSettings.globalize_path("user://library_test"), false, 0)
	game.free()
	print("ok: " if error else "FAIL no error", error)
	quit(0 if error else 1)
