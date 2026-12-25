extends SceneTree
## Usage: godot --headless --path game -s tests/updater.gd
## Needs no original files and no network: which version is newer, what is read of a release, and that the files change places or all stay.

var failures := 0
var dir := OS.get_user_data_dir().path_join("updater_test")


func check(what: String, ok: bool) -> void:
	print("ok   " if ok else "FAIL ", what)
	failures += int(not ok)


func write(path: String, text: String) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	FileAccess.open(path, FileAccess.WRITE).store_string(text)


func read(path: String) -> String:
	return FileAccess.get_file_as_string(path) if FileAccess.file_exists(path) else ""


func _init() -> void:
	for pair in [["0.2.0", "0.1.0"], ["0.10.0", "0.9.2"], ["v1.0.0", "0.9"], ["1.0.0", "1.0.0-beta.2"], ["1.0.0-beta.10", "1.0.0-beta.9"], ["0.1.1", "0.1"]]:
		check("%s is newer than %s" % pair, Updater.is_newer(pair[0], pair[1]) and not Updater.is_newer(pair[1], pair[0]))
	check("the same version is not newer", not Updater.is_newer("0.1.0", "0.1.0") and not Updater.is_newer("0.1", "v0.1.0"))
	check("this copy has a version", Updater.is_newer(Updater.current_version(), "0.0.0"))

	var assets := []
	for file in ["SeaLegends-v0.2.0-Windows-x64.zip", "SeaLegends-v0.2.0-macOS-universal.zip", "SeaLegends-v0.2.0-Linux-x64.tar.gz"]:
		assets.append({name = file, browser_download_url = "https://example.invalid/" + file, size = 1000.0, digest = "sha256:ab"})
	var body := "New maps and **menus**.\r\n\r\n- A [sword fight](https://example.invalid)\n* `Pointers`\n![picture](x.png)\n## More\nnot shown"
	var json := {tag_name = "v0.2.0", draft = false, prerelease = false, html_url = "https://example.invalid/page", body = body, assets = assets}
	for system: String in Updater.FILES:
		check("%s gets its own file" % system, Updater.read_release(json, system).asset.name == "SeaLegends-v0.2.0" + Updater.FILES[system])
	check("another system gets none", Updater.read_release(json, "Android").asset.is_empty())
	check("the text of a release", Updater.read_release(json).notes == PackedStringArray(["New maps and menus.", "· A sword fight", "· Pointers"]))
	check("at most six lines", Updater.lines("a\n".repeat(20)).size() == 6)
	check("no drafts", Updater.read_release(json.merged({draft = true}, true)).is_empty())
	check("no trial versions", Updater.read_release(json.merged({prerelease = true}, true)).is_empty())
	check("nothing else", Updater.read_release(null).is_empty() and Updater.read_release([1]).is_empty() and Updater.read_release({tag_name = "nightly"}).is_empty())
	check("a release without files", Updater.read_release({tag_name = "v9.0.0", assets = null}).asset.is_empty())

	Updater.remove(dir)
	var file := dir.path_join("new.zip")
	DirAccess.make_dir_recursive_absolute(dir)
	var zip := ZIPPacker.new()
	zip.open(file)
	for entry in [["SeaLegends.exe", "new"], ["library.dll", "new library"]]:
		zip.start_file(entry[0])
		zip.write_file(entry[1].to_utf8_buffer())
		zip.close_file()
	zip.close()
	var digest := "sha256:" + FileAccess.get_sha256(file)
	var game := dir.path_join("game")
	var work := game.path_join(Updater.WORK)
	check("unpacked", Updater.check_and_unpack(file, digest, work.path_join("new"), "SeaLegends.exe") == "" and read(work.path_join("new/library.dll")) == "new library")
	check("a damaged download stops", Updater.check_and_unpack(file, "sha256:" + "0".repeat(64), dir.path_join("a"), "SeaLegends.exe") != "")
	check("so does one that cannot be compared", Updater.check_and_unpack(file, "", dir.path_join("a"), "SeaLegends.exe") != "")
	check("so does one without the game", Updater.check_and_unpack(file, digest, dir.path_join("b"), "Other.exe") != "")

	write(game.path_join("My game.exe"), "old")
	write(game.path_join("library.dll"), "old library")
	write(game.path_join("mine.txt"), "mine")
	check("changed places", Updater.swap(work, game, game.path_join("My game.exe"), "SeaLegends.exe") == "")
	check("the new game has the name of the old one", read(game.path_join("My game.exe")) == "new" and not FileAccess.file_exists(game.path_join("SeaLegends.exe")))
	check("the library is new, other files stay", read(game.path_join("library.dll")) == "new library" and read(game.path_join("mine.txt")) == "mine")
	check("the old ones are kept until the next start", read(work.path_join("old/SeaLegends.exe")) == "old" and read(work.path_join("old/library.dll")) == "old library")

	check("nothing is going on there", not Updater.is_busy(work))
	write(work.path_join("SeaLegends.zip"), "the beginning")
	check("a download is not removed by another copy of the game", Updater.is_busy(work))

	Updater.remove(work)
	write(work.path_join("new/recomplauncher.json"), "new")
	write(work.path_join("new/SeaLegends-LICENSE.txt"), "new")
	check("the file for launchers comes only where there was one", Updater.swap(work, game, game.path_join("My game.exe"), "SeaLegends.exe") == "" and not FileAccess.file_exists(game.path_join("recomplauncher.json")))
	write(game.path_join("recomplauncher.json"), "old")
	Updater.swap(work, game, game.path_join("My game.exe"), "SeaLegends.exe")
	check("and there it is new", read(game.path_join("recomplauncher.json")) == "new")
	check("nor does the licence", not FileAccess.file_exists(game.path_join("SeaLegends-LICENSE.txt")))

	Updater.remove(work)
	write(work.path_join("new/SeaLegends.exe"), "newer")
	write(work.path_join("new/library.dll"), "newer library")
	write(work.path_join("old/library.dll/in the way"), "x")  # so that the old library cannot be moved there
	check("a change that fails says so", Updater.swap(work, game, game.path_join("My game.exe"), "SeaLegends.exe") != "")
	check("and all is as before", read(game.path_join("My game.exe")) == "new" and read(game.path_join("library.dll")) == "new library" and read(work.path_join("new/SeaLegends.exe")) == "newer" and read(work.path_join("new/library.dll")) == "newer library")
	Updater.remove(dir)
	check("the folder of the test is gone", not DirAccess.dir_exists_absolute(dir))
	print("failed: ", failures)
	quit(mini(failures, 1))
