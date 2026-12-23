class_name SignBox
extends StyleBox
## A wooden sign with an iron frame, at any size: the corners keep theirs, the rest is stretched.

const TEXTURE := preload("res://data/ui/sign.png")
const CORNER := 44.0  # pixels of the picture

var tint := Color.WHITE
var grain := 0.3  # the size of a pixel of the picture


func _init(tint_ := Color.WHITE, margins := Vector2(16, 8), grain_ := 0.3) -> void:
	tint = tint_
	grain = grain_
	content_margin_left = margins.x
	content_margin_right = margins.x
	content_margin_top = margins.y
	content_margin_bottom = margins.y + 1


func _draw(to: RID, rect: Rect2) -> void:
	var size := TEXTURE.get_size()
	var corner := CORNER * minf(grain, minf(rect.size.x, rect.size.y) / 2 / CORNER)
	var from_x := [0.0, CORNER, size.x - CORNER, size.x]
	var from_y := [0.0, CORNER, size.y - CORNER, size.y]
	var to_x := [rect.position.x, rect.position.x + corner, rect.end.x - corner, rect.end.x]
	var to_y := [rect.position.y, rect.position.y + corner, rect.end.y - corner, rect.end.y]
	for x in 3:
		for y in 3:
			var part := Rect2(from_x[x], from_y[y], from_x[x + 1] - from_x[x], from_y[y + 1] - from_y[y])
			var place := Rect2(to_x[x], to_y[y], to_x[x + 1] - to_x[x], to_y[y + 1] - to_y[y])
			if place.size.x > 0 and place.size.y > 0:
				RenderingServer.canvas_item_add_texture_rect_region(to, place, TEXTURE.get_rid(), part, tint)
