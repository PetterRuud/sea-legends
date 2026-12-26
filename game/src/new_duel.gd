class_name NewDuel
extends Control
## With "New graphics", the sword fights, as wide as the window: sky and sea of the port, our own ship, town and jungle, the two of them painted anew, and the panel below.
## The library leaves the original's picture out and says what it would have drawn, once in each step of 1/10 s (native/duel.h). Here the camera and the two glide from one step
## to the next. The game, its clock and its keys stay as they are; what is seen is at most LATE behind it.
## Lies over the picture; 2x2.4 is one pixel of the original, whose 320 are in the middle.

const ART := 1024  # for set_deck_art
enum { TOWN, JUNGLE, SHIP }
const STORM := 1

const STEP := 100.0  # milliseconds of the game's time
const LATE := STEP / 2
const PAINTS := 8000  # milliseconds that a fight waits for the paintings of its two men, if there was no time for them before
const SLIDE: Array[int] = [0, 5, 15, 30, 40, 45]  # of the camera, for each step of its way to the next place
const HERO_Y := 4.0
const ENEMY_X: Array[float] = [0, 0, 0, 10]  # for each opponent
const ENEMY_Y: Array[float] = [14, 14, 34, 19]
const LINES := 160  # above the panel

const HORIZON := 111  # line; it is seen a little above the rail
const EYE := 10  # above the sea, in steps of 1.8 of the game
const SPEED := 0.12  # of the ship, in places of the map of the waves in a second
const DECK_PIXEL := Vector2(4.5, 5.4)  # of the painting of our own ship's side, see NewDeck, for one of the original
const DECK_TOP := 460  # its row at the upper edge
const DECK_LEFT := 884.0  # its column at the left edge of the original's 320 pixels, when the camera is at the end where the opponent is
## Town and jungle go on for so many of the original's pixels at both sides, and the walls that pass by in front of them begin so much farther to the left.
const GROUNDS: Array[String] = ["res://data/duel/town.webp", "res://data/duel/jungle.webp"]
const GROUND_SIDE := 120
const WALLS: Array[String] = ["res://data/duel/wall_1.webp", "res://data/duel/wall_2.webp", "res://data/duel/wall_3.webp"]
const WALL_AT: Array[float] = [-100 - 40, 445.5, 900]
const LAND_PIXEL := Vector2(4.5, 5.4)
const PANEL := "res://data/duel/panel.webp"
const BARS := "res://data/duel/bars.webp"
const PANEL_WIDTH := 568.0  # pixels of the original
const FACES: Array[Rect2] = [Rect2(3, 7, 31, 26), Rect2(286, 7, 31, 26)]
## In bars.webp: where they begin, and a full one, in its pixels; and one of the original's in those.
const BAR_AT: Array[Rect2] = [Rect2(18, 22, 270, 106), Rect2(18, 171, 270, 106), Rect2(18, 320, 405, 35), Rect2(18, 398, 405, 35)]
const BAR_PIXEL := Vector2(9, 10.8)
const BAR_SHADOW := Vector2(14, 16)
const NUMBER := 21  # size
const INK := Color8(30, 14, 6)
const PAPER := Color8(250, 240, 222)


## A thing that is somewhere at each step: where it was, where it is and where it will be if nothing happens.
class Way:
	var before: Variant
	var now: Variant
	var next: Variant  # null: nobody knows
	var foreseen := false  # `now` was `next` in the step before

	func step(where: Variant, then: Variant, follows: bool) -> void:
		foreseen = follows and next != null and next == where
		before = now if follows and now != null else where
		now = where
		next = then

	## Between which two it is so many milliseconds after the step, and how far.
	func at(ms: float) -> Array:
		if ms < LATE:
			return [before, now, (0.5 + ms / STEP) if foreseen else ms / LATE]
		if next == null or next == now:
			return [now, now, 1.0]
		return [now, next, minf((ms - LATE) / STEP, 0.5)]


var men: DuelMen
var nearer := false  ## there is something else to paint first
var _game: Object
var _painter: Painter
var _sky: NewSky
var _back: Control  # deck, ground and walls
var _place := Control.new()  # everything above the panel
var _panel := Control.new()
var _dark := ColorRect.new()  # while the picture fades
var _hero := DuelMan.new()
var _enemy := DuelMan.new()
var _front := TextureRect.new()
var _covered: ImageTexture
var _numbers := PackedInt32Array()  # the newest, as View in native/duel.h
var _on := false
var _files: Files
var _deck := ""  # the painting of it
var _left := 0.0  # seconds since the last fight
var _began := 0
var _clock := 0.0  # of the game, but even
var _heard := 0.0
var _rate := 1.0
var _heading := 0.0
var _camera := Way.new()
var _ways: Array[Way] = [Way.new(), Way.new()]
var _faces := {}  # name: Texture2D
var _sea := PackedByteArray()
var _seconds := 0.0
var _wide := true  # the setting "wide_battles"
var _asked := -1  # the second in which that was read, as it is in a file

# Of the numbers.
enum { ON, OUT, COUNT, WHEN, PLACE, SKY, HOUR, WEATHER, BATTLE, CAMERA, SLIDE_, WAY, BRIGHT, MEN, MOST = 19, HERO = 20, ENEMY = 29, ALL = 38 }
enum { STRENGTH, STAMINA, MOVE, AT, GOES, FAR, PICTURE, NEXT, KIND }


func _init(game: Object, painter: Painter) -> void:
	_game = game
	_painter = painter
	mouse_filter = MOUSE_FILTER_IGNORE
	clip_contents = true
	men = DuelMen.new(painter)
	add_child(men)
	_place.clip_contents = true
	_place.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_place)
	for man: DuelMan in [_hero, _enemy]:
		man.set_colours(men.colours)
		_place.add_child(man)
	_panel.mouse_filter = MOUSE_FILTER_IGNORE
	_panel.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_panel.draw.connect(_draw_panel)
	add_child(_panel)
	_dark.mouse_filter = MOUSE_FILTER_IGNORE
	_dark.set_anchors_preset(PRESET_FULL_RECT)
	add_child(_dark)
	_front.mouse_filter = MOUSE_FILTER_IGNORE
	_front.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/duel_front.gdshader")
	_front.material = made
	_front.hide()
	add_child(_front)
	hide()
	_game.duel_ready(false)


func _exit_tree() -> void:
	_game.duel_ready(false)


func covers() -> bool:
	return visible


## Whether the newest picture must not be seen: it has the original's fight, because the new pictures of this one are still read, or were not there when it was drawn.
## data: as for show_duel.
func holds(data: PackedByteArray) -> bool:
	if data.is_empty() or data.decode_s32(4 * OUT) or not men.is_good():
		return false
	_follow(data)
	if is_ready():
		_game.duel_ready(true)  # the library forgets it with every fight and every state that is loaded
	return true


## What `picture_duel` of the library returned with the newest picture, and that picture. busy: whether the graphics card has more important things to do.
func show_duel(data: PackedByteArray, picture: Texture2D, busy: bool) -> void:
	men.resting = busy or nearer or not data.is_empty() and men.has_all(data.decode_s32(4 * (ENEMY + KIND)))
	if data.is_empty():
		if _on:
			_on = false
			hide()
		return
	_follow(data)
	if _numbers[OUT] == 0:
		hide()  # the original's picture; the player's files are not as they should be
		return
	_cover(data.slice(4 * ALL), picture)
	if not visible:
		_arrange()
		show()
	_dark.color = Color(0, 0, 0, 1 - _numbers[BRIGHT] / 256.0)
	_panel.queue_redraw()


func _follow(data: PackedByteArray) -> void:
	var n := data.slice(0, 4 * ALL).to_int32_array()
	var count := _numbers[COUNT] if _on else -9
	var follows := n[COUNT] == count + 1
	var new_step := n[COUNT] != count
	var new_one := _on and (n[PLACE] != _numbers[PLACE] or n[ENEMY + KIND] != _numbers[ENEMY + KIND])  # another state was loaded
	_numbers = n
	_left = 0.0
	if not _on or new_one:
		_on = true
		_begin()
	if new_step:
		_step(follows)


## Something else that the game has drawn over the fight.
func _cover(bits: PackedByteArray, picture: Texture2D) -> void:
	_front.visible = bits.size() == 64000
	if not _front.visible:
		return
	var image := Image.create_from_data(320, 200, false, Image.FORMAT_L8, bits)
	if _covered:
		_covered.update(image)
	else:
		_covered = ImageTexture.create_from_image(image)
		(_front.material as ShaderMaterial).set_shader_parameter("covered", _covered)
	_front.texture = picture


## A fight begins: all that it needs is read in the background.
func _begin() -> void:
	men.open(_numbers[ENEMY + KIND])
	_began = Time.get_ticks_msec()
	_clock = _numbers[WHEN]
	_heard = _clock
	for way: Way in [_camera] + _ways:
		way.now = null
		way.next = null
	if _files == null:
		_files = Files.new()
	_deck = NewDeck.whole(NewDeck.class_of(_game.get_own_ship()), "side")
	_files.want([PANEL, BARS] + _places() + NewSky.clouds_of(_weather()), true)
	if _sea.is_empty():
		_sea = _make_sea()
	if _sky == null:
		_sky = NewSky.new()
		_sky.set_process(false)
		_place.add_child(_sky)
		_place.move_child(_sky, 0)
	if _back == null:
		_back = Control.new()
		_back.mouse_filter = MOUSE_FILTER_IGNORE
		_back.texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		_back.set_anchors_preset(PRESET_FULL_RECT)
		_back.draw.connect(_draw_place)
		_place.add_child(_back)
		_place.move_child(_back, 1)
	var sun := NewSky._sun_at(_numbers[HOUR])
	_heading = rad_to_deg(atan2(sun.x, sun.z)) - 180 - rad_to_deg(atan2(-_sun().x, _sun().z))
	for name_: String in ["face.0%d" % _numbers[ENEMY + KIND], "face.04"]:
		_take_face(name_)


func _places() -> Array:
	return [_deck] if _numbers[PLACE] == SHIP else [GROUNDS[_numbers[PLACE]]] + WALLS


func _weather() -> String:
	return NewSky.WEATHERS[4 if _numbers[SKY] == STORM else clampi(_numbers[WEATHER], 0, 3)]


func is_ready() -> bool:
	return _files.is_ready() and men.is_good() and men.is_ready() and (men.has_all(_numbers[ENEMY + KIND]) or Time.get_ticks_msec() - _began > PAINTS)


## Gives everything back.
func _forget() -> void:
	_game.duel_ready(false)
	men.close()
	_files = null
	if _sky:
		_sky.queue_free()
		_sky = null
	if _back:
		_back.queue_free()
		_back = null


func _step(follows: bool) -> void:
	var n := _numbers
	_camera.step(_camera_at(n[CAMERA], n[SLIDE_], n[WAY]), _camera_at(n[CAMERA], n[SLIDE_] + 1, n[WAY]) if n[SLIDE_] > 0 and n[SLIDE_] < 5 else _camera_at(n[CAMERA], n[SLIDE_], n[WAY]) if n[SLIDE_] else null, follows)
	for i in 2:
		var at := HERO if i == 0 else ENEMY
		var stands: Variant = [n[at + PICTURE], n[at + FAR]]
		_ways[i].step(stands, [n[at + NEXT], n[at + FAR]] if n[at + NEXT] >= 0 else null, follows)


## Where the camera is, in 1/45 of its places.
static func _camera_at(place: int, slide: int, way: int) -> int:
	return place * 45 - SLIDE[slide] * (-1 if way == 254 else 1)


func _process(delta: float) -> void:
	if not _on:
		_left += delta
		if _left > 5.0 and (_files or _sky):
			_forget()
		return
	if _numbers[OUT] == 0 or not visible:
		return
	_seconds += delta
	# The time of the game comes in pieces of 14 ms, and not at all while it pauses.
	var heard: float = _game.get_time()
	_rate = lerpf(_rate, clampf((heard - _heard) / maxf(delta * 1000, 1), 0, 20), 0.15)
	_heard = heard
	_clock = lerpf(_clock + delta * 1000 * _rate, heard, 0.15) if absf(_clock - heard) < 60 else heard
	_arrange()
	_show_men()


func _camera_now(ms: float) -> float:
	var c := _camera.at(ms)
	return lerpf(c[0], c[1], c[2])


## The size of the window may change at any time.
func _arrange() -> void:
	var scene: Vector2 = get_parent().get_parent().size
	if _asked != Time.get_ticks_msec() / 1000:
		_asked = Time.get_ticks_msec() / 1000
		_wide = GameData.setting("wide_battles", true)
	var wide := scene.x + 2 if scene.x > 640 and _wide else 640.0  # a little more, so that no edge is seen
	position = Vector2((640 - wide) / 2, 0)
	size = Vector2(wide, 480)
	_place.size = Vector2(wide, LINES * 2.4)
	_panel.position = Vector2(0, LINES * 2.4)
	_panel.size = Vector2(wide, 40 * 2.4)
	_front.position = Vector2(wide / 2 - 320, 0)
	_front.size = Vector2(640, 480)
	_show_sky()
	_back.queue_redraw()


func _show_men() -> void:
	var ms := maxf(_clock - _numbers[WHEN], 0)
	var c := _camera_now(ms)
	var middle := size.x / 2 - 320
	for i in 2:
		var man: DuelMan = [_hero, _enemy][i]
		var who := DuelMen.HERO if i == 0 else _numbers[ENEMY + KIND]
		var at := _ways[i].at(ms)
		var a := men.get_picture(who, at[0][0])
		var b := men.get_picture(who, at[1][0])
		var smooth := men.bends(a, b)
		var t: float = at[2]
		if not smooth and ms < LATE:
			t = 1.0  # at once
		var xs: Array[float] = []
		for k in 2:
			var far: int = at[k][1]
			xs.append((43.5 + 45 * (60 - far) - c) if i == 0 else (-18.5 + 22.5 * far - c / 2 + ENEMY_X[_numbers[ENEMY + KIND]]))
		man.position = Vector2(middle, (HERO_Y if i == 0 else ENEMY_Y[_numbers[ENEMY + KIND]]) * 2.4)
		man.show_between(a, b, t, xs[0], xs[1], smooth)
	var light := _light()
	for man: DuelMan in [_hero, _enemy]:
		man.set_light(_sun(), light[0], light[1], light[2])


## Plane waves that go on beyond the edges of the map; the ship sails over them.
static func _make_sea() -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(6400)
	for y in 80:
		for x in 80:
			var high := BookSea.SEA_LEVEL
			for wave in BookSea.WAVES:
				high += sin((wave.x * x + wave.y * y) / 80.0 * TAU + wave.x * 7) * wave.z
			out[y * 80 + x] = maxi(roundi(high), 0)
	return out


## As NewSky.show_sea wants it, see picture_sea in native/godot.cpp.
func _show_sky() -> void:
	var width := ceili(size.x / 2)
	_sky.position = Vector2.ZERO
	_sky.size = Vector2(width * 2, 480)
	var data := PackedByteArray()
	data.resize(128)
	data.append_array(_sea)
	data.resize(6528 + width * 200)
	var storm := _numbers[SKY] == STORM
	var ahead := Vector2(sin(deg_to_rad(_heading)), -cos(deg_to_rad(_heading)))
	var side := Vector2(-ahead.y, ahead.x) * width / 320.0
	var left := (ahead - side) * 78.0 / 2048 * 65536
	var right := (ahead + side) * 78.0 / 2048 * 65536
	var at := Vector2(40, 40) + Vector2(-ahead.y, ahead.x) * fmod(_seconds * SPEED, 80.0)
	var numbers: Array[int] = [width, int(storm), _numbers[HOUR], clampi(_numbers[WEATHER], 0, 3), 800 if storm else 470, int(fposmod(_heading, 360) / 360 * 1000), -1, 0, 0, int(left.x), int(left.y), int(right.x), int(right.y),
		int(at.x * 65536), int(at.y * 65536), 560, 642, int(EYE / 1.8 / NewShips.METRES), HORIZON << 16, 240, 256]
	for i in numbers.size():
		data.encode_s32(4 * i, numbers[i])
	_sky.show_sea(data, true)
	_sky.hour = _numbers[HOUR]
	_sky._update()


## The way to the sun for the two and the walls: from the upper left, and lower in the evening.
func _sun() -> Vector3:
	var high := NewSky._sun_at(_numbers[HOUR]).y
	return Vector3(-0.85, -0.2, 0.5).lerp(Vector3(-0.5, -0.55, 0.67), smoothstep(0.05, 0.6, high))


## Of the sun, of the sky, and on what stays as it is painted.
func _light() -> Array[Color]:
	var deck: Color = _sky.look["deck"]
	var dark := 1 - deck.get_luminance()
	var warm := clampf((1 - deck.b / maxf(deck.r, 0.01)) / 0.32, 0, 1)
	var power := lerpf(1.6, 0.8, smoothstep(0.15, 0.6, dark))
	var sun := Color(1.0 * pow(deck.r, power), 0.95 * pow(deck.g, power), 0.87 * pow(deck.b, power)) * (1 + 0.08 * warm)
	var bright := pow(1 - dark, 0.8)
	var sky := Color(0.8, 0.88 * (1 - 0.1 * warm), 1.0 * (1 + 0.06 * warm)) * bright
	return [sun, sky, Color.WHITE.lerp(deck, 0.55)]


func _draw_place() -> void:
	var c := _camera_now(maxf(_clock - _numbers[WHEN], 0))
	var middle := size.x / 2 - 320
	var scroll := -c * 136 / 2700  # as the original's
	if _numbers[PLACE] == SHIP:
		if _files and _files.has(_deck):
			var deck: Texture2D = _files.take(_deck)
			var pixel := Vector2(2, 2.4) / DECK_PIXEL
			# As in the first pictures, but where the window is so wide that it would end.
			var left := maxf(DECK_LEFT - 72 * DECK_PIXEL.x, middle / 2 * DECK_PIXEL.x)
			_back.draw_texture_rect(deck, Rect2(middle + scroll * 2 - left * pixel.x, -DECK_TOP * pixel.y, deck.get_width() * pixel.x, deck.get_height() * pixel.y), false, _sky.light)
		return
	_draw_land(GROUNDS[_numbers[PLACE]], middle + (scroll - GROUND_SIDE) * 2)
	for i in WALLS.size():
		_draw_land(WALLS[i], middle + (WALL_AT[i] - c * 594 / 2700 * 1.5) * 2)


func _draw_land(path: String, x: float) -> void:
	var picture: Texture2D = _files.take(path) if _files and _files.has(path) else null
	if picture == null:
		return
	var wide := Vector2(picture.get_size()) * Vector2(2, 2.4) / LAND_PIXEL
	if x < size.x and x + wide.x > 0:
		_back.draw_texture_rect(picture, Rect2(Vector2(x, 0), wide), false, _sky.light)


func _take_face(name_: String) -> void:
	if _faces.has(name_):
		return
	var archive := GameData.archive("FENCING.RES")
	var entry := archive.find(name_) if archive else null
	if entry == null or men.colours == null:
		return
	var data := archive.read(entry)
	var sprite := SpriteImage.decode(data)
	var w := sprite.width if sprite else data.decode_u16(0)
	var pixels := sprite.pixels if sprite else data.slice(4)
	var h := pixels.size() / w
	var image := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	for y in h:
		for x in w:
			image.set_pixel(x, y, men.row.get_pixel(pixels[y * w + x], 0))
	_faces[name_] = ImageTexture.create_from_image(image)
	if _painter:
		var job := _painter.paint(image, 100)
		job.finished.connect(func() -> void:
			_faces[name_] = job.texture
			_panel.queue_redraw())


func _draw_panel() -> void:
	if _files == null or not _files.has(PANEL) or _numbers.is_empty():
		return
	var n := _numbers
	var middle := size.x / 2 - 320
	var pixel := Vector2(2, 2.4)
	for i in 2:
		var face: Texture2D = _faces.get("face.0%d" % (n[ENEMY + KIND] if i == 0 else 4))
		if face:
			_panel.draw_texture_rect(face, Rect2(FACES[i].position * pixel + Vector2(middle, 0), FACES[i].size * pixel), false)
	_panel.draw_texture_rect(_files.take(PANEL), Rect2(size.x / 2 - PANEL_WIDTH, 0, PANEL_WIDTH * 2, 96), false)
	for i in 2:
		var at := ENEMY if i == 0 else HERO
		_draw_bar(0, 39 if i == 0 else 281, 6.1, mini(n[at + STRENGTH] * 29 / 100 + 1, 30), i == 1)
		_draw_bar(1, 39 if i == 0 else 281, 24.1, mini((n[at + STAMINA] * 45 / 100 + 1) * 3, 30), i == 1)
	if not n[BATTLE]:
		return
	for row in 3:
		for right in 2:
			var many := n[MEN + 5 - 2 * row - right]
			_draw_bar(2 + right, 115 if right == 0 else 207, 5.9 + 12 * row, 46.0 * many / n[MOST], right == 1)
			var text := str(many)
			var font := Style.font()
			var wide := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, NUMBER).x
			var place := Vector2(middle + (187 - wide if right == 0 else 454), (8.2 + 12 * row) * 2.4 + NUMBER * 0.33)
			_panel.draw_string(font, place + Vector2(0.9, 0.9), text, HORIZONTAL_ALIGNMENT_LEFT, -1, NUMBER, INK)
			_panel.draw_string(font, place, text, HORIZONTAL_ALIGNMENT_LEFT, -1, NUMBER, PAPER)


## So many pixels of the original of a bar, from its outer end x; to_left: it begins at the right.
func _draw_bar(kind: int, x: float, y: float, long: float, to_left: bool) -> void:
	var full := BAR_AT[kind]
	var wide := minf(long * BAR_PIXEL.x, full.size.x)
	if long <= 0:
		return
	var scale_ := Vector2(2, 2.4) / BAR_PIXEL
	var at := Vector2(size.x / 2 - 320 + x * 2 - (wide * scale_.x if to_left else 0.0), y * 2.4)
	# Both ends of it with their shadows, so that a short one is round too.
	var half := wide / 2
	for part in 2:
		var from := Rect2(full.position.x - BAR_SHADOW.x, full.position.y - BAR_SHADOW.y, half + BAR_SHADOW.x, full.size.y + 2 * BAR_SHADOW.y)
		var to := at - BAR_SHADOW * scale_
		if part == 1:
			from.position.x = full.end.x - half
			to.x = at.x + half * scale_.x
		_panel.draw_texture_rect_region(_files.take(BARS), Rect2(to, from.size * scale_), from)
