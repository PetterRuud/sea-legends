class_name Style
## How the port's own screens look: dark wood, brass and the lettering of the time.

const INK := Color("2b1a0e")
const WOOD := Color("3b2212")
const BRASS := Color("c89b4c")
const PAPER := Color("f2e3bd")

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
	var normal := _box(Color("56331b"), BRASS.darkened(0.45), 1)
	var hover := _box(Color("71451f"), BRASS, 1)
	var focus := _box(Color.TRANSPARENT, Color("ffe2a0"), 2)
	for type in ["Button", "OptionButton"]:
		_theme.set_stylebox("normal", type, normal)
		_theme.set_stylebox("hover", type, hover)
		_theme.set_stylebox("pressed", type, _box(WOOD.darkened(0.3), BRASS, 1))
		_theme.set_stylebox("disabled", type, _box(Color(WOOD, 0.5), Color(BRASS, 0.2), 1))
		_theme.set_stylebox("focus", type, focus)
		_theme.set_color("font_color", type, PAPER)
		_theme.set_color("font_hover_color", type, Color.WHITE)
		_theme.set_color("font_focus_color", type, Color.WHITE)
		_theme.set_color("font_disabled_color", type, Color(PAPER, 0.35))
	for state in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
		_theme.set_stylebox(state, "CheckButton", StyleBoxEmpty.new())
	_theme.set_stylebox("focus", "CheckButton", _box(Color.TRANSPARENT, Color("ffe2a0"), 1, 0))
	_theme.set_color("font_color", "Label", PAPER)
	_theme.set_stylebox("panel", "PanelContainer", panel())
	_theme.set_stylebox("panel", "PopupMenu", _box(WOOD, BRASS, 1))
	_theme.set_stylebox("hover", "PopupMenu", _box(Color("71451f"), BRASS, 0, 0))
	_theme.set_color("font_color", "PopupMenu", PAPER)
	_theme.set_stylebox("panel", "AcceptDialog", _box(WOOD, BRASS, 0, 8))
	_theme.set_stylebox("read_only", "TextEdit", _box(PAPER, BRASS, 1))
	_theme.set_color("font_readonly_color", "TextEdit", INK)
	_theme.set_font_size("font_size", "TextEdit", 14)
	# The pages of the settings.
	_theme.set_stylebox("panel", "TabContainer", _box(Color(0, 0, 0, 0.22), BRASS.darkened(0.4), 1, 10))
	_theme.set_stylebox("tab_selected", "TabContainer", _box(Color("71451f"), BRASS, 1))
	_theme.set_stylebox("tab_unselected", "TabContainer", normal)
	_theme.set_stylebox("tab_hovered", "TabContainer", hover)
	_theme.set_stylebox("tab_focus", "TabContainer", focus)
	_theme.set_color("font_selected_color", "TabContainer", Color.WHITE)
	_theme.set_color("font_unselected_color", "TabContainer", PAPER)
	_theme.set_color("font_hovered_color", "TabContainer", Color.WHITE)
	return _theme


## The board behind a menu.
static func panel() -> StyleBoxFlat:
	var box := _box(WOOD, BRASS, 2, 18)
	box.set_corner_radius_all(6)
	box.shadow_color = Color(0, 0, 0, 0.45)
	box.shadow_size = 10
	return box


static func _box(fill: Color, edge: Color, width: int, margin := 6) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = fill
	box.border_color = edge
	box.set_border_width_all(width)
	box.set_corner_radius_all(4)
	box.set_content_margin_all(margin)
	if margin == 6:
		box.content_margin_left = 12
		box.content_margin_right = 12
	return box
