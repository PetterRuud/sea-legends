extends Control
## The game: shows the picture of the original program, plays its sound and passes on mouse and keyboard.

const SOUND_RATE := 49716.0  # what the emulated sound card makes
const SCANCODES := {
	KEY_ESCAPE: 0x01, KEY_1: 0x02, KEY_2: 0x03, KEY_3: 0x04, KEY_4: 0x05, KEY_5: 0x06, KEY_6: 0x07, KEY_7: 0x08, KEY_8: 0x09,
	KEY_9: 0x0a, KEY_0: 0x0b, KEY_MINUS: 0x0c, KEY_EQUAL: 0x0d, KEY_BACKSPACE: 0x0e, KEY_TAB: 0x0f, KEY_Q: 0x10, KEY_W: 0x11,
	KEY_E: 0x12, KEY_R: 0x13, KEY_T: 0x14, KEY_Y: 0x15, KEY_U: 0x16, KEY_I: 0x17, KEY_O: 0x18, KEY_P: 0x19, KEY_BRACKETLEFT: 0x1a,
	KEY_BRACKETRIGHT: 0x1b, KEY_ENTER: 0x1c, KEY_CTRL: 0x1d, KEY_A: 0x1e, KEY_S: 0x1f, KEY_D: 0x20, KEY_F: 0x21, KEY_G: 0x22,
	KEY_H: 0x23, KEY_J: 0x24, KEY_K: 0x25, KEY_L: 0x26, KEY_SEMICOLON: 0x27, KEY_APOSTROPHE: 0x28, KEY_QUOTELEFT: 0x29,
	KEY_SHIFT: 0x2a, KEY_BACKSLASH: 0x2b, KEY_Z: 0x2c, KEY_X: 0x2d, KEY_C: 0x2e, KEY_V: 0x2f, KEY_B: 0x30, KEY_N: 0x31,
	KEY_M: 0x32, KEY_COMMA: 0x33, KEY_PERIOD: 0x34, KEY_SLASH: 0x35, KEY_KP_MULTIPLY: 0x37, KEY_ALT: 0x38, KEY_SPACE: 0x39,
	KEY_CAPSLOCK: 0x3a, KEY_F1: 0x3b, KEY_F2: 0x3c, KEY_F3: 0x3d, KEY_F4: 0x3e, KEY_F5: 0x3f, KEY_F6: 0x40, KEY_F7: 0x41,
	KEY_F8: 0x42, KEY_F9: 0x43, KEY_F10: 0x44, KEY_KP_7: 0x47, KEY_KP_8: 0x48, KEY_KP_9: 0x49, KEY_KP_SUBTRACT: 0x4a,
	KEY_KP_4: 0x4b, KEY_KP_5: 0x4c, KEY_KP_6: 0x4d, KEY_KP_ADD: 0x4e, KEY_KP_1: 0x4f, KEY_KP_2: 0x50, KEY_KP_3: 0x51,
	KEY_KP_0: 0x52, KEY_KP_PERIOD: 0x53,
}
const EXTENDED := {  # these send E0 first
	KEY_UP: 0x48, KEY_LEFT: 0x4b, KEY_RIGHT: 0x4d, KEY_DOWN: 0x50, KEY_HOME: 0x47, KEY_END: 0x4f, KEY_PAGEUP: 0x49,
	KEY_PAGEDOWN: 0x51, KEY_INSERT: 0x52, KEY_DELETE: 0x53, KEY_KP_ENTER: 0x1c, KEY_KP_DIVIDE: 0x35,
}

@onready var picture: TextureRect = $Picture
@onready var speaker: AudioStreamPlayer = $Speaker
@onready var message: Label = $Message

var _game: Object
var _texture: ImageTexture
var _buttons := 0
var _held := {}  # keys the game believes are down


func _ready() -> void:
	if not ClassDB.class_exists("OriginalGame"):
		return _fail("The game library for this system is missing. Build it with native/build.sh.")
	_game = ClassDB.instantiate("OriginalGame")
	var now := Time.get_datetime_dict_from_system()
	_game.set_clock(now.year, now.month, now.day, now.hour * 3600.0 + now.minute * 60.0 + now.second)
	_game.set_speed(GameData.setting("speed", 60.0))
	var error: String = _game.start(GameData.folder, GameData.cd, ProjectSettings.globalize_path("user://game"), true, GameData.setting("language", 0))
	if error:
		return _fail(error)
	var stream := AudioStreamGenerator.new()
	stream.mix_rate = SOUND_RATE
	stream.buffer_length = 0.12
	speaker.stream = stream
	speaker.play()
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN


func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if _game:
		_game.stop()
		_game.free()


func _fail(text: String) -> void:
	message.text = text
	message.show()
	picture.hide()


func _process(_delta: float) -> void:
	if _game == null:
		return
	if OS.is_debug_build():
		var lines: String = _game.take_log()
		if lines and "--log" in OS.get_cmdline_user_args():
			print(lines.strip_edges())
	var pixels: PackedByteArray = _game.take_picture()
	if pixels:
		show_picture(pixels, _game.picture_width(), _game.picture_height())
	_play(_game.take_sound())
	if not _game.is_running():
		var error: String = _game.get_error()
		if error.is_empty():
			get_tree().quit()  # the player chose Quit
			return
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_fail("The game stopped unexpectedly:\n" + error)
		_game.free()
		_game = null


func show_picture(pixels: PackedByteArray, width: int, height: int) -> void:
	var image := Image.create_from_data(width, height, false, Image.FORMAT_RGBA8, pixels)
	if _texture and _texture.get_size() == Vector2(width, height):
		_texture.update(image)
	else:
		_texture = ImageTexture.create_from_image(image)
		picture.texture = _texture


func _play(frames: PackedVector2Array) -> void:
	var playback := speaker.get_stream_playback() as AudioStreamGeneratorPlayback
	if playback == null or frames.is_empty():
		return
	# When the sound card of this computer runs a little slower than the game, the oldest sound is dropped.
	var room := playback.get_frames_available()
	playback.push_buffer(frames if frames.size() <= room else frames.slice(frames.size() - room))


func _input(event: InputEvent) -> void:
	if _game == null:
		return
	if event is InputEventMouse:
		if event is InputEventMouseButton:
			var bit := 1 if event.button_index == MOUSE_BUTTON_LEFT else 2 if event.button_index == MOUSE_BUTTON_RIGHT else 0
			_buttons = _buttons | bit if event.pressed else _buttons & ~bit
		var at := picture.get_global_transform().affine_inverse() * (event as InputEventMouse).position / picture.size
		_game.mouse(clampi(int(at.x * 640), 0, 639), clampi(int(at.y * 480), 0, 479), _buttons)
	elif event is InputEventKey:
		var key := event as InputEventKey
		if key.pressed and not key.echo and key.physical_keycode == KEY_ENTER and key.alt_pressed:
			var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
			return
		_key(key.physical_keycode, key.pressed)


func _key(code: Key, pressed: bool) -> void:
	if pressed:
		_held[code] = true
	else:
		_held.erase(code)
	var up := 0 if pressed else 0x80
	if SCANCODES.has(code):
		_game.key(SCANCODES[code] | up)
	elif EXTENDED.has(code):
		_game.key(0xe0)
		_game.key(EXTENDED[code] | up)


func _notification(what: int) -> void:
	if _game == null:
		return
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		# Their release goes to another window, for example Alt in Alt+Tab.
		for code: Key in _held.keys():
			_key(code, false)
		_game.set_paused(true)
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_game.set_paused(false)
