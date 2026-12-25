class_name Sheet
extends Control
## A page of the port itself: a sheet of paper in the middle of the window, over what was there, a little darker. Everything on it is
## measured in points of the start screen. In the game it is as large in proportion to the window's height.

signal closed

var column := VBoxContainer.new()  # what is written on it
var _paper := PanelContainer.new()


func _init(size_ := Vector2.ZERO, margins := Vector2(42, 32)) -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = Style.theme()
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.28 if GameWindow.is_small else 0.4)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)
	_paper.custom_minimum_size = size_
	_paper.add_theme_stylebox_override("panel", SheetBox.new(margins))
	add_child(_paper)
	column.add_theme_constant_override("separation", 0)
	_paper.add_child(column)
	resized.connect(_place)
	_paper.minimum_size_changed.connect(_place)


func _place() -> void:
	var window := Vector2(GameWindow.START) if GameWindow.is_small else Vector2(4, 3) * GameWindow.START.y / 3
	var fits := size / window
	_paper.reset_size()
	_paper.scale = Vector2.ONE * minf(fits.x, fits.y)
	_paper.position = (size - _paper.size * _paper.scale) / 2


func add_title(text: String) -> void:
	var title := Label.new()
	title.text = text
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 21)
	column.add_child(title)


## A line that is chosen, in the middle of the sheet.
func add_choice(text: String, action: Callable, size_ := 19, high := 0.0) -> TextButton:
	var button := TextButton.new(text, size_)
	button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	button.custom_minimum_size = Vector2(200, high)
	button.pressed.connect(action)
	column.add_child(button)
	return button


## Escape, B or the key of the port menu go one step back.
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") or event.is_pressed() and not event.is_echo() and \
			(event is InputEventKey and event.physical_keycode == KEY_F12 or event is InputEventJoypadButton and event.button_index == JOY_BUTTON_START):
		get_viewport().set_input_as_handled()
		closed.emit()
