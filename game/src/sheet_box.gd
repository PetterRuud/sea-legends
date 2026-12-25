class_name SheetBox
extends StyleBox
## A sheet of paper with worn edges and its shadow, at any size (art/sheet.py).

const UPRIGHT := preload("res://data/ui/sheet.webp")
const BROAD := preload("res://data/ui/sheet_broad.webp")
const PAD := 50.0  # pixels around the sheet, for the shadow


func _init(margins: Vector2) -> void:
	content_margin_left = margins.x
	content_margin_right = margins.x
	content_margin_top = margins.y
	content_margin_bottom = margins.y


func _draw(to: RID, rect: Rect2) -> void:
	var picture := UPRIGHT if rect.size.x < rect.size.y * 0.9 else BROAD
	var around := rect.size * PAD / (picture.get_size() - Vector2(PAD, PAD) * 2)
	RenderingServer.canvas_item_add_texture_rect(to, Rect2(rect.position - around, rect.size + around * 2), picture.get_rid())
