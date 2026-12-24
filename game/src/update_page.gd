class_name UpdatePage
extends PanelContainer
## What a newer version brings, on the start screen: put it in, skip it, or decide later. See updater.gd.

signal closed(skipped: bool)

const STEPS := {download = "Downloading %s... %d%%", check = "Checking %s...", swap = "Putting %s in place..."}

var _updater: Updater
var _release: Dictionary
var _column := VBoxContainer.new()
var _told := Label.new()
var _bar := ProgressBar.new()
var _go := Button.new()
var _skip := Button.new()
var _later := Button.new()
var _is_page := false  # the first button opens the page of the release
var _is_busy := false


func _init(updater: Updater, release: Dictionary) -> void:
	_updater = updater
	_release = release


func _ready() -> void:
	theme = Style.theme()
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_theme_stylebox_override("panel", SignBox.new(Color(0.75, 0.75, 0.75), Vector2(26, 22), 0.45))
	set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	grow_horizontal = Control.GROW_DIRECTION_BOTH
	grow_vertical = Control.GROW_DIRECTION_BOTH
	_column.custom_minimum_size.x = 430
	_column.add_theme_constant_override("separation", 10)
	add_child(_column)
	_line("Sea Legends %s is out" % _release.version, 26, Style.TITLE)
	_line("You have %s." % Updater.current_version(), 15)
	if _release.notes:
		_line("\n".join(_release.notes), 16)
	_line("Your saves from the churches stay as they are. A quick save or an autosave may not fit the new version.", 13)
	_told.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_told.add_theme_color_override("font_color", Style.TITLE)
	_told.add_theme_font_size_override("font_size", 15)
	_column.add_child(_told)
	_bar.show_percentage = false
	_bar.max_value = 1
	_bar.step = 0
	_bar.custom_minimum_size.y = 14
	_bar.add_theme_stylebox_override("background", Style.theme().get_stylebox("slider", "HSlider"))
	_bar.add_theme_stylebox_override("fill", Style.theme().get_stylebox("grabber_area", "HSlider"))
	_column.add_child(_bar)
	_column.add_child(_go)
	var row := HBoxContainer.new()
	_column.add_child(row)
	for button: Button in [_skip, _later]:
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(button)
	_skip.text = "Skip this version"
	_go.pressed.connect(_start)
	_skip.pressed.connect(func() -> void: closed.emit(true))
	_later.pressed.connect(_leave)
	_updater.progress.connect(_show_progress)
	_updater.failed.connect(_offer)
	_updater.installed.connect(_updater.restart)
	_offer(Updater.problem(_release))


func _line(text: String, size_: int, colour := Style.PAPER) -> void:
	var label := Label.new()
	label.text = text
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size", size_)
	label.add_theme_color_override("font_color", colour)
	_column.add_child(label)


## With a reason why it does not work from here, the page of the release is offered instead.
func _offer(why: String) -> void:
	_is_busy = false
	_is_page = not why.is_empty()
	_told.text = why
	_told.visible = _is_page
	_bar.hide()
	_go.text = "Open the download page" if _is_page else "Update and restart"
	_go.show()
	_skip.show()
	_later.text = "Later"
	_go.grab_focus()


func _start() -> void:
	if _is_page:
		OS.shell_open(_release.page)
		return
	_is_busy = true
	_go.hide()
	_skip.hide()
	_bar.show()
	_told.show()
	_later.text = "Stop"
	_later.grab_focus()
	_updater.install(_release)


func _show_progress(share: float, step: String) -> void:
	_bar.value = share
	_told.text = STEPS[step] % ([_release.version, roundi(share * 100)] if step == "download" else [_release.version])
	_later.visible = step == "download"


func _leave() -> void:
	if _is_busy:
		_updater.cancel()
		_offer("")
	else:
		closed.emit(false)


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and _later.visible:
		get_viewport().set_input_as_handled()
		_leave()
