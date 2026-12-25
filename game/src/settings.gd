class_name SettingsPanel
extends Sheet
## The settings, on the start screen and in the game. Everything is saved at once.

signal folder_wanted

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
var _keys := {}  # action -> its row
var _waiting := KEY_NONE  # the action that gets the next key
var _group := "keys"  # and the setting it is in


static func apply() -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(GameData.setting("volume", 1.0)))
	Engine.max_fps = GameData.setting("frame_rate", 0)  # pictures a second; 0: one each time the screen shows one
	if GameWindow.is_small:
		return
	var full := is_full()
	if full != (DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN):
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if full else DisplayServer.WINDOW_MODE_WINDOWED)


static func is_full() -> bool:
	return RecompLauncher.big_picture or GameData.setting("fullscreen", false)


static func set_full(on: bool) -> void:
	RecompLauncher.big_picture = false
	GameData.save_setting("fullscreen", on)
	apply()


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


func _init() -> void:
	super(Vector2(438, 580))
	add_title("Settings")
	_tabs = TabContainer.new()
	_tabs.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_tabs.tab_alignment = TabBar.ALIGNMENT_CENTER
	column.add_child(_tabs)

	var rows := _page("Picture")
	_choice(rows, "Full screen", ["Off", "On"], int(is_full()), func(index: int) -> void: set_full(index == 1), "In the game also Alt+Enter.")
	var rate := _choice(rows, "Frame rate", ["Screen", "60"], 1 if GameData.setting("frame_rate", 0) else 0,
			func(index: int) -> void: _change("frame_rate", 60 * index), "Screen: as many pictures as your screen shows. 60: less heat, and the battery lasts longer.")
	var looks := ["Sharp", "Smooth", "Enhanced", "Repainted"]  # in the order of Look
	if RenderingServer.get_rendering_device() == null:
		looks.pop_back()  # needs a newer graphics card
	_choice(rows, "Style of the picture", looks, mini(GameData.setting("look", Look.SHARP), looks.size() - 1), func(index: int) -> void: _change("look", index))
	_toggle(rows, "New graphics", "new_graphics", false, "Off: as in the original.")
	_toggle(rows, "Wide sea battles", "wide_battles", true, "On a wide screen you see more to both sides.")
	_toggle(rows, "Fill the sides of a wide screen", "sides", false)

	rows = _page("Sound")
	_slider(rows, "Volume", "volume", 1.0)
	_toggle(rows, "Speech and effects without hiss", "smooth_sound", false, "Off: as in the original.")
	_toggle(rows, "Subtitles in the cartoons", "subtitles", false, "Untertitel, sous-titres")

	rows = _page("Game")
	if GameWindow.is_small and GameData.folder:  # both count when the game starts
		if GameData.cd:  # the other languages are only there
			_choice(rows, "Language", ["English", "Deutsch", "Français"], GameData.setting("language", 0), func(index: int) -> void: GameData.save_setting("language", index))
		var folder := _row(rows, "Game folder", GameData.folder)
		folder.show_value("Change...")
		folder.pressed.connect(folder_wanted.emit)
	_toggle(rows, "Skip the introduction", "skip_intro", false)
	_toggle(rows, "Save anywhere", "save_anywhere", false, "Off: only in a church, as in the original.")
	_toggle(rows, "Autosave", "autosave", false, "In towns, at sea and when you quit.")
	if not RecompLauncher.is_here:  # which looks itself
		_toggle(rows, "Look for a new version", "look_for_updates", true, "When the start screen opens.")
	_heading(rows, "Added to the original")
	_toggle(rows, "Price notebook", "notes", true)
	_toggle(rows, "Crew and Pay", "crew_page", true, "In your captain's list.")
	_toggle(rows, "Days left for the treasure", "deadlines", true, "How long the Indian treasure can still be found.")
	_toggle(rows, "Large fleets find new crew", "recruits", true)
	_heading(rows, "Corrected in the original")
	_toggle(rows, "Ships do not get stuck", "contact", true, "They slide off each other and give way in battles.")
	_toggle(rows, "Difficulty of battles", "battle_fixes", false, "Corrects mistakes that change how hard battles are.")
	_toggle(rows, "Trade of other ships", "trade_fix", false, "Corrects their trade; prices differ more.")

	rows = _page("Keys")
	for action: Key in ACTIONS:
		_key_row(rows, ACTIONS[action], "keys", action)
	_reset_row(rows, "keys")

	rows = _page("Fencing")
	var note := _label("The arrows and the keypad always work too.", 12.5, Style.PALE)
	note.custom_minimum_size.y = 27
	note.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	rows.add_child(note)
	for action: Key in FENCING:
		_key_row(rows, FENCING[action][0], "fencing_keys", action)
	_reset_row(rows, "fencing_keys")
	_show_keys()

	add_choice("Done", closed.emit, 19, 50).grab_focus.call_deferred()


## A page of the settings, with a scroll bar when it is long. Returns where its rows go.
func _page(title: String) -> VBoxContainer:
	var scroll := ScrollContainer.new()
	scroll.name = title
	scroll.follow_focus = true
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_tabs.add_child(scroll)
	var beside := MarginContainer.new()  # the scroll bar
	beside.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	beside.add_theme_constant_override("margin_right", 10)
	scroll.add_child(beside)
	var bar := scroll.get_v_scroll_bar()
	bar.visibility_changed.connect(func() -> void: beside.add_theme_constant_override("margin_right", 10 if bar.visible else 0))
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 0)
	beside.add_child(rows)
	return rows


func _row(rows: Control, text: String, why := "") -> SettingRow:
	var row := SettingRow.new(text, why)
	rows.add_child(row)
	return row


func _choice(rows: Control, text: String, names: Array, at: int, change: Callable, why := "") -> SettingRow:
	var row := _row(rows, text, why)
	var index := [at]
	row.show_value(names[at], names[at] == "Off")
	row.turned.connect(func(by: int) -> void:
		index[0] = posmod(index[0] + by, names.size())
		row.show_value(names[index[0]], names[index[0]] == "Off")
		change.call(index[0]))
	return row


func _toggle(rows: Control, text: String, key: String, default: bool, why := "") -> void:
	_choice(rows, text, ["Off", "On"], int(GameData.setting(key, default)), func(index: int) -> void: _change(key, index == 1), why)


func _slider(rows: Control, text: String, key: String, default: float) -> void:
	var row := HBoxContainer.new()
	row.custom_minimum_size.y = 27
	rows.add_child(row)
	var label := _label(text, 14, Style.INK)
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(label)
	var slider := HSlider.new()
	slider.custom_minimum_size.x = 130
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	slider.max_value = 1.0
	slider.step = 0.05
	slider.value = GameData.setting(key, default)
	slider.value_changed.connect(func(v: float) -> void: _change(key, v))
	slider.focus_entered.connect(label.add_theme_color_override.bind("font_color", Style.RED))
	slider.focus_exited.connect(label.add_theme_color_override.bind("font_color", Style.INK))
	slider.mouse_entered.connect(slider.grab_focus)
	row.add_child(slider)


func _change(key: String, value: Variant) -> void:
	GameData.save_setting(key, value)
	apply()


func _heading(rows: Control, text: String) -> void:
	var title := _label(text, 12.5, Style.RED)
	title.custom_minimum_size.y = 29
	title.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	var line := Style._line(Color(Style.RED, 0.47), SIDE_BOTTOM, 1)
	line.content_margin_bottom = 3
	title.add_theme_stylebox_override("normal", line)
	rows.add_child(title)


func _label(text: String, size_: float, colour: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", roundi(size_))
	label.add_theme_color_override("font_color", colour)
	return label


func _key_row(rows: Control, text: String, group: String, action: Key) -> void:
	_keys[action] = _row(rows, text)
	_keys[action].pressed.connect(_wait_for_key.bind(action, group))


func _reset_row(rows: Control, group: String) -> void:
	_row(rows, "Original keys").pressed.connect(func() -> void:
		GameData.save_setting(group, {})
		_show_keys())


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
		_keys[action].show_value(_printed(bindings.get(action, _default(action))))


func _wait_for_key(action: Key, group := "keys") -> void:
	_show_keys()
	_waiting = action
	_group = group
	_keys[action].show_value("Press a key...", true)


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
