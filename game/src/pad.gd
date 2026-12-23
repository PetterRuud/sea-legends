extends Node
## Plays the game with a controller, by pressing the original's keys and moving its pointer. The parent is game.gd.
## Buttons are named by position: A is the bottom one.

const DEAD := 0.35
const POINTER_SPEED := 420.0  # pixels of the 640x480 picture per second
const COMMON := {JOY_BUTTON_BACK: KEY_ESCAPE}
const SCENE := {
	JOY_BUTTON_B: KEY_ESCAPE, JOY_BUTTON_X: KEY_ENTER, JOY_BUTTON_Y: KEY_F9, JOY_BUTTON_LEFT_SHOULDER: KEY_F7, JOY_BUTTON_RIGHT_SHOULDER: KEY_F10,
	JOY_BUTTON_DPAD_UP: KEY_UP, JOY_BUTTON_DPAD_DOWN: KEY_DOWN, JOY_BUTTON_DPAD_LEFT: KEY_LEFT, JOY_BUTTON_DPAD_RIGHT: KEY_RIGHT,
}
const BATTLE := {
	JOY_BUTTON_A: KEY_ALT, JOY_BUTTON_B: KEY_SPACE, JOY_BUTTON_X: KEY_A, JOY_BUTTON_Y: KEY_F8,
	JOY_BUTTON_LEFT_SHOULDER: KEY_BACKSPACE, JOY_BUTTON_RIGHT_SHOULDER: KEY_ENTER,
	JOY_BUTTON_DPAD_UP: KEY_H, JOY_BUTTON_DPAD_LEFT: KEY_M, JOY_BUTTON_DPAD_RIGHT: KEY_D,
}
const SHOT := [KEY_C, KEY_S, KEY_B]  # balls, shrapnel, bombs: D-pad down goes through them
const VIEWS := [KEY_F1, KEY_F2, KEY_F3, KEY_F4, KEY_F5, KEY_F6]  # so does pressing the right stick
## Fencing: row and column of the keypad for each direction of the stick.
const KEYPAD := [[KEY_KP_7, KEY_KP_8, KEY_KP_9], [KEY_KP_4, KEY_NONE, KEY_KP_6], [KEY_KP_1, KEY_KP_2, KEY_KP_3]]

var _held := {}  # keys this controller holds down
var _shot := 0
var _view := 0
var _ignored := {}  # buttons still down from closing a menu
var _was := {}  # buttons that were down, for those that count presses


## Call once per frame. mode is that of the runtime: 0 scenes, 1 battle, 2 fencing.
func update(mode: int, delta: float) -> void:
	var want := {}
	var pads := Input.get_connected_joypads()
	if not pads.is_empty():
		_read(pads[0], mode, delta, want)
	for code: Key in _held:
		if not want.has(code):
			get_parent().send_key(code, false)
	for code: Key in want:
		if not _held.has(code):
			get_parent().send_key(code, true)
	_held = want


func _read(pad: int, mode: int, delta: float, want: Dictionary) -> void:
	var left := _stick(pad, JOY_AXIS_LEFT_X)
	var right := _stick(pad, JOY_AXIS_RIGHT_X)
	get_parent().hold_fast(Input.get_joy_axis(pad, JOY_AXIS_TRIGGER_RIGHT) > 0.5)
	var buttons := COMMON.duplicate()
	match mode:
		0:
			buttons.merge(SCENE)
			if left:
				get_parent().move_pointer(left * left.length() * POINTER_SPEED * delta)
			_click(pad)
		1:
			buttons.merge(BATTLE)
			_arrows(left, want)
			if right:
				want[KEY_CTRL] = true
				_arrows(right, want)
			if _pressed(pad, JOY_BUTTON_DPAD_DOWN):
				_shot = (_shot + 1) % SHOT.size()
				want[SHOT[_shot]] = true
			if _pressed(pad, JOY_BUTTON_RIGHT_STICK):
				_view = (_view + 1) % VIEWS.size()
				want[VIEWS[_view]] = true
		2:
			var way := Vector2i(left.sign() if left.length() > DEAD else Vector2.ZERO)
			if left:  # eight directions, 45 degrees each
				var eighth := posmod(roundi(left.angle() / (PI / 4)), 8)
				way = Vector2i(Vector2.from_angle(eighth * PI / 4).snapped(Vector2.ONE))
			way += Vector2i(int(_down(pad, JOY_BUTTON_DPAD_RIGHT)) - int(_down(pad, JOY_BUTTON_DPAD_LEFT)),
				int(_down(pad, JOY_BUTTON_DPAD_DOWN)) - int(_down(pad, JOY_BUTTON_DPAD_UP)))
			way = way.clampi(-1, 1)
			if way:
				want[KEYPAD[way.y + 1][way.x + 1]] = true
	for button: JoyButton in buttons:
		if _down(pad, button):
			want[buttons[button]] = true


## The button that closed a menu must not also fire a gun.
func wait_for_release() -> void:
	for pad in Input.get_connected_joypads().slice(0, 1):
		for button in JOY_BUTTON_SDL_MAX:
			if Input.is_joy_button_pressed(pad, button):
				_ignored[button] = true


func _down(pad: int, button: JoyButton) -> bool:
	var down := Input.is_joy_button_pressed(pad, button)
	if not down:
		_ignored.erase(button)
	return down and not _ignored.has(button)


func _stick(pad: int, axis: JoyAxis) -> Vector2:
	var v := Vector2(Input.get_joy_axis(pad, axis), Input.get_joy_axis(pad, (axis + 1) as JoyAxis))
	return v.limit_length() if v.length() > DEAD else Vector2.ZERO


func _arrows(v: Vector2, want: Dictionary) -> void:
	if absf(v.x) > DEAD:
		want[KEY_RIGHT if v.x > 0 else KEY_LEFT] = true
	if absf(v.y) > DEAD:
		want[KEY_DOWN if v.y > 0 else KEY_UP] = true


func _click(pad: int) -> void:
	var down := _down(pad, JOY_BUTTON_A)
	if down != _was.get(JOY_BUTTON_A, false):
		_was[JOY_BUTTON_A] = down
		get_parent().click(down)


func _pressed(pad: int, button: JoyButton) -> bool:
	var down := _down(pad, button)
	var new: bool = down and not _was.get(button, false)
	_was[button] = down
	return new
