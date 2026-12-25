class_name SettingRow
extends TextButton
## A line of the settings: what it is at the left, how it is set at the right. Choosing it, or right and left, changes it.

signal turned(by: int)

var _value := Label.new()


func _init(text_: String, why := "") -> void:
	super(text_, 14)
	studs = 0
	tooltip_text = why
	alignment = HORIZONTAL_ALIGNMENT_LEFT
	custom_minimum_size.y = 27
	_value.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_value.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	add_child(_value)
	pressed.connect(turned.emit.bind(1))


## off: that it is switched off is written paler.
func show_value(value: String, off := false) -> void:
	_value.text = value
	_value.add_theme_color_override("font_color", Style.PALE if off else Style.RED)


func value() -> String:
	return _value.text


func _gui_input(event: InputEvent) -> void:
	var by := int(event.is_action_pressed("ui_right", true)) - int(event.is_action_pressed("ui_left", true))
	if by and turned.get_connections().size() > 0:
		accept_event()
		turned.emit(by)
