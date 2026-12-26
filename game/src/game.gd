class_name Game
extends Control
## The game: shows the picture of the original program, plays its sound and passes on mouse and keyboard.

## The quick save: one snapshot of the whole game.
static var QUICK_SAVE := Home.file("quick.save")
const SOUND_RATE := 49716.0  # what the emulated sound card makes
const SHIPS_AT := 6432  # in what picture_motion of the library returns
const REPAINT_AT_ONCE := 45.0  # milliseconds
const UNKNOWN := 300  # milliseconds; then it is a picture of the original that there is no new one for
const UNKNOWN_LOADED := 1500  # a game may have been saved on the way out of a place, and then only the next one is known
const UNKNOWN_AT_SEA := 4000  # there everything is new, and before it only a pattern with ships
const SEA := NewDeck.VIEWS | NewSky.ART | NewShips.ART | NewSmoke.ART | NewLand.ART | NewPieces.ART  # for set_deck_art
const BEHIND := 10  # pictures a second while another window is in front: the game stands still then
const SEA_STAYS := 10.0  # seconds in a town; elsewhere longer, because after a battle the voyage goes on
const SCANCODES := {
	KEY_ESCAPE: 0x01, KEY_1: 0x02, KEY_2: 0x03, KEY_3: 0x04, KEY_4: 0x05, KEY_5: 0x06, KEY_6: 0x07, KEY_7: 0x08, KEY_8: 0x09,
	KEY_9: 0x0a, KEY_0: 0x0b, KEY_MINUS: 0x0c, KEY_EQUAL: 0x0d, KEY_BACKSPACE: 0x0e, KEY_TAB: 0x0f, KEY_Q: 0x10, KEY_W: 0x11,
	KEY_E: 0x12, KEY_R: 0x13, KEY_T: 0x14, KEY_Y: 0x15, KEY_U: 0x16, KEY_I: 0x17, KEY_O: 0x18, KEY_P: 0x19, KEY_BRACKETLEFT: 0x1a,
	KEY_BRACKETRIGHT: 0x1b, KEY_ENTER: 0x1c, KEY_CTRL: 0x1d, KEY_A: 0x1e, KEY_S: 0x1f, KEY_D: 0x20, KEY_F: 0x21, KEY_G: 0x22,
	KEY_H: 0x23, KEY_J: 0x24, KEY_K: 0x25, KEY_L: 0x26, KEY_SEMICOLON: 0x27, KEY_APOSTROPHE: 0x28, KEY_QUOTELEFT: 0x29,
	KEY_SHIFT: 0x2a, KEY_BACKSLASH: 0x2b, KEY_Z: 0x2c, KEY_X: 0x2d, KEY_C: 0x2e, KEY_V: 0x2f, KEY_B: 0x30, KEY_N: 0x31,
	KEY_M: 0x32, KEY_COMMA: 0x33, KEY_PERIOD: 0x34, KEY_SLASH: 0x35, KEY_KP_MULTIPLY: 0x37, KEY_ALT: 0x38, KEY_SPACE: 0x39,
	KEY_CAPSLOCK: 0x3a, KEY_F1: 0x3b, KEY_F2: 0x3c, KEY_F3: 0x3d, KEY_F4: 0x3e, KEY_F5: 0x3f, KEY_F6: 0x40, KEY_F7: 0x41,
	KEY_F8: 0x42, KEY_F9: 0x43, KEY_F10: 0x44, KEY_KP_7: 0x47, KEY_KP_8: 0x48, KEY_KP_9: 0x49, KEY_KP_SUBTRACT: 0x4a,
	KEY_KP_4: 0x4b, KEY_KP_5: 0x4c, KEY_KP_6: 0x4d, KEY_KP_ADD: 0x4e, KEY_KP_1: 0x4f, KEY_KP_2: 0x50, KEY_KP_3: 0x51,
	KEY_KP_0: 0x52, KEY_KP_PERIOD: 0x53,
}
const EXTENDED := {  # these send E0 first
	KEY_UP: 0x48, KEY_LEFT: 0x4b, KEY_RIGHT: 0x4d, KEY_DOWN: 0x50, KEY_HOME: 0x47, KEY_END: 0x4f, KEY_PAGEUP: 0x49,
	KEY_PAGEDOWN: 0x51, KEY_INSERT: 0x52, KEY_DELETE: 0x53, KEY_KP_ENTER: 0x1c, KEY_KP_DIVIDE: 0x35,
}

@onready var picture: TextureRect = $Picture
@onready var sides: TextureRect = $Sides
@onready var speaker: AudioStreamPlayer = $Speaker
@onready var message: Label = $Message
@onready var notice: Label = $Notice
@onready var menu: Control = $Menu
@onready var pad: Node = $Pad

var _game: Object
var _stopped: Object  # the same after an error: "New graphics" still speaks to it until the window closes
var _texture: ImageTexture
var _sides: ImageTexture
var _fill_sides := false
var _look := 0
var _materials := {}
var _repaint: Repaint  # while that look is chosen and possible
var _stale := true  # what it has does not fit the picture
var _calm_since := 0  # when a large part of the picture last changed
var _pixels: PackedByteArray
var _icons: NewIcons  # while "New graphics" is on
var _icons_wanted := false  # as soon as they are prepared
var _icon_people: IconPeople  # while it makes the icons with people
var _people: NewPeople  # also with "New graphics"
var _painter: Painter  # makes them; null if this computer cannot
var _places: NewPlaces  # the towns and rooms behind them
var _deck: NewDeck  # and these
var _sky: NewSky
var _land: NewLand
var _battle_map: NewBattleMap  # the one of F8
var _ships: NewShips
var _rain: Array[NewRain] = []  # the veil and the drops
var _shaders: Array[Shader] = []  # all of them, with "New graphics": those that are compiled when something is first drawn make that picture late
var _shader_files: Array = []  # that are not yet there
var _shader_version := ""
var _shaders_new := false  # never compiled on this computer
var _sea_ready := false  # what these need has been read
var _sea_left := 0.0  # seconds since the sea was near
var _leaving: Array = []  # what was there for it
var _waiting: PackedByteArray  # the first picture of the sea, until then
var _land_waits := false  # then what stands on the land is got ready
var _loaded := -UNKNOWN_LOADED  # when a game was loaded
var _unknown := 0  # when a picture began that nothing new was found for, see _original_seen()
var _pages: NewPages  # the menus, also with "New graphics"
var _duel: NewDuel
var _films: NewFilms  # with "New graphics" or subtitles
var _panels: NewPanels  # with "New graphics", and so is this
var _pointers: NewPointers
var _papers: NewPapers  # with "New graphics"
var _hover: NewHover  # and this
var _curtain: Curtain  # and this: it hides what of the original would be seen while the new pictures are read
var _buttons := 0
var _held := {}  # keys the game believes are down
var _pointer := Vector2(320, 240)
var _bindings := {}
var _fencing_bindings := {}
var _sent := {}  # pressed key -> the key of the original it stood for
var _fast := false
var _pad_fast := false
var _focused := true
var _notice_until := 0

var _autosave := Autosave.new()


func _ready() -> void:
	theme = Style.theme()
	# The window may be wider than the picture, which stays 4:3 except in wide sea battles.
	get_window().content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	if not ClassDB.class_exists("OriginalGame"):
		return _fail("The game library for this system is missing. Build it with native/build.sh.")
	_game = ClassDB.instantiate("OriginalGame")
	var now := Time.get_datetime_dict_from_system()
	_game.set_clock(now.year, now.month, now.day, now.hour * 3600.0 + now.minute * 60.0 + now.second)
	_game.set_speed(GameData.setting("speed", 60.0))
	_game.set_skip_intro(GameData.setting("skip_intro", false))
	_game.set_recruits(GameData.setting("recruits", true))
	_game.set_notes(GameData.setting("notes", true))
	_game.set_crew(GameData.setting("crew_page", true))
	_game.set_deadlines(GameData.setting("deadlines", true))
	_game.set_battle_fixes(GameData.setting("battle_fixes", false))
	_game.set_contact(GameData.setting("contact", true))
	_game.set_trade_fix(GameData.setting("trade_fix", false))
	_game.set_smooth(GameData.setting("smooth_sound", false))
	_set_battle_width()
	resized.connect(_set_battle_width)
	var error: String = _game.start(GameData.folder, GameData.cd, ProjectSettings.globalize_path(Home.file("game")), true, GameData.setting("language", 0))
	if error:
		_game.free()
		_game = null  # else the next frame takes it for a game that has ended, and closes the window
		return _fail(error)
	var stream := AudioStreamGenerator.new()
	stream.mix_rate = SOUND_RATE
	stream.buffer_length = 0.12
	speaker.stream = stream
	speaker.play()
	menu.closed.connect(_close_menu)
	menu.save_chosen.connect(quick_save)
	menu.load_chosen.connect(quick_load)
	menu.autosave_chosen.connect(load_autosave)
	menu.quit_chosen.connect(_quit)
	_close_menu()


func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_drop_repaint()
	_drop_films()
	if _game:
		_game.stop()
		_game.free()
	if _stopped:
		_stopped.free()
	Autosave.wait()
	Files.stop()


func _fail(text: String) -> void:
	message.text = text
	message.show()
	picture.hide()


func _process(delta: float) -> void:
	notice.visible = Time.get_ticks_msec() < _notice_until or (_fast or _pad_fast)
	if _game == null:
		return
	if not menu.visible and _focused:
		pad.update(_game.get_mode(), delta)
	if OS.is_debug_build():
		var lines: String = _game.take_log()
		if lines and "--log" in OS.get_cmdline_user_args():
			print(lines.strip_edges())
	if _icons_wanted and NewIcons.is_ready():
		_prepare_icons()
		_prepare_icon_people()
	if _shader_files and Engine.get_process_frames() % 4 == 0:
		var file: String = "res://shaders/" + _shader_files.pop_back()
		_shaders.append(load(file))
		_shaders[-1].get_rid()  # compiles it
		_shader_version = (_shader_version + FileAccess.get_md5(file)).md5_text()
		_shaders_new = _shader_files.is_empty() and GameData.setting("shaders", "") != _shader_version
	if _leaving:
		_leaving.pop_back().queue_free()  # one at a time: to give all of it back in one picture would make that late
	if _places:
		_look_after_sea(delta)
	if Curtain.asked and _waiting.is_empty():
		_game.look_again()
	var pixels := _take_picture()
	var moved := PackedFloat32Array()  # the battle or voyage between two steps of the game, see native/motion.h
	if pixels:
		Curtain.asked = false
		if _films:
			_films.show_film(_game.picture_film())
		show_picture(pixels, _game.picture_width(), _game.picture_height(), _game.picture_changes() if _repaint else PackedVector2Array())
		if _unknown and _is_dark():
			_unknown = 0
		if _pages:
			_pages.show_page(_game.picture_page(), pixels)
		if _places:
			_places.show_place(_game.picture_place(), _texture)
		if _people:
			_people.show_people(_game.picture_people())
		if _icons:
			_icons.show_picture(_game.picture_icons(), _game.picture_texts())
		if _hover:
			_hover.show_target(_game.picture_target(), _icons.text if _icons else null)
		if _deck:
			var deck: PackedByteArray = _game.picture_deck()
			_deck.show_deck(deck)
			_sky.show_sea(_game.picture_sea(), not deck.is_empty())
			moved = _game.picture_motion(delta)
			if moved and _sky.visible:
				_sky.move(moved)
			sides.visible = _fill_sides and not _sky.visible  # the new sea is not in the picture of the library
			var ships: PackedByteArray = _game.picture_ships()
			var effects: PackedByteArray = _game.picture_effects()
			_land.show_land(_game.picture_land(), _sky, _ships.farthest(ships, effects))
			_ships.show_ships(ships, effects, _sky, moved.slice(SHIPS_AT))
			for rain in _rain:
				rain.show_rain(_sky, _deck, not deck.is_empty())
		if _duel:
			_duel.show_duel(_game.picture_duel(), _texture, _sky != null and _sky.visible or _films.covers())
		if _panels:
			_panels.show_panels(_game.picture_panels(), _sky)
			_pointers.show_pointer(_game.picture_pointer())
		if _battle_map:
			_battle_map.show_map(_game.picture_battle_map(), _game.get_mode() == 1, _icons, _land)
		if _papers:
			_papers.show_paper(_game.picture_paper(), _sky, _icons, _people, _places)
	elif _repaint and _stale and not _is_covered():
		_repaint_rest()
	if _deck and moved.is_empty() and _sky.visible:
		moved = _game.picture_motion(delta)
		if moved:
			_sky.move(moved)
			if _land.visible:
				_land.look()
			_ships.move(_sky, moved.slice(SHIPS_AT))
			for rain in _rain:
				rain.look(_sky)
	if _land_waits != (_land != null and _land.waits()):
		_land_waits = not _land_waits
		_update_pause()
	_play(_game.take_sound())
	_autosave.update(_game)
	if not _game.is_running():
		var error: String = _game.get_error()
		if error.is_empty():
			get_tree().quit()  # the player chose Quit
			return
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_fail("The game stopped unexpectedly:\n" + error)
		_drop_films()
		_stopped = _game
		_game = null


## Saves everywhere, if the player allowed it. The original only saves in a church.
func quick_save() -> void:
	if not GameData.setting("save_anywhere", false):
		return
	var data: PackedByteArray = _game.save_state()
	_tell("Saved." if data and Autosave.replace(QUICK_SAVE, data) else "The game could not be saved.")


func quick_load() -> void:
	if not GameData.setting("save_anywhere", false):
		return
	var file := FileAccess.open_compressed(QUICK_SAVE, FileAccess.READ, FileAccess.COMPRESSION_ZSTD)
	if file == null:
		return _tell("There is no quick save yet.")
	var error: String = _game.load_state(file.get_buffer(file.get_length()))
	if error.is_empty():
		_was_loaded()
	_tell(error if error else "Loaded.")


func load_autosave(path: String) -> void:
	var error: String = _game.load_state(Autosave.read(path))
	if error.is_empty():
		_was_loaded()
	_tell(error if error else "Loaded.")


func _was_loaded() -> void:
	_autosave.loaded()
	_loaded = Time.get_ticks_msec()
	_unknown = 0
	_sea_ready = false
	_waiting = PackedByteArray()  # from before
	_update_pause()
	if _ships:
		_ships.forget()


func _save_on_quit() -> void:
	if _game and _game.is_running() and _autosave.playing and Autosave.is_on():
		_autosave.save(_game, "When you quit")
		Autosave.wait()


func _quit() -> void:
	_save_on_quit()
	get_tree().quit()


func _tell(text: String) -> void:
	notice.text = text
	_notice_until = Time.get_ticks_msec() + 2500


func set_fast(on: bool) -> void:
	_fast = on
	_update_fast()


## Fast-forward for as long as a controller's trigger is held.
func hold_fast(on: bool) -> void:
	if on != _pad_fast:
		_pad_fast = on
		_update_fast()


func _update_fast() -> void:
	_game.set_fast(_fast or _pad_fast)
	if _fast or _pad_fast:
		notice.text = "Fast forward"
		_notice_until = 0


func _open_menu(keys_only := false) -> void:
	_release_keys()
	Curtain.before_menu = get_viewport().get_texture().get_image()
	if keys_only:
		menu.show_keys(_game.get_mode())
	else:
		menu.open(FileAccess.file_exists(QUICK_SAVE), _game.get_mode())
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_update_pause()


func _close_menu() -> void:
	menu.hide()
	pad.wait_for_release()
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
	_bindings = GameData.setting("keys", {})
	_fencing_bindings = GameData.setting("fencing_keys", {})
	_game.set_recruits(GameData.setting("recruits", true))
	_game.set_notes(GameData.setting("notes", true))
	_game.set_crew(GameData.setting("crew_page", true))
	_game.set_deadlines(GameData.setting("deadlines", true))
	_game.set_battle_fixes(GameData.setting("battle_fixes", false))
	_game.set_contact(GameData.setting("contact", true))
	_game.set_trade_fix(GameData.setting("trade_fix", false))
	_game.set_smooth(GameData.setting("smooth_sound", false))
	_set_battle_width()
	_look = GameData.setting("look", SettingsPanel.Look.SHARP)
	_prepare_icons()
	_prepare_people()
	_prepare_icon_people()
	_prepare_places()
	_prepare_papers()
	_prepare_deck()
	_prepare_pages()
	_prepare_hover()
	_prepare_duel()
	_prepare_panels()
	_prepare_battle_map()
	_prepare_films()
	_prepare_curtain()
	if _curtain == null:
		Curtain.before_menu = null
	_prepare_repaint()
	_choose_shader()
	_fill_sides = GameData.setting("sides", false)
	sides.visible = _fill_sides and not (_sky and _sky.visible)
	_update_pause()


func _update_pause() -> void:
	_game.set_paused(menu.visible or not _focused or not _waiting.is_empty() or _land_waits)
	if _films:
		_films.paused = menu.visible or not _focused


## Makes sea battles as wide as the window. A picture is 200 pixels high and a pixel 1.2 times as high as wide, so 320 is 4:3.
func _set_battle_width() -> void:
	if _game == null:
		return
	var width := 320
	if GameData.setting("wide_battles", true) and size.y > 0:
		width = ceili(240 * size.x / size.y / 4 - 0.01) * 4  # a little too wide rather than a gap
	_game.set_battle_width(width)
	if _battle_map:
		_battle_map.set_width(width * 2)


func show_picture(pixels: PackedByteArray, width: int, height: int, changes := PackedVector2Array()) -> void:
	var image := Image.create_from_data(width, height, false, Image.FORMAT_RGBA8, pixels)
	if _texture and _texture.get_size() == Vector2(width, height):
		_texture.update(image)
	else:
		_texture = ImageTexture.create_from_image(image)
		picture.texture = _texture
		var half := float(width) if height == 200 else 320.0
		picture.offset_left = -half
		picture.offset_right = half
		_choose_shader()
	_pixels = pixels
	if _repaint:
		if _is_covered():
			_stale = true  # nobody sees it
		else:
			_repaint_changes(changes)
	if _fill_sides:
		# A few blurred pixels of the picture, stretched over the window behind it.
		image.resize(16, 12, Image.INTERPOLATE_TRILINEAR)
		if _sides:
			_sides.update(image)
		else:
			_sides = ImageTexture.create_from_image(image)
			sides.texture = _sides


func _is_covered() -> bool:
	return (_films and _films.covers()) or (_places and _places.covers())


## Scenes are painted in 640x480; battle and fencing in 320x200. Animations are 320x400, and their text stays clearer as a painting.
func _choose_shader() -> void:
	var name := ""
	if _look == SettingsPanel.Look.SHARP:
		name = "sharp"
	elif _look != SettingsPanel.Look.SMOOTH:
		name = "outlines" if _texture and _texture.get_height() < 400 else "painted"
	if name and not _materials.has(name):
		var made := ShaderMaterial.new()
		made.shader = load("res://shaders/%s.gdshader" % name)
		_materials[name] = made
	var repainted := _repaint != null and not _stale
	picture.material = null if repainted else _materials.get(name)
	picture.texture = _repaint.texture if repainted else _texture


## With "New graphics", the redrawn icons and a real font take the place of the original's.
func _prepare_icons() -> void:
	var on: bool = GameData.setting("new_graphics", false)
	_icons_wanted = false
	if on == (_icons != null):
		return
	if not on:
		_game.set_icons(PackedByteArray())
		_game.set_fonts(PackedByteArray())
		_icons.queue_free()
		_icons = null
		return
	NewIcons.prepare()  # already done if the start screen came first
	if not NewIcons.is_ready():
		_icons_wanted = true
		return
	if not (_game.set_icons(NewIcons.icons) and _game.set_fonts(NewIcons.fonts)) or NewIcons.fonts.is_empty():
		_game.set_icons(PackedByteArray())
		_game.set_fonts(PackedByteArray())
		return _tell("The new graphics could not be prepared.")
	_icons = NewIcons.new()
	picture.add_child(_icons)


## Makes those with people, if there are none from the last time.
func _prepare_icon_people() -> void:
	if _icon_people and _icons == null:
		_icon_people.queue_free()
		_icon_people = null
	elif _icon_people == null and _icons and IconPeople.is_wanted(_painter):
		_icon_people = IconPeople.new(_painter)
		_icon_people.made.connect(func() -> void:
			NewIcons.show_people()
			_icons.queue_redraw()
			_game.set_icons(NewIcons.icons))
		add_child(_icon_people)


## Under the icons and the text.
func _prepare_people() -> void:
	var on: bool = GameData.setting("new_graphics", false)
	if on == (_people != null):
		return
	if on:
		_painter = Painter.create()
		if _painter:
			add_child(_painter)
		_people = NewPeople.new(_game, _painter)
		picture.add_child(_people)
		if _icons:
			picture.move_child(_people, _icons.get_index())
	else:
		_game.set_people(false)
		_people.queue_free()
		_people = null
		if _painter:
			_painter.queue_free()
			_painter = null


## Under the people, who are painted by the same painter and stand in the same light.
func _prepare_places() -> void:
	if (_people != null) == (_places != null):
		return
	if _people:
		_places = NewPlaces.new(_game, _painter)
		_places.light_changed.connect(_people.set_light)
		picture.add_child(_places)
		picture.move_child(_places, _people.get_index())
	else:
		_game.set_places(false)
		_places.queue_free()
		_places = null


## Over the towns and rooms, where boxes lie too, and under everything else. Until its pictures are read, the original's pages stay.
func _prepare_pages() -> void:
	var on: bool = GameData.setting("new_graphics", false)
	if on == (_pages != null):
		return
	if on:
		_pages = NewPages.new(_game, _painter)
		picture.add_child(_pages)
		picture.move_child(_pages, _places.get_index() + 1)
	else:
		_game.set_pages(PackedByteArray())
		_pages.queue_free()
		_pages = null


func _prepare_hover() -> void:
	if (_people != null) == (_hover != null):
		return
	if _people:
		_hover = NewHover.new()
		_hover.changed.connect(func() -> void:
			if _icons:
				_icons.queue_redraw()
			if _pages:
				_pages.redraw_words())
		add_child(_hover)
	else:
		_hover.queue_free()
		_hover = null


func _prepare_deck() -> void:
	if _places:
		_game.change_deck_art(NewDuel.ART, _painter != null)
		if _shaders.is_empty():
			var all := Array(ResourceLoader.list_directory("res://shaders"))
			_shader_files = all.filter(func(file: String) -> bool: return file.ends_with(".gdshader"))
			_shader_version = Engine.get_version_info()["hash"] + RenderingServer.get_video_adapter_name()
	else:
		_shader_files.clear()
		_shaders.clear()
		_game.set_deck_art(0)
		if _deck:
			_close_sea()


## All that is only seen in battles and on voyages takes most of the memory of the graphics card, so it is only there at sea and where that is near.
func _look_after_sea(delta: float) -> void:
	var mode: int = _game.get_mode()
	_places.at_sea = mode == 1
	# What is painted for later: first what is near, then the men of the sword fights, then all others.
	var resting := mode != 0 or _films.covers()
	var fights := _duel != null and not _duel.men.is_done()
	if _painter:
		_painter.resting = resting
	for one: Control in [_places, _people]:
		one.resting = resting
		one.only_near = fights
	if fights:
		_duel.nearer = not resting and (_places.has_near_left() or _people.has_near_left())
	var near: bool = mode == 1 or _papers and _papers.leads_to_sea() or mode == 2 and _deck
	# The first time ever, or after an update, the system needs some seconds for the programs of the ships. So they come once at the start, where nobody waits for them.
	if _shaders_new:
		near = true
		NewShips.first_time = true
		NewLand.first_time = true
		if _ships and _ships.is_ready():
			_shaders_new = false
			NewShips.first_time = false
			GameData.save_setting("shaders", _shader_version)
	if _land and _land.visible:
		NewLand.first_time = false
	_sea_left = 0.0 if near else _sea_left + delta
	if near and _deck == null:
		_open_sea()
	elif _deck and _sea_left > (SEA_STAYS if _places.visible else SEA_STAYS * 6):
		_close_sea()
	if _sky and mode == 0:
		_sky.expect(_places.weather())
		_deck.expect_ship(_game.get_own_ship())
	if _ships and _panels:
		_panels.expect(_ships.kinds())
	if _ships and _ships.is_ready():
		_land.prepare()
	if _panels:
		_panels.soon = _deck != null


func _open_sea() -> void:
	_sea_ready = false
	_sky = NewSky.new()
	_sky.light_changed.connect(_light_ships)
	_land = NewLand.new(_game)
	_ships = NewShips.new()
	_rain = [NewRain.new(false), NewRain.new(true)]
	_deck = NewDeck.new(_game.get_own_ship())
	var at := _pages.get_index() + 1
	for node: Control in [_land, _ships, _sky, _rain[0], _deck, _rain[1]]:  # the pictures are drawn in this order; the ships and the sea ask that of the land
		picture.add_child(node)
	for node: Control in [_rain[1], _deck, _rain[0], _ships, _land, _sky]:
		picture.move_child(node, at)
	_deck.below = _sky.materials() + _land.materials()
	_game.change_deck_art(SEA, true)


func _close_sea() -> void:
	_game.change_deck_art(SEA, false)
	_leaving = [_deck, _sky, _ships, _land] + _rain
	_deck = null
	_sky = null
	_ships = null
	_land = null
	_rain.clear()


## The newest picture. The first one of the sea waits until everything on it can be shown, and the game with it: after another moment was loaded. So does that of a sword fight.
func _take_picture() -> PackedByteArray:
	var pixels: PackedByteArray = _waiting if _waiting else _game.take_picture()
	var waited := not _waiting.is_empty()
	if pixels and _deck and not (_sea_ready and _sky.visible):
		var sea: PackedByteArray = _game.picture_sea()
		if sea:
			var weather := NewSky.weather_of(sea)
			_sky.expect(weather)
			_deck.expect(_game.picture_deck())
			_sea_ready = _land.expect(_game.picture_land()) and _sky.has(weather) and _deck.is_ready() and _ships.is_ready() and _papers.has_chart()
			if not _sea_ready:
				_waiting = pixels
				_ships.hurry()
				_update_pause()
				return PackedByteArray()
		elif not _ships.is_ready() and _game.get_mode() == 1:
			return PackedByteArray()  # begun before the sea was wanted, or kept in a saved game with a hole where the new sea was; the next one is right
	if pixels and _duel and _duel.holds(_game.picture_duel()):
		_waiting = PackedByteArray() if _duel.is_ready() else pixels  # when it is ready the game goes on, and draws the next one without the original's fight
		_update_pause()
		return PackedByteArray()
	if waited:
		_waiting = PackedByteArray()
		_update_pause()
		_game.look_again()  # it was made before all was there
		return _game.take_picture()
	return pixels


## Under everything else; without the network the fights stay as they are.
func _prepare_duel() -> void:
	var on: bool = GameData.setting("new_graphics", false) and _painter != null
	if on == (_duel != null):
		return
	if on:
		_duel = NewDuel.new(_game, _painter)
		picture.add_child(_duel)
		picture.move_child(_duel, 0)
	else:
		_duel.queue_free()
		_duel = null


## The instruments and messages of a battle, and the mouse pointer.
func _prepare_panels() -> void:
	var on: bool = GameData.setting("new_graphics", false)
	if on == (_panels != null):
		return
	if on:
		_panels = NewPanels.new(_game, _painter)
		picture.add_child(_panels)
		picture.move_child(_panels, _people.get_index())
		_pointers = NewPointers.new(_game)
		picture.add_child(_pointers)
	else:
		_panels.queue_free()
		_panels = null
		_pointers.queue_free()
		_pointers = null


## Over all the others.
func _prepare_battle_map() -> void:
	var on: bool = GameData.setting("new_graphics", false)
	if on == (_battle_map != null):
		return
	if on:
		_battle_map = NewBattleMap.new(_game, _painter)
		picture.add_child(_battle_map)
		_set_battle_width()
	else:
		_battle_map.queue_free()
		_battle_map = null


## Where the original's mouse can be. The map of a battle has more room at the sides.
func _keep_pointer() -> void:
	var more := _battle_map.more if _battle_map and _battle_map.visible else 0
	_pointer = _pointer.clamp(Vector2(-more, 0), Vector2(639 + more, 479))


## Over the ships and the sky, under the people, the icons and the text.
func _prepare_papers() -> void:
	var on: bool = GameData.setting("new_graphics", false)
	if on == (_papers != null):
		return
	if on:
		_papers = NewPapers.new(_game)
		picture.add_child(_papers)
		picture.move_child(_papers, _people.get_index())
	else:
		_papers.queue_free()
		_papers = null


func _prepare_films() -> void:
	var on: bool = GameData.setting("new_graphics", false)
	var titles: bool = GameData.setting("subtitles", false)
	if _films and _films.is_for(on, titles):
		return
	_drop_films()
	if on or titles:
		_films = NewFilms.new(_game, on, titles)
		picture.add_child(_films)
		_films.show_film(_game.picture_film())


func _drop_films() -> void:
	if _films:
		_films.close()
		picture.remove_child(_films)
		_films.queue_free()
		_films = null


## In front of the picture, behind the messages and the menu.
func _prepare_curtain() -> void:
	if (_people != null) == (_curtain != null):
		return
	if _people:
		_curtain = Curtain.new(_waits, menu)
		add_child(_curtain)
		move_child(_curtain, picture.get_index() + 1)
	else:
		_curtain.queue_free()
		_curtain = null


## What of the original would be seen now, although there is something new for it that comes in a moment. Nothing, if all is as it should be.
func _waits() -> String:
	if _game == null or _people == null:
		return ""
	if _waiting:  # the last picture stays anyway; but so all others have time for this
		return "fight" if _duel and _game.picture_duel() else "sea"
	var what := _original_seen()
	if what.is_empty() and Curtain.asked:
		what = "a new picture"
	return "" if what and _is_dark() else what


func _original_seen() -> String:
	if _icons_wanted:
		return "icons"
	if _films.waits():
		return "film"
	if _films.covers():
		_unknown = 0
		return ""
	for one: Array in [["map of a battle", _battle_map], ["paper", _papers], ["page", _pages], ["place", _places], ["people", _people], ["panels", _panels]]:
		if one[1].waits():
			return one[0]
	if _land_waits:
		return "land"
	if NewFrames.waits():
		return "frame"
	# Straight after a change of the screen the original's picture may be there in parts, and is not known yet.
	if [_places, _pages, _papers, _sky, _duel, _battle_map].any(func(one: Control) -> bool: return one != null and one.visible):
		_unknown = 0
	elif _unknown == 0:
		_unknown = Time.get_ticks_msec()
	var at_sea: bool = _game.get_mode() == 1 and (_texture == null or _texture.get_height() == 200)
	var longest := UNKNOWN_AT_SEA if at_sea else UNKNOWN_LOADED if _unknown - _loaded < UNKNOWN_LOADED else UNKNOWN
	return "unknown" if _unknown and Time.get_ticks_msec() - _unknown < longest else ""


## Whether there is nothing to be seen of the original's picture, as between two places.
func _is_dark() -> bool:
	if _pixels.is_empty():
		return false
	var small := Image.create_from_data(int(_texture.get_width()), int(_texture.get_height()), false, Image.FORMAT_RGBA8, _pixels)
	small.resize(32, 24, Image.INTERPOLATE_BILINEAR)
	small.convert(Image.FORMAT_L8)
	return Array(small.get_data()).max() < 6


func _light_ships(light: Color) -> void:
	if _sky == null:
		return
	_deck.set_light(light, _sky.lamp_light())
	var ships := _sky.ship_light()
	_game.set_light(int(ships.r * 256), int(ships.g * 256), int(ships.b * 256))


func _prepare_repaint() -> void:
	if _look != SettingsPanel.Look.REPAINTED:
		_drop_repaint()
	elif _repaint == null:
		# A scene in half a second, or it is no pleasure.
		if Repaint.measure() * 640 * 480 / 1000.0 < 500:
			_repaint = Repaint.create(RenderingServer.get_rendering_device())
		if _repaint == null:
			_tell("This computer is not fast enough for \"Repainted\".")
		_stale = true


func _drop_repaint() -> void:
	if _repaint:
		_stale = true
		picture.texture = _texture
		_repaint.free_all()
		_repaint = null


## Small changes are redrawn at once, and so are battles if there is time. While more than that moves, as in a fade, the picture is
## shown as with "Enhanced"; it is redrawn as soon as it is calm.
func _repaint_changes(changes: PackedVector2Array) -> void:
	var parts: Array[Rect2i] = []
	var area := 0
	for i in range(0, changes.size(), 2):
		var part := Rect2i(changes[i], changes[i + 1])
		parts.append(part)
		area += part.get_area()
	var size_now := Vector2i(_texture.get_size())
	if Repaint.measure() * (size_now.x * size_now.y if _stale else area) / 1000.0 > REPAINT_AT_ONCE:
		_stale = true
		_calm_since = Time.get_ticks_msec() if area > 20000 or _calm_since == 0 else _calm_since
		_choose_shader()
		_repaint_rest()
		return
	if parts or _stale:
		_repaint.draw(_pixels, size_now, [Rect2i(Vector2i.ZERO, size_now)] if _stale else parts)
	_repainted()


func _repaint_rest() -> void:
	if _pixels.is_empty() or Time.get_ticks_msec() - _calm_since < 80:
		return
	var size_now := Vector2i(_texture.get_size())
	_repaint.draw(_pixels, size_now, [Rect2i(Vector2i.ZERO, size_now)])
	_repainted()


func _repainted() -> void:
	if _stale or picture.texture != _repaint.texture:
		_stale = false
		_choose_shader()


func _play(frames: PackedVector2Array) -> void:
	var playback := speaker.get_stream_playback() as AudioStreamGeneratorPlayback
	if playback == null or frames.is_empty():
		return
	# When the sound card of this computer runs a little slower than the game, the oldest sound is dropped.
	var room := playback.get_frames_available()
	playback.push_buffer(frames if frames.size() <= room else frames.slice(frames.size() - room))


func _input(event: InputEvent) -> void:
	if _game == null or menu.visible:
		return
	if event is InputEventMouse:
		if event is InputEventMouseButton:
			var bit := 1 if event.button_index == MOUSE_BUTTON_LEFT else 2 if event.button_index == MOUSE_BUTTON_RIGHT else 0
			_buttons = _buttons | bit if event.pressed else _buttons & ~bit
		# From the middle, because the picture may be wider than what the original knows.
		var at := picture.get_global_transform().affine_inverse() * (event as InputEventMouse).position - picture.size / 2
		_pointer = at + Vector2(320, 240)
		_keep_pointer()
		_game.mouse(floori(_pointer.x), int(_pointer.y), _buttons)
	elif event is InputEventJoypadButton:
		if event.pressed and event.button_index == JOY_BUTTON_START:
			get_viewport().set_input_as_handled()  # it would press a button of the menu
			_open_menu()
	elif event is InputEventKey:
		var key := event as InputEventKey
		if key.pressed and key.physical_keycode == KEY_ENTER and key.alt_pressed:
			if not key.echo:
				SettingsPanel.set_full(not SettingsPanel.is_full())
			return
		if key.pressed and key.ctrl_pressed and key.physical_keycode in [KEY_S, KEY_L, KEY_F, KEY_H]:
			if not key.echo:
				match key.physical_keycode:
					KEY_S: quick_save()
					KEY_L: quick_load()
					KEY_F: set_fast(not _fast)
					KEY_H: _open_menu(true)
			return
		var code := _meaning(key.physical_keycode)
		if key.pressed:
			if not key.echo:
				_sent[key.physical_keycode] = code
		elif _sent.has(key.physical_keycode):
			# The mode or the settings may have changed since it was pressed.
			code = _sent[key.physical_keycode]
			_sent.erase(key.physical_keycode)
		if code == KEY_F12:
			if key.pressed and not key.echo:
				_open_menu()
			return
		send_key(code, key.pressed)


func _meaning(code: Key) -> Key:
	if _game.get_mode() == 2:
		var way := SettingsPanel.fencing_key(code, _fencing_bindings)
		if way != KEY_NONE:
			return way
	return SettingsPanel.translate(code, _bindings)


## Moves the original's pointer, by a distance in its own pixels.
func move_pointer(by: Vector2) -> void:
	_pointer += by
	_keep_pointer()
	_game.mouse(floori(_pointer.x), int(_pointer.y), _buttons)


func click(down: bool) -> void:
	_buttons = _buttons | 1 if down else _buttons & ~1
	_game.mouse(floori(_pointer.x), int(_pointer.y), _buttons)


func _release_keys() -> void:
	for code: Key in _held.keys():
		send_key(code, false)


## Presses or releases a key of the original.
func send_key(code: Key, pressed: bool) -> void:
	if pressed:
		_held[code] = true
	else:
		_held.erase(code)
	var up := 0 if pressed else 0x80
	if SCANCODES.has(code):
		_game.key(SCANCODES[code] | up)
	elif EXTENDED.has(code):
		_game.key(0xe0)
		_game.key(EXTENDED[code] | up)


func _notification(what: int) -> void:
	if _game == null:
		return
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		_save_on_quit()
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		# Their release goes to another window, for example Alt in Alt+Tab.
		_release_keys()
		_focused = false
		Engine.max_fps = BEHIND
		_update_pause()
	elif what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_focused = true
		Engine.max_fps = GameData.setting("frame_rate", 0)
		_update_pause()
