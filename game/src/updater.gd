class_name Updater
extends Node
## Looks for a newer version when the start screen opens, and puts it in when the player asks for it. After the updater of Open Fire.
##
## It asks GitHub for the latest release of REPO, one small request; without an answer nothing is said. An update downloads that release's file for
## this system (named by .github/workflows/build.yml), compares it with the SHA-256 GitHub keeps, and unpacks it into a work folder beside the program.
## Then the running program and the files beside it are moved into the work folder, the new ones take their places, and the new program starts. The next
## start removes the work folder.
##
## A version started from the source does not ask, except with `-- --update-check`. `-- --fake-update=0.9.0` shows what a newer version looks like, and
## `-- --update-test=<address>` asks that address instead of GitHub, also in an exported app, and puts in what it offers without asking.

signal found(release: Dictionary)  # a newer one: version, notes (lines), page, asset (name, url, size, digest)
signal progress(share: float, step: String)  # of the download, 0 to 1; then the step: "download", "check", "swap"
signal failed(why: String)  # nothing has changed
signal installed  # restart() starts it

const REPO := "PetterRuud/sea-legends"
const LATEST := "https://api.github.com/repos/%s/releases/latest" % REPO
const PAGE := "https://github.com/%s/releases/latest" % REPO
const HEADERS: PackedStringArray = ["User-Agent: SeaLegends-updater", "Accept: application/vnd.github+json", "X-GitHub-Api-Version: 2022-11-28"]
const FILES := {"macOS": "-macOS-universal.zip", "Windows": "-Windows-x64.zip", "Linux": "-Linux-x64.tar.gz"}  # how the names in a release end
const PROGRAMS := {"macOS": "Sea Legends.app", "Windows": "SeaLegends.exe", "Linux": "SeaLegends.x86_64"}  # what is in them
const WORK := ".sealegends-update"  # the download, the new files ("new") and the replaced ones ("old")
const EXTRAS: PackedStringArray = ["recomplauncher.json", "SeaLegends-LICENSE.txt"]  # in a release too, and not needed to play
const MOST_LINES := 6
const LONGEST := 1800  # seconds for a download

var _question: HTTPRequest
var _download: HTTPRequest
var _thread: Thread
var _release := {}
var _work := ""
var _target := {}  # where this copy was at the beginning: once the running program is moved, the system tells its new place
var _step := ""


static func current_version() -> String:
	return ProjectSettings.get_setting("application/config/version", "0")


## Asks for the latest release. `skipped`: the version the player does not want to hear about.
func check(skipped := "") -> void:
	var fake := Home.argument("--fake-update")
	if fake and not OS.has_feature("template"):
		found.emit.call_deferred({version = fake, page = PAGE, asset = {}, notes = PackedStringArray(["What is new, from the text of the release:", "· one line for each change", "· and another one"])})
		return
	var test := Home.argument("--update-test")
	var is_app := OS.has_feature("template") or "--update-check" in OS.get_cmdline_user_args()
	if _question or DisplayServer.get_name() == "headless" or not (test or is_app):
		return
	_question = HTTPRequest.new()
	_question.timeout = 15
	add_child(_question)
	_question.request_completed.connect(_answered.bind("" if test else skipped))
	if _question.request(test if test else LATEST, HEADERS) != OK:
		_question.queue_free()
		_question = null


func _answered(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray, skipped: String) -> void:
	_question.queue_free()
	_question = null
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		return
	var release := read_release(JSON.parse_string(body.get_string_from_utf8()))
	if release and is_newer(release.version, current_version()) and release.version != skipped:
		found.emit(release)


## What is needed of a release as GitHub describes it. Empty for a draft, a trial version and anything else.
static func read_release(json: Variant, system := OS.get_name()) -> Dictionary:
	if json is not Dictionary or json.get("draft", false) or json.get("prerelease", false):
		return {}
	var tag := str(json.get("tag_name", ""))
	if not tag.begins_with("v"):
		return {}
	return {version = tag.trim_prefix("v"), notes = lines(str(json.get("body", ""))), page = str(json.get("html_url", PAGE)), asset = _asset(json.get("assets"), system)}


static func _asset(assets: Variant, system: String) -> Dictionary:
	if assets is Array and FILES.has(system):
		for asset: Variant in assets:
			if asset is Dictionary and str(asset.get("name", "")).begins_with("SeaLegends-") and str(asset.name).ends_with(FILES[system]):
				var digest: Variant = asset.get("digest")
				return {name = str(asset.name).get_file(), url = str(asset.get("browser_download_url", "")), size = int(asset.get("size", 0)), digest = digest if digest is String else ""}
	return {}


## 0.10.0 is newer than 0.9.2, and 1.0.0 than 1.0.0-beta.2.
static func is_newer(a: String, b: String) -> bool:
	var x := _numbers(a)
	var y := _numbers(b)
	for i in 3:
		if x[i] != y[i]:
			return x[i] > y[i]
	if x[3] == "" or y[3] == "":
		return x[3] == "" and y[3] != ""
	return x[3].naturalnocasecmp_to(y[3]) > 0


## The three numbers of a version, and what follows a "-".
static func _numbers(version: String) -> Array:
	var text := version.strip_edges().trim_prefix("v").get_slice("+", 0)
	var parts := text.get_slice("-", 0).split(".")
	var all: Array = []
	for i in 3:
		all.append(parts[i].to_int() if i < parts.size() else 0)
	all.append(text.substr(text.find("-") + 1) if "-" in text else "")
	return all


## The first lines of the text of a release, up to its first heading, without the signs of Markdown.
static func lines(body: String) -> PackedStringArray:
	var all := PackedStringArray()
	var link := RegEx.create_from_string("\\[([^\\]]+)\\]\\([^)]*\\)")
	for raw in body.replace("\r", "").split("\n"):
		var line := raw.strip_edges()
		if line.begins_with("#") or all.size() == MOST_LINES:
			break
		if line.is_empty() or line.begins_with("!["):
			continue
		if line.begins_with("* ") or line.begins_with("- "):
			line = "· " + line.substr(2)
		all.append(link.sub(line, "$1", true).replace("**", "").replace("`", ""))
	return all


## The folder and the program of this copy. On macOS the program is the app. Empty if that is not clear.
static func _place() -> Dictionary:
	var program := OS.get_executable_path().replace("\\", "/")
	if OS.get_name() == "macOS":
		program = program.get_base_dir().get_base_dir().get_base_dir()
		if program.get_extension() != "app":
			return {}
	return {folder = program.get_base_dir(), program = program}


## Why this release cannot be put in from here; empty if it can. Then the page of the release helps.
static func problem(release: Dictionary) -> String:
	if not OS.has_feature("template"):
		return "This copy runs from the source."
	if release.asset.is_empty():
		return "It has no file for this system."
	var place := _place()
	if place.is_empty() or "/%s/" % WORK in place.program:
		return "Start the game from its own folder first."
	if "/AppTranslocation/" in place.program:
		return "macOS runs this copy from a temporary place. Move Sea Legends to Applications and start it there."
	var trial: String = place.folder.path_join(".sealegends-trial")
	var file := FileAccess.open(trial, FileAccess.WRITE)
	if file == null:
		return "The folder of the game cannot be changed."
	file.close()
	DirAccess.remove_absolute(trial)
	return ""


func install(release: Dictionary) -> void:
	var why := problem(release)
	if why:
		failed.emit(why)
		return
	cancel()
	_release = release
	_target = _place()
	_work = _target.folder.path_join(WORK)
	remove(_work)
	DirAccess.make_dir_recursive_absolute(_work.path_join("new"))
	_download = HTTPRequest.new()
	_download.use_threads = true
	_download.timeout = LONGEST
	_download.download_file = _work.path_join(release.asset.name)
	FileAccess.open(_download.download_file, FileAccess.WRITE)  # from now on is_busy
	add_child(_download)
	_download.request_completed.connect(_downloaded)
	_step = "download"
	if _download.request(release.asset.url, [HEADERS[0]]) != OK:
		_give_up("The download did not start.")


## Stops a download. Nothing has been replaced yet.
func cancel() -> void:
	if _step == "download":
		_download.cancel_request()
		_download.queue_free()
		remove(_work)
		_step = ""


func _process(_delta: float) -> void:
	if _step == "download":
		var size := maxi(_download.get_body_size(), _release.asset.size)
		progress.emit(clampf(float(_download.get_downloaded_bytes()) / maxi(size, 1), 0, 1), _step)
	elif _step == "check" and not _thread.is_alive():
		var why: String = _thread.wait_to_finish()
		_thread = null
		if why:
			return _give_up(why)
		_step = "swap"
		progress.emit(1, _step)
		why = swap(_work, _target.folder, _target.program, PROGRAMS[OS.get_name()])
		_step = ""
		if why:
			failed.emit(why)  # the work folder stays: if a file could not be moved back, it is there
		else:
			DirAccess.remove_absolute(_work.path_join(_release.asset.name))
			installed.emit()


func _downloaded(result: int, code: int, _headers: PackedStringArray, _body: PackedByteArray) -> void:
	_download.queue_free()
	if result != HTTPRequest.RESULT_SUCCESS or code != 200:
		return _give_up("The download failed (%s)." % ("no connection" if result != HTTPRequest.RESULT_SUCCESS else "answer %d" % code))
	_step = "check"
	progress.emit(1, _step)
	_thread = Thread.new()
	_thread.start(check_and_unpack.bind(_work.path_join(_release.asset.name), _release.asset.digest, _work.path_join("new"), PROGRAMS[OS.get_name()]))


func _give_up(why: String) -> void:
	_step = ""
	remove(_work)
	failed.emit(why)


func _exit_tree() -> void:
	cancel()
	if _thread:
		_thread.wait_to_finish()


## Returns what is wrong, or nothing.
static func check_and_unpack(file: String, digest: String, into: String, program: String) -> String:
	if not digest.begins_with("sha256:") or FileAccess.get_sha256(file) != digest.trim_prefix("sha256:").to_lower():
		return "The download is damaged."
	DirAccess.make_dir_recursive_absolute(into)
	var worked := false
	if file.ends_with(".tar.gz"):
		worked = OS.execute("tar", ["-xzf", file, "-C", into]) == 0
	elif OS.get_name() == "macOS":  # it keeps the links and rights of an app
		worked = OS.execute("/usr/bin/ditto", ["-x", "-k", file, into]) == 0
	else:
		worked = _unzip(file, into)
	if not worked:
		return "The download could not be unpacked."
	return "" if _exists(into.path_join(program)) else "The game is not in the download."


static func _unzip(file: String, into: String) -> bool:
	var zip := ZIPReader.new()
	if zip.open(file) != OK:
		return false
	for path in zip.get_files():
		if path.is_absolute_path() or ".." in path or ":" in path:
			return false
		if path.ends_with("/"):
			continue
		DirAccess.make_dir_recursive_absolute(into.path_join(path).get_base_dir())
		var to := FileAccess.open(into.path_join(path), FileAccess.WRITE)
		if to == null or not to.store_buffer(zip.read_file(path)):
			return false
	return true


static func _exists(path: String) -> bool:
	return FileAccess.file_exists(path) or DirAccess.dir_exists_absolute(path)


## Puts what is in `work`/new into the folder of the game, and what was there into `work`/old: a running program can be moved, but not removed.
## The new program gets the name the player gave the old one. If something fails, all goes back.
static func swap(work: String, folder: String, program: String, name_in_release: String) -> String:
	var fresh := DirAccess.open(work.path_join("new"))
	if fresh == null:
		return "The unpacked update is missing."
	fresh.include_hidden = true
	var old := work.path_join("old")
	DirAccess.make_dir_recursive_absolute(old)
	var done: Array[Array] = []
	for name in fresh.get_files() + fresh.get_directories():
		var target := program if name == name_in_release else folder.path_join(name)
		var had := _exists(target)
		if name in EXTRAS and not had:
			continue  # it would lie among other programs, as in the folder for them on a Mac
		if had and DirAccess.rename_absolute(target, old.path_join(name)) != OK:
			_undo(done)
			return "The old %s could not be moved." % target.get_file()
		done.append([target, old.path_join(name) if had else "", work.path_join("new").path_join(name)])
		if DirAccess.rename_absolute(done[-1][2], target) != OK:
			_undo(done)
			return "The new %s could not be put in its place." % name
		if name == name_in_release and OS.get_name() == "Linux":
			FileAccess.set_unix_permissions(target, 0b111_101_101)
	return ""


static func _undo(done: Array[Array]) -> void:
	done.reverse()
	for move in done:
		if not _exists(move[2]):
			DirAccess.rename_absolute(move[0], move[2])
		if move[1]:
			DirAccess.rename_absolute(move[1], move[0])


## Starts the new program and ends this one.
func restart() -> void:
	var words := PackedStringArray(["--"]) + OS.get_cmdline_user_args()
	if OS.get_name() == "macOS":
		OS.create_process("/usr/bin/open", PackedStringArray(["-n", _target.program, "--args"]) + words)
	else:
		OS.create_process(_target.program, words)
	get_tree().quit()


## Removes what the last update left. On Windows a program that is still closing cannot be removed; then it goes at a later start.
static func clean_up() -> void:
	var place := _place()
	if OS.has_feature("template") and place and not "/%s/" % WORK in place.program and not is_busy(place.folder.path_join(WORK)):
		remove(place.folder.path_join(WORK))


## Whether an update is just being put in, by this copy of the game or another one: then the download still lies there.
static func is_busy(work: String) -> bool:
	for file in DirAccess.get_files_at(work) if DirAccess.dir_exists_absolute(work) else PackedStringArray():
		if Time.get_unix_time_from_system() - FileAccess.get_modified_time(work.path_join(file)) < LONGEST:
			return true
	return false


## Removes a folder with all that is in it, without following links.
static func remove(path: String) -> void:
	var folder := DirAccess.open(path)
	if folder == null:
		return
	folder.include_hidden = true
	for name in folder.get_files():
		folder.remove(name)
	for name in folder.get_directories():
		if folder.is_link(name):
			folder.remove(name)
		else:
			remove(path.path_join(name))
	DirAccess.remove_absolute(path)
