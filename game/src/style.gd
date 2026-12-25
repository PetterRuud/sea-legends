class_name Style
## How the port's own pages look: ink on a sheet of old paper, in the lettering of the time.

const INK := Color("3a1e0e")
const RED := Color("962212")  # what is chosen, and what can be changed
const PALE := Color("7e6242")
const PAPER := Color("f7dfa0")  # words on a picture

static var _theme: Theme
static var _font: FontVariation


## The one font of the port, for its own screens and for the original's text.
static func font() -> Font:
	if _font == null:
		_font = FontVariation.new()
		_font.base_font = load("res://data/josefin_slab.ttf")
		_font.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): 700}
	return _font


static func theme() -> Theme:
	if _theme:
		return _theme
	_theme = Theme.new()
	_theme.default_font = font()
	_theme.default_font_size = 14
	_theme.set_color("font_color", "Label", INK)
	_theme.set_stylebox("panel", "TooltipPanel", _box(Color("f2e3bd"), INK, 1, 6))
	_theme.set_color("font_color", "TooltipLabel", INK)
	_theme.set_color("default_color", "RichTextLabel", INK)
	_theme.set_stylebox("focus", "RichTextLabel", StyleBoxEmpty.new())
	# The pages of the settings and the keys: a line under their names, the open one red.
	var line := _line(Color(PALE, 0.75), SIDE_TOP, 1)
	line.content_margin_top = 8
	_theme.set_stylebox("panel", "TabContainer", line)
	var open := _line(RED, SIDE_BOTTOM, 2)
	for state in ["selected", "unselected", "hovered", "focus"]:
		var box: StyleBox = open if state == "selected" else _box(Color(RED, 0.1), RED, 0, 0) if state == "focus" else StyleBoxEmpty.new()
		box.content_margin_left = 17
		box.content_margin_right = 17
		box.content_margin_top = 4
		box.content_margin_bottom = 6
		_theme.set_stylebox("tab_" + state, "TabContainer", box)
	_theme.set_stylebox("tabbar_background", "TabContainer", StyleBoxEmpty.new())
	_theme.set_font_size("font_size", "TabContainer", 13)
	_theme.set_constant("side_margin", "TabContainer", 0)
	_theme.set_color("font_selected_color", "TabContainer", RED)
	_theme.set_color("font_unselected_color", "TabContainer", INK)
	_theme.set_color("font_hovered_color", "TabContainer", RED)
	_theme.set_stylebox("scroll", "VScrollBar", _bar(Color(PALE, 0.3)))
	_theme.set_stylebox("scroll_focus", "VScrollBar", _bar(Color(PALE, 0.3)))
	for state in ["grabber", "grabber_highlight", "grabber_pressed"]:
		_theme.set_stylebox(state, "VScrollBar", _bar(Color(RED, 0.8 if state == "grabber" else 1.0)))
	_theme.set_stylebox("slider", "HSlider", _bar(Color(PALE, 0.45)))
	for area in ["grabber_area", "grabber_area_highlight"]:
		_theme.set_stylebox(area, "HSlider", _bar(Color(RED, 0.8)))
	for grabber in ["grabber", "grabber_highlight", "grabber_disabled"]:
		_theme.set_icon(grabber, "HSlider", mark(RED if grabber == "grabber" else RED.lightened(0.15)))
	_theme.set_stylebox("background", "ProgressBar", _bar(Color(PALE, 0.3)))
	_theme.set_stylebox("fill", "ProgressBar", _bar(RED))
	return _theme


static func _box(fill: Color, edge: Color, width: int, margin: float) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = edge
	box.set_border_width_all(width)
	box.set_content_margin_all(margin)
	return box


static func _line(colour: Color, side: Side, width: int) -> StyleBoxFlat:
	var box := _box(Color.TRANSPARENT, colour, 0, 0)
	box.set_border_width(side, width)
	return box


## Something thin with round ends, six points wide.
static func _bar(colour: Color) -> StyleBoxFlat:
	var box := _box(colour, colour, 0, 3)
	box.set_corner_radius_all(3)
	return box


## A knob, or a stud (a square on its corner), with smooth edges at every size.
static func mark(colour: Color, is_stud := false) -> Texture2D:
	var image := Image.create_empty(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			var at := Vector2(x - 31.5, y - 31.5)
			image.set_pixel(x, y, Color(colour, clampf(31.5 - at.length() if not is_stud else (31.0 - absf(at.x) - absf(at.y)) * 0.7, 0, 1)))
	image.generate_mipmaps()
	var texture := ImageTexture.create_from_image(image)
	texture.set_size_override(Vector2i(14, 14))
	return texture
