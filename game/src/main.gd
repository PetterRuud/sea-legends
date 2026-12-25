extends Control
## Start screen: asks for the original game once, then offers to play it in one of the languages on the CD.
## With `-- --browse` it shows the backgrounds instead: Left/Right change picture, P swaps palette.

const LICENCE := """This port of Sea Legends is free software: you can pass it on and change it under the terms of the GNU General Public License, version 3, as published by the Free Software Foundation (https://www.gnu.org/licenses/gpl-3.0.html).

It comes without any warranty, not even that it is fit for a particular purpose. The licence has the details.

Its source is at https://github.com/PetterRuud/sea-legends.

Parts by others have their own licences, which follow. The original game belongs to its owners, and none of its files are in the port."""

@onready var picture: TextureRect = $Picture
@onready var caption: Label = $Caption
@onready var start: Control = $Start
@onready var message: Label = %Message
@onready var dialog: FileDialog = $FileDialog

var _items: Array[Dictionary] = []
var _current := 0
var _palette_shift := 0
var _updater := Updater.new()
var _play := TextButton.new("Play", 34, true)
var _choose := TextButton.new("Choose the folder...", 26, true)
var _settings := TextButton.new("Settings", 24, true)
var _quit := TextButton.new("Quit", 24, true)
var _licences := TextButton.new("Licences", 13, true)


func _ready() -> void:
	if RecompLauncher.wants("--prepare") or RecompLauncher.wants("--play") and GameData.folder:
		for unused: Node in [_updater, _play, _choose, _settings, _quit, _licences]:
			unused.free()
		if RecompLauncher.wants("--prepare"):
			get_tree().quit(RecompLauncher.prepare(Home.argument("--game")))
		else:
			_prepare()
			_start_game.call_deferred()
		return
	theme = Style.theme()
	GameWindow.make_small()
	SettingsPanel.apply()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	for line: Array in [[_play, 46, _start_game], [_choose, 46, dialog.popup_centered], [_settings, 41, _show_settings], [_quit, 41, get_tree().quit]]:
		_line(%Lines, line[0], Vector2(280, line[1]), line[2])
	_play.hide()
	%Lines.resized.connect(func() -> void: %Shade.offset_top = %Lines.position.y - 70)
	%Version.text = "Version " + Updater.current_version()
	_line(start, _licences, Vector2.ZERO, _show_licences)
	_licences.studs = 0
	_licences.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	_licences.offset_right = -14
	_licences.offset_bottom = -7
	_licences.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_licences.grow_vertical = Control.GROW_DIRECTION_BEGIN
	dialog.dir_selected.connect(_on_folder_chosen)
	if GameData.folder:
		_ready_to_play()
	else:
		_choose.grab_focus()
		if Home.argument("--game"):
			_show_problems(GameData.examine(Home.argument("--game")))
	add_child(_updater)
	_updater.found.connect(_tell_of_update)
	if not RecompLauncher.is_here and GameData.setting("look_for_updates", true):
		_updater.check(GameData.setting("skipped_update", ""))
	get_tree().create_timer(5).timeout.connect(Updater.clean_up)  # by then the program before an update has ended


func _line(parent: Control, button: TextButton, size_: Vector2, action: Callable) -> void:
	button.custom_minimum_size = size_
	button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	button.pressed.connect(action)
	parent.add_child(button)


func _tell_of_update(release: Dictionary) -> void:
	var sign_ := TextButton.new("%s is out" % release.version, 13, true)
	sign_.studs = 0
	sign_.add_theme_color_override("font_color", TextButton.STUD)
	_line(%Corner, sign_, Vector2.ZERO, func() -> void:
		var page := UpdatePage.new(_updater, release)
		_open(page, sign_)
		page.skipped.connect(func() -> void:
			GameData.save_setting("skipped_update", release.version)
			sign_.queue_free()
			page.closed.emit()
			_first().grab_focus()))
	if Home.argument("--update-test"):
		sign_.pressed.emit()
		_updater.install(release)


## Shows a page over the painting, with nothing else around it. When it closes, the line that opened it is chosen again.
func _open(page: Sheet, from: Control) -> void:
	_show_menu(false)
	add_child(page)
	page.closed.connect(func() -> void:
		page.queue_free()
		_show_menu(true)
		from.grab_focus())


func _show_menu(shown: bool) -> void:
	for part: Control in [$Start/Logo, %Lines, %Shade, %Corner, _licences]:
		part.visible = shown


func _first() -> TextButton:
	return _play if _play.visible else _choose


func _show_licences() -> void:
	var page := Sheet.new(Vector2(438, 580))
	page.add_title("Licences")
	page.column.add_theme_constant_override("separation", 8)
	var text := RichTextLabel.new()
	text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	text.focus_mode = Control.FOCUS_ALL  # the arrows move it
	text.selection_enabled = true
	text.add_theme_font_size_override("normal_font_size", 12)
	text.text = _unwrapped("This port\n\n%s\n\nGodot Engine\n\n%s\n\nSound chip emulation (ymfm)\n\n%s\n\nPicture filters\n\n%s\n%s\nRepainted pictures (Real-ESRGAN)\n\n%s\n\nLettering (Josefin Slab)\n\n%s\n\nLettering of the book (Quintessential)\n\n%s\n\nThis window\n\n%s\n\nNew ships\n\n%s\n\nThe book of the introduction\n\n%s\n\nIts script (Felipa)\n\n%s" % [
		LICENCE, Engine.get_license_text(), FileAccess.get_file_as_string("res://data/ymfm_license.txt"),
		_notice("res://shaders/painted.gdshader"), _notice("res://shaders/outlines.gdshader"),
		FileAccess.get_file_as_string("res://data/repaint_license.txt"),
		FileAccess.get_file_as_string("res://data/josefin_slab_license.txt"), FileAccess.get_file_as_string("res://data/quintessential_license.txt"),
		FileAccess.get_file_as_string("res://data/ui/license.txt"),
		FileAccess.get_file_as_string("res://data/ships/license.txt"), FileAccess.get_file_as_string("res://data/book/license.txt"),
		FileAccess.get_file_as_string("res://data/book/felipa_license.txt")])
	page.column.add_child(text)
	page.add_choice("Done", page.closed.emit, 19, 42)
	_open(page, _licences)
	text.grab_focus()


## Puts the lines of a paragraph together, which are longer than the sheet is wide.
static func _unwrapped(text: String) -> String:
	var together := ""
	var lines := text.split("\n")
	for i in lines.size():
		var goes_on := lines[i].length() > 55 and i + 1 < lines.size() and not lines[i + 1].strip_edges().is_empty()
		together += lines[i].strip_edges() + (" " if goes_on else "\n")
	return together


## The comment at the top of a shader, which holds its licence.
static func _notice(path: String) -> String:
	var text := ""
	for line in (load(path) as Shader).code.split("\n").slice(1):
		if not line.begins_with("//"):
			break
		text += line.trim_prefix("//").strip_edges() + "\n"
	return text


## So that they are there when the game starts.
func _prepare() -> void:
	if GameData.folder and GameData.setting("new_graphics", false):
		NewIcons.prepare()
		NewPapers.prepare()


## Shows the play button, or the picture browser.
func _ready_to_play() -> void:
	_prepare()
	if "--browse" in OS.get_cmdline_user_args():
		_browse()
		return
	message.hide()
	_choose.hide()
	_play.show()
	_play.grab_focus()


func _show_settings() -> void:
	var page := SettingsPanel.new()
	_open(page, _settings)
	page.closed.connect(_prepare)
	page.folder_wanted.connect(func() -> void:
		page.closed.emit()
		dialog.popup_centered())


func _start_game() -> void:
	hide()  # not in the window of the game
	if GameData.cd.is_empty():
		GameData.save_setting("language", 0)  # the others are only there
	GameWindow.make_large()
	get_tree().change_scene_to_file("res://src/game.tscn")


func _on_folder_chosen(path: String) -> void:
	message.show()
	message.text = "Checking the files..."
	await get_tree().process_frame
	await get_tree().process_frame
	var problems := GameData.choose(path)
	if problems.is_empty():
		_ready_to_play()
	else:
		_show_problems(problems)


func _show_problems(problems: PackedStringArray) -> void:
	message.show()
	var shown := "\n".join(problems.slice(0, 6))
	if problems.size() > 6:
		shown += "\n...and %d more" % (problems.size() - 6)
	message.text = "This copy cannot be used:\n" + shown


func _browse() -> void:
	GameWindow.make_large()
	start.hide()
	for archive_name in GameData.archive_names():
		var archive := GameData.archive(archive_name)
		if archive == null:
			continue
		for e in archive.entries:
			if e.name.get_extension() != "bkg":
				continue
			var palettes := archive.children(archive.entries[e.parent]).filter(
				func(s: ResArchive.Entry) -> bool: return s.name.get_extension() == "pal")
			if palettes:
				_items.append({archive = archive, entry = e, palette = palettes[0]})
	show_item(0)


func show_item(index: int) -> void:
	if _items.is_empty():
		return
	_current = posmod(index, _items.size())
	var item := _items[_current]
	var archive: ResArchive = item.archive
	picture.texture = IndexedImage.background(archive.read(item.entry))
	_apply_palette()
	caption.text = "%s / %s   %d of %d" % [archive.path.get_file(), item.entry.name, _current + 1, _items.size()]


func _apply_palette() -> void:
	var item := _items[posmod(_current + _palette_shift, _items.size())]
	var texture := IndexedImage.palette(item.archive.read(item.palette))
	(picture.material as ShaderMaterial).set_shader_parameter("palette", texture)


func _unhandled_key_input(event: InputEvent) -> void:
	if not event.is_pressed() or _items.is_empty():
		return
	match (event as InputEventKey).keycode:
		KEY_RIGHT:
			_palette_shift = 0
			show_item(_current + 1)
		KEY_LEFT:
			_palette_shift = 0
			show_item(_current - 1)
		KEY_P:
			_palette_shift += 1
			_apply_palette()
