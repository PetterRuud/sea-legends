class_name UpdatePage
extends Sheet
## What a newer version brings, on the start screen: put it in, skip it, or decide later. See updater.gd.

signal skipped

const STEPS := {download = "Downloading %s... %d%%", check = "Checking %s...", swap = "Putting %s in place..."}

var _updater: Updater
var _release: Dictionary
var _told := Label.new()
var _bar := ProgressBar.new()
var _go := TextButton.new()
var _skip := TextButton.new("", 16)
var _later := TextButton.new("", 16)
var _is_page := false  # the first button opens the page of the release
var _is_busy := false


func _init(updater: Updater, release: Dictionary) -> void:
	super(Vector2(438, 0), Vector2(48, 40))
	_updater = updater
	_release = release
	column.add_theme_constant_override("separation", 12)
	add_title("Sea Legends %s is out" % _release.version)
	_line("You have %s." % Updater.current_version())
	if _release.notes:
		_line("\n".join(_release.notes))
	_line("Your saves from the churches stay as they are. A quick save or an autosave may not fit the new version.", 12, Style.PALE)
	_told.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_told.add_theme_color_override("font_color", Style.RED)
	column.add_child(_told)
	_bar.show_percentage = false
	_bar.max_value = 1
	_bar.step = 0
	_bar.custom_minimum_size.y = 6
	column.add_child(_bar)
	var choices := VBoxContainer.new()
	choices.add_theme_constant_override("separation", 0)
	column.add_child(choices)
	for button: TextButton in [_go, _skip, _later]:
		button.custom_minimum_size.y = 34
		choices.add_child(button)
	_skip.text = "Skip this version"
	_go.pressed.connect(_start)
	_skip.pressed.connect(skipped.emit)
	_later.pressed.connect(_leave)
	_updater.progress.connect(_show_progress)
	_updater.failed.connect(_offer)
	_updater.installed.connect(_updater.restart)
	_offer(Updater.problem(_release))


func _line(text: String, size_ := 14, colour := Style.INK) -> void:
	var label := Label.new()
	label.text = text
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.add_theme_font_size_override("font_size", size_)
	label.add_theme_color_override("font_color", colour)
	column.add_child(label)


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
	_go.grab_focus.call_deferred()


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
		closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and _later.visible:
		get_viewport().set_input_as_handled()
		_leave()
