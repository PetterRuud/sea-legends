extends SceneTree
## Draws "New graphics" without the original game, to see whether another system or graphics card can do it:
##     godot --path game --rendering-method mobile --rendering-driver <metal|vulkan|d3d12> -s tests/pictures.gd -- <folder for the pictures>
## Every shader once, the network of the painter, and battles at sea with numbers made up here, in the form of the library's (native/godot.cpp).

const WIDTH := 428  # of the picture in pixels of the original
const HEIGHT := 200


## Counts what the engine complains about, such as a shader that this driver does not take.
class Errors:
	extends Logger
	var count := 0
	func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String, _notify: bool, type: int, _from: Array[ScriptBacktrace]) -> void:
		count += int(type != ERROR_TYPE_WARNING)


var errors := Errors.new()
var out := ""
var failed := 0
var stage := Control.new()
var parts := {}


func _init() -> void:
	_run.call_deferred()


func check(name: String, ok: bool, more: Variant = "") -> void:
	print("%s  %s  %s" % ["ok    " if ok else "FAILED", name, more])
	failed += int(not ok)


func pictures(count: int) -> void:
	for i in count:
		await process_frame


## Saves what is on the screen, and tells how many colours it has.
func shoot(name: String) -> int:
	await process_frame
	RenderingServer.force_draw(false)
	var image := root.get_texture().get_image()
	image.save_png(out.path_join(name + ".png"))
	image.convert(Image.FORMAT_RGB8)
	image.resize(160, 90, Image.INTERPOLATE_NEAREST)
	var colours := {}
	var data := image.get_data()
	for i in range(0, data.size(), 3):
		colours[data[i] << 16 | data[i + 1] << 8 | data[i + 2]] = true
	return colours.size()


func _run() -> void:
	out = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(out)
	root.size = Vector2i(WIDTH * 3, 720)
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	print(OS.get_name(), ", ", RenderingServer.get_current_rendering_driver_name(), ", ", RenderingServer.get_current_rendering_method(), ", ", RenderingServer.get_video_adapter_name())
	OS.add_logger(errors)
	await _shaders()
	await _painter()
	await _battles()
	OS.remove_logger(errors)
	check("no errors of the engine", errors.count == 0, errors.count)
	print("failed: ", failed)
	quit(int(failed > 0))


func _shaders() -> void:
	var grid := Control.new()
	root.add_child(grid)
	var view := SubViewport.new()
	view.size = Vector2i(WIDTH * 3, 360)
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var eye := Camera3D.new()
	eye.projection = Camera3D.PROJECTION_ORTHOGONAL
	eye.size = 4
	eye.position.z = 10
	view.add_child(eye)
	view.add_child(DirectionalLight3D.new())
	grid.add_child(view)
	var shown := TextureRect.new()
	shown.texture = view.get_texture()
	shown.position.y = 360
	grid.add_child(shown)
	var flat := 0
	var solid := 0
	for file in ResourceLoader.list_directory("res://shaders"):
		if not file.ends_with(".gdshader"):
			continue
		var shader: Shader = load("res://shaders/" + file)
		var made := ShaderMaterial.new()
		made.shader = shader
		check(file, not shader.get_shader_uniform_list().is_empty() or shader.code.length() > 0)
		match shader.get_mode():
			Shader.MODE_CANVAS_ITEM:
				var one := ColorRect.new()
				one.material = made
				one.size = Vector2(80, 80)
				one.position = Vector2(flat % 15, flat / 15) * 85
				grid.add_child(one)
				flat += 1
			Shader.MODE_SPATIAL:
				var one := MeshInstance3D.new()
				one.mesh = BoxMesh.new()
				one.material_override = made
				one.custom_aabb = AABB(Vector3.ONE * -100, Vector3.ONE * 200)
				one.position = Vector3(solid % 11 - 5, 1.2 - solid / 11 * 1.2, 0)
				one.scale = Vector3.ONE * 0.7
				view.add_child(one)
				solid += 1
			Shader.MODE_SKY:
				var world := WorldEnvironment.new()
				world.environment = Environment.new()
				world.environment.background_mode = Environment.BG_SKY
				world.environment.sky = Sky.new()
				world.environment.sky.sky_material = made
				view.add_child(world)
	await pictures(8)
	check("all shaders drawn", await shoot("shaders") > 1, "%d flat, %d solid" % [flat, solid])
	grid.queue_free()


func _painter() -> void:
	if RenderingServer.get_rendering_device() == null:
		print("no painter: this driver has no compute shaders")
		return
	var speed: float = load("res://src/repaint.gd").measure()
	print("the networks take %.2f ms for 1000 pixels" % speed)
	load("res://src/repaint.gd")._speed = minf(speed, 1.0)  # also where it would be too slow for playing
	var painter: Node = load("res://src/painter.gd").create()
	check("there is a painter", painter != null)
	if painter == null:
		return
	root.add_child(painter)
	var picture := (load("res://data/ui/launcher.webp") as Texture2D).get_image() if ResourceLoader.exists("res://data/ui/launcher.webp") else Image.create_empty(160, 120, false, Image.FORMAT_RGBA8)
	if picture.is_compressed():
		picture.decompress()
	picture.clear_mipmaps()
	picture.convert(Image.FORMAT_RGBA8)
	picture.resize(160, 120, Image.INTERPOLATE_LANCZOS)
	var job: RefCounted = painter.paint(picture)
	var done := [false]
	job.finished.connect(func() -> void: done[0] = true)
	var until := Time.get_ticks_msec() + 300000
	while not done[0] and Time.get_ticks_msec() < until:
		await process_frame
	check("the painter paints", done[0])
	if done[0]:
		job.image.save_png(out.path_join("painter.png"))
		var small: Image = job.image.duplicate()
		small.generate_mipmaps(); small.resize(160, 120, Image.INTERPOLATE_TRILINEAR)
		var apart := 0.0
		for y in 120:
			for x in 160:
				apart += absf(small.get_pixel(x, y).get_luminance() - picture.get_pixel(x, y).get_luminance())
		check("what it paints is the picture", apart / 19200 < 0.06, apart / 19200)
	painter.queue_free()


## The sea as the library tells it: hour, weather (0 to 3, or 4 for the storm), heading in thousandths of a circle.
func sea(hour: int, weather: int, heading: int, moment: float) -> PackedByteArray:
	var turn := heading / 1000.0 * TAU
	var ahead := Vector2(sin(turn), -cos(turn)) * 2496
	var side := Vector2(cos(turn), sin(turn)) * 2496 * WIDTH / 320.0
	var left := ahead - side
	var right := ahead + side
	var n := PackedInt32Array([WIDTH, int(weather == 4), hour, weather % 4, 900 if weather == 4 else 500, heading, -1, 3, 324,
		int(left.x), int(left.y), int(right.x), int(right.y), 2650368, 2604640, 362, 357, 600, 80 << 16, 240, 256, -467, 172])
	n.resize(32)
	var data := n.to_byte_array()
	for y in 80:  # waves that go on from one end of the map to the other
		for x in 80:
			var high := 0.0
			for w: Vector3 in [Vector3(3, 1, 1.0), Vector3(-5, 7, 0.7), Vector3(11, 4, 0.5), Vector3(9, -13, 0.4), Vector3(21, 17, 0.3)]:
				high += w.z * sin(TAU * (w.x * x + w.y * y) / 80 + moment * w.z)
			data.append(int(clampf(high * 2.2 + 2, 0, 8)))
	data.resize(128 + 6400 + WIDTH * HEIGHT)  # nothing of the original is in the picture
	return data


func ship(number: int, kind: int, country: int, damage: int, hull: int, across: float, ahead: float, bow: float) -> PackedByteArray:
	var data := PackedInt32Array([number, kind, country, damage, 6, hull, int(across * ahead), int(ahead), -500, 0, 0]).to_byte_array()
	data.encode_float(36, sin(bow))
	data.encode_float(40, cos(bow))
	return data


## kinds: see new_smoke.gd
func effect(number: int, kind: int, age: int, frame: int, across: float, ahead: float, high: int, size: int) -> PackedByteArray:
	return PackedInt32Array([number, kind, age, frame, int(across * ahead), int(ahead), high, size, 0, 0, 0]).to_byte_array()


func _battles() -> void:
	stage.size = Vector2(2 * WIDTH, 480)
	stage.scale = Vector2.ONE * 1.5
	root.add_child(stage)
	parts = {sky = load("res://src/new_sky.gd").new(), ships = load("res://src/new_ships.gd").new(), rain = load("res://src/new_rain.gd").new(false), deck = load("res://src/new_deck.gd").new(), rain_on_deck = load("res://src/new_rain.gd").new(true)}
	for name: String in parts:
		stage.add_child(parts[name])
	var sky: Control = parts.sky
	var deck: Control = parts.deck
	var below: Array[ShaderMaterial] = sky.materials()
	deck.below = below
	sky.light_changed.connect(func(light: Color) -> void: deck.set_light(light, sky.lamp_light()))
	var until := Time.get_ticks_msec() + 300000
	while not parts.ships.is_ready() and Time.get_ticks_msec() < until:
		parts.ships.hurry()
		await process_frame
	check("the ships are ready", parts.ships.is_ready())
	var fleet := ship(1, 8, 1, 0, 200, -0.55, 9000, 1.2) + ship(2, 0, 2, 1, 180, 0.42, 6500, 2.4) + ship(3, 3, 0, 0, 200, -0.12, 5200, 4.4)
	var close := ship(4, 1, 1, 2, 160, 0.1, 3300, 1.9)
	var fight := effect(11, 5, 34, 34, 0.1, 3300, -371, 5600) + effect(12, 6, 14, 0, 0.0, 3200, 2354, 10000) + effect(13, 8, 5, 3, -0.2, 3100, -484, 1500) + effect(14, 0, 4, 0, -0.35, 1500, -200, 3000)
	var on_deck := PackedByteArray([1, 2, 63, 8])  # the frigate's side, damaged
	on_deck.resize(4 + 320 * HEIGHT)
	await _battle("day", [12, 1, 250], fleet, PackedByteArray(), PackedByteArray())
	await _battle("evening", [18, 2, 700], fleet + close, fight, PackedByteArray())
	await _battle("night", [23, 1, 100], fleet + close, fight, on_deck)
	await _battle("storm", [15, 4, 400], fleet, PackedByteArray(), on_deck)


func _battle(name: String, moment: Array, ships: PackedByteArray, effects: PackedByteArray, on_deck: PackedByteArray) -> void:
	var sky: Control = parts.sky
	sky.show_sea(PackedByteArray(), false)
	sky.expect("")
	var until := Time.get_ticks_msec() + 120000
	var data := sea(moment[0], moment[1], moment[2], 0)
	sky.expect(sky.weather_of(data))
	parts.deck.expect(on_deck)
	while not (sky.has(sky.weather_of(data)) and parts.deck.is_ready()) and Time.get_ticks_msec() < until:
		await process_frame
	var began := Time.get_ticks_msec()
	for step in 6:
		data = sea(moment[0], moment[1], moment[2], step * 0.4)
		parts.deck.show_deck(on_deck)
		sky.show_sea(data, not on_deck.is_empty())
		for at in range(8, effects.size(), 44):  # all of it gets older
			effects.encode_s32(at, effects.decode_s32(at) + 1)
		parts.ships.show_ships(ships, effects, sky)
		for rain: String in ["rain", "rain_on_deck"]:
			parts[rain].show_rain(sky, parts.deck, not on_deck.is_empty())
		await pictures(3)
	var took := (Time.get_ticks_msec() - began) / 18.0
	var colours := await shoot(name)
	check("battle: " + name, sky.visible and parts.ships.visible and colours > 500, "%d colours, %.0f ms a picture" % [colours, took])
