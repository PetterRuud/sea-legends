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

## Those at the bow and the stern, which the original never shows, in its order: muzzle, foot and size of the picture of the one that points away.
const END_GUNS := {
	"bow": {
		2: [Vector3(1613, 1800, 1.30), Vector3(2388, 1800, 1.30)],
		4: [Vector3(1745, 1800, 1.12), Vector3(2257, 1800, 1.12), Vector3(1348, 1800, 1.12), Vector3(2651, 1800, 1.12)],
	},
	"stern": {
		2: [Vector3(2464, 1745, 1.10), Vector3(1536, 1745, 1.10)],
		4: [Vector3(2288, 1725, 1.05), Vector3(1713, 1725, 1.05), Vector3(2582, 1765, 1.08), Vector3(1419, 1765, 1.08)],
	},
}
## The rail without the balusters before them, made by art/deck_openings.py: where in the painting, and for each state of damage where in the sheet.
const OPENINGS := {
	"bow": {
		2: [
			[Rect2(1536, 1175, 155, 463), Vector2(930, 0), Vector2(1085, 0), Vector2(1240, 0), Vector2(1395, 0), Vector2(1550, 0), Vector2(1550, 0)],
			[Rect2(2311, 1175, 155, 463), Vector2(1705, 0), Vector2(1705, 0), Vector2(1705, 0), Vector2(1705, 0), Vector2(1860, 0), Vector2(0, 463)],
		],
		4: [
			[Rect2(1271, 1175, 155, 463), Vector2(0, 0), Vector2(155, 0), Vector2(310, 0), Vector2(465, 0), Vector2(620, 0), Vector2(775, 0)],
			[Rect2(2574, 1175, 155, 463), Vector2(155, 463), Vector2(155, 463), Vector2(155, 463), Vector2(155, 463), Vector2(155, 463), Vector2(310, 463)],
		],
	},
	"stern": {
		2: [
			[Rect2(1484, 1204, 105, 326), Vector2(465, 463), Vector2(465, 463), Vector2(465, 463), Vector2(465, 463), Vector2(465, 463), Vector2(570, 463)],
			[Rect2(2388, 1204, 153, 326), Vector2(675, 463), Vector2(675, 463), Vector2(828, 463), Vector2(981, 463), Vector2(1134, 463), Vector2(1287, 463)],
		],
		4: [
			[Rect2(1367, 1226, 105, 322), Vector2(1440, 463), Vector2(1545, 463), Vector2(1545, 463), Vector2(1545, 463), Vector2(1545, 463), Vector2(1650, 463)],
			[Rect2(2526, 1226, 113, 322), Vector2(1755, 463), Vector2(1755, 463), Vector2(1755, 463), Vector2(1868, 463), Vector2(0, 926), Vector2(0, 926)],
		],
	},
}
const EDGE := 12.0  # so much around each piece is only there for smooth edges

const STERN := 2
## The lanterns there: the middle of the glass, half its width and height; and up to which damage each still burns.
const LAMPS: Array[Vector4] = [Vector4(2003, 872, 104, 116), Vector4(1168, 990, 46, 92), Vector4(2834, 990, 46, 92)]
const LAST_BURNING: Array[int] = [4, 4, 1]

const WIDTH := 4000
const FOLDER := "res://data/deck/%s.webp"
## What each painting hides, see art/deck_covers.py.
const COVER := Vector2i(500, 209)
const COVERS := {"bow": 0, "side": 1, "stern": 2}

static var last_damage := 0

var _files := Files.new()
var _decks: Dictionary[String, Texture2D] = {}
var _paths: Dictionary[String, String] = {}  # where they are from
var _coming: Dictionary[String, String] = {}  # being read, meanwhile the old ones stay
var front: ImageTexture  # what the game has drawn on top of its deck
var below: Array[ShaderMaterial] = []  # of the sky, the sea and the land: they leave out what the deck hides, see hidden() in sky.gdshaderinc
var _covers: Image = load("res://data/deck/covers.png")
var _cover: ImageTexture
var _covered := ""  # the painting it is of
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
	_take_decks("", last_damage)
	_files.want([FOLDER % "gun_ahead", FOLDER % "gun_aslant", FOLDER % "openings"])


## What picture_deck() of the library says of a picture that is shown soon.
func expect(data: PackedByteArray) -> void:
	if data:
		_take_decks("", data[1])


func is_ready() -> bool:
	return _files.is_ready()


## What `picture_deck` of the library returned with the newest picture.
func show_deck(data: PackedByteArray) -> void:
	var view := data[0] if data else -1
	var guns := data[2] if data else 0
	_damage = data[1] if data else 0
	if view >= 0:
		last_damage = data[1]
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
		queue_redraw()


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
		var path := FOLDER % ("%s_%d" % [kind, mini(damage, STATES[kind] - 1)])
		if not _coming.has(kind) and _paths.get(kind) != path:
			_coming[kind] = path
			_files.want([path], true)
	for kind: String in _coming.keys():
		var needed := kind == now and (_view < 0 or not _decks.has(kind))
		if needed or _files.has(_coming[kind]):
			_decks[kind] = _files.take(_coming[kind])
			_files.forget(_paths.get(kind, ""))
			_paths[kind] = _coming[kind]
			_coming.erase(kind)
			queue_redraw()


## Where the painting hides everything.
func _tell_below() -> void:
	var at := Vector4.ZERO
	if _view >= 0:
		var kind := KINDS[_view]
		if _covered != _paths[kind]:
			_covered = _paths[kind]
			var part := _covers.get_region(Rect2i(Vector2i(COVERS[kind], _covered.get_basename().right(1).to_int()) * COVER, COVER))
			if _cover:
				_cover.update(part)
			else:
				_cover = ImageTexture.create_from_image(part)
		at = Vector4(0.5 - size.x / 2 / PIXEL / WIDTH, 0, 2 / PIXEL / WIDTH, 2.4 / PIXEL / (8 * COVER.y))
		if _view == LEFT:
			at = Vector4(1 - at.x, 0, -at.z, at.w)
	for m in below:
		m.set_shader_parameter("deck_solid", _cover)
		m.set_shader_parameter("deck_front", front)
		m.set_shader_parameter("deck_at", at)


func _draw() -> void:
	_tell_below()
	if _view < 0:
		return
	(material as ShaderMaterial).set_shader_parameter("middle", size / 2)
	if END_GUNS.has(KINDS[_view]):
		_draw_end(KINDS[_view], _guns >> 4)
		return
	_put(_decks[KINDS[_view]], Vector2.ZERO, false)
	for i in range(mini(_guns, GUNS.size()) - 1, -1, -1):
		var gun: Texture2D = _files.take(FOLDER % ("gun_aslant" if i else "gun_ahead"))
		var muzzle := ASLANT if i else AHEAD
		var turned := GUNS[i].y == 1
		_put(gun, Vector2(GUNS[i].x - (gun.get_width() - muzzle.x if turned else muzzle.x), FOOT - muzzle.y), turned)


## The bow or the stern with room for so many guns, and those that are left.
func _draw_end(kind: String, places: int) -> void:
	var openings: Texture2D = _files.take(FOLDER % "openings")
	var ahead: Texture2D = _files.take(FOLDER % "gun_ahead")
	var deck := _decks[kind]
	var state := _paths[kind].get_basename().right(1).to_int()  # of the painting, which may come a little later than the damage
	var tall := float(deck.get_height())
	var x := 0.0
	for opening: Array in OPENINGS[kind].get(places, []):
		var hole := (opening[0] as Rect2).grow(-EDGE)
		_put_part(deck, Rect2(x, 0, hole.position.x - x, tall), Vector2(x, 0))
		_put_part(deck, Rect2(hole.position.x, 0, hole.size.x, hole.position.y), Vector2(hole.position.x, 0))
		_put_part(deck, Rect2(hole.position.x, hole.end.y, hole.size.x, tall - hole.end.y), Vector2(hole.position.x, hole.end.y))
		_put_part(openings, Rect2((opening[state + 1] as Vector2) + Vector2.ONE * EDGE, hole.size), hole.position)
		x = hole.end.x
	_put_part(deck, Rect2(x, 0, WIDTH - x, tall), Vector2(x, 0))
	var guns: Array = END_GUNS[kind].get(places, [])
	for i in guns.size():
		if _guns & 1 << i:
			var gun: Vector3 = guns[i]
			var turned := gun.x > WIDTH / 2.0
			var muzzle := ahead.get_width() - AHEAD.x if turned else AHEAD.x
			_put(ahead, Vector2(gun.x - muzzle * gun.z, gun.y - AHEAD.y * gun.z), turned, gun.z)


## A part of a picture at its place in the painting.
func _put_part(what: Texture2D, part: Rect2, at: Vector2) -> void:
	draw_texture_rect_region(what, Rect2(size.x / 2 + (at.x - WIDTH / 2.0) * PIXEL, at.y * PIXEL, part.size.x * PIXEL, part.size.y * PIXEL), part)


## A picture at its place in the painting.
func _put(what: Texture2D, at: Vector2, turned: bool, times := 1.0) -> void:
	var width := what.get_width() * times
	if _view == LEFT:
		at.x = WIDTH - at.x - width
		turned = not turned
	var left := size.x / 2 + (at.x - WIDTH / 2.0) * PIXEL
	draw_texture_rect(what, Rect2(left, at.y * PIXEL, width * PIXEL * (-1 if turned else 1), what.get_height() * times * PIXEL), false)
