class_name NewIcons
extends Control
## The redrawn menu icons, and the text in a real font (new_text.gd). The library takes the original's icons out of the picture (native/icons.h) and says where they were; the new
## ones are drawn there. Lies over the picture, with the same coordinates.

const ARCHIVE := "GBKG.RES"
const SHEET := "res://data/icons.png"  # made by art/frame.py: the icons in two states each, then the buttons in three
const CELL := 144
const COLUMNS := 12
const NAMES: Array[String] = [
	"ani", "bag", "balls", "cacao", "cannon", "cloth", "coffee", "coldst", "cotton", "cuiras", "detail", "diary", "diofmon",
	"diofsun", "duflg", "dyes", "engflg", "exit", "exitn", "food", "frflg", "heroflg", "hull", "info", "jewel", "knife",
	"leather", "letter", "linen", "load", "mahog", "map", "mfood", "mmenu", "money", "new", "optbut", "orug", "pirflg", "pistol",
	"powder", "rum", "sails", "save", "ship", "shipslg", "shop", "slbook", "sound", "spflg", "sugar", "sword", "tobacco",
	"trade", "verf", "wait", "wine",
]
## The third state of a button is: not possible now.
const BUTTONS: Array[String] = ["ardn", "arup", "l1", "l2", "l3", "left", "pgdn", "pgup", "r1", "r2", "r3", "rig", "sea"]
## Buttons with the same picture as an icon.
const ICON_BUTTONS := {"exitbut": "exit", "shopbut": "shop", "verfbut": "verf", "mmbut": "mmenu"}
## These have people (icon_people.gd) and come after the buttons. As long as there are no new ones they stay as they are; the library has to know them all the same,
## because some hold a sword or stand at a cannon.
const PEOPLE_BUTTONS := {"herobut": "hero", "crewbut": "crew", "boatbut": "boatsw"}
const LEAVE := 0xffff
const FIRST_WORD := 1000  # the words of the book come after the icons and buttons
## What the menus are painted on. The panels are on the left or on the right half.
const PANELS: Array[String] = ["crew.spr", "sea.spr", "fleet.spr", "shopbkg.spr", "boatsw.spr", "orugbkg.spr", "verfbkg.spr", "stdbkg.spr"]
const PANEL_AT: Array[Vector2i] = [Vector2i(8, 97), Vector2i(328, 97)]
const WHOLE: Array[String] = ["cityinf.bkg", "letter.bkg", "shipslg.bkg", "globmenu.bkg"]
const BARS := {"infobkg.spr": Vector2i(5, 45), "infobkg1.spr": Vector2i(428, 45)}

## What the library needs to find the icons and to read the text. Empty if something is missing.
static var icons: PackedByteArray
static var fonts: PackedByteArray
static var _people_at := {}  # where in `icons` the number of each icon with people is, and that number
static var _textures: Array[ImageTexture] = []
static var _text: NewText
static var _prepared_for := ""  # the game folder
static var _task := -1

var text := _text

var _places: Array[Dictionary] = []
var _words := NewWords.new()
var _front: ImageTexture  # white where the pointer or something else covers an icon
var _covered := false


## Prepares everything in the background, which takes about half a second.
static func prepare() -> void:
	if _prepared_for == GameData.folder:
		return
	if _task != -1:
		WorkerThreadPool.wait_for_task_completion(_task)
	_prepared_for = GameData.folder
	# Files of its own, as these cannot be used from two threads.
	var own := func(name: String) -> ResArchive:
		var shared := GameData.archive(name)
		return ResArchive.open(shared.path) if shared else null
	var pictures: ResArchive = own.call(ARCHIVE)
	var letters: ResArchive = own.call(NewText.ARCHIVE)
	var boxes: ResArchive = own.call(NewWords.ARCHIVE)
	var people: ResArchive = own.call(NewPeople.ARCHIVE)
	var sheet: Image = (load(SHEET) as Image).duplicate()
	var made := NewText.new()
	_text = made
	_task = WorkerThreadPool.add_task(func() -> void:
		icons = description(pictures, boxes)
		IconPeople.read(people)
		show_people()
		fonts = made.description(letters)
		if _textures.is_empty():
			sheet.fix_alpha_edges()
			for i in NAMES.size() * 2 + BUTTONS.size() * 3:
				var one := sheet.get_region(Rect2i(i % COLUMNS * CELL, i / COLUMNS * CELL, CELL, CELL))
				one.generate_mipmaps()
				_textures.append(ImageTexture.create_from_image(one)))


static func is_ready() -> bool:
	if _task != -1 and WorkerThreadPool.is_task_completed(_task):
		WorkerThreadPool.wait_for_task_completion(_task)
		_task = -1
	return _task == -1


## The library takes the icons with people out too, if there are new ones. It has to be told with set_icons().
static func show_people() -> void:
	for at: int in _people_at:
		icons.encode_u16(at, _people_at[at] if IconPeople.textures else LEAVE)


## For others that draw an icon.
static func picture(icon: String, state := 0) -> Texture2D:
	return _textures[NAMES.find(icon) * 2 + state]


## Of the icons on the screen, not the buttons.
func names() -> Array:
	return _places.filter(func(place: Dictionary) -> bool: return place.icon < NAMES.size()).map(func(place: Dictionary) -> String: return NAMES[place.icon])


## From the player's own files; the format is in native/icons.h.
static func description(archive: ResArchive, boxes: ResArchive) -> PackedByteArray:
	if archive == null:
		return PackedByteArray()
	var files := {}
	for entry in archive.entries:
		files[entry.name.to_lower()] = entry
	var pictures := PackedByteArray()
	var count := 0
	for i in NAMES.size():
		for state in 2:
			if not _add(pictures, archive, files, "%s%d.ico" % [NAMES[i], state], [i, state]):
				return PackedByteArray()
			count += 1
	for button: String in ICON_BUTTONS:
		for state in 3:
			count += int(_add(pictures, archive, files, "%s%d.spr" % [button, state], [NAMES.find(ICON_BUTTONS[button]), state]))
	for i in BUTTONS.size():
		for state in 3:
			count += int(_add(pictures, archive, files, "%sbut%d.spr" % [BUTTONS[i], state], [NAMES.size() + i, state]))
	_people_at.clear()
	for person: String in IconKit.NAMES + PEOPLE_BUTTONS.keys():
		var number := NAMES.size() + BUTTONS.size() + IconKit.NAMES.find(PEOPLE_BUTTONS.get(person, person))
		for state in 3:
			var file := "%s%d.%s" % [person, state, "spr" if PEOPLE_BUTTONS.has(person) else "ico"]
			# The boatswain's button looks as always when it is not possible.
			var same: bool = state == 2 and files.has(file) and archive.read(files[file]) == archive.read(files[file.replace("2.", "0.")])
			var at := 768 + 2 + pictures.size()
			if _add(pictures, archive, files, file, [LEAVE, 0 if same else state]):
				_people_at[at] = number
				count += 1
	var grounds := PackedByteArray()
	var ground_count := 0
	for panel in PANELS:
		for at in PANEL_AT:
			ground_count += int(_add(grounds, archive, files, panel, [at.x, at.y]))
	for bar: String in BARS:
		ground_count += int(_add(grounds, archive, files, bar, [BARS[bar].x, BARS[bar].y]))
	for file in WHOLE + ["globmenu.pal"]:
		if not files.has(file):
			return PackedByteArray()
	for file in WHOLE:
		var whole := archive.read(files[file])
		_numbers(grounds, [0, 0, whole.decode_u16(0), whole.decode_u16(2)])
		grounds.append_array(whole.slice(4, 4 + whole.decode_u16(0) * whole.decode_u16(2)))
		ground_count += 1
	var out := archive.read(files["globmenu.pal"]).slice(0, 768)
	_numbers(out, [count])
	out.append_array(pictures)
	_numbers(out, [ground_count])
	out.append_array(grounds)
	return out if _add_page(out, boxes) else PackedByteArray()


## The book at the start of the game, with its painted words.
static func _add_page(to: PackedByteArray, archive: ResArchive) -> bool:
	if archive == null:
		return false
	var files := {}
	for entry in archive.entries:
		files[entry.name.to_lower()] = entry
	if not files.has("startscr.pal") or not files.has("startscr.bkg"):
		return false
	to.append_array(archive.read(files["startscr.pal"]).slice(0, 768))
	to.append_array(archive.read(files["startscr.bkg"]).slice(4, 4 + 640 * 480))
	var words := PackedByteArray()
	var count := 0
	for i in NewWords.WORDS.size():
		for state in 2:
			var file: String = "%s_%s.spr" % [NewWords.WORDS[i].file, "gw"[state]]
			var at: Vector2i = NewWords.WORDS[i].at
			count += int(_add(words, archive, files, file, [FIRST_WORD + i, state, at.x, at.y]))
	_numbers(to, [count])
	to.append_array(words)
	return true


static func _add(to: PackedByteArray, archive: ResArchive, files: Dictionary, file_name: String, first: Array) -> bool:
	var sprite: SpriteImage = SpriteImage.decode(archive.read(files[file_name])) if files.has(file_name) else null
	if sprite == null:
		return false
	_numbers(to, first + [sprite.width, sprite.height])
	to.append_array(sprite.pixels)
	return true


static func _numbers(to: PackedByteArray, numbers: Array) -> void:
	for n: int in numbers:
		to.append(n & 255)
		to.append(n >> 8)


## The new picture of an icon or button, by the name of the original's, for others that draw it themselves.
static func picture_of(icon: String, state: int) -> Texture2D:
	var button := BUTTONS.find(icon)
	return _textures[NAMES.size() * 2 + button * 3 + state if button >= 0 else NAMES.find(icon) * 2 + int(state == 1)]


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	var made := ShaderMaterial.new()
	made.shader = load("res://shaders/new_icons.gdshader")
	material = made
	set_notify_transform(true)
	NewWords.place(self)
	_words.show_behind_parent = true
	add_child(_words)


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED and material:
		NewWords.place(self)


## Takes what picture_icons() and picture_texts() of the library return.
func show_picture(data: PackedByteArray, texts: PackedByteArray) -> void:
	_places.clear()
	_words.clear()
	var front := Image.create_empty(640, 480, false, Image.FORMAT_L8)
	var covered := text.read(texts, front)
	var at := 0
	while at + 18 <= data.size():
		var n: Array[int] = []
		for i in 9:
			n.append(data.decode_u16(at + 2 * i))
		var part := Rect2i(n[2], n[3], n[4], n[5])
		var mask := data.slice(at + 18, at + 18 + part.get_area())
		at += 18 + part.get_area()
		if n[0] >= FIRST_WORD:
			_words.add(n[0] - FIRST_WORD, n[1] == 1, part, Color(n[6] / 256.0, n[7] / 256.0, n[8] / 256.0), mask)
			continue
		_places.append({"icon": n[0], "state": n[1], "part": part, "tint": Color(n[6] / 256.0, n[7] / 256.0, n[8] / 256.0)})
		if mask.has(255):
			covered = true
			front.blit_rect(Image.create_from_data(part.size.x, part.size.y, false, Image.FORMAT_L8, mask), Rect2i(Vector2i.ZERO, part.size), part.position)
	if covered or _covered or _front == null:
		_covered = covered
		if _front:
			_front.update(front)
		else:
			_front = ImageTexture.create_from_image(front)
			(material as ShaderMaterial).set_shader_parameter("front", _front)
	_words.finish()
	queue_redraw()


func _draw() -> void:
	for place in _places:
		var person: int = place.icon - NAMES.size() - BUTTONS.size()
		# Some buttons are a pixel wider than the others: those with two arrows up or down on the left, the rest on the right.
		var button: int = place.icon - NAMES.size()
		var part := Rect2(place.part.position, Vector2(25, 25))
		var colour: Color = place.tint
		var cell: int = place.icon * 2 + int(place.state == 1)
		if button >= 0 and person < 0:
			cell = NAMES.size() * 2 + button * 3 + place.state
			part.position.x += int(BUTTONS[button].begins_with("pg"))
		elif place.state == 2:
			colour.a = 0.4
		draw_texture_rect(IconPeople.textures[person * IconPeople.STATES + int(place.state == 1)] if person >= 0 else _textures[cell], part, false, colour)
	text.draw(self)
