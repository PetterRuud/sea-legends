class_name GameWindow
## The two windows of the port: the small upright one of the start screen, and the one the game is played in.

const START := Vector2i(470, 700)  # in points: a dense screen has two or more pixels for each
const GAME := Vector2i(640, 480)

static var is_small := false  # the full screen waits until the game starts


static func make_small() -> void:
	var window := _root()
	is_small = true
	Engine.max_fps = 0
	OS.low_processor_usage_mode = true  # nothing moves there: it is only drawn again when something changes
	window.content_scale_size = START
	window.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_KEEP
	if window.is_embedded():
		return
	window.mode = Window.MODE_WINDOWED
	window.unresizable = true
	var free := DisplayServer.screen_get_usable_rect(window.current_screen)
	var wanted := Vector2(START) * _pixels_in_a_point(window.current_screen)
	_place(window, free, Vector2i(wanted * minf(1, free.size.y * 0.9 / wanted.y)))


## As large as fits: a fixed size is too high for small screens and tiny on dense ones.
static func make_large() -> void:
	var window := _root()
	is_small = false
	OS.low_processor_usage_mode = false
	window.content_scale_size = GAME
	window.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND  # wider than the picture, which stays 4:3
	window.unresizable = false
	if window.mode == Window.MODE_WINDOWED and not window.is_embedded():
		var free := DisplayServer.screen_get_usable_rect(window.current_screen)
		var room := Vector2(free.size) * 0.85
		_place(window, free, Vector2i(Vector2(4, 3) * floorf(minf(room.x / 4, room.y / 3))))
	SettingsPanel.apply()


static func _root() -> Window:
	return (Engine.get_main_loop() as SceneTree).root


static func _place(window: Window, free: Rect2i, size: Vector2i) -> void:
	window.size = size
	window.position = free.position + (free.size - size) / 2


static func _pixels_in_a_point(screen: int) -> float:
	if OS.get_name() == "Windows":
		return maxf(1, DisplayServer.screen_get_dpi(screen) / 96.0)
	return maxf(1, DisplayServer.screen_get_scale(screen))
