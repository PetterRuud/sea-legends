class_name NewDeck
extends Control
## With "New graphics", the decks of sea battles and the guns, painted anew and as wide as any screen: each of the ten classes of ships has its own. The
## library leaves the original's out of the picture (native/wide.h) and says which one belongs there. Lies over the picture, with the same coordinates: 2x2.4
## is one pixel of the original.

const VIEWS := 1 | 2 | 4 | 8  # all of them
## What each view shows: bow, right, stern and left, which is right mirrored.
const KINDS: Array[String] = ["bow", "side", "stern", "side"]
const LEFT := 3
const PIXEL := 2.0 / 6.944  # from the paintings, 4000 for 576 pixels of the original, to this
## The guns in the order in which the game counts them: where the muzzle is in the painting, and whether the gun points to the left.
const GUNS: Array[Vector2i] = [Vector2i(2140, 0), Vector2i(1362, 0), Vector2i(2928, 1), Vector2i(562, 0), Vector2i(3728, 1)]
const FOOT := 1658  # where their wheels stand
const AHEAD := Vector2(205, 408)  # muzzle and foot in the picture of the one in front of you
const ASLANT := Vector2(410, 403)  # and of the others: they stand as straight, but you see them from the side, here from their right

const STERN := 2
## The lanterns there: the middle of the glass, half its width and height; and up to which damage each still burns.
const LAMPS: Dictionary[String, Array] = {
	"warship": [[Vector4(1464, 1050, 55, 85), 2], [Vector4(2000, 980, 68, 107), 5], [Vector4(2536, 1050, 55, 85), 3]],
	"hooker": [[Vector4(2000, 1130, 65, 101), 1]],
	"pinnace": [[Vector4(1588, 1076, 58, 90), 1]],
	"galleon": [[Vector4(2000, 945, 64, 99), 1]],
	"fluyt": [[Vector4(1685, 1032, 58, 90), 1]],
	"pink": [[Vector4(1855, 1090, 63, 98), 2]],
	"batship": [[Vector4(1399, 1061, 55, 85), 1], [Vector4(2000, 934, 68, 107), 5], [Vector4(2601, 1061, 55, 85), 2]],
	"brig": [[Vector4(1797, 1043, 62, 97), 2]],
	"frigate": [[Vector4(1343, 995, 84, 96), 1], [Vector4(2657, 995, 84, 96), 2]],
	"wargal": [[Vector4(1531, 1022, 60, 94), 1], [Vector4(2469, 1022, 60, 94), 1]],
}

const WIDTH := 4000
const FOLDER := "res://data/deck/%s"  # the guns, and a folder for each class of ships, made by art/deck.py
const FIRST := 8  # the class that one begins with, as a number of NewFrames.SHIPS
## Each view of a class is painted whole and broken. How much of the broken one shows in each of the six states of damage is in damage.png, with the
## views beside each other; and what the deck then hides, in covers.png.
const PARTS: Array[String] = ["bow", "side", "stern"]
const DAMAGE := Vector2i(1000, 417)
const COVER := Vector2i(500, 209)

var _files := Files.new()
var _decks: Dictionary[String, String] = {}  # for each view the class whose paintings are there
var _coming: Dictionary[String, String] = {}  # being read, meanwhile the old ones stay
var front: ImageTexture  # what the game has drawn on top of its deck
var below: Array[ShaderMaterial] = []  # of the sky, the sea and the land: they leave out what the deck hides, see hidden() in sky.gdshaderinc
var _cover: ImageTexture
var _broken: ImageTexture
var _state := ""  # class, view and damage these are of
var _view := -1
var _guns := 0
var _damage := 0
var _ship := ""  # its class


## ship: what get_own_ship() of the library says.
func _init(ship := FIRST) -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	clip_contents = true
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/deck.gdshader")
	material = made
	resized.connect(queue_redraw)
	_take_decks("", ship)
	_files.want([FOLDER % "gun_ahead.webp", FOLDER % "gun_aslant.webp"])


## What picture_deck() of the library says of a picture that is shown soon.
func expect(data: PackedByteArray) -> void:
	if data:
		_take_decks("", data[3])


## Before there is one: what get_own_ship() says.
func expect_ship(ship: int) -> void:
	if ship >= 0:
		_take_decks("", ship)


func is_ready() -> bool:
	return _files.is_ready()


## What `picture_deck` of the library returned with the newest picture.
func show_deck(data: PackedByteArray) -> void:
	var view := data[0] if data else -1
	var guns := data[2] if data else 0
	var damage := mini(data[1], 5) if data else 0
	if view >= 0:
		_take_decks(KINDS[view], data[3])
	if view != _view or guns != _guns or damage != _damage:
		_view = view
		_guns = guns
		_damage = damage
		queue_redraw()
	if data.is_empty():
		return
	var image := Image.create_from_data(320, 200, false, Image.FORMAT_L8, data.slice(4))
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
		for i in LAMPS[_ship].size():
			burning[i] = lamps if _damage <= LAMPS[_ship][i][1] else 0.0
	made.set_shader_parameter("burning", burning)


## The paintings are read in the background, but a view is never without.
func _take_decks(now: String, ship: int) -> void:
	var class_ := class_of(ship)
	if class_ != _ship:
		_ship = class_
		var lamps := PackedVector4Array(LAMPS[class_].map(func(lamp: Array) -> Vector4: return lamp[0]))
		while lamps.size() < 3:
			lamps.append(Vector4(0, 0, 1, 1))
		(material as ShaderMaterial).set_shader_parameter("lamps", lamps)
	for kind in PARTS:
		if _coming.get(kind, _decks.get(kind)) != class_:
			if _coming.has(kind):
				_forget(_coming[kind], kind)
				_coming.erase(kind)
			if _decks.get(kind) != class_:
				_coming[kind] = class_
				_files.want(_paintings(class_, kind), true)
		if not _coming.has(kind):
			continue
		var paths := _paintings(class_, kind)
		var needed := kind == now and (_view < 0 or not _decks.has(kind))
		if needed or _files.has(paths[0]) and _files.has(paths[1]):
			for path in paths:
				_files.take(path)
			if _decks.has(kind):
				_forget(_decks[kind], kind)
			_decks[kind] = class_
			_coming.erase(kind)
			queue_redraw()


func _forget(class_: String, kind: String) -> void:
	for path in _paintings(class_, kind):
		_files.forget(path)


static func class_of(ship: int) -> String:
	return NewFrames.SHIPS[ship if ship >= 0 and ship < NewFrames.SHIPS.size() else FIRST]


static func whole(class_: String, kind: String) -> String:
	return FOLDER % ("%s/%s_whole.webp" % [class_, kind])


func _paintings(class_: String, kind: String) -> PackedStringArray:
	return [whole(class_, kind), FOLDER % ("%s/%s_broken.webp" % [class_, kind])]


## What belongs to the damage: how much of the broken painting shows, and where the deck hides everything.
func _take_state(kind: String) -> void:
	var state := "%s/%s/%d" % [_decks[kind], kind, _damage]
	if _state == state:
		return
	_state = state
	_broken = _part(_broken, "damage", DAMAGE, kind)
	_cover = _part(_cover, "covers", COVER, kind)
	var made := material as ShaderMaterial
	made.set_shader_parameter("damage", _broken)
	made.set_shader_parameter("damaged", _damage > 0)
	made.set_shader_parameter("broken", _files.take(_paintings(_decks[kind], kind)[1]))


func _part(old: ImageTexture, name_: String, part: Vector2i, kind: String) -> ImageTexture:
	var all: Image = load(FOLDER % ("%s/%s.png" % [_decks[kind], name_]))
	var image := all.get_region(Rect2i(Vector2i(PARTS.find(kind), _damage) * part, part))
	if old == null:
		return ImageTexture.create_from_image(image)
	old.update(image)
	return old


func _tell_below() -> void:
	var at := Vector4.ZERO
	if _view >= 0:
		at = Vector4(0.5 - size.x / 2 / PIXEL / WIDTH, 0, 2 / PIXEL / WIDTH, 2.4 / PIXEL / (8 * COVER.y))
		if _view == LEFT:
			at = Vector4(1 - at.x, 0, -at.z, at.w)
	for m in below:
		m.set_shader_parameter("deck_solid", _cover)
		m.set_shader_parameter("deck_front", front)
		m.set_shader_parameter("deck_at", at)


func _draw() -> void:
	if _view >= 0:
		_take_state(KINDS[_view])
	_tell_below()
	if _view < 0:
		return
	(material as ShaderMaterial).set_shader_parameter("middle", size / 2)
	_put(_files.take(_paintings(_decks[KINDS[_view]], KINDS[_view])[0]), Vector2.ZERO, false)
	for i in range(mini(_guns, GUNS.size()) - 1, -1, -1):
		var gun: Texture2D = _files.take(FOLDER % ("gun_aslant.webp" if i else "gun_ahead.webp"))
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
