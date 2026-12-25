class_name Home
## Where the port keeps what is its own: settings, saves and painted pictures. That is `user://`, unless RecompLauncher (`RECOMPLAUNCHER_DATA`) or
## `-- --data=<folder>` names another folder. The original's files are only read, wherever they are.

static var folder := _find()


static func _find() -> String:
	var given := OS.get_environment("RECOMPLAUNCHER_DATA")
	return given if given else argument("--data")


## The value of `name=value` after the `--` of the command line, or nothing.
static func argument(name: String) -> String:
	for text in OS.get_cmdline_user_args():
		if text.begins_with(name + "="):
			return text.trim_prefix(name + "=")
	return ""


static func file(name: String) -> String:
	return folder.path_join(name) if folder else "user://" + name


## For what can be made again from the player's copy. RecompLauncher leaves a folder of this name out when it keeps copies of the saves.
static func painted(name: String) -> String:
	if folder.is_empty():
		return "user://" + name
	DirAccess.make_dir_recursive_absolute(folder.path_join("cache"))
	return folder.path_join("cache").path_join(name)
