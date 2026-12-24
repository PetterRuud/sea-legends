class_name NewDeck
extends Control
## With "New graphics", the decks of sea battles and the guns, painted anew and as wide as any screen. The library leaves the original's out of
## the picture (native/wide.h) and says which one belongs there. Lies over the picture, with the same coordinates: 2x2.4 is one pixel of the original.

const VIEWS := 1 | 2 | 4 | 8  # all of them
## What each view shows, bow, right, stern and left, which is right mirrored; and how many states of damage are painted. The original has six of each.
const KINDS: Array[String] = ["bow", "side", "stern", "side"]
const STATES := {"side": 6, "bow": 6, "stern": 6}
const LEFT := 3
const PIXEL := 2.0 / 6.944  # from the paintings, 4000 for 576 pixels of the original, to this
## The guns in the order in which the game counts them: where the muzzle is in the painting, and whether the gun points to the left.
const GUNS: Array[Vector2i] = [Vector2i(2140, 0), Vector2i(1362, 0), Vector2i(2928, 1), Vector2i(562, 0), Vector2i(3728, 1)]
const FOOT := 1658  # where their wheels stand
const AHEAD := Vector2(205, 408)  # muzzle and foot in the picture of the one in front of you
const ASLANT := Vector2(410, 403)  # and of the others: they stand as straight, but you see them from the side, here from their right

const STERN := 2
## The lanterns there: the middle of the glass, half its width and height; and up to which damage each still burns.
const LAMPS: Array[Vector4] = [Vector4(2003, 872, 104, 116), Vector4(1168, 990, 46, 92), Vector4(2834, 990, 46, 92)]
const LAST_BURNING: Array[int] = [4, 4, 1]

const WIDTH := 4000

var _decks: Dictionary[String, Texture2D] = {}
var _paths: Dictionary[String, String] = {}  # where they are from
var _coming: Dictionary[String, String] = {}  # being read, meanwhile the old ones stay
var _ahead: Texture2D = load("res://data/deck/gun_ahead.webp")
var _aslant: Texture2D = load("res://data/deck/gun_aslant.webp")
var front: ImageTexture  # what the game has drawn on top of its deck
var _view := -1
var _guns := 0
var _damage := 0


func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	clip_contents = true
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/deck.gdshader")
	material = made
	made.set_shader_parameter("lamps", PackedVector4Array(LAMPS))
	resized.connect(queue_redraw)


## What `picture_deck` of the library returned with the newest picture.
func show_deck(data: PackedByteArray) -> void:
	var view := data[0] if data else -1
	var guns := data[2] if data else 0
	_damage = data[1] if data else 0
	if view >= 0:
		_take_decks(KINDS[view], data[1])
	if view != _view or guns != _guns:
		_view = view
		_guns = guns
		queue_redraw()
	if data.is_empty():
		return
	var image := Image.create_from_data(320, 200, false, Image.FORMAT_L8, data.slice(3))
	if front:
		front.update(image)
	else:
		front = ImageTexture.create_from_image(image)
		(material as ShaderMaterial).set_shader_parameter("front", front)


## The light of the hour, and how bright the lanterns burn.
func set_light(light: Color, lamps: float) -> void:
	self_modulate = light
	var made := material as ShaderMaterial
	made.set_shader_parameter("light", Vector3(light.r, light.g, light.b))
	var burning := Vector3.ZERO
	if _view == STERN:
		for i in 3:
			burning[i] = lamps if _damage <= LAST_BURNING[i] else 0.0
	made.set_shader_parameter("burning", burning)


## Each takes 35 MB on the graphics card, so there is only one of each kind at a time. They are read in the background, but a view is never without.
func _take_decks(now: String, damage: int) -> void:
	for kind: String in STATES:
		var path := "res://data/deck/%s_%d.webp" % [kind, mini(damage, STATES[kind] - 1)]
		if not _coming.has(kind) and _paths.get(kind) != path:
			_coming[kind] = path
			ResourceLoader.load_threaded_request(path)
	for kind: String in _coming.keys():
		var needed := kind == now and (_view < 0 or not _decks.has(kind))
		if needed or ResourceLoader.load_threaded_get_status(_coming[kind]) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_decks[kind] = ResourceLoader.load_threaded_get(_coming[kind])
			_paths[kind] = _coming[kind]
			_coming.erase(kind)
			queue_redraw()


func _draw() -> void:
	if _view < 0:
		return
	(material as ShaderMaterial).set_shader_parameter("middle", size / 2)
	_put(_decks[KINDS[_view]], Vector2.ZERO, false)
	for i in range(mini(_guns, GUNS.size()) - 1, -1, -1):
		var gun := _aslant if i else _ahead
		var muzzle := ASLANT if i else AHEAD
		var turned := GUNS[i].y == 1
		_put(gun, Vector2(GUNS[i].x - (gun.get_width() - muzzle.x if turned else muzzle.x), FOOT - muzzle.y), turned)


## A picture at its place in the painting.
func _put(what: Texture2D, at: Vector2, turned: bool) -> void:
	var width := what.get_width()
	if _view == LEFT:
		at.x = WIDTH - at.x - width
		turned = not turned
	var left := size.x / 2 + (at.x - WIDTH / 2.0) * PIXEL
	draw_texture_rect(what, Rect2(left, at.y * PIXEL, width * PIXEL * (-1 if turned else 1), what.get_height() * PIXEL), false)
