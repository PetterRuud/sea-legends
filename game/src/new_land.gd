class_name NewLand
extends Control
## With "New graphics", the land of battles: the maps of the original as real ground, with beaches, woods and mountains, and trees, rocks, houses and forts
## where the original has them. The library leaves the original's out of the picture and says which map it is and what stands on it (Thing in native/wide.h);
## native/land.h makes the ground. Lies over the new sky and sea and under the ships; see shaders/land.gdshaderinc for how it is seen.

const ART := 128  # for set_deck_art
const NUMBERS := 7  # for each thing from the library
const FOLDER := "res://data/land/"
const FLAGS := "res://data/ships/flags.webp"
const SHADER := "res://shaders/%s.gdshader"
const FILES: Array[String] = ["ground.webp", "ground_way.webp", "trees_color.webp", "trees_normal.webp", "buildings.glb", "rocks.glb"]
const PLACE := NewSky.LAND_PLACE
const ACROSS := 800 * PLACE
const POINTS := 3200  # of the ground, along each side
const STEP := ACROSS / POINTS
const PARTS := 64  # of a piece of the ground, along each side
const MOST_PIECES := 400
const DEEPEST := -0.9  # metres; one does not see the ground below that, as in land_ground.gdshader
const SQUARE := 64 * STEP  # of the plants
const UNSEEN := 8  # of the pictures of NewShips.AHEAD
const ROCK := 0
const TREE := 100
const HOUSE := 200
const FORT := 300
const FORTS: Array[String] = ["fort_stone", "fort_tower", "fort_wood"]
const POLES: Array[Vector3] = [Vector3(-20, 17.5, -20), Vector3(-17, 17, -17), Vector3(12, 13.5, -12)]  # where their flags stand, on one of the towers
const CLOTH := Vector2(5.4, 3.4)  # metres
## So much larger or smaller than the models are, as the original's pictures of them: forts, and the seven houses in the order of the game (two are barns).
const FORT_SIZE := 0.68
const HOUSE_SIZES: Array[float] = [1.4, 1.4, 1.4, 1.2, 1.4, 1.4, 1.2]

## As Ground::Look in native/land.h.
const GROUND := {rough = 1.0, hills = 1.2, peaks = 1.0, cliffs = 0.0, wood = 0.80, wood_from = 3.2, wood_to = 1e5, beach = 2.0}
## As Ground::Sowing there: how far apart and how much, then kinds of art/land_trees.py and their shares: near the sea, further inland, bushes, on the beach.
const SOWING := {apart = 10.0, wood = 1.0, palms_to = 6.0, bushes = 0.55, scrub = 0.25, beach = 0.16, bush_size = 1.0}
const PLANTS: Array[Array] = [
	[6, 0.24, 7, 0.24, 2, 0.16, 8, 0.12, 12, 0.08, 10, 0.08, 13, 0.08],
	[10, 0.28, 11, 0.24, 12, 0.22, 9, 0.12, 0, 0.06, 1, 0.02, 3, 0.03, 4, 0.03],
	[13, 0.8, 14, 0.2],
	[2, 0.4, 6, 0.3, 8, 0.3],
]

var _view := SubViewport.new()
var _far := SubViewport.new()  # how far away the land is, for the ships behind it
var _eyes: Array[Camera3D] = []
var _over := ColorRect.new()
var _over_material := ShaderMaterial.new()
var _materials: Array[ShaderMaterial] = []
var _pieces: Array[MultiMesh] = [MultiMesh.new(), MultiMesh.new()]  # as it looks, and how far away it is
var _deck := _material("land_deck")  # what the deck hides, see NewDeck
var _plants: Dictionary[Vector2i, Array] = {}  # the two nodes of each square
var _plant_materials: Array[ShaderMaterial] = []
var _thing_materials: Array[ShaderMaterial] = []
var _standing: Array[Node3D] = []  # rocks, houses, forts and the original's trees
var _fort_flags: Array[Node3D] = []  # some of them
var _models: Dictionary[String, Mesh] = {}
var _flag := _make_flag()
var _flag_materials: Array[ShaderMaterial] = []  # of each country
var _quad := QuadMesh.new()
var _sowing := PackedByteArray()
var _game: Object
var _map := -1
var _things := PackedInt32Array()
var _files: Files  # that are the same on all maps
var _built := false  # what is made of them
var _task := -1
var _made: Dictionary = {}  # by the task
var _much := 0.0  # how much of it is seen: it comes out of the haze if the curtain did not wait until it was ready
var _ready_to_show := false
var _wanted := false  # whether the game has it in its picture
static var first_time := false  # see NewShips

var _hidden := -1  # pictures until it can be seen, while the engine gets ready for what stands there (see NewShips.AHEAD); -1: not all of it does yet
var _until := 0  # but not before
var _eye_place := Vector3.ZERO
var _forward := Vector2(0, -1)
var _behind := 0.0  # how far away the last ship or smoke is, which want to know how far the land is; 0 without any
var _sky: NewSky
var _rests := 0.0  # seconds since it was seen


func _init(game: Object) -> void:
	_game = game
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	clip_contents = true
	var world := World3D.new()
	for view: SubViewport in [_view, _far]:
		view.world_3d = world
		view.transparent_bg = true
		view.use_hdr_2d = true
		view.render_target_update_mode = SubViewport.UPDATE_ONCE  # empty; the engine then knows how to get ready for what comes
		view.size = NewShips.SMALL
		add_child(view)
		var eye := Camera3D.new()  # only for what is left out beside the view
		eye.near = 0.5
		eye.far = 60000
		eye.fov = 115
		eye.cull_mask = 1 << _eyes.size()
		view.add_child(eye)
		_eyes.append(eye)
	_view.msaa_3d = Viewport.MSAA_4X
	var deck := MeshInstance3D.new()
	deck.mesh = _quad
	deck.material_override = _deck
	deck.extra_cull_margin = 1e5
	deck.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_deck.render_priority = -128  # before everything that it hides
	_view.add_child(deck)
	_over.set_anchors_preset(PRESET_FULL_RECT)
	_over.mouse_filter = MOUSE_FILTER_IGNORE
	_over_material.shader = load("res://shaders/land.gdshader")
	_over.material = _over_material
	add_child(_over)
	hide()
	_quad.size = Vector2.ONE
	_quad.center_offset = Vector3(0.5, 0.5, 0)
	var numbers := PackedFloat32Array(SOWING.values())
	for part in PLANTS:
		var kinds := PackedFloat32Array(part)
		kinds.resize(20)
		numbers.append_array(kinds)
	_sowing = numbers.to_byte_array()


## Reads the files in the background: so that they are there when a battle begins at a coast, after all that every sea needs.
func prepare() -> void:
	if _files == null:
		_files = Files.new([FLAGS] + FILES.map(func(file: String) -> String: return FOLDER + file))


func _ready() -> void:
	_over_material.set_shader_parameter("view", _view.get_texture())


func _exit_tree() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


## What the deck may hide, see NewDeck.
func materials() -> Array[ShaderMaterial]:
	return [_deck]


func _material(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(SHADER % shader)
	_materials.append(m)
	return m


## The same twice: as it looks and how far away it is.
func _pair(materials: Array[ShaderMaterial], make: Callable) -> Array[GeometryInstance3D]:
	var both: Array[GeometryInstance3D] = []
	for i in 2:
		var node: GeometryInstance3D = make.call()
		node.material_override = materials[i]
		node.layers = 1 << i
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_view.add_child(node)
		both.append(node)
	return both


## Everything that is the same on all maps, once the files are there.
func _build() -> void:
	var ground := _material("land_ground")
	var ground_far := _material("land_ground_far")
	ground.set_shader_parameter("ground", _files.take(FOLDER + "ground.webp"))
	ground.set_shader_parameter("ground_way", _files.take(FOLDER + "ground_way.webp"))
	ground.render_priority = -100  # it shines through shallow water and comes before everything else like that
	var square := PlaneMesh.new()
	square.size = Vector2.ONE
	square.center_offset = Vector3(0.5, 0, 0.5)
	square.subdivide_width = PARTS - 1
	square.subdivide_depth = PARTS - 1
	for pieces in _pieces:
		pieces.transform_format = MultiMesh.TRANSFORM_3D
		pieces.use_custom_data = true
		pieces.mesh = square
		pieces.instance_count = MOST_PIECES
		pieces.custom_aabb = AABB(Vector3(0, -100, 0), Vector3(ACROSS, 4000, ACROSS))
		for i in MOST_PIECES:
			pieces.set_instance_transform(i, Transform3D.IDENTITY)
	var both := _pair([ground, ground_far], func() -> Node3D: return MultiMeshInstance3D.new())
	for i in 2:
		(both[i] as MultiMeshInstance3D).multimesh = _pieces[i]

	var facts: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/land/trees.json"))
	var atlas := Vector2(facts["atlas"][0], facts["atlas"][1])
	var rects := PackedVector4Array()
	var sizes := PackedVector4Array()
	rects.resize(64)
	sizes.resize(64)
	for kind: Dictionary in facts["kinds"]:
		for i in 4:
			var side: Dictionary = kind["sides"][i]
			var r: Array = side["rect"]
			var at := int(kind["kind"]) * 4 + i
			rects[at] = Vector4(r[0] / atlas.x, r[1] / atlas.y, r[2] / atlas.x, r[3] / atlas.y)
			sizes[at] = Vector4(side["size"][0], side["size"][1], side["stem"][0], side["stem"][1])
	_plant_materials = [_material("land_plants"), _material("land_plants_far")]
	for m in _plant_materials:
		m.set_shader_parameter("leaves", _files.take(FOLDER + "trees_color.webp"))
		m.set_shader_parameter("rects", rects)
		m.set_shader_parameter("sizes", sizes)
	_plant_materials[0].set_shader_parameter("leaves_way", _files.take(FOLDER + "trees_normal.webp"))
	_plant_materials[0].set_shader_parameter("atlas", atlas)

	for file: String in ["buildings.glb", "rocks.glb"]:
		var scene := (_files.take(FOLDER + file) as PackedScene).instantiate()
		for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			_models[node.name] = node.mesh
			if _thing_materials.size() < (2 if file == "buildings.glb" else 4):
				var own := node.mesh.surface_get_material(0) as BaseMaterial3D
				var m := _material("land_things")
				m.set_shader_parameter("colours", own.albedo_texture)
				m.set_shader_parameter("ways", own.normal_texture)
				if file == "rocks.glb":
					m.set_shader_parameter("wet_to", 1.2)
				_thing_materials.append_array([m, _material("land_things_far")])
		scene.free()

	for country in 6:
		_flag_materials.append(_material("land_flag"))
		_flag_materials[-1].set_shader_parameter("flags", _files.take(FLAGS))
		_flag_materials[-1].set_shader_parameter("country", country)


static func _make_flag() -> ArrayMesh:
	const TALL := 12.5
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side in 6:
		for corner: Array in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
			var way := Vector3.BACK.rotated(Vector3.UP, (side + corner[0]) * TAU / 6)
			tool.set_uv(Vector2.ZERO)
			tool.set_uv2(Vector2.ZERO)
			tool.set_normal(way)
			tool.add_vertex(way * 0.11 + Vector3(0, corner[1] * TALL, 0))
	for x in 16:
		for corner: Array in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
			var at := Vector2((x + corner[0]) / 16.0, corner[1])
			tool.set_uv(at)
			tool.set_uv2(Vector2.ONE)
			tool.set_normal(Vector3.BACK)
			tool.add_vertex(Vector3(at.x * CLOTH.x, TALL - 0.3 - at.y * CLOTH.y, 0))
	return tool.commit()


## The land of the first picture of a sea, before that is shown: whether its ground is there. If there is none, or it cannot be made, too.
func expect(data: PackedByteArray) -> bool:
	if data.is_empty():
		return true
	var numbers := data.to_int32_array()
	if numbers[0] != _map:
		_begin(numbers)
	return numbers[0] == _map and _task < 0


## Whether the land that belongs into the picture is still missing there. The game waits as well, and so what has to be got ready stays the same.
func waits() -> bool:
	return _wanted and not visible and _sky.visible and (_ready_to_show or _task >= 0)


## What `picture_land` of the library returned with the newest picture, after `sky` has got the sea of the same one. behind: how far away the last thing is
## that the land could hide, in metres; 0 if there is none.
func show_land(data: PackedByteArray, sky: NewSky, behind: float) -> void:
	_sky = sky
	_wanted = not data.is_empty() and sky.numbers.size() >= 32
	if not _wanted:
		if visible:
			hide()
			_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
			_far.render_target_update_mode = SubViewport.UPDATE_DISABLED
		sky.set_land({})
		return
	var numbers := data.to_int32_array()
	if numbers[0] != _map:
		_begin(numbers)
	if not _ready_to_show:
		sky.set_land({})
		return
	if numbers.slice(1) != _things:
		_things = numbers.slice(1)
		_place_things()
	_behind = behind
	look()


## The land from where the eye is now, also between two steps of the game.
func look() -> void:
	if not _ready_to_show or not _sky.visible:
		return
	var n := _sky.numbers
	var heading := n[5] / 1000.0 * TAU
	_forward = Vector2(sin(heading), -cos(heading))
	var before := _eye_place
	_eye_place = Vector3((n[13] / 65536.0 + n[15]) * PLACE, 1.8 * n[17] * NewShips.METRES, (n[14] / 65536.0 + n[16]) * PLACE)
	if _eye_place.distance_to(before) > SQUARE:
		hide()  # another moment was loaded: then all plants there come at once, and it is back in this picture
	if not visible and (_hidden < 0 or _hidden > UNSEEN):
		return _sky.set_land({})
	_look_from(Vector2(2.0 * n[0], 480), n[18] / 65536.0 * 2.4, n[7] * 2.4 / 320, _behind)


## For the map of a battle, which can be opened before the land was ever seen: the original's heights in this one of the game's maps ("map").
## Empty until they are there. things: those that stand on it, NUMBERS for each.
func ground_of(map: int, things: PackedInt32Array) -> Dictionary:
	if map != _map:
		_begin(PackedInt32Array([map]) + things)
	return _made if _ready_to_show and map == _map else {}


func _look_from(canvas: Vector2, horizon: float, roll: float, behind: float) -> void:
	var values := {eye_place = _eye_place, forward = _forward, horizon = horizon, roll = roll, canvas = canvas, sun = Vector3(_sky.sun.x, maxf(_sky.sun.y, 0.02), -_sky.sun.z)}
	values.merge(NewShips.light_of(_sky))
	values["haze_colour"] = NewShips._linear((_sky.look["far_colour"] as Color).lerp(_sky.look["low"], 0.35))
	for m in _materials:
		for k: String in values:
			m.set_shader_parameter(k, values[k])
	for eye in _eyes:
		eye.look_at_from_position(_eye_place, _eye_place + Vector3(_forward.x, 0, _forward.y))
	if not visible:
		behind = maxf(behind, 3000)  # whatever will be seen once has to be ready
	_eyes[1].far = maxf(behind, 1)
	_lay_pieces(atan(canvas.x / 2 / NewShips.FOCUS) + 0.1, behind)
	_plant()
	for flag in _fort_flags:
		flag.rotation.y = -Vector2(_sky.numbers[21], -_sky.numbers[22]).angle()
	_over_material.set_shader_parameter("rest", _sky.rest)
	_over_material.set_shader_parameter("bright", _sky.bright)
	if not visible and _hidden:
		_sky.set_land({})
	else:
		var land := {land_on = true, ground_heights = _made["heights"], land_eye = Vector2(_eye_place.x, _eye_place.z) / PLACE, land_far = _far.get_texture()}
		if not visible:
			show()
			_come_out(1.0 if Curtain.closed else _much)
		_sky.set_land(land, _game.land_height, _view.get_texture() if _much >= 1 else null)
	_deck.set_shader_parameter("picture", canvas / Vector2(2, 2.4))
	var real := (get_viewport().get_final_transform() * get_global_transform_with_canvas()).get_scale() * size
	var wanted := Vector2i((real * minf(1.0, 1600 / maxf(real.y, 1))).round())
	if wanted.x > 0 and wanted.y > 0 and wanted != _view.size and _hidden < UNSEEN / 2:
		_view.size = wanted
		_far.size = wanted / 2
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	if behind > 0:
		_far.render_target_update_mode = SubViewport.UPDATE_ONCE


## Another map: its ground is made in the background.
func _begin(numbers: PackedInt32Array) -> void:
	if _task >= 0:
		if not WorkerThreadPool.is_task_completed(_task):
			return
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	_map = numbers[0]
	prepare()
	_ready_to_show = false
	_much = 0
	hide()
	if _sky:
		_sky.set_land({})  # the ground is no longer to be asked for
	var archive := GameData.archive("LAND.RES")
	if archive == null or _map + 1 >= archive.entries.size():
		return
	var spots := PackedFloat32Array()
	for at in range(1, numbers.size(), NUMBERS):
		if numbers[at] >= HOUSE:
			spots.append_array([numbers[at + 1] / 2048.0 + 400, 400 - numbers[at + 2] / 2048.0, (48.0 if numbers[at] >= FORT else 20.0) * _size_of(numbers[at])])
	_task = WorkerThreadPool.add_task(_make.bind(archive.path, _map + 1, spots.to_byte_array()))  # the first one is the whole archive


func _make(path: String, number: int, spots: PackedByteArray) -> void:
	var made := {}
	var archive := ResArchive.open(path)
	var map := archive.read(archive.entries[number])
	var look := PackedFloat32Array(GROUND.values())
	if _game.make_land(map, look.to_byte_array(), spots):
		var pictures: Array[Image] = [Image.create_from_data(POINTS, POINTS, false, Image.FORMAT_RH, _game.land_part(0)), Image.create_from_data(POINTS, POINTS, false, Image.FORMAT_RG8, _game.land_part(1)), Image.create_from_data(POINTS / 2, POINTS / 2, false, Image.FORMAT_RGB8, _game.land_part(2)), Image.create_from_data(800, 800, false, Image.FORMAT_R8, _game.land_part(3))]
		var names: Array[String] = ["heights", "slopes", "cover", "map"]
		for i in 4:
			pictures[i].generate_mipmaps()
			made[names[i]] = Files.upload(pictures[i])
		made["highest"] = _all_highest(_game.land_part(4).to_float32_array())
	_made = made


## From the squares of the plants to pieces twice, four times ... as large.
static func _all_highest(squares: PackedFloat32Array) -> Array[PackedFloat32Array]:
	var all: Array[PackedFloat32Array] = [squares]
	var n := POINTS / PARTS
	while n > 1:
		var half := (n + 1) / 2
		var next := PackedFloat32Array()
		next.resize(half * half)
		next.fill(-1e9)
		for y in n:
			for x in n:
				var i := (y >> 1) * half + (x >> 1)
				next[i] = maxf(next[i], all[-1][y * n + x])
		all.append(next)
		n = half
	return all


## Whether all of a piece of the ground lies deep in the sea.
func _is_deep(p: Vector3) -> bool:
	var level := roundi(log(p.z / (PARTS * STEP)) / log(2))
	var all: Array[PackedFloat32Array] = _made["highest"]
	if level >= all.size():
		return false
	var n := roundi(sqrt(all[level].size()))
	return all[level][roundi(p.y / p.z) * n + roundi(p.x / p.z)] < DEEPEST


func _process(delta: float) -> void:
	if not _built and _files and _files.is_ready():
		_built = true
		_build()
	if _task >= 0 and _built and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		if _made.is_empty():
			return
		for m in _materials:
			if m.shader.resource_path.contains("land_ground"):
				m.set_shader_parameter("heights", _made["heights"])
				m.set_shader_parameter("slopes", _made["slopes"])
				m.set_shader_parameter("cover", _made["cover"])
		for square in _plants:
			for node: Node in _plants[square]:
				node.queue_free()
		_plants.clear()
		_things.clear()
		_ready_to_show = true
		_hidden = -1
	if _wanted and _ready_to_show and not visible and _hidden:
		_get_ready()
	_rests = 0.0 if visible else _rests + delta
	if _rests > NewShips.REST and _view.size != NewShips.SMALL:
		_view.size = NewShips.SMALL
		_far.size = NewShips.SMALL
	if visible and _much < 1:
		_come_out(minf(_much + delta * 1.5, 1))


func _come_out(much: float) -> void:
	_much = much
	_over_material.set_shader_parameter("much", much)


## A step of that for each picture of the screen. The last ones draw it already: small first, then as it will be. What the graphics card has never used takes it
## longer, and so that is not all in one picture.
func _get_ready() -> void:
	if _hidden > 0:
		if _hidden == NewShips.AHEAD - 1 and Time.get_ticks_msec() < _until and not Curtain.closed:
			return
		_hidden -= 1
		if _hidden == UNSEEN:
			for i in 2:
				_eyes[i].cull_mask = 1 << i
		if _hidden in [UNSEEN, UNSEEN / 2 - 1, 0]:
			look()
	elif _plant():
		_hidden = NewShips.AHEAD
		_until = Time.get_ticks_msec() + (NewShips.FIRST_TIME if first_time else 0)
		for i in 2:
			_eyes[i].cull_mask = 0
			(_eyes[i].get_parent() as SubViewport).render_target_update_mode = SubViewport.UPDATE_ONCE


## The pieces of the ground: small near the eye, large far away, the nearest first.
func _lay_pieces(half: float, behind: float) -> void:
	var found: Array[Vector4] = []
	var here := Vector2(_eye_place.x, _eye_place.z)
	var stack: Array[Vector3] = [Vector3(0, 0, 64 * PARTS * STEP)]
	while stack:
		var p: Vector3 = stack.pop_back()
		var wide := p.z
		if p.x >= ACROSS or p.y >= ACROSS or _is_deep(p):
			continue
		var middle := Vector2(p.x + wide / 2, p.y + wide / 2) - here
		var round_it := wide * 0.7072
		if middle.length() > round_it and absf(_forward.angle_to(middle)) > half + asin(round_it / middle.length()):
			continue
		if wide > PARTS * STEP * 1.01 and here.distance_to(here.clamp(Vector2(p.x, p.y), Vector2(p.x + wide, p.y + wide))) < 2 * wide:
			for k in 4:
				stack.append(Vector3(p.x + (k & 1) * wide / 2, p.y + (k >> 1) * wide / 2, wide / 2))
		else:
			found.append(Vector4(p.x, p.y, wide, 4 * wide))
	found.sort_custom(func(a: Vector4, b: Vector4) -> bool: return Vector2(a.x + a.z / 2, a.y + a.z / 2).distance_squared_to(here) < Vector2(b.x + b.z / 2, b.y + b.z / 2).distance_squared_to(here))
	_pieces[0].visible_instance_count = mini(found.size(), MOST_PIECES)
	var near := 0
	for i in _pieces[0].visible_instance_count:
		var piece := Color(found[i].x, found[i].y, found[i].z, found[i].w)
		_pieces[0].set_instance_custom_data(i, piece)
		if here.distance_to(here.clamp(Vector2(piece.r, piece.g), Vector2(piece.r + piece.b, piece.g + piece.b))) < behind:
			_pieces[1].set_instance_custom_data(near, piece)
			near += 1
	_pieces[1].visible_instance_count = near


## The plants around the eye, in squares; a few new ones at a time, but all of them before the land is seen: whether they are there.
func _plant() -> bool:
	const REACH := 2600.0
	var here := Vector2(_eye_place.x, _eye_place.z)
	for square: Vector2i in _plants.keys():
		if (Vector2(square) * SQUARE + Vector2.ONE * SQUARE / 2).distance_to(here) > REACH + SQUARE * 2:
			for node: Node in _plants[square]:
				node.queue_free()
			_plants.erase(square)
	var new := 0
	var most := 1 if visible else 16 if _hidden < 0 else MOST_PIECES
	var first := Vector2i(((here - Vector2.ONE * REACH) / SQUARE).floor())
	var last := Vector2i(((here + Vector2.ONE * REACH) / SQUARE).floor())
	for y in range(maxi(first.y, 0), mini(last.y, POINTS / 64 - 1) + 1):
		for x in range(maxi(first.x, 0), mini(last.x, POINTS / 64 - 1) + 1):
			var square := Vector2i(x, y)
			if _plants.has(square) or here.distance_to(here.clamp(Vector2(square) * SQUARE, Vector2(square + Vector2i.ONE) * SQUARE)) > REACH:
				continue
			var buffer: PackedFloat32Array = _game.land_plants(x, y, _sowing).to_float32_array()
			_plants[square] = [] if buffer.is_empty() else _many(buffer, AABB(Vector3(x * SQUARE, -5, y * SQUARE), Vector3(SQUARE, 1200, SQUARE)))
			new += 1
			if new >= most:
				return false
	return true


func _many(buffer: PackedFloat32Array, box: AABB) -> Array[GeometryInstance3D]:
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_custom_data = true
	many.mesh = _quad
	many.instance_count = buffer.size() / 16
	many.buffer = buffer
	many.custom_aabb = box
	return _pair(_plant_materials, func() -> Node3D:
		var node := MultiMeshInstance3D.new()
		node.multimesh = many
		return node)


static func _size_of(kind: int) -> float:
	return FORT_SIZE if kind >= FORT else HOUSE_SIZES[clampi(kind - HOUSE, 0, 6)]


func _place_things() -> void:
	for node in _standing:
		node.queue_free()
	_standing.clear()
	_fort_flags.clear()
	var trees := PackedFloat32Array()
	var rocks: Dictionary[int, Array] = {}
	for at in range(0, _things.size(), NUMBERS):
		var kind := _things[at]
		var x := (_things[at + 1] / 2048.0 + 400) * PLACE
		var z := (400 - _things[at + 2] / 2048.0) * PLACE
		var y: float = _game.land_height(x, z)
		var random := hash(Vector2i(_things[at + 1], _things[at + 2]))
		var some := (random & 1023) / 1023.0
		var more := (random >> 10 & 1023) / 1023.0
		if kind >= HOUSE:
			var model := "house_%d" % (kind - HOUSE)
			if kind >= FORT:
				model = FORTS[clampi(kind - FORT, 0, 2)] + ("_damaged" if _things[at + 5] < 100 else "")
			if not _models.has(model):
				continue
			var turned := Transform3D(Basis(Vector3.UP, (0.25 - _things[at + 4] / 1000.0) * TAU).scaled(Vector3.ONE * _size_of(kind)), Vector3(x, y, z))
			for node in _pair([_thing_materials[0], _thing_materials[1]], func() -> Node3D:
				var made := MeshInstance3D.new()
				made.mesh = _models[model]
				made.transform = turned
				return made):
				_standing.append(node)
			if kind >= FORT and _things[at + 5] >= 100:
				var flag := MeshInstance3D.new()
				flag.mesh = _flag
				flag.material_override = _flag_materials[clampi(_things[at + 6], 0, 5)]
				flag.position = turned * POLES[clampi(kind - FORT, 0, 2)]
				flag.scale = Vector3.ONE * FORT_SIZE
				flag.extra_cull_margin = 10
				_view.add_child(flag)
				_standing.append(flag)
				_fort_flags.append(flag)
		elif kind >= TREE:
			if y > 0.4:
				trees.append_array([1, 0, 0, x, 0, 1, 0, y - 0.1, 0, 0, 1, z, kind - TREE, some, 0.9 + 0.2 * more, 0.95 + 0.25 * some])
		else:
			var where: Array = rocks.get_or_add(kind, [])
			where.append(Transform3D(Basis(Vector3.UP, some * TAU).scaled(Vector3.ONE * (0.85 + 0.25 * more)), Vector3(x, maxf(y, -1.0), z)))
	if trees:
		for node in _many(trees, AABB(Vector3(0, -5, 0), Vector3(ACROSS, 1200, ACROSS))):
			_standing.append(node)
	for kind in rocks:
		var model := "rock_%d" % kind
		if not _models.has(model):
			continue
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = _models[model]
		many.instance_count = rocks[kind].size()
		for i in rocks[kind].size():
			many.set_instance_transform(i, rocks[kind][i])
		for node in _pair([_thing_materials[2], _thing_materials[3]], func() -> Node3D:
			var made := MultiMeshInstance3D.new()
			made.multimesh = many
			return made):
			_standing.append(node)
