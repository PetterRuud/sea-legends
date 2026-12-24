class_name NewShips
extends Control
## With "New graphics", the ships and rowing boats of battles and voyages: models instead of the original's pictures, with the same sizes, places, directions, flags and
## damage. The library leaves the original's out of the picture and says where they are (Ship in native/wide.h). Lies over the new sky and sea. The models
## are drawn in a world of their own, which then lies over the sea; see shaders/ship.gdshaderinc for how they are seen. Smoke, shots, splashes and fire
## stand there too, see new_smoke.gd.

const ART := 32  # for set_deck_art
## In the order of the game.
const NAMES: Array[String] = ["warship", "hooker", "pinnace", "galleon", "fluyt", "pink", "batship", "brig", "frigate", "wargal"]
const FOLDER := "res://data/ships/"
const PICTURES: Array[String] = ["dutch_colour.webp", "dutch_normal.webp", "pinnace_colour.webp", "pinnace_normal.webp", "canvas.webp", "flags.webp", "boat_wood.webp", "boat_wood_normal.webp", "boat_crew.webp", "boat_crew_normal.webp"]
const BOAT := 10  # the kind of the rowing boats
const STROKE := 8.0  # steps of the game for one stroke of the oars, as the original's four pictures take
const STEP := 0.125  # seconds
const NUMBERS := 11  # for each ship from the library
const METRES := 16.2 / 2048  # in a unit of the game, on the sea as it looks; the original draws ships at half their distance on it
const RISE := 0.571  # metres in one step of the heights of the sea
const FOCUS := 320.0  # as in ship.gdshaderinc
const APART := 160.0  # between the ships in their world, so that the shadow of one never falls on another
const MOST := 12  # as in ships.gdshader

const SHADERS := {hull = "ship_hull", wood = "ship_wood", lamp = "ship_wood", sail = "ship_sail", flag = "ship_sail", pennant = "ship_sail", rope = "ship_rope", glow = "ship_glow", foam = "ship_foam", planks = "boat_wood", oar = "boat_wood", crew = "boat_crew"}
const SMALL := Vector2i(64, 64)  # the picture of them while there are none
## The first picture with something new in it would be late, because the engine would have to wait until the graphics card's programs for it are ready. So
## it stands there for some pictures while the camera sees nothing: then they are made in the background. (The number of samples must be that of the project.)
const AHEAD := 12
const FIRST_TIME := 5000  # milliseconds for it, when the system has never made them
const REST := 3.0  # seconds without any until it is so small
## Where the lanterns hang: the middle of each glow in the models. To ask the mesh for it would make everything wait for the graphics card.
const LAMPS: Dictionary[String, Array] = {
	warship = [Vector3(-2.393856525, 13.960021973, 26.896337509), Vector3(-0.000036478, 14.79679966, 27.007137299), Vector3(2.393856525, 13.960021973, 26.896337509)],
	hooker = [Vector3(0.367747515, 5.136501789, 17.967699051)],
	pinnace = [Vector3(0.525941491, 12.643578529, 27.249214172)],
	galleon = [Vector3(0.624815404, 17.722204208, 29.732757568)],
	fluyt = [Vector3(0.507026672, 10.8642416, 23.77063179)],
	pink = [Vector3(0.336154431, 4.873436451, 11.100708008)],
	batship = [Vector3(-2.84570241, 18.155353546, 34.08757019), Vector3(-0.000043392, 19.206541061, 34.229969025), Vector3(2.84570241, 18.155353546, 34.08757019)],
	brig = [Vector3(0.395283103, 6.347980022, 19.903953552)],
	frigate = [Vector3(-1.81832087, 7.829623699, 23.927080154), Vector3(1.81832087, 7.829623699, 23.927080154)],
	wargal = [Vector3(-2.570786953, 18.835027695, 27.418510437), Vector3(2.570786953, 18.835027695, 27.418510437)],
}
## The colours of the original's ships: the stain of the wood, how much of it, how light; paint of the upper parts and where it is (1 is the rail); the rail.
const COLOURS := {
	warship = {stain = Color(0.52, 0.33, 0.14), stained = 0.6, strength = 0.72, edge = Color(0.85, 0.42, 0.10), edged = 0.85, pennant = Color(0.55, 0.85, 0.85)},
	hooker = {stain = Color(0.78, 0.46, 0.18), stained = 0.65, strength = 1.25, edge = Color(0.72, 0.05, 0.04), edged = 0.95, pennant = Color(0.8, 0.2, 0.15)},
	pinnace = {stain = Color(0.60, 0.36, 0.14), stained = 0.6, strength = 0.8, edge = Color(0.72, 0.36, 0.10), edged = 0.6, pennant = Color(0.8, 0.2, 0.15)},
	galleon = {stain = Color(0.93, 0.58, 0.32), stained = 0.7, strength = 1.35, edge = Color(0.80, 0.55, 0.30), edged = 0.5, pennant = Color(0.50, 0.78, 0.88)},
	fluyt = {stain = Color(0.90, 0.60, 0.38), stained = 0.65, strength = 1.6, upper = Color(0.50, 0.55, 0.55), upper_at = Vector2(0.80, 0.90), edge = Color(0.16, 0.42, 0.18), edged = 0.7, pennant = Color(0.18, 0.58, 0.16)},
	pink = {stain = Color(0.88, 0.54, 0.26), stained = 0.7, strength = 1.5, edge = Color(0.90, 0.66, 0.42), edged = 0.5, pennant = Color(0.85, 0.16, 0.14)},
	batship = {stain = Color(0.90, 0.56, 0.22), stained = 0.5, strength = 1.45, upper = Color(0.10, 0.62, 0.66), upper_at = Vector2(0.70, 0.86), edge = Color(0.95, 0.74, 0.18), edged = 0.9, pennant = Color(0.52, 0.80, 0.90)},
	brig = {stain = Color(0.86, 0.54, 0.28), stained = 0.7, strength = 1.5, edge = Color(0.90, 0.68, 0.48), edged = 0.5, pennant = Color(0.22, 0.60, 0.18)},
	frigate = {stain = Color(0.84, 0.50, 0.24), stained = 0.6, strength = 1.35, upper = Color(0.86, 0.46, 0.38), upper_at = Vector2(0.66, 0.84), edge = Color(0.88, 0.58, 0.36), edged = 0.6, pennant = Color(0.52, 0.78, 0.86)},
	wargal = {stain = Color(0.80, 0.48, 0.22), stained = 0.6, strength = 1.25, upper = Color(0.10, 0.32, 0.56), upper_at = Vector2(0.86, 3.0), edge = Color(0.85, 0.50, 0.22), edged = 0.0, pennant = Color(0.18, 0.55, 0.16)},
}

class Ship:
	var kind := -1
	var node := MeshInstance3D.new()
	var materials: Array[ShaderMaterial] = []
	var flags: Array[ShaderMaterial] = []  # some of them
	var foam: ShaderMaterial
	var size := Vector3.ONE  # width, height, length
	var seen := true
	var place := Vector2.ZERO  # to the right of the eye and ahead, in metres
	var water := 0.0  # how high the sea is there
	var bow := Vector2.ZERO  # to the east and north
	var rowing: MeshInstance3D  # the crew of a boat and their oars
	var age := 0  # of a boat, in steps of the game
	var since := 0.0  # seconds

	func set_all(name_of: String, value: Variant) -> void:
		for m in materials:
			m.set_shader_parameter(name_of, value)

	func set_order(k: int) -> void:
		for m in materials:
			m.render_priority = k

	## The oars between two steps of the game. The mesh is the first of eight moments of a stroke, its shapes are the others.
	func row(delta: float) -> void:
		since = minf(since + delta, STEP)
		var moment := fposmod(age + since / STEP, STROKE) / STROKE * 8
		for k in range(1, 8):
			rowing.set_blend_shape_value(k - 1, maxf(1 - absf(moment - k), 0))


var _view := SubViewport.new()
var _eye := Camera3D.new()
var _sun := DirectionalLight3D.new()
var _over := ColorRect.new()
var _material := ShaderMaterial.new()
var _shaders: Dictionary[String, Shader] = {}
static var first_time := false  # the graphics card's programs for them were never made on this computer

var _files := Files.new()
var _ships: Dictionary[int, Ship] = {}  # by what the game calls them
var _smoke := NewSmoke.new()  # stands among them
var _pieces := NewPieces.new()  # swim there
var _sky: NewSky
var _on := false
var _rests := 0.0  # seconds since it was seen
var _hidden := -1  # pictures until they can be seen, see AHEAD; -1: not everything is read
var _until := 0  # but not before
var _first: Array[Ship] = []  # until then
var _effects := PackedByteArray()  # of the newest step of the game
var _new_step := false


func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	clip_contents = true
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.use_hdr_2d = true  # what is half covered at the edges would become too bright otherwise
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE  # empty; the engine then knows how to get ready for what comes
	_view.size = SMALL
	add_child(_view)
	_eye.projection = Camera3D.PROJECTION_ORTHOGONAL
	_eye.near = 1
	_eye.far = 200
	_view.add_child(_eye)
	_sun.shadow_enabled = true
	_sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	_sun.directional_shadow_max_distance = 200
	_sun.directional_shadow_fade_start = 1.0
	_sun.shadow_bias = 0.06
	_sun.shadow_normal_bias = 1.5
	_view.add_child(_sun)
	_view.add_child(_smoke)
	_view.add_child(_pieces)
	_over.set_anchors_preset(PRESET_FULL_RECT)
	_over.mouse_filter = MOUSE_FILTER_IGNORE
	_material.shader = load("res://shaders/ships.gdshader")
	_over.material = _material
	add_child(_over)
	hide()
	for part: String in SHADERS:
		if not _shaders.has(SHADERS[part]):
			_shaders[SHADERS[part]] = load("res://shaders/%s.gdshader" % SHADERS[part])
	var models: Array[String] = ["boat.glb"]
	for model in NAMES:
		models.append(model + ".glb")
	_files.want((models + PICTURES).map(func(file: String) -> String: return FOLDER + file))
	_smoke.prepare()


func _ready() -> void:
	_material.set_shader_parameter("view", _view.get_texture())


## How far away the last of them is, in metres, with some room; 0 without any. Land behind it need not be known.
func farthest(data: PackedByteArray, effects: PackedByteArray) -> float:
	var far := 0.0
	var ships := data.to_int32_array()
	for at in range(7, ships.size(), NUMBERS):
		far = maxf(far, 2 * METRES * ships[at])
	var things := effects.to_int32_array()
	for at in range(5, things.size(), NewSmoke.NUMBERS):
		far = maxf(far, 2 * METRES * things[at])
	far = maxf(far, maxf(_smoke.farthest(), _pieces.farthest()))
	return far + 150 if far > 0 else 0.0


## Waits if it is not there yet.
func _take(file: String) -> Resource:
	return _files.take(FOLDER + file)


func is_ready() -> bool:
	return _hidden == 0


## Somebody waits for them.
func hurry() -> void:
	_until = 0


## Those that are there, as places in NAMES.
func kinds() -> Array:
	return _ships.values().map(func(ship: Ship) -> int: return ship.kind).filter(func(kind: int) -> bool: return kind != BOAT)


func _make_boat() -> Ship:
	var made := Ship.new()
	made.kind = BOAT
	made.rowing = MeshInstance3D.new()
	made.rowing.extra_cull_margin = 30
	made.node.add_child(made.rowing)
	var scene := (_take("boat.glb") as PackedScene).instantiate()
	for part: Array in [[made.node, "boat"], [made.rowing, "rowing"]]:
		var node := part[0] as MeshInstance3D
		node.mesh = (scene.find_child(part[1]) as MeshInstance3D).mesh
		for i in node.mesh.get_surface_count():
			var name_of := node.mesh.surface_get_material(i).resource_name
			var m := ShaderMaterial.new()
			m.shader = _shaders[SHADERS["planks" if name_of == "wood" else name_of]]
			match name_of:
				"foam":
					made.foam = m
					m.set_shader_parameter("of_boat", true)
				"crew":
					m.set_shader_parameter("colours", _take("boat_crew.webp"))
					m.set_shader_parameter("bumps", _take("boat_crew_normal.webp"))
				_:
					m.set_shader_parameter("colours", _take("boat_wood.webp"))
					m.set_shader_parameter("bumps", _take("boat_wood_normal.webp"))
					m.set_shader_parameter("stain", Color(1.0, 0.86, 0.72))
					m.set_shader_parameter("strength", 0.82 if name_of == "wood" else 1.43)
					m.set_shader_parameter("worn", 0.55)
			node.set_surface_override_material(i, m)
			made.materials.append(m)
	scene.free()
	made.size = Vector3(2.6, 2, 9.4)
	made.set_all("nearest", 13.0)
	made.set_all("lamps", PackedVector3Array([Vector3(0, 0, 1000), Vector3(0, 0, 1000), Vector3(0, 0, 1000)]))
	_view.add_child(made.node)
	return made


func _make(kind: int) -> Ship:
	if kind == BOAT:
		return _make_boat()
	var made := Ship.new()
	made.kind = kind
	var scene := (_take(NAMES[kind] + ".glb") as PackedScene).instantiate()
	var model := scene.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	made.node.mesh = model.mesh
	made.size = model.mesh.get_aabb().size
	scene.free()
	var colours: Dictionary = COLOURS[NAMES[kind]]
	var lamps := PackedVector3Array(LAMPS[NAMES[kind]])
	var hull := "pinnace" if kind == 6 or kind == 8 else "dutch"
	for i in made.node.mesh.get_surface_count():
		var part := made.node.mesh.surface_get_material(i).resource_name
		var m := ShaderMaterial.new()
		m.shader = _shaders[SHADERS[part]]
		match part:
			"hull":
				m.set_shader_parameter("colours", _take(hull + "_colour.webp"))
				m.set_shader_parameter("bumps", _take(hull + "_normal.webp"))
				for c: String in colours:
					if c != "pennant":
						m.set_shader_parameter(c, colours[c])
			"sail":
				m.set_shader_parameter("canvas_cloth", _take("canvas.webp"))
				m.set_shader_parameter("colour", Color(1.12, 1.12, 1.12))
			"flag":
				m.set_shader_parameter("kind", 1)
				m.set_shader_parameter("flags", _take("flags.webp"))
				made.flags.append(m)
			"pennant":
				m.set_shader_parameter("kind", 2)
				m.set_shader_parameter("colour", colours["pennant"])
			"lamp":
				m.set_shader_parameter("glass", true)
				m.set_shader_parameter("colour", Color(0.45, 0.5, 0.5))
			"foam":
				made.foam = m
		made.node.set_surface_override_material(i, m)
		made.materials.append(m)
	while lamps.size() < 3:
		lamps.append(lamps[-1])
	made.set_all("lamps", lamps)
	_view.add_child(made.node)
	return made


## What `picture_ships` and `picture_effects` of the library returned with the newest picture, after `sky` has got the sea of the same one. If there is `picture_motion`
## too, `now` has the ships of that; `data` is not used then.
func show_ships(data: PackedByteArray, effects: PackedByteArray, sky: NewSky, now := PackedFloat32Array()) -> void:
	if now.is_empty():
		now = PackedFloat32Array(Array(data.to_int32_array()))
		var part := data.to_float32_array()
		for at in range(0, now.size(), NUMBERS):
			now[at] = roundi(now[at]) & 0xffffff
			now[at + 9] = part[at + 9]
			now[at + 10] = part[at + 10]
	_effects = effects
	_new_step = true
	move(sky, now)


## The ships between two steps of the game: the last part of what `picture_motion` of the library returned.
func move(sky: NewSky, now: PackedFloat32Array) -> void:
	var effects := _effects
	var count := mini(now.size() / NUMBERS, MOST)
	# In a menu or on a map there is no sea, and no steps of the game in which the last smoke would go away.
	if not sky.visible or sky.numbers.size() < 32 or count == 0 and effects.is_empty() and not _smoke.busy() and not _pieces.busy():
		if _on:
			_on = false
			hide()
			_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
			for id: int in _ships.keys():
				_drop(id)
			_smoke.clear()
			_pieces.clear()
		return
	_sky = sky
	var first := now.size() / NUMBERS - count  # the farthest ones are left out
	for id in _ships:
		_ships[id].seen = false
	var n := sky.numbers
	var canvas := Vector2(2.0 * n[0], 480)
	var horizon := n[18] / 65536.0 * 2.4
	var roll := n[7] * 2.4 / 320
	var eye := 1.8 * n[17] * METRES
	var eye_at := Vector2(n[13], n[14]) / 65536
	var left := Vector2(n[9], n[10]) / 65536
	var right := Vector2(n[11], n[12]) / 65536
	# From the eye, one metre forward and to the right, in places of the map.
	var forward := (left + right) / 2 / (78 * METRES)
	var rightward := (right - left) / 2 / (78 * METRES * n[0] / 320.0)
	var compass := n[5] / 1000.0 * TAU
	var mirrored := PackedVector4Array()
	var shared := {
		eye = eye, horizon = horizon, roll = roll, canvas = canvas, picture = Vector2(n[0], 200), rest = sky.rest, heights = sky.heights, height_scale = sky.height_scale, eye_at = eye_at,
		rightward = rightward, forward = forward, ships = float(maxi(count, 1)), all_free = sky.all_free, highest = float(sky.highest),
	}
	shared.merge(sky.land)
	var fleet: Array[Ship] = []
	var any := false
	for i in count:
		var at := (first + i) * NUMBERS
		var id := int(now[at])
		var kind := int(now[at + 1])
		if _ships.has(id) and _ships[id].kind != kind:
			_drop(id)
		if not _ships.has(id):
			_ships[id] = _make(kind)
		var ship := _ships[id]
		ship.seen = true
		var ahead := maxf(now[at + 7], 1)
		var side := now[at + 6] / ahead
		var away := 2 * ahead * METRES
		if kind == BOAT:
			away = maxf(away, 18)  # or the one that you steer would not be seen whole
		var looks := compass + atan(side)
		var bow := compass + atan2(now[at + 9], now[at + 10])
		# It lies on the waves as they are under it.
		var bow_way := Vector2(sin(bow), -cos(bow))
		var here := eye_at + away * (side * rightward + forward)
		var half := bow_way * ship.size.z * 0.33
		var broad := 1.5 if kind == BOAT else 7.0
		var beam := Vector2(-bow_way.y, bow_way.x) * broad
		var h: Array[float] = []
		for p: Vector2 in [half, -half, beam, -beam]:
			h.append(sky.wave(here + p / 16.2))
		var water := (h[0] + h[1] + h[2] + h[3]) / 4
		ship.node.visible = absf(FOCUS * side) < canvas.x / 2 + FOCUS * ship.size.z / away
		any = any or ship.node.visible
		var hull := now[at + 5]
		var sunk := clampf(1 - hull / 100.0, 0, 1)
		var climb := (h[0] - h[1]) / (2 * half.length()) - sunk * 0.35
		var lean := (h[2] - h[3]) / (2 * broad) * (0.8 if kind == BOAT else 0.6) + sunk * 0.3
		var fore := Vector3(bow_way.x, climb, bow_way.y).normalized()
		var starboard := Vector3(-bow_way.y, lean, bow_way.x)
		starboard = (starboard - fore * starboard.dot(fore)).normalized()
		var slot := Vector3(0, 0, i * APART)
		ship.node.transform = Transform3D(Basis(starboard, starboard.cross(fore), -fore), slot + Vector3(0, -sunk * ship.size.y, 0))
		ship.node.extra_cull_margin = 30
		ship.set_all("slot", slot)
		ship.set_all("sight", Vector2(sin(looks), -cos(looks)))
		ship.set_all("across", FOCUS * side)
		ship.set_all("away", away)
		ship.set_all("water", water)
		for k: String in shared:
			ship.set_all(k, shared[k])
		ship.set_all("ordered", float(i))
		ship.place = Vector2(side, 1) * away
		ship.water = water
		ship.bow = Vector2(sin(bow), cos(bow))
		fleet.append(ship)
		if kind == BOAT:
			if _new_step:
				ship.age = int(now[at + 3])
				ship.since = 0
				ship.row(0)
		else:
			ship.set_all("damage", now[at + 3] / maxf(now[at + 4] - 1, 1))
		ship.set_all("haze", (1 - exp(-away / 5000)) * 0.75)
		for flag in ship.flags:
			flag.set_shader_parameter("country", clampi(int(now[at + 2]), 0, 5) if hull >= 100 else -1)
		ship.foam.set_shader_parameter("much", 1 - sunk)
		var wide := absf(sin(bow - looks)) * ship.size.z + absf(cos(bow - looks)) * ship.size.x
		mirrored.append(Vector4(FOCUS * side, horizon + FOCUS * (eye - water) / away, FOCUS * wide / 2 / away, 0.5 * smoothstep(12, 45, away) if kind == BOAT else 0.42 * (1 - sunk)))
	for id: int in _ships.keys():
		if not _ships[id].seen:
			_drop(id)
	if _new_step:
		_smoke.show_effects(effects, sky, fleet, shared)
		_pieces.show_pieces(effects, sky, fleet, shared, _take("boat_wood.webp"))
	else:
		_smoke.look(sky, fleet, shared)
		_pieces.look(sky, fleet, shared)
	_material.set_shader_parameter("canvas", canvas)
	_material.set_shader_parameter("roll", roll)
	_material.set_shader_parameter("rest", sky.rest)
	_material.set_shader_parameter("count", count)
	for k: String in sky.land:
		_material.set_shader_parameter(k, sky.land[k])
	mirrored.resize(MOST)
	_material.set_shader_parameter("mirrored", mirrored)
	_eye.transform = Transform3D(Basis(Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, 1, 0)), Vector3(0, 110, maxi(count - 1, 0) * APART / 2))
	_eye.size = maxf(110.0, (maxi(count - 1, 0) * APART + 110) / maxf(canvas.x / canvas.y, 1.0))
	if not _on:
		_on = true
		show()
	_sun.shadow_enabled = any
	_fit()
	if _new_step:
		_light(sky)
		_smoke.move(0)
		_pieces.move(0)
	_new_step = false
	_switch()


## Draws the view only while something in it is in sight.
func _switch() -> void:
	var seen := _smoke.in_sight() or _pieces.in_sight()
	for id in _ships:
		seen = seen or _ships[id].node.visible
	_over.visible = seen
	_view.render_target_update_mode = SubViewport.UPDATE_WHEN_PARENT_VISIBLE if seen else SubViewport.UPDATE_DISABLED


func _drop(id: int) -> void:
	_ships[id].node.queue_free()
	_ships.erase(id)


## As many pixels as the screen has there, up to a limit.
func _fit() -> void:
	var real := (get_viewport().get_final_transform() * get_global_transform_with_canvas()).get_scale() * size
	var wanted := Vector2i((real * minf(1.0, 1600 / maxf(real.y, 1))).round())
	if wanted.x > 0 and wanted.y > 0 and wanted != _view.size:
		_view.size = wanted


## When another moment of the game is loaded.
func forget() -> void:
	_smoke.clear()
	_pieces.clear()


func _process(delta: float) -> void:
	if _hidden < 0 and _files.is_ready() and _smoke.is_ready():
		_hidden = AHEAD
		_until = Time.get_ticks_msec() + (FIRST_TIME if first_time else 0)
		_first = [_make(0)]
		_eye.cull_mask = 0
		_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	elif _hidden > 0 and (_hidden != AHEAD - 2 or Time.get_ticks_msec() >= _until):
		_hidden -= 1
		if _hidden == AHEAD - 1:
			_first.append(_make(BOAT))
			_view.render_target_update_mode = SubViewport.UPDATE_ONCE
		elif _hidden == 0:
			for ship in _first:
				ship.node.queue_free()
			_first.clear()
			_eye.cull_mask = 0xfffff
	_rests = 0.0 if _on else _rests + delta
	if _rests > REST and _view.size != SMALL:
		_view.size = SMALL
	if _on:
		for id in _ships:
			if _ships[id].rowing:
				_ships[id].row(delta)
		_smoke.move(delta)
		_pieces.move(delta)
		_light(_sky)
		_switch()


## The heights of the sea between the places of its map, as in waves.gdshaderinc.
## map: bytes or floats.
static func height(map: Variant, p: Vector2) -> float:
	var o := p.floor()
	var f := p - o
	var g := Vector2.ONE - f
	var wx := [g.x * g.x * g.x, 4 - 3 * f.x * f.x * (2 - f.x), 4 - 3 * g.x * g.x * (2 - g.x), f.x * f.x * f.x]
	var wy := [g.y * g.y * g.y, 4 - 3 * f.y * f.y * (2 - f.y), 4 - 3 * g.y * g.y * (2 - g.y), f.y * f.y * f.y]
	var r := 0.0
	for y in 4:
		for x in 4:
			r += map[posmod(int(o.y) + y - 1, 80) * 80 + posmod(int(o.x) + x - 1, 80)] * wx[x] * wy[y]
	return r / 36


static func _linear(c: Color) -> Vector3:
	var l := c.srgb_to_linear()
	return Vector3(l.r, l.g, l.b)


## The colour alone, as light as white.
static func _hue(c: Vector3) -> Vector3:
	return c / maxf(c.x * 0.3 + c.y * 0.55 + c.z * 0.15, 0.001)


static func brightness(sky: NewSky) -> float:
	var c := _linear(sky.look["deck"])
	return c.x * 0.3 + c.y * 0.55 + c.z * 0.15


## The light of the hour, from the colours of the sky, as numbers.
static func light_of(sky: NewSky) -> Dictionary[String, Vector3]:
	var look := sky.look
	var bright := brightness(sky)
	var direct := smoothstep(-0.02, 0.09, sky.sun.y) * (1 - sky.storm)
	var top := _hue(_linear(look["top"]))
	var low := _hue(_linear(look["low"]))
	var sea := _hue(_linear(look["mid"]))
	var soft := bright * (1 + 1.1 * (1 - direct))
	var up := (Vector3.ONE.lerp(top, 0.45) * 0.34 + Vector3.ONE * 0.05) * soft
	var side := Vector3.ONE.lerp(low, 0.6) * 0.36 * soft
	var down := Vector3.ONE.lerp(sea, 0.6) * 0.16 * soft
	var bolt := Vector3(0.45, 0.48, 0.6) * sky.flash * 0.6
	var sun := _hue(_linear(look["cloud_sun"])) * bright * direct * 0.85
	return {sun_colour = sun, light_up = up + bolt, light_side = side + bolt, light_down = down + bolt * 0.4, haze_colour = _linear(look["far_colour"])}


func _light(sky: NewSky) -> void:
	var lights := light_of(sky)
	var lamps := sky.lamp_light()
	var foam := _linear(sky.look["foam_colour"])
	for id in _ships:
		var ship := _ships[id]
		for k: String in lights:
			ship.set_all(k, lights[k])
		ship.set_all("lamp_light", lamps)
		ship.set_all("lit_by_fire", not _smoke.bursts.is_empty())
		if _smoke.bursts:
			ship.set_all("bursts", _smoke.lights_at(ship.place, ship.water))
		ship.foam.set_shader_parameter("colour", foam)
	_smoke.set_light(lights, Vector3(sky.sun.x, maxf(sky.sun.y, 0.02), sky.sun.z), 1 - smoothstep(0.05, 0.6, brightness(sky)))
	_pieces.set_light(lights, Vector3(sky.sun.x, maxf(sky.sun.y, 0.02), sky.sun.z), foam, _smoke.bursts)
	_material.set_shader_parameter("bright", sky.bright)
	var way := Vector3(sky.sun.x, maxf(sky.sun.y, 0.02), -sky.sun.z)
	_sun.look_at_from_position(way * 100, Vector3.ZERO, Vector3.UP if absf(way.y) < 0.99 else Vector3.RIGHT)
	_sun.visible = lights["sun_colour"] != Vector3.ZERO
