class_name KeyHelp
extends CenterContainer
## Lists the keys of the game, with those the player has moved, and the buttons of a controller while one is connected.

signal closed

## Each page: columns of groups. A group is its title and its rows: what it does, the keys of the original, the controller.
## Numbers are keys, texts stay as they are. The order of the first three is that of the runtime's modes.
const PAGES := {
	"Towns and map": [
		[["Everywhere", [
			["Choose", ["Mouse"], "Left stick, A"],
			["Main menu", [KEY_F10], "Right shoulder"],
			["Map", [KEY_F9], "Y"],
			["Boatswain", [KEY_F7], "Left shoulder"],
			["Faster time at sea", [KEY_TAB], ""],
			["Back", ["Esc"], "B"],
			["Exit the game", ["Ctrl+X"], ""],
		]]],
		[["This port", [
			["Port menu", [KEY_F12], "Start"],
			["Keys", ["Ctrl+H"], ""],
			["Fast-forward", ["Ctrl+F"], "Right trigger"],
			["Quick save, load", ["Ctrl+S", ", ", "Ctrl+L"], ""],
			["Full screen", ["Alt+Enter"], ""],
		]]],
	],
	"Sea battle": [
		[["Sailing", [
			["Turn", [KEY_LEFT, ", ", KEY_RIGHT], "Left stick"],
			["More, less sail", [KEY_UP, ", ", KEY_DOWN], "Left stick"],
			["Faster time", [KEY_TAB], ""],
			["Leave the battle", ["Esc"], "Back"],
		]], ["Guns", [
			["Fire", [KEY_ALT], "A"],
			["Salvo", [KEY_SPACE], "B"],
			["Next, previous target", [KEY_ENTER, ", ", KEY_BACKSPACE], "Shoulders"],
			["Aim at hull, deck, masts", [KEY_H, ", ", KEY_D, ", ", KEY_M], "D-pad"],
			["Balls, shrapnel, bombs", [KEY_C, ", ", KEY_S, ", ", KEY_B], "D-pad down"],
		]]],
		[["Looking", [
			["Look around", ["Ctrl+arrows"], "Right stick"],
			["Other views", ["F1 - F6"], "Press stick"],
			["Tactical map", [KEY_F8], "Y"],
		]], ["Hold to see (with Ctrl: keep)", [
			["Wind and speed", ["1"], ""],
			["Your ship", ["2"], ""],
			["The target", ["3"], ""],
			["Depth of the water", ["4"], ""],
		]], ["Boats and boarding", [
			["Attack, transfer, confirm", [KEY_A], "X"],
			["Hero's boat", ["Shift+", KEY_B], ""],
			["Boat to attack a fort", ["Shift+", KEY_L], ""],
		]]],
	],
	"Fencing": [
		[["Attack", [
			["Step forward", ["Left, ", KEY_KP_4], "Left"],
			["Upper cut", ["Up, ", KEY_KP_8], "Up"],
			["Lower cut", ["Down, ", KEY_KP_2], "Down"],
			["Upper thrust", ["Keypad 7, ", KEY_KP_7], "Up and left"],
			["Lower thrust", ["Keypad 1, ", KEY_KP_1], "Down and left"],
		]]],
		[["Defence", [
			["Step back", ["Right, ", KEY_KP_6], "Right"],
			["Upper guard", ["Keypad 9, ", KEY_KP_9], "Up and right"],
			["Lower guard", ["Keypad 3, ", KEY_KP_3], "Down and right"],
		]]],
	],
}

var tabs: TabContainer


## Opens on the page for what is going on: the mode of the runtime.
func _init(mode := 0, with_pad := not Input.get_connected_joypads().is_empty()) -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = Style.theme()
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var frame := PanelContainer.new()
	var board := Style.panel()
	board.set_content_margin_all(12)
	frame.add_theme_stylebox_override("panel", board)
	add_child(frame)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	frame.add_child(column)
	tabs = TabContainer.new()
	column.add_child(tabs)
	for title: String in PAGES:
		tabs.add_child(_page(title, with_pad))
	tabs.current_tab = clampi(mode, 0, PAGES.size() - 1)
	var done := Button.new()
	done.text = "Back"
	done.pressed.connect(closed.emit)
	column.add_child(done)
	done.ready.connect(func() -> void: done.grab_focus.call_deferred())


## The words for the keys of a row, as the player has set them.
static func keys_of(row: Array) -> String:
	var text := ""
	for part: Variant in row[1]:
		text += part if part is String else SettingsPanel.key_name(part)
	return text


static func shown(row: Array) -> bool:
	return row[0] != "Quick save, load" or GameData.setting("save_anywhere", false)


func _page(title: String, with_pad: bool) -> Control:
	var page := HBoxContainer.new()
	var size := 13 if with_pad else 14  # three columns must fit in 640 pixels
	page.name = title
	page.add_theme_constant_override("separation", 14 if with_pad else 24)
	for groups: Array in PAGES[title]:
		var side := VBoxContainer.new()
		side.custom_minimum_size.x = 240 if with_pad else 272
		page.add_child(side)
		for group: Array in groups:
			side.add_child(_label(group[0], Style.TITLE, 17))
			var grid := GridContainer.new()
			grid.columns = 3 if with_pad else 2
			grid.add_theme_constant_override("v_separation", 1)
			grid.add_theme_constant_override("h_separation", 8 if with_pad else 10)
			side.add_child(grid)
			for row: Array in group[1]:
				if not shown(row):
					continue
				var what := _label(row[0], Style.PAPER, size)
				what.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				grid.add_child(what)
				grid.add_child(_label(keys_of(row), Color.WHITE, size))
				if with_pad:
					grid.add_child(_label(row[2], Style.TITLE, size))
	return page


static func _label(text: String, colour: Color, size: int) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_color_override("font_color", colour)
	label.add_theme_font_size_override("font_size", size)
	return label


func _input(event: InputEvent) -> void:
	if not event.is_pressed() or event.is_echo():
		return
	var key := event as InputEventKey
	var pad := event as InputEventJoypadButton
	if (key and (key.physical_keycode in [KEY_ESCAPE, KEY_F12] or key.ctrl_pressed and key.physical_keycode == KEY_H)) or \
			(pad and pad.button_index in [JOY_BUTTON_B, JOY_BUTTON_START]):
		get_viewport().set_input_as_handled()
		closed.emit()
		return
	var step := int(event.is_action("ui_right") or (pad and pad.button_index == JOY_BUTTON_RIGHT_SHOULDER)) - \
			int(event.is_action("ui_left") or (pad and pad.button_index == JOY_BUTTON_LEFT_SHOULDER))
	if step:
		get_viewport().set_input_as_handled()
		tabs.current_tab = posmod(tabs.current_tab + step, tabs.get_tab_count())
