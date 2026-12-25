extends Control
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
	var page := _start_page()
	var first := _add(page, "Back to the game", closed.emit)
	if GameData.setting("save_anywhere", false):
		_add(page, "Quick save (Ctrl+S)", func() -> void:
			save_chosen.emit()
			closed.emit())
		_add(page, "Quick load (Ctrl+L)", func() -> void:
			load_chosen.emit()
			closed.emit()).disabled = not has_quick_save
	if Autosave.is_on():
		_add(page, "Load autosave", _show_autosaves.bind(has_quick_save)).disabled = Autosave.all().is_empty()
	_add(page, "Keys (Ctrl+H)", show_keys.bind(_mode, open.bind(has_quick_save)))
	_add(page, "Settings", _show_settings.bind(has_quick_save))
	_add(page, "Quit" if Autosave.is_on() else "Quit without saving", quit_chosen.emit)
	show()
	first.grab_focus.call_deferred()


func _show_autosaves(has_quick_save: bool) -> void:
	var page := _start_page()
	for save in Autosave.all():
		_add(page, Autosave.describe(save), func() -> void:
			autosave_chosen.emit(save.path)
			closed.emit())
	_add(page, "Back", open.bind(has_quick_save))
	(page.column.get_child(0) as Button).grab_focus.call_deferred()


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


func _add(page: Sheet, text: String, action: Callable) -> TextButton:
	return page.add_choice(text, action, 21, 48)


## An empty menu.
func _start_page() -> Sheet:
	for child in get_children():
		child.queue_free()
	var page := Sheet.new(Vector2(290, 0), Vector2(36, 38))
	add_child(page)
	return page


func _show_settings(has_quick_save: bool) -> void:
	for child in get_children():
		child.queue_free()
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
