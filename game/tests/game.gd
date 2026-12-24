extends SceneTree
## Usage: godot --path game -s tests/game.gd -- <game folder> <out.png> [seconds]
## Starts the game through the real scene and saves what the window shows.


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var data := root.get_node("GameData")
	data._use(data.locate(args[0]))
	var scene: Node = load("res://src/game.tscn").instantiate()
	root.add_child(scene)
	var seconds := float(args[2]) if args.size() > 2 else 8.0
	await create_timer(seconds).timeout
	var game: Object = scene._game
	if game == null:
		printerr("FAIL ", scene.message.text)
		quit(1)
		return
	print("game time %d ms after %.0f s, load %.0f%%, running %d" % [game.get_time(), seconds, game.get_load() * 100, game.is_running()])
	await process_frame; RenderingServer.force_draw(false)
	root.get_texture().get_image().save_png(args[1])
	quit()
