extends CenterContainer
## The port's own menu over the game: F12, or Start on a controller.

signal closed
signal save_chosen
signal load_chosen

var _panel: Control


func open(has_quick_save: bool) -> void:
	for child in get_children():
		child.queue_free()
	var frame := PanelContainer.new()
	var column := VBoxContainer.new()
	column.custom_minimum_size.x = 240
	column.add_theme_constant_override("separation", 10)
	frame.add_child(column)
	add_child(frame)
	var title := Label.new()
	title.text = "Sea Legends"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 30)
	title.add_theme_color_override("font_color", Color("f5cc75"))
	column.add_child(title)
	var first := _button(column, "Back to the game", closed.emit)
	if GameData.setting("save_anywhere", false):
		_button(column, "Quick save (Ctrl+S)", func() -> void:
			save_chosen.emit()
			closed.emit())
		_button(column, "Quick load (Ctrl+L)", func() -> void:
			load_chosen.emit()
			closed.emit()).disabled = not has_quick_save
	_button(column, "Settings", _show_settings.bind(has_quick_save))
	_button(column, "Quit without saving", get_tree().quit)
	show()
	first.grab_focus.call_deferred()


func _button(column: Control, text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.pressed.connect(action)
	column.add_child(button)
	return button


func _show_settings(has_quick_save: bool) -> void:
	_panel = SettingsPanel.new()
	get_parent().add_child(_panel)
	_panel.closed.connect(func() -> void:
		_close_settings()
		open(has_quick_save))


func _close_settings() -> void:
	if _panel:
		_panel.queue_free()
		_panel = null


## Escape, B or the menu key itself go one step back.
func _input(event: InputEvent) -> void:
	if not visible or _panel or not event.is_pressed() or event.is_echo():
		return
	if (event is InputEventKey and event.physical_keycode in [KEY_ESCAPE, KEY_F12]) or \
			(event is InputEventJoypadButton and event.button_index in [JOY_BUTTON_B, JOY_BUTTON_START]):
		get_viewport().set_input_as_handled()
		closed.emit()
