class_name IconKit
extends RefCounted
## Puts the ten icons with people together: the player's own pictures of people (icon_people.gd reads and paints them), cut out and dyed in the colours of the original's icon, and
## our own things (art/icon_things.py). Below are the recipes, which are only numbers: which picture, which outline of it, which areas get which colour, and where it
## stands. An icon is 400 units wide, as in art/frame.py; places in a picture are in the original's pixels.
## All of this is work for the processor, some seconds in all, and so for another thread.

const CELL := 144  # as in the sheet of the other icons
const UNITS := 400
const DRAWN := 300  # pixels an icon is put together with
const THINGS := "res://data/icons/%s.webp"
const FINE := 2  # pixels for each of the original's in a figure; more would not be seen
const EDGE := 16  # the edge, the shadow and how far a pressed icon moves are those of art/frame.py and art/icons.py
const LIGHT := Color8(255, 226, 200, 217)
const DARK := Color8(72, 36, 10, 217)
const SHADOW := Color8(28, 12, 4)
const SHADOW_AT := Vector2(9, 7)
const SHADOW_SOFT := 9.0
const SHADOW_DARK := 0.42
const SHADOW_DRAWN := 50
## The hero's stands before blue, as in the original, so that the head stands out.
const HERO_GROUND := Color8(10, 8, 138)
const HERO_LIGHT := Color8(70, 150, 255, 235)
const HERO_DARK := Color8(8, 10, 96, 235)

const NAMES: Array[String] = ["hero", "boatsw", "captain", "sailor", "gunner", "fighter", "person", "crew", "prison", "team"]
## These are shown whole, so their pictures may be others than the original's, see NewPeople.OWN.
const PORTRAITS: Array[String] = ["hero45", "per50101"]
const PEOPLE: Array[String] = PORTRAITS + [
	"pers5000", "pers4330", "pers4610", "pers6810", "pers0411", "pers5601", "pers6301", "pers4311", "pers5400", "pers5080", "pers0400",
]

const RED := Color8(196, 30, 14)
const PURPLE := Color8(96, 24, 160)
const GREEN := Color8(40, 112, 24)
const BROWN := Color8(118, 60, 14)
const BLUE := Color8(34, 62, 200)
const TEAL := Color8(26, 92, 116)
const OLIVE := Color8(140, 142, 44)
const WHITE := Color8(232, 232, 236)
const ICE := Color8(176, 226, 238)


class Piece:
	extends RefCounted
	## A picture and where it stands in what it belongs to.
	var image: Image
	var fine := 1.0  # its pixels for each of the original's
	var to: Transform2D

	func _init(picture: Image, pixels: float, at := Transform2D.IDENTITY) -> void:
		image = picture
		fine = pixels
		to = at


## Set this to stop as soon as possible; the icons are of no use then.
var cancelled := false
var _people: Dictionary  # name: Image, with a soft edge; portraits in any size
var _things := {}
var _figures := {}  # the same in FINE
var _dolls := {}  # those used more than once
var _edges := {}


func _init(people: Dictionary) -> void:
	_people = people


## Normal and pressed. The third state of a button is the normal one, paler.
func make(name_: String) -> Array[Image]:
	var pieces: Array[Piece] = call("_" + name_)
	var drawn := PackedColorArray()
	drawn.resize(DRAWN * DRAWN)
	drawn.fill(Color(0, 0, 0, 0))
	for piece in pieces:
		if not cancelled:
			_draw(drawn, piece)
	var image := Image.create_from_data(DRAWN, DRAWN, false, Image.FORMAT_RGBAF, drawn.to_byte_array())
	var out: Array[Image] = []
	for pressed: bool in [false, true]:
		out.append(_framed(image, pressed, name_ == "hero"))
	return out


# The recipes.

func _hero() -> Array[Piece]:
	return _moved(_whole("hero45"), Vector2(200, 16), 3.95, Vector2(56, 9))


func _boatsw() -> Array[Piece]:
	return _moved(_whole("per50101"), Vector2(196, 14), 4.0, Vector2(56, 8))


func _captain() -> Array[Piece]:
	var legs := _part("pers4330", [20, 113, 118, 113, 118, 180, 135, 232, 12, 232, 20, 180], [
		[[26, 112, 114, 112, 114, 176, 27, 176], BLUE, {hue = [200, 275], flat = 0.6}],
	], [[99.5, 110, 130, 110, 130, 141, 106, 141, 101, 124], [-5, 124, 35.5, 122, 33, 146, -5, 146]])
	var body := _part("pers5000", [-2, 16, 40, 14, 47, 16, 60, 18, 66, 24, 66, 34, 75, 40, 75, 96, 62, 93, 50, 100, 32, 101, 26, 84, 36, 70, 36, 52, -2, 52], [
		[[30, 34, 44, 34, 46, 38, 66, 34, 75, 36, 75, 42, 56, 53, 44, 57, 36, 50, 26, 55, 14, 55, 14, 40], RED, {ref = 0.80, flat = 1.2, top = 0.2}],
		[[26, 51, 36, 50, 44, 57, 56, 53, 75, 42, 75, 104, 26, 104], RED, {hue = [320, 30], ref = 0.44, flat = 0.75, top = 0.2}],
		[[48, 14, 67, 18, 67, 35, 56, 36, 51, 30, 52, 22], Color8(58, 44, 40)],
	], [[-2, 16, 31, 16, 31, 26, 24, 26, 20, 25.5, 6, 25.5, -2, 25], [39.5, 17, 46.5, 17, 46.5, 27, 39.5, 27]])
	var hand := _part("pers5000", [30.5, 18.5, 39, 18.5, 40, 22, 39, 28, 31, 28])
	# Where a place of the body is in the icon.
	var place := func(x: float, y: float) -> Vector2: return Vector2(234, 214) + (Vector2(x, y) - Vector2(50, 96)) * 1.18 * 1.76
	var doll := _moved(legs, Vector2(100, 170), 0.80, Vector2(70, 113)) + _moved(body, Vector2(100, 172), 1.18, Vector2(50, 96))
	doll += _moved(_ladys_hat(), Vector2(100, 172) + (Vector2(57, 21) - Vector2(50, 96)) * 1.18, 1.0, Vector2(33, 20), 8)
	var eye: Vector2 = place.call(46.5, 21.5)
	var length: float = (eye.x - place.call(0, 21.5).x) * 1.16
	return _moved(doll, Vector2(234, 214), 1.76, Vector2(100, 172)) + _thing("spyglass", eye - Vector2(length, length * 0.075), length) \
			+ _moved(hand, place.call(35, 24), 1.76 * 1.18, Vector2(35, 24))


func _sailor() -> Array[Piece]:
	var body := _part("pers6810", [12, -2, 80, -2, 80, 152, -2, 152, -2, 128, 10, 26, 19.5, 24, 20.5, 17, 17, 13], [
		[[13, -2, 36, -2, 34, 9, 28, 9, 18, 10, 13, 10], Color8(200, 36, 18)],
		[[4, 24, 22, 24, 48, 18, 75, 38, 75, 52, 70, 47, 54, 52, 50, 50, 47, 54, 37, 53, 43, 45, 38, 42, 25, 50, 12, 56, 7, 64, 4, 64], OLIVE, {hue = [338, 22], least = 0.28}],
		[[18, 58, 46, 56, 46, 64, 40, 68, 30, 59, 24, 74, 16, 70], Color8(96, 98, 28), {hue = [338, 22], least = 0.12}],
		[[15, 68, 26, 62, 30, 59, 36, 64, 46, 75, 60, 118, 60, 128, 3, 128, 3, 115], TEAL, {gain = 1.1, flat = 0.8}],
	])
	return _over("sail") + _moved(body, Vector2(122, 366), 2.25, Vector2(32, 148))


func _gunner() -> Array[Piece]:
	return _thing("cannon", Vector2(150, 186), 236) + _stand(_doll("gunner"), 124, 368, 1.42)


func _fighter() -> Array[Piece]:
	return _upright("sword", 76, 32, 364) + _stand(_doll("fighter"), 262, 370, 1.45)


func _person() -> Array[Piece]:
	var gown := Color8(92, 22, 150)
	var lady := _part("pers4610", [-2, 20, 20, 24, 24, 22, 36, 20, 80, 20, 80, 195, -2, 195], [
		[[10, 86, 46, 84, 46, 134, 10, 134], Color8(214, 164, 232), {hue = [230, 300]}],
		[[20, 36, 46, 36, 80, 195, -2, 195, 4, 110, 10, 60], gown, {hue = [318, 12], least = 0.36, ref = 0.62}],
		[[34, 44, 46, 41, 47, 60, 45, 80, 40, 82, 34, 78], gown, {ref = 0.75, gain = 1.15}],
		[[48, 100, 60, 120, 80, 185, 80, 195, -2, 195, 4, 136, 46, 136], gown, {hue = [300, 40], least = 0.1, ref = 0.62}],
	])
	lady = _moved(lady, Vector2(30, 50)) + _moved(_turned_round(_ladys_hat(Color8(196, 34, 120))), Vector2(55, 71), 1.12, Vector2(80 - 33, 20))
	return _stand(_doll("suitor"), 270, 370, 1.42) + _moved(lady, Vector2(112, 372), 1.6, Vector2(66, 243))


func _crew() -> Array[Piece]:
	return _stand(_doll("gunner"), 284, 370, 1.38) + _stand(_doll("fighter"), 114, 370, 1.38)


func _prison() -> Array[Piece]:
	return _stand(_doll("gunner"), 184, 462, 1.5) + _over("bars")


func _team() -> Array[Piece]:
	var left := _part("pers5400", [], [
		[[0, 30, 130, 30, 130, 104, 82, 96, 82, 81, 36, 81, 30, 95, 0, 95], OLIVE, {hue = [80, 170]}],
		[[30, 78, 86, 78, 86, 104, 30, 96], Color8(96, 98, 28), {hue = [330, 20], least = 0.12}],
		[[10, 80, 84, 92, 84, 165, 10, 165], Color8(112, 34, 176), {hue = [185, 265], flat = 0.8}],
	])
	var middle := _part("pers5080", [38, -2, 92, -2, 92, 40, 150, 60, 114, 118, 114, 175, 20, 175, 8, 120, 36, 62, 50, 54, 44, 30], [
		[[38, -2, 95, -2, 92, 42, 84, 44, 80, 40, 74, 22, 48, 28, 40, 24], Color8(112, 70, 34), {top = 0.2}],
		[[36, 60, 60, 54, 78, 42, 88, 40, 106, 58, 76, 90, 66, 60, 60, 58, 48, 86], Color8(44, 120, 140), {top = 0.25, ref = 0.75}],
		[[0, 50, 150, 40, 150, 180, 0, 180], Color8(34, 104, 126), {hue = [200, 300], flat = 0.8}],
	])
	var right := _turned_round(_part("pers0400", [], [
		[[54, -2, 92, -2, 92, 20, 82, 24, 76, 12, 68, 12, 64, 24, 54, 18], Color8(50, 44, 46), {top = 0.2}],
		[[0, 20, 52, 16, 60, 20, 56, 40, 66, 46, 66, 75, 48, 80, 26, 72, 14, 68, 0, 62], Color8(206, 36, 20), {flat = 0.7, top = 0.25}],
		[[8, 62, 22, 60, 40, 79, 52, 77, 80, 120, 70, 142, 40, 146, 8, 120], Color8(66, 62, 214), {hue = [330, 25], least = 0.1}],
	]))
	return _moved(middle, Vector2(196, 250), 1.55, Vector2(62, 120)) + _moved(right, Vector2(330, 372), 1.72, Vector2(38, 183)) \
			+ _moved(left, Vector2(76, 372), 1.62, Vector2(45, 203)) + _thing("computer", Vector2(140, 214), 180)


## The three that are in more than one icon: the body of one picture and the head of another.
func _doll(who: String) -> Array[Piece]:
	if not _dolls.has(who):
		match who:
			"gunner":
				_dolls[who] = _moved(_body(BROWN, BLUE, null, WHITE, WHITE), Vector2(30, 55)) + _moved(_old_man(), Vector2(98, 104), 0.76, Vector2(54, 78))
			"fighter":
				_dolls[who] = _moved(_body(GREEN, Color8(176, 36, 16), PURPLE, ICE, ICE), Vector2(30, 55)) + _moved(_cavalier(), Vector2(100, 99), 0.74, Vector2(60, 78))
			"suitor":
				_dolls[who] = _moved(_turned_round(_body(GREEN, BLUE, null, ICE, ICE)), Vector2(30, 55)) + _moved(_beau(), Vector2(98, 101), 0.72, Vector2(112 - 60, 80))
	return _dolls[who]


## Without the head. The boots may stay as they are.
func _body(coat: Color, trousers: Color, boots: Variant, collar: Color, cuffs: Color) -> Array[Piece]:
	var dyes := [
		[[48, 40, 94, 40, 94, 68, 48, 68], collar, {hue = [20, 58], least = 0.2, top = 0.9}],
		[[15, 64, 40, 64, 40, 88, 34, 90, 27, 90, 24, 104, 37, 106, 40, 92, 30, 87, 15, 86], cuffs, {hue = [15, 58], least = 0.1, top = 0.9}],
		[[25, 87, 40, 87, 38, 107, 25, 105], cuffs, {hue = [15, 58], top = 0.9}],
		[[93, 64, 108, 70, 131, 104, 127, 112, 118, 118, 98, 108], cuffs, {hue = [15, 58], least = 0.1, top = 0.9}],
		[[0, 42, 140, 42, 140, 116, 0, 116], coat, {hue = [60, 170], flat = 0.8}],
		[[26, 112, 60, 114, 70, 110, 84, 115, 114, 125, 114, 176, 27, 176], trousers, {hue = [200, 275], flat = 0.6}],
	]
	if boots != null:
		dyes.append([[15, 172, 135, 172, 135, 230, 15, 230], boots, {flat = 0.8}])
	return _part("pers4330", [-9, 20, 48, 43, 56, 42, 62, 44, 70, 46, 78, 44, 84, 42, 90, 44, 150, 60, 150, 240, -9, 240], dyes,
			[[-5, 130, 35.5, 126, 33, 143, -5, 146], [99.5, 118, 116, 116, 128, 117, 129, 136, 104, 141]])


## A head with grey hair and beard; the hat is black, with a buckle of our own.
func _old_man() -> Array[Piece]:
	var head := _part("pers0411", [20, 8, 106, 8, 106, 66, 90, 66, 86, 72, 78, 76, 72, 68, 62, 74, 52, 81, 47, 76, 44, 72, 36, 62, 36, 55, 20, 50], [
		[[20, 8, 106, 8, 106, 66, 88, 64, 82, 40, 60, 30, 46, 36, 40, 54, 20, 52], Color8(62, 60, 64), {hue = [190, 270], gain = 0.95}],
	])
	_paint(head[0], [70, 20, 83, 17.5, 84.5, 29, 71.5, 31.5], Color8(214, 140, 34))
	_paint(head[0], [69.9, 19.4, 82.9, 16.9, 83.1, 18.1, 70.1, 20.6], Color8(255, 206, 100))
	_paint(head[0], [73.5, 22, 80.5, 20.6, 81.5, 26.6, 74.6, 28.2], Color8(34, 30, 32))
	return head


func _cavalier() -> Array[Piece]:
	var plume := func(colour: Color) -> Array[Piece]:
		return _part("pers6301", [14, 33, 38, 33, 46, 40, 50, 47, 44, 50, 37, 53, 26, 62, 14, 60], [[[], colour, {flat = 1.3, top = 0.8}]])
	var head := _part("pers5601", [5, 8, 105, 8, 105, 60, 86, 60, 85, 72, 76, 73, 70, 68, 61, 79, 56, 79, 44, 67, 32, 82, 26, 70, 26, 64, 5, 62], [
		[[5, 8, 105, 8, 105, 60, 80, 60, 80, 36, 66, 30, 50, 31, 38, 36, 30, 66, 5, 64], PURPLE, {hue = [180, 270], gain = 1.05}],
	])
	return _moved(head, Vector2(0, 6)) + _moved(plume.call(Color8(214, 212, 224)), Vector2(42, 31), 1.12, Vector2(47, 45), 28) \
			+ _moved(plume.call(Color8(190, 140, 236)), Vector2(33, 40), 0.8, Vector2(47, 45), -8)


## Looks to the left. The plume is lilac already.
func _beau() -> Array[Piece]:
	return _turned_round(_part("pers4311", [18, 7, 98, 7, 98, 64, 80, 56, 80, 78, 71, 82, 63, 91, 58, 82, 50, 86, 40, 82, 34, 86, 24, 76, 24, 66, 34, 54, 18, 48], [
		[[18, 14, 39, 16, 56, 34, 62, 10, 75, 10, 75, 38, 98, 50, 98, 64, 76, 54, 70, 41, 46, 40, 34, 54, 18, 48], PURPLE, {hue = [130, 250], flat = 0.9}],
		[[39, 8, 44, 14, 57, 18, 58, 34, 52, 34, 42, 18, 37, 12], Color8(222, 176, 248), {hue = [270, 320]}],
	]))


func _ladys_hat(colour: Variant = null) -> Array[Piece]:
	return _part("pers4610", [-2, -2, 60, -2, 60, 18, 40, 21, 24, 23, -2, 23], [[[-2, -2, 60, -2, 60, 23, -2, 23], colour, {hue = [230, 300], least = 0.1}]] if colour != null else [])


# How they are made.

## The point `own` of the pieces comes to `at`.
func _moved(pieces: Array[Piece], at: Vector2, size := 1.0, own := Vector2.ZERO, turn := 0.0) -> Array[Piece]:
	var by := Transform2D(deg_to_rad(turn), Vector2(size, size), 0, at) * Transform2D(0, -own)
	var out: Array[Piece] = []
	for piece in pieces:
		out.append(Piece.new(piece.image, piece.fine, by * piece.to))
	return out


func _turned_round(pieces: Array[Piece]) -> Array[Piece]:
	for piece in pieces:
		piece.image.flip_x()
	return pieces


## A doll by its middle and its soles.
func _stand(doll: Array[Piece], x: float, foot: float, size: float) -> Array[Piece]:
	return _moved(doll, Vector2(x, foot), size, Vector2(100, 283))


func _whole(name_: String) -> Array[Piece]:
	var image: Image = _people[name_]
	return [Piece.new(image, image.get_width() / float(NewPeople.PORTRAIT.x))]


## One of our own things, by the corner and the width of what is solid of it.
func _thing(name_: String, at: Vector2, width: float) -> Array[Piece]:
	var solid := _solid(name_)
	return _moved([Piece.new(_things[name_], 1)] as Array[Piece], at, width / solid.size.x, solid.position)


func _upright(name_: String, x: float, top: float, foot: float) -> Array[Piece]:
	var solid := _solid(name_)
	return _moved([Piece.new(_things[name_], 1)] as Array[Piece], Vector2(x, top), (foot - top) / solid.size.y, Vector2(solid.get_center().x, solid.position.y))


## One that has its place already.
func _over(name_: String) -> Array[Piece]:
	_solid(name_)
	return [Piece.new(_things[name_], _things[name_].get_width() / float(UNITS))]


func _solid(name_: String) -> Rect2:
	if not _things.has(name_):
		_things[name_] = (load(THINGS % name_) as Image).duplicate()
		(_things[name_] as Image).convert(Image.FORMAT_RGBA8)
	var image: Image = _things[name_]
	var low := image.get_size()
	var high := Vector2i.ZERO
	var bytes := image.get_data()
	var i := 3
	for y in image.get_height():
		for x in image.get_width():
			if bytes[i] > 200:
				low = low.min(Vector2i(x, y))
				high = high.max(Vector2i(x + 1, y + 1))
			i += 4
	return Rect2(low, high - low)


## What is inside an outline of a figure or portrait and in none of the holes. No outline: all of it.
## dyes: each an area, its new colour, and how, see _dye().
func _part(name_: String, outline: Array, dyes := [], holes := []) -> Array[Piece]:
	if not _figures.has(name_):
		var whole: Image = _people[name_].duplicate()
		whole.resize(whole.get_width() * FINE / 4, whole.get_height() * FINE / 4, Image.INTERPOLATE_BILINEAR)
		_figures[name_] = whole
	var image: Image = _figures[name_].duplicate()
	for dye: Array in dyes:
		if not cancelled:
			_dye(image, dye[0], dye[1], dye[2] if dye.size() > 2 else {})
	if outline:
		var size := image.get_size()
		var inside := _mask(size, outline, false).get_data()
		var without: Array[PackedByteArray] = []
		for hole: Array in holes:
			without.append(_mask(size, hole, false).get_data())
		var data := image.get_data()
		for i in inside.size():
			var k := inside[i]
			if k and data[4 * i + 3]:
				for hole in without:
					k = k * (255 - hole[i]) / 255
			data[4 * i + 3] = data[4 * i + 3] * k / 255
		image.set_data(size.x, size.y, false, Image.FORMAT_RGBA8, data)
	return [Piece.new(image, FINE)]


## 255 inside an outline in the original's pixels, in a picture with FINE for each of them.
static func _mask(size: Vector2i, outline: Array, soft: bool) -> Image:
	var fine := FINE * 2
	var large := size * 2
	var mask := Image.create_empty(large.x, large.y, false, Image.FORMAT_L8)
	var count := outline.size() / 2
	for row in large.y:
		var y := (row + 0.5) / fine
		var cuts: Array[float] = []
		for i in count:
			var k := (i + 1) % count
			var y0: float = outline[2 * i + 1]
			var y1: float = outline[2 * k + 1]
			if (y0 <= y) != (y1 <= y):
				cuts.append(lerpf(outline[2 * i], outline[2 * k], (y - y0) / (y1 - y0)))
		cuts.sort()
		for i in range(0, cuts.size() - 1, 2):
			var from := clampi(roundi(cuts[i] * fine), 0, large.x)
			var to := clampi(roundi(cuts[i + 1] * fine), 0, large.x)
			if to > from:
				mask.fill_rect(Rect2i(from, row, to - from, 1), Color.WHITE)
	mask.resize(size.x, size.y, Image.INTERPOLATE_BILINEAR)
	if soft:  # over about two of the original's pixels
		mask.resize(size.x / 2, size.y / 2, Image.INTERPOLATE_BILINEAR)
		mask.resize(size.x, size.y, Image.INTERPOLATE_BILINEAR)
	return mask


## Gives an area another colour and keeps its light and shade. How:
## hue: only what is between these two, in degrees; what is dark goes along. least: only what is at least so colourful.
## ref: how bright the cloth usually is there, otherwise it is measured. gain, flat: the new light is gain * (light / ref) ^ flat. top: how far what is brighter goes to white.
static func _dye(image: Image, outline: Array, colour: Color, how: Dictionary) -> void:
	var size := image.get_size()
	var box := Rect2i(Vector2i.ZERO, size)
	var area := PackedByteArray()
	if outline:
		area = _mask(size, outline, true).get_data()
		var ends := Rect2(outline[0], outline[1], 0, 0)
		for i in range(2, outline.size(), 2):
			ends = ends.expand(Vector2(outline[i], outline[i + 1]))
		box = box.intersection(Rect2i(ends.position * FINE, ends.size * FINE).grow(2 * FINE))
	var least: float = how.get("least", 0.0)
	var by_hue := how.has("hue")
	var middle := 0.0
	var half := 0.0
	if by_hue:
		half = fposmod(how.hue[1] - how.hue[0], 360) / 2
		middle = how.hue[0] + half
	var data := image.get_data()
	var places := PackedInt32Array()
	var weights := PackedFloat32Array()
	var lights := PackedByteArray()
	var usual := PackedByteArray()
	for y in range(box.position.y, box.end.y):
		var i := y * size.x + box.position.x - 1
		for x in box.size.x:
			i += 1
			var alpha := data[4 * i + 3]
			if alpha == 0 or (area and area[i] == 0):
				continue
			var r := data[4 * i]
			var g := data[4 * i + 1]
			var b := data[4 * i + 2]
			var most := maxi(r, maxi(g, b))
			var chroma := (most - mini(r, mini(g, b))) / 255.0
			var weight := area[i] / 255.0 if area else 1.0
			if by_hue:
				var far := absf(fposmod(Color8(r, g, b).h * 360 - middle + 180, 360) - 180) - half
				var clear := minf(chroma / 0.06, 1)
				weight *= clampf(1 - far / 14, 0, 1) * clear + ((1 - clear) * clampf((0.42 - most / 255.0) / 0.12, 0, 1) if least == 0 else 0.0)
			if least > 0:
				weight *= clampf((chroma - least) / 0.06, 0, 1)
			if weight < 0.004:
				continue
			var light := (77 * r + 151 * g + 28 * b) >> 8
			places.append(4 * i)
			weights.append(weight)
			lights.append(light)
			if weight * alpha > 127:
				usual.append(light)
	var ref: float = how.get("ref", 0.5)
	if not how.has("ref") and usual:
		usual.sort()
		ref = usual[usual.size() * 7 / 10] / 255.0
	# For each light, how much of the colour there is, and of white.
	var much := PackedFloat32Array()
	var white := PackedFloat32Array()
	for light in 256:
		var t := pow(light / 255.0 / maxf(ref, 0.02), how.get("flat", 1.0)) * float(how.get("gain", 1.0))
		var w: float = 0.0 if t <= 1 else how.get("top", 0.38) * (1 - exp(-(t - 1) * 1.6))
		much.append(255 * (pow(t, 1.1) if t <= 1 else 1 - w))
		white.append(255 * w)
	for k in places.size():
		var i := places[k]
		var w := weights[k]
		var c := much[lights[k]]
		var d := white[lights[k]]
		data[i] = int(lerpf(data[i], colour.r * c + d, w) + 0.5)
		data[i + 1] = int(lerpf(data[i + 1], colour.g * c + d, w) + 0.5)
		data[i + 2] = int(lerpf(data[i + 2], colour.b * c + d, w) + 0.5)
	image.set_data(size.x, size.y, false, Image.FORMAT_RGBA8, data)


## Fills an outline with one colour.
static func _paint(piece: Piece, outline: Array, colour: Color) -> void:
	var size := piece.image.get_size()
	var area := _mask(size, outline, false).get_data()
	var data := piece.image.get_data()
	for i in area.size():
		if area[i]:
			for k in 3:
				data[4 * i + k] = int(lerpf(data[4 * i + k], colour[k] * 255, area[i] / 255.0) + 0.5)
	piece.image.set_data(size.x, size.y, false, Image.FORMAT_RGBA8, data)


## Lays a piece over what is there. All colours are multiplied by their alpha here, so that nothing of what is see-through gets into an edge.
static func _draw(on: PackedColorArray, piece: Piece) -> void:
	var to := Transform2D(0, Vector2.ONE * DRAWN / UNITS, 0, Vector2.ZERO) * piece.to * Transform2D(0, Vector2.ONE / piece.fine, 0, Vector2.ZERO)
	var image: Image = piece.image.duplicate()
	image.premultiply_alpha()
	var size := Vector2(image.get_size())
	var small := (size * minf(1, to.get_scale().x * 1.2)).ceil()
	if small != size:
		image.resize(int(small.x), int(small.y), Image.INTERPOLATE_LANCZOS)
		to *= Transform2D(0, size / small, 0, Vector2.ZERO)
	# With nothing around it, for the edge.
	var w := int(small.x) + 2
	var h := int(small.y) + 2
	var wide := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	wide.blit_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), Vector2i.ONE)
	wide.convert(Image.FORMAT_RGBAF)
	var from := wide.get_data().to_color_array()
	var box := Rect2i(to * Rect2(Vector2.ZERO, small)).grow(2).intersection(Rect2i(0, 0, DRAWN, DRAWN))
	var back := to.affine_inverse()
	for y in range(box.position.y, box.end.y):
		var at := back * Vector2(box.position.x + 0.5, y + 0.5) + Vector2(0.5, 0.5)
		for i in range(y * DRAWN + box.position.x, y * DRAWN + box.end.x):
			var x0 := int(at.x)
			var y0 := int(at.y)
			if at.x >= 0 and at.y >= 0 and x0 < w - 1 and y0 < h - 1:
				var k := y0 * w + x0
				var c := from[k].lerp(from[k + 1], at.x - x0).lerp(from[k + w].lerp(from[k + w + 1], at.x - x0), at.y - y0)
				if c.a > 0:
					on[i] = c + on[i] * (1 - c.a)
			at += back.x


## Adds the shadow, the hero's ground and the edge.
func _framed(drawn: Image, pressed: bool, hero: bool) -> Image:
	var moved := EDGE * DRAWN / UNITS if pressed else 0  # one of the original's pixels, down and to the right
	var content := Image.create_empty(DRAWN, DRAWN, false, Image.FORMAT_RGBAF)
	content.blit_rect(drawn, Rect2i(0, 0, DRAWN - moved, DRAWN - moved), Vector2i(moved, moved))
	var shadow := PackedFloat32Array()
	if not hero:
		shadow = _shadow(content)
	content.resize(CELL, CELL, Image.INTERPOLATE_LANCZOS)
	var from := content.get_data().to_color_array()
	var edge := _edge(HERO_LIGHT if hero else LIGHT, HERO_DARK if hero else DARK, pressed)
	var out := PackedByteArray()
	out.resize(CELL * CELL * 4)
	for i in CELL * CELL:
		var c := from[i]
		c.a = clampf(c.a, 0, 1)
		var under := HERO_GROUND if hero else Color(SHADOW, 0)
		if not hero:
			under *= shadow[i]
			under.a = shadow[i]
		c += under * (1 - c.a)
		# The edge has its place to itself.
		var solid: float = edge[0][i]
		c = c * (1 - solid) + edge[1][i]
		if c.a > 0.002:
			out.encode_u32(4 * i, Color(c.r / c.a, c.g / c.a, c.b / c.a, c.a).clamp().to_abgr32())
	return Image.create_from_data(CELL, CELL, false, Image.FORMAT_RGBA8, out)


static func _shadow(content: Image) -> PackedFloat32Array:
	var n := SHADOW_DRAWN
	var small: Image = content.duplicate()
	small.resize(n, n, Image.INTERPOLATE_LANCZOS)
	var from := small.get_data().to_color_array()
	var a := PackedFloat32Array()
	for c in from:
		a.append(clampf(c.a, 0, 1) * SHADOW_DARK)
	var unit := n / float(UNITS)
	for axis in 2:
		var weights := PackedFloat32Array()
		var all := 0.0
		for j in range(-4, 7):
			weights.append(exp(-pow((j - SHADOW_AT[axis] * unit) / (SHADOW_SOFT * unit), 2) / 2))
			all += weights[-1]
		var b := PackedFloat32Array()
		var step := n if axis else 1
		for i in n * n:
			var place := i / n if axis else i % n
			var sum := 0.0
			for j in range(maxi(-4, place - n + 1), mini(6, place) + 1):
				sum += weights[j + 4] * a[i - j * step]
			b.append(sum / all)
		a = b
	var large := Image.create_from_data(n, n, false, Image.FORMAT_RF, a.to_byte_array())
	large.resize(CELL, CELL, Image.INTERPOLATE_BILINEAR)
	return large.get_data().to_float32_array()


## The edge of art/frame.py: how much of each pixel it covers, and its colour there.
func _edge(light: Color, dark: Color, pressed: bool) -> Array:
	var key := [light, pressed]
	if _edges.has(key):
		return _edges[key]
	if pressed:
		var other := light
		light = dark
		dark = other
	var cover := Image.create_empty(UNITS, UNITS, false, Image.FORMAT_RF)
	var colours := Image.create_empty(UNITS, UNITS, false, Image.FORMAT_RGBAF)
	cover.fill(Color.WHITE)
	cover.fill_rect(Rect2i(EDGE, EDGE, UNITS - 2 * EDGE, UNITS - 2 * EDGE), Color.BLACK)
	light = Color(light.r * light.a, light.g * light.a, light.b * light.a, light.a)
	dark = Color(dark.r * dark.a, dark.g * dark.a, dark.b * dark.a, dark.a)
	colours.fill(dark)
	for i in EDGE:
		colours.fill_rect(Rect2i(0, i, UNITS - i, 1), light)
		colours.fill_rect(Rect2i(i, 0, 1, UNITS - i), light)
	colours.fill_rect(Rect2i(EDGE, EDGE, UNITS - 2 * EDGE, UNITS - 2 * EDGE), Color(0, 0, 0, 0))
	for one: Image in [cover, colours]:
		one.resize(CELL, CELL, Image.INTERPOLATE_LANCZOS)
	_edges[key] = [cover.get_data().to_float32_array(), colours.get_data().to_color_array()]
	return _edges[key]
