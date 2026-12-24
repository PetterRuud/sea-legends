class_name BookModel
extends SubViewport
## The book itself, in three dimensions: it comes flying, opens, and at the end of a film it is closed and flies away. The covers are made by art/book.py.
## A page is 2 high. The camera looks along -z, and what lies at z = 0 has the same size as the flat pages of new_book.gd, so that one can take the place of the other.

const WIDE := 477.0 / 360.0  # a page
const THICK := 0.4
const BOARD := 0.035
const SPINE := (476.0 - 480.0) / 360.0  # where the back of the open book is
const FIELD := 26.0  # degrees
const DISTANCE := 4.3315  # from the camera to z = 0: 1 / tan(13 degrees)
## How the book comes: picture (from 0), how far it is turned in degrees, how much smaller it looks.
const COMES: Array[Vector3] = [
	Vector3(0, 640, 11.5), Vector3(2, 600, 10.5), Vector3(5, 540, 8.8), Vector3(8, 450, 7.7), Vector3(11, 370, 6.8), Vector3(14, 325, 6.0), Vector3(17, 270, 5.3), Vector3(20, 215, 4.6),
	Vector3(22, 185, 4.15), Vector3(24, 160, 3.6), Vector3(26, 130, 3.0), Vector3(28, 90, 2.45), Vector3(30, 50, 1.9), Vector3(32, 18, 1.4), Vector3(34, 0, 1.0),
]
const OPENS := Vector2(35, 45)
## How it goes, from the picture in which it lies closed: so much smaller it looks.
const GOES: Array[Vector2] = [Vector2(0, 1), Vector2(1, 1.16), Vector2(2, 1.38), Vector2(3, 1.61), Vector2(5, 2.15), Vector2(7, 2.84), Vector2(9, 3.9), Vector2(11, 5.7), Vector2(13, 8.4), Vector2(15, 13), Vector2(17, 24), Vector2(19, 60)]
const CLOSES := Vector2(14, 22)  # pictures after the last page
const LEAVES := 23.0

var _is_end := false
var _book := Node3D.new()  # its middle
var _body := Node3D.new()  # from there; the pages lie between z = -THICK and 0, and their back is at x = 0
var _spine: MeshInstance3D
var _boards: Array[Node3D] = []  # front and back
var _key := DirectionalLight3D.new()
var _side := DirectionalLight3D.new()
var _surroundings := Environment.new()


func _init(is_end: bool) -> void:
	_is_end = is_end
	own_world_3d = true
	msaa_3d = Viewport.MSAA_4X
	screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	anisotropic_filtering_level = Viewport.ANISOTROPY_8X
	positional_shadow_atlas_size = 0
	render_target_update_mode = SubViewport.UPDATE_DISABLED
	var camera := Camera3D.new()
	camera.fov = FIELD
	camera.position.z = DISTANCE
	camera.near = 0.5
	camera.far = 400
	add_child(camera)
	var sky := Sky.new()
	var look := ShaderMaterial.new()
	look.shader = load("res://shaders/book_room.gdshader")
	sky.sky_material = look
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	_surroundings.background_mode = Environment.BG_COLOR
	_surroundings.background_color = Color.BLACK
	_surroundings.sky = sky
	_surroundings.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	_surroundings.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	var world := WorldEnvironment.new()
	world.environment = _surroundings
	add_child(world)
	_key.light_color = Color(1, 0.93, 0.82)
	_key.shadow_enabled = true
	_key.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	_key.directional_shadow_max_distance = 12
	_key.shadow_blur = 1.5
	_key.look_at_from_position(Vector3(-1.5, 1.7, 3), Vector3.ZERO)
	add_child(_key)
	_side.light_color = Color(0.5, 0.7, 1)
	_side.look_at_from_position(Vector3(3, 0.4, 1.2), Vector3.ZERO)
	add_child(_side)
	add_child(_book)
	_book.add_child(_body)
	_body.position = Vector3(-WIDE / 2, 0, THICK / 2)
	_make()


func _cover(picture: String) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/book_cover.gdshader")
	made.set_shader_parameter("colour", load("res://data/book/%s.webp" % picture))
	made.set_shader_parameter("ways", load("res://data/book/%s_way.webp" % picture))
	return made


func _make() -> void:
	var leather := StandardMaterial3D.new()
	leather.albedo_color = Color(0.13, 0.035, 0.022)
	leather.roughness = 0.6
	var leaves := ShaderMaterial.new()
	leaves.shader = load("res://shaders/book_leaves.gdshader")
	var paper := ShaderMaterial.new()
	paper.shader = load("res://shaders/book_ends.gdshader")
	paper.set_shader_parameter("colour", load("res://data/book/ends.webp"))
	# The pages: their edges, and the paper that covers the first and the last one.
	var high := 0.985
	var out := WIDE - 0.022
	_add(_body, leaves, [
		[Vector3(0, high, 0), Vector3(out, high, 0), Vector3(out, high, -THICK), Vector3(0, high, -THICK), Vector3.UP],
		[Vector3(0, -high, -THICK), Vector3(out, -high, -THICK), Vector3(out, -high, 0), Vector3(0, -high, 0), Vector3.DOWN],
		[Vector3(out, -high, 0), Vector3(out, -high, -THICK), Vector3(out, high, -THICK), Vector3(out, high, 0), Vector3.RIGHT],
	])
	_add(_body, paper, [[Vector3(0, high, 0), Vector3(out, high, 0), Vector3(out, -high, 0), Vector3(0, -high, 0), Vector3.BACK]])
	_add(_body, paper, [[Vector3(out, high, -THICK), Vector3(0, high, -THICK), Vector3(0, -high, -THICK), Vector3(out, -high, -THICK), Vector3.FORWARD]])
	# The boards, each around its hinge.
	for i in 2:
		var hinge := Node3D.new()
		hinge.position.z = -THICK * i
		_body.add_child(hinge)
		_boards.append(hinge)
		var far := BOARD * (1 if i == 0 else -1)
		var w := WIDE + 0.004
		var facing := Vector3.BACK if i == 0 else Vector3.FORWARD
		var from := 0.0 if i == 0 else w  # the left side for someone who looks at it
		var to := w - from
		var cover := _cover(["front", "back"][i])
		if i and not _is_end:
			cover.set_shader_parameter("plain", Vector4(0.18, 0.41, 0.75, 0.54))  # it does not say "The End" yet
		_add(hinge, cover, [[Vector3(from, 1, far), Vector3(to, 1, far), Vector3(to, -1, far), Vector3(from, -1, far), facing]])
		var inside := paper.duplicate() as ShaderMaterial
		inside.set_shader_parameter("rim", 0.028)
		inside.set_shader_parameter("outer", i)
		_add(hinge, inside, [[Vector3(to, 1, 0), Vector3(from, 1, 0), Vector3(from, -1, 0), Vector3(to, -1, 0), -facing]])
		_add(hinge, leather, [
			[Vector3(0, 1, 0), Vector3(w, 1, 0), Vector3(w, 1, far), Vector3(0, 1, far), Vector3.UP],
			[Vector3(0, -1, 0), Vector3(w, -1, 0), Vector3(w, -1, far), Vector3(0, -1, far), Vector3.DOWN],
			[Vector3(w, 1, 0), Vector3(w, 1, far), Vector3(w, -1, far), Vector3(w, -1, 0), Vector3.RIGHT],
		])
	# The back, a little round.
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var steps := 12
	for i in steps + 1:
		var a := PI * i / steps
		for k in 2:
			tool.set_uv(Vector2(float(i) / steps, k))
			tool.set_normal(Vector3(-sin(a), 0, -cos(a) * 0.35).normalized())
			tool.set_tangent(Plane(Vector3(0, 0, 1), 1))
			tool.add_vertex(Vector3(-0.075 * sin(a), 1 - 2 * k, lerpf(-THICK - BOARD, BOARD, float(i) / steps)))
		if i:
			for n in [2 * i - 2, 2 * i, 2 * i - 1, 2 * i - 1, 2 * i, 2 * i + 1]:
				tool.add_index(n)
	var spine := MeshInstance3D.new()
	spine.mesh = tool.commit()
	spine.material_override = _cover("spine")
	_body.add_child(spine)
	_spine = spine


## Flat sides: four corners, the first one at the upper left of its picture, then to the right, and where it looks.
func _add(to: Node3D, material: Material, sides: Array) -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side: Array in sides:
		var across: Vector3 = (side[1] - side[0]).normalized()
		var is_right: bool = across.cross(side[2] - side[1]).dot(side[4]) < 0
		for n: int in ([0, 1, 2, 0, 2, 3] if is_right else [0, 2, 1, 0, 3, 2]):
			tool.set_uv(Vector2(1 if n == 1 or n == 2 else 0, n / 2))
			tool.set_normal(side[4])
			tool.set_tangent(Plane(across, 1))
			tool.add_vertex(side[n])
	var made := MeshInstance3D.new()
	made.mesh = tool.commit()
	made.material_override = material
	to.add_child(made)


## Nothing of it is seen for now.
func rest() -> void:
	render_target_update_mode = SubViewport.UPDATE_DISABLED


func _show(turned: float, tilted: float, smaller: float, across: float, bright: float) -> void:
	# The side one looks at stays where the flat pages are.
	_book.basis = Basis(Vector3.RIGHT, tilted) * Basis(Vector3.UP, turned)
	_book.position = Vector3(across, 0, -THICK / 2 - (smaller - 1) * DISTANCE)
	_spine.visible = absf(_boards[0].rotation.y) + absf(_boards[1].rotation.y) < 1.8  # then it lies under the cover
	_key.light_energy = 1.25 * bright
	_side.light_energy = 0.4 * minf(bright * 2, 1)
	_surroundings.ambient_light_energy = 0.8 * bright
	_surroundings.background_energy_multiplier = bright
	render_target_update_mode = SubViewport.UPDATE_ONCE


static func _between(keys: Array, at: float) -> Variant:
	for i in keys.size() - 1:
		if at < keys[i + 1].x:
			return keys[i].lerp(keys[i + 1], clampf((at - keys[i].x) / (keys[i + 1].x - keys[i].x), 0, 1))
	return keys[-1]


## The beginning of the introduction, by its picture (from 0, and what lies between two).
func opening(at: float) -> void:
	var now: Vector3 = _between(COMES, at)
	var much := clampf((at - OPENS.x) / (OPENS.y - OPENS.x), 0, 1)
	var opened := much * much * (3 - 2 * much)
	_boards[0].rotation.y = -PI * opened
	_boards[1].rotation.y = 0
	_show(deg_to_rad(now.y), 0, now.z, lerpf(0, SPINE + WIDE / 2, opened), clampf(at / 24, 0.06, 1))


## The end of a film, so many pictures after its last page; `last`: how many there are.
func closing(after: float, last: float) -> void:
	var much := clampf((after - CLOSES.x) / (CLOSES.y - CLOSES.x), 0, 1)
	var closed := much * much * (3 - 2 * much)
	_boards[0].rotation.y = 0
	_boards[1].rotation.y = PI * (1 - closed)
	var away := clampf((after - LEAVES) / maxf(last - LEAVES, 1), 0, 1)
	var now: Vector2 = _between(GOES, away * GOES[-1].x)
	_show(PI, -away * 1.05, now.y, lerpf(SPINE - WIDE / 2, 0, closed), 1 - smoothstep(0.5, 1, away))
