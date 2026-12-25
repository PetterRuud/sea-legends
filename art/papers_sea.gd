extends SceneTree
## Makes a picture of the port's own sea, sky and land for the book at the start, with a coast that is made up here: sea.png for art/papers.py.
##   godot --path game -s ../art/papers_sea.gd -- <folder>

const WIDTH := 2448
const HEIGHT := 1962
const EYE := 10.0  # metres


func _init() -> void:
	_run.call_deferred()


## A map in the format of the land of battles (native/land.h): the sea in the south, then a beach, a wood and hills far behind.
static func _map() -> PackedByteArray:
	var hills := FastNoiseLite.new()
	hills.seed = 5
	hills.frequency = 0.02
	var out := PackedByteArray()
	out.resize(251 * 4)
	for tile in 100:
		out.encode_u32(4 * (100 + tile), out.size())
		out.resize(out.size() + 10)
		for i in 6400:
			var x := tile % 10 * 80 + i % 80
			var y := tile / 10 * 80 + i / 80
			var inland := 400.0 + 3.0 * hills.get_noise_2d(x * 1.5, 0) - y  # places from the shore
			var high := 41.0 + minf(inland, 6) * 0.9 + 3 * hills.get_noise_2d(x, y) if inland > 0 else maxf(40 + inland * 1.1, 1)
			if inland > 25:
				high += 26 * exp(-pow((x - 372) / 30.0, 2) - pow((inland - 90) / 28.0, 2)) * (1.0 + 0.6 * hills.get_noise_2d(x * 2.5, y * 2.5)) * 3
			out.append(1)
			out.append(clampi(roundi(high), 0, 255))
	return out


func _run() -> void:
	var folder := OS.get_cmdline_user_args()[0]
	DisplayServer.window_set_size(Vector2i(64, 64))
	var view := SubViewport.new()
	view.size = Vector2i(WIDTH, HEIGHT)
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var paper := Control.new()
	paper.size = Vector2(640, 480)
	paper.scale = Vector2.ONE * HEIGHT / 480.0
	paper.position.x = (WIDTH - 640 * paper.scale.x) / 2
	view.add_child(paper)
	var game: Object = ClassDB.instantiate("OriginalGame")
	var sky: Control = load("res://src/new_sky.gd").new()
	var land: Control = load("res://src/new_land.gd").new(game)
	paper.add_child(sky)
	paper.add_child(land)
	# As picture_sea of the library gives them: early in the afternoon, with small waves, seen from the height of a deck towards the north.
	var eye := roundi(EYE / (1.8 * (load("res://src/new_ships.gd") as GDScript).METRES))
	var numbers := PackedInt32Array([320, 0, 13, 0, 330, 0, -1, 0, 0, -2496, -2496, 2496, -2496, 40 << 16, 40 << 16, 360, 365, eye, 106 << 16, 240, 256, 0, 0])
	numbers.resize(32)
	var sea := numbers.to_byte_array()
	var book: GDScript = load("res://src/book_sea.gd")
	for i in 6400:
		var high: float = book.SEA_LEVEL
		for k in book.WAVES.size():
			var wave: Vector3 = book.WAVES[k]
			high += 0.6 * wave.z * sin((wave.x * (i % 80) + wave.y * (i / 80) + 7.3 * k) / 80.0 * TAU)
		sea.append(maxi(int(high + 0.5), 0))
	sea.resize(sea.size() + 320 * 200)
	var coast := _map()  # as the only thing in an archive like LAND.RES, which is what the land reads
	var archive := PackedByteArray()
	archive.resize(58)
	archive.encode_u16(0, 2)
	archive.encode_u16(18, 1)
	archive.encode_u32(48, archive.size())
	archive.encode_u32(52, coast.size())
	FileAccess.open(folder.path_join("coast.res"), FileAccess.WRITE).store_buffer(archive + coast)
	land.prepare()
	land._map = 0
	land._task = WorkerThreadPool.add_task(land._make.bind(folder.path_join("coast.res"), 1, PackedByteArray()))
	var rest := 60  # pictures, once the land is there
	while rest > 0:
		sky.show_sea(sea, true)
		land.show_land(PackedInt32Array([0]).to_byte_array(), sky, 0.0)
		await process_frame
		rest -= int(land.visible and land._much == 1)
	await process_frame
	RenderingServer.force_draw(false)
	view.get_texture().get_image().save_png(folder.path_join("sea.png"))
	game.free()
	quit()
