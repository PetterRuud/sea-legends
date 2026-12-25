class_name NewPieces
extends Node3D
## With "New graphics", what swims on the water of battles: pieces of ships after a hit or where one sinks, and the spots of foam that the oars of rowing
## boats leave. The library leaves the original's pieces out of the picture and says where they are (kind 8 of Effect in native/wide.h). The original
## takes each away after a random time; here they swim on until they sink. Only a picture: the game knows nothing of it. They stand in the world of the
## new ships, see new_ships.gd. The models are made by art/pieces.py.

const ART := 512  # for set_deck_art
const KIND := 8  # what the library calls them
const KINDS := 10
const MOST := 40  # at once; then the oldest goes
const LIVES := Vector2(20, 30)  # seconds until one has sunk, from and to
const SINKS := 8.0  # the last of them, in which it goes down
const DEEP := 1.9  # metres, where one does not see it any more
const ROCKS: Array[float] = [0.02, 0.14, 0.012, 0.04, 0.03, 0.04, 0.03, 0.018, 0.05, 0.02]  # how much each rocks on the small waves, long ones less
const SWIMS := 20  # so many units in a step they drift in the game; 0 on land, more or less in the air
const STEP := 0.125  # seconds in one step of the game
const FOAM := 6  # so long the foam before a new piece takes to come, in steps

## Where the blades of a boat leave the water, to the right and ahead of its middle, as in art/boats.py, and when in the stroke.
const BLADES: Array[Vector2] = [Vector2(3.66, 0.34), Vector2(-3.66, 0.34), Vector2(3.78, -0.81), Vector2(-3.78, -0.81), Vector2(3.8, -1.97), Vector2(-3.8, -1.97)]
const LEAVES := 0.52
const SPOTS := 72
const SPOT_LIFE := 3.2  # seconds; a stroke takes one
const SPOT_SIZE := 0.62  # half as wide as it begins, in metres
const SPOT_GROWS := 0.28  # with every second

class Piece:
	var id := 0
	var kind := 0
	var told := true  # by the game with the newest picture
	var born := 0.0
	var life := 0.0
	var world := Vector2.ZERO  # at the time `when`, in units of the game, to the east and north
	var speed := Vector2.ZERO  # units a second
	var when := 0.0
	var swims := true
	var landed := 0.0  # when it began to swim
	var high := 0.0  # metres above the water as it is without waves
	var rise := 0.0  # a second
	var turn := 0.0  # its length, from north over east
	var own := 0.0  # a number of its own, 0 to 1

class Spot:
	var born := 0.0
	var world := Vector2.ZERO
	var turn := 0.0
	var own := 0.0

var pieces: Dictionary[int, Piece] = {}
var spots: Array[Spot] = []
var _strokes := {}  # how many each boat has made
var _shown: Array[MultiMeshInstance3D] = []
var _foam := MultiMeshInstance3D.new()
var _made: Array[MultiMeshInstance3D] = []  # of both, before they are shown
var _task := -1
var _wood := ShaderMaterial.new()
var _below := ShaderMaterial.new()
var _flat := ShaderMaterial.new()
var _clock := 0.0
var _arrived := 0.0
var _eye := Vector2.ZERO
var _to_right := Vector2.RIGHT
var _ahead := Vector2.UP
var _wide := 1152.0
var _ships: Array[NewShips.Ship] = []
var _data := PackedByteArray()
var _numbers := PackedInt32Array()


func _init() -> void:
	_wood.next_pass = _below
	_below.render_priority = -127  # before the smoke, see _sort in new_smoke.gd
	_flat.render_priority = -128
	_task = WorkerThreadPool.add_task(_make)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		for node in _made:
			node.free()


static func _many(node: MultiMeshInstance3D, mesh: Mesh, most: int, material: Material) -> MultiMeshInstance3D:
	node.multimesh = MultiMesh.new()
	node.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	node.multimesh.use_custom_data = true
	node.multimesh.mesh = mesh
	node.multimesh.instance_count = most
	node.multimesh.visible_instance_count = 0
	node.material_override = material
	node.custom_aabb = AABB(Vector3.ONE * -1e5, Vector3.ONE * 2e5)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## The models, in the background. No shaders, see files.gd.
func _make() -> void:
	var scene := (load("res://data/pieces/pieces.glb") as PackedScene).instantiate()
	for kind in KINDS:
		_made.append(_many(MultiMeshInstance3D.new(), (scene.find_child("piece_%d" % kind) as MeshInstance3D).mesh, MOST, _wood))
	scene.free()
	var square := PlaneMesh.new()
	square.orientation = PlaneMesh.FACE_Z
	square.size = Vector2.ONE
	square.subdivide_width = 3
	square.subdivide_depth = 1
	_made.append(_many(_foam, square, MOST + SPOTS, _flat))
	_flat.set_shader_parameter("edges", load("res://data/pieces/pieces_edge.webp"))


## True once they are there.
func _ready_to_show(wood: Texture2D) -> bool:
	if _task >= 0:
		if not WorkerThreadPool.is_task_completed(_task):
			return false
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
		for node in _made:
			add_child(node)
		_shown = _made.slice(0, KINDS)
		_made.clear()
		_wood.shader = load("res://shaders/pieces.gdshader")
		_below.shader = load("res://shaders/pieces_below.gdshader")
		_flat.shader = load("res://shaders/pieces_foam.gdshader")
		_wood.set_shader_parameter("colours", wood)
		_below.set_shader_parameter("colours", wood)
	return true


func clear() -> void:
	pieces.clear()
	spots.clear()
	_strokes.clear()
	_data.clear()
	_ships.clear()
	for node in _shown:
		node.multimesh.visible_instance_count = 0
	if _shown:
		_foam.multimesh.visible_instance_count = 0


func farthest() -> float:
	var far := 0.0
	for id in pieces:
		far = maxf(far, _from_eye(pieces[id].world).y)
	return far


func busy() -> bool:
	return not pieces.is_empty()


func in_sight() -> bool:
	for node in _shown:
		if node.multimesh.visible_instance_count:
			return true
	return not _shown.is_empty() and _foam.multimesh.visible_instance_count > 0


## The same number for the same piece every time.
static func _chance(id: int, of: int) -> float:
	return (hash(id * 7 + of) & 0xffff) / 65536.0


## What `picture_effects` of the library returned with the newest picture. `ships` are those of the same one, from far to near; `shared` what all shaders
## in the world of the ships need to know of the picture; `wood` the picture of the wood of the boats.
func show_pieces(data: PackedByteArray, sky: NewSky, ships: Array[NewShips.Ship], shared: Dictionary, wood: Texture2D) -> void:
	if not _ready_to_show(wood):
		return
	var n := sky.step
	if data == _data and n == _numbers:  # another picture of the same moment
		look(sky, ships, shared)
		return
	_data = data
	_numbers = n
	_arrived = _clock
	_look_from(PackedFloat32Array(Array(n)))  # from where the game told it
	for id in pieces:
		pieces[id].told = false
	var v := data.to_int32_array()
	for at in range(0, v.size(), NewSmoke.NUMBERS):
		if v[at + 1] == KIND:
			_take(v.slice(at, at + NewSmoke.NUMBERS), n[17])
	while pieces.size() > MOST:
		var oldest: Piece = null
		for id in pieces:
			if oldest == null or pieces[id].born < oldest.born:
				oldest = pieces[id]
		pieces.erase(oldest.id)
	look(sky, ships, shared)


func _look_from(n: PackedFloat32Array) -> void:
	var turn := n[5] / 1000.0 * TAU
	_ahead = Vector2(sin(turn), cos(turn))
	_to_right = Vector2(cos(turn), -sin(turn))
	_eye = Vector2((n[13] / 65536.0 + n[15] - 400) * 2048, -(n[14] / 65536.0 + n[16] - 400) * 2048)


## The same pieces seen from another place, between two steps of the game.
func look(sky: NewSky, ships: Array[NewShips.Ship], shared: Dictionary) -> void:
	if _shown.is_empty():
		return
	for m: ShaderMaterial in [_wood, _below, _flat]:
		for k: String in shared:
			m.set_shader_parameter(k, shared[k])
	_ships = ships
	for ship: NewShips.Ship in _strokes.keys():
		if ship not in ships:
			_strokes.erase(ship)
	_wide = shared["canvas"].x
	_look_from(sky.numbers)


func _take(v: PackedInt32Array, eye: int) -> void:
	var id := v[0]
	var age := v[2] * STEP
	var life := lerpf(LIVES.x, LIVES.y, _chance(id, 0))
	if age > life:
		pieces.erase(id)
		return
	var world := _eye + v[4] * _to_right + v[5] * _ahead
	var high := 1.8 * NewShips.METRES * (eye + v[6])
	var piece: Piece = pieces.get(id)
	if piece == null or piece.kind != v[3]:
		piece = Piece.new()
		piece.id = id
		piece.kind = v[3]
		piece.life = life
		piece.turn = _chance(id, 1) * TAU
		piece.own = _chance(id, 2)
		piece.landed = _clock - age
		piece.swims = false
		pieces[id] = piece
	else:
		var steps := v[2] * STEP - (piece.when - piece.born)
		piece.speed = (world - piece.world) / steps if steps > STEP / 2 else piece.speed
	piece.told = true
	piece.born = _clock - age
	piece.when = _clock
	piece.world = world
	var swims := v[8] == SWIMS and high < 3
	if swims and not piece.swims:
		piece.landed = maxf(_clock, piece.landed)
	piece.swims = swims
	piece.high = high
	piece.rise = 0.0 if v[8] == 0 or swims else v[10] * 1.8 * NewShips.METRES / STEP


## The colours of the light, as the ships have them, and the lights of shots and fires.
func set_light(values: Dictionary, sun: Vector3, foam: Vector3, fires: Array[Vector4]) -> void:
	if _shown.is_empty():
		return
	var lights := PackedVector4Array(fires)
	lights.resize(4)
	# The way to the sun as one sees it when one looks straight ahead.
	var way := Vector3(sun.x * _to_right.x + sun.z * _to_right.y, sun.y, sun.x * _ahead.x + sun.z * _ahead.y)
	for m: ShaderMaterial in [_wood, _below, _flat]:
		for k: String in values:
			m.set_shader_parameter(k, values[k])
		m.set_shader_parameter("sunward", way)
		m.set_shader_parameter("lit_by_fire", not fires.is_empty())
		m.set_shader_parameter("fires", lights)
	_flat.set_shader_parameter("foam_colour", foam)


## Moves everything on.
func move(delta: float) -> void:
	_leave_foam()
	if _shown.is_empty() or pieces.is_empty() and spots.is_empty() and _foam.multimesh.visible_instance_count == 0:
		_clock = minf(_clock + delta, _arrived + 1.4 * STEP)
		return
	_clock = minf(_clock + delta, _arrived + 1.4 * STEP)  # not when the game stands still
	var counts := PackedInt32Array()
	counts.resize(KINDS)
	var flat := 0
	for id: int in pieces.keys():
		var piece := pieces[id]
		var age := _clock - piece.born
		if age > piece.life or not piece.swims and not piece.told:
			pieces.erase(id)
			continue
		var since := _clock - piece.when
		var here := _from_eye(piece.world + piece.speed * since)
		if not _in_sight(here):
			continue
		var down := smoothstep(piece.life - SINKS, piece.life, age)
		var basis := _turned(piece.turn, here)
		var up := piece.high + piece.rise * since
		if not piece.swims:
			var whirl := minf(maxf(up - 0.5, 0) * 0.4, 1)  # it flies head over heels, and is calm again when it comes down
			basis *= Basis(Vector3(1, 0, 0), whirl * sin(age * 9 + piece.own * 9)) * Basis(Vector3(0, 0, 1), whirl * sin(age * 7 + piece.own * 40))
		else:
			var rocks := ROCKS[piece.kind]
			basis *= Basis(Vector3(1, 0, 0), 2 * rocks * sin(age * 1.4 + piece.own * 70)) * Basis(Vector3(0, 0, 1), rocks * sin(age * 1.1 + piece.own * 40))
		var order := _order(here)
		var own := Color(1.0 if piece.swims else 0.0, -down * DEEP if piece.swims else up, piece.own, order.y)
		var origin := Vector3(NewShips.FOCUS * here.x / here.y, here.y, order.x)
		var many := _shown[piece.kind].multimesh
		many.set_instance_transform(counts[piece.kind], Transform3D(basis, origin))
		many.set_instance_custom_data(counts[piece.kind], own)
		counts[piece.kind] += 1
		if piece.swims and down < 0.3:
			var much := smoothstep(0.0, FOAM * STEP, _clock - piece.landed) * (1 - down / 0.3)
			_foam.multimesh.set_instance_transform(flat, Transform3D(_turned(piece.turn, here), origin))
			_foam.multimesh.set_instance_custom_data(flat, Color(piece.kind, much, piece.own, order.y))
			flat += 1
	for kind in KINDS:
		_shown[kind].multimesh.visible_instance_count = counts[kind]
	while spots and _clock - spots[0].born > SPOT_LIFE:
		spots.pop_front()
	for spot in spots:
		var here := _from_eye(spot.world)
		if not _in_sight(here):
			continue
		var age := _clock - spot.born
		var order := _order(here)
		var basis := _turned(spot.turn, here).scaled(Vector3.ONE * SPOT_SIZE * (1 + SPOT_GROWS * age))
		_foam.multimesh.set_instance_transform(flat, Transform3D(basis, Vector3(NewShips.FOCUS * here.x / here.y, here.y, order.x)))
		_foam.multimesh.set_instance_custom_data(flat, Color(-1, 0.85 * exp(-0.95 * age) * (1 - smoothstep(SPOT_LIFE - 0.6, SPOT_LIFE, age)), spot.own, order.y))
		flat += 1
	_foam.multimesh.visible_instance_count = flat


## Where the blades have just left the water, in the same moment of every stroke.
func _leave_foam() -> void:
	for ship in _ships:
		if ship.rowing == null:
			continue
		var stroke := floori((ship.age + ship.since / STEP) / NewShips.STROKE - LEAVES)
		var before: int = _strokes.get(ship, stroke)
		_strokes[ship] = stroke
		if stroke != before + 1:
			continue
		var beam := Vector2(ship.bow.y, -ship.bow.x)
		for blade in BLADES:
			var spot := Spot.new()
			spot.born = _clock
			spot.own = randf()
			spot.turn = randf() * TAU
			spot.world = _eye + (ship.place.x * _to_right + ship.place.y * _ahead + blade.x * beam + blade.y * ship.bow) / (2 * NewShips.METRES)
			spots.append(spot)
		while spots.size() > SPOTS:
			spots.pop_front()


## From the eye to the right and ahead, in metres.
func _from_eye(world: Vector2) -> Vector2:
	var d := world - _eye
	return Vector2(d.dot(_to_right), d.dot(_ahead)) * 2 * NewShips.METRES


func _in_sight(here: Vector2) -> bool:
	return here.y > 3 and absf(NewShips.FOCUS * here.x / here.y) < _wide / 2 + NewShips.FOCUS * 5 / here.y


## Its length turned from north over east by `turn`, as one sees it who looks at `here`: right, up, towards the viewer.
func _turned(turn: float, here: Vector2) -> Basis:
	var looks := atan2(_ahead.x, _ahead.y) + atan2(here.x, here.y)
	return Basis(Vector3.UP, PI / 2 - (turn - looks))


## Its place among the ships and their parts, as seen() of ship.gdshaderinc has it for those; and how that changes with a metre away.
func _order(here: Vector2) -> Vector2:
	var behind := 0  # ships that are farther away
	var least := 1e9
	var near := -1
	for i in _ships.size():
		if _ships[i].place.y > here.y:
			behind = i + 1
		var d := here.distance_to(_ships[i].place)
		if d < minf(_ships[i].size.z * 0.75 + 4, least):
			least = d
			near = i
	if near >= 0:
		var away := maxf(_ships[near].place.y, 13 if _ships[near].rowing else 70)
		var w := maxf(1 + (here.y - _ships[near].place.y) / away, 0.4)
		return Vector2(near + clampf((1 / w - 0.5) / 1.7, 0.02, 0.96), 1 / (1.7 * away * w * w))
	var far := 1 - log(maxf(here.y, 1)) / 10
	return Vector2((behind - 1 + 0.965 if behind else 0.002) + 0.03 * far, 0.003 / here.y)
