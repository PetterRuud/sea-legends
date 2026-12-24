class_name BookSea
extends Node
## The small films on the second and the last page of the book: our own ships, sea, sky, land and smoke, as in the game's battles. Everything that happens is told by the lists below.

const M := NewShips.METRES
const WIDTH := 304  # of the picture, in pixels of the original; 200 are its height
const EYE := 10.0  # metres; the sea is about 3 high
const MOMENTS := 101  # of the sea, ten in a second
const HOLDS := 16  # pictures of the screen for which one that stands still is drawn: clouds and models may still be coming
const LAND := 101  # which of the original's maps of the land
## Ships: kind, country, damage 0-4, hull, how far to the right and ahead in metres, bow in degrees (0 is away from us), metres in a second.
## Effects as in new_smoke.gd: kind, when, frame, to the right, ahead, up.
const BATTLES := [
	{seconds = 1.35, hour = 11.0, weather = 1, turn = [0.0, 3.0], ships = [
		[6, 2, 0, 200, 18.0, 92.0, 96.0, 5.0], [8, 2, 0, 200, 62.0, 78.0, 100.0, 5.0], [6, 2, 0, 200, -38.0, 230.0, 80.0, 5.0], [8, 2, 0, 200, -78.0, 280.0, 84.0, 5.0]],
		effects = [[0, 0.3, 0, -30, 224, 5], [0, 0.42, 0, -36, 224, 5], [0, 0.55, 0, -44, 224, 5], [0, 0.5, 0, 26, 86, 4.5], [0, 0.62, 0, 20, 86, 4.5], [0, 0.74, 0, 14, 86, 4.5], [0, 0.86, 0, 8, 86, 4.5]]},
	{seconds = 2.4, hour = 16.8, weather = 3, turn = [2.0, -2.0], ships = [
		[6, 2, 1, 160, -14.0, 62.0, 28.0, 4.0], [3, 3, 1, 170, 26.0, 96.0, 82.0, 5.0], [9, 3, 0, 200, -70.0, 190.0, 110.0, 5.0], [8, 2, 0, 200, -46.0, 270.0, 60.0, 5.0]],
		effects = [[0, 0.5, 0, 36, 90, 5], [0, 0.62, 0, 31, 90, 5], [0, 0.72, 0, 26, 90, 5], [0, 0.84, 0, 21, 90, 5], [4, 1.0, 0, -9, 60, 5], [4, 1.15, 0, -13, 58, 4], [3, 1.1, 0, 0, 52, 0],
			[3, 1.3, 0, 5, 47, 0], [0, 1.5, 0, -3, 64, 5], [0, 1.62, 0, -5, 60, 5], [0, 1.75, 0, -7, 56, 5]]},
	{seconds = 1.45, hour = 15.0, weather = 4, eye = 13.0, turn = [0.0, 2.0], ships = [
		[6, 2, 0, 200, 21.0, 52.0, 12.0, 4.0], [3, 3, 3, 120, -24.0, 74.0, 60.0, 3.0], [8, 2, 0, 200, -52.0, 190.0, 95.0, 4.0]],
		effects = [[0, 0.05, 0, 13, 58, 5], [0, 0.18, 0, 14, 53, 5], [0, 0.3, 0, 15, 48, 5], [4, 0.35, 0, -20, 72, 6], [4, 0.5, 0, -26, 71, 5], [3, 0.4, 0, -6, 50, 0], [3, 0.55, 0, 2, 40, 0],
			[3, 0.7, 0, -12, 44, 0], [7, 0.75, 0, -24, 73, 5]]},
	{seconds = 1.3, hour = 11.0, weather = 0, turn = [0.0, 1.5], ships = [[3, 3, 4, 98, -2.0, 60.0, 82.0, 0.5], [6, 2, 0, 200, 40.0, 130.0, 95.0, 5.0]],
		effects = [[5, -9.0, 88, -1, 58, 5], [5, -7.0, 80, 8, 58, 5], [6, -6.0, 0, 0, 58, 22], [6, -3.0, 0, 3, 58, 22]]},
	{seconds = 60.0, hour = 17.6, weather = 1, turn = [-1.0, 159.0], ships = [
		[6, 2, 0, 200, 44.0, 150.0, 118.0, 6.0], [8, 2, 0, 200, -10.0, 190.0, 112.0, 6.0], [6, 2, 0, 200, -62.0, 240.0, 112.0, 6.0], [2, 2, 0, 200, 60.0, 330.0, 112.0, 6.0],
		[6, 2, 0, 200, 0.0, 420.0, 110.0, 6.0], [8, 2, 0, 200, -90.0, 430.0, 110.0, 6.0]], effects = []},
]
## A frigate leaves the harbour. land: the place of the eye on the map, where it looks, and its height.
const LEAVING := [
	{seconds = 9.0, hour = 9.4, weather = 1, land = [600.0, 679.0, 118.0, 10.0], turn = [0.0, 1.0, 8.0, 38.0, 62.0], ships = [[8, 2, 0, 200, -13.0, 47.0, 98.0, 2.2]], effects = []},
]
## A film, a time in it, and how many of its ships: little by little.
const TRIALS := [
	[BATTLES[0], 0.0, 0], [BATTLES[0], 0.0, 1], [BATTLES[0], 0.0, 2], [BATTLES[0], 0.0, 3], [BATTLES[0], 0.0, 4], [BATTLES[1], 0.6, 1], [BATTLES[1], 1.12, 2], [BATTLES[1], 1.6, 3], [BATTLES[2], 0.4, 1],
	[BATTLES[2], 0.8, 2], [BATTLES[3], 0.1, 1], [BATTLES[4], 0.1, 2], [BATTLES[4], 0.1, 4], [LEAVING[0], 0.0, 1],
]
## The waves of the sea: how often each fits into the map of the heights, across and down, and how high it is.
const WAVES: Array[Vector3] = [Vector3(2, 1, 1.5), Vector3(3, -2, 1.2), Vector3(5, 3, 0.9), Vector3(-4, 6, 0.8), Vector3(7, 2, 0.6), Vector3(6, -7, 0.5)]
const SEA_LEVEL := 5.5  # in steps of the map of the heights
const FINE := 16.0  # the heights are kept as so many parts of a step


## The ships of these films: what the library says about the game's is not listened to.
class Ships extends NewShips:
	func show_own(data: PackedByteArray, effects: PackedByteArray, sky: NewSky, began: Dictionary, now: float) -> void:
		show_ships(data, effects, sky)
		for id: int in _smoke.things:  # between two steps of the game too
			if began.has(id):
				_smoke.things[id].when = _smoke._clock - fmod(now - began[id], NewSmoke.STEP)
		_smoke.move(0)


var _view := SubViewport.new()
var _sky := NewSky.new()
var _ships := Ships.new()
var _land: NewLand
var _library: Object  # one of its own, for the ground
var _heights: Array[PackedByteArray] = []
var _task := -1
var _shots: Array = []
var _shot := -1
var _held := 0
var _leaves := false
var _tried := 0  # what has been drawn before anybody sees it: the first time everything takes longer
var _wanted := false


func _init() -> void:
	_view.size_2d_override = Vector2i(WIDTH * 2, 480)
	_view.size_2d_override_stretch = true
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_view.disable_3d = true  # those who need it have views of their own
	add_child(_view)
	_library = ClassDB.instantiate("OriginalGame")
	_land = NewLand.new(_library)
	_view.add_child(_sky)
	_view.add_child(_land)
	_view.add_child(_ships)
	_sky.set_process(false)
	# Read in the background long before the page.
	for weather in NewSky.WEATHERS:
		for part: String in ["shape", "sun_0", "sun_1", "sun_2"]:
			ResourceLoader.load_threaded_request("res://data/sky/%s_%s.webp" % [weather, part])
	_task = WorkerThreadPool.add_task(_make_waves)


func _exit_tree() -> void:
	if _task >= 0:
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _library:
		_library.free()
		_library = null


## Goes away as soon as nothing is being made for it any more, so that nobody has to wait.
func leave() -> void:
	_leaves = true
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED


func _process(_delta: float) -> void:
	if _task >= 0 and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	if _leaves:
		if _task < 0 and _land._task < 0:
			queue_free()
	elif not _wanted and _tried < TRIALS.size() and Engine.get_process_frames() % 3 == 0 and _is_ready():
		var trial: Array = TRIALS[_tried]
		_tried += 1
		_sky._on = _tried > 1
		_show(trial[0], trial[1], trial[2])
		_view.render_target_update_mode = SubViewport.UPDATE_ONCE


## Whether the heights and the files are there.
func _is_ready() -> bool:
	if _heights.is_empty():
		return false
	for weather in NewSky.WEATHERS:
		for part: String in ["shape", "sun_0", "sun_1", "sun_2"]:
			if ResourceLoader.load_threaded_get_status("res://data/sky/%s_%s.webp" % [weather, part]) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				return false
	return _ships._coming.is_empty()


func picture() -> Texture2D:
	return _view.get_texture()


func set_size(pixels: Vector2i) -> void:
	if pixels != _view.size and pixels.x > 0 and pixels.y > 0:
		_view.size = pixels
		_held = 0


## Plane waves, which go on beyond the edges of the map; they repeat after all the moments.
func _make_waves() -> void:
	var made: Array[PackedByteArray] = []
	var row := PackedFloat32Array()
	row.resize(80)
	for moment in MOMENTS:
		var sum := PackedFloat32Array()
		sum.resize(6400)
		sum.fill(SEA_LEVEL)
		for i in WAVES.size():
			var wave := WAVES[i]
			var length := 1296.0 / Vector2(wave.x, wave.y).length()  # metres
			var rounds := roundf(sqrt(9.8 * TAU / length) * 10 / TAU)
			for k in 80:
				row[k] = sin((k + 7.3 * i) / 80.0 * TAU - rounds * moment / (MOMENTS - 1.0) * TAU) * wave.z
			var across := int(wave.x)
			var down := int(wave.y)
			for y in 80:
				for x in 80:
					sum[y * 80 + x] += row[posmod(across * x + down * y, 80)]
		var bytes := PackedByteArray()
		bytes.resize(6400)
		for k in 6400:
			bytes[k] = int(sum[k] * FINE + 0.5)
		made.append(bytes)
	_heights = made


## The page of the battles, or the last one, so many seconds after it came to life; moving: whether it does. Returns whether there will be something new in the next picture of the screen.
func show_time(last: bool, seconds: float, moving: bool) -> bool:
	if _heights.is_empty() or _leaves:
		return true
	_wanted = true
	var shots := LEAVING if last else BATTLES
	if shots != _shots:
		_shots = shots
		_shot = -1
		_held = 0
	if not moving and _held >= HOLDS and _land._task < 0:
		_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		return false
	_held = 0 if moving else _held + 1
	var now := maxf(seconds, 0)
	var which := 0
	while which < shots.size() - 1 and now >= shots[which].seconds:
		now -= shots[which].seconds
		which += 1
	var shot: Dictionary = shots[which]
	if which != _shot:
		_shot = which
		_ships.forget()
		_sky._on = false  # another weather at once, not when it has been read
		_sky._coming = ""
	_show(shot, now)
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	return true


func _show(shot: Dictionary, now: float, most := 99) -> void:
	var data := PackedByteArray()
	data.resize(6528 + WIDTH * 200)  # nothing of the original lies over it
	var storm: bool = shot.weather == 4
	var moment := fmod(now * 10, MOMENTS - 1)
	var before := _heights[int(moment)]
	var after := _heights[int(moment) + 1]
	var part := fmod(moment, 1)
	var rise := 1.6 if storm else 1.0
	for i in 6400:
		data[128 + i] = maxi(int((lerpf(before[i], after[i], part) / FINE - SEA_LEVEL) * rise + SEA_LEVEL + 0.5), 0)
	var turns: Array = shot.turn
	var way: float = now / shot.seconds * (turns.size() - 1)
	var step := mini(int(way), turns.size() - 2)
	var turned: float = lerpf(turns[step], turns[step + 1], smoothstep(0, 1, way - step) if turns.size() > 2 else way - step)
	var place: Array = shot.get("land", [])
	var compass := fposmod(turned + (place[2] if place else 40.0), 360.0)
	var ahead := Vector2(sin(deg_to_rad(compass)), -cos(deg_to_rad(compass)))
	var side := Vector2(-ahead.y, ahead.x) * WIDTH / 320.0
	var eye := roundi((place[3] if place else shot.get("eye", EYE)) / (1.8 * M))
	var left := (ahead - side) * 78.0 / 2048 * 65536
	var right := (ahead + side) * 78.0 / 2048 * 65536
	# As NewSky.show_sea wants it, see picture_sea in native/godot.cpp.
	var numbers: Array[int] = [WIDTH, int(storm), int(shot.hour), mini(shot.weather, 3), 800 if storm else 470, int(compass / 360 * 1000), -1, 0, 0, int(left.x), int(left.y), int(right.x), int(right.y),
		2670304, 2636544, int(place[0]) - 40 if place else 560, int(place[1]) - 40 if place else 642, eye, 102 << 16, 240, 256, 256, -399]
	for i in numbers.size():
		data.encode_s32(4 * i, numbers[i])
	_sky.show_sea(data, true)
	_sky.hour = shot.hour
	_sky._update()

	var c := cos(deg_to_rad(turned))
	var s := sin(deg_to_rad(turned))
	var seen := func(x: float, y: float) -> Vector2i: return Vector2i(Vector2(x * c - y * s, x * s + y * c) / 2 / M)
	var fleet := []
	for i in mini(shot.ships.size(), most):
		var v: Array = shot.ships[i]
		var bow := deg_to_rad(v[6])
		var at: Vector2i = seen.call(v[4] + sin(bow) * v[7] * now, v[5] + cos(bow) * v[7] * now)
		bow -= deg_to_rad(turned)
		if at.y > 2:
			fleet.append([at.y, PackedInt32Array([100 * BATTLES.find(shot) + i, v[0], v[1], v[2], 5, v[3], at.x, at.y, 0]).to_byte_array() + PackedFloat32Array([sin(bow), cos(bow)]).to_byte_array()])
	fleet.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var ships := PackedByteArray()
	for one: Array in fleet:
		ships.append_array(one[1])
	var effects := PackedByteArray()
	var began := {}
	for i: int in shot.effects.size():
		var v: Array = shot.effects[i]
		if now < v[1]:
			continue
		var at: Vector2i = seen.call(v[3], v[4])
		var id := 5000 + 100 * BATTLES.find(shot) + i
		began[id] = v[1]
		effects.append_array(PackedInt32Array([id, v[0], int((now - v[1]) / NewSmoke.STEP) + 1, v[2], at.x, at.y, int(v[5] / (1.8 * M)) - eye, 6000, 0, 0, 0]).to_byte_array())
	_land.show_land(PackedInt32Array([LAND]).to_byte_array() if place else PackedByteArray(), _sky, _ships.farthest(ships, effects))
	_ships.show_own(ships, effects, _sky, began, now)
