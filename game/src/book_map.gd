class_name BookMap
extends Control
## One of the two maps on the first pages of the book: first an engraving, then in colours, and small ships take the colonies of Spain. All made by art/book_maps.py; when and
## where something moves is as in the original.

const SIZE := Vector2(1340, 1154)  # of the pictures, which all places here belong to
const AT: Array[Rect2] = [Rect2(43, 110, 400, 346), Rect2(515, 110, 400, 346)]  # on the pages
const AREA: Array[Vector3] = [Vector3(-103.5, -47.5, 20.5), Vector3(-24, 38, 45.5)]  # degrees: west, east and the middle, as in art/book_maps.py
enum { SPAIN, ENGLAND, HOLLAND, FRANCE }
## Map, longitude, latitude and country; then who takes it, and the pictures since the maps are in colours in which the old flag falls and the new one rises.
const FLAGS := [
	[0, -82.4, 23.1, SPAIN], [0, -74.1, 23.0, SPAIN], [0, -72.7, 20.1, SPAIN, FRANCE, 52, 55], [0, -66.1, 18.4, SPAIN], [0, -63.1, 18.05, SPAIN, HOLLAND, 47, 50],
	[0, -61.5, 16.2, FRANCE], [0, -59.6, 13.1, SPAIN, ENGLAND, 16, 19], [0, -59.5, 8.3, SPAIN, FRANCE, 31, 33], [0, -68.9, 12.1, HOLLAND], [0, -76.8, 18.0, ENGLAND],
	[0, -87.6, 18.5, SPAIN], [0, -83.6, 11.0, SPAIN], [0, -79.6, 9.5, SPAIN], [0, -71.6, 10.6, SPAIN],
	[1, -3.7, 40.4, SPAIN], [1, -0.2, 51.6, ENGLAND], [1, 4.9, 52.5, HOLLAND], [1, 2.3, 48.8, FRANCE],
]
## Map, then points with their picture. A ship is there from the first to the last.
const SHIPS := [
	[0, Vector3(5, 725, 685), Vector3(17, 1010, 745)],
	[1, Vector3(5, 559, 512), Vector3(20, -70, 540)], [0, Vector3(20, 1410, 600), Vector3(21, 1340, 640), Vector3(29, 1090, 830)],
	[1, Vector3(21, 501, 315), Vector3(33, -70, 397)], [0, Vector3(31, 1410, 440), Vector3(37, 1224, 470), Vector3(41, 1215, 480), Vector3(46, 1040, 560)],
	[0, Vector3(30, 975, 540), Vector3(37, 1089, 464), Vector3(41, 1089, 470), Vector3(45, 993, 637), Vector3(48, 906, 600), Vector3(52, 790, 545)],
]
## Smoke: from, to, where.
const PUFFS := [Vector4(13, 19, 1040, 735), Vector4(28, 32, 1075, 840), Vector4(37, 42, 1158, 455), Vector4(45, 48, 1000, 575), Vector4(50, 53, 760, 540)]
const FLAG := Vector2(58, 36)
const POLE := 60.0
const SHIP := 128.0

var _which := 0
var _since := -1.0
var _much := -1.0
var _picture := TextureRect.new()
var _marks: Texture2D = load("res://data/book/marks.webp")


func _init(which: int) -> void:
	_which = which
	position = AT[which].position
	size = AT[which].size
	clip_contents = true
	_picture.texture = load("res://data/book/map_%d.webp" % which)
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.size = size
	_picture.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var look := ShaderMaterial.new()
	look.shader = load("res://shaders/book_map.gdshader")
	look.set_shader_parameter("ink", load("res://data/book/map_ink.webp"))
	look.set_shader_parameter("side", which)
	look.set_shader_parameter("much", 0.0)
	_picture.material = look
	_picture.show_behind_parent = true
	add_child(_picture)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## The pictures since the colours came, and how strong they are. Returns whether something moves.
func show_time(since: float, much: float) -> bool:
	since = maxf(since, 0)
	if since == _since and much == _much:
		return false
	var moves := much != _much or since < 60
	_since = since
	if much != _much:
		_much = much
		(_picture.material as ShaderMaterial).set_shader_parameter("much", much)
	if moves:
		queue_redraw()
	return moves


static func place(which: int, longitude: float, latitude: float) -> Vector2:
	var area := AREA[which]
	var scale_of := SIZE.x / (area.y - area.x)
	return Vector2((longitude - area.x) * scale_of, SIZE.y / 2 - (_mercator(latitude) - _mercator(area.z)) * scale_of)


static func _mercator(latitude: float) -> float:
	return rad_to_deg(log(tan(PI / 4 + deg_to_rad(latitude) / 2)))


func _draw() -> void:
	var fits := size / SIZE
	draw_set_transform(Vector2.ZERO, 0, fits)
	for flag: Array in FLAGS:
		if flag[0] != _which:
			continue
		var foot := place(_which, flag[1], flag[2])
		var pole := Color(0.2, 0.11, 0.05).lerp(Color(0.085, 0.08, 0.062), 1 - _much)
		draw_line(foot, foot - Vector2(0, POLE + 3), pole, 4)
		draw_circle(foot, 5, pole)
		if flag.size() < 5 or _since < flag[5]:
			_draw_flag(flag[3], foot - Vector2(0, POLE), 1)
			continue
		var falls: float = (_since - flag[5]) / 3.0
		if falls < 1:
			draw_set_transform(foot * fits, falls * falls * PI / 2, fits)
			_draw_flag(flag[3], Vector2(0, -POLE), 1 - falls * falls)
			draw_set_transform(Vector2.ZERO, 0, fits)
		var rises := clampf((_since - flag[6]) / 4.0, 0, 1)
		if rises > 0:
			_draw_flag(flag[4], foot - Vector2(0, lerpf(FLAG.y, POLE, rises)), minf(rises * 3, 1))
	if _much <= 0:
		return
	for ship: Array in SHIPS:
		if ship[0] == _which and _since >= ship[1].x and _since <= ship[-1].x:
			for i in range(1, ship.size() - 1):
				var from: Vector3 = ship[i]
				var to: Vector3 = ship[i + 1]
				if _since > to.x:
					continue
				var at := Vector2(from.y, from.z).lerp(Vector2(to.y, to.z), (_since - from.x) / (to.x - from.x))
				at.y += sin(_since * 1.3 + from.y) * 4
				var way := -1.0 if to.y > from.y else 1.0  # in the picture it sails to the left
				draw_set_transform(at * fits, sin(_since * 0.9) * 0.05, fits * Vector2(way, 1))
				draw_texture_rect_region(_marks, Rect2(-SHIP / 2, -SHIP * 0.75, SHIP, SHIP), Rect2(0, 160, 128, 128), Color(1, 1, 1, _much))
				draw_set_transform(Vector2.ZERO, 0, fits)
				break
	if _which == 0:
		for puff: Vector4 in PUFFS:
			var age := (_since - puff.x) / (puff.y - puff.x)
			for i in 3:
				# Each of the three pictures comes and goes over the next.
				var strength := clampf(1.5 - absf(age * 3 - i - 0.5) * 1.2, 0, 1)
				if strength > 0 and age >= 0 and age <= 1.25:
					var wide := 150.0 + 40 * age
					draw_texture_rect_region(_marks, Rect2(puff.z - wide / 2, puff.w - wide / 2 - age * 18, wide, wide), Rect2(128 * (i + 1), 160, 128, 128), Color(1, 1, 1, strength * _much))


func _draw_flag(country: int, at: Vector2, strength: float) -> void:
	for ink in 2:
		var much := (1 - _much if ink else _much) * strength
		if much > 0:
			draw_texture_rect_region(_marks, Rect2(at, FLAG), Rect2(country * 128, ink * 80, 128, 80), Color(1, 1, 1, much))
