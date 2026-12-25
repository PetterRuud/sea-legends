extends SceneTree
## Tests what the port adds. Changes settings, so give it a home folder of its own:
##   HOME=<empty folder> godot --path game -s tests/features.gd -- <game folder> <folder for pictures> [a snapshot taken while fencing] [one in a battle] [one in the main menu] [one in a shop] [one next to someone to talk to] [one of the book at the start] [one with prices in the notebook] [one with the Indian treasure] [and one in a battle near land]

var scene: Node
var out := ""
var failed := 0


func _init() -> void:
	_run.call_deferred()


func check(what: String, ok: bool, detail: Variant = "") -> void:
	print("ok   " if ok else "FAIL ", what, "  ", detail)
	failed += int(not ok)


func wait(seconds: float) -> void:
	await create_timer(seconds).timeout


## Until it is so; a busy computer needs longer.
func wait_for(what: Callable, seconds := 10.0) -> void:
	var end := Time.get_ticks_msec() + int(seconds * 1000)
	while not what.call() and Time.get_ticks_msec() < end:
		await process_frame


## The game stands still while another window has the focus, but the test has to go on, as somebody may work beside it.
func _stay_awake() -> void:
	if is_instance_valid(scene) and scene.get("_focused") == false and scene.get("_game"):
		scene._focused = true
		Engine.max_fps = 0
		scene._update_pause()


func press(code: Key, ctrl := false) -> void:
	for down in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = code
		e.keycode = code
		e.ctrl_pressed = ctrl
		e.pressed = down
		Input.parse_input_event(e)
		await wait(0.1)


## How far the course of the other ship on the map bends from one step of the game to the next while the player's ship turns right and left; before it how far that turned.
func _bend_in_a_turn(game: Object) -> Array[float]:
	var places: Array[Vector2] = []
	var worst := 0.0
	var headings := {}
	var last: PackedByteArray = []
	for code: int in [0x4d, 0x4b]:
		game.key(0xe0)
		game.key(code)
		var end := Time.get_ticks_msec() + 2500
		while Time.get_ticks_msec() < end:
			await wait(0.02)
			var sea: PackedByteArray = game.picture_sea().slice(0, 92)
			var ships: PackedInt32Array = game.picture_ships().to_int32_array()
			if sea == last or ships.size() < NewShips.NUMBERS or sea != game.picture_sea().slice(0, 92):
				continue
			last = sea
			var numbers := sea.to_int32_array()
			headings[numbers[5]] = true
			var there := Vector2(ships[6], ships[7]).rotated(-numbers[5] * TAU / 1000)  # to the right and ahead
			places.append(Vector2(numbers[13], numbers[14]) / 16 + there)
			if places.size() > 2:
				var bend := places[-1] - 2 * places[-2] + places[-3]
				worst = maxf(worst, Vector2(wrapf(bend.x, -2048, 2048), wrapf(bend.y, -2048, 2048)).length())  # the map repeats
		game.key(0xe0)
		game.key(code | 0x80)
	return [float(headings.size()), worst]


func axis(which: JoyAxis, value: float) -> void:
	var e := InputEventJoypadMotion.new()
	e.axis = which
	e.axis_value = value
	Input.parse_input_event(e)


func button(which: JoyButton, down: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.button_index = which
	e.pressed = down
	Input.parse_input_event(e)


func shot(name: String) -> void:
	await process_frame; RenderingServer.force_draw(false)
	root.get_texture().get_image().save_png(out.path_join(name + ".png"))


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[1]
	process_frame.connect(_stay_awake)
	var data := root.get_node("GameData")
	data._use(data.locate(args[0]))
	data.save_setting("skip_intro", true)
	data.save_setting("save_anywhere", false)
	data.save_setting("keys", {})
	data.save_setting("fencing_keys", {})
	if FileAccess.file_exists("user://icons_with_people.bin"):
		DirAccess.remove_absolute("user://icons_with_people.bin")  # so that they are made

	var settings: GDScript = load("res://src/settings.gd")
	var bindings := {KEY_ALT: KEY_F, KEY_F: KEY_ALT}
	check("moved key", settings.translate(KEY_F, bindings) == KEY_ALT)
	check("old key is free", settings.translate(KEY_ALT, {KEY_ALT: KEY_F}) == KEY_NONE)
	check("other keys stay", settings.translate(KEY_A, bindings) == KEY_A)
	check("Q is a diagonal while fencing", settings.fencing_key(KEY_Q, {}) == KEY_KP_7)
	check("a moved diagonal", settings.fencing_key(KEY_U, {KEY_KP_7: KEY_U}) == KEY_KP_7 and settings.fencing_key(KEY_Q, {KEY_KP_7: KEY_U}) == KEY_NONE)

	_kept_paintings()

	scene = load("res://src/game.tscn").instantiate()
	root.add_child(scene)
	await wait(7)
	var game: Object = scene._game
	await shot("1_menu_after_skip")
	check("menu reached in 7 s", scene._texture.get_width() == 640 and scene._texture.get_height() == 480, scene._texture.get_size())

	var old := FileAccess.get_md5(scene.QUICK_SAVE)  # empty if there is none
	await press(KEY_S, true)
	check("no quick save when it is off", FileAccess.get_md5(scene.QUICK_SAVE) == old)
	data.save_setting("save_anywhere", true)
	await press(KEY_S, true)
	check("quick save", FileAccess.file_exists(scene.QUICK_SAVE), FileAccess.get_file_as_bytes(scene.QUICK_SAVE).size())
	var saved_at: float = game.get_time()

	await press(KEY_ENTER)
	await wait(1)
	await press(KEY_ENTER)
	await wait(3)
	await shot("2_sailing")
	var from: float = game.get_time()
	var clock := Time.get_ticks_usec()
	await press(KEY_F, true)
	await wait(4)
	check("fast forward", (game.get_time() - from) / ((Time.get_ticks_usec() - clock) / 1000.0) > 2.5, (game.get_time() - from) / ((Time.get_ticks_usec() - clock) / 1000.0))
	await shot("3_fast")
	await press(KEY_F, true)

	await press(KEY_L, true)
	check("quick load goes back in time", game.get_time() < saved_at + 1500, [saved_at, game.get_time()])
	await wait(0.5)
	await shot("4_loaded")
	scene.quick_load()
	check("still running after loading twice", game.is_running() == 1, game.get_error())
	var corrections: int = game.get_corrections()
	data.save_setting("battle_fixes", true)
	scene._close_menu()
	check("corrections of the original are in place", corrections > 30 and game.get_corrections() == corrections + 11, [corrections, game.get_corrections()])
	data.save_setting("battle_fixes", false)
	data.save_setting("contact", false)
	scene._close_menu()
	check("ships that touch, as in the original", game.get_corrections() == corrections - 2, game.get_corrections())
	data.save_setting("contact", true)
	data.save_setting("trade_fix", true)
	scene._close_menu()
	check("the one for trade is on its own", game.get_corrections() == corrections + 1, game.get_corrections())
	data.save_setting("trade_fix", false)
	scene._close_menu()
	check("and they can be taken back", game.get_corrections() == corrections, game.get_corrections())

	# A damaged quick save must not harm the running game.
	check("damaged save is refused", game.load_state(game.save_state().slice(0, 5000000)) != "", game.load_state(PackedByteArray([1, 2, 3])))
	var damaged: PackedByteArray = game.save_state()
	damaged[damaged.size() / 2] ^= 1
	check("so is one with a single wrong bit", game.load_state(damaged) != "", game.load_state(damaged))
	await wait_for(func() -> bool: return game.is_running() == 1, 5)
	check("and the game goes on", game.is_running() == 1)

	# The controller, if the system lets the test pretend there is one.
	scene._pointer = Vector2(320, 240)  # the real mouse may be over the window
	var before: Vector2 = scene._pointer
	scene.pad._read(0, 0, 0.1, {})
	axis(JOY_AXIS_LEFT_X, 1.0)
	await wait(0.1)
	scene.pad._read(0, 0, 0.1, {})
	check("stick moves the pointer", scene._pointer.x > before.x + 20, scene._pointer)
	var want := {}
	scene.pad._read(0, 1, 0.1, want)
	check("stick turns the ship", want.has(KEY_RIGHT), want)
	want = {}
	axis(JOY_AXIS_LEFT_Y, -1.0)
	await wait(0.1)
	scene.pad._read(0, 2, 0.1, want)
	check("diagonal while fencing", want.has(KEY_KP_9), want)
	axis(JOY_AXIS_LEFT_X, 0)
	axis(JOY_AXIS_LEFT_Y, 0)
	button(JOY_BUTTON_A, true)
	await wait(0.1)
	want = {}
	scene.pad._read(0, 1, 0.1, want)
	check("A fires", want.has(KEY_ALT), want)
	button(JOY_BUTTON_A, false)
	button(JOY_BUTTON_START, true)
	await wait(0.2)
	button(JOY_BUTTON_START, false)
	check("Start opens the menu", scene.menu.visible)
	var paused_at: float = game.get_time()
	await wait(0.5)
	check("the game waits meanwhile", game.get_time() - paused_at < 20)
	await shot("5_port_menu")
	scene.menu._show_settings(true)
	await wait(0.3)
	check("settings fill the window", scene.menu._panel.size == Vector2(640, 480), scene.menu._panel.size)
	await shot("6_settings")
	var rate_row := row("Frame rate")
	check("the frame rate follows the screen at first", rate_row.value() == "Screen" and Engine.max_fps == 0, Engine.max_fps)
	rate_row.pressed.emit()
	await wait(0.5)
	var drawn := Engine.get_process_frames()
	var since := Time.get_ticks_usec()
	await wait(2)
	var rate := (Engine.get_process_frames() - drawn) * 1e6 / (Time.get_ticks_usec() - since)
	check("and can be limited to 60 at once", data.setting("frame_rate", 0) == 60 and Engine.max_fps == 60 and rate < 62, rate)
	rate_row.grab_focus()
	await press(KEY_LEFT)
	check("and set free again", data.setting("frame_rate", 60) == 0 and Engine.max_fps == 0, Engine.max_fps)
	scene.menu._panel._tabs.current_tab = 1
	await wait(0.2)
	await shot("6_settings_sound")
	scene.menu._panel._tabs.current_tab = 3
	await wait(0.2)
	await shot("6_settings_keys")
	# Move "Fire" to F, which nothing else uses.
	scene.menu._panel._wait_for_key(KEY_ALT)
	await press(KEY_F)
	check("key moved in the settings", data.setting("keys", {}) == {KEY_ALT: KEY_F}, data.setting("keys", {}))
	# Then to the key of "Balls": the two change places.
	scene.menu._panel._wait_for_key(KEY_ALT)
	await press(KEY_C)
	check("keys change places", data.setting("keys", {}) == {KEY_ALT: KEY_C, KEY_C: KEY_F}, data.setting("keys", {}))
	scene.menu._panel._wait_for_key(KEY_KP_7, "fencing_keys")
	await press(KEY_E)
	check("fencing keys change places", data.setting("fencing_keys", {}) == {KEY_KP_7: KEY_E, KEY_KP_9: KEY_Q}, data.setting("fencing_keys", {}))
	(row("Up and left").get_parent().get_child(-1) as Button).pressed.emit()
	check("the original's keys come back, only of this page", data.setting("fencing_keys", {}) == {} and data.setting("keys", {}).size() == 2 and row("Up and left").value() == "Q", data.setting("keys", {}))
	# With the mouse, on the scaled sheet.
	scene.menu._panel._tabs.current_tab = 1
	await wait(0.2)
	var subtitles: Control = row("Subtitles in the cartoons")
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = root.get_final_transform() * subtitles.get_global_transform_with_canvas() * (subtitles.size / 2)
		e.global_position = e.position
		Input.parse_input_event(e)
		await wait(0.1)
	check("a click changes a setting", data.setting("subtitles", false) and subtitles.value() == "On")
	data.save_setting("subtitles", false)
	await press(KEY_ESCAPE)
	await wait(0.1)
	check("Escape leads back to the menu", scene.menu._panel == null and scene.menu.visible and scene.menu.get_child_count() == 1)
	await press(KEY_F12)
	check("F12 closes it", not scene.menu.visible)
	for look in 4:
		data.save_setting("look", look)
		scene._close_menu()
		await wait(1 if look == 3 else 0.3)
		await shot("look_%d" % look)
	if RenderingServer.get_rendering_device():
		check("repainted", scene._repaint != null and not scene._stale and scene.picture.texture == scene._repaint.texture, Repaint.measure())
		scene.move_pointer(Vector2(-60, -40))
		await wait(0.2)
		check("follows small changes", not scene._stale)
		await shot("look_3_moved")
	data.save_setting("look", 0)
	scene._close_menu()
	check("can be left", scene._repaint == null and scene.picture.texture == scene._texture)
	await press(KEY_F12)
	check("F12 opens it", scene.menu.visible)
	if args.size() > 2:
		await press(KEY_F12)
		check("loads the duel", game.load_state(FileAccess.get_file_as_bytes(args[2])) == "")
		await wait_for(func() -> bool: return game.get_mode() == 2, 5)
		check("fencing", game.get_mode() == 2, game.get_mode())
		var e := InputEventKey.new()
		e.physical_keycode = KEY_Q
		e.pressed = true
		Input.parse_input_event(e)
		await wait(0.45)
		check("Q holds the keypad's 7", scene._held.has(KEY_KP_7), scene._held)
		await shot("8_fencing")
		e = e.duplicate()
		e.pressed = false
		Input.parse_input_event(e)
		await wait(0.1)
		check("and lets go of it", scene._held.is_empty(), scene._held)
	if args.size() > 3:
		if scene.menu.visible:
			await press(KEY_F12)
		root.size = Vector2i(1280, 720)
		check("loads the battle", game.load_state(FileAccess.get_file_as_bytes(args[3])) == "")
		await wait(1)
		check("a battle is as wide as the window", scene._texture.get_size() == Vector2(428, 200), scene._texture.get_size())
		check("and covers it", scene.picture.position.x <= 0 and scene.picture.position.x + scene.picture.size.x >= scene.size.x and scene.picture.position.x > -8, scene.picture.get_rect())
		await shot("9_wide")
		if RenderingServer.get_rendering_device():
			data.save_setting("look", 3)
			scene._close_menu()
			await wait(1)
			var begin := Engine.get_frames_drawn()
			await wait(2)
			check("battles are repainted", not scene._stale, "%d frames a second" % ((Engine.get_frames_drawn() - begin) / 2))
			await shot("9_repainted")
			data.save_setting("look", 0)
			scene._close_menu()
			await wait(0.2)
		data.save_setting("new_graphics", true)
		scene._close_menu()
		await wait_for(func() -> bool: return scene._sea_ready)  # until then the battle waits
		for down in [true, false]:  # look to the right
			game.key(0x1d if down else 0x9d)
			game.key(0x4d if down else 0xcd)
			await wait(0.7)
		var deck: PackedByteArray = game.picture_deck()
		check("the new gun deck lies on the picture", deck.size() == 64003 and deck[0] == 1 and deck[2] > 0 and scene._deck._view == 1, deck.slice(0, 3))
		await shot("9_deck")
		check("whole, as the ship is", scene._deck._paths["side"].ends_with("side_%d.webp" % deck[1]), deck[1])
		scene.set_process(false)
		deck[1] = 5
		scene._deck.show_deck(deck)
		check("damage is read in the background", not scene._deck._paths["side"].ends_with("side_5.webp"))
		await wait(1)
		scene._deck.show_deck(deck)
		check("and shown", scene._deck._paths["side"].ends_with("side_5.webp") and scene._deck._paths["bow"].ends_with("bow_5.webp") and scene._deck._paths["stern"].ends_with("stern_5.webp"))
		scene.set_process(true)
		for view in [["the bow", 0x48, 0], ["the stern", 0x50, 2]]:
			for down in [true, false]:
				game.key(0x1d if down else 0x9d)
				game.key(view[1] if down else view[1] | 0x80)
				await wait(0.7)
			deck = game.picture_deck()
			check("%s is new too" % view[0], deck.size() == 64003 and deck[0] == view[2] and scene._deck._view == view[2], deck.slice(0, 3))
			await shot("9_deck_%d" % view[2])
		var sea: PackedByteArray = game.picture_sea()
		var numbers := sea.slice(0, 84).to_int32_array()
		check("the sky and the sea are new", scene._sky.visible and sea.size() == 6528 + numbers[0] * 200 and numbers[8] > 0 and numbers[18] > 0, numbers)
		var free := 0
		for i in range(6528, sea.size()):
			free += int(sea[i] == 0)
		check("and take much of the picture", free > numbers[0] * 60, free)
		check("in the light of the hour", absf(scene._sky.hour - numbers[2]) < 1.0, scene._sky.hour)
		check("it is darker at night, and in a storm", sky_light(1.0, 0.0) < sky_light(6.0, 0.0) and sky_light(6.0, 0.0) < sky_light(12.0, 0.0) and sky_light(12.0, 1.0) < sky_light(12.0, 0.0))
		for weather: String in ["few", "some", "many", "storm"]:
			for part: String in ["shape", "sun_0", "sun_1", "sun_2"]:
				check("clouds: %s %s" % [weather, part], ResourceLoader.exists("res://data/sky/%s_%s.webp" % [weather, part]))
		for model: String in scene._ships.NAMES:
			check("a model: %s" % model, ResourceLoader.exists("res://data/ships/%s.glb" % model))
		for down in [true, false]:  # the other ship is to the right
			game.key(0x1d if down else 0x9d)
			game.key(0x4d if down else 0xcd)
			await wait(0.7)
		var others: PackedByteArray = game.picture_ships()
		check("the other ship is told", others.size() == 4 * scene._ships.NUMBERS and others.decode_s32(4) in range(10) and others.decode_s32(28) > 0, others.to_int32_array())
		check("and there is a new one for it", scene._ships.visible and scene._ships._ships.size() == 1)
		await shot("9_ship")
		for sheet: String in NewSmoke.SHEETS:
			for more: String in [".webp", "_2.webp", "_way.png"] + (["_3.webp"] if NewSmoke.SHEETS[sheet].get("flames", false) else []):
				check("moving pictures: " + sheet + more, ResourceLoader.exists("res://data/smoke/" + sheet + more))
		var smoke: NewSmoke = scene._ships._smoke
		var kinds := {}  # of the smoke and shots that are told
		var shown := {}
		game.key(0x39)
		for i in 60:
			await wait(0.05)
			var told: PackedInt32Array = game.picture_effects().to_int32_array()
			for at in range(0, told.size(), NewSmoke.NUMBERS):
				kinds[told[at + 1]] = true
			for id in smoke.things:
				shown[smoke.things[id].kind] = true
			if i == 10:
				await shot("10_smoke")
		game.key(0xb9)
		check("guns: smoke, balls and where they fall are told", kinds.has(NewSmoke.GUN) and kinds.has(NewSmoke.BALL) and (kinds.has(NewSmoke.SPLASH) or kinds.has(NewSmoke.HIT)), kinds.keys())
		check("and are to be seen", kinds.keys().all(func(k: int) -> bool: return shown.has(k)), shown.keys())
		var bend := await _bend_in_a_turn(game)
		check("the other ship stays where it is while yours turns", bend[0] > 20 and bend[1] < 60, bend)
		scene.set_process(false)
		others = game.picture_ships()
		check("the other ship is still there", others.size() == 4 * scene._ships.NUMBERS)
		others.encode_s32(20, 40)  # it sinks
		scene._ships.show_ships(others, PackedByteArray(), scene._sky)
		check("it sinks as the game says", scene._ships._ships.values()[0].node.position.y < -5)
		var fire := PackedInt32Array([9000, NewSmoke.FIRE, 40, 40, 0, 4000, -400, 5600, 0, 0, 0, 9001, NewSmoke.BLACK, 1, 0, 0, 4000, 1000, 10000, 0, 0, 0])
		scene._ships.forget()
		scene._ships.show_ships(PackedByteArray(), fire.to_byte_array(), scene._sky)
		check("and is gone", scene._ships._ships.is_empty())
		check("a fire burns on, and shines", scene._ships.visible and smoke.things.size() == 2 and smoke.bursts.size() == 1, smoke.things.keys())
		fire[2] = 41
		fire[13] = 2
		scene._ships.show_ships(PackedByteArray(), fire.slice(NewSmoke.NUMBERS).to_byte_array(), scene._sky)
		check("until the game puts it out", smoke.things.size() == 1, smoke.things.keys())
		scene._ships.forget()
		scene._ships.show_ships(PackedByteArray(), PackedByteArray(), scene._sky)
		check("then there is nothing", not scene._ships.visible and smoke.things.is_empty())
		scene._ships.show_ships(PackedByteArray(), fire.to_byte_array(), scene._sky)
		scene._ships.show_ships(PackedByteArray(), PackedByteArray(), scene._sky)
		check("smoke needs a moment to go", scene._ships.visible)
		scene._sky.visible = false
		scene._ships.show_ships(PackedByteArray(), PackedByteArray(), scene._sky)
		check("but not in a menu", not scene._ships.visible and not smoke.busy())
		scene._sky.visible = true
		scene.set_process(true)
		check("no rain in fair weather", not scene._rain[0].visible and not scene._rain[1].visible)
		for file: String in ["ground.webp", "ground_way.webp", "trees_color.webp", "trees_normal.webp", "buildings.glb", "rocks.glb"]:
			check("land: " + file, ResourceLoader.exists("res://data/land/" + file))
		check("no land on the open sea", game.picture_land().is_empty() and not scene._land.visible)
		if args.size() > 10:
			check("loads a battle near land", game.load_state(FileAccess.get_file_as_bytes(args[10])) == "")
			var bare := [0]  # pictures of the screen with the sea of that battle, but without its land or with only a part of it
			var watch := func() -> void: bare[0] += int(scene._land._wanted and not Curtain.closed and (not scene._land.visible or scene._land._much < 1))
			RenderingServer.frame_post_draw.connect(watch)
			await wait_for(func() -> bool: return scene._land.visible, 20)
			await wait(0.3)
			RenderingServer.frame_post_draw.disconnect(watch)
			check("the land is there from the first picture on", scene._land.visible and bare[0] == 0 and not scene._land_waits, bare)
			var land: PackedInt32Array = game.picture_land().to_int32_array()
			check("the land and what stands on it are told", land.size() > 1 and land.size() % scene._land.NUMBERS == 1 and land[0] >= 0, land.size())
			check("and are new", scene._land.visible and scene._land._standing.size() > 0 and scene._land._plants.size() > 0, [scene._land._standing.size(), scene._land._plants.size()])
			var highest := 0.0
			for i in 10000:
				highest = maxf(highest, game.land_height(scene._land.ACROSS * (i % 100) / 100.0, scene._land.ACROSS * floorf(i / 100.0) / 100.0))
			check("with hills", highest > 20, highest)
			await wait(1)
			await shot("11_land")
			await _map_of_battle(game, data)
			await _moves_between_steps(game)
			await _saves_at_sea(game)
			var boat := PackedFloat32Array([0.0, 1.0]).to_byte_array()
			boat = PackedInt32Array([77, NewShips.BOAT, 0, 5, 0, 100, 300, 3000, 300]).to_byte_array() + boat
			scene.set_process(false)
			scene._ships.forget()
			scene._ships.show_ships(boat, PackedByteArray(), scene._sky)
			check("a rowing boat is new", scene._ships.visible and scene._ships._ships.size() == 1 and scene._ships._ships.values()[0].rowing)
			scene._ships.forget()
			scene.set_process(true)
			check("goes back to the first battle", game.load_state(FileAccess.get_file_as_bytes(args[3])) == "")
			await wait_for(func() -> bool: return not scene._land.visible, 5)
			check("where there is no land", not scene._land.visible and game.picture_land().is_empty())
		await _pieces_and_end_guns(game)
		data.save_setting("new_graphics", false)
		scene._close_menu()
		await wait_for(func() -> bool: return game.picture_deck().is_empty() and game.picture_sea().is_empty(), 5)
		check("and the original's is back", game.picture_deck().is_empty() and game.picture_sea().is_empty() and scene._deck == null and scene._sky == null and scene._ships == null and scene._rain.is_empty() and game.picture_ships().is_empty() and game.picture_effects().is_empty() and scene._land == null and game.picture_land().is_empty())
		await wait(1)
		var held := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0
		check("nothing of it stays on the graphics card", held < 200, held)
		for ship in NewShips.NAMES:
			var glow := PackedVector3Array()
			var poles := PackedFloat32Array([0, 0, 0, 0, 0])
			var model := (load("res://data/ships/%s.glb" % ship) as PackedScene).instantiate()
			var mesh := (model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
			for i in mesh.get_surface_count():
				if mesh.surface_get_material(i).resource_name == "glow":
					var corners: PackedVector3Array = mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
					for k in range(0, corners.size(), 4):
						glow.append(corners[k])
				elif mesh.surface_get_material(i).resource_name in ["flag", "pennant"]:
					var arrays := mesh.surface_get_arrays(i)
					for k in arrays[Mesh.ARRAY_VERTEX].size():
						if arrays[Mesh.ARRAY_TEX_UV][k].x < 0.001:  # as in ship_sail.gdshader
							var seed_of: float = arrays[Mesh.ARRAY_COLOR][k].g
							poles[int(seed_of > 0.5) if mesh.surface_get_material(i).resource_name == "flag" else 2 + roundi((seed_of - 0.1) / 0.3)] = arrays[Mesh.ARRAY_VERTEX][k].z
			model.free()
			check("the flags of the %s are where its model has them" % ship, range(5).all(func(i: int) -> bool: return absf(poles[i] - NewShips.POLES[ship][i]) < 0.01), poles)
			var lamps := PackedVector3Array(NewShips.LAMPS[ship])
			check("the lanterns of the %s are where its model has them" % ship, glow.size() == lamps.size() and range(glow.size()).all(func(i: int) -> bool: return glow[i].distance_to(lamps[i]) < 0.001), glow)
		var middle := InputEventMouseMotion.new()
		middle.position = root.size / 2
		Input.parse_input_event(middle)
		await wait_for(func() -> bool: return scene._pointer.distance_to(Vector2(320, 240)) < 2, 3)
		check("the pointer is where it was", scene._pointer.distance_to(Vector2(320, 240)) < 2, scene._pointer)
		var saved: PackedByteArray = game.save_state()
		check("saves and loads in a wide battle", game.load_state(saved) == "")
		await wait_for(func() -> bool: return scene._texture.get_width() == 428, 5)
		check("which goes on", game.is_running() == 1 and scene._texture.get_width() == 428, game.get_error())
		root.size = Vector2i(1680, 720)
		await wait(0.5)
		check("follows the window", scene._texture.get_width() == 560, scene._texture.get_size())
		await shot("9_wider")
		data.save_setting("wide_battles", false)
		scene._close_menu()
		await wait(0.5)
		check("can be switched off", scene._texture.get_width() == 320 and scene.picture.size == Vector2(640, 480), scene._texture.get_size())
		await shot("9_original")
		data.save_setting("wide_battles", true)
		root.size = Vector2i(1280, 960)
		await press(KEY_H, true)
		var help: Control = scene.menu._panel
		check("Ctrl+H lists the keys of a battle", help != null and help.tabs.current_tab == 1 and scene.menu.visible)
		var help_at: float = game.get_time()
		await wait(0.4)
		check("while the game waits", game.get_time() - help_at < 20)
		await shot("13_keys")
		await press(KEY_RIGHT)
		check("the arrows turn the page", help.tabs.current_tab == 2, help.tabs.current_tab)
		await press(KEY_H, true)
		await wait(0.2)
		check("Ctrl+H closes it", not scene.menu.visible and scene.menu._panel == null)
		help_at = game.get_time()
		await wait_for(func() -> bool: return game.get_time() > help_at + 200, 5)
		check("and the game goes on", game.get_time() > help_at + 200)
		await press(KEY_F12)
		await shot("13_menu")
		scene.menu.show_keys(1, scene.menu.open.bind(false))
		await press(KEY_ESCAPE)
		await wait(0.2)
		check("from the menu it leads back there", scene.menu.visible and scene.menu.get_child_count() == 1 and scene.menu._panel == null)
		await press(KEY_F12)
		check("and that closes", not scene.menu.visible)
		button(JOY_BUTTON_B, true)
		await wait(0.1)
		if not Input.get_connected_joypads().is_empty():
			scene.pad.wait_for_release()
			var salvo := {}
			scene.pad._read(0, 1, 0.1, salvo)
			check("the button that closed a menu does not fire", not salvo.has(KEY_SPACE), salvo)
		scene.pad._ignored[JOY_BUTTON_B] = true
		check("not even while it is held", not scene.pad._down(0, JOY_BUTTON_B))
		button(JOY_BUTTON_B, false)
		await wait(0.1)
		scene.pad._down(0, JOY_BUTTON_B)
		button(JOY_BUTTON_B, true)
		await wait(0.1)
		check("but the next press does", scene.pad._down(0, JOY_BUTTON_B))
		button(JOY_BUTTON_B, false)
		var keys: GDScript = load("res://src/key_help.gd")
		data.save_setting("keys", {KEY_ALT: KEY_F})
		check("moved keys are listed", keys.keys_of(["", [KEY_ALT]]) == "F" and keys.keys_of(["", ["Shift+", KEY_B]]) == "Shift+B")
		data.save_setting("keys", {})
		for page in 3:
			help = keys.new(page, true)
			scene.add_child(help)
			await wait(0.2)
			var frame: Control = help.get_child(0)
			check("fits with a controller", frame.size.x <= 640 and frame.size.y <= 480, frame.size)
			await shot("13_keys_pad_%d" % page)
			help.queue_free()
	if args.size() > 5:
		check("loads the main menu", game.load_state(FileAccess.get_file_as_bytes(args[4])) == "")
		await wait(0.5)
		check("the original's icons", scene._icons == null and game.picture_icons().is_empty())
		await shot("10_icons_off")
		data.save_setting("new_graphics", true)
		var pressed := Time.get_ticks_msec()
		scene._close_menu()
		check("prepared without a pause", Time.get_ticks_msec() - pressed < 150, Time.get_ticks_msec() - pressed)
		await wait(1.5)
		check("new icons in the main menu", scene._icons != null and scene._icons._places.size() >= 21, scene._icons._places.size())
		await _icons_with_people(data)
		await shot("10_icons_menu")
		scene.move_pointer(Vector2(25, 200) - scene._pointer)
		await wait(0.3)
		check("one of them under the pointer", scene._icons._places.size() == 25 and scene._pointers.shape() >= 0, scene._icons._places.size())
		await shot("10_icons_pointer")
		if RenderingServer.get_rendering_device():
			data.save_setting("look", 3)
			scene._close_menu()
			await wait(1)
			await shot("10_icons_repainted")
			data.save_setting("look", 0)
		check("loads a shop", game.load_state(FileAccess.get_file_as_bytes(args[5])) == "")
		await wait(0.5)
		check("new icons in the shop", scene._icons._places.size() == 27, scene._icons._places.size())
		await shot("10_icons_shop")
		var texts: Array = scene._icons.text.texts()
		check("text in a real font", "Captain: Richard Gray" in texts and "Cannon 16 lb" in texts and "0.3" in texts and "20" in texts, texts)
		scene.move_pointer(Vector2(110, 162) - scene._pointer)
		await wait(0.3)
		check("text under the pointer", "Captain: Richard Gray" in scene._icons.text.texts() and scene._pointers.shape() >= 0, scene._icons.text.texts())
		await shot("10_text_pointer")
		if args.size() > 6:
			check("loads a room", game.load_state(FileAccess.get_file_as_bytes(args[6])) == "")
			await wait(0.5)
			await click(game, Vector2i(225, 370))
			await wait(2)
			check("text of a conversation", scene._icons.text.texts().size() == 1, scene._icons.text.texts())
			check("the people of a conversation", people() == ["pers1300", "hero13", "glass"], people())
			var glass: Control = scene._people._layers.filter(func(layer: Control) -> bool: return layer.visible and layer.kind == 2)[0]
			(glass.material as ShaderMaterial).set_shader_parameter("figure", true)  # as after a place where a figure was in this layer
			glass.queue_redraw()
			await wait(0.1)
			check("the glass is not drawn as a figure", (glass.material as ShaderMaterial).get_shader_parameter("figure") == false)
			if scene._painter:
				await wait_for(all_painted, 60)
				check("they are painted anew", all_painted(), scene._people._pictures.keys())
				await wait(0.5)
				check("and the original's are out of the picture", scene._people._pictures.values().all(func(p: RefCounted) -> bool: return p.told))
			scene.move_pointer(Vector2(570, 400) - scene._pointer)
			await wait(0.3)
			check("the pointer is in front of a portrait", scene._pointers.shape() >= 0 and scene._pointers.get_index() > scene._people.get_index() and people().size() == 3, people())
			await shot("10_text_talk")
			await click(game, Vector2i(300, 440))
			await wait(2)
			check("the other one answers", people() == ["pers1300", "pers1301", "glass"], people())
			await shot("10_text_answer")
			await click(game, Vector2i(300, 440))
			await wait(3)
			check("nobody speaks any more", people() == ["pers1300"], people())
			await shot("10_text_save")
			if scene._painter:
				var picture := Image.create_empty(300, 40, false, Image.FORMAT_RGBA8)
				picture.fill_rect(Rect2i(20, 0, 260, 40), Color(0.8, 0.4, 0.2))
				var jobs: Array = [scene._painter.paint(picture, 0), scene._painter.paint(picture, 1, true), scene._painter.paint(picture, 2)]
				var order := []
				for i in 3:
					jobs[i].finished.connect(func() -> void: order.append(i))
				jobs[2].cancelled = true
				await wait_for(func() -> bool: return scene._painter.is_idle(), 60)
				check("the painter keeps to the order", order == [1, 0] and jobs[0].texture.get_size() == Vector2(1200, 160), order)
				scene._painter.set_process(false)
				var later: Painter.Job = scene._painter.paint(picture, Painter.AHEAD)
				scene._painter.resting = true
				check("what is for later waits, and nobody for it", scene._painter.is_idle() and scene._painter._next() == null)
				scene._painter.resting = false
				check("until there is time", scene._painter._next() == later)
				later.cancelled = true
				scene._painter.set_process(true)
				check("and lets go of what nobody needs", jobs[2]._steps.is_empty())  # they hold it, and with it its picture
				var middle: Color = jobs[1].image.get_pixel(600, 80)
				check("and to the colours", absf(middle.r - 0.8) + absf(middle.g - 0.4) + absf(middle.b - 0.2) < 0.1 and middle.a == 1, middle)
				check("and cuts out", jobs[1].image.get_pixel(20, 80).a == 0 and jobs[0].image.get_pixel(20, 80).a == 1)
			await _towns_and_rooms(game, data, args[6], args[4])
		if args.size() > 7:
			check("loads the book", game.load_state(FileAccess.get_file_as_bytes(args[7])) == "")
			game.mouse(330, 400, 0)
			await wait(1)
			var words: Array = scene._icons._words.texts()
			check("words of the book", words.size() == 3 and "Quit" in words or "Quitter" in words or "Spiel verlassen" in words, words)
			await shot("10_book")
			game.mouse(155, 140, 0)
			await wait(1)
			await shot("10_book_pointer")
			await click(game, Vector2i(155, 140))
			await wait(6)
			check("behind a dialog", scene._icons._words.texts().size() >= 1 and scene._icons.text.texts().size() >= 5, scene._icons._words.texts())
			await shot("10_book_dialog")
			var seen := root.get_texture().get_image()
			var lines: Array = scene._icons.text.texts()
			check("the chosen level is whole", lines.count("Novice") == 2 or lines.count("Anfänger") == 2, lines)
			var specks := 0
			for y in range(176, 240):
				for x in range(90, 480):
					var at: Vector2 = root.get_final_transform() * scene._icons.get_global_transform() * Vector2(x, y)
					specks += int(absf(seen.get_pixelv(at).get_luminance() - 0.65) > 0.12)
			check("the dialog hides the words", specks == 0, specks)
		if args.size() > 8:
			check("loads a game with prices", game.load_state(FileAccess.get_file_as_bytes(args[8])) == "")
			await wait(0.5)
			await key(game, 0x44)
			await wait(2)
			check("Crew and Pay in the captain's list", "Crew and Pay" in scene._icons.text.texts(), scene._icons.text.texts())
			await click(game, Vector2i(25, 308))
			await wait(2)
			var crew: Array = scene._icons.text.texts()
			check("the page of the crew", "Food for" in crew and "36 days" in crew and "165" in crew and "0 coins" in crew and "69, steady" in crew, crew)
			await shot("11_crew")
			await click(game, Vector2i(600, 440))
			await wait(2)
			await click(game, Vector2i(25, 280))
			await wait(2)
			check("prices in Trade Info", "All prices" in scene._icons.text.texts(), scene._icons.text.texts())
			await shot("11_notes_info")
			await click(game, Vector2i(25, 140))
			await wait(2)
			var prices: Array = scene._icons.text.texts()
			check("the best prices", "Buy cheapest" in prices and "Santiago" in prices and "Gold" in prices and "Jul 19" in prices, prices)
			await shot("11_notes_new")
			data.save_setting("new_graphics", false)
			scene._close_menu()
			await wait(0.5)
			await shot("11_notes")
			await click(game, Vector2i(300, 440))
			await wait(1.5)
			await shot("11_notes_2")
			data.save_setting("notes", false)
			data.save_setting("crew_page", false)
			data.save_setting("new_graphics", true)
			scene._close_menu()
			await click(game, Vector2i(20, 20))
			await wait(2)
			await click(game, Vector2i(20, 20))
			await wait(2)
			await key(game, 0x44)
			await wait(2)
			check("no Crew and Pay when it is off", "Trade Info" in scene._icons.text.texts() and not "Crew and Pay" in scene._icons.text.texts(), scene._icons.text.texts())
			await click(game, Vector2i(25, 280))
			await wait(2)
			check("no notebook when it is off", "Trade Info" in scene._icons.text.texts() and not "All prices" in scene._icons.text.texts(), scene._icons.text.texts())
			data.save_setting("notes", true)
			data.save_setting("crew_page", true)
		if args.size() > 9:
			check("two fonts have other signs", NewText._letter(35, 0) + NewText._letter(35, 1) + NewText._letter(36, 0) + NewText._letter(36, 2) == "…#„$")
			check("loads a game with the Indian treasure", game.load_state(FileAccess.get_file_as_bytes(args[9])) == "")
			game.mouse(44, 108, 0)
			await wait(1.5)
			check("days left on the map", "Indian treasure: 9 days" in scene._icons.text.texts() and "21°10' N" in scene._icons.text.texts(), scene._icons.text.texts())
			await shot("12_treasure")
			data.save_setting("deadlines", false)
			scene._close_menu()
			game.mouse(300, 300, 0)
			await wait(0.5)
			game.mouse(44, 108, 0)
			await wait(1.5)
			check("no days when it is off", "Indian treasure." in scene._icons.text.texts(), scene._icons.text.texts())
			data.save_setting("deadlines", true)
			await _papers_and_maps(game, data, args[9], args[7])
		await _new_pages(game, data, args[4])
		await _text_under_the_pointer(game, data, args[4])
		await _new_duel(game, data, args[2])
		await _films_and_credits(game, data, args[4])
		if args.size() > 10:
			await _panels_and_pointers(game, data, args[10])
		data.save_setting("new_graphics", false)
		scene._close_menu()
		await wait(0.3)
		check("and back", scene._icons == null and game.picture_icons().is_empty())
		check("with the original's people", scene._people == null and scene._painter == null and game.picture_people().is_empty())
	if args.size() > 8:
		var autosave: GDScript = load("res://src/autosave.gd")
		for path in autosave.FILES:
			DirAccess.remove_absolute(path)
		for on in [false, true]:
			data.save_setting("autosave", on)
			game.load_state(FileAccess.get_file_as_bytes(args[6]))
			await wait(0.5)
			scene._autosave._last = -1000000
			check("no autosave without a reason", autosave.all().is_empty())
			await click(game, Vector2i(540, 330))  # out of the church
			await wait(6)
			autosave.wait()
			var made: Array = autosave.all()
			check("leaving a room makes an autosave" if on else "but not when it is off", made.size() == int(on) and (not on or made[0].text == "Bridgetown"), made)
		var begun := Time.get_ticks_msec()
		scene._autosave.save(game, "Test")
		var took := Time.get_ticks_msec() - begun
		check("an autosave hardly stops the game", took < 60, took)
		for i in 4:
			scene._autosave.save(game, "Test %d" % i)
		autosave.wait()
		var saves: Array = autosave.all()
		check("the last three stay", saves.size() == 3 and saves[0].text == "Test 3" and saves[2].text == "Test 1", saves)
		var then: float = game.get_time()
		await wait(1)
		scene._open_menu()
		scene.menu._show_autosaves(false)
		await wait(0.3)
		await shot("12_autosaves")
		scene._close_menu()
		scene.load_autosave(saves[0].path)
		await wait(0.3)
		check("loads one", game.get_time() < then + 800 and scene.notice.text == "Loaded.", scene.notice.text)
		scene._open_menu()
		await wait(0.3)
		await shot("12_menu")
		scene._close_menu()
		scene._save_on_quit()
		check("saves when you quit", autosave.all()[0].text == "When you quit", autosave.all())
	scene.queue_free()
	await wait(0.5)
	var start: Node = load("res://src/main.tscn").instantiate()
	root.add_child(start)
	await wait(0.5)
	data.save_setting("new_graphics", true)
	var new_icons: GDScript = load("res://src/new_icons.gd")  # not by its name, which this script is too early for
	new_icons._prepared_for = ""
	start._ready_to_play()
	await wait(1.5)
	check("prepared on the start screen", new_icons.is_ready() and new_icons._prepared_for != "" and not new_icons.fonts.is_empty())
	data.save_setting("new_graphics", false)
	check("the start screen is a small upright window", root.content_scale_size == Vector2i(470, 700) and root.size.x < root.size.y and root.unresizable, root.size)
	await shot("7_start")
	start._show_settings()
	start.get_child(-1)._tabs.current_tab = 2
	await wait(0.3)
	check("its settings have the folder", row("Game folder") != null)
	await shot("7_start_settings")
	await press(KEY_ESCAPE)
	await wait(0.1)
	check("Escape closes them", root.gui_get_focus_owner() == start._settings, root.gui_get_focus_owner())
	start._play.pressed.emit()
	start.queue_free()
	await wait(2)
	check("Play opens the window of the game", root.content_scale_size == Vector2i(640, 480) and root.size.x > root.size.y and not root.unresizable, root.size)
	check("and starts it", current_scene != null and current_scene._game.get_time() > 0)
	data.save_setting("save_anywhere", true)
	current_scene.quick_load()
	await wait(0.3)
	check("where a quick save from before can be loaded", current_scene.notice.text == "Loaded." and absf(current_scene._game.get_time() - saved_at) < 1500, [saved_at, current_scene._game.get_time()])
	print("failed: ", failed)
	quit(failed)


## A line of the open settings.
func row(text: String) -> Button:
	for button: Button in root.find_children("*", "Button", true, false):
		if button is SettingRow and button.text == text and button.is_inside_tree():
			return button
	return null


## The new people and portraits that are shown, and the glass behind the words.
func people() -> Array:
	var names := []
	for layer in scene._people._layers:
		if layer.visible:
			names.append("glass" if layer.kind == 2 else scene._people._pictures.find_key(layer.picture))
	return names


## They are made while the game runs, as soon as "New graphics" is on for the first time, and kept for the next start. In the main menu.
func _icons_with_people(data: Node) -> void:
	var people: GDScript = load("res://src/icon_people.gd")
	await wait_for(func() -> bool: return scene._icons._places.size() == 25, 60)
	check("and those with people", scene._icons._places.size() == 25 and people.textures.size() == 20, scene._icons._places.size())
	check("painted if this computer can", people.painted == (scene._painter != null), people.painted)
	var read := func() -> Array:
		people.textures.clear()
		var clock := Time.get_ticks_usec()
		people.read(data.archive("PERSON.RES"))
		return [people.textures.size(), (Time.get_ticks_usec() - clock) / 1000]
	var again: Array = read.call()
	check("they are kept", again[0] == 20 and again[1] < 60, again)
	var good := FileAccess.get_file_as_bytes(people.KEPT)
	var write := func(what: PackedByteArray) -> void: FileAccess.open(people.KEPT, FileAccess.WRITE).store_buffer(what)
	write.call(good.slice(0, good.size() / 2))
	check("half a file is of no use", read.call()[0] == 0)
	var spoilt := good.duplicate()
	for i in 200:
		spoilt[good.size() * 3 / 4 + i] ^= 255
	write.call(spoilt)
	check("nor a damaged one", read.call()[0] == 0)
	var file := FileAccess.open_compressed(people.KEPT, FileAccess.WRITE, FileAccess.COMPRESSION_ZSTD)
	var other := PackedByteArray()
	other.resize(65 + 20 * 144 * 144 * 4)
	other.fill(65)
	file.store_buffer(other)
	file.close()
	check("nor one of another version", read.call()[0] == 0)
	write.call(good)
	check("and the good one is", read.call()[0] == 20)
	scene._icons.queue_redraw()  # what it has drawn is gone


func all_painted() -> bool:
	return Array(scene._people._cast).all(func(one: String) -> bool: return one in scene._people._pictures and scene._people._pictures[one].texture != null)


## The wooden pages and boxes of the menus.
func _new_pages(game: Object, data: Node, menu: String) -> void:
	check("loads the main menu", game.load_state(FileAccess.get_file_as_bytes(menu)) == "")
	await wait_for(func() -> bool: return scene._pages._ready_to_show and scene._pages.visible, 20)
	var pages: Control = scene._pages
	check("the new page of the menu", pages.visible and pages._page == 0 and pages._boxes.is_empty() and game.picture_page().size() >= 24 + 640 * 480, pages._page)
	await click(game, Vector2i(345, 140))
	await wait(1)
	await click(game, Vector2i(345, 140))
	var marks := func() -> Array: return pages._marks.map(func(mark: Dictionary) -> int: return mark.id).filter(func(id: int) -> bool: return id != pages.Mark.STAR)
	await wait_for(func() -> bool: return pages._boxes.size() == 1 and marks.call().size() == 5)  # the game draws the box before its buttons
	var shown: Array = marks.call()
	shown.sort()
	check("the box for the sound with its bars and buttons", pages._boxes.size() == 1 and pages._boxes[0].id == 1 and shown == [0, 5, 5, 6, 6] and pages._ways.size() == 2, [pages._boxes, shown, pages._ways])
	check("no words under those of the buttons", not "Ok" in scene._icons.text.texts() and "Music:" in scene._icons.text.texts(), scene._icons.text.texts())
	await shot("13_box")
	check("back to the menu", game.load_state(FileAccess.get_file_as_bytes(menu)) == "")
	await click(game, Vector2i(25, 280))
	await wait(1)
	await click(game, Vector2i(25, 140))
	await wait_for(func() -> bool: return pages._page == 1)
	var town: Array = pages._marks.filter(func(mark: Dictionary) -> bool: return mark.id == pages.Mark.TOWN)
	check("the page of a town with its picture", pages._page == 1 and town.size() == 1, pages._marks)
	var frames: GDScript = load("res://src/new_frames.gd")
	var name := "city%02d" % (town[0].state if town else 0)
	await wait_for(func() -> bool: return frames.want(name) and frames._pictures[name].task == -1 and frames._pictures[name].job == null, 40)
	check("which is painted anew", frames.want(name) and frames._pictures[name].task == -1 and frames._pictures[name].job == null)
	await shot("13_town")
	data.save_setting("new_graphics", false)
	scene._close_menu()
	await wait(0.3)
	check("without new graphics no pages", scene._pages == null and game.picture_page().is_empty() and frames._pictures.is_empty())
	data.save_setting("new_graphics", true)
	scene._close_menu()
	await wait_for(func() -> bool: return scene._pages.visible, 20)
	check("and with them again", scene._pages.visible and scene._pages._page == 1)


## Text that can be clicked shows that the pointer is over it.
func _text_under_the_pointer(game: Object, data: Node, menu: String) -> void:
	check("loads the main menu for its rows", game.load_state(FileAccess.get_file_as_bytes(menu)) == "")
	await wait_for(func() -> bool: return scene._pages.visible)
	var hover: GDScript = load("res://src/new_hover.gd")
	var over := func() -> String:  # what is lit
		var lit: Array = hover._lit.filter(func(one: Dictionary) -> bool: return one.by == 1)
		return lit[0].words if lit.size() == 1 and hover._lit.size() == 1 else str(hover._lit.size())
	scene.move_pointer(Vector2(100, 197) - scene._pointer)
	await wait_for(func() -> bool: return over.call() == "Private", 3)
	var rows: Array = scene._icons.text._runs.filter(func(run: Dictionary) -> bool: return hover.at(Rect2(run.at, Vector2(run.width, 14))) > 0).map(func(run: Dictionary) -> String: return run.text)
	check("the row under the pointer is lit, and no other", over.call() == "Private" and rows == ["Private"], [over.call(), rows])
	await shot("13_hover")
	scene.move_pointer(Vector2(0, -56))
	await wait_for(func() -> bool: return over.call() == "0", 3)
	check("a chosen row is not", over.call() == "0" and game.picture_target().is_empty(), over.call())
	await click(game, Vector2i(345, 140))
	await wait(1)
	await click(game, Vector2i(345, 140))
	await wait_for(func() -> bool: return scene._pages._boxes.size() == 1)
	var ok: Array = scene._pages._marks.filter(func(mark: Dictionary) -> bool: return mark.id == scene._pages.Mark.OK)
	var at: Vector2 = ok[0].part.get_center() if ok else Vector2.ZERO
	game.mouse(int(at.x), int(at.y), 0)
	await wait_for(func() -> bool: return hover.at(Rect2(at, Vector2.ONE)) == 1, 3)
	check("the button of a box is", hover.at(Rect2(at, Vector2.ONE)) == 1 and int(game.picture_target()[0].x) == hover.Kind.BUTTON, ok)
	game.mouse(100, 197, 0)
	await wait(0.4)
	check("a row under the box is not", over.call() == "0", hover._lit)
	data.save_setting("new_graphics", false)
	scene._close_menu()
	await wait(0.3)
	check("nothing is without new graphics", scene._hover == null and game.picture_target().is_empty())
	data.save_setting("new_graphics", true)
	scene._close_menu()
	await wait_for(func() -> bool: return scene._pages.visible, 20)


## A sword fight with "New graphics", which are on.
func _new_duel(game: Object, data: Node, fence: String) -> void:
	check("loads the duel again", game.load_state(FileAccess.get_file_as_bytes(fence)) == "")
	var duel: Control = scene._duel
	if duel == null:
		check("a slow computer keeps the original's fights", scene._painter == null)
		return
	for i in 2:
		await process_frame  # a picture from before may still come
	var before: PackedByteArray = scene._texture.get_image().get_data()
	var until := Time.get_ticks_msec() + 20000
	var kept := true
	while Time.get_ticks_msec() < until:
		await process_frame
		if duel.visible:
			break
		kept = kept and scene._texture.get_image().get_data() == before
	check("the picture before it stays until then, not the original's fight", kept)
	var told: PackedInt32Array = game.picture_duel().slice(0, 152).to_int32_array()
	check("the new duel is shown", duel.visible and told[0] == 1 and told[1] == 1, told)
	check("its place is there", duel._places().size() > 0 and duel._places().all(func(path: String) -> bool: return duel._files.has(path)), duel._places())
	var steps: int = told[2]
	game.key(0x4b)
	await wait(0.5)
	game.key(0xcb)
	told = game.picture_duel().slice(0, 152).to_int32_array()
	check("its steps go on", told[2] >= steps + 3 and told[2] <= steps + 8, [steps, told[2]])
	await wait_for(func() -> bool: return duel.men.get_picture(4, 0).colour != null, 20)
	check("the hero is painted", duel.men.get_picture(4, 0).colour != null, duel.men._left)
	check("all pictures have their joints", duel.men.COUNT.keys().all(func(who: int) -> bool: return duel.men.numbers["joints"][str(who)].size() == duel.men.COUNT[who]))
	await shot("15_duel")
	data.save_setting("new_graphics", false)
	scene._close_menu()
	await wait(0.6)
	check("the original's duel is back", scene._duel == null and game.picture_duel().is_empty())
	await shot("15_duel_old")
	data.save_setting("new_graphics", true)
	scene._close_menu()
	await wait_for(func() -> bool: return scene._duel.visible, 20)
	check("and the new one again", scene._duel.visible)


## The files of what the painter has made, and the order in which it makes what is not needed yet.
func _kept_paintings() -> void:
	var folder := "user://test_kept"
	var image := Image.create_empty(16, 8, false, Image.FORMAT_RGBA8)
	image.fill(Color.RED)
	var file := Kept.file_of(folder, 2, "one", PackedByteArray([1]))
	check("nothing is kept at first", Kept.read(file, image.get_size()) == null and Kept.all(folder, 2).is_empty())
	for old: String in [Kept.file_of(folder, 1, "two", PackedByteArray([1])), Kept.file_of(folder, 2, "one", PackedByteArray([2])), Kept.file_of(folder, 2, "three", PackedByteArray([1])), file]:
		Kept.write(image, old)
	check("a painting is kept until there is a newer one", Kept.all(folder, 2).keys() == ["one", "three"] and Kept.find(folder, 2, "one") == file, DirAccess.get_files_at(folder))
	check("and nothing else is left there", DirAccess.get_files_at(folder).size() == 2)
	var read := Kept.read(file, image.get_size())
	check("and read again", read != null and read.get_pixel(5, 5).r > 0.9)
	check("but not in another size", Kept.read(file, Vector2i(8, 8)) == null)
	for one in DirAccess.get_files_at(folder):
		DirAccess.remove_absolute(folder.path_join(one))
	DirAccess.remove_absolute(folder)
	var left := Kept.Left.new()
	for place: int in [3, 20, 11]:
		left.add("in %d" % place, place)
	check("first what is near", left.next(12) == "in 11" and left.next(40) == "in 20" and left.next(40, true) == null and left.next(21, true) == "in 20")
	left.erase("in 11")
	check("then the next", left.next(12) == "in 20" and left.size() == 2, left.next(12))
	var people: GDScript = load("res://src/new_people.gd")  # its name here would have it read before GameData is there
	var dawn: Color = people.calm(Color(0.11, 0.08, 1.27))
	check("no blue faces early in the morning", dawn.b - dawn.g < 0.31 and dawn.b > dawn.r and people.calm(Color(0.6, 0.59, 0.5)) == Color(0.6, 0.59, 0.5), dawn)


## The place behind the people, from the room to the street in front of it.
func _towns_and_rooms(game: Object, data: Node, room: String, menu: String) -> void:
	var places: Control = scene._places
	var folder := "user://places"
	check("the 74 places are known", places._table.size() == 74, places._table.size())
	var kind: GDScript = places.get_script()
	var deck: RefCounted = kind.Place.new()
	deck.number = 50
	deck.about = places._table["50"]
	kind.prepare(deck, data.archive("SCENE.RES"), data.archive("THINGS.RES"))
	check("five flags for the deck", deck.things.size() == 5 and deck.pixels.size() == 640 * 480 + 5 * (8 + 67 * 44), deck.pixels.size())
	for one in DirAccess.get_files_at(folder):
		DirAccess.remove_absolute(folder.path_join(one))
	data.save_setting("new_graphics", false)
	scene._close_menu()
	await wait(0.3)
	check("no new places when it is off", scene._places == null and game.picture_place().is_empty() and scene._curtain == null)
	data.save_setting("new_graphics", true)
	scene._close_menu()
	places = scene._places
	var seen_too_early := []
	var look := func() -> void:  # at each picture that is drawn
		if not Curtain.closed and is_instance_valid(places) and (places._now == null and places._wanted == 13 or places._now and places._now.number == 13 and places._now.ready < 1):
			seen_too_early.append(Time.get_ticks_msec())
	check("loads the room again", game.load_state(FileAccess.get_file_as_bytes(room)) == "")
	RenderingServer.frame_post_draw.connect(look)
	var seen := func(number: int) -> bool: return places._now != null and places._now.number == number and places.visible
	await wait_for(seen.bind(13), 5)
	check("the room is recognised", seen.call(13), places._wanted)
	check("lies under the people", places.get_index() < scene._people.get_index() and scene._people._light.has("in_place"), scene._people._light)
	await wait_for(all_painted, 60)
	await wait_for(func() -> bool: return places._now.ready == 1 or scene._painter == null, 60)
	RenderingServer.frame_post_draw.disconnect(look)
	if scene._painter:
		check("the original's is never seen before it", seen_too_early.is_empty() and Array(scene._curtain.log_).any(func(one: String) -> bool: return "place" in one), [seen_too_early.size(), scene._curtain.log_, "%.2f ms for 1000 pixels" % scene._painter._speed])
	var kept := []
	if scene._painter:
		check("it is painted, after the people", all_painted() and places._now.painted.get_size() == Vector2(2560, 1920), places._now.ready)
		await wait_for(func() -> bool: return places._saving.is_empty())
		kept = DirAccess.get_files_at(folder)
		kept = kept.filter(func(one: String) -> bool: return one.begins_with("1_13_"))  # there may be others that were painted ahead
		check("and kept", kept.size() == 1, DirAccess.get_files_at(folder))
	scene.move_pointer(Vector2(300, 200) - scene._pointer)
	await wait(0.3)
	var front: Image = places._front_image
	check("the pointer is in front of it, and nothing else", scene._pointers.shape() >= 0 and scene._pointers.get_index() > places.get_index() and front.get_pixel(302, 204).r == 0 and front.get_pixel(200, 200).r == 0 and front.get_pixel(260, 420).r == 0)
	await shot("13_room")
	await click(game, Vector2i(520, 330))
	await wait_for(seen.bind(19), 20)
	check("the street is recognised", seen.call(19), places._wanted)
	check("with a sky", places._sky.visible and places._clouds.size() == 4)
	await shot("13_street_before")
	if scene._painter:
		await wait_for(func() -> bool: return places._now.ready == 1, 60)
		check("it is painted too", places._now.ready == 1 and places._now.painted.get_image().get_pixel(1100, 200).a == 0)
	await shot("13_street")
	var pointed := Vector2i.ZERO
	for y in range(420, 120, -60):
		for x in range(40, 640, 60):
			if places.scroll.has_area():
				break
			pointed = Vector2i(x, y)
			game.mouse(x, y, 0)
			await wait(0.12)
	check("the name of a way out is on a new scroll", places.scroll.size == Vector2(209, 62) and places._scrolls.is_ready(), [pointed, places.scroll])
	check("with dark letters on it", scene._icons.text.scrolls == [places.scroll] and scene._icons.text._runs.any(func(run: Dictionary) -> bool: return places.scroll.has_point(run.at)), scene._icons.text.scrolls)
	check("nothing of the original's lies there", places._front_image.get_region(Rect2i(places.scroll)).get_data().count(255) < 200, places._front_image.get_region(Rect2i(places.scroll)).get_data().count(255))
	await shot("13_scroll")
	game.mouse(400, 420, 0)  # no way out, and no sky
	await wait_for(func() -> bool: return not places.scroll.has_area(), 3)
	check("and goes with it", scene._icons.text.scrolls.is_empty())
	var there := new_sky_at(places)
	check("the new sky is wherever the original has its own", there.x == there.y and there.y > 100, there)
	scene.set_process(false)
	var storm: PackedByteArray = places._last.duplicate()
	for at: int in [6, 10]:
		storm.encode_s16(at, 4)
	places.show_place(storm, scene._texture)
	await wait_for(func() -> bool: return places._clouds_of == "storm")
	check("with another weather comes the light of its clouds", (places._sky.material as ShaderMaterial).get_shader_parameter("sun_light_a") in places._clouds.values())
	scene.set_process(true)
	check("goes back to the room", game.load_state(FileAccess.get_file_as_bytes(room)) == "")
	await wait_for(seen.bind(13), 5)
	check("which is there at once", places._now.painted != null and places._now.ready == 1 or scene._painter == null)
	if kept:
		var file: String = places._now.file
		places._now.painted = null
		places._now.looked = false
		await wait_for(func() -> bool: return places._now.painted != null, 5)
		check("or read from its file", places._now.job == null and file.get_file() == kept[0], file)
	scene._open_menu()
	await wait(0.3)
	var before := Curtain.before_menu
	scene.menu.closed.emit()
	Curtain.ask()
	scene._curtain._look()
	check("the port's menu is not seen any more while something new is read", Curtain.closed and Curtain.before_menu == null and scene._curtain._shown.get_image().get_data() == before.get_data())
	await wait(0.3)
	check("only for a moment", not Curtain.closed and not Curtain.asked)
	game.load_state(FileAccess.get_file_as_bytes(menu))
	await wait_for(func() -> bool: return not places.visible, 5)
	check("no place in the menu", places._now == null and not places.visible and scene._people._light.is_empty())


## The new map of the sea, with its marks where the original has them, and the book at the start.
## The world of a battle goes on between two steps of the game. Seen from outside, where the eye flies around the ship.
func _moves_between_steps(game: Object) -> void:
	game.key(0x3c)
	await wait(0.1)
	game.key(0xbc)
	await wait_for(func() -> bool: return scene._ships._ships.size() > 0, 3)
	await wait(0.6)
	var steps := {}
	var shown := {}
	var farthest := 0.0
	var moved := 0.0
	var before: float = scene._sky.numbers[5]
	var began := Time.get_ticks_msec()
	while Time.get_ticks_msec() - began < 1500:
		await process_frame
		var now: float = scene._sky.numbers[5]
		steps[scene._sky.step[5]] = true
		shown[now] = true
		var by := absf(fposmod(now - before + 500, 1000) - 500)
		farthest = maxf(farthest, by)
		moved += by
		before = now
	check("the eye turns between two steps of the game too", shown.size() > 2 * steps.size() and steps.size() > 5, [steps.size(), shown.size()])
	check("night does not fall because one looks from outside", not scene._sky.is_sailing() and absf(scene._sky.hour - scene._sky.step[2]) < 1, [scene._sky.hour, scene._sky.step[2]])
	check("and evenly", farthest < moved / 8, [farthest, moved])
	var behind := absf(fposmod(before - scene._sky.step[5] + 500, 1000) - 500)
	check("not far behind the game", behind < 90, behind)
	game.key(0x3b)
	await wait(0.1)
	game.key(0xbb)
	await wait_for(func() -> bool: return scene._deck._view >= 0, 3)
	await wait(0.3)
	check("another view is there at once", absf(scene._sky.numbers[17] - scene._sky.step[17]) < 200, [scene._sky.numbers[17], scene._sky.step[17]])


func _papers_and_maps(game: Object, data: Node, sea: String, book: String) -> void:
	var papers: Control = scene._papers
	var shown := func() -> bool: return papers.visible
	check("loads a game with the map of the sea", game.load_state(FileAccess.get_file_as_bytes(sea)) == "")
	game.mouse(300, 60, 0)
	await wait(0.5)
	await wait_for(shown, 20)
	check("the new map of the sea", papers.visible and papers.page in ["map0", "map1"], papers.page)
	var towns: Array = papers.marks.filter(func(mark: Dictionary) -> bool: return mark.kind == 0)
	check("with all towns, the ship and the buttons", towns.size() == 20 and papers.marks.any(func(mark: Dictionary) -> bool: return mark.kind == 1) and papers.marks.filter(func(mark: Dictionary) -> bool: return mark.kind == 3).size() == 3, papers.marks)
	await shot("13_sea")
	var with := root.get_texture().get_image()
	var kept: Array[Dictionary] = papers.marks.duplicate()
	papers.marks.assign(kept.filter(func(mark: Dictionary) -> bool: return mark.kind != 0))
	papers.queue_redraw()
	await process_frame; RenderingServer.force_draw(false)
	await process_frame; RenderingServer.force_draw(false)
	var without := root.get_texture().get_image()
	papers.marks.assign(kept)
	papers.queue_redraw()
	var to_window: Transform2D = root.get_final_transform() * papers.get_global_transform()
	var worst := 0.0
	for town in towns:
		var place: Vector2 = town.part.position + Vector2(0.5 + (papers.size.x - 640) / 2, 0.5)
		if towns.any(func(other: Dictionary) -> bool: return other != town and other.part.position.distance_to(town.part.position) < 18) or kept.any(func(mark: Dictionary) -> bool: return mark.kind in [1, 2] and mark.part.position.distance_to(town.part.position) < 24):
			continue  # others lie on it
		var middle := Vector2.ZERO
		var weight := 0.0
		var from := Vector2i(to_window * (place - Vector2(9, 9)))
		var to := Vector2i(to_window * (place + Vector2(9, 9)))
		for y in range(from.y, to.y):
			for x in range(from.x, to.x):
				var a := with.get_pixel(x, y)
				var b := without.get_pixel(x, y)
				if absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b) > 0.4:
					middle += Vector2(x + 0.5, y + 0.5)
					weight += 1
		worst = maxf(worst, (to_window.affine_inverse() * (middle / weight)).distance_to(place) if weight else 99.0)
	check("the towns lie where the original has them", worst < 1, worst)
	await click(game, Vector2i(564, 445))
	var before: String = papers.page
	await wait_for(func() -> bool: return papers.page != before and papers.visible, 10)
	check("the other map, without names or with them", papers.page != before and papers.page in ["map0", "map1"] and papers.visible, papers.page)
	await shot("13_sea_2")
	data.save_setting("new_graphics", false)
	scene._close_menu()
	await wait(0.3)
	check("the original's map when it is off", scene._papers == null and game.picture_paper().is_empty())
	data.save_setting("new_graphics", true)
	scene._close_menu()
	await wait_for(func() -> bool: return scene._papers.visible, 20)
	check("and the new one again", scene._papers.visible, scene._papers.page)
	papers = scene._papers
	check("loads the book", game.load_state(FileAccess.get_file_as_bytes(book)) == "")
	await wait_for(func() -> bool: return papers.visible and papers.page == "startscr", 20)
	check("the new book of the start", papers.visible and papers.page == "startscr", papers.page)
	await wait(0.3)
	check("with nothing of the original's on it", papers.marks.is_empty() and scene._icons._words.texts().size() == 3, scene._icons._words.texts())
	await shot("13_start")
	papers.page = "voyage"
	papers._update()
	check("the chart of a voyage stays within the sea behind it", papers.clip_contents)
	check("and has a box for the date, which goes with the window", papers._needed().has("date"), papers._needed())


## The original's picture has a hole where the new sea is. Neither a save at sea nor loading it may show that. And the new sea has none, also when the eye is hardly above a wave.
func _saves_at_sea(game: Object) -> void:
	await wait_for(func() -> bool: return not game.picture_sea().is_empty(), 5)
	var saved: PackedByteArray = game.save_state()
	for what: String in ["a save", "loading it"]:
		if what == "loading it":
			check("loads a save made at sea", game.load_state(saved) == "")
		var without := 0
		for i in 60:
			await process_frame
			without += int(game.picture_sea().is_empty())
		check("the new sea stays during " + what, without == 0, without)
	# Only the sea, and over the whole picture, without the deck and the land: near that the waves are flat. The scene puts everything back with the next picture.
	var sky: Node = scene._sky
	var parts: Array = scene.picture.get_children().filter(func(part: CanvasItem) -> bool: return part.visible and part != sky) + [sky._sky]
	scene.set_process(false)
	for part: CanvasItem in parts:
		part.hide()
	scene._curtain.self_modulate.a = 0  # it would keep the last picture when the sea is hidden
	sky.set_land({})
	sky._set_all("all_free", true)
	var deck_at: Variant = sky._materials[1].get_shader_parameter("deck_at")
	sky._set_all("deck_at", Vector4.ZERO)
	var under: float = sky.wave(Vector2(sky.numbers[13], sky.numbers[14]) / 65536) / NewShips.RISE
	for eye: float in [44 * under, 36 * under]:
		sky.numbers[17] = eye
		sky._look()
		var seen: Array[Image] = []
		for on: bool in [false, true]:
			sky.visible = on
			await process_frame; RenderingServer.force_draw(false)
			await process_frame; RenderingServer.force_draw(false)
			seen.append(root.get_texture().get_image())
		var holes := 0
		for x in range(0, seen[0].get_width(), 4):
			holes += int(seen[0].get_pixel(x, seen[0].get_height() - 2) == seen[1].get_pixel(x, seen[1].get_height() - 2))
		check("the sea reaches the lower end from " + ("hardly above a wave" if eye > 40 * under else "within one"), under > 0 and holes == 0, [under, holes])
		await shot("11_low_%d" % (eye / under))
	for part: CanvasItem in parts:
		part.show()
	scene._curtain.self_modulate.a = 1
	sky.show()
	sky._set_all("all_free", sky.all_free)
	sky._set_all("deck_at", deck_at if deck_at else Vector4.ZERO)
	scene.set_process(true)


## The introduction and the credits, from the main menu.
func _films_and_credits(game: Object, data: Node, menu: String) -> void:
	data.save_setting("skip_intro", false)
	data.save_setting("subtitles", true)
	scene._close_menu()
	check("loads the main menu for the films", game.load_state(FileAccess.get_file_as_bytes(menu)) == "")
	await wait(0.7)
	await click(game, Vector2i(345, 165))
	await wait(1.5)
	await click(game, Vector2i(345, 165))
	await wait_for(func() -> bool: return scene._films.film.begins_with("START"))
	check("the introduction is known", scene._films.film.begins_with("START"), game.picture_film())
	var book: Control = scene._films._book
	await wait_for(func() -> bool: return scene._films.count() > 0)
	check("its times are read", scene._films.count() > 2000, scene._films.count())
	var pages: Array = load("res://src/book_page.gd").words
	check("and the words of its pages", pages.size() == 7 and pages.all(func(lines: Array) -> bool: return lines.size() >= 5), pages.map(func(lines: Array) -> int: return lines.size()))
	check("the new book is shown", book.visible and scene._films.covers())
	await wait_for(func() -> bool: return scene._films.number >= 130, 20)
	await wait_for(func() -> bool: return book._sea._tried == book._sea.TRIALS.size() if book._sea else false)
	check("words appear as they are written", book._sides[0]._count > 0 and book._sides[0]._count < 200, book._sides[0]._count)
	check("the ships of the second page are ready", book._sea != null and book._sea._tried == book._sea.TRIALS.size())
	await shot("14_book")
	scene._open_menu()
	await wait(0.1)
	var time: float = scene._films.time
	await wait(0.5)
	check("the menu stops the film", scene._films.time == time and scene._films.paused)
	scene._close_menu()
	await wait(0.5)
	check("and it goes on", scene._films.time > time)
	await press(KEY_ESCAPE)
	await wait_for(func() -> bool: return scene._films.film == "")
	check("Escape ends it as always", scene._films.film == "" and not scene._films.covers() and not book.visible, game.picture_film())
	check("loads the main menu for the credits", game.load_state(FileAccess.get_file_as_bytes(menu)) == "")
	await wait(0.7)
	await click(game, Vector2i(345, 276))
	await wait_for(func() -> bool: return scene._films.covers())
	check("the new credits roll", scene._films._credits.visible and scene._films._credits._lines.size() > 30, scene._films._credits._lines.size())
	await wait(4)
	await shot("14_credits")
	await press(KEY_ESCAPE)
	await wait_for(func() -> bool: return not scene._films.covers())
	check("until one ends them", not scene._films.covers(), game.picture_film())
	game.open_film("STONE0", PackedByteArray())
	var facts := {"said": ""}
	await wait_for(func() -> bool:
		facts.said = game.film_facts()
		return facts.said != "")
	game.close_film()
	var titles: Control = scene._films._titles
	titles.prepare(JSON.parse_string(facts.said).cues)
	check("subtitles of a cartoon", titles._cues.size() > 5 and titles.at(titles._cues[0].first) != "" and titles.at(0) == "", titles._cues.size())
	var spelling: GDScript = load("res://src/spelling.gd")
	check("wrong words are corrected", spelling.correct("nehmem") == "nehmen" and spelling.correct_line("duvon", [1, 2, 3, 4, 5]) == ["du von", [1, 1, 2, 3, 4, 5]], spelling.correct_line("duvon", [1, 2, 3, 4, 5]))
	data.save_setting("subtitles", false)
	data.save_setting("skip_intro", true)


## The instruments and messages of a battle, and the mouse pointer.
func _panels_and_pointers(game: Object, data: Node, battle: String) -> void:
	check("loads a battle for its instruments", game.load_state(FileAccess.get_file_as_bytes(battle)) == "")
	var asked := Time.get_ticks_msec()
	await wait_for(func() -> bool: return scene._panels._told)
	check("new instruments are ready", scene._panels._told, "%d ms" % (Time.get_ticks_msec() - asked))
	for code in [2, 3, 4, 5]:
		game.key(code)
	var kinds := func() -> Array: return scene._panels._panels.map(func(one: RefCounted) -> int: return one.kind)
	await wait_for(func() -> bool: return kinds.call().size() >= 4)
	check("all four of them", range(4).all(func(one: int) -> bool: return one in kinds.call()), kinds.call())
	var texts: Array = scene._panels.texts()
	check("with their words and numbers", "Pink" in texts and "“Sea Snake”" in texts, texts)
	await shot("14_panels")
	data.save_setting("new_graphics", false)
	scene._close_menu()
	await wait(0.5)
	check("the original's when it is off", scene._panels == null and game.picture_panels().is_empty() and game.picture_pointer().is_empty())
	await shot("14_panels_off")
	data.save_setting("new_graphics", true)
	scene._close_menu()
	await wait_for(func() -> bool: return scene._panels._told and scene._panels.visible)
	check("and back during a battle", not game.picture_panels().is_empty())
	for code in [2, 3, 4, 5]:
		game.key(code | 0x80)
	await wait_for(func() -> bool: return not scene._panels.visible)
	check("gone when the keys are let go", not scene._panels.visible, kinds.call())


## The map of F8 in a battle near land: like the original's, which is still drawn underneath, but as wide as the window.
func _map_of_battle(game: Object, data: Node) -> void:
	var m: Variant = scene._battle_map
	for i in 3:
		if game.picture_battle_map().is_empty():
			game.key(0x42)
			await wait(0.4)  # the game asks for it once in a picture, and may miss a short one
			game.key(0xc2)
			await wait_for(func() -> bool: return m.visible, 10)
	await wait(1)
	check("the map of a battle is new", m.visible and not scene._icons.visible and m._things.size() >= 9 and m._told[m.N.LAND] >= 0, [game.picture_battle_map().size(), m._files.size(), m._told])
	if not m.visible:
		await shot("11_battle_map")
		return
	var its: Image = scene._texture.get_image()
	var heights: PackedByteArray = game.land_part(3)
	var same := 0
	var seen := 0
	for y in range(40, 440, 4):
		for x in range(40, 440, 4):
			var place := Vector2(m._told[m.N.X] + (x + 0.5 - 240) * m._scale, m._told[m.N.Y] - (y + 0.5 - 240) * m._scale) / 2048
			var colour := its.get_pixel(x, y)
			seen += 1
			same += int((colour.b > colour.r + 0.05) == (heights[int(400.5 - place.y) * 800 + int(place.x + 400.5)] < 40))
	check("land and sea are where the original has them", same > seen * 0.95, [same, seen])
	await _point_at_things(game, m, 40)
	await shot("11_battle_map")
	var before: int = m._told[m.N.X]
	await click(game, Vector2i(584 + m.more, 387))
	await wait(1)
	check("the panel's buttons are where they are drawn", m._told[m.N.X] > before, [before, m._told[m.N.X]])
	await _point_at_things(game, m, 40 - m.more)  # some are beyond the original's map now
	await wait_for(func() -> bool: return m._ships_job == null, 30)
	check("the ships are the original's, larger", m._ships_job == null and m._ships.get_width() == 4 * m.SHIPS.size() * m.SHIP_CELL, m._ships.get_size())
	before = m._told[m.N.X]
	m.set_width(1707)  # a screen of 32:9
	await wait(0.3)
	await click(game, Vector2i(524 + m.more, 387))
	await wait(1)
	check("also on a very wide screen", m.more == 534 and m._told[m.N.X] < before, [m.more, before, m._told[m.N.X]])
	scene._set_battle_width()
	await wait(0.3)
	before = m._told[m.N.SCALE]
	data.save_setting("new_graphics", false)
	scene._close_menu()
	await wait(0.3)
	check("the original's map is whole without it", scene._battle_map == null and scene._icons == null and game.picture_battle_map().is_empty())
	await shot("11_battle_map_original")
	data.save_setting("new_graphics", true)
	scene._close_menu()
	await wait_for(func() -> bool: return scene._battle_map.visible, 20)
	check("and new again", scene._battle_map.visible and scene._battle_map._told[scene._battle_map.N.SCALE] == before)
	await key(game, 0x01)
	await wait_for(func() -> bool: return not scene._battle_map.visible, 5)
	check("and closes", not scene._battle_map.visible and scene._icons.visible)
	await wait_for(func() -> bool: return scene._land.visible, 10)


func _point_at_things(game: Object, m: Variant, left: int) -> void:
	var both := []
	for i in m._sizes.size():
		var at: Vector2 = m._on_screen(i * m.EACH)
		if m._things[i * m.EACH + 2] != 14 and at.y > 60 and at.y < 420 and at.x > left and at.x < 440 + m.more:  # nothing is told about houses
			var ends := [Vector2.ZERO]
			if m._things[i * m.EACH + 2] <= 9:  # a ship as far as it is drawn
				var bow := Vector2(0, -11 * m._sizes[i] / 100).rotated(m._things[i * m.EACH + 3] * TAU / 16)
				ends = [bow, -bow, Vector2.ZERO]
			for end: Vector2 in ends:
				game.mouse(floori(at.x + end.x), floori(at.y + end.y), 0)
				await wait(0.3)
				both.append([floori(at.x + end.x), m._told[m.N.HOVER] == i, scene._pointers._now[0].y if scene._pointers._now else -1000.0])
	check("the pointer is on what one sees", both.size() > 1 and both.all(func(b: Array) -> bool: return b[1]), both)
	check("and drawn there", both.all(func(b: Array) -> bool: return absf(b[0] - b[2]) < 25), both)


func key(game: Object, code: int) -> void:
	game.key(code)
	await wait(0.1)
	game.key(code | 0x80)


func click(game: Object, at: Vector2i) -> void:
	game.mouse(at.x, at.y, 0)
	await wait(0.1)
	game.mouse(at.x, at.y, 1)
	await wait(0.1)
	game.mouse(at.x, at.y, 0)


## At how many points the new sky of a place is seen, and at how many it should be: the picture with a white sky is compared with that with a black one.
func new_sky_at(places: Control) -> Vector2i:
	var sky: ShaderMaterial = places._sky.material
	var bright: float = sky.get_shader_parameter("bright")
	var pictures: Array[Image] = []
	for light: float in [1000.0, 0.0]:
		sky.set_shader_parameter("bright", light)
		RenderingServer.force_draw(false)
		pictures.append(root.get_texture().get_image())
	sky.set_shader_parameter("bright", bright)
	var to_screen: Transform2D = root.get_final_transform() * places.get_global_transform_with_canvas()
	var found := Vector2i.ZERO
	for y in range(8, 480, 12):
		for x in range(8, 640, 12):
			var open := true
			for off: Vector2i in [Vector2i.ZERO, Vector2i(-4, -4), Vector2i(4, -4), Vector2i(-4, 4), Vector2i(4, 4)]:  # not at an edge
				var at := Vector2i(x, y) + off
				open = open and places._now.source.get_pixelv(at).a == 0 and places._front_image.get_pixelv(at).r == 0
			if open:
				var spot := Vector2i(to_screen * Vector2(x + 0.5, y + 0.5))
				found += Vector2i(int(pictures[0].get_pixelv(spot).g - pictures[1].get_pixelv(spot).g > 0.9), 1)
	return found


func sky_light(hour: float, storm: float) -> float:
	return ((load("res://src/new_sky.gd") as GDScript).colours_at(hour, storm)["deck"] as Color).get_luminance()


## In a battle with "New graphics": what swims on the water, the foam of oars, and the guns at the bow and the stern.
func _pieces_and_end_guns(game: Object) -> void:
	for file: String in ["pieces/pieces.glb", "pieces/pieces_edge.webp", "deck/openings.webp"]:
		check("there is " + file, ResourceLoader.exists("res://data/" + file))
	var sheet := Rect2(Vector2.ZERO, (load("res://data/deck/openings.webp") as Texture2D).get_size())
	for view: String in NewDeck.OPENINGS:
		for places: int in NewDeck.OPENINGS[view]:
			var fits := (NewDeck.END_GUNS[view][places] as Array).size() == places
			for opening: Array in NewDeck.OPENINGS[view][places]:
				fits = fits and opening.size() == 1 + NewDeck.STATES[view]
				for i in range(1, opening.size()):
					fits = fits and sheet.encloses(Rect2(opening[i], opening[0].size))
			check("%s: rails are open for %d guns" % [view, places], fits)
	for view: Array in [["the bow", 0x48, 0], ["the stern", 0x50, 2]]:
		for down in [true, false]:
			game.key(0x1d if down else 0x9d)
			game.key(view[1] if down else view[1] | 0x80)
			await wait(0.7)
		var deck: PackedByteArray = game.picture_deck()
		check("%s has places for two guns" % view[0], deck.size() == 64003 and deck[0] == view[2] and deck[2] >> 4 == 2 and scene._deck._guns == deck[2], deck.slice(0, 3))
	scene.set_process(false)
	var others := NewPieces.new()
	await wait_for(func() -> bool: return WorkerThreadPool.is_task_completed(others._task))
	check("their thread reads no shaders", others._made.size() > NewPieces.KINDS and others._wood.shader == null)  # that waits for the main thread, which may wait for this one
	others.free()
	var swimming: NewPieces = scene._ships._pieces
	scene._ships.forget()
	check("nothing swims after loading", not swimming.busy())
	var told := PackedInt32Array()
	for i in 50:
		told.append_array([5000 + i, NewPieces.KIND, 9 + i, i % 10, 200 * (i % 7 - 3), 2000 + 90 * i, -scene._sky.numbers[17], 1500, NewPieces.SWIMS, 0, -40])
	scene._ships.show_ships(PackedByteArray(), told.to_byte_array(), scene._sky)
	check("pieces swim, but not too many", swimming.pieces.size() == NewPieces.MOST and swimming._shown.size() == NewPieces.KINDS, swimming.pieces.size())
	check("the oldest have gone", not swimming.pieces.has(5049) and swimming.pieces.has(5000))
	var seen := 0
	for node in swimming._shown:
		seen += node.multimesh.visible_instance_count
	check("one sees them, and their foam", seen > 20 and swimming._foam.multimesh.visible_instance_count >= seen, [seen, swimming._foam.multimesh.visible_instance_count])
	await shot("12_pieces")
	told = told.slice(0, 5 * NewSmoke.NUMBERS)
	scene._ships.show_ships(PackedByteArray(), told.to_byte_array(), scene._sky)
	check("they swim on when the game has taken them away", swimming.pieces.size() == NewPieces.MOST and scene._ships.visible)
	told[2] = int(NewPieces.LIVES.y / NewPieces.STEP) + 1
	scene._ships.show_ships(PackedByteArray(), told.to_byte_array(), scene._sky)
	swimming.move(0.1)
	check("and sink in the end", swimming.pieces.size() == NewPieces.MOST - 1 and not swimming.pieces.has(5000), swimming.pieces.size())
	scene._sky.visible = false
	scene._ships.show_ships(PackedByteArray(), PackedByteArray(), scene._sky)
	check("they are gone with the battle", not swimming.busy() and not scene._ships.visible)
	scene._sky.visible = true
	for age in [2, 3, 4, 5, 6]:
		var boat := PackedInt32Array([78, NewShips.BOAT, 0, age, 0, 100, 0, 1500, -400]).to_byte_array() + PackedFloat32Array([0.0, 1.0]).to_byte_array()
		scene._ships.show_ships(boat, PackedByteArray(), scene._sky)
	check("each of six oars leaves a spot of foam", swimming.spots.size() == 6, swimming.spots.size())
	scene._ships.forget()
	check("forts and houses are as large as the original's", scene._land._size_of(300) == 0.68 and scene._land._size_of(200) == 1.4 and scene._land._size_of(203) == 1.2 and scene._land._size_of(206) == 1.2)
	scene.set_process(true)
