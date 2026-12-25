class_name TextButton
extends Button
## A line that is only text. The chosen one has another colour and stands between two studs: ink on paper, or gold on a picture.

const GOLD := Color("f7d68c")
const LIT := Color("fff6d8")
const STUD := Color("f5be5a")
const EDGE := Color("28120a")

var studs := 5.0  # half their height; 0: none
var _is_gold := false

static var _marks := {}


func _init(text_ := "", size_ := 19, is_gold := false) -> void:
	text = text_
	_is_gold = is_gold
	for state in ["normal", "hover", "focus", "pressed", "hover_pressed", "disabled"]:
		add_theme_stylebox_override(state, StyleBoxEmpty.new())
	add_theme_font_size_override("font_size", size_)
	add_theme_color_override("font_color", GOLD if is_gold else Style.INK)
	add_theme_color_override("font_disabled_color", Color(Style.PALE, 0.6))
	for state in ["hover", "focus", "pressed", "hover_pressed"]:
		add_theme_color_override("font_%s_color" % state, LIT if is_gold else Style.RED)
	if is_gold:
		add_theme_color_override("font_outline_color", EDGE)
		add_theme_constant_override("outline_size", maxi(4, size_ / 4))
	mouse_entered.connect(func() -> void:  # so that never two lines are lit
		if not disabled:
			grab_focus())


func _draw() -> void:
	if studs == 0 or not has_focus():
		return
	if _marks.is_empty():
		_marks = {ink = Style.mark(Style.RED, true), gold = Style.mark(STUD, true), edge = Style.mark(EDGE, true)}
	var half := get_theme_font("font").get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, get_theme_font_size("font_size")).x / 2 + studs * 4
	for side: float in [-1, 1]:
		var at := size / 2 + Vector2(side * half, 0)
		if _is_gold:
			draw_texture_rect(_marks.edge, Rect2(at, Vector2.ZERO).grow(studs + 1.5), false)
		draw_texture_rect(_marks.gold if _is_gold else _marks.ink, Rect2(at, Vector2.ZERO).grow(studs), false)
