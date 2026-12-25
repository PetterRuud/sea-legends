class_name RecompLauncher
## What the port does for RecompLauncher (recomplauncher.com), which installs, updates and starts games. recomplauncher.json tells it how; see DEVELOPMENT.md.
## It starts the game with `RECOMPLAUNCHER` set, a folder of its own for everything the port writes (home.gd), and
## - `-- --prepare --game=<the player's copy>`, without a window: compares the copy with the known original and ends;
## - `-- --play --game=<the player's copy>`: the game at once, without the start screen.

static var is_here := OS.get_environment("RECOMPLAUNCHER") != ""
## Started from its view for controllers: full screen, whatever the settings say, until the player changes that in the game.
static var big_picture := OS.get_environment("RECOMPLAUNCHER_MODE") == "bigpicture"


static func wants(what: String) -> bool:
	return what in OS.get_cmdline_user_args()


## Compares the copy file by file and prints what RecompLauncher reads. Returns the exit code.
static func prepare(copy: String, say: Callable = print) -> int:
	var problems := GameData.examine(copy, func(share: float) -> void: say.call("progress %.2f Checking your copy" % share))
	if problems.is_empty():
		say.call("progress 1 Your copy is complete")
		return 0
	var more := " and %d more" % (problems.size() - 3) if problems.size() > 3 else ""
	say.call("wrong-input game " + ", ".join(problems.slice(0, 3)) + more + ("" if problems[0].ends_with(".") else "."))
	return 1
