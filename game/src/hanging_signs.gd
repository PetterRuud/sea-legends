class_name HangingSigns
extends VBoxContainer
## A menu of signs that hang below each other on chains.

const CHAIN := preload("res://data/ui/chain.png")
const GAP := 11
const LINK := Vector2(12, 14)

var from_the_top := false  # with chains up to the edge of the screen


func _init() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_theme_constant_override("separation", GAP)
	sort_children.connect(queue_redraw)


## The first sign, with the name of the game.
func add_title(size: int) -> void:
	var board := PanelContainer.new()
	board.add_theme_stylebox_override("panel", SignBox.new(Color.WHITE, Vector2(10, 8), 0.36))
	var title := Label.new()
	title.text = "Sea Legends"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", size)
	title.add_theme_color_override("font_color", Style.TITLE)
	title.add_theme_color_override("font_outline_color", Style.INK)
	title.add_theme_constant_override("outline_size", 6)
	board.add_child(title)
	add_child(board)
	move_child(board, 0)


func _draw() -> void:
	var above: Control
	for child: Control in get_children():
		if not child.visible:
			continue
		if above:
			_chains(above.position.y + above.size.y, child.position.y)
		elif from_the_top:
			_chains(-global_position.y, child.position.y)
		above = child


func _chains(top: float, bottom: float) -> void:
	var links := maxi(1, roundi((bottom - top) / (LINK.y - 3)))
	var step := (bottom - top) / links
	for i in links:
		for x: float in [size.x * 0.157, size.x * 0.852]:
			draw_texture_rect(CHAIN, Rect2(Vector2(x - LINK.x / 2, top + i * step - 1.5), Vector2(LINK.x, step + 3)), false)
