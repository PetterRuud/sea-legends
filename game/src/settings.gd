class_name SettingsPanel
extends PanelContainer
## The settings screen, used on the start screen and in the game. Everything is saved at once.

signal closed

## Keys that can be moved. The original's own key stays the name of the action.
const ACTIONS := {
	KEY_LEFT: "Turn left / step left", KEY_RIGHT: "Turn right / step right", KEY_UP: "More sail / cut up", KEY_DOWN: "Less sail / cut down",
	KEY_ALT: "Fire", KEY_SPACE: "Salvo", KEY_ENTER: "Next target", KEY_BACKSPACE: "Previous target", KEY_A: "Attack, confirm",
	KEY_H: "Aim at the hull", KEY_D: "Aim at the deck", KEY_M: "Aim at the masts", KEY_C: "Balls", KEY_S: "Shrapnel", KEY_B: "Bombs",
	KEY_F8: "Tactical map", KEY_TAB: "Time buster", KEY_F7: "Boatswain", KEY_F9: "Map", KEY_F10: "Main menu",
	KEY_F12: "Port menu",
}

var _keys := {}  # action -> its button
var _waiting := KEY_NONE  # the action that gets the next key


static func apply() -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(GameData.setting("volume", 1.0)))
	var full: bool = GameData.setting("fullscreen", false)
	if full != (DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if full else DisplayServer.WINDOW_MODE_WINDOWED)


## Which key of the original a pressed key stands for. KEY_NONE: none, because its action was moved elsewhere.
static func translate(code: Key, bindings: Dictionary) -> Key:
	var action: Variant = bindings.find_key(code)
	if action != null:
		return action
	return KEY_NONE if bindings.has(code) else code


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var background := StyleBoxFlat.new()
	background.bg_color = Color(0.11, 0.12, 0.15)
	background.set_content_margin_all(16)
	add_theme_stylebox_override("panel", background)
	var column := VBoxContainer.new()
	add_child(column)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.follow_focus = true
	column.add_child(scroll)
	var rows := VBoxContainer.new()
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(rows)

	var volume := HSlider.new()
	volume.max_value = 1.0
	volume.step = 0.05
	volume.value = GameData.setting("volume", 1.0)
	volume.value_changed.connect(func(v: float) -> void: _change("volume", v))
	_row(rows, "Volume", volume)
	_toggle(rows, "Full screen (Alt+Enter)", "fullscreen", false)
	_toggle(rows, "Smooth picture", "smooth", true)
	_toggle(rows, "Skip the introduction", "skip_intro", false)
	_toggle(rows, "Save anywhere (off: only in a church, as in the original)", "save_anywhere", false)

	var title := Label.new()
	title.text = "Keys"
	rows.add_child(title)
	for action: Key in ACTIONS:
		var button := Button.new()
		button.pressed.connect(_wait_for_key.bind(action))
		_keys[action] = button
		_row(rows, ACTIONS[action], button)
	var reset := Button.new()
	reset.text = "Original keys"
	reset.pressed.connect(func() -> void:
		GameData.save_setting("keys", {})
		_show_keys())
	rows.add_child(reset)
	_show_keys()

	var done := Button.new()
	done.text = "Done"
	done.pressed.connect(func() -> void: closed.emit())
	column.add_child(done)
	done.grab_focus.call_deferred()


func _row(parent: Control, text: String, control: Control) -> void:
	var row := HBoxContainer.new()
	var label := Label.new()
	label.text = text
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	control.custom_minimum_size.x = 150
	row.add_child(label)
	row.add_child(control)
	parent.add_child(row)


func _toggle(parent: Control, text: String, key: String, default: bool) -> void:
	var box := CheckButton.new()
	box.button_pressed = GameData.setting(key, default)
	box.toggled.connect(func(on: bool) -> void: _change(key, on))
	_row(parent, text, box)


func _change(key: String, value: Variant) -> void:
	GameData.save_setting(key, value)
	apply()


func _show_keys() -> void:
	var bindings: Dictionary = GameData.setting("keys", {})
	for action: Key in _keys:
		_keys[action].text = OS.get_keycode_string(bindings.get(action, action))


func _wait_for_key(action: Key) -> void:
	_show_keys()
	_waiting = action
	_keys[action].text = "Press a key..."


func _input(event: InputEvent) -> void:
	if _waiting == KEY_NONE or not event is InputEventKey or not event.pressed or event.echo:
		return
	get_viewport().set_input_as_handled()
	var code: Key = event.physical_keycode
	if code != KEY_ESCAPE:
		var bindings: Dictionary = GameData.setting("keys", {}).duplicate()
		# If another action has this key, the two change places.
		var had: Key = bindings.get(_waiting, _waiting)
		var other := translate(code, bindings)
		if ACTIONS.has(other) and other != _waiting:
			bindings[other] = had
		bindings[_waiting] = code
		for action: Key in bindings.keys():
			if bindings[action] == action:
				bindings.erase(action)
		GameData.save_setting("keys", bindings)
	_waiting = KEY_NONE
	_show_keys()
