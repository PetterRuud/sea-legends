class_name NewDeck
extends Control
## With "New graphics", the gun decks of sea battles and their guns, painted anew and as wide as any screen. The library leaves the original's out of
## the picture (native/wide.h) and says which one belongs there. Lies over the picture, with the same coordinates: 2x2.4 is one pixel of the original.

const VIEWS := 2 | 8  # painted so far: right and left, which is the same mirrored. Not bow and stern
const LEFT := 3
const PIXEL := 2.0 / 6.944  # from the paintings, 4000 for 576 pixels of the original, to this
## The guns in the order in which the game counts them: where the muzzle is in the painting, and whether the gun points to the left.
const GUNS: Array[Vector2i] = [Vector2i(2140, 0), Vector2i(1362, 0), Vector2i(2928, 1), Vector2i(562, 0), Vector2i(3728, 1)]
const FOOT := 1658  # where their wheels stand
const AHEAD := Vector2(205, 408)  # muzzle and foot in the picture of the one that points away from you
const ASLANT := Vector2(441, 424)  # and of the others, which point to the right

const SIDE := "res://data/deck/side_%d.webp"  # whole, and five states of damage, as the original's
const WIDTH := 4000

var _side: Texture2D
var _damage := -1  # the one in _side
var _coming := -1  # the one being read, meanwhile the old one stays
var _ahead: Texture2D = load("res://data/deck/gun_ahead.webp")
var _aslant: Texture2D = load("res://data/deck/gun_aslant.webp")
var _front: ImageTexture
var _view := -1
var _guns := 0


func _init() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	clip_contents = true
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/deck.gdshader")
	material = made
	resized.connect(queue_redraw)


## What `picture_deck` of the library returned with the newest picture.
func show_deck(data: PackedByteArray) -> void:
	var view := data[0] if data else -1
	var guns := data[2] if data else 0
	if view >= 0:
		_take_side(data[1])
	if view != _view or guns != _guns:
		_view = view
		_guns = guns
		queue_redraw()
	if data.is_empty():
		return
	var image := Image.create_from_data(320, 200, false, Image.FORMAT_L8, data.slice(3))
	if _front:
		_front.update(image)
	else:
		_front = ImageTexture.create_from_image(image)
		(material as ShaderMaterial).set_shader_parameter("front", _front)


## Each takes 35 MB on the graphics card, so there is only one at a time. During a battle the next one is read in the background.
func _take_side(damage: int) -> void:
	if _coming < 0 and damage != _damage:
		_coming = damage
		ResourceLoader.load_threaded_request(SIDE % damage)
	if _coming < 0 or _view >= 0 and ResourceLoader.load_threaded_get_status(SIDE % _coming) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return
	_side = ResourceLoader.load_threaded_get(SIDE % _coming)
	_damage = _coming
	_coming = -1
	queue_redraw()


func _draw() -> void:
	if _view < 0:
		return
	(material as ShaderMaterial).set_shader_parameter("middle", size / 2)
	_put(_side, Vector2.ZERO, false)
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
