class_name Style
## How the port's own screens look: wooden signs in iron frames, and the lettering of the time.

const INK := Color("2b1a0e")
const WOOD := Color("3b2212")
const BRASS := Color("c89b4c")
const IRON := Color("5d564c")
const PAPER := Color("f7dfa0")
const TITLE := Color("f5cc75")
const LIT := Color(1.45, 1.35, 1.2)  # a sign that is pointed at
const DARK := Color(0.75, 0.75, 0.75)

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
	_theme.default_font_size = 18
	for type in ["Button", "OptionButton"]:
		_theme.set_stylebox("normal", type, SignBox.new())
		_theme.set_stylebox("hover", type, SignBox.new(LIT))
		_theme.set_stylebox("focus", type, SignBox.new(LIT))
		_theme.set_stylebox("pressed", type, SignBox.new(DARK))
		_theme.set_stylebox("disabled", type, SignBox.new(Color(0.55, 0.55, 0.55)))
		_theme.set_color("font_color", type, PAPER)
		for state in ["hover", "focus", "pressed", "hover_pressed"]:
			_theme.set_color("font_%s_color" % state, type, Color("fff6d8"))
		_theme.set_color("font_disabled_color", type, Color(PAPER, 0.35))
		_theme.set_color("font_outline_color", type, Color(INK, 0.85))
		_theme.set_constant("outline_size", type, 4)
	_theme.set_icon("arrow", "OptionButton", icon("arrow", Vector2i(12, 8)))
	_theme.set_constant("arrow_margin", "OptionButton", 12)
	for state in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
		_theme.set_stylebox(state, "CheckButton", StyleBoxEmpty.new())
	_theme.set_stylebox("focus", "CheckButton", _box(Color.TRANSPARENT, Color("ffe2a0"), 1, 0))
	_theme.set_icon("checked", "CheckButton", icon("switch_on", Vector2i(36, 18)))
	_theme.set_icon("unchecked", "CheckButton", icon("switch_off", Vector2i(36, 18)))
	_theme.set_stylebox("slider", "HSlider", _box(Color(0, 0, 0, 0.55), IRON, 1, 4))
	for area in ["grabber_area", "grabber_area_highlight"]:
		_theme.set_stylebox(area, "HSlider", _box(TITLE.darkened(0.35), IRON, 1, 4))
	for grabber in ["grabber", "grabber_highlight", "grabber_disabled"]:
		_theme.set_icon(grabber, "HSlider", icon("stud", Vector2i(18, 18)))
	_theme.set_color("font_color", "Label", PAPER)
	_theme.set_stylebox("panel", "PanelContainer", panel())
	_theme.set_stylebox("panel", "PopupMenu", _box(WOOD, IRON, 2))
	_theme.set_stylebox("hover", "PopupMenu", _box(Color("71451f"), IRON, 0, 0))
	_theme.set_color("font_color", "PopupMenu", PAPER)
	_theme.set_stylebox("panel", "AcceptDialog", _box(WOOD, IRON, 0, 8))
	_theme.set_stylebox("read_only", "TextEdit", _box(Color("f2e3bd"), IRON, 1))
	_theme.set_color("font_readonly_color", "TextEdit", INK)
	_theme.set_font_size("font_size", "TextEdit", 14)
	# The pages of the settings.
	_theme.set_stylebox("panel", "TabContainer", _box(Color(0, 0, 0, 0.28), Color(IRON, 0.8), 1, 10))
	_theme.set_stylebox("tab_selected", "TabContainer", SignBox.new(LIT, Vector2(14, 6)))
	_theme.set_stylebox("tab_unselected", "TabContainer", SignBox.new(DARK, Vector2(14, 6)))
	_theme.set_stylebox("tab_hovered", "TabContainer", SignBox.new(Color.WHITE, Vector2(14, 6)))
	_theme.set_stylebox("tab_focus", "TabContainer", _box(Color.TRANSPARENT, Color("ffe2a0"), 1))
	_theme.set_color("font_selected_color", "TabContainer", Color.WHITE)
	_theme.set_color("font_unselected_color", "TabContainer", PAPER)
	_theme.set_color("font_hovered_color", "TabContainer", Color.WHITE)
	return _theme


## The board behind a page.
static func panel() -> StyleBox:
	return SignBox.new(DARK, Vector2(20, 16), 0.45)


## A small picture, finer than the size it is shown at.
static func icon(name: String, size: Vector2i) -> Texture2D:
	var texture := ImageTexture.create_from_image((load("res://data/ui/%s.png" % name) as Texture2D).get_image())
	texture.set_size_override(size)
	return texture


static func _box(fill: Color, edge: Color, width: int, margin := 6) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = edge
	box.set_border_width_all(width)
	box.set_corner_radius_all(3)
	box.set_content_margin_all(margin)
	return box
