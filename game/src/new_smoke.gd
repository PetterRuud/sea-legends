class_name NewSmoke
extends Node3D
## With "New graphics", the smoke of guns and fires, shots, splashes, hits and explosions of battles. The library leaves the original's out of the picture
## and says what is where (Effect in native/wide.h), eight times a second; in between everything moves on here, and smoke and water stay a little longer
## than the original's. They stand in the world of the new ships, see new_ships.gd. The pictures are made by art/smoke.

const ART := 64  # for set_deck_art
const NUMBERS := 11  # for each thing from the library
const STEP := 0.125  # seconds in one step of the game
const MOST := 90
enum { GUN, LITTLE, BALL, SPLASH, HIT, FIRE, BLACK, EXPLOSION }
## Seconds. 0: as long as the original has it.
const BEHIND := 0.24  # seconds
const LIFE: Array[float] = [7.9, 0.9, 0, 2.0, 1.8, 0, 6.6, 2.7]
## The sheets of moving pictures: columns and rows; width in metres and where the place itself is, from the middle.
const SHEETS := {
	gun_side = {cells = Vector2(6, 6), size = Vector2(22.5, 22.5), middle = Vector2(7, 1.5)},
	gun_front = {cells = Vector2(6, 6), size = Vector2(21.5, 21.5), middle = Vector2(3, 1.5)},
	gun_away = {cells = Vector2(6, 6), size = Vector2(22, 22), middle = Vector2(2.4, 1.5)},
	splash_1 = {cells = Vector2(6, 4), size = Vector2(1, 1.25), middle = Vector2(0, 0.5)},
	splash_2 = {cells = Vector2(6, 4), size = Vector2(1, 1.25), middle = Vector2(0, 0.5)},
	fire = {cells = Vector2(6, 6), size = Vector2(26, 26), middle = Vector2(6, 11), flames = true},
	boom = {cells = Vector2(6, 6), size = Vector2(20, 20), middle = Vector2(0, 1.5), flames = true},
}
## Which moments of the smoke of a gun are in its sheets, in pictures of its simulation.
const MOMENTS: Array[int] = [2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 33, 36, 39, 42, 45, 48, 51, 54, 57, 60, 63, 66, 70, 74, 78, 81, 84]
const GUN_SIZE := 1.45
const THIN := 0.75  # how much of the smoke of guns right before the eye goes soon after the shot, or a broadside against the wind hides the enemy
const FIRE_SIZE := 1.7
const SPLASH_SIZE := 16.0
const BLACK_LIFE := 5.0  # seconds of each cloud of black smoke; the original makes one every 15 steps, here there are BLACK_PARTS of them in that time
const BLACK_PARTS := 5
const BLACK_LATER := 15 * STEP / BLACK_PARTS

class Part:
	var node := MeshInstance3D.new()
	var material := ShaderMaterial.new()
	var large := 1.0
	var along := 0.0  # metres towards the bow of the ship, from the place
	var beside := Vector2.ZERO  # the same to the right and ahead
	var above := 0.0
	var born := Vector3.INF  # black smoke: where it came out of the fire, to the east and north in units of the game, and metres above the water

class Thing:
	var id := 0
	var kind := 0
	var frame := 0
	var told := true  # by the game with the newest picture
	var age := 0.0  # at the time `when`
	var when := 0.0
	var world := Vector2.ZERO  # then, in units of the game, to the east and north
	var speed := Vector2.ZERO  # units a second
	var behind := 0.0  # seconds
	var high := 0.0  # metres above the water as it is without waves
	var rise := 0.0
	var mirror := 1.0
	var large := 1.0
	var seed := 0.0
	var ship := -1  # the one it is at
	var deep := 0.0
	var here := Vector2(0, 1)  # to the right and ahead in metres, as it is shown
	var parts: Array[Part] = []

var things: Dictionary[int, Thing] = {}
## The light of shots and fires, for the ships: to the right, above the water, ahead, and how strong.
var bursts: Array[Vector4] = []
var _shaders := {}
var _coming: Dictionary[String, bool] = {}
var _files: Dictionary[String, Texture2D] = {}
var _square := QuadMesh.new()
var _clock := 0.0
var _arrived := 0.0
var _eye := Vector2.ZERO
var _to_right := Vector2.RIGHT
var _ahead := Vector2.UP
var _wind := Vector2.ZERO
var _shared := {}  # uniforms
var _light := {}
var _sun := Vector3.UP
var _dark := 0.0
var _wide := 1152.0
var _data := PackedByteArray()  # that was shown last
var _numbers := PackedInt32Array()  # of the step


func _init() -> void:
	for n: String in ["smoke", "flash", "splinters", "ball"]:
		_shaders[n] = load("res://shaders/%s.gdshader" % n)
	for n: String in SHEETS:
		for more: String in [".webp", "_2.webp", "_way.png"] + (["_3.webp"] if SHEETS[n].get("flames", false) else []):
			_coming[n + more] = true
	_coming["splinters.webp"] = true
	for file in _coming:
		ResourceLoader.load_threaded_request("res://data/smoke/" + file)


## Waits if it is not there yet.
func _take(file: String) -> Texture2D:
	if _coming.erase(file):
		_files[file] = ResourceLoader.load_threaded_get("res://data/smoke/" + file)
	return _files[file]


func take_ready() -> void:
	for file: String in _coming.keys():
		if ResourceLoader.load_threaded_get_status("res://data/smoke/" + file) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_take(file)


func clear() -> void:
	for id: int in things.keys():
		_drop(id)
	bursts.clear()
	_data.clear()


func _drop(id: int) -> void:
	for part in things[id].parts:
		part.node.queue_free()
	things.erase(id)


## What `picture_effects` of the library returned with the newest picture. `ships` are those of the same one, from far to near; `shared` what all shaders
## in the world of the ships need to know of the picture.
func show_effects(data: PackedByteArray, sky: NewSky, ships: Array[NewShips.Ship], shared: Dictionary) -> void:
	var n := sky.step
	if data == _data and n == _numbers:  # another picture of the same moment
		look(sky, ships, shared)
		return
	_data = data
	_numbers = n
	_arrived = _clock
	# From where the game told it.
	_look_from(PackedFloat32Array(Array(n)))
	_wind = Vector2(n[21], n[22])
	var wind := _wind / STEP
	for id in things:
		things[id].told = false
	var v := data.to_int32_array()
	var begun := {}
	var ways := {}  # where the guns point: the ball that belongs to the smoke of a gun was made just before it
	for at in range(0, v.size(), NUMBERS):
		if v[at + 1] == BALL:
			ways[v[at] + 1] = Vector2(v[at + 8], v[at + 9])
	for at in range(0, v.size(), NUMBERS):
		var id := v[at]
		var kind := v[at + 1]
		if kind > EXPLOSION:  # see new_pieces.gd
			continue
		var age := maxi(v[at + 2] - 1, 0) * STEP  # it is one step old when it is first drawn
		if things.has(id) and (things[id].kind != kind or age < things[id].age - STEP):
			_drop(id)
		if LIFE[kind] and age > LIFE[kind] or not things.has(id) and things.size() >= MOST:
			continue
		var is_new := not things.has(id)
		var thing := Thing.new() if is_new else things[id]
		thing.told = true
		var world := _eye + v[at + 4] * _to_right + v[at + 5] * _ahead
		if kind == FIRE and not is_new:  # it goes with its ship, which is seen a little later than the game has it, see native/motion.h
			var since := age - thing.age if age > thing.age else STEP
			thing.speed = (world - thing.world) / since
			thing.behind = BEHIND if thing.speed.length() < 4000 else 0.0
		thing.age = age
		thing.when = _clock
		thing.frame = v[at + 3]
		match kind:
			GUN:
				thing.speed = wind * 0.6
				thing.rise = 50.0 if v[at + 2] < 10 else 10.0
			BALL:
				thing.speed = Vector2(v[at + 8], v[at + 9]) / STEP
				thing.rise = v[at + 10]
		thing.rise *= 1.8 * NewShips.METRES / STEP
		thing.high = 1.8 * NewShips.METRES * (n[17] + v[at + 6])
		thing.world = world
		if is_new:
			thing.id = id
			thing.kind = kind
			things[id] = thing
			begun[thing] = [v[at + 7], ways.get(id, Vector2.ZERO)]
	_shared = shared
	_wide = shared["canvas"].x
	_look_from(sky.numbers)
	for thing: Thing in begun:
		_begin(thing, begun[thing][0], begun[thing][1], ships)
	for id: int in things.keys():
		if not things[id].told and LIFE[things[id].kind] == 0:
			_drop(id)
	look(sky, ships, shared)
	_sort(ships)


func _look_from(n: PackedFloat32Array) -> void:
	var turn := n[5] / 1000.0 * TAU
	_ahead = Vector2(sin(turn), cos(turn))
	_to_right = Vector2(cos(turn), -sin(turn))
	_eye = Vector2((n[13] / 65536.0 + n[15] - 400) * 2048, -(n[14] / 65536.0 + n[16] - 400) * 2048)


## The same things seen from another place, between two steps of the game.
func look(sky: NewSky, ships: Array[NewShips.Ship], shared: Dictionary) -> void:
	_shared = shared
	_wide = shared["canvas"].x
	_look_from(sky.numbers)
	for id in things:
		var thing := things[id]
		_place(thing, ships)
		if thing.kind == SPLASH:
			# It stands on the waves as they are there.
			var spot: Vector2 = shared["eye_at"] + thing.here.x * shared["rightward"] + thing.here.y * shared["forward"]
			thing.high = sky.wave(spot)
		for part in thing.parts:
			_share(part.material)


func busy() -> bool:
	return not things.is_empty()


func farthest() -> float:
	var far := 0.0
	for id in things:
		far = maxf(far, things[id].here.y)
	return far


func in_sight() -> bool:
	for id in things:
		for part in things[id].parts:
			if part.node.visible:
				return true
	return false


## The colours of the light, as the ships have them.
func set_light(values: Dictionary, sun: Vector3, dark: float) -> void:
	_light = values
	_sun = sun
	_dark = dark


## From the eye to the right and ahead, in metres.
func _from_eye(thing: Thing) -> Vector2:
	var d := thing.world + thing.speed * (_clock - thing.when - thing.behind) - _eye
	return Vector2(d.dot(_to_right), d.dot(_ahead)) * 2 * NewShips.METRES


func _share(m: ShaderMaterial) -> void:
	for k: String in _shared:
		m.set_shader_parameter(k, _shared[k])


func _add(thing: Thing, shader: String, sheet := "") -> ShaderMaterial:
	var part := Part.new()
	part.material.shader = _shaders[shader]
	part.node.mesh = _square
	part.node.material_override = part.material
	part.node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	part.node.extra_cull_margin = 10000
	add_child(part.node)
	thing.parts.append(part)
	if sheet:
		var s: Dictionary = SHEETS[sheet]
		part.material.set_shader_parameter("one", _take(sheet + ".webp"))
		part.material.set_shader_parameter("two", _take(sheet + "_2.webp"))
		part.material.set_shader_parameter("ways", _take(sheet + "_way.png"))
		if s.get("flames", false):
			part.material.set_shader_parameter("three", _take(sheet + "_3.webp"))
		part.material.set_shader_parameter("cells", s["cells"])
		_measure(part.material, sheet, thing.large)
	part.material.set_shader_parameter("mirror", thing.mirror)
	part.material.set_shader_parameter("seed", thing.seed)
	return part.material


static func _measure(m: ShaderMaterial, sheet: String, by: float) -> void:
	m.set_shader_parameter("size", SHEETS[sheet]["size"] * by)
	m.set_shader_parameter("middle", SHEETS[sheet]["middle"] * by)


func _begin(thing: Thing, scale_of: int, gun: Vector2, ships: Array[NewShips.Ship]) -> void:
	thing.mirror = 1.0 if randf() < 0.5 else -1.0
	thing.seed = randf() * 10
	thing.here = _from_eye(thing)
	var m: ShaderMaterial
	match thing.kind:
		GUN:
			thing.large = GUN_SIZE * randf_range(0.88, 1.1)
			var sheet := "gun_front"
			if gun == Vector2.ZERO:
				gun = _gun_of(thing, ships)
			if gun != Vector2.ZERO:
				var sight := (thing.here.x * _to_right + thing.here.y * _ahead).normalized()
				var side := gun.normalized().dot(Vector2(sight.y, -sight.x))
				var away := gun.normalized().dot(sight)
				# From the front and from behind they look alike, so either will do.
				sheet = "gun_side" if away > -0.65 and away < 0.55 else "gun_away" if randf() < 0.5 else "gun_front"
				if absf(side) > 0.2:
					thing.mirror = signf(side)
			_add(thing, "smoke", sheet).set_shader_parameter("bent", 2.0)
			if thing.age < 0.2:
				m = _add(thing, "flash")
				m.set_shader_parameter("size", Vector2(30, 30))
				m.set_shader_parameter("large", 2.7)
		LITTLE:
			thing.large = randf_range(0.2, 0.3)
			_add(thing, "smoke", "gun_front")
		BALL:
			m = _add(thing, "ball")
			m.set_shader_parameter("kind", thing.frame)
			m.set_shader_parameter("size", Vector2(8, 8))
		SPLASH:
			thing.large = SPLASH_SIZE * randf_range(0.8, 1.1)
			m = _add(thing, "smoke", "splash_1" if randf() < 0.5 else "splash_2")
			m.set_shader_parameter("middle", Vector2(0, thing.large * 0.5 - 0.25))
			m.set_shader_parameter("strength", 1.12)
			m.set_shader_parameter("soft", 0.35)
			m.set_shader_parameter("on_water", true)
		HIT:
			thing.large = 0.85 * randf_range(0.85, 1.15)
			_place(thing, ships)
			m = _add(thing, "smoke", "gun_front")
			m.set_shader_parameter("colour", Vector3(0.62, 0.54, 0.46))
			if thing.age < 0.3:
				m = _add(thing, "flash")
				m.set_shader_parameter("size", Vector2(20, 20))
				if thing.ship >= 0:
					m = _add(thing, "splinters")
					m.set_shader_parameter("one", _take("splinters.webp"))
					m.set_shader_parameter("cells", Vector2(4, 4))
					m.set_shader_parameter("size", Vector2(16, 16))
		FIRE:
			m = _add(thing, "smoke", "fire")
			m.set_shader_parameter("colour", Vector3(0.24, 0.23, 0.22))
			m.set_shader_parameter("strength", 1.2)
			thing.mirror = 1.0 if _wind.dot(_to_right) >= 0 else -1.0
			# And one beside it once it burns well.
			var other := _add(thing, "smoke", "fire")
			thing.parts[1].along = 9.0 if randf() < 0.5 else -9.0
			m.set_shader_parameter("edge", 0.28)  # its smoke goes on beyond the picture
			for k: String in ["colour", "strength", "edge"]:
				other.set_shader_parameter(k, m.get_shader_parameter(k))
			for part in thing.parts:
				part.material.set_shader_parameter("mirror", thing.mirror)
		BLACK:
			for i in BLACK_PARTS:
				thing.large = randf_range(0.9, 1.2)
				thing.mirror = -thing.mirror
				thing.seed = randf() * 10
				m = _add(thing, "smoke", "gun_front")
				m.set_shader_parameter("colour", Vector3(0.17, 0.165, 0.16))
				m.set_shader_parameter("bent", 2.0)
				thing.parts[i].large = thing.large
		EXPLOSION:
			thing.large = 2.0 * scale_of / 6000.0
			m = _add(thing, "smoke", "boom")
			m.set_shader_parameter("colour", Vector3(0.24, 0.23, 0.22))
			m.set_shader_parameter("strength", 1.2)
			m.set_shader_parameter("soft", 3.0)


## Where a gun points whose ball is not to be seen: out of the side of the ship it is at, or away from the viewer.
func _gun_of(thing: Thing, ships: Array[NewShips.Ship]) -> Vector2:
	for ship in ships:
		var d := thing.here - ship.place
		if d.length() < ship.size.z * 0.7:
			var from := d.x * _to_right + d.y * _ahead
			var beam := Vector2(ship.bow.y, -ship.bow.x)
			return beam * signf(from.dot(beam))
	return thing.here.x * _to_right + thing.here.y * _ahead if thing.here.length() < 30 else Vector2.ZERO


## Which ship it is at, and what it is in front of.
func _place(thing: Thing, ships: Array[NewShips.Ship]) -> void:
	thing.here = _from_eye(thing)
	thing.ship = -1
	var count := maxi(ships.size(), 1)
	var least := 1e9
	var behind := 0  # ships that are farther away
	for i in ships.size():
		var d := thing.here - ships[i].place
		if ships[i].place.y > thing.here.y:
			behind = i + 1
		if d.length() < minf(ships[i].size.z * 0.75 + 4, least):
			least = d.length()
			thing.ship = i
	if thing.ship < 0:
		thing.deep = (behind - 1 + 0.965) / count if behind else 0.0004 / count
	else:
		var ship := ships[thing.ship]
		var back := thing.here.y - ship.place.y
		match thing.kind:
			HIT: back = -1000.0 if back < 3 else back
			FIRE: back -= 5
			EXPLOSION: back -= 8
			BLACK: back -= 3
			GUN, LITTLE: back -= 1
		# As in seen() of ship.gdshaderinc.
		var near := maxf(1 + back / maxf(ship.place.y, 70), 0.4)
		thing.deep = (thing.ship + clampf((1 / near - 0.5) / 1.7, 0.0, 0.96)) / count
	for part in thing.parts:
		if part.along and thing.ship >= 0:
			var bow := ships[thing.ship].bow
			part.beside = part.along * Vector2(bow.dot(_to_right), bow.dot(_ahead))
		part.material.set_shader_parameter("deep", thing.deep)
		part.material.set_shader_parameter("ordered", float(maxi(thing.ship, 0) if thing.ship >= 0 else behind))


## The farthest first, the ropes and the foam of the ships among them.
func _sort(ships: Array[NewShips.Ship]) -> void:
	var all: Array[Thing] = things.values()
	all.sort_custom(func(a: Thing, b: Thing) -> bool: return a.deep < b.deep if absf(a.deep - b.deep) > 1e-5 else a.here.y > b.here.y)
	var k := -120
	var next := 0
	for thing in all:
		while next < ships.size() and (next + 0.294) / ships.size() < thing.deep:
			ships[next].set_order(k)
			next += 1
			k += 1
		for part in thing.parts:
			part.material.render_priority = mini(k, 120)
			k += 1
	for i in range(next, ships.size()):
		ships[i].set_order(mini(k + i - next, 126))


static func _moment(picture: float) -> float:
	for i in range(1, MOMENTS.size()):
		if picture < MOMENTS[i]:
			return maxf(i - 1 + (picture - MOMENTS[i - 1]) / (MOMENTS[i] - MOMENTS[i - 1]), 0)
	return MOMENTS.size() - 1


## Moves everything on.
func move(delta: float) -> void:
	bursts.clear()
	if things.is_empty():
		return
	# Not when the game stands still.
	_clock = minf(_clock + delta, _arrived + 1.4 * STEP)
	for id: int in things.keys():
		var thing := things[id]
		var t := thing.age + _clock - thing.when
		if LIFE[thing.kind] and t > LIFE[thing.kind]:
			_drop(id)
			continue
		thing.here = _from_eye(thing)
		_show(thing, t)
	# The strongest lights shine on the rest.
	bursts.sort_custom(func(a: Vector4, b: Vector4) -> bool: return a.w > b.w)
	bursts.resize(mini(bursts.size(), 4))
	for id in things:
		var thing := things[id]
		if thing.kind != BALL and thing.kind != SPLASH:
			for part in thing.parts:
				if part.material.shader == _shaders["smoke"]:
					part.material.set_shader_parameter("lights", lights_at(thing.here + part.beside, _high(thing) + part.above))


## The same lights from a place.
func lights_at(place: Vector2, high: float) -> PackedVector4Array:
	var lights := PackedVector4Array()
	var sight := place.normalized()
	for b in bursts:
		var d := Vector2(b.x, b.z) - place
		lights.append(Vector4(d.x * sight.y - d.y * sight.x, b.y - high, d.dot(sight), b.w))
	lights.resize(4)
	return lights


## Where the smoke of a fire comes out now.
func _fire_of(smoke: Thing) -> Vector3:
	var place := Vector3(smoke.world.x, smoke.world.y, maxf(smoke.high - 18, 2))
	var least := 45.0
	for id in things:
		var thing := things[id]
		if thing.kind == FIRE and thing.here.distance_to(smoke.here) < least:
			least = thing.here.distance_to(smoke.here)
			place = Vector3(thing.world.x, thing.world.y, thing.high + 3)
	return place


func _high(thing: Thing) -> float:
	return thing.high + thing.rise * (_clock - thing.when)


func _show(thing: Thing, t: float) -> void:
	var ahead := thing.here.y
	var high := _high(thing)
	var much := smoothstep(1.5, 7.0, ahead)
	var frame := 0.0
	var smoke := thing.parts[0].material
	var others: Array[float] = [0, 0, 0]
	match thing.kind:
		GUN:
			frame = _moment(2 + 10 * t + 6 * (1 - exp(-t / 0.4)))
			much *= 1 - smoothstep(3.0, 7.9, t)
			much *= 1 - THIN * smoothstep(0.1, 0.6, t) * (1 - smoothstep(15.0, 50.0, ahead))
			others[1] = 1 - smoothstep(0.07, 0.17, t)
			var shine := 1 - smoothstep(0.04, 0.3, t)
			if shine > 0:
				bursts.append(Vector4(thing.here.x, high, ahead, shine))
		LITTLE:
			frame = _moment(9 + 14 * t)
			much *= 0.9 * (1 - smoothstep(0.1, 0.9, t))
		BALL:
			much = smoothstep(1.0, 3.0, ahead)
		SPLASH:
			frame = 23 * pow(maxf((t / LIFE[SPLASH] - 0.02) / 1.03, 0), 1 / 1.15)
			much = smoothstep(1.0, 4.0, ahead)
		HIT:
			frame = _moment(4 + 12 * t + 6 * (1 - exp(-t / 0.3)))
			much *= 0.9 * (1 - smoothstep(0.1, 1.8, t))
			others[1] = 1 - smoothstep(0.08, 0.22, t)
			others[2] = 1.0 if t < 0.8 else 0.0
			var shine := 0.6 * (1 - smoothstep(0.04, 0.25, t))
			if shine > 0:
				bursts.append(Vector4(thing.here.x, high, ahead, shine))
		FIRE:
			# The original's pictures: it begins with 0 to 28, burns with 29 to 76 and goes out until 105.
			var going_out := 1 - smoothstep(77.0, 104.0, thing.frame)
			var burns := smoothstep(-6.0, 24.0, thing.frame) * going_out
			var both: Array[float] = [burns, 0.8 * smoothstep(12.0, 40.0, thing.frame) * going_out]
			for i in 2:
				var m := thing.parts[i].material
				var round_trip := fposmod(t * 14 / 36 + thing.seed + 0.37 * i, 1.0)
				m.set_shader_parameter("frame", round_trip * 35)
				m.set_shader_parameter("again", fposmod(round_trip + 0.5, 1.0) * 35)
				m.set_shader_parameter("mixed", absf(2 * round_trip - 1))
				_measure(m, "fire", FIRE_SIZE * (0.35 + 0.65 * both[i]))
				m.set_shader_parameter("flames", 1.35 * minf(both[i] * 1.6, 1))
				m.set_shader_parameter("soft", 0.01 if thing.ship >= 0 and thing.frame < 78 else 2.5)  # at last it burns on the water
				others[i] = much * minf(both[i] * 2.5, 1)
			much = others[0]
			bursts.append(Vector4(thing.here.x, high + 4, ahead - 2, (0.55 + 0.2 * sin(t * 13 + thing.seed) + 0.1 * sin(t * 29)) * burns))
		BLACK:
			others.resize(BLACK_PARTS)
			for i in BLACK_PARTS:
				var part := thing.parts[i]
				var since := t - i * BLACK_LATER
				if since < 0 or since > BLACK_LIFE:
					others[i] = 0
					continue
				if part.born == Vector3.INF:
					part.born = _fire_of(thing)
				var d := Vector2(part.born.x, part.born.y) + _wind / STEP / 7 * since - _eye
				part.beside = Vector2(d.dot(_to_right), d.dot(_ahead)) * 2 * NewShips.METRES - thing.here
				part.above = part.born.z + 11 * since - high
				part.material.set_shader_parameter("frame", _moment(12 + 10 * since))
				others[i] = 0.75 * smoothstep(1.5, 7.0, ahead + part.beside.y) * smoothstep(0.0, 0.5, since) * (1 - smoothstep(1.5, BLACK_LIFE, since))
				_measure(part.material, "gun_front", part.large * (0.8 + 0.5 * since))
			much = others[0]
		EXPLOSION:
			frame = minf(1 + 18 * t, 35)
			much *= 1 - smoothstep(1.5, 2.7, t)
			var shine := 1 - smoothstep(0.2, 1.2, t)
			smoke.set_shader_parameter("flames", 1.3 * (1 - smoothstep(1.2, 2.2, t)))
			if shine > 0:
				bursts.append(Vector4(thing.here.x, high, ahead - 8, shine))
	others[0] = much
	var sight := Vector2(thing.here.x, maxf(ahead, 0.1)).normalized()
	var compass := sight.x * _to_right + sight.y * _ahead  # to the east and north
	var water := thing.high if thing.kind == SPLASH else 0.0
	for i in thing.parts.size():
		var part := thing.parts[i]
		var m := part.material
		var away := ahead + part.beside.y
		var across := NewShips.FOCUS * (thing.here.x + part.beside.x) / maxf(away, 0.1)
		part.node.visible = others[i] > 0.004 and away > 1 and absf(across) < _wide / 2 + NewShips.FOCUS * 40 / away
		if not part.node.visible:
			continue
		m.set_shader_parameter("across", across)
		m.set_shader_parameter("away", away)
		m.set_shader_parameter("water", water)
		m.set_shader_parameter("high", high + part.above - water)
		m.set_shader_parameter("much", others[i])
		m.set_shader_parameter("haze", (1 - exp(-ahead / 5000)) * 0.75)
		m.set_shader_parameter("sunward", Vector3(_sun.x * compass.y - _sun.z * compass.x, _sun.y, -(_sun.x * compass.x + _sun.z * compass.y)))
		m.set_shader_parameter("dark", _dark)
		for k: String in _light:
			m.set_shader_parameter(k, _light[k])
		if thing.kind == FIRE or thing.kind == BLACK:
			continue
		elif i == 0:
			m.set_shader_parameter("frame", frame)
		elif i == 1:
			m.set_shader_parameter("large", (2.7 if thing.kind == GUN else 1.5) * (0.75 + 0.25 * others[i]) * (0.6 + 0.4 * smoothstep(8.0, 30.0, ahead)))
			m.set_shader_parameter("seed", thing.seed + t * 1.5)
			m.set_shader_parameter("glowing", smoothstep(12.0, 50.0, ahead))  # many of them close by would hide everything
		else:
			m.set_shader_parameter("frame", clampf((t - 0.03) / 0.05, 0, 15))
