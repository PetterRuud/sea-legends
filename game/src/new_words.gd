class_name NewWords
extends Control
## The words painted in the book at the start of the game, in a sharp font of the same kind. The library finds them like the icons
## (native/icons.h). They have their own node, because a dialog may be in front of them that has new text itself.

const ARCHIVE := "BOXES.RES"
const FONT := "res://data/quintessential.ttf"
const SIZE := 47  # its capitals are then as high as the painted ones
## Where the library has to look, and what it says there.
const WORDS: Array[Dictionary] = [
	{"file": "new", "at": Vector2i(51, 106), "text": "New Game", "line": 140},
	{"file": "load", "at": Vector2i(52, 220), "text": "Load Game", "line": 254},
	{"file": "quit", "at": Vector2i(110, 338), "text": "Quit", "line": 367},
	{"file": "gnew", "at": Vector2i(49, 103), "text": "Neues Spiel", "line": 140},
	{"file": "gload", "at": Vector2i(54, 219), "text": "Spiel laden", "line": 254},
	{"file": "gquit", "at": Vector2i(27, 333), "text": "Spiel verlassen", "line": 367},
	{"file": "fnew", "at": Vector2i(45, 103), "text": "Nouveau Jeu", "line": 140},
	{"file": "fload", "at": Vector2i(59, 217), "text": "Charger Jeu", "line": 254},
	{"file": "fquit", "at": Vector2i(96, 337), "text": "Quitter", "line": 367},
]
const MARGIN := 12  # that the library adds around a word
const NORMAL := Color8(74, 74, 82)
const CHOSEN := Color.WHITE

var _shown: Array[Dictionary] = []
var _image := Image.create_empty(640, 480, false, Image.FORMAT_L8)
var _front := ImageTexture.create_from_image(_image)
var _font: Font = load(FONT)


func _init() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/new_icons.gdshader")
	made.set_shader_parameter("front", _front)
	material = made
	set_notify_transform(true)


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED or what == NOTIFICATION_ENTER_TREE:
		place(self)


## Tells the shader where the picture is.
static func place(on: CanvasItem) -> void:
	var where := on.get_global_transform()
	var shader := on.material as ShaderMaterial
	shader.set_shader_parameter("origin", where.origin)
	shader.set_shader_parameter("size", where.get_scale() * Vector2(640, 480))


func clear() -> void:
	_shown.clear()


## `mask` is 255 wherever something is in front of the word.
func add(word: int, chosen: bool, part: Rect2i, tint: Color, mask: PackedByteArray) -> void:
	_shown.append({"word": word, "chosen": chosen, "part": part, "tint": tint})
	_image.blit_rect(Image.create_from_data(part.size.x, part.size.y, false, Image.FORMAT_L8, mask), Rect2i(Vector2i.ZERO, part.size), part.position)


func finish() -> void:
	if _shown:
		_front.update(_image)
	queue_redraw()


func texts() -> Array:
	return _shown.map(func(one: Dictionary) -> String: return WORDS[one.word].text)


func _draw() -> void:
	for one in _shown:
		var word: Dictionary = WORDS[one.word]
		var part: Rect2 = one.part
		var width := _font.get_string_size(word.text, HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE).x
		var fit := minf(1, (part.size.x - 2 * MARGIN - 4) / width)
		draw_set_transform(Vector2(part.get_center().x - width * fit / 2, word.line), 0, Vector2.ONE * fit)
		draw_string(_font, Vector2.ZERO, word.text, HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE, (CHOSEN if one.chosen else NORMAL) * one.tint)
	draw_set_transform(Vector2.ZERO)
