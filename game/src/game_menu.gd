extends CenterContainer
## The port's own menu over the game: F12, or Start on a controller.

signal closed
signal save_chosen
signal load_chosen
signal autosave_chosen(path: String)
signal quit_chosen

var _panel: Control  # the settings or the keys, over this menu
var _mode := 0


## mode is that of the runtime: what is going on in the game.
func open(has_quick_save: bool, mode := _mode) -> void:
	_mode = mode
	var column := _start_column()
	var first := _button(column, "Back to the game", closed.emit)
	if GameData.setting("save_anywhere", false):
		_button(column, "Quick save (Ctrl+S)", func() -> void:
			save_chosen.emit()
			closed.emit())
		_button(column, "Quick load (Ctrl+L)", func() -> void:
			load_chosen.emit()
			closed.emit()).disabled = not has_quick_save
	if Autosave.is_on():
		_button(column, "Load autosave", _show_autosaves.bind(has_quick_save)).disabled = Autosave.all().is_empty()
	_button(column, "Keys (Ctrl+H)", show_keys.bind(_mode, open.bind(has_quick_save)))
	_button(column, "Settings", _show_settings.bind(has_quick_save))
	_button(column, "Quit" if Autosave.is_on() else "Quit without saving", quit_chosen.emit)
	show()
	first.grab_focus.call_deferred()


func _show_autosaves(has_quick_save: bool) -> void:
	var column := _start_column()
	for save in Autosave.all():
		_button(column, Autosave.describe(save), func() -> void:
			autosave_chosen.emit(save.path)
			closed.emit())
	_button(column, "Back", open.bind(has_quick_save))
	(column.get_child(1) as Button).grab_focus.call_deferred()


## The list of keys. Ctrl+H opens it without the menu, and then it leads back to the game.
func show_keys(mode: int, back := closed.emit) -> void:
	for child in get_children():
		child.queue_free()
	show()
	_panel = KeyHelp.new(mode)
	get_parent().add_child(_panel)
	_panel.closed.connect(func() -> void:
		_close_panel()
		back.call())


## An empty menu with the title.
func _start_column() -> VBoxContainer:
	for child in get_children():
		child.queue_free()
	var column := HangingSigns.new()
	column.from_the_top = true
	column.custom_minimum_size.x = 250
	column.add_title(34)
	add_child(column)
	return column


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
		_close_panel()
		open(has_quick_save))


func _close_panel() -> void:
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
