class_name NewSky
extends Control
## With "New graphics", the sky and the sea of battles and voyages, with the hour and the weather of the game. The library leaves the original's out of
## the picture and says how it looked at them (Sea in native/wide.h). Lies over the picture, under the new deck; 2x2.4 is one pixel of the original.

const ART := 16  # for set_deck_art
const WEATHERS: Array[String] = ["few", "some", "some", "many", "storm"]
## Where the clouds are lit from in the pictures, see SUNS in art/sky.py: the hour at which the sun is there. The last one is the moon.
const SUN_HOURS: Array[float] = [6, 7, 9, 13, 17, 19, 20]
const MOON := 7
## Compass and height of the sun by the hour. The original calls 5 to 7 dawn, 19 to 21 dusk and 22 to 4 night.
const SUN_PATH: Array[Vector3] = [Vector3(5, 85, -7), Vector3(6, 90, 2.5), Vector3(7, 98, 13), Vector3(9, 112, 38), Vector3(13, 180, 72), Vector3(17, 248, 38), Vector3(19, 262, 13), Vector3(20, 270, 2.5), Vector3(21, 275, -7)]
const MOON_AT := Vector2(145, 24)
## Real seconds for which an hour of a voyage is shown: the clock of the original runs through a day in three.
const VOYAGE_HOUR := 0.7
## In a battle the clock of the original stands still. Here the light moves on a little: an hour in so many seconds, but never into another part of the day.
const BATTLE_HOUR := 300.0
const CLOUDS := "res://data/sky/%s_%s.webp"
const PARTS: Array[String] = ["shape", "sun_0", "sun_1", "sun_2"]  # of the clouds
const SEA_ACROSS := 1 / 700.0  # pixels of the screen in one of the sea, for each line it has; from line to line the sea is as fine as the screen
const SEA_ROWS := Vector2i(200, 12)  # of its grid; and those far away, which are drawn as fine as the screen
const LAND_PLACE := 32.4  # metres in a place of the original's map of the land, as in native/land.h

const COLOURS: Array[String] = ["top", "low", "cloud_sun", "cloud_sky", "glow", "disc", "deep", "mid", "shallow", "glint", "far_colour", "foam_colour", "deck"]
const NUMBERS: Array[String] = ["gradient", "cloud_haze", "slope_from", "slope_range", "shining", "gloss", "stars"]
const DAY := {
	top = Color8(38, 98, 178), low = Color8(170, 204, 226), cloud_sun = Color8(246, 232, 214), cloud_sky = Color8(112, 128, 150), glow = Color(0, 0, 0), disc = Color(1, 0.98, 0.9),
	deep = Color8(10, 44, 78), mid = Color8(30, 92, 140), shallow = Color8(70, 160, 170), glint = Color8(250, 235, 215), far_colour = Color8(130, 172, 205), foam_colour = Color8(232, 240, 245), deck = Color(1, 1, 1),
	gradient = 3.2, cloud_haze = 42.0, slope_from = 0.55, slope_range = 0.45, shining = 0.55, gloss = 260.0, stars = 0.0,
}
const LOW_SUN := {
	top = Color8(70, 104, 150), low = Color8(238, 180, 124), cloud_sun = Color(1.03, 0.8, 0.51), cloud_sky = Color8(116, 120, 150), glow = Color(0.12, 0.06, 0), disc = Color(1, 0.94, 0.72),
	deep = Color8(20, 40, 62), mid = Color8(52, 88, 110), shallow = Color8(130, 150, 110), glint = Color8(255, 205, 130), far_colour = Color8(180, 150, 130), foam_colour = Color8(245, 225, 200), deck = Color(1, 0.85, 0.68),
	gradient = 3.6, cloud_haze = 30.0, slope_from = 0.2, slope_range = 0.6, shining = 0.9, gloss = 120.0, stars = 0.0,
}
const SUNRISE := {
	top = Color8(56, 70, 122), low = Color8(226, 136, 92), cloud_sun = Color(1.05, 0.56, 0.34), cloud_sky = Color8(92, 84, 120), glow = Color(0.3, 0.14, 0.02), disc = Color(1, 0.82, 0.5),
	deep = Color8(16, 26, 48), mid = Color8(44, 56, 86), shallow = Color8(140, 104, 96), glint = Color8(255, 170, 100), far_colour = Color8(164, 108, 96), foam_colour = Color8(220, 180, 170), deck = Color(0.8, 0.6, 0.52),
	gradient = 3.4, cloud_haze = 30.0, slope_from = 0.1, slope_range = 0.6, shining = 0.9, gloss = 90.0, stars = 0.0,
}
const TWILIGHT := {
	top = Color8(20, 30, 70), low = Color8(136, 88, 100), cloud_sun = Color(0.42, 0.26, 0.32), cloud_sky = Color8(50, 54, 90), glow = Color(0.2, 0.08, 0.02), disc = Color(0, 0, 0),
	deep = Color8(8, 16, 34), mid = Color8(24, 36, 62), shallow = Color8(60, 60, 82), glint = Color8(150, 110, 110), far_colour = Color8(84, 64, 86), foam_colour = Color8(130, 126, 150), deck = Color(0.46, 0.42, 0.5),
	gradient = 3.2, cloud_haze = 30.0, slope_from = 0.1, slope_range = 0.7, shining = 0.2, gloss = 60.0, stars = 0.5,
}
const NIGHT := {
	top = Color8(7, 13, 34), low = Color8(30, 48, 80), cloud_sun = Color(0.4, 0.48, 0.6), cloud_sky = Color8(22, 30, 52), glow = Color(0.02, 0.03, 0.05), disc = Color(0.93, 0.95, 0.9),
	deep = Color8(4, 11, 24), mid = Color8(13, 30, 52), shallow = Color8(34, 66, 92), glint = Color8(190, 210, 235), far_colour = Color8(25, 41, 68), foam_colour = Color8(110, 130, 160), deck = Color(0.3, 0.37, 0.52),
	gradient = 3.0, cloud_haze = 36.0, slope_from = 0.3, slope_range = 0.7, shining = 0.7, gloss = 140.0, stars = 1.0,
}
const STORM := {
	top = Color8(60, 70, 84), low = Color8(112, 122, 130), cloud_sun = Color8(170, 180, 190), cloud_sky = Color8(44, 54, 70), glow = Color(0, 0, 0), disc = Color(0, 0, 0),
	deep = Color8(13, 28, 38), mid = Color8(44, 70, 80), shallow = Color8(92, 124, 122), glint = Color8(200, 210, 215), far_colour = Color8(94, 106, 115), foam_colour = Color8(214, 222, 226), deck = Color(0.66, 0.72, 0.78),
	gradient = 3.2, cloud_haze = 24.0, slope_from = 0.45, slope_range = 0.55, shining = 0.08, gloss = 60.0, stars = 0.0,
}
const LOOKS := [[0.0, NIGHT], [4.3, NIGHT], [5.2, TWILIGHT], [6.0, SUNRISE], [7.0, LOW_SUN], [8.8, DAY], [17.2, DAY], [19.0, LOW_SUN], [20.0, SUNRISE], [21.0, TWILIGHT], [21.9, NIGHT], [24.0, NIGHT]]

signal light_changed(light: Color)  ## on the ships and the deck

var hour := 12.0  # as it is shown
var light := Color.WHITE  # on the new deck
# For the new ships, see there:
var look := {}  # the colours of this hour
var sun := Vector3.UP  # or the moon: the way to it, with the north as z
var flash := 0.0
var width := 320
var step := PackedInt32Array()  # the numbers of the sea in the newest step of the game, see picture_sea in native/godot.cpp
var numbers := PackedFloat32Array()  # the same as it is shown now, between two steps
var highest := 255  # the highest of the heights in all steps between which something can be shown
var _highest := PackedInt32Array()  # in the last steps
var rest: ImageTexture
var all_free := false  # nothing of the original is left in the picture
var land := {land_on = false}  # what the sea and everything on it have to know of the new land
var heights: ImageTexture
var height_scale := 255.0  # as in waves.gdshaderinc
var _heights: Array[ImageTexture] = [null, null]  # of a step, and between two
var _heights_now: Variant = PackedByteArray()  # or of floats
var _ground := Callable()  # how high it is at a place, in metres
var _sky := MeshInstance2D.new()
var _sea := MeshInstance2D.new()
var _sea_far := MeshInstance2D.new()
var _sea_view := SubViewport.new()
var _sea_over := ColorRect.new()
var _materials: Array[ShaderMaterial] = []
var _textures: Dictionary[String, Texture2D] = {}  # of the weather shown
var _weather := ""
var _coming := ""
var _files: Files  # of the weather that comes
var _on := false
var _kind := 0
var _true_hour := 12
var _began := 0.0  # the battle, in seconds
var _sailing := false
var _on_deck := false
var bright := 1.0
var storm := 0.0
var _bolt := 0.0
var _was_lightning := -1
var _random := RandomNumberGenerator.new()


func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	clip_contents = true
	for shader: String in ["sky", "sea", "sea_over"]:
		var made := ShaderMaterial.new()
		made.shader = load("res://shaders/%s.gdshader" % shader)
		_materials.append(made)
	_sky.mesh = _grid(128, 64, 0, 64)
	_sky.material = _materials[0]
	add_child(_sky)
	_sea.mesh = _grid(144, SEA_ROWS.x, SEA_ROWS.y, SEA_ROWS.x)
	_sea.material = _materials[1]
	_sea_far.mesh = _grid(144, SEA_ROWS.x, 0, SEA_ROWS.y + 2)  # on beneath the other
	_sea_far.material = _materials[1]
	add_child(_sea_far)
	_sea_view.transparent_bg = true
	_sea_view.use_hdr_2d = true  # finer steps than the screen has
	_sea_view.disable_3d = true
	_sea_view.size_2d_override_stretch = true
	_sea_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_sea_view.add_child(_sea)
	add_child(_sea_view)
	_sea_over.set_anchors_preset(PRESET_FULL_RECT)
	_sea_over.mouse_filter = MOUSE_FILTER_IGNORE
	_sea_over.material = _materials[2]
	add_child(_sea_over)
	visibility_changed.connect(_fit_sea)
	hide()


func _ready() -> void:
	_materials[2].set_shader_parameter("view", _sea_view.get_texture())


func _fit_sea() -> void:
	_sea_view.render_target_update_mode = SubViewport.UPDATE_WHEN_PARENT_VISIBLE if is_visible_in_tree() else SubViewport.UPDATE_DISABLED
	if not is_visible_in_tree():
		return
	var real := ((get_viewport().get_final_transform() * get_global_transform_with_canvas()).get_scale() * size).round()
	var wanted := Vector2i(ceili(real.x / maxi(roundi(real.y * SEA_ACROSS), 1)), roundi(real.y))
	if wanted.x > 0 and wanted.y > 0 and (wanted != _sea_view.size or _sea_view.size_2d_override.x != 2 * width):
		_sea_view.size = wanted
		_sea_view.size_2d_override = Vector2i(2 * width, 480)
		_sea.set_instance_shader_parameter("across", real.x / wanted.x)


## From far to near, so that a wave hides what is behind it.
static func _grid(columns: int, rows: int, first: int, last: int) -> ArrayMesh:
	var points := PackedVector2Array()
	var at := PackedVector2Array()
	var triangles := PackedInt32Array()
	for y in range(first, last + 1):
		for x in columns + 1:
			at.append(Vector2(float(x) / columns, float(y) / rows))
			points.append(Vector2(at[-1].x * 1152, at[-1].y * 480))  # only for its size; the shader puts them in their place
			if x < columns and y < last:
				var i := (y - first) * (columns + 1) + x
				triangles.append_array([i, i + 1, i + columns + 1, i + 1, i + columns + 2, i + columns + 1])
	var parts := []
	parts.resize(Mesh.ARRAY_MAX)
	parts[Mesh.ARRAY_VERTEX] = points
	parts[Mesh.ARRAY_TEX_UV] = at
	parts[Mesh.ARRAY_INDEX] = triangles
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parts)
	return made


func _set_all(name_of: String, value: Variant) -> void:
	for m in _materials:
		m.set_shader_parameter(name_of, value)


## What `picture_sea` of the library returned with the newest picture. deck: whether the player stands on a ship in a battle.
func show_sea(data: PackedByteArray, deck: bool) -> void:
	if data.is_empty():
		if _on:
			_on = false
			hide()
		return
	var n := data.slice(0, 128).to_int32_array()
	step = n
	numbers = PackedFloat32Array(Array(n))
	width = n[0]
	var kind := n[1]
	var weather := weather_of(data)
	# Only on a voyage does the clock of the game go on. From outside a battle looks the same.
	_on_deck = deck
	if deck or not _on:
		_sailing = false
	elif posmod(n[2] - _true_hour, 24) in [1, 2, 3]:
		_sailing = true
	if not _on or kind != _kind or n[2] != _true_hour and not _sailing:
		_began = Time.get_ticks_msec() / 1000.0
	if not _on:
		hour = n[2]
	_kind = kind
	_true_hour = n[2]
	storm = 1.0 if kind == 1 else 0.0
	bright = n[20] / 256.0
	_take_clouds(weather)
	if n[6] >= 0 and _was_lightning < 0:
		_bolt = 1.0
		_set_all("flash_at", n[6] / 4.0 + _random.randf_range(-0.08, 0.08))
		_materials[0].set_shader_parameter("seed", _random.randf_range(0, 90))
	_was_lightning = n[6]
	var there := data.slice(6528)
	all_free = there.count(0) == there.size()
	_set_all("all_free", all_free)
	var covered := Image.create_from_data(width, 200, false, Image.FORMAT_L8, there)
	if rest and rest.get_width() == width:
		rest.update(covered)
	else:
		rest = ImageTexture.create_from_image(covered)
		_set_all("rest", rest)
		_set_all("picture", Vector2(width, 200))
	_heights_now = data.slice(128, 6528)
	_take_heights(0, Image.create_from_data(80, 80, false, Image.FORMAT_L8, _heights_now))
	var in_order := data.slice(128, 6528)
	in_order.sort()
	_highest.append(in_order[-1])
	_highest = _highest.slice(-6)  # native/motion.h keeps so many
	highest = Array(_highest).max()
	_look()
	if not _on:
		_on = true
		_update()
		show()
	_fit_sea()


## A moment between two steps of the game: what `picture_motion` of the library returned.
func move(now: PackedFloat32Array) -> void:
	numbers = now.slice(0, 32)
	_heights_now = now.slice(32, 6432)
	_take_heights(1, Image.create_from_data(80, 80, false, Image.FORMAT_RF, (_heights_now as PackedFloat32Array).to_byte_array()))
	_look()


func _take_heights(which: int, map: Image) -> void:
	if _heights[which]:
		_heights[which].update(map)
	else:
		_heights[which] = ImageTexture.create_from_image(map)
	if heights != _heights[which]:
		heights = _heights[which]
		_materials[1].set_shader_parameter("heights", heights)
		height_scale = 255.0 if which == 0 else 1.0
		_materials[1].set_shader_parameter("height_scale", height_scale)


## Where the eye is and how it looks.
func _look() -> void:
	var n := numbers
	_set_all("horizon", n[18] / 65536.0)
	_set_all("roll", n[7])
	_materials[0].set_shader_parameter("heading", n[5] / 1000.0)
	var sea := _materials[1]
	# So far below the horizon the sea hides the sky for sure: its highest wave lifts the end of the grid by so much.
	_materials[0].set_shader_parameter("sea_to", 2.35 * (200 - n[18] / 65536.0) * (1 - 40.0 * highest / maxf(n[17], 1)))
	sea.set_shader_parameter("left_end", Vector2(n[9], n[10]) / 65536)
	sea.set_shader_parameter("right_end", Vector2(n[11], n[12]) / 65536)
	sea.set_shader_parameter("eye_at", Vector2(n[13], n[14]) / 65536)
	sea.set_shader_parameter("world", Vector2(n[13], n[14]) / 65536 + Vector2(n[15], n[16]))
	sea.set_shader_parameter("eye", maxf(n[17], 1))
	var above := 1 - 40 * wave(Vector2(n[13], n[14]) / 65536) / NewShips.RISE / maxf(n[17], 1)
	sea.set_shader_parameter("nearer", clampf(0.7 / maxf(above, 0.001), 1, 100))
	sea.set_shader_parameter("focus_lines", n[19])
	sea.set_shader_parameter("rough", clampf(n[4] / 600.0, 0.5, 1.6))
	sea.set_shader_parameter("foam_from", lerpf(0.8, 0.64, clampf((n[4] - 300) / 600.0, 0, 1)))


## What the deck may hide, see NewDeck.
func materials() -> Array[ShaderMaterial]:
	return _materials


## From NewLand; nothing if there is none. view: its picture, once all of it is seen: what it hides need not be drawn.
func set_land(values: Dictionary, ground := Callable(), view: Texture2D = null) -> void:
	land = values if values else {land_on = false}
	_ground = ground
	_set_all("land_solid", view != null)
	if view:
		_set_all("land_view", view)
	for k: String in land:
		_materials[1].set_shader_parameter(k, land[k])


## How high the sea is at a place of the map of its heights, in metres, as in waves.gdshaderinc.
func wave(p: Vector2) -> float:
	var high := NewShips.height(_heights_now, p) * NewShips.RISE
	if land["land_on"]:
		var at: Vector2 = (land["land_eye"] + (p - Vector2(numbers[13], numbers[14]) / 65536) * 0.5) * LAND_PLACE
		if Rect2(0, 0, 800 * LAND_PLACE, 800 * LAND_PLACE).has_point(at):
			high *= smoothstep(0.3, 9.0, -float(_ground.call(at.x, at.y)))
	return high


static func weather_of(data: PackedByteArray) -> String:
	return WEATHERS[4 if data.decode_s32(4) == 1 else clampi(data.decode_s32(12), 0, 3)]


static func clouds_of(weather: String) -> Array:
	return PARTS.map(func(part: String) -> String: return CLOUDS % [weather, part])


## Reads the clouds of a weather that may come.
func expect(weather: String) -> void:
	if weather != _coming and weather != _weather:
		_coming = weather
		_files = Files.new(clouds_of(weather), true)


func has(weather: String) -> bool:
	return weather == _weather or weather == _coming and _files.is_ready()


## The clouds of one weather, read in the background; the first ones at once.
func _take_clouds(weather: String) -> void:
	expect(weather)
	if weather == _weather or _on and not _files.is_ready():
		return
	for part in PARTS:
		_textures[part] = _files.take(CLOUDS % [_coming, part])
	_set_all("clouds", _textures["shape"])
	_weather = _coming
	_coming = ""
	_files = null


func _process(delta: float) -> void:
	if not _on:
		return
	if _sailing:
		# Forward to the hour of the game, but not faster than one can watch.
		hour = fposmod(hour + minf(fposmod(_true_hour - hour, 24.0), delta / VOYAGE_HOUR), 24.0)
	else:
		hour = _true_hour + minf((Time.get_ticks_msec() / 1000.0 - _began) / BATTLE_HOUR, 0.9)
	_bolt = maxf(_bolt - delta * 2.2, 0)
	_update()


func _update() -> void:
	look = colours_at(hour, storm)
	# Between the moon and the sun: first the one fades, then the light comes from another side, then the other comes up.
	var night := hour >= 21.5 or hour < 4.7
	var disc: Color = look["disc"]
	look["disc"] = disc * (1.0 - smoothstep(4.3, 4.7, hour) if hour < 12 else smoothstep(21.5, 21.9, hour)) if night else (Color.BLACK if hour < 5.2 or hour > 21 else disc)
	for part in COLOURS:
		if part != "deck":
			var c: Color = look[part]
			_set_all(part, Vector3(c.r, c.g, c.b))
	for part in NUMBERS:
		_set_all(part, look[part])
	# Which two of the pictures lie around this hour.
	var first := 0
	var second := 0
	var between := 0.0
	if hour < SUN_HOURS[0]:
		first = MOON
		between = smoothstep(4.3, 5.2, hour)
	elif hour > SUN_HOURS[-1]:
		first = MOON
		second = SUN_HOURS.size() - 1
		between = 1.0 - smoothstep(21.0, 21.9, hour)
	else:
		for i in SUN_HOURS.size() - 1:
			if hour >= SUN_HOURS[i]:
				first = i
				second = i + 1
				between = clampf((hour - SUN_HOURS[i]) / (SUN_HOURS[i + 1] - SUN_HOURS[i]), 0, 1)
	for side: Array in [["a", first], ["b", second]]:
		_set_all("sun_light_" + side[0], _textures["sun_%d" % (side[1] / 3)])
		_set_all("channel_" + side[0], Vector3(1 if side[1] % 3 == 0 else 0, 1 if side[1] % 3 == 1 else 0, 1 if side[1] % 3 == 2 else 0))
	_set_all("between", between)
	var moon := _way(MOON_AT.x, MOON_AT.y)
	sun = moon if night else moon.slerp(_sun_at(hour), smoothstep(4.7, 5.2, hour) * (1.0 - smoothstep(21.0, 21.5, hour)))
	_set_all("sun", sun)
	_materials[0].set_shader_parameter("moon", 1.0 if night else 0.0)
	# Lightning flickers.
	flash = _bolt * _bolt * (0.65 + 0.35 * sin(_bolt * 40.0))
	_set_all("flash", flash)
	_materials[0].set_shader_parameter("bolt", flash)
	_set_all("bright", bright)
	var now: Color = look["deck"]
	now = (now + Color(0.5, 0.52, 0.6) * flash * 0.6) * bright
	light = Color(now.r, now.g, now.b)
	light_changed.emit(light)


func is_sailing() -> bool:
	return _sailing


## On a voyage, or in a battle seen from outside.
func is_outside() -> bool:
	return _on and not _on_deck


## How bright the lanterns of the ships burn: from dusk till dawn.
func lamp_light() -> float:
	return (1 - smoothstep(5.6, 6.0, hour) if hour < 12 else smoothstep(19.6, 20.0, hour)) * bright


## What the colours of the original's ships have to be multiplied with to fit in. They get darker by themselves while the picture fades.
func ship_light() -> Color:
	var b := maxf(bright, 0.05)
	var c := Color(light.r / b, light.g / b, light.b / b)
	return c.lerp(Color.WHITE, 0.5) if _sailing else c  # the chart has to stay clear


static func _way(compass: float, height: float) -> Vector3:
	var a := deg_to_rad(compass)
	var h := deg_to_rad(height)
	return Vector3(sin(a) * cos(h), sin(h), cos(a) * cos(h))


static func _sun_at(at: float) -> Vector3:
	for i in SUN_PATH.size() - 1:
		if at <= SUN_PATH[i + 1].x or i == SUN_PATH.size() - 2:
			var t := clampf((at - SUN_PATH[i].x) / (SUN_PATH[i + 1].x - SUN_PATH[i].x), 0, 1)
			return _way(SUN_PATH[i].y, SUN_PATH[i].z).slerp(_way(SUN_PATH[i + 1].y, SUN_PATH[i + 1].z), t)
	return Vector3.UP


static func colours_at(at: float, storm: float) -> Dictionary:
	var i := 0
	while i < LOOKS.size() - 2 and at >= LOOKS[i + 1][0]:
		i += 1
	var t := smoothstep(LOOKS[i][0], LOOKS[i + 1][0], at)
	var now := _mix(LOOKS[i][1], LOOKS[i + 1][1], t)
	if storm > 0:
		# Under the clouds of a storm there is only how bright it is, and a little of the colour.
		var worse := STORM.duplicate()
		var dim: Color = now["deck"]
		dim = Color(0.12, 0.12, 0.13) + dim.lerp(Color.WHITE * dim.get_luminance(), 0.7) * 0.88
		for part in COLOURS:
			var c: Color = worse[part]
			worse[part] = Color(c.r * dim.r, c.g * dim.g, c.b * dim.b)
		now = _mix(now, worse, storm)
	return now


static func _mix(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	var r := {}
	for part in COLOURS:
		r[part] = (a[part] as Color).lerp(b[part], t)
	for part in NUMBERS:
		r[part] = lerpf(a[part], b[part], t)
	return r
