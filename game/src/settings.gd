class_name SettingsPanel
extends PanelContainer
## The settings screen, used on the start screen and in the game. Everything is saved at once.

signal closed

enum Look { SHARP, SMOOTH, ENHANCED, REPAINTED }

## Keys that can be moved. The original's own key stays the name of the action.
const ACTIONS := {
	KEY_LEFT: "Turn left / step left", KEY_RIGHT: "Turn right / step right", KEY_UP: "More sail / cut up", KEY_DOWN: "Less sail / cut down",
	KEY_ALT: "Fire", KEY_SPACE: "Salvo", KEY_ENTER: "Next target", KEY_BACKSPACE: "Previous target", KEY_A: "Attack, confirm",
	KEY_H: "Aim at the hull", KEY_D: "Aim at the deck", KEY_M: "Aim at the masts", KEY_C: "Balls", KEY_S: "Shrapnel", KEY_B: "Bombs",
	KEY_F8: "Tactical map", KEY_TAB: "Time buster", KEY_F7: "Boatswain", KEY_F9: "Map", KEY_F10: "Main menu",
	KEY_F12: "Port menu",
}

## Directions while fencing. The original wants the keypad for the diagonals. Action, then the key next to the others on every keyboard.
const FENCING := {
	KEY_KP_7: ["Up and left", KEY_Q], KEY_KP_8: ["Up", KEY_W], KEY_KP_9: ["Up and right", KEY_E],
	KEY_KP_4: ["Left", KEY_A], KEY_KP_6: ["Right", KEY_D],
	KEY_KP_1: ["Down and left", KEY_Z], KEY_KP_2: ["Down", KEY_X], KEY_KP_3: ["Down and right", KEY_C],
}

var _tabs: TabContainer
var _keys := {}  # action -> its button
var _waiting := KEY_NONE  # the action that gets the next key
var _group := "keys"  # and the setting it is in


static func apply() -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(GameData.setting("volume", 1.0)))
	Engine.max_fps = GameData.setting("frame_rate", 0)  # pictures a second; 0: one each time the screen shows one
	var full: bool = GameData.setting("fullscreen", false)
	if full != (DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if full else DisplayServer.WINDOW_MODE_WINDOWED)


## Makes the window as large as fits: a fixed size is too high for small screens and tiny on dense ones.
static func fit_window() -> void:
	var window := (Engine.get_main_loop() as SceneTree).root
	if window.mode != Window.MODE_WINDOWED or window.is_embedded():
		return
	var free := DisplayServer.screen_get_usable_rect(window.current_screen)
	var room := Vector2(free.size) * 0.85
	window.size = Vector2i(Vector2(4, 3) * floorf(minf(room.x / 4, room.y / 3)))
	window.position = free.position + (free.size - window.size) / 2


## Which key of the original a pressed key stands for. KEY_NONE: none, because its action was moved elsewhere.
static func translate(code: Key, bindings: Dictionary) -> Key:
	var action: Variant = bindings.find_key(code)
	if action != null:
		return action
	return KEY_NONE if bindings.has(code) else code


## The direction a key stands for while fencing, as a key of the keypad, or KEY_NONE.
static func fencing_key(code: Key, bindings: Dictionary) -> Key:
	for action: Key in FENCING:
		if bindings.get(action, FENCING[action][1]) == code:
			return action
	return KEY_NONE


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = Style.theme()
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_theme_stylebox_override("panel", Style.panel())
	var column := VBoxContainer.new()
	# On a wide screen the page stays in the middle.
	column.custom_minimum_size.x = 600
	column.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	column.add_theme_constant_override("separation", 10)
	add_child(column)
	_tabs = TabContainer.new()
	_tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(_tabs)

	var rows := _page("Picture")
	_toggle(rows, "Full screen (Alt+Enter)", "fullscreen", false)
	var rate := OptionButton.new()
	for text in ["Screen", "60"]:
		rate.add_item(text)
	rate.select(1 if GameData.setting("frame_rate", 0) else 0)
	rate.item_selected.connect(func(index: int) -> void: _change("frame_rate", 60 * index))
	_row(rows, "Frame rate (60: less heat, the battery lasts longer)", rate)
	var look := OptionButton.new()
	for text in ["Sharp", "Smooth", "Enhanced", "Repainted"]:  # in the order of Look
		look.add_item(text)
	look.set_item_disabled(Look.REPAINTED, RenderingServer.get_rendering_device() == null)  # needs a newer graphics card
	look.select(GameData.setting("look", Look.SHARP))
	look.item_selected.connect(func(index: int) -> void: _change("look", index))
	_row(rows, "Style of the picture", look)
	_toggle(rows, "New graphics (off: as in the original)", "new_graphics", false)
	_toggle(rows, "Wide sea battles on a wide screen", "wide_battles", true)
	_toggle(rows, "Fill the sides of a wide screen", "sides", false)

	rows = _page("Sound")
	var volume := HSlider.new()
	volume.max_value = 1.0
	volume.step = 0.05
	volume.value = GameData.setting("volume", 1.0)
	volume.value_changed.connect(func(v: float) -> void: _change("volume", v))
	_row(rows, "Volume", volume)
	_toggle(rows, "Speech and effects without hiss (off: as in the original)", "smooth_sound", false)
	_toggle(rows, "Subtitles in the cartoons (Untertitel, sous-titres)", "subtitles", false)

	rows = _page("Game")
	_toggle(rows, "Skip the introduction", "skip_intro", false)
	_toggle(rows, "Large fleets find new crew (off: as in the original)", "recruits", true)
	_toggle(rows, "Price notebook (off: as in the original)", "notes", true)
	_toggle(rows, "Crew and Pay in your captain's list (off: as in the original)", "crew_page", true)
	_toggle(rows, "Days left for the Indian treasure (off: as in the original)", "deadlines", true)
	_toggle(rows, "Correct mistakes that change how hard battles are (off: as in the original)", "battle_fixes", false)
	_toggle(rows, "Correct the trade of other ships, prices differ more (off: as in the original)", "trade_fix", false)
	_toggle(rows, "Save anywhere (off: only in a church, as in the original)", "save_anywhere", false)
	_toggle(rows, "Autosave: in towns, at sea and when you quit (off: as in the original)", "autosave", false)
	_toggle(rows, "Look for a new version when the start screen opens", "look_for_updates", true)

	rows = _page("Keys")
	for action: Key in ACTIONS:
		_key_row(rows, ACTIONS[action], "keys", action)

	rows = _page("Fencing")
	_heading(rows, "The arrows and the keypad always work too.")
	for action: Key in FENCING:
		_key_row(rows, FENCING[action][0], "fencing_keys", action)
	var reset := Button.new()
	reset.text = "Original keys"
	reset.pressed.connect(func() -> void:
		GameData.save_setting("keys", {})
		GameData.save_setting("fencing_keys", {})
		_show_keys())
	_show_keys()

	var done := Button.new()
	done.text = "Done"
	done.pressed.connect(func() -> void: closed.emit())
	var bottom := HBoxContainer.new()
	done.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bottom.add_child(reset)
	bottom.add_child(done)
	column.add_child(bottom)
	# Only where there are keys.
	reset.hide()
	_tabs.tab_changed.connect(func(tab: int) -> void: reset.visible = _tabs.get_tab_title(tab) in ["Keys", "Fencing"])
	done.grab_focus.call_deferred()


## A page of the settings, with a scroll bar when it is long. Returns where its rows go.
func _page(title: String) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	scroll.name = title
	scroll.follow_focus = true
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_tabs.add_child(scroll)
	var rows := VBoxContainer.new()
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	rows.add_theme_constant_override("separation", 6)
	scroll.add_child(rows)
	return rows


func _row(parent: Control, text: String, control: Control) -> void:
	var row := HBoxContainer.new()
	var label := Label.new()
	label.text = text
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	if control is not CheckButton:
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


func _heading(parent: Control, text: String) -> void:
	var title := Label.new()
	title.text = text
	parent.add_child(title)


func _key_row(parent: Control, text: String, group: String, action: Key) -> void:
	var button := Button.new()
	button.pressed.connect(_wait_for_key.bind(action, group))
	_keys[action] = button
	_row(parent, text, button)


## The key of an action when the player has not moved it.
static func _default(action: Key) -> Key:
	return FENCING[action][1] if FENCING.has(action) else action


## The key the player presses for an action, in words.
static func key_name(action: Key) -> String:
	var bindings: Dictionary = GameData.setting("fencing_keys" if FENCING.has(action) else "keys", {})
	return _printed(bindings.get(action, _default(action)))


## What is printed on a key. Keys are known by their place, and a letter may be elsewhere on this keyboard.
static func _printed(code: Key) -> String:
	if code >= KEY_A and code <= KEY_Z:
		code = DisplayServer.keyboard_get_label_from_physical(code)
	return OS.get_keycode_string(code)


func _show_keys() -> void:
	for action: Key in _keys:
		var bindings: Dictionary = GameData.setting("fencing_keys" if FENCING.has(action) else "keys", {})
		_keys[action].text = _printed(bindings.get(action, _default(action)))


func _wait_for_key(action: Key, group := "keys") -> void:
	_show_keys()
	_waiting = action
	_group = group
	_keys[action].text = "Press a key..."


func _input(event: InputEvent) -> void:
	if _waiting == KEY_NONE or not event is InputEventKey or not event.pressed or event.echo:
		return
	get_viewport().set_input_as_handled()
	var code: Key = event.physical_keycode
	if code != KEY_ESCAPE:
		var bindings: Dictionary = GameData.setting(_group, {}).duplicate()
		# If another action has this key, the two change places.
		var had: Key = bindings.get(_waiting, _default(_waiting))
		var other := fencing_key(code, bindings) if _group == "fencing_keys" else translate(code, bindings)
		if _keys.has(other) and other != _waiting:
			bindings[other] = had
		bindings[_waiting] = code
		for action: Key in bindings.keys():
			if bindings[action] == _default(action):
				bindings.erase(action)
		GameData.save_setting(_group, bindings)
	_waiting = KEY_NONE
	_show_keys()
