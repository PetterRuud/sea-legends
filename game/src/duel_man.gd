class_name DuelMan
extends Node2D
## One of the two of a sword fight, see new_duel.gd: one picture, or a place between two of them. Then the limbs of both are turned to the place between
## (game/shaders/duel_man.gdshader), and the blade is drawn anew. Lies where the original's picture lies, with 2x2.4 for each of its pixels.

const LINES := 1.2  # a pixel of the original is so much higher than wide
## The joints of a picture, in the order of men.json: x and y for each.
enum { HEAD, NECK, HIP, SHOULDER_1, ELBOW_1, HAND_1, POINT, SHOULDER_2, ELBOW_2, HAND_2, FINGERS_2, KNEE_1, FOOT_1, KNEE_2, FOOT_2 }
## From which joint each of them turns, from the hip outwards.
const TURNS := [[NECK, HIP], [HEAD, NECK], [SHOULDER_1, NECK], [ELBOW_1, SHOULDER_1], [HAND_1, ELBOW_1], [POINT, HAND_1], [SHOULDER_2, NECK], [ELBOW_2, SHOULDER_2],
	[HAND_2, ELBOW_2], [FINGERS_2, HAND_2], [KNEE_1, HIP], [FOOT_1, KNEE_1], [KNEE_2, HIP], [FOOT_2, KNEE_2]]
## What is bent along: two joints and how thick it is. Then come the two arms with the sword and the blade, where it belongs to the painting, see _bones.
const BONES := [[NECK, HIP, 13.0], [NECK, HEAD, 15.0], [SHOULDER_1, ELBOW_1, 7.0], [SHOULDER_2, ELBOW_2, 7.0], [ELBOW_2, HAND_2, 6.0], [HAND_2, FINGERS_2, 5.0],
	[HIP, KNEE_1, 11.0], [KNEE_1, FOOT_1, 9.0], [HIP, KNEE_2, 11.0], [KNEE_2, FOOT_2, 9.0], [SHOULDER_1, SHOULDER_2, 11.0]]
const ARM := 6.0
const BLADE := 5.0
const HAND := 7.0  # how long the one with the sword is
const PART := Rect2(-40, -30, 380, 200)  # of the grid, in pixels of the original
const GRID := 4.0

static var _mesh: ArrayMesh

var _figure := MeshInstance2D.new()
var _blade := Node2D.new()
var _line := PackedVector2Array()  # of the blade: hilt and point
var _shown: Array[DuelMen.Picture] = [null, null]  # the nearer one, the other
var _painted: Array[bool] = [false, false]


func _init() -> void:
	if _mesh == null:
		_mesh = _grid()
	_blade.material = _made("duel_blade")
	_blade.draw.connect(_draw_blade)
	add_child(_blade)
	_figure.mesh = _mesh
	_figure.material = _made("duel_man")
	add_child(_figure)


static func _made(shader: String) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/%s.gdshader" % shader)
	return made


static func _grid() -> ArrayMesh:
	var columns := int(PART.size.x / GRID)
	var rows := int(PART.size.y / GRID)
	var points := PackedVector2Array()
	var triangles := PackedInt32Array()
	for y in rows + 1:
		for x in columns + 1:
			points.append(PART.position + Vector2(x, y) * GRID)
			if x < columns and y < rows:
				var i := y * (columns + 1) + x
				triangles.append_array([i, i + 1, i + columns + 1, i + 1, i + columns + 2, i + columns + 1])
	var parts := []
	parts.resize(Mesh.ARRAY_MAX)
	parts[Mesh.ARRAY_VERTEX] = points
	parts[Mesh.ARRAY_INDEX] = triangles
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, parts)
	return made


func _give(name_of: String, value: Variant) -> void:
	(_figure.material as ShaderMaterial).set_shader_parameter(name_of, value)


func set_colours(colours: Texture2D) -> void:
	_give("colours", colours)


## sun: the way to it (right, down, to us); its light and that of the sky, and that on faces and the blade.
func set_light(sun: Vector3, sun_light: Color, sky_light: Color, around: Color) -> void:
	_give("sun", sun)
	_give("sun_light", Vector3(sun_light.r, sun_light.g, sun_light.b))
	_give("sky_light", Vector3(sky_light.r, sky_light.g, sky_light.b))
	_give("around", Vector3(around.r, around.g, around.b))
	(_blade.material as ShaderMaterial).set_shader_parameter("around", Vector3(around.r, around.g, around.b))


## The picture `a` at t = 0, `b` at 1. Where they stand is told in pixels of the original (left and right only). smooth: whether there is something between: the nearer one is
## bent towards the other.
func show_between(a: DuelMen.Picture, b: DuelMen.Picture, t: float, a_x: float, b_x: float, smooth: bool) -> void:
	var one := a if t < 0.5 else b
	var bent := smooth and t > 0 and t < 1
	# The blade is in front of the man or behind him.
	move_child(_blade, 1 if one.over else 0)
	_figure.position.x = 2 * (a_x if bent or t < 0.5 else b_x)
	_blade.position = _figure.position
	_give("bent", bent)
	_take(0, one)
	if bent:
		_take(1, b if t < 0.5 else a)
		_bend(a, b, t, b_x - a_x)
	else:
		_line = one.blade if one.is_painted() else PackedVector2Array()
	_blade.queue_redraw()


func _take(which: int, one: DuelMen.Picture) -> void:
	if _shown[which] == one and _painted[which] == one.is_painted():
		return
	_shown[which] = one
	_painted[which] = one.is_painted()
	if which == 0:
		_give("painted", one.is_painted())
	if one.is_painted():
		_give("colour_%d" % (which + 1), one.colour)
		_give("form_%d" % (which + 1), one.form)
		_give("part_%d" % (which + 1), Vector4(one.part.position.x, one.part.position.y, one.part.size.x, one.part.size.y))
	else:
		_give("old", one.old)
		_give("old_size", Vector2(one.size))


func _bend(a: DuelMen.Picture, b: DuelMen.Picture, t: float, moved: float) -> void:
	var tall := Vector2(1, LINES)
	var first := PackedVector2Array()
	var second := PackedVector2Array()
	var there := PackedVector2Array()  # the second one as seen from the first
	for i in 15:
		first.append(Vector2(a.joints[2 * i], a.joints[2 * i + 1]) * tall)
		second.append(Vector2(b.joints[2 * i], b.joints[2 * i + 1]) * tall)
		there.append(second[i] + Vector2(moved, 0))
	var now := between(first, there, t)
	var own := a.blade.is_empty() and b.blade.is_empty()
	for i in 2:
		var bones := _bones(now, first if (i == 0) == (t < 0.5) else second, own)
		_give("now_%d" % (i + 1), bones[0])
		_give("there_%d" % (i + 1), bones[1])
	var thick := PackedFloat32Array(BONES.map(func(bone: Array) -> float: return bone[2]))
	thick.append_array([ARM, BLADE if own else ARM])
	_give("thick", thick)
	# The blade as it is seen from the hand.
	_line = PackedVector2Array()
	if a.blade and b.blade:
		for i in 2:
			var u := a.blade[i] * tall - first[HAND_1]
			var v := b.blade[i] * tall - second[HAND_1]
			_line.append((now[HAND_1] + Vector2.from_angle(lerp_angle(u.angle(), v.angle(), t)) * lerpf(u.length(), v.length(), t)) / tall)
	else:
		for place in (a if t < 0.5 else b).blade:
			_line.append((place * tall - (first if t < 0.5 else second)[HAND_1] + now[HAND_1]) / tall)


## Both ends of all bones, now and in a picture. The hands are neither turned at the wrist nor longer or shorter than in the picture. own: the blade belongs to the painting.
static func _bones(now: PackedVector2Array, there: PackedVector2Array, own: bool) -> Array[PackedVector4Array]:
	now = now.duplicate()
	now[FINGERS_2] = now[HAND_2] + (there[FINGERS_2] - there[HAND_2]).rotated((now[HAND_2] - now[ELBOW_2]).angle() - (there[HAND_2] - there[ELBOW_2]).angle())
	var out: Array[PackedVector4Array] = [PackedVector4Array(), PackedVector4Array()]
	var hand := minf(HAND, 0.5 * minf(now[ELBOW_1].distance_to(now[HAND_1]), there[ELBOW_1].distance_to(there[HAND_1])))
	for i in 2:
		var from := now if i == 0 else there
		for bone: Array in BONES:
			out[i].append(_bone(from[bone[0]], from[bone[1]]))
		if own:
			out[i].append(_bone(from[ELBOW_1], from[HAND_1]))
			out[i].append(_bone(from[HAND_1], from[POINT]))
		else:
			var wrist := from[HAND_1].move_toward(from[ELBOW_1], hand)
			out[i].append(_bone(from[ELBOW_1], wrist))
			out[i].append(_bone(wrist, from[HAND_1]))
	return out


static func _bone(from: Vector2, to: Vector2) -> Vector4:
	return Vector4(from.x, from.y, to.x, to.y)


## Joints between two sets of them: each bone turns and gets longer or shorter evenly.
static func between(a: PackedVector2Array, b: PackedVector2Array, t: float) -> PackedVector2Array:
	var out := a.duplicate()
	out[HIP] = a[HIP].lerp(b[HIP], t)
	for turn: Array in TURNS:
		var u := a[turn[0]] - a[turn[1]]
		var v := b[turn[0]] - b[turn[1]]
		out[turn[0]] = out[turn[1]] + Vector2.from_angle(lerp_angle(u.angle(), v.angle(), t)) * lerpf(u.length(), v.length(), t)
	return out


func _draw_blade() -> void:
	if _line.size() < 2:
		return
	var tall := Vector2(2, 2 * LINES)
	var hilt := _line[0] * tall
	var point := _line[1] * tall
	var along := (point - hilt).normalized()
	var side := Vector2(-along.y, along.x) * 4  # 2 pixels of the original
	_blade.draw_primitive([hilt - side, point - side, point + side, hilt + side], [Color.WHITE, Color.WHITE, Color.WHITE, Color.WHITE], [Vector2(0, -2), Vector2(1, -2), Vector2(1, 2), Vector2(0, 2)])
