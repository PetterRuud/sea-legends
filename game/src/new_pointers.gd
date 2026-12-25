class_name NewPointers
extends Control
## With "New graphics", the mouse pointer drawn new, as sharp as the window. The library takes the original's out of the picture (native/pointers.h) and says which of
## the 31 it is, where it is and how dark it is in a fade. One that it does not know stays in the picture. Lies over everything else, with the same coordinates.

const PICTURE := "res://data/panels/pointers.webp"  # from art/pointers.py: the 31 in the order of the original's files
const ROW := 8
const CELL := Vector2(45, 35)  # in pixels of the original, for each
const EACH := 5.0  # pixels of the picture for one of these
const BEFORE := Vector2(5, 2)  # from the corner of a cell to that of the original's shape
const ARCHIVE := "BATTLE.RES"
const COLOURS := "GBKG.RES"
const PALETTE := "globmenu.pal"
const PATIENCE := 2  # pictures without a pointer until it is gone; the game sometimes takes it away for one

var _game: Object
var _texture: Texture2D = load(PICTURE)
var _now := PackedVector2Array()
var _missing := 0


func _init(game: Object) -> void:
	_game = game
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var shapes := description(GameData.archive(ARCHIVE), GameData.archive(COLOURS))
	if shapes:
		_game.set_pointers(shapes)


func _exit_tree() -> void:
	if is_instance_valid(_game):
		_game.set_pointers(PackedByteArray())


## The original's shapes as native/pointers.h wants them. Empty if something is missing.
static func description(archive: ResArchive, colours: ResArchive) -> PackedByteArray:
	var entry := colours.find(PALETTE) if colours else null
	if entry == null or archive == null:
		return PackedByteArray()
	var out := colours.read(entry).slice(-768)
	for each in archive.entries:
		if each.name.get_extension().to_lower() == "cur":
			var data := archive.read(each)
			var at := out.size()
			out.resize(at + 4)
			out.encode_u32(at, data.size())
			out.append_array(data)
	return out


## What picture_pointer() of the library returned with the newest picture.
func show_pointer(now: PackedVector2Array) -> void:
	if get_index() < get_parent().get_child_count() - 1:
		move_to_front()  # also of a film
	if now.is_empty() and _now and _missing < PATIENCE:
		_missing += 1
		return
	_missing = 0
	if now != _now:
		_now = now
		queue_redraw()


## Which one is shown, -1 for none.
func shape() -> int:
	return int(_now[0].x) if _now else -1


func _draw() -> void:
	if _now.is_empty():
		return
	var at := Vector2(_now[0].y, _now[1].x)
	var tint := Color(_now[2].y, _now[3].x, _now[3].y) / 256.0
	draw_texture_rect_region(_texture, Rect2(at - BEFORE, CELL), Rect2(Vector2(shape() % ROW, shape() / ROW) * CELL * EACH, CELL * EACH), Color(tint, 1))
