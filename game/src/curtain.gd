class_name Curtain
extends TextureRect
## With "New graphics" nothing is to be seen of the pictures of the original that have new ones, not even for a moment. But what is new on the screen sometimes has to be read or
## painted first. Until it is there this shows what was in the window last, over everything but the messages and the menu; the game goes on behind it.
##
## Whatever tells the library about a new picture calls `ask()`: only the next picture of the library is without the original's.

const LONGEST := 4000  # milliseconds; what is not there by then comes softly, as on a computer that paints slowly
const FRAME := 100  # as much counts for one frame at most: nothing gets ready while the window is not drawn, or the computer sleeps
const LONGER := {"fight": 10000}  # there are more than a hundred paintings; only once, if there was no time for them before

static var closed := false  ## Those who wait for something show it at once now, and the painter takes as much time as it needs.
static var asked := false  ## a picture of the library is needed that knows of something new
static var before_menu: Image  ## what was in the window when the port's own menu was opened, which is not to be shown when it is gone

var log_ := PackedStringArray()  # for tests: how long was waited, and what for
var _waits: Callable  # gives back what for, or nothing
var _menu: Control
var _for := {}  # and how many milliseconds for each
var _since := 0
var _looked := 0
var _given_up := false
var _shown := ImageTexture.create_from_image(Image.create_empty(1, 1, false, Image.FORMAT_RGB8))


static func ask() -> void:
	asked = true


func _init(waits: Callable, menu: Control) -> void:
	_waits = waits
	_menu = menu
	texture = _shown
	expand_mode = EXPAND_IGNORE_SIZE
	texture_filter = TEXTURE_FILTER_NEAREST
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)


func _ready() -> void:
	RenderingServer.canvas_item_set_visible(get_canvas_item(), false)
	RenderingServer.frame_pre_draw.connect(_look)


func _exit_tree() -> void:
	RenderingServer.frame_pre_draw.disconnect(_look)
	closed = false
	before_menu = null


## When all is ready to be drawn, and may still be hidden. The server is told directly, as a node would only do it in the next frame.
func _look() -> void:
	var what: String = _waits.call()
	var now := Time.get_ticks_msec()
	var step := mini(now - _looked, FRAME)
	_looked = now
	if what.is_empty():
		_given_up = false
	elif not closed and not _given_up:
		var last := before_menu if before_menu else get_viewport().get_texture().get_image()
		if last == null:
			return
		if _shown.get_size() == Vector2(last.get_size()) and _shown.get_format() == last.get_format():
			_shown.update(last)
		else:
			_shown.set_image(last)
		_since = now
		_for = {what: 0}
		_set_closed(true)
	elif closed:
		_for[what] = _for.get(what, 0) + step
		if _for[what] > LONGER.get(what, LONGEST):
			_given_up = true
			what = ""
	if closed and what.is_empty():
		log_.append("%d ms for %s" % [now - _since, ", ".join(_for.keys())])
		_set_closed(false)
	if not _menu.visible:
		before_menu = null  # from now on it is not in the window's picture


func _set_closed(on: bool) -> void:
	closed = on
	RenderingServer.canvas_item_set_visible(get_canvas_item(), on)
